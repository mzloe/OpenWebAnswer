"""
Retrieval Data Models
====================
Dataclasses for retrieval results and metadata.

Provides:
- RetrievalResult: Represents a single retrieved document/chunk
- RetrievalBatchResult: Summary of batch retrieval operation
- RetrievalMetadata: Metadata about retrieval operations
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime


@dataclass
class RetrievalResult:
    """Result from document retrieval (single chunk/document)."""
    
    document_id: str
    """Unique document ID"""
    
    url: str
    """Source URL of document"""
    
    title: str
    """Document title"""
    
    snippet: str
    """Text snippet from document"""
    
    score: float
    """Relevance score (0-1, higher is more relevant)"""
    
    chunk_index: int = 0
    """Index of chunk in document"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Additional metadata (author, category, etc.)"""
    
    retrieved_at: datetime = field(default_factory=datetime.utcnow)
    """When result was retrieved"""
    
    def __post_init__(self):
        """Validate result after initialization."""
        if not self.document_id or not self.document_id.strip():
            raise ValueError("document_id cannot be empty")
        
        if not self.url or not self.url.strip():
            raise ValueError("url cannot be empty")
        
        if not self.title or not self.title.strip():
            raise ValueError("title cannot be empty")
        
        if not self.snippet or not self.snippet.strip():
            raise ValueError("snippet cannot be empty")
        
        if not 0 <= self.score <= 1:
            raise ValueError(f"score must be between 0 and 1, got {self.score}")
        
        if self.chunk_index < 0:
            raise ValueError(f"chunk_index must be >= 0, got {self.chunk_index}")


@dataclass
class RetrievalBatchResult:
    """Summary of batch retrieval operation."""
    
    total_queries: int
    """Total queries processed"""
    
    total_results: int
    """Total results retrieved"""
    
    successful_queries: int
    """Queries with results"""
    
    failed_queries: int = 0
    """Queries that failed"""
    
    processing_time: float = 0.0
    """Total processing time in seconds"""
    
    avg_score: float = 0.0
    """Average result score"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Additional metadata"""


@dataclass
class RetrievalMetadata:
    """Metadata about a retrieval operation."""
    
    query: str
    """Original query string"""
    
    status: str
    """Operation status (success/failure)"""
    
    num_results: int = 0
    """Number of results returned"""
    
    processing_time: float = 0.0
    """Processing time in seconds"""
    
    error_message: Optional[str] = None
    """Error message if failed"""
    
    timestamp: datetime = field(default_factory=datetime.utcnow)
    """When operation occurred"""
