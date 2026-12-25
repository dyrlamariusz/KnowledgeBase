from typing import List, Dict, Any, Optional

from sqlalchemy.orm import Session

from app.db.database_models import Entity as EntityModel, Relation as RelationModel

class GraphService:
    """Service for managing the knowledge graph
    
    Handles operations on the knowledge graph.
    """
    
    def __init__(self, db: Session):
        """Inicjalizacja serwisu
        
        Args:
            db: Database session
        """
        self.db = db
    
    def get_relations(self, skip: int = 0, limit: int = 100, source_entity_id: Optional[int] = None, target_entity_id: Optional[int] = None, relation_type: Optional[str] = None) -> List[RelationModel]:
        """
        Returns relations from the database.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            source_entity_id: Optional filter by source entity ID
            target_entity_id: Optional filter by target entity ID
            relation_type: Optional filter by relation type
            
        Returns:
            List[Relation]: List of relations
        """
        query = self.db.query(RelationModel)
        
        if source_entity_id:
            query = query.filter(RelationModel.source_entity_id == source_entity_id)
        if target_entity_id:
            query = query.filter(RelationModel.target_entity_id == target_entity_id)
        if relation_type:
            query = query.filter(RelationModel.relation_type == relation_type)
            
        return query.offset(skip).limit(limit).all()

    def get_relation(self, relation_id: int) -> Optional[RelationModel]:
        """
        Returns a relation by ID.
        
        Args:
            relation_id: Relation ID
            
        Returns:
            Optional[Relation]: The relation, or None if not found
        """
        return self.db.query(RelationModel).filter(RelationModel.id == relation_id).first()

    def create_relation(self, relation_data: Dict[str, Any]) -> RelationModel:
        """
        Creates a new relation in the database.
        
        Args:
            relation_data: Relation data
            
        Returns:
            Relation: The created relation
        """
        # Check that the source and target entities exist
        source_id = relation_data.get("source_entity_id")
        target_id = relation_data.get("target_entity_id")
        
        if not source_id or not target_id:
            raise ValueError("source_entity_id and target_entity_id are required")
        
        source = self.db.query(EntityModel).filter(EntityModel.id == source_id).first()
        target = self.db.query(EntityModel).filter(EntityModel.id == target_id).first()
        
        if not source or not target:
            raise ValueError("One or both entities do not exist")
        
        relation = RelationModel(**relation_data)
        relation.source = source
        relation.target = target
        
        self.db.add(relation)
        self.db.commit()
        self.db.refresh(relation)
        return relation

    def get_or_create_relation(self, source_entity_id: int, target_entity_id: int, relation_type: str) -> RelationModel:
        relation = (
            self.db.query(RelationModel)
            .filter(
                RelationModel.source_entity_id == source_entity_id,
                RelationModel.target_entity_id == target_entity_id,
                RelationModel.relation_type == relation_type,
            )
            .first()
        )
        if relation:
            return relation

        relation_data = {
            "source_entity_id": source_entity_id,
            "target_entity_id": target_entity_id,
            "relation_type": relation_type,
            "weight": 1.0,
        }
        return self.create_relation(relation_data)

    def update_relation(self, relation_id: int, relation_data: Dict[str, Any]) -> Optional[RelationModel]:
        """
        Updates an existing relation.
        
        Args:
            relation_id: ID of the relation to update
            relation_data: New relation data
            
        Returns:
            Optional[Relation]: The updated relation, or None if not found
        """
        relation = self.get_relation(relation_id)
        if not relation:
            return None
        
        # Check that the new entities exist (if given)
        source_id = relation_data.get("source_entity_id")
        if source_id:
            source = self.db.query(EntityModel).filter(EntityModel.id == source_id).first()
            if source:
                relation.source = source
        
        target_id = relation_data.get("target_entity_id")
        if target_id:
            target = self.db.query(EntityModel).filter(EntityModel.id == target_id).first()
            if target:
                relation.target = target
        
        # Remaining fields
        for key, value in relation_data.items():
            if key not in ["source_entity_id", "target_entity_id"] and hasattr(relation, key):
                setattr(relation, key, value)
        
        self.db.commit()
        self.db.refresh(relation)
        return relation
    
    def delete_relation(self, relation_id: int) -> bool:
        """Deletes a relation
        
        Args:
            relation_id: Relation ID
            
        Returns:
            True if deleted, otherwise False
        """
        relation = self.get_relation(relation_id)
        if not relation:
            return False
        
        self.db.delete(relation)
        self.db.commit()
        return True
    
    def get_entity_subgraph(self, entity_id: int, depth: int = 1) -> Dict[str, Any]:
        """Returns the subgraph for an entity
        
        Args:
            entity_id: Entity ID
            depth: Subgraph depth
            
        Returns:
            Subgraph as JSON
        """
        # Reads the subgraph from the SQL relations
        # around the given entity
        entity = self.db.query(EntityModel).filter(EntityModel.id == entity_id).first()
        if not entity:
            return {"nodes": [], "edges": []}
        
        # Build the subgraph
        nodes = [{
            "id": entity.id,
            "label": entity.name,
            "type": entity.type
        }]
        
        edges = []
        
        # Outgoing relations
        outgoing_relations = self.db.query(RelationModel).filter(RelationModel.source_entity_id == entity_id).all()
        for relation in outgoing_relations:
            target = relation.target_entity
            nodes.append({
                "id": target.id,
                "label": target.name,
                "type": target.type
            })
            edges.append({
                "id": relation.id,
                "source": entity.id,
                "target": target.id,
                "label": relation.relation_type,
                "weight": relation.weight
            })
        
        # Incoming relations
        incoming_relations = self.db.query(RelationModel).filter(RelationModel.target_entity_id == entity_id).all()
        for relation in incoming_relations:
            source = relation.source_entity
            nodes.append({
                "id": source.id,
                "label": source.name,
                "type": source.type
            })
            edges.append({
                "id": relation.id,
                "source": source.id,
                "target": entity.id,
                "label": relation.relation_type,
                "weight": relation.weight
            })
        
        # Remove duplicates
        unique_nodes = {}
        for node in nodes:
            unique_nodes[node["id"]] = node
        
        return {
            "nodes": list(unique_nodes.values()),
            "edges": edges
        }
    
    def find_paths(self, source_id: int, target_id: int, max_depth: int = 3) -> List[Dict[str, Any]]:
        """Finds paths between entities
        
        Args:
            source_id: Source entity ID
            target_id: Target entity ID
            max_depth: Maximum path depth
            
        Returns:
            List of paths
        """
        # A full implementation would query the graph database
        # Sample values for the demo
        source = self.db.query(EntityModel).filter(EntityModel.id == source_id).first()
        target = self.db.query(EntityModel).filter(EntityModel.id == target_id).first()
        
        if not source or not target:
            return []
        
        # Sample paths
        paths = []
        
        # Path 1
        paths.append({
            "path": [
                {"id": source.id, "name": source.name, "type": source.type},
                {"relation": "USES", "id": 1},
                {"id": target.id, "name": target.name, "type": target.type}
            ],
            "weight": 0.9,
            "length": 1
        })
        
        # Path 2 (longer)
        intermediate_entity = self.db.query(EntityModel).filter(EntityModel.id != source_id, EntityModel.id != target_id).first()
        if intermediate_entity:
            paths.append({
                "path": [
                    {"id": source.id, "name": source.name, "type": source.type},
                    {"relation": "ZAWIERA", "id": 2},
                    {"id": intermediate_entity.id, "name": intermediate_entity.name, "type": intermediate_entity.type},
                    {"relation": "IS_PART_OF", "id": 3},
                    {"id": target.id, "name": target.name, "type": target.type}
                ],
                "weight": 0.7,
                "length": 2
            })
        
        return paths
    
    def promote_path_to_justification(self, path_data: Dict[str, Any]) -> bool:
        """Promotes a path to a justification
        
        Args:
            path_data: Path data
            
        Returns:
            True if promoted, otherwise False
        """
        # A full implementation would store the path as a justification
        # Demo: always returns True
        return True
    
    def get_graph_visualization_data(self, limit: int = 100) -> Dict[str, Any]:
        """Returns data for the graph visualisation
        
        Args:
            limit: Maximum number of entities to return
            
        Returns:
            Graph data as JSON
        """
        # A full implementation would query the graph database
        # Sample values for the demo
        entities = self.db.query(EntityModel).limit(limit).all()
        relations = self.db.query(RelationModel).limit(limit).all()
        
        nodes = [{
            "id": entity.id,
            "label": entity.name,
            "type": entity.type
        } for entity in entities]
        
        edges = [{
            "id": relation.id,
            "source": relation.source_entity_id,
            "target": relation.target_entity_id,
            "label": relation.relation_type,
            "weight": relation.weight
        } for relation in relations]
        
        return {
            "nodes": nodes,
            "edges": edges
        }
