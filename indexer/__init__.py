"""
Indexing Module
===============
Manages storage and retrieval of embeddings in a vector store.

Components:
- vector_store.py: Abstract interface for vector stores
- vector_stores/: Implementations (FAISS, Weaviate, Pinecone)
- indexer.py: High-level indexing API
- models.py: Data models for indexed documents

Usage:
    >>> from indexer import Indexer
    >>> from indexer.vector_stores import FAISSVectorStore
    >>> from embedding import EmbeddingEngine
    >>> 
    >>> # Initialize components
    >>> vector_store = FAISSVectorStore(dimension=384)
    >>> embedding_engine = EmbeddingEngine()
    >>> 
    >>> # Create indexer
    >>> indexer = Indexer(vector_store, embedding_engine)
    >>> 
    >>> # Index documents
    >>> doc_id = indexer.index_document(
    ...     url="https://example.com",
    ...     chunks=["text chunk 1", "text chunk 2"],
    ...     title="Example Document"
    ... )
"""

from .indexer import Indexer
from .models import (
    IndexedDoc,
    IndexMetadata,
    ChunkIndexingResult,
    IndexingBatchResult
)
from .vector_store import VectorStore, VectorSearchResult

__all__ = [
    "Indexer",
    "IndexedDoc",
    "IndexMetadata",
    "ChunkIndexingResult",
    "IndexingBatchResult",
    "VectorStore",
    "VectorSearchResult",
]
