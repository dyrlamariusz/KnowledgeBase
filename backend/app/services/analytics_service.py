from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime, timedelta
from app.db.models import SearchQueryModel, ArticleModel, FragmentModel, FactModel, EntityModel, RelationModel  # SQLAlchemy models
from app.db.database import get_db

class AnalyticsService:
    """Service for data analysis and metrics
    
    This class analyses data and computes metrics.
    """
    
    def __init__(self, db: Session):
        """Inicjalizacja serwisu
        
        Args:
            db: Database session
        """
        self.db = db
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Returns dashboard data
        
        Returns:
            Dashboard data
        """
        # Number of articles
        article_count = self.db.query(func.count(ArticleModel.id)).scalar() or 0
        
        # Number of fragments
        fragment_count = self.db.query(func.count(FragmentModel.id)).scalar() or 0
        
        # Number of facts
        fact_count = self.db.query(func.count(FactModel.id)).scalar() or 0
        
        # Number of entities
        entity_count = self.db.query(func.count(EntityModel.id)).scalar() or 0
        
        # Number of relations
        relation_count = self.db.query(func.count(RelationModel.id)).scalar() or 0
        
        # Number of queries
        query_count = self.db.query(func.count(SearchQueryModel.id)).scalar() or 0
        
        # Number of queries per policy
        policy_counts = self.db.query(
            SearchQueryModel.policy,
            func.count(SearchQueryModel.id).label('count')
        ).group_by(SearchQueryModel.policy).all()
        
        policy_data = {}
        for policy_type, count in policy_counts:
            policy_data[policy_type] = count
        
        return {
            "article_count": article_count,
            "fragment_count": fragment_count,
            "fact_count": fact_count,
            "entity_count": entity_count,
            "relation_count": relation_count,
            "query_count": query_count,
            "policy_data": policy_data
        }
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Returns system metrics
        
        Returns:
            Metryki systemu
        """
        # A full implementation would compute these metrics
        # Sample values for the demo
        
        # Quality metrics
        quality_metrics = {
            "relevance": 0.85,  # Answer relevance
            "hallucination": 0.12,  # Poziom halucynacji
            "factual_accuracy": 0.92  # Factual accuracy
        }
        
        # Performance metrics
        performance_metrics = {
            "avg_search_time": 0.35,  # Average search time
            "avg_generation_time": 0.42,  # Average generation time
            "avg_total_time": 0.77,  # Average total time
            "queries_per_minute": 78  # Queries per minute
        }
        
        # Cost metrics
        cost_metrics = {
            "avg_tokens_per_query": 320,  # Average tokens per query
            "avg_cost_per_query": 0.0064,  # Average cost per query
            "total_cost": 12.80  # Total cost
        }
        
        return {
            "quality": quality_metrics,
            "performance": performance_metrics,
            "cost": cost_metrics
        }
    
    def get_metrics(self, start_date: Optional[str] = None, end_date: Optional[str] = None, policy: Optional[str] = None) -> Dict[str, Any]:
        """Returns system metrics
        
        Args:
            start_date: Start date
            end_date: End date
            policy: Policy type
            
        Returns:
            Metryki systemu
        """
        return self.get_system_metrics()
    
    def get_quality_metrics(self, start_date: Optional[str] = None, end_date: Optional[str] = None, policy: Optional[str] = None) -> Dict[str, Any]:
        """Returns answer quality metrics
        
        Args:
            start_date: Start date
            end_date: End date
            policy: Policy type
            
        Returns:
            Quality metrics
        """
        return {
            "relevance": 0.85,  # Answer relevance
            "hallucination": 0.12,  # Poziom halucynacji
            "factual_accuracy": 0.92  # Factual accuracy
        }
    
    def get_performance_metrics(self, start_date: Optional[str] = None, end_date: Optional[str] = None, policy: Optional[str] = None) -> Dict[str, Any]:
        """Returns performance metrics
        
        Args:
            start_date: Start date
            end_date: End date
            policy: Policy type
            
        Returns:
            Performance metrics
        """
        return {
            "avg_search_time": 0.35,  # Average search time
            "avg_generation_time": 0.42,  # Average generation time
            "avg_total_time": 0.77,  # Average total time
            "queries_per_minute": 78  # Queries per minute
        }
    
    def get_cost_metrics(self, start_date: Optional[str] = None, end_date: Optional[str] = None, policy: Optional[str] = None) -> Dict[str, Any]:
        """Returns cost metrics
        
        Args:
            start_date: Start date
            end_date: End date
            policy: Policy type
            
        Returns:
            Cost metrics
        """
        return {
            "avg_tokens_per_query": 320,  # Average tokens per query
            "avg_cost_per_query": 0.0064,  # Average cost per query
            "total_cost": 12.80  # Total cost
        }

    def compare_policies(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict[str, Any]:
        """Compares RAG policies
        
        Returns:
            Policy comparison
        """
        # A full implementation would compute metrics for each policy
        # Sample values for the demo
        
        # TextRAG metrics
        text_rag_metrics = {
            "relevance": 0.80,
            "hallucination": 0.15,
            "factual_accuracy": 0.85,
            "avg_search_time": 0.25,
            "avg_generation_time": 0.45,
            "avg_total_time": 0.70,
            "avg_tokens_per_query": 350,
            "avg_cost_per_query": 0.0070
        }
        
        # FactRAG metrics
        fact_rag_metrics = {
            "relevance": 0.85,
            "hallucination": 0.10,
            "factual_accuracy": 0.90,
            "avg_search_time": 0.35,
            "avg_generation_time": 0.30,
            "avg_total_time": 0.65,
            "avg_tokens_per_query": 280,
            "avg_cost_per_query": 0.0056
        }
        
        # GraphRAG metrics
        graph_rag_metrics = {
            "relevance": 0.90,
            "hallucination": 0.08,
            "factual_accuracy": 0.95,
            "avg_search_time": 0.40,
            "avg_generation_time": 0.35,
            "avg_total_time": 0.75,
            "avg_tokens_per_query": 300,
            "avg_cost_per_query": 0.0060
        }
        
        return {
            "text": text_rag_metrics,
            "facts": fact_rag_metrics,
            "graph": graph_rag_metrics
        }