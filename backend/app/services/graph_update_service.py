"""
Graph Update Service - updates the knowledge graph
Uses NER + relations + JanusGraph
"""

import logging
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass
from datetime import datetime

try:
    import spacy
    from spacy import displacy
except ImportError:
    spacy = None

from app.services.sql_graph_service import get_sql_graph_service
from app.services.fact_extraction_service import Fact
from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class Entity:
    """An entity in the graph"""
    name: str
    entity_type: str
    aliases: List[str]
    confidence: float
    source_fragment_id: int
    metadata: Dict[str, Any]


@dataclass
class Relation:
    """A relation in the graph"""
    source_entity: str
    target_entity: str
    relation_type: str
    confidence: float
    source_fact_id: int
    metadata: Dict[str, Any]


class GraphUpdateService:
    """Service that updates the knowledge graph"""
    
    def __init__(self, db_session=None):
        self._nlp = None
        self._enabled = False
        self._db_session = db_session
        self._graph_service = None
        self._entity_types = {
            "PERSON": "Person",
            "ORG": "Organization", 
            "GPE": "Location",
            "PRODUCT": "Product",
            "EVENT": "Event",
            "WORK_OF_ART": "WorkOfArt",
            "LAW": "Law",
            "LANGUAGE": "Language",
            "DATE": "Date",
            "TIME": "Time",
            "MONEY": "Money",
            "PERCENT": "Percentage",
            "CARDINAL": "Number",
            "ORDINAL": "Ordinal"
        }
        
        # Try to load a spaCy model; without one, run in no-spaCy mode
        if spacy is not None:
            try:
                # Try several spaCy models
                for model_name in ["en_core_web_sm", "pl_core_news_sm", "en_core_web_md"]:
                    try:
                        self._nlp = spacy.load(model_name)
                        logger.info(f"GraphUpdateService initialized with spaCy model: {model_name}")
                        break
                    except OSError:
                        continue
                
                if self._nlp is None:
                    logger.warning("No spaCy model found - using fallback mode")
                    
                # Enable the service whether or not spaCy is available
                self._enabled = True
                
            except Exception as e:
                logger.warning(f"spaCy initialization failed: {e} - using fallback mode")
                self._enabled = True
        else:
            logger.warning("spaCy not available - using fallback mode")
            self._enabled = True
    
    def set_db_session(self, db_session):
        """Sets the database session"""
        self._db_session = db_session
        if db_session:
            self._graph_service = get_sql_graph_service(db_session)
    
    @property
    def is_enabled(self) -> bool:
        """Check if graph update is enabled"""
        return (self._enabled and self._graph_service is not None and 
                self._graph_service.is_connected())
    
    def update_graph_from_facts(self, facts: List[Fact]) -> Dict[str, Any]:
        """
        Updates the knowledge graph from facts
        
        Args:
            facts: List of facts to process
            
        Returns:
            Graph update statistics
        """
        if not self.is_enabled:
            return {"error": "Graph update service not available"}
        
        stats = {
            "entities_created": 0,
            "relations_created": 0,
            "entities_updated": 0,
            "errors": []
        }
        
        try:
            # Extract entities from the facts
            entities = self._extract_entities_from_facts(facts)
            
            # Extract relations from the facts
            relations = self._extract_relations_from_facts(facts)
            
            # Update the graph
            for entity in entities:
                try:
                    self._upsert_entity(entity)
                    stats["entities_created"] += 1
                except Exception as e:
                    logger.error(f"Failed to upsert entity {entity.name}: {e}")
                    stats["errors"].append(f"Entity {entity.name}: {e}")
            
            for relation in relations:
                try:
                    self._upsert_relation(relation)
                    stats["relations_created"] += 1
                except Exception as e:
                    logger.error(f"Failed to upsert relation {relation.source_entity}->{relation.target_entity}: {e}")
                    stats["errors"].append(f"Relation {relation.source_entity}->{relation.target_entity}: {e}")
            
            logger.info(f"Graph updated: {stats['entities_created']} entities, {stats['relations_created']} relations")
            
        except Exception as e:
            logger.error(f"Graph update failed: {e}")
            stats["errors"].append(f"Graph update failed: {e}")
        
        return stats
    
    def _extract_entities_from_facts(self, facts: List[Fact]) -> List[Entity]:
        """Extracts entities from facts"""
        entities = []
        seen_entities = set()
        
        for fact in facts:
            if hasattr(fact, 'entities') and fact.entities:
                # The fact already has extracted entities
                for entity_model in fact.entities:
                    if entity_model.name not in seen_entities:
                        entity_type = entity_model.type or self._determine_entity_type(entity_model.name, fact)
                        entity = Entity(
                            name=entity_model.name,
                            entity_type=entity_type,
                            aliases=entity_model.aliases or [],
                            confidence=fact.confidence,
                            source_fragment_id=fact.source_fragment_id,
                            metadata={
                                "fact_content": fact.content,
                                "created_at": datetime.now().isoformat(),
                                "entity_id": entity_model.id
                            }
                        )
                        entities.append(entity)
                        seen_entities.add(entity_model.name)
            else:
                # Fallback: extract entities from the fact text
                if self._nlp:
                    # Use spaCy when available
                    doc = self._nlp(fact.content)
                    for ent in doc.ents:
                        if ent.text not in seen_entities:
                            entity_type = self._entity_types.get(ent.label_, "Unknown")
                            entity = Entity(
                                name=ent.text,
                                entity_type=entity_type,
                                aliases=[],
                                confidence=fact.confidence * 0.8,  # Lower confidence for auto-extracted entities
                                source_fragment_id=fact.source_fragment_id,
                                metadata={
                                    "extraction_method": "spacy",
                                    "spacy_label": ent.label_,
                                    "fact_content": fact.content,
                                    "created_at": datetime.now().isoformat()
                                }
                            )
                            entities.append(entity)
                            seen_entities.add(ent.text)
                else:
                    # Fallback without spaCy - simple keyword extraction
                    words = fact.content.split()
                    for word in words:
                        if (len(word) > 3 and 
                            word.isalpha() and 
                            word[0].isupper() and 
                            word not in seen_entities):
                            
                            entity_type = self._determine_entity_type(word, fact)
                            entity = Entity(
                                name=word,
                                entity_type=entity_type,
                                aliases=[],
                                confidence=fact.confidence * 0.6,  # Even lower confidence
                                source_fragment_id=fact.source_fragment_id,
                                metadata={
                                    "extraction_method": "fallback",
                                    "fact_content": fact.content,
                                    "created_at": datetime.now().isoformat()
                                }
                            )
                            entities.append(entity)
                            seen_entities.add(word)
        
        return entities
    
    def _extract_relations_from_facts(self, facts: List[Fact]) -> List[Relation]:
        """Extracts relations from facts"""
        relations = []
        
        for fact in facts:
            # Check that the fact has at least 2 related entities
            if hasattr(fact, 'entities') and len(fact.entities) >= 2:
                source_entity = fact.entities[0].name
                target_entity = fact.entities[1].name
                
                # Pick the relation type from the fact text
                relation_type = self._determine_relation_type(fact.content)
                
                relation = Relation(
                    source_entity=source_entity,
                    target_entity=target_entity,
                    relation_type=relation_type,
                    confidence=fact.confidence,
                    source_fact_id=fact.source_fragment_id,
                    metadata={
                        "fact_content": fact.content,
                        "created_at": datetime.now().isoformat(),
                        "fact_id": fact.id
                    }
                )
                relations.append(relation)
        
        return relations
    
    def _determine_entity_type(self, entity_text: str, fact: Fact) -> str:
        """Determines the entity type from context"""
        # Use spaCy to analyse the entity
        if self._nlp:
            doc = self._nlp(entity_text)
            if doc.ents:
                spacy_label = doc.ents[0].label_
                return self._entity_types.get(spacy_label, "Unknown")
        
        # Heuristics based on the content
        if any(word in entity_text.lower() for word in ["company", "corp", "inc", "ltd"]):
            return "Organization"
        elif any(word in entity_text.lower() for word in ["mr", "ms", "dr", "prof"]):
            return "Person"
        elif any(word in entity_text.lower() for word in ["city", "country", "state", "nation"]):
            return "Location"
        elif fact.fact_type == "temporal":
            return "Date"
        elif fact.fact_type == "numerical":
            return "Number"
        
        return "Unknown"
    
    def _determine_relation_type(self, fact_content: str) -> str:
        """Determines the relation type from the fact text"""
        content_lower = fact_content.lower()
        
        # Identity and classification
        if any(word in content_lower for word in ["is a", "was a", "are a", "were a", "is an", "was an"]):
            return "IS_A"
        
        # Possession
        if any(word in content_lower for word in ["has", "have", "had", "owns", "possesses"]):
            return "HAS"
        
        # Containment
        if any(word in content_lower for word in ["contains", "includes", "comprises"]):
            return "CONTAINS"
        
        # Membership
        if any(word in content_lower for word in ["belongs to", "is part of", "is member of", "is a member of"]):
            return "BELONGS_TO"
        
        # Location
        if any(word in content_lower for word in ["located", "situated", "found in", "lies in"]):
            return "LOCATED_IN"
        
        # Work and roles
        if any(word in content_lower for word in ["works for", "employed by", "serves as"]):
            return "WORKS_FOR"
        
        # Cause and effect
        if any(word in content_lower for word in ["causes", "leads to", "results in", "triggers"]):
            return "CAUSES"
        
        # Time
        if any(word in content_lower for word in ["occurred in", "happened in", "took place in"]):
            return "OCCURRED_IN"
        
        # Creation and authorship
        if any(word in content_lower for word in ["created", "developed", "invented", "founded", "established"]):
            return "CREATED"
        
        # Use
        if any(word in content_lower for word in ["uses", "utilizes", "employs", "applies"]):
            return "USES"
        
        # Similarity
        if any(word in content_lower for word in ["similar to", "resembles", "is like"]):
            return "SIMILAR_TO"
        
        # Hierarchy and derivation
        if any(word in content_lower for word in ["based on", "derives from", "extends"]):
            return "BASED_ON"
        
        # Contrast
        if any(word in content_lower for word in ["differs from", "unlike", "opposite to"]):
            return "DIFFERS_FROM"
        
        # Collaboration
        if any(word in content_lower for word in ["collaborates with", "partners with"]):
            return "COLLABORATES_WITH"
        
        # Influence
        if any(word in content_lower for word in ["influences", "affects", "impacts"]):
            return "INFLUENCES"
        
        # Succession
        if any(word in content_lower for word in ["follows", "succeeds", "comes after"]):
            return "FOLLOWS"
        
        # Precedence
        if any(word in content_lower for word in ["precedes", "comes before"]):
            return "PRECEDES"
        
        # Default relation type
        return "RELATES_TO"
    
    def _upsert_entity(self, entity: Entity) -> str:
        """Adds or updates an entity in the graph"""
        if not self._graph_service:
            logger.error("Graph service not available")
            return None
            
        # Use the SQL graph service
        entity_id = self._graph_service.upsert_entity(
            name=entity.name,
            entity_type=entity.entity_type,
            aliases=entity.aliases
        )
        return entity_id
    
    def _upsert_relation(self, relation: Relation) -> str:
        """Adds or updates a relation in the graph"""
        if not self._graph_service:
            logger.error("Graph service not available")
            return None
            
        # Find or create the source and target entities first
        source_id = self._graph_service.upsert_entity(
            name=relation.source_entity,
            entity_type="Unknown"  # Default type when unknown
        )
        
        target_id = self._graph_service.upsert_entity(
            name=relation.target_entity,
            entity_type="Unknown"  # Default type when unknown
        )
        
        if not source_id or not target_id:
            logger.error(f"Failed to create entities for relation {relation.source_entity} -> {relation.target_entity}")
            return None
        
        # Create the relation
        success = self._graph_service.upsert_relation(
            source_id=source_id,
            target_id=target_id,
            relation_type=relation.relation_type,
            weight=relation.confidence,
            evidence_fact_id=relation.source_fact_id
        )
        
        return str(success) if success else None
    
    def _update_entity_properties(self, entity_id: str, entity: Entity):
        """Updates entity properties"""
        if not self._graph_service:
            logger.error("Graph service not available")
            return False
            
        try:
            # Convert entity_id to int
            entity_id_int = int(entity_id)
            
            # Load the existing entity from the database
            from app.db.database_models import Entity as EntityModel
            existing_entity = self._db_session.query(EntityModel).filter(EntityModel.id == entity_id_int).first()
            
            if not existing_entity:
                logger.error(f"Entity with ID {entity_id} not found")
                return False
            
            # Update the entity properties
            existing_entity.name = entity.name
            existing_entity.type = entity.entity_type
            existing_entity.aliases = entity.aliases
            existing_entity.updated_at = datetime.utcnow()
            
            # Save the changes
            self._db_session.commit()
            self._db_session.refresh(existing_entity)
            
            logger.info(f"Updated entity {entity_id} properties: name={entity.name}, type={entity.entity_type}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update entity {entity_id} properties: {e}")
            self._db_session.rollback()
            return False
    
    def _update_relation_properties(self, relation_id: str, relation: Relation):
        """Updates relation properties"""
        if not self._graph_service:
            logger.error("Graph service not available")
            return False
            
        try:
            # Convert relation_id to int
            relation_id_int = int(relation_id)
            
            # Load the existing relation from the database
            from app.db.database_models import Relation as RelationModel
            existing_relation = self._db_session.query(RelationModel).filter(RelationModel.id == relation_id_int).first()
            
            if not existing_relation:
                logger.error(f"Relation with ID {relation_id} not found")
                return False
            
            # Update the relation properties
            existing_relation.relation_type = relation.relation_type
            existing_relation.weight = relation.confidence
            existing_relation.updated_at = datetime.utcnow()
            
            # Optionally update metadata when available
            if hasattr(existing_relation, 'metadata') and relation.metadata:
                existing_relation.metadata = relation.metadata
            
            # Save the changes
            self._db_session.commit()
            self._db_session.refresh(existing_relation)
            
            logger.info(f"Updated relation {relation_id} properties: type={relation.relation_type}, confidence={relation.confidence}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update relation {relation_id} properties: {e}")
            self._db_session.rollback()
            return False
    
    def get_graph_statistics(self) -> Dict[str, Any]:
        """Returns knowledge graph statistics"""
        if not self._graph_service or not self._graph_service.is_connected():
            return {"error": "Graph service not available"}
        
        try:
            return self._graph_service.get_graph_statistics()
            
        except Exception as e:
            logger.error(f"Failed to get graph statistics: {e}")
            return {"error": str(e)}


# Global instance
graph_update_service = GraphUpdateService()
