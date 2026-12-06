import logging
import re
from enum import Enum
from typing import Dict, List, Tuple

from app.core.config import settings

try:  # Optional import - only when the ML model can be used
    from app.services.policy_router_ml import MLPolicyRouter
except Exception:  # pragma: no cover - fallback where joblib is missing
    MLPolicyRouter = None  # type: ignore


logger = logging.getLogger(__name__)


class PolicyType(str, Enum):
    TEXT = "text"
    FACTS = "facts"
    GRAPH = "graph"
    HYBRID = "hybrid"


DEFAULT_POLICY_ORDER = [
    PolicyType.TEXT.value,
    PolicyType.FACTS.value,
    PolicyType.GRAPH.value,
    PolicyType.HYBRID.value,
]

class PolicySelector:
    """Picks a RAG policy automatically by analysing the query."""
    
    def __init__(self):
        self.mode = (settings.POLICY_ROUTER_MODE or "heuristic").lower().strip()
        self._ml_router = None
        if self.mode == "ml" and MLPolicyRouter is not None:
            model_path = settings.POLICY_ROUTER_MODEL_PATH
            if model_path:
                try:
                    self._ml_router = MLPolicyRouter(model_path)
                    logger.info("PolicySelector: using ML model (%s)", model_path)
                except Exception as exc:  # pragma: no cover - fallback
                    logger.warning("PolicySelector: could not load the ML model (%s) - using heuristics.", exc)
                    self.mode = "heuristic"
            else:
                logger.warning("PolicySelector: POLICY_ROUTER_MODEL_PATH not set - using heuristics")
                self.mode = "heuristic"
        elif self.mode == "ml" and MLPolicyRouter is None:
            logger.warning("PolicySelector: joblib not available - ML mode disabled, using heuristics")
            self.mode = "heuristic"

        # Keywords that hint at each type of question
        self.fact_keywords = [
            # Factoid questions
            "what is", "who is", "who was", "where", "when", "how many", "how much",
            "definition", "meaning", "date", "year", "number", "value", "percent",
            "statistic", "fact", "true", "is it true",

            # Questions about specific information
            "which", "name", "title", "author", "creator", "founder", "president", "director",
            "capital", "area", "population", "inhabitants",

            # Verification questions
            "did", "was it", "true or false", "yes or no", "confirm", "verify"
        ]

        self.graph_keywords = [
            # Relationship questions
            "relationship", "relation", "connection", "connected", "link", "dependency",
            "influence", "impact", "effect", "cause", "consequence",
            "between", "together with", "in the context of",

            # Structures and hierarchies
            "structure", "organization", "hierarchy", "division", "classification",
            "category", "type", "kind", "group", "class", "team",

            # Comparisons
            "compare", "difference", "similarity", "contrast", "versus", "vs",
            "better", "worse", "bigger", "smaller", "faster", "slower",

            # Paths and links
            "path", "how is it connected", "how does it affect", "how are they related"
        ]

        self.text_keywords = [
            # Descriptive questions
            "describe", "explain", "outline", "characterize", "discuss",
            "how does", "how it works", "mechanism",
            "process", "procedure", "method", "technique",

            # Context questions
            "context", "background", "history", "development", "evolution", "origin",
            "source", "basis",

            # Open questions
            "why", "what for", "purpose", "reason", "motive",
            "significance", "role", "function"
        ]

    def analyze_query(self, query: str) -> Dict[str, float]:
        """Analyses the query and returns a probability for each policy."""
        if self._ml_router is not None:
            try:
                ml_scores = self._ml_router.predict_proba(query)
                normalized = self._normalize_scores(ml_scores)
                if normalized:
                    return normalized
            except Exception as exc:  # pragma: no cover - safety fallback
                logger.warning("PolicySelector: ML prediction failed (%s) - using heuristics", exc)

        query_lower = query.lower()
        
        # Initial scores
        scores = {
            PolicyType.TEXT.value: 0.0,
            PolicyType.FACTS.value: 0.0,
            PolicyType.GRAPH.value: 0.0
        }
        
        # Keyword analysis
        fact_score = self._calculate_keyword_score(query_lower, self.fact_keywords)
        graph_score = self._calculate_keyword_score(query_lower, self.graph_keywords)
        text_score = self._calculate_keyword_score(query_lower, self.text_keywords)
        
        # Question structure analysis
        structure_scores = self._analyze_question_structure(query_lower)
        
        # Combine the scores
        scores[PolicyType.FACTS.value] = fact_score * 0.7 + structure_scores['facts'] * 0.3
        scores[PolicyType.GRAPH.value] = graph_score * 0.7 + structure_scores['graph'] * 0.3
        scores[PolicyType.TEXT.value] = text_score * 0.7 + structure_scores['text'] * 0.3
        
        # Normalise
        total_score = sum(scores.values())
        if total_score > 0:
            for policy in scores:
                scores[policy] = scores[policy] / total_score
        else:
            # Default to TextRAG when there is no clear signal
            scores[PolicyType.TEXT.value] = 1.0
        
        return scores
    
    def _calculate_keyword_score(self, query: str, keywords: List[str]) -> float:
        """Scores a query by the keywords it contains."""
        score = 0.0
        query_words = query.split()
        
        for keyword in keywords:
            if keyword in query:
                # Bonus for an exact phrase match
                score += 2.0
            else:
                # Partial credit for individual words of the phrase
                keyword_words = keyword.split()
                matches = sum(1 for word in keyword_words if word in query_words)
                if matches > 0:
                    score += matches / len(keyword_words)
        
        return score
    
    def _analyze_question_structure(self, query: str) -> Dict[str, float]:
        """Scores the grammatical shape of the question."""
        scores = {'facts': 0.0, 'graph': 0.0, 'text': 0.0}
        
        # Closed (yes/no) questions -> FactRAG
        if re.match(r'^(is|are|was|were|did|does|do|has|have|can)\b', query):
            scores['facts'] += 1.0
        
        # Questions about specific values -> FactRAG
        if re.search(r'\b(how many|how much|how long|how high|when|who)\b', query):
            scores['facts'] += 1.0
        
        # "between X and Y" -> GraphRAG
        if re.search(r'\bbetween\b.*\band\b', query):
            scores['graph'] += 1.5
        
        # Comparisons -> GraphRAG
        if re.search(r'\b(compare|difference|similarity|related)\b', query):
            scores['graph'] += 1.0
        
        # Descriptive questions -> TextRAG
        if re.search(r'\b(describe|explain|how does|why)\b', query):
            scores['text'] += 1.0
        
        # Long questions -> TextRAG
        if len(query.split()) > 10:
            scores['text'] += 0.5
        
        return scores
    
    def select_policy(self, query: str, confidence_threshold: float = 0.6) -> Tuple[str, float, Dict[str, float]]:
        """
        Picks the best policy for the query.

        Args:
            query: The user's question
            confidence_threshold: Minimum confidence for the automatic choice

        Returns:
            (selected_policy, confidence, all_scores)
        """
        scores = self.analyze_query(query)
        
        # Highest-scoring policy
        best_policy = max(scores.keys(), key=lambda k: scores[k])
        confidence = scores.get(best_policy, 0.0)
        
        # Fall back to TextRAG when confidence is low
        if confidence < confidence_threshold:
            fallback = PolicyType.TEXT.value
            confidence = scores.get(fallback, confidence)
            best_policy = fallback
        
        return best_policy, confidence, scores
    
    def get_policy_explanation(self, selected_policy: str, confidence: float, all_scores: Dict[str, float]) -> str:
        """Explains the policy choice in one sentence."""
        
        policy_names = {
            "text": "TextRAG",
            "facts": "FactRAG",
            "graph": "GraphRAG",
            "hybrid": "HybridRAG",
        }
        
        selected_name = policy_names.get(selected_policy, selected_policy)
        
        if confidence >= 0.8:
            confidence_desc = "very high"
        elif confidence >= 0.6:
            confidence_desc = "high"
        elif confidence >= 0.4:
            confidence_desc = "medium"
        else:
            confidence_desc = "low"
            
        # Runner-up policy
        sorted_scores = sorted(all_scores.items(), key=lambda x: x[1], reverse=True)
        second_best = sorted_scores[1] if len(sorted_scores) > 1 else None
        
        explanation = f"Selected {selected_name} with {confidence_desc} confidence ({confidence:.1%})."
        
        if second_best and confidence - second_best[1] < 0.2:
            second_name = policy_names.get(second_best[0], second_best[0])
            explanation += f" {second_name} was a close alternative ({second_best[1]:.1%})."
        
        return explanation

    def _normalize_scores(self, scores: Dict[str, float]) -> Dict[str, float]:
        # Fill in missing policies with zero and normalise to a sum of 1.
        normalized: Dict[str, float] = {}
        for policy in DEFAULT_POLICY_ORDER:
            if policy in scores:
                normalized[policy] = float(scores[policy])
        # Keep unknown policies
        for policy, value in scores.items():
            if policy not in normalized:
                normalized[policy] = float(value)

        total = sum(normalized.values())
        if total > 0:
            normalized = {k: v / total for k, v in normalized.items()}

        return normalized
