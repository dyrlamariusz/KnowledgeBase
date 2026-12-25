"""
Data models for RAG benchmarks (RAGBench, FinanceBench)
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON
from sqlalchemy.orm import declarative_base
from datetime import datetime
from typing import Dict, Any, Optional, List
from pydantic import BaseModel

Base = declarative_base()

class BenchmarkResult(Base):
    """Benchmark evaluation results"""
    __tablename__ = "benchmark_results"
    
    id = Column(Integer, primary_key=True)
    benchmark_name = Column(String(50), nullable=False)  # "ragbench" | "financebench"
    domain = Column(String(50))                          # "finqa" | "tat-qa" | "techqa" | "cuad"
    policy = Column(String(20), nullable=False)          # "text" | "facts" | "graph"
    
    # Metryki TRACe
    relevance = Column(Float)      # Retriever quality (0-1)
    utilization = Column(Float)    # Wykorzystanie kontekstu (0-1)
    adherence = Column(Float)      # Faithfulness/unikanie halucynacji (0-1)
    completeness = Column(Float)   # Answer completeness (0-1)
    
    # Performance metrics
    latency_p50 = Column(Float)           # Median response time (ms)
    latency_p95 = Column(Float)           # 95th percentile time (ms)
    avg_search_time = Column(Float)       # Average search time (ms)
    avg_generation_time = Column(Float)   # Average generation time (ms)
    
    # Cost metrics
    tokens_per_query = Column(Integer)    # Average tokens per query
    cost_per_query = Column(Float)        # Average cost per query ($)
    total_queries = Column(Integer)       # Number of processed queries
    
    # Metryki dodatkowe
    hallucination_rate = Column(Float)    # Poziom halucynacji (0-1)
    factual_accuracy = Column(Float)      # Factual accuracy (0-1)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    evaluation_config = Column(JSON)      # Evaluation configuration
    notes = Column(Text)                  # Dodatkowe notatki

class BenchmarkDataset(Base):
    """Loaded benchmark datasets"""
    __tablename__ = "benchmark_datasets"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)     # "ragbench_finqa" | "financebench"
    domain = Column(String(50))                    # Dataset domain
    version = Column(String(20))                   # Dataset version
    
    # Dataset statistics
    total_documents = Column(Integer)              # Number of documents
    total_queries = Column(Integer)                # Number of queries
    avg_doc_length = Column(Float)                 # Average document length
    
    # Status
    is_indexed = Column(Boolean, default=False)    # Whether it is indexed
    indexed_at = Column(DateTime)                  # When it was indexed
    
    # Metadata
    source_path = Column(String(500))              # Source path
    description = Column(Text)                     # Dataset description
    created_at = Column(DateTime, default=datetime.utcnow)

class BenchmarkQuery(Base):
    """Individual benchmark queries with ground truth"""
    __tablename__ = "benchmark_queries"
    
    id = Column(Integer, primary_key=True)
    dataset_id = Column(Integer, nullable=False)   # FK do BenchmarkDataset
    
    # Query data
    query_id = Column(String(100))                 # ID from the original benchmark
    question = Column(Text, nullable=False)        # Question text
    context_documents = Column(JSON)               # IDs of the context documents
    
    # Ground truth for TRACe
    relevant_spans = Column(JSON)                  # Relevant text fragments
    expected_answer = Column(Text)                 # Expected answer
    adherence_labels = Column(JSON)                # Faithfulness labels
    completeness_criteria = Column(JSON)           # Completeness criteria
    
    # Metadata
    difficulty_level = Column(String(20))          # "easy" | "medium" | "hard"
    question_type = Column(String(50))             # Question type
    domain_specific_tags = Column(JSON)            # Domain-specific tags

# Pydantic models for the API

class TRACeMetrics(BaseModel):
    """Metryki TRACe"""
    relevance: float        # 0-1, retriever quality
    utilization: float      # 0-1, wykorzystanie kontekstu
    adherence: float        # 0-1, faithfulness
    completeness: float     # 0-1, answer completeness

class PerformanceMetrics(BaseModel):
    """Performance metrics"""
    latency_p50: float           # ms
    latency_p95: float           # ms
    avg_search_time: float       # ms
    avg_generation_time: float   # ms
    tokens_per_query: int
    cost_per_query: float        # $

class BenchmarkDatasetCreate(BaseModel):
    """Request to create a benchmark dataset"""
    name: str
    domain: str
    version: str = "1.0"
    source_path: str
    description: Optional[str] = None

class BenchmarkEvaluationRequest(BaseModel):
    """Request to evaluate a benchmark"""
    benchmark_name: str          # "ragbench" | "financebench"
    domain: Optional[str]        # "finqa" | "tat-qa" | etc.
    policy: str                  # "text" | "facts" | "graph"
    max_queries: Optional[int] = 100  # Maximum number of queries to evaluate
    config: Optional[Dict[str, Any]] = {}  # Extra configuration

class BenchmarkEvaluationResponse(BaseModel):
    """Response with evaluation results"""
    evaluation_id: int
    benchmark_name: str
    domain: Optional[str]
    policy: str
    
    # Results
    trace_metrics: TRACeMetrics
    performance_metrics: PerformanceMetrics
    
    # Statystyki
    total_queries_processed: int
    success_rate: float          # Share of successful queries
    
    # Comparison with the baseline (if available)
    baseline_comparison: Optional[Dict[str, float]] = None

class BenchmarkComparisonRequest(BaseModel):
    """Request to compare results"""
    benchmark_name: str
    domains: List[str]
    policies: List[str]
    date_from: Optional[str] = None
    date_to: Optional[str] = None

class PolicyComparisonResult(BaseModel):
    """Policy comparison result"""
    policy: str
    trace_metrics: TRACeMetrics
    performance_metrics: PerformanceMetrics
    
    # Deltas against the baseline (Text-RAG)
    adherence_delta: Optional[float] = None      # % zmiana
    tokens_delta: Optional[float] = None         # % zmiana
    latency_delta: Optional[float] = None        # % zmiana

class DomainComparisonResult(BaseModel):
    """Domain comparison result"""
    domain: str
    policies: List[PolicyComparisonResult]
    
    # Domain statistics
    avg_query_complexity: float
    document_coverage: float     # % of documents used

class BenchmarkSummaryReport(BaseModel):
    """Benchmark summary report"""
    
    # RAGBench results
    ragbench_results: List[DomainComparisonResult]
    
    # FinanceBench results
    financebench_results: List[PolicyComparisonResult]
    
    # Comparison with the literature
    literature_comparison: Dict[str, Any]
    
    # Wnioski
    key_findings: List[str]
    recommendations: List[str]
    
    # Report metadata
    generated_at: datetime
    evaluation_period: str
    total_queries_evaluated: int

# Benchmark configurations

RAGBENCH_DOMAINS = {
    "finqa": {
        "name": "FinQA",
        "description": "Financial Question Answering",
        "expected_queries": 8000,
        "focus_areas": ["numerical_reasoning", "financial_concepts"]
    },
    "tat-qa": {
        "name": "TAT-QA", 
        "description": "Table and Text Question Answering",
        "expected_queries": 16500,
        "focus_areas": ["table_reasoning", "hybrid_qa"]
    },
    "techqa": {
        "name": "TechQA",
        "description": "Technical Documentation QA",
        "expected_queries": 600,
        "focus_areas": ["technical_knowledge", "procedural_qa"]
    },
    "cuad": {
        "name": "CUAD",
        "description": "Contract Understanding Atticus Dataset",
        "expected_queries": 500,
        "focus_areas": ["legal_reasoning", "contract_analysis"]
    }
}

TRACE_METRIC_THRESHOLDS = {
    "excellent": {"relevance": 0.9, "utilization": 0.85, "adherence": 0.9, "completeness": 0.85},
    "good": {"relevance": 0.8, "utilization": 0.75, "adherence": 0.8, "completeness": 0.75},
    "acceptable": {"relevance": 0.7, "utilization": 0.65, "adherence": 0.7, "completeness": 0.65},
    "poor": {"relevance": 0.6, "utilization": 0.55, "adherence": 0.6, "completeness": 0.55}
}

PERFORMANCE_SLO = {
    "latency_p95_ms": 2000,      # p95 ≤ 2s
    "token_reduction_pct": 30,    # >=30% savings vs Text-RAG
    "min_adherence": 0.85         # ≥0.85 adherence for Graph-RAG
}