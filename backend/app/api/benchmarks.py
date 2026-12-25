"""
API endpoints for RAG benchmarks
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.models.benchmarks import (
    BenchmarkDataset, BenchmarkEvaluationResponse, BenchmarkResult,
    DomainComparisonResult, BenchmarkSummaryReport, PolicyComparisonResult,
    BenchmarkDatasetCreate, BenchmarkEvaluationRequest, BenchmarkComparisonRequest
)
from app.services.benchmark_service import BenchmarkService
from app.services.search_service import SearchService
from app.services.analytics_service import AnalyticsService
from app.core.dependencies import get_current_user
from app.db.database import get_db
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/benchmarks", tags=["benchmarks"])


# Dependency injection
def get_benchmark_service(db: Session = Depends(get_db)) -> BenchmarkService:
    search_service = SearchService(db)
    analytics_service = AnalyticsService(db)
    return BenchmarkService(search_service, analytics_service)


@router.post("/datasets/ragbench/load")
async def load_ragbench_dataset(
    domain: str,
    dataset_path: str,
    background_tasks: BackgroundTasks,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Loads the RAGBench dataset for the selected domain
    
    Available domains:
    - finqa: Financial questions
    - tat-qa: Tabele i tekst finansowy
    - techqa: Dokumentacja techniczna
    - cuad: Legal documents
    """
    try:
        # Load in the background
        background_tasks.add_task(
            benchmark_service.load_ragbench_dataset,
            domain,
            dataset_path
        )
        
        # Return information about the started job
        return BenchmarkDataset(
            name=f"ragbench_{domain}",
            domain=domain,
            version="1.0",
            total_documents=0,  # Updated once loading finishes
            total_queries=0,
            source_path=dataset_path,
            description=f"RAGBench dataset for the {domain} domain",
            is_indexed=False,
            created_at=datetime.utcnow()
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while loading the dataset: {str(e)}")


@router.post("/datasets/financebench/load")
async def load_financebench_dataset(
    dataset_path: str,
    background_tasks: BackgroundTasks,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Loads the FinanceBench dataset
    """
    try:
        # Placeholder - implementation similar to RAGBench
        background_tasks.add_task(
            benchmark_service.load_ragbench_dataset,  # A dedicated method is planned
            "finance",
            dataset_path
        )
        
        return BenchmarkDataset(
            name="financebench",
            domain="finance",
            version="1.0",
            total_documents=0,
            total_queries=0,
            source_path=dataset_path,
            description="FinanceBench dataset - real financial documents",
            is_indexed=False,
            created_at=datetime.utcnow()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while loading FinanceBench: {str(e)}")


@router.get("/datasets")
async def list_benchmark_datasets(
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Lists the available benchmark datasets
    """
    # Placeholder - would be read from the database
    return [
        BenchmarkDataset(
            name="ragbench_finqa",
            domain="finqa",
            version="1.0",
            total_documents=1500,
            total_queries=300,
            source_path="/data/ragbench/finqa",
            description="RAGBench FinQA - financial questions",
            is_indexed=True,
            created_at=datetime.utcnow()
        ),
        BenchmarkDataset(
            name="financebench",
            domain="finance",
            version="1.0",
            total_documents=2000,
            total_queries=500,
            source_path="/data/financebench",
            description="FinanceBench - financial documents",
            is_indexed=True,
            created_at=datetime.utcnow()
        )
    ]


@router.post("/evaluate", response_model=BenchmarkEvaluationResponse)
async def evaluate_policy_on_benchmark(
    request: BenchmarkEvaluationRequest,
    background_tasks: BackgroundTasks,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Evaluates a RAG policy on the selected benchmark
    
    Example request body:
    {
        "benchmark_name": "ragbench",
        "domain": "finqa",
        "policy": "graph",
        "max_queries": 100,
        "policy_config": {
            "graph_max_depth": 3,
            "fact_confidence_threshold": 0.8
        }
    }
    """
    try:
        result = await benchmark_service.evaluate_policy_on_benchmark(
            benchmark_name=request.benchmark_name,
            domain=request.domain,
            policy=request.policy,
            max_queries=request.max_queries or 100
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during evaluation: {str(e)}")


@router.post("/compare", response_model=DomainComparisonResult)
async def compare_policies_on_benchmark(
    request: BenchmarkComparisonRequest,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Compares RAG policies on the same benchmark
    
    Example request body:
    {
        "benchmark_name": "ragbench",
        "domain": "finqa",
        "policies": ["text", "facts", "graph"],
        "max_queries_per_policy": 100
    }
    """
    try:
        result = await benchmark_service.compare_policies(
            benchmark_name=request.benchmark_name,
            domain=request.domain,
            policies=request.policies or ["text", "facts", "graph"]
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during comparison: {str(e)}")


@router.get("/results/{benchmark_name}")
async def get_benchmark_results(
    benchmark_name: str,
    domain: Optional[str] = None,
    policy: Optional[str] = None,
    limit: int = 50,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Returns historical benchmark results with filters
    """
    # Placeholder - would be read from the database
    return []


@router.get("/results/{benchmark_name}/summary", response_model=Dict[str, Any])
async def get_benchmark_summary(
    benchmark_name: str,
    domain: Optional[str] = None,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Returns a summary of benchmark results
    """
    # Placeholder - result aggregation
    return {
        "benchmark_name": benchmark_name,
        "domain": domain,
        "total_evaluations": 0,
        "avg_metrics": {
            "adherence": 0.0,
            "completeness": 0.0,
            "relevance": 0.0,
            "utilization": 0.0
        },
        "performance_summary": {
            "avg_latency_p95": 0.0,
            "avg_tokens_per_query": 0,
            "avg_cost_per_query": 0.0
        }
    }


@router.post("/reports/comprehensive", response_model=BenchmarkSummaryReport)
async def generate_comprehensive_report(
    background_tasks: BackgroundTasks,
    ragbench_domains: List[str] = ["finqa", "tat-qa"],
    include_financebench: bool = True,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Generates a full benchmark report
    
    The report includes:
    - RAGBench results for the selected domains
    - FinanceBench results (optional)
    - Comparison with the literature (GraphRAG)
    - Kluczowe wnioski i rekomendacje
    """
    try:
        report = await benchmark_service.generate_benchmark_report(
            ragbench_domains=ragbench_domains,
            include_financebench=include_financebench
        )
        
        return report
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while generating the report: {str(e)}")


@router.get("/metrics/trace/thresholds")
async def get_trace_metric_thresholds():
    """
    Returns the TRACe metric thresholds used in evaluation
    """
    from app.models.benchmarks import TRACE_METRIC_THRESHOLDS
    return TRACE_METRIC_THRESHOLDS


@router.get("/slo/performance")
async def get_performance_slo():
    """
    Returns the system performance targets (SLO)
    """
    from app.models.benchmarks import PERFORMANCE_SLO
    return PERFORMANCE_SLO


@router.post("/export/results/{format}")
async def export_benchmark_results(
    format: str,  # csv, json, xlsx
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user),
    benchmark_name: Optional[str] = None,
    domain: Optional[str] = None,
    policy: Optional[str] = None
):
    """
    Exports benchmark results in the selected format
    """
    if format not in ["csv", "json", "xlsx"]:
        raise HTTPException(status_code=400, detail="Unsupported export format")
    
    # Placeholder - export implementation
    return {"message": f"Export in {format} format will be generated"}


# Endpoints for tracking evaluation progress

@router.get("/evaluation/{evaluation_id}/status")
async def get_evaluation_status(
    evaluation_id: str,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Returns the status of a running evaluation
    """
    # Placeholder - check the background job status
    return {
        "evaluation_id": evaluation_id,
        "status": "completed",  # pending, running, completed, failed
        "progress": 100,
        "queries_processed": 100,
        "total_queries": 100,
        "estimated_completion": None
    }


@router.delete("/evaluation/{evaluation_id}")
async def cancel_evaluation(
    evaluation_id: str,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
    current_user = Depends(get_current_user)
):
    """
    Cancels a running evaluation
    """
    # Placeholder - cancel the background job
    return {"message": f"Evaluation {evaluation_id} cancelled"}