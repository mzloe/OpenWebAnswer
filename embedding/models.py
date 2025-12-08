"""
Embedding Data Models
====================
Dataclasses for embedding results.

TODO:
- [ ] Define EmbeddingResult dataclass
"""

from dataclasses import dataclass
from typing import List


@dataclass
class EmbeddingResult:
    """Result of embedding operation."""
    
    text: str
    """Original text"""
    
    embedding: List[float]
    """Embedding vector"""
    
    dimension: int
    """Dimension of embedding vector"""
    
    model: str = ""
    """Model used for embedding"""
    
    # TODO: Add more fields as needed
