from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from sqlalchemy.orm import Session
from app.db.models import Fact, Entity  # Pydantic models for response
from app.db.models import Fact as FactModel, Entity as EntityModel  # SQLAlchemy models
from app.services.fact_service import FactService
from app.db.database import get_db

router = APIRouter()

def get_fact_service(db: Session = Depends(get_db)) -> FactService:
    return FactService(db)

@router.get("/facts", response_model=List[Fact])
async def get_facts(
    skip: int = 0, 
    limit: int = 100, 
    status: Optional[str] = None,
    article_id: Optional[int] = None,
    entity_id: Optional[int] = None,
    service: FactService = Depends(get_fact_service)
):
    """Lists facts with optional filters"""
    return service.get_facts(skip=skip, limit=limit, article_id=article_id)

@router.post("/facts", response_model=Fact)
async def create_fact(
    content: str,
    source_fragment_id: int,
    status: str = "pending",
    entity_ids: List[int] = [],
    service: FactService = Depends(get_fact_service)
):
    """Adds a fact"""
    fact_data = {
        "content": content,
        "source_fragment_id": source_fragment_id,
        "status": status,
        "entity_ids": entity_ids
    }
    return service.create_fact(fact_data=fact_data)

@router.get("/facts/{fact_id}", response_model=Fact)
async def get_fact(fact_id: int, service: FactService = Depends(get_fact_service)):
    """Returns fact details"""
    fact = service.get_fact(fact_id=fact_id)
    if not fact:
        raise HTTPException(status_code=404, detail="Fact not found")
    return fact

@router.put("/facts/{fact_id}", response_model=Fact)
async def update_fact(
    fact_id: int,
    content: Optional[str] = None,
    status: Optional[str] = None,
    entity_ids: List[int] = [],
    service: FactService = Depends(get_fact_service)
):
    """Updates a fact"""
    fact = service.update_fact(fact_id=fact_id, content=content, status=status, entity_ids=entity_ids)
    if not fact:
        raise HTTPException(status_code=404, detail="Fact not found")
    return fact

@router.delete("/facts/{fact_id}")
async def delete_fact(fact_id: int, service: FactService = Depends(get_fact_service)):
    """Deletes a fact"""
    success = service.delete_fact(fact_id=fact_id)
    if not success:
        raise HTTPException(status_code=404, detail="Fact not found")
    return {"message": "Fact deleted"}

# Entity endpoints
@router.get("/entities", response_model=List[Entity])
async def get_entities(
    skip: int = 0, 
    limit: int = 100, 
    name: Optional[str] = None,
    service: FactService = Depends(get_fact_service)
):
    """Lists entities with optional filters"""
    return service.get_entities(skip=skip, limit=limit)

@router.post("/entities", response_model=Entity)
async def create_entity(
    name: str,
    aliases: List[str] = [],
    type: Optional[str] = None,
    service: FactService = Depends(get_fact_service)
):
    """Adds an entity"""
    entity_data = {
        "name": name,
        "aliases": aliases,
        "type": type
    }
    return service.create_entity(entity_data=entity_data)

@router.get("/entities/{entity_id}", response_model=Entity)
async def get_entity(entity_id: int, service: FactService = Depends(get_fact_service)):
    """Returns entity details"""
    entity = service.get_entity(entity_id=entity_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    return entity

@router.put("/entities/{entity_id}", response_model=Entity)
async def update_entity(
    entity_id: int,
    name: Optional[str] = None,
    aliases: List[str] = [],
    type: Optional[str] = None,
    service: FactService = Depends(get_fact_service)
):
    """Updates an entity"""
    entity = service.update_entity(entity_id=entity_id, name=name, aliases=aliases, type=type)
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    return entity

@router.delete("/entities/{entity_id}")
async def delete_entity(entity_id: int, service: FactService = Depends(get_fact_service)):
    """Deletes an entity"""
    success = service.delete_entity(entity_id=entity_id)
    if not success:
        raise HTTPException(status_code=404, detail="Entity not found")
    return {"message": "Entity deleted"}

@router.post("/entities/merge")
async def merge_entities(
    source_entity_id: int,
    target_entity_id: int,
    service: FactService = Depends(get_fact_service)
):
    """Merges two entities"""
    success = service.merge_entities(source_entity_id=source_entity_id, target_entity_id=target_entity_id)
    if not success:
        raise HTTPException(status_code=404, detail="One of the entities was not found")
    return {"message": "Entities merged"}

@router.post("/extract-facts")
async def extract_facts_from_fragment(
    fragment_id: int,
    service: FactService = Depends(get_fact_service)
):
    """Extracts facts from a fragment"""
    facts = service.extract_facts_from_fragment(fragment_id=fragment_id)
    if facts is None:
        raise HTTPException(status_code=404, detail="Fragment not found")
    return {"facts": facts}