from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.db.database_models import SearchQuery as SearchQueryModel
from app.rag.factory import RAGPolicyFactory
from app.rag.settings import RAGSettings
from app.services.policy_selector import PolicySelector

class SearchService:
    """Search service built on RAG
    
    Runs searches with the different RAG policies.
    """
    
    def __init__(self, db: Session):
        """Inicjalizacja serwisu
        
        Args:
            db: Database session
        """
        self.db = db
        self.policy_factory = RAGPolicyFactory()
    
    def search(self, query: str, policy_type: str = "text", params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Searches with the selected RAG policy
        
        Args:
            query: User query
            policy_type: Policy type (text, facts, graph)
            params: Dodatkowe parametry wyszukiwania
            
        Returns:
            Search results
        """
        params = params or {}
        overrides = params.get("settings") if isinstance(params, dict) else None
        config = RAGSettings.from_overrides(overrides)

        # Automatic policy selection mode
        policy_selection_info: Optional[Dict[str, Any]] = None
        effective_policy_type = policy_type
        if policy_type == "auto":
            selector = PolicySelector()
            threshold = 0.6
            if isinstance(params, dict):
                threshold = float(params.get("auto_confidence_threshold", threshold))
            selected_policy, confidence, all_scores = selector.select_policy(query, threshold)
            explanation = selector.get_policy_explanation(selected_policy, confidence, all_scores)
            policy_selection_info = {
                "selected_policy": selected_policy,
                "confidence": confidence,
                "all_scores": all_scores,
                "explanation": explanation,
                "auto_selected": True,
            }
            effective_policy_type = selected_policy

        policy = self.policy_factory.create_policy(effective_policy_type, config=config)

        effective_limit = params.get("limit") if isinstance(params, dict) else None
        search_context = policy.search(query, db=self.db, limit=effective_limit)
        search_context.setdefault("applied_settings", config.to_dict())

        response_data = policy.generate_response(query, search_context)
        search_context["generation_time"] = response_data.get("elapsed_time", 0.0)

        justification = policy.get_justification(search_context)
        metrics = policy.get_metrics(query, response_data["response"], search_context)

        # Save the query in the history
        search_query = SearchQueryModel(
            query=query,
            policy=effective_policy_type,
            response=response_data["response"],
            context=search_context,
            metrics=metrics
        )
        self.db.add(search_query)
        self.db.commit()
        self.db.refresh(search_query)
        
        # Return the results
        result: Dict[str, Any] = {
            "query": query,
            "policy_type": effective_policy_type,
            "response": response_data["response"],
            "response_details": response_data,
            "justification": justification,
            "context": search_context,
            "metrics": metrics,
            "search_id": search_query.id,
        }

        if policy_selection_info:
            result["policy_selection"] = policy_selection_info

        return result
    
    def get_available_policies(self) -> List[Dict[str, Any]]:
        """Returns the available RAG policies
        
        Returns:
            List of available policies
        """
        return [
            {
                "id": "auto",
                "name": "AutoRAG",
                "description": "Picks a policy automatically from the query (heuristics)",
            },
            {
                "id": "text",
                "name": "TextRAG",
                "description": "Standard RAG policy that uses text fragments as context."
            },
            {
                "id": "facts",
                "name": "FactRAG",
                "description": "RAG policy that uses extracted facts as context."
            },
            {
                "id": "graph",
                "name": "GraphRAG",
                "description": "RAG policy that uses the knowledge graph as context."
            },
            {
                "id": "hybrid",
                "name": "HybridRAG",
                "description": "RAG policy that combines TextRAG, FactRAG and GraphRAG (late fusion)."
            },
            {
                "id": "smart_hybrid",
                "name": "SmartHybridRAG",
                "description": "Smart RAG that picks a strategy from a cost and performance analysis."
            }
        ]
    
    def get_search_history(self, skip: int = 0, limit: int = 100) -> List[SearchQueryModel]:
        """Returns the search history
        
        Args:
            skip: Number of queries to skip
            limit: Maximum number of queries to return
            
        Returns:
            List of queries
        """
        return self.db.query(SearchQueryModel).order_by(SearchQueryModel.created_at.desc()).offset(skip).limit(limit).all()
    
    def get_search_query(self, search_id: int) -> Optional[SearchQueryModel]:
        """Returns a query by ID
        
        Args:
            search_id: Query ID
            
        Returns:
            The query, or None if not found
        """
        return self.db.query(SearchQueryModel).filter(SearchQueryModel.id == search_id).first()
    
    def get_search_details(self, search_id: int) -> Optional[SearchQueryModel]:
        """Returns search details (alias for get_search_query)
        
        Args:
            search_id: ID wyszukiwania
            
        Returns:
            The search, or None
        """
        return self.get_search_query(search_id)
