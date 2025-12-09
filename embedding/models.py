"""
Embedding Data Models
====================
Dataclasses for embedding results and batch operations.

Provides:
- EmbeddingResult: Single text embedding with metadata
- EmbeddingBatch: Multiple embeddings from batch operation
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime


@dataclass
class EmbeddingResult:
    """Result of a single embedding operation."""
    
    text: str
    """Original text that was embedded"""
    
    embedding: List[float]
    """Embedding vector (list of floats)"""
    
    dimension: int
    """Dimension of embedding vector"""
    
    model: str
    """Model used to generate embedding"""
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    """When the embedding was created"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Additional metadata (source, text_hash, etc.)"""
    
    def __post_init__(self):
        """Validate embedding after initialization."""
        if not self.text:
            raise ValueError("Text cannot be empty")
        if not self.embedding:
            raise ValueError("Embedding vector cannot be empty")
        if len(self.embedding) != self.dimension:
            raise ValueError(
                f"Embedding dimension mismatch: "
                f"expected {self.dimension}, got {len(self.embedding)}"
            )
        if not self.model:
            raise ValueError("Model name cannot be empty")


@dataclass
class EmbeddingBatch:
    """Result of batch embedding operation."""
    
    texts: List[str]
    """Original texts"""
    
    embeddings: List[List[float]]
    """List of embedding vectors"""
    
    dimension: int
    """Embedding dimension"""
    
    model: str
    """Model used"""
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    """When batch was created"""
    
    batch_size: int = 0
    """Number of embeddings in batch"""
    
    processing_time_ms: float = 0.0
    """Time taken to process batch (milliseconds)"""
    
    def __post_init__(self):
        """Validate batch after initialization."""
        if not self.texts or not self.embeddings:
            raise ValueError("Texts and embeddings cannot be empty")
        if len(self.texts) != len(self.embeddings):
            raise ValueError(
                f"Texts and embeddings length mismatch: "
                f"{len(self.texts)} vs {len(self.embeddings)}"
            )
        self.batch_size = len(self.texts)
        
        # Validate all embeddings have correct dimension
        for i, emb in enumerate(self.embeddings):
            if len(emb) != self.dimension:
                raise ValueError(
                    f"Embedding {i} dimension mismatch: "
                    f"expected {self.dimension}, got {len(emb)}"
                )
