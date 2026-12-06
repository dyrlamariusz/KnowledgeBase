from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.rag.settings import RAGSettings


class RAGPolicy(ABC):
    """Abstract base class for RAG policies."""

    def __init__(self, config: Optional[RAGSettings] = None) -> None:
        self.config = config or RAGSettings()

    @abstractmethod
    def search(self, query: str, db: Session, limit: Optional[int] = None) -> Dict[str, Any]:
        """Retrieves information for the query and returns the context."""

    @abstractmethod
    def generate_response(self, query: str, context: Any) -> Dict[str, Any]:
        """Generates an answer from the query and context."""

    @abstractmethod
    def get_justification(self, context: Any) -> Dict[str, Any]:
        """Returns the justification for the answer."""

    @abstractmethod
    def get_metrics(self, query: str, response: str, context: Any) -> Dict[str, Any]:
        """Computes metrics for the generated answer."""
