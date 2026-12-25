from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from app.services.janusgraph_service import janusgraph_service


def _upsert_entity(name: str, e_type: str) -> Optional[str]:
    return janusgraph_service.upsert_entity(name=name, entity_type=e_type, aliases=None)


def _upsert_rel(src: Optional[str], dst: Optional[str], r_type: str, weight: float = 0.8) -> bool:
    if not src or not dst:
        return False
    return janusgraph_service.upsert_relation(src, dst, r_type, weight=weight)


def seed_demo_graph(variant: str = "medium") -> Dict[str, int]:
    """Seeds a richer demo graph into JanusGraph. Idempotent.

    variant: "small" | "medium" | "large"
    """
    # Make sure we are connected
    if not janusgraph_service.is_connected():
        if not janusgraph_service.connect():
            raise RuntimeError("JanusGraph not connected")

    # Core concepts
    core_entities: List[Tuple[str, str]] = [
        ("RAG", "Technology"),
        ("TextRAG", "Technology"),
        ("FactRAG", "Technology"),
        ("GraphRAG", "Technology"),
        ("Embeddings", "Technology"),
        ("VectorDB", "Category"),
        ("Qdrant", "VectorDatabase"),
        ("Weaviate", "VectorDatabase"),
        ("FAISS", "Library"),
        ("JanusGraph", "GraphDatabase"),
        ("Gremlin", "Interface"),
        ("Elasticsearch", "SearchEngine"),
        ("Cassandra", "KeyValueStore"),
        ("NER", "Technique"),
        ("RelationExtraction", "Technique"),
        ("Chunking", "Technique"),
        ("ReRanking", "Technique"),
        ("BM25", "Algorithm"),
        ("HNSW", "Algorithm"),
        ("CosineSimilarity", "Metric"),
        ("LangChain", "Framework"),
        ("Ollama", "RuntimeLLM"),
        ("LLaMA", "LLMModel"),
        ("Transformers", "Architecture"),
        ("Cache", "Component"),
        ("Monitoring", "Component"),
    ]

    # Larger variants add more examples
    if variant in ("medium", "large"):
        core_entities += [
            ("BM25+Embeddings", "Strategy"),
            ("Summarization", "Technique"),
            ("KeywordSearch", "Technique"),
            ("SentenceTransformers", "EmbeddingModel"),
        ]
    if variant == "large":
        core_entities += [
            ("Mistral", "LLMModel"),
            ("Mixtral", "LLMModel"),
            ("Reranker", "Model"),
            ("DCG", "Metric"),
            ("MRR", "Metric"),
            ("Precision", "Metric"),
            ("Recall", "Metric"),
        ]

    ids: Dict[str, Optional[str]] = {name: _upsert_entity(name, et) for name, et in core_entities}

    rels: List[Tuple[str, str, str, float]] = [
        ("RAG", "TextRAG", "CONTAINS", 0.9),
        ("RAG", "FactRAG", "CONTAINS", 0.9),
        ("RAG", "GraphRAG", "CONTAINS", 0.9),
        ("RAG", "Embeddings", "USES", 0.8),
        ("RAG", "VectorDB", "USES", 0.8),
        ("Embeddings", "CosineSimilarity", "COMPARES", 0.8),
        ("VectorDB", "Qdrant", "EXAMPLE_OF", 0.9),
        ("VectorDB", "Weaviate", "EXAMPLE_OF", 0.8),
        ("VectorDB", "FAISS", "EXAMPLE_OF", 0.7),
        ("TextRAG", "Chunking", "USES", 0.8),
        ("TextRAG", "ReRanking", "USES", 0.7),
        ("TextRAG", "BM25", "COMBINES_WITH", 0.6),
        ("FactRAG", "NER", "USES", 0.9),
        ("FactRAG", "RelationExtraction", "USES", 0.9),
        ("GraphRAG", "JanusGraph", "USES", 0.95),
        ("JanusGraph", "Gremlin", "INTERFACE", 0.95),
        ("JanusGraph", "Elasticsearch", "INDEXES", 0.7),
        ("JanusGraph", "Cassandra", "STORES", 0.85),
        ("LangChain", "RAG", "SUPPORTS", 0.7),
        ("Ollama", "LLaMA", "RUNS", 0.9),
        ("Transformers", "SentenceTransformers", "FAMILY", 0.7),
    ]

    if variant in ("medium", "large"):
        rels += [
            ("Embeddings", "SentenceTransformers", "GENERATES", 0.85),
            ("BM25+Embeddings", "BM25", "COMBINES_WITH", 0.7),
            ("BM25+Embeddings", "Embeddings", "COMBINES_WITH", 0.7),
            ("Summarization", "Transformers", "USES", 0.6),
        ]
    if variant == "large":
        rels += [
            ("Ollama", "Mistral", "RUNS", 0.8),
            ("Ollama", "Mixtral", "RUNS", 0.8),
            ("ReRanking", "Reranker", "USES", 0.7),
            ("MRR", "Precision", "RELATED_TO", 0.6),
            ("MRR", "Recall", "RELATED_TO", 0.6),
            ("DCG", "ReRanking", "EVALUATES", 0.6),
        ]

    created = 0
    for s, t, r, w in rels:
        if _upsert_rel(ids.get(s), ids.get(t), r, w):
            created += 1

    return {"entities": len(core_entities), "relations_upserted": created}

