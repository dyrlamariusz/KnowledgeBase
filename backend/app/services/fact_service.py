import logging
from typing import List, Dict, Any, Optional

from sqlalchemy.orm import Session

from app.db.database_models import Fact as FactModel, Entity as EntityModel, Fragment as FragmentModel, Relation as RelationModel
from app.services.fact_extraction import get_fact_extractor, FactCandidate
from app.services.graph_service import GraphService
from app.services.sql_graph_service import get_sql_graph_service

class FactService:
    """Service for managing facts and entities
    
    Handles CRUD operations on facts and entities.
    """
    
    def __init__(self, db: Session):
        """Inicjalizacja serwisu
        
        Args:
            db: Database session
        """
        self.db = db
    
    def get_facts(self, skip: int = 0, limit: int = 100, article_id: Optional[int] = None) -> List[FactModel]:
        """Returns a list of facts
        
        Args:
            skip: Number of facts to skip
            limit: Maximum number of facts to return
            
        Returns:
            List of facts
        """
        query = self.db.query(FactModel).join(FragmentModel).join(FragmentModel.article)
        if article_id is not None:
            query = query.filter(FragmentModel.article_id == article_id)
        facts = query.offset(skip).limit(limit).all()
        
        # Add the article title and fragment position to each fact
        for fact in facts:
            fact.article_title = fact.source_fragment.article.title
            # Fragment position from the position field, with a fallback
            if hasattr(fact.source_fragment, 'position') and fact.source_fragment.position:
                fact.fragment_position = fact.source_fragment.position
            else:
                # Fallback: derive the position from the fragment ID within the article
                fragment_position = self.db.query(FragmentModel).filter(
                    FragmentModel.article_id == fact.source_fragment.article_id,
                    FragmentModel.id <= fact.source_fragment.id
                ).count()
                fact.fragment_position = fragment_position
            
        return facts
    
    def get_fact(self, fact_id: int) -> Optional[FactModel]:
        """Returns a fact by ID
        
        Args:
            fact_id: ID faktu
            
        Returns:
            The fact, or None if not found
        """
        return self.db.query(FactModel).filter(FactModel.id == fact_id).first()
    
    def create_fact(self, fact_data: Dict[str, Any]) -> FactModel:
        """Creates a new fact
        
        Args:
            fact_data: Fact data
            
        Returns:
            The created fact
        """
        # Remove entity_ids from fact_data before creating the fact
        entity_ids = fact_data.pop("entity_ids", [])
        subject_id = fact_data.pop("subject_id", None)
        object_id = fact_data.pop("object_id", None)
        
        fact = FactModel(**fact_data)
        
        # Attach the entities to the fact
        if entity_ids:
            for entity_id in entity_ids:
                entity = self.get_entity(entity_id)
                if entity:
                    fact.entities.append(entity)
        
        if subject_id:
            subject = self.get_entity(subject_id)
            if subject:
                fact.subject = subject
        
        if object_id:
            object_entity = self.get_entity(object_id)
            if object_entity:
                fact.object = object_entity
        
        self.db.add(fact)
        self.db.commit()
        self.db.refresh(fact)
        return fact
    
    def update_fact(self, fact_id: int, fact_data: Dict[str, Any]) -> Optional[FactModel]:
        """Updates a fact
        
        Args:
            fact_id: ID faktu
            fact_data: Fact fields to update
            
        Returns:
            The updated fact, or None if not found
        """
        fact = self.get_fact(fact_id)
        if not fact:
            return None
        
        # Entities
        subject_id = fact_data.pop("subject_id", None)
        object_id = fact_data.pop("object_id", None)
        
        if subject_id:
            subject = self.get_entity(subject_id)
            if subject:
                fact.subject = subject
        
        if object_id:
            object_entity = self.get_entity(object_id)
            if object_entity:
                fact.object = object_entity
        
        # Remaining fields
        for key, value in fact_data.items():
            setattr(fact, key, value)
        
        self.db.commit()
        self.db.refresh(fact)
        return fact
    
    def delete_fact(self, fact_id: int) -> bool:
        """Deletes a fact
        
        Args:
            fact_id: ID faktu
            
        Returns:
            True if deleted, otherwise False
        """
        fact = self.get_fact(fact_id)
        if not fact:
            return False
        
        self.db.delete(fact)
        self.db.commit()
        return True
    
    def get_entities(self, skip: int = 0, limit: int = 100) -> List[EntityModel]:
        """Returns a list of entities
        
        Args:
            skip: Number of entities to skip
            limit: Maximum number of entities to return
            
        Returns:
            List of entities
        """
        return self.db.query(EntityModel).offset(skip).limit(limit).all()
    
    def get_entity(self, entity_id: int) -> Optional[EntityModel]:
        """Returns an entity by ID
        
        Args:
            entity_id: Entity ID
            
        Returns:
            The entity, or None if not found
        """
        return self.db.query(EntityModel).filter(EntityModel.id == entity_id).first()
    
    def create_entity(self, entity_data: Dict[str, Any]) -> EntityModel:
        """Creates a new entity
        
        Args:
            entity_data: Entity data
            
        Returns:
            The created entity
        """
        entity = EntityModel(**entity_data)
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity
    
    def update_entity(self, entity_id: int, entity_data: Dict[str, Any]) -> Optional[EntityModel]:
        """Updates an entity
        
        Args:
            entity_id: Entity ID
            entity_data: Entity fields to update
            
        Returns:
            The updated entity, or None if not found
        """
        entity = self.get_entity(entity_id)
        if not entity:
            return None
        
        for key, value in entity_data.items():
            setattr(entity, key, value)
        
        self.db.commit()
        self.db.refresh(entity)
        return entity
    
    def delete_entity(self, entity_id: int) -> bool:
        """Deletes an entity
        
        Args:
            entity_id: Entity ID
            
        Returns:
            True if deleted, otherwise False
        """
        entity = self.get_entity(entity_id)
        if not entity:
            return False
        
        self.db.delete(entity)
        self.db.commit()
        return True
    
    def merge_entities(self, source_id: int, target_id: int) -> bool:
        """Merges two entities
        
        Args:
            source_id: Source entity ID
            target_id: Target entity ID
            
        Returns:
            True if merged, otherwise False
        """
        source = self.get_entity(source_id)
        target = self.get_entity(target_id)
        
        if not source or not target:
            return False
        
        # Update facts where the source is the subject
        for fact in source.facts_as_subject:
            fact.subject = target
        
        # Update facts where the source is the object
        for fact in source.facts_as_object:
            fact.object = target
        
        # Delete the source entity
        self.db.delete(source)
        self.db.commit()
        return True
    
    def extract_facts_from_fragment(self, fragment_id: int) -> List[FactModel]:
        """Extracts facts from a text fragment
        
        Args:
            fragment_id: Fragment ID
            
        Returns:
            List of extracted facts
        """
        # Calls the extraction pipeline
        # for the fragment text
        fragment = self.db.query(FragmentModel).filter(FragmentModel.id == fragment_id).first()
        if not fragment or not fragment.content:
            return []

        extractor = get_fact_extractor()
        candidates = extractor.extract(fragment.content)
        if not candidates:
            fragment.facts_extracted = True
            fragment.fact_count = 0
            self.db.commit()
            return []

        logger = logging.getLogger(__name__)
        graph_service = GraphService(self.db)
        created_facts: List[FactModel] = []

        for candidate in candidates:
            fact = self._create_fact_from_candidate(fragment, candidate)
            if not fact:
                continue
            created_facts.append(fact)

            # Create the relation in the graph (SQL backup)
            try:
                relation = graph_service.get_or_create_relation(
                    source_entity_id=fact.entities[0].id,
                    target_entity_id=fact.entities[1].id,
                    relation_type=candidate.relation or "related_to",
                )
                relation.evidence_facts.append(fact)
            except Exception as exc:
                logger.warning("Could not create the graph relation in SQL: %s", exc)

            # Create entities and relations in the SQL graph
            try:
                sql_graph_service = get_sql_graph_service(self.db)
                if sql_graph_service:
                    # Add entities to the SQL graph
                    subject_vertex_id = sql_graph_service.upsert_entity(
                        name=fact.entities[0].name,
                        entity_type=fact.entities[0].type or "UNKNOWN",
                        aliases=None
                    )
                    
                    object_vertex_id = sql_graph_service.upsert_entity(
                        name=fact.entities[1].name,
                        entity_type=fact.entities[1].type or "UNKNOWN",
                        aliases=None
                    )
                    
                    # Add the relation to the SQL graph
                    if subject_vertex_id and object_vertex_id:
                        sql_graph_service.upsert_relation(
                            source_id=subject_vertex_id,
                            target_id=object_vertex_id,
                            relation_type=candidate.relation or "related_to",
                            weight=float(candidate.confidence),
                            evidence_fact_id=fact.id
                        )
                        logger.debug(f"Added relation to the SQL graph: {fact.entities[0].name} -> {fact.entities[1].name}")
                else:
                    logger.warning("SQL graph service is not available")
                
            except Exception as exc:
                logger.warning("Could not create the relation in the SQL graph: %s", exc)

        fragment.facts_extracted = True
        fragment.fact_count = len(created_facts)
        self.db.commit()
        return created_facts

    def _create_fact_from_candidate(self, fragment: FragmentModel, candidate: FactCandidate) -> Optional[FactModel]:
        subject_entity = self._get_or_create_entity(candidate.subject, candidate.subject_type)
        object_entity = self._get_or_create_entity(candidate.object, candidate.object_type)
        if not subject_entity or not object_entity:
            return None

        fact = FactModel(
            content=candidate.text,
            source_fragment_id=fragment.id,
            status="pending",
            confidence=float(candidate.confidence),
        )
        fact.entities.append(subject_entity)
        fact.entities.append(object_entity)
        self.db.add(fact)
        self.db.flush()
        self.db.refresh(fact)
        return fact

    def _get_or_create_entity(self, name: str, entity_type: Optional[str] = None) -> EntityModel:
        name = name.strip()
        if not name:
            raise ValueError("Entity name cannot be empty")

        entity = self.db.query(EntityModel).filter(EntityModel.name == name).first()
        if entity:
            if entity_type and not entity.type:
                entity.type = entity_type
            return entity

        entity = EntityModel(name=name, type=entity_type)
        self.db.add(entity)
        self.db.flush()
        self.db.refresh(entity)
        return entity