"""
Retrieval Data Models
====================
Dataclasses for retrieval results.

TODO:
- [ ] Define RetrievalResult dataclass
"""

from dataclasses import dataclass
from typing import Optional, List


@dataclass
class RetrievalResult:
    """Result from document retrieval."""
    
    document_id: str
    """ID of retrieved document"""
    
    url: str
    """Source URL"""
    
    title: str
    """Document title"""
    
    snippet: str
    """Text snippet"""
    
    score: float
    """Relevance score (0-1)"""
    
    chunk_index: int = 0
    """Which chunk of document"""
    
    # TODO: Add more fields as needed
