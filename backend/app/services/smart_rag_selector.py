"""
Smart RAG selector with cost and performance analysis
"""
import time
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import numpy as np
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

class RAGType(Enum):
    TEXT = "text"
    FACTS = "facts" 
    GRAPH = "graph"
    HYBRID = "hybrid"

@dataclass
class RAGCostProfile:
    """Cost profile for a RAG type"""
    embedding_cost_per_token: float = 0.0001  # Embedding cost
    llm_cost_per_token: float = 0.002        # LLM cost
    vector_search_cost: float = 0.001         # Vector search cost
    sql_query_cost: float = 0.0005           # SQL query cost
    graph_traversal_cost: float = 0.002      # Graph traversal cost
    base_overhead: float = 0.01              # Base cost

@dataclass
class RAGPerformanceProfile:
    """Performance profile for a RAG type"""
    avg_latency_ms: float = 1000.0           # Average latency
    accuracy_score: float = 0.8              # Average accuracy
    context_utilization: float = 0.7         # Wykorzystanie kontekstu
    reliability_score: float = 0.9           # Reliability

@dataclass
class QueryAnalysis:
    """Query analysis"""
    complexity: float = 0.5                  # Complexity (0-1)
    factual_need: float = 0.5                # Need for facts (0-1)
    relational_need: float = 0.5            # Need for relations (0-1)
    semantic_need: float = 0.5               # Need for semantics (0-1)
    expected_tokens: int = 100              # Expected number of tokens
    urgency: float = 0.5                     # Urgency (0-1)

