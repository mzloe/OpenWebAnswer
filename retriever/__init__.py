"""
Retriever Module
================
Document retrieval via semantic similarity and cross-encoder reranking.

Provides:
- Retriever: Main retrieval class with semantic search
- Reranker: Cross-encoder based result reranking
- RetrievalResult: Dataclass for retrieval results
- RetrievalBatchResult: Batch operation summary
- RetrievalMetadata: Metadata about retrieval operations

Example:
    >>> from retriever import Retriever, Reranker
    >>> from indexer import Indexer
    >>> from embedding import EmbeddingEngine
    
    >>> embedding_engine = EmbeddingEngine()
    >>> indexer = Indexer(vector_store, embedding_engine)
    >>> reranker = Reranker()
    >>> retriever = Retriever(indexer, vector_store, embedding_engine, reranker)
    
    >>> results = retriever.retrieve("Python tutorial", top_k=5, rerank=True)
    >>> for result in results:
    ...     print(f"{result.title}: {result.snippet}")
"""

from retriever.retriever import Retriever
from retriever.reranker import Reranker
from retriever.models import (
    RetrievalResult,
    RetrievalBatchResult,
    RetrievalMetadata
)

__all__ = [
    "Retriever",
    "Reranker",
    "RetrievalResult",
    "RetrievalBatchResult",
    "RetrievalMetadata",
]
