"""
Vector Store Implementations
============================
Concrete implementations of VectorStore interface.

Provides:
- FAISSVectorStore: FAISS-based in-memory vector store

Usage:
    from indexer.vector_stores import FAISSVectorStore
    
    store = FAISSVectorStore(dimension=384)
    embedding_id = store.add(embedding_vector, metadata={...})
    results = store.search(query_vector, top_k=5)
"""

from .faiss_store import FAISSVectorStore

__all__ = [
    "FAISSVectorStore",
]