class SmartRAGSelector:
    """Smart RAG selector with cost and performance analysis"""
    
    def __init__(self):
        self.cost_profiles = {
            RAGType.TEXT: RAGCostProfile(
                embedding_cost_per_token=0.0001,
                llm_cost_per_token=0.002,
                vector_search_cost=0.001,
                base_overhead=0.01
            ),
            RAGType.FACTS: RAGCostProfile(
                llm_cost_per_token=0.002,
                sql_query_cost=0.0005,
                base_overhead=0.005
            ),
            RAGType.GRAPH: RAGCostProfile(
                llm_cost_per_token=0.002,
                graph_traversal_cost=0.002,
                base_overhead=0.015
            ),
            RAGType.HYBRID: RAGCostProfile(
                embedding_cost_per_token=0.0001,
                llm_cost_per_token=0.002,
                vector_search_cost=0.001,
                sql_query_cost=0.0005,
                graph_traversal_cost=0.002,
                base_overhead=0.02
            )
        }
        
        self.performance_profiles = {
            RAGType.TEXT: RAGPerformanceProfile(
                avg_latency_ms=800.0,
                accuracy_score=0.75,
                context_utilization=0.8,
                reliability_score=0.95
            ),
            RAGType.FACTS: RAGPerformanceProfile(
                avg_latency_ms=500.0,
                accuracy_score=0.9,
                context_utilization=0.6,
                reliability_score=0.98
            ),
            RAGType.GRAPH: RAGPerformanceProfile(
                avg_latency_ms=2000.0,
                accuracy_score=0.85,
                context_utilization=0.7,
                reliability_score=0.85
            ),
            RAGType.HYBRID: RAGPerformanceProfile(
                avg_latency_ms=1500.0,
                accuracy_score=0.88,
                context_utilization=0.85,
                reliability_score=0.9
            )
        }
        
        # Weights for the factors
        self.weights = {
            'cost': 0.3,           # 30% weight on cost
            'performance': 0.4,     # 40% weight on performance
            'quality': 0.3         # 30% weight on quality
        }
    
    def analyze_query(self, query: str) -> QueryAnalysis:
        """Analyses the query and works out its characteristics"""
        query_lower = query.lower()
        
        # Complexity from length and keywords
        complexity_indicators = ['compare', 'analyse', 'analyze', 'explain', 'why', 'how', 'what if']
        complexity = min(1.0, len(query.split()) / 20.0 + sum(1 for word in complexity_indicators if word in query_lower) * 0.2)
        
        # Need for facts
        factual_indicators = ['how many', 'how much', 'when', 'where', 'who', 'which', 'true', 'fact']
        factual_need = min(1.0, sum(1 for word in factual_indicators if word in query_lower) * 0.3)
        
        # Need for relations
        relational_indicators = ['relationship', 'relation', 'connection', 'influence', 'impact', 'dependency', 'correlation']
        relational_need = min(1.0, sum(1 for word in relational_indicators if word in query_lower) * 0.4)
        
        # Need for semantics
        semantic_indicators = ['meaning', 'definition', 'describe', 'description', 'characteristics', 'features']
        semantic_need = min(1.0, sum(1 for word in semantic_indicators if word in query_lower) * 0.3)
        
        # Estimated number of tokens
        expected_tokens = max(50, len(query.split()) * 3)
        
        # Urgency
        urgency_indicators = ['urgent', 'quickly', 'immediately', 'asap']
        urgency = min(1.0, sum(1 for word in urgency_indicators if word in query_lower) * 0.5)
        
        return QueryAnalysis(
            complexity=complexity,
            factual_need=factual_need,
            relational_need=relational_need,
            semantic_need=semantic_need,
            expected_tokens=expected_tokens,
            urgency=urgency
        )
    
    def calculate_cost(self, rag_type: RAGType, query_analysis: QueryAnalysis) -> float:
        """Computes the expected cost for a RAG type"""
        profile = self.cost_profiles[rag_type]
        
        # Embedding cost (if needed)
        embedding_cost = profile.embedding_cost_per_token * query_analysis.expected_tokens
        
        # Search cost
        search_cost = 0.0
        if rag_type in [RAGType.TEXT, RAGType.HYBRID]:
            search_cost += profile.vector_search_cost
        if rag_type in [RAGType.FACTS, RAGType.HYBRID]:
            search_cost += profile.sql_query_cost
        if rag_type in [RAGType.GRAPH, RAGType.HYBRID]:
            search_cost += profile.graph_traversal_cost
        
        # LLM cost (depends on complexity)
        llm_cost = profile.llm_cost_per_token * query_analysis.expected_tokens * (1 + query_analysis.complexity)
        
        total_cost = embedding_cost + search_cost + llm_cost + profile.base_overhead
        
        return total_cost
    
    def calculate_performance_score(self, rag_type: RAGType, query_analysis: QueryAnalysis) -> float:
        """Computes the performance score for a RAG type"""
        profile = self.performance_profiles[rag_type]
        
        # Score bazowy
        base_score = (
            profile.accuracy_score * 0.4 +
            profile.context_utilization * 0.3 +
            profile.reliability_score * 0.3
        )
        
        # Modifiers from the query analysis
        modifiers = 1.0
        
        # Prefer FactRAG when the query needs facts
        if rag_type == RAGType.FACTS and query_analysis.factual_need > 0.7:
            modifiers += 0.2
        
        # Prefer GraphRAG when the query needs relations
        if rag_type == RAGType.GRAPH and query_analysis.relational_need > 0.7:
            modifiers += 0.2
        
        # Prefer TextRAG when the query needs semantics
        if rag_type == RAGType.TEXT and query_analysis.semantic_need > 0.7:
            modifiers += 0.2
        
        # Prefer faster options for urgent queries
        if query_analysis.urgency > 0.7:
            if profile.avg_latency_ms < 1000:
                modifiers += 0.1
            else:
                modifiers -= 0.1
        
        return min(1.0, base_score * modifiers)
    
    def select_optimal_rag(self, query: str, budget_limit: Optional[float] = None) -> Tuple[RAGType, Dict[str, Any]]:
        """Picks the best RAG type from the query analysis and constraints"""
        query_analysis = self.analyze_query(query)
        
        # Score each RAG type
        scores = {}
        costs = {}
        
        for rag_type in RAGType:
            cost = self.calculate_cost(rag_type, query_analysis)
            performance = self.calculate_performance_score(rag_type, query_analysis)
            
            # Check budget constraints
            if budget_limit and cost > budget_limit:
                continue
            
            # Normalise cost (lower cost = higher score)
            cost_score = 1.0 / (1.0 + cost)
            
            # Final score
            final_score = (
                cost_score * self.weights['cost'] +
                performance * self.weights['performance'] +
                performance * self.weights['quality']  # Quality = performance
            )
            
            scores[rag_type] = final_score
            costs[rag_type] = cost
        
        if not scores:
            # If every option is over budget, pick the cheapest
            best_rag = min(costs.keys(), key=lambda x: costs[x])
            logger.warning(f"All options exceed the budget. Picked the cheapest: {best_rag.value}")
        else:
            # Pick the option with the highest score
            best_rag = max(scores.keys(), key=lambda x: scores[x])
        
        # Decision details
        decision_details = {
            'selected_rag': best_rag.value,
            'query_analysis': {
                'complexity': query_analysis.complexity,
                'factual_need': query_analysis.factual_need,
                'relational_need': query_analysis.relational_need,
                'semantic_need': query_analysis.semantic_need,
                'expected_tokens': query_analysis.expected_tokens,
                'urgency': query_analysis.urgency
            },
            'cost_analysis': {
                'selected_cost': costs.get(best_rag, 0.0),
                'budget_limit': budget_limit,
                'all_costs': {rag.value: cost for rag, cost in costs.items()}
            },
            'performance_analysis': {
                'selected_score': scores.get(best_rag, 0.0),
                'all_scores': {rag.value: score for rag, score in scores.items()}
            },
            'reasoning': self._generate_reasoning(best_rag, query_analysis, costs, scores)
        }
        
        return best_rag, decision_details
    
    def _generate_reasoning(self, selected_rag: RAGType, query_analysis: QueryAnalysis, 
                          costs: Dict[RAGType, float], scores: Dict[RAGType, float]) -> str:
        """Explains the decision"""
        reasons = []
        
        if selected_rag == RAGType.TEXT:
            reasons.append("Picked TextRAG for semantic search")
        elif selected_rag == RAGType.FACTS:
            reasons.append("Picked FactRAG for factual queries")
        elif selected_rag == RAGType.GRAPH:
            reasons.append("Picked GraphRAG for relationship analysis")
        elif selected_rag == RAGType.HYBRID:
            reasons.append("Picked HybridRAG for a full analysis")
        
        if query_analysis.factual_need > 0.7:
            reasons.append(f"The query needs facts (score: {query_analysis.factual_need:.2f})")
        if query_analysis.relational_need > 0.7:
            reasons.append(f"The query needs relationship analysis (score: {query_analysis.relational_need:.2f})")
        if query_analysis.urgency > 0.7:
            reasons.append(f"The query is urgent (score: {query_analysis.urgency:.2f})")
        
        cost = costs.get(selected_rag, 0.0)
        reasons.append(f"Expected cost: {cost:.4f}")
        
        return "; ".join(reasons)
    
    def get_rag_recommendations(self, query: str) -> List[Dict[str, Any]]:
        """Returns recommendations for every RAG type"""
        query_analysis = self.analyze_query(query)
        recommendations = []
        
        for rag_type in RAGType:
            cost = self.calculate_cost(rag_type, query_analysis)
            performance = self.calculate_performance_score(rag_type, query_analysis)
            
            recommendations.append({
                'rag_type': rag_type.value,
                'cost': cost,
                'performance_score': performance,
                'latency_ms': self.performance_profiles[rag_type].avg_latency_ms,
                'accuracy': self.performance_profiles[rag_type].accuracy_score,
                'suitable_for': self._get_suitability_description(rag_type, query_analysis)
            })
        
        return sorted(recommendations, key=lambda x: x['performance'], reverse=True)
    
    def _get_suitability_description(self, rag_type: RAGType, query_analysis: QueryAnalysis) -> str:
        """Describes how well a RAG type suits the query"""
        if rag_type == RAGType.TEXT:
            return "Ideal for semantic and descriptive queries"
        elif rag_type == RAGType.FACTS:
            return "Best for factual queries and specific data"
        elif rag_type == RAGType.GRAPH:
            return "Good for relationship analysis and complex dependencies"
        elif rag_type == RAGType.HYBRID:
            return "Full analysis that combines every approach"
    
    def update_performance_metrics(self, rag_type: RAGType, actual_latency: float, 
                                 actual_cost: float, quality_score: float):
        """Updates performance metrics from real results"""
        # Learns from real data
        profile = self.performance_profiles[rag_type]
        
        # Exponential smoothing
        alpha = 0.1
        profile.avg_latency_ms = (1 - alpha) * profile.avg_latency_ms + alpha * actual_latency
        profile.accuracy_score = (1 - alpha) * profile.accuracy_score + alpha * quality_score
        
        logger.info(f"Updated metrics for {rag_type.value}: latency={profile.avg_latency_ms:.1f}ms, accuracy={profile.accuracy_score:.3f}")
