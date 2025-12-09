"""
Embedding Module
================
Generates vector embeddings for text using local or API-based models.

Components:
- embedding_engine.py: Embedding generation (Sentence Transformers)
- cache_embeddings.py: LRU cache for embeddings
- models.py: Data models for embeddings

Provides:
- EmbeddingEngine: Generate embeddings with batch support
- EmbeddingCache: LRU cache for embedding results
- EmbeddingResult: Single embedding result dataclass
- EmbeddingBatch: Batch embedding result dataclass

Usage:
    from embedding import EmbeddingEngine, EmbeddingCache
    
    engine = EmbeddingEngine()
    cache = EmbeddingCache(max_size=1000)
    
    # Single embedding
    result = engine.embed("Hello world")
    
    # Batch embedding
    batch = engine.embed_batch(["Text 1", "Text 2", "Text 3"])
"""

from .embedding_engine import EmbeddingEngine
from .cache_embeddings import EmbeddingCache
from .models import EmbeddingResult, EmbeddingBatch

__all__ = [
    "EmbeddingEngine",
    "EmbeddingCache",
    "EmbeddingResult",
    "EmbeddingBatch",
]
