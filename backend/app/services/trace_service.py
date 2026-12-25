"""
TRACe Service - TRACe metrics for evaluating RAG systems
Metryki: Relevance, Utilization, Adherence, Completeness
"""

import logging
import re
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


class TRACEService:
    """Service that computes TRACe metrics"""
    
    def __init__(self):
        self.embedding_model = None
        self._initialize_embedding_model()
    
    def _initialize_embedding_model(self):
        """Initialises the embedding model used for semantic similarity"""
        try:
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Embedding model initialised for TRACe")
        except Exception as e:
            logger.warning(f"Could not load the embedding model: {e}")
            self.embedding_model = None
    
    def calculate_metrics(self, query: str, response: str, context: Dict[str, Any], 
                         ground_truth: List[str]) -> Dict[str, float]:
        """
        Computes all TRACe metrics
        
        Args:
            query: User query
            response: Generated answer
            context: Kontekst wykorzystany do generowania odpowiedzi
            ground_truth: Prawdziwe odpowiedzi (ground truth)
            
        Returns:
            Dictionary of TRACe metrics
        """
        try:
            # Relevance - how well the answer fits the question
            relevance = self._calculate_relevance(query, response)
            
            # Utilization - wykorzystanie kontekstu
            utilization = self._calculate_utilization(response, context)
            
            # Adherence - agreement with the context (faithfulness)
            adherence = self._calculate_adherence(response, context)
            
            # Completeness - answer completeness
            completeness = self._calculate_completeness(response, ground_truth)
            
            return {
                "relevance": relevance,
                "utilization": utilization,
                "adherence": adherence,
                "completeness": completeness
            }
            
        except Exception as e:
            logger.error(f"Error while computing TRACe metrics: {e}")
            return {
                "relevance": 0.0,
                "utilization": 0.0,
                "adherence": 0.0,
                "completeness": 0.0
            }
    
    def _calculate_relevance(self, query: str, response: str) -> float:
        """
        Computes relevance - how well the answer fits the question
        
        Args:
            query: User query
            response: Generated answer
            
        Returns:
            Relevance value in [0, 1]
        """
        if not query or not response:
            return 0.0
        
        try:
            if self.embedding_model:
                # Use semantic embeddings
                query_embedding = self.embedding_model.encode([query])
                response_embedding = self.embedding_model.encode([response])
                
                similarity = cosine_similarity(query_embedding, response_embedding)[0][0]
                return float(similarity)
            else:
                # Fall back to token similarity
                return self._calculate_token_similarity(query, response)
                
        except Exception as e:
            logger.error(f"Error while computing relevance: {e}")
            return 0.0
    
    def _calculate_utilization(self, response: str, context: Dict[str, Any]) -> float:
        """
        Oblicza utilization - wykorzystanie kontekstu w odpowiedzi
        
        Args:
            response: Generated answer
            context: Kontekst wykorzystany do generowania
            
        Returns:
            Utilization value in [0, 1]
        """
        if not response or not context:
            return 0.0
        
        try:
            # Load fragments from the context
            fragments = context.get("fragments", [])
            if not fragments:
                return 0.0
            
            # Join all fragments into one text
            context_text = " ".join([f.get("content", "") for f in fragments])
            
            if not context_text:
                return 0.0
            
            # Similarity between the answer and the context
            if self.embedding_model:
                response_embedding = self.embedding_model.encode([response])
                context_embedding = self.embedding_model.encode([context_text])
                
                similarity = cosine_similarity(response_embedding, context_embedding)[0][0]
                return float(similarity)
            else:
                return self._calculate_token_similarity(response, context_text)
                
        except Exception as e:
            logger.error(f"Error while computing utilization: {e}")
            return 0.0
    
    def _calculate_adherence(self, response: str, context: Dict[str, Any]) -> float:
        """
        Computes adherence - agreement of the answer with the context (faithfulness)
        
        Args:
            response: Generated answer
            context: Kontekst wykorzystany do generowania
            
        Returns:
            Adherence value in [0, 1]
        """
        if not response or not context:
            return 0.0
        
        try:
            # Load fragments from the context
            fragments = context.get("fragments", [])
            if not fragments:
                return 0.0
            
            # Check whether the answer contains information from the context
            context_sentences = []
            for fragment in fragments:
                content = fragment.get("content", "")
                if content:
                    # Split into sentences
                    sentences = self._split_into_sentences(content)
                    context_sentences.extend(sentences)
            
            if not context_sentences:
                return 0.0
            
            # Similarity between the answer and each context sentence
            similarities = []
            for sentence in context_sentences:
                if self.embedding_model:
                    response_embedding = self.embedding_model.encode([response])
                    sentence_embedding = self.embedding_model.encode([sentence])
                    
                    similarity = cosine_similarity(response_embedding, sentence_embedding)[0][0]
                    similarities.append(similarity)
                else:
                    similarity = self._calculate_token_similarity(response, sentence)
                    similarities.append(similarity)
            
            # Adherence is the highest similarity to the context
            return float(max(similarities)) if similarities else 0.0
            
        except Exception as e:
            logger.error(f"Error while computing adherence: {e}")
            return 0.0
    
    def _calculate_completeness(self, response: str, ground_truth: List[str]) -> float:
        """
        Computes completeness - answer completeness against the ground truth
        
        Args:
            response: Generated answer
            ground_truth: Lista prawdziwych odpowiedzi
            
        Returns:
            Completeness value in [0, 1]
        """
        if not response or not ground_truth:
            return 0.0
        
        try:
            # Check whether the answer contains information from the ground truth
            similarities = []
            for gt in ground_truth:
                if self.embedding_model:
                    response_embedding = self.embedding_model.encode([response])
                    gt_embedding = self.embedding_model.encode([gt])
                    
                    similarity = cosine_similarity(response_embedding, gt_embedding)[0][0]
                    similarities.append(similarity)
                else:
                    similarity = self._calculate_token_similarity(response, gt)
                    similarities.append(similarity)
            
            # Completeness is the highest similarity to the ground truth
            return float(max(similarities)) if similarities else 0.0
            
        except Exception as e:
            logger.error(f"Error while computing completeness: {e}")
            return 0.0
    
    def _calculate_token_similarity(self, text1: str, text2: str) -> float:
        """
        Computes token-based similarity (fallback)
        
        Args:
            text1: First text
            text2: Drugi tekst
            
        Returns:
            Similarity in [0, 1]
        """
        if not text1 or not text2:
            return 0.0
        
        # Tokenizacja
        tokens1 = set(text1.lower().split())
        tokens2 = set(text2.lower().split())
        
        if not tokens1 or not tokens2:
            return 0.0
        
        # Jaccard similarity
        intersection = len(tokens1.intersection(tokens2))
        union = len(tokens1.union(tokens2))
        
        return intersection / union if union > 0 else 0.0
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Dzieli tekst na zdania
        
        Args:
            text: Text to split
            
        Returns:
            List of sentences
        """
        if not text:
            return []
        
        # Simple sentence split
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        return sentences
    
    def calculate_hallucination_rate(self, responses: List[str], contexts: List[Dict[str, Any]]) -> float:
        """
        Computes the hallucination rate for a list of answers
        
        Args:
            responses: Lista odpowiedzi
            contexts: List of contexts
            
        Returns:
            Hallucination rate in [0, 1]
        """
        if not responses or not contexts or len(responses) != len(contexts):
            return 0.0
        
        hallucination_count = 0
        
        for response, context in zip(responses, contexts):
            adherence = self._calculate_adherence(response, context)
            
            # Adherence < 0.5 counts as a hallucination
            if adherence < 0.5:
                hallucination_count += 1
        
        return hallucination_count / len(responses)
    
    def calculate_average_metrics(self, results: List[Dict[str, float]]) -> Dict[str, float]:
        """
        Computes average metrics from a list of results
        
        Args:
            results: List of metric results
            
        Returns:
            Average metrics
        """
        if not results:
            return {}
        
        metrics = ["relevance", "utilization", "adherence", "completeness"]
        averages = {}
        
        for metric in metrics:
            values = [r.get(metric, 0) for r in results if metric in r]
            averages[metric] = sum(values) / len(values) if values else 0.0
        
        return averages


# Global instance
trace_service = TRACEService()
