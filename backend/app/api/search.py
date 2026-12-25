from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.db.database import get_db
from app.rag.settings import RAGSettings
from app.services.policy_selector import PolicySelector
from app.services.search_service import SearchService

class AutoSearchRequest(BaseModel):
    query: str
    confidence_threshold: float = 0.6
    limit: int = 5
    settings: Optional[Dict[str, Any]] = None

class SearchRequest(BaseModel):
    query: str
    policy: str = "text"
    limit: int = 5
    settings: Optional[Dict[str, Any]] = None

class SmartSearchRequest(BaseModel):
    query: str
    budget_limit: Optional[float] = None
    quality_threshold: Optional[float] = None
    limit: int = 5
    settings: Optional[Dict[str, Any]] = None

class AnalyzeRequest(BaseModel):
    query: str

router = APIRouter()

def get_search_service(db: Session = Depends(get_db)) -> SearchService:
    return SearchService(db)

def get_policy_selector() -> PolicySelector:
    return PolicySelector()

@router.post("/auto", response_model=Dict[str, Any])
async def auto_search(
    request: AutoSearchRequest,
    service: SearchService = Depends(get_search_service),
    policy_selector: PolicySelector = Depends(get_policy_selector)
):
    """Searches with automatic RAG policy selection"""
    # Delegate to SearchService with policy="auto" and pass the threshold as a parameter
    params: Dict[str, Any] = {"limit": request.limit, "auto_confidence_threshold": request.confidence_threshold}
    if request.settings:
        params["settings"] = request.settings

    result = service.search(
        query=request.query,
        policy_type="auto",
        params=params,
    )
    return result

@router.post("/", response_model=Dict[str, Any])
async def search(
    request: SearchRequest,
    service: SearchService = Depends(get_search_service)
):
    """Searches with the selected RAG policy"""
    if request.policy not in ["text", "facts", "graph", "hybrid", "smart_hybrid", "auto"]:
        raise HTTPException(status_code=400, detail="Invalid search policy")
    
    params: Dict[str, Any] = {"limit": request.limit}
    if request.settings:
        params["settings"] = request.settings

    result = service.search(query=request.query, policy_type=request.policy, params=params)
    return result

@router.post("/smart", response_model=Dict[str, Any])
async def smart_search(
    request: SmartSearchRequest,
    service: SearchService = Depends(get_search_service)
):
    """Smart search with automatic RAG strategy selection"""
    params: Dict[str, Any] = {"limit": request.limit}
    if request.settings:
        params["settings"] = request.settings
    
    # Use SmartHybridRAG
    result = service.search(
        query=request.query,
        policy_type="smart_hybrid",
        params=params
    )
    
    # Add budget and quality hints when provided
    if request.budget_limit is not None:
        result["budget_limit"] = request.budget_limit
    if request.quality_threshold is not None:
        result["quality_threshold"] = request.quality_threshold
    
    return result

@router.post("/analyze", response_model=Dict[str, Any])
async def analyze_query(
    request: AnalyzeRequest,
    policy_selector: PolicySelector = Depends(get_policy_selector)
):
    """Analyses a query and recommends policies without running the search"""
    
    selected_policy, confidence, all_scores = policy_selector.select_policy(request.query)
    
    return {
        "query": request.query,
        "recommended_policy": selected_policy,
        "confidence": confidence,
        "all_scores": all_scores,
        "explanation": policy_selector.get_policy_explanation(selected_policy, confidence, all_scores),
        "policy_details": {
            "text": {
                "score": all_scores.get("text", 0.0),
                "description": "Best for descriptive questions and explanations"
            },
            "facts": {
                "score": all_scores.get("facts", 0.0),
                "description": "Best for questions about specific facts and figures"
            },
            "graph": {
                "score": all_scores.get("graph", 0.0),
                "description": "Best for questions about relationships and connections"
            }
        }
    }

@router.get("/policies")
async def get_available_policies():
    """Lists the available search policies"""
    return {
        "policies": [
            {
                "id": "auto",
                "name": "AutoRAG",
                "description": "Picks a policy automatically from the query (heuristics)"
            },
            {
                "id": "text",
                "name": "TextRAG",
                "description": "Standard mode: retrieves matching text fragments"
            },
            {
                "id": "facts",
                "name": "FactRAG",
                "description": "Fact-based mode: retrieves structured facts"
            },
            {
                "id": "graph",
                "name": "GraphRAG",
                "description": "Graph mode: uses relationships between entities"
            },
            {
                "id": "hybrid",
                "name": "HybrydRAG",
                "description": "Combines TextRAG, FactRAG and GraphRAG results with late fusion"
            }
        ]
    }


@router.get("/settings/defaults", response_model=Dict[str, Any])
async def get_default_rag_settings() -> Dict[str, Any]:
    """Returns the default RAG policy configuration."""
    return RAGSettings().to_dict()

@router.get("/history", response_model=List[Dict[str, Any]])
async def get_search_history(
    skip: int = 0,
    limit: int = 20,
    service: SearchService = Depends(get_search_service)
):
    """Returns the search history"""
    return service.get_search_history(skip=skip, limit=limit)

@router.get("/history/{search_id}", response_model=Dict[str, Any])
async def get_search_details(search_id: int, service: SearchService = Depends(get_search_service)):
    """Returns search details"""
    search = service.get_search_details(search_id=search_id)
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")
    return search