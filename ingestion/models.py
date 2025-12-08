"""
Ingestion Data Models
====================
Dataclasses for documents and chunks.

Provides:
- Document: Ingested document with metadata
- Chunk: Text chunk for embedding
- ParsedContent: Output of parser
- CleanedContent: Output of cleaner
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime


@dataclass
class Document:
    """Represents a document being ingested."""
    
    url: str
    """Source URL"""
    
    title: str
    """Document title"""
    
    content: str
    """Full content text"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Document metadata (author, date, etc.)"""
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    """When the document was created"""
    
    def __post_init__(self):
        """Validate document after initialization."""
        if not self.url:
            raise ValueError("Document URL cannot be empty")
        if not self.title:
            raise ValueError("Document title cannot be empty")
        if not self.content:
            raise ValueError("Document content cannot be empty")


@dataclass
class Chunk:
    """Represents a chunk of text for embedding."""
    
    text: str
    """Chunk text"""
    
    document_id: str
    """ID of parent document"""
    
    chunk_index: int
    """Index within the document"""
    
    token_count: int = 0
    """Approximate token count"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Chunk metadata (source URL, title, etc.)"""
    
    def __post_init__(self):
        """Validate chunk after initialization."""
        if not self.text:
            raise ValueError("Chunk text cannot be empty")
        if not self.document_id:
            raise ValueError("Chunk document_id cannot be empty")
        if self.chunk_index < 0:
            raise ValueError("Chunk index must be >= 0")
        if self.token_count < 0:
            raise ValueError("Token count must be >= 0")


@dataclass
class ParsedContent:
    """Output of parser module."""
    
    title: str
    """Extracted document title"""
    
    body_text: str
    """Extracted body text"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Extracted metadata (author, date, description, etc.)"""
    
    source_url: Optional[str] = None
    """Source URL of the document"""
    
    content_type: str = "text"
    """Type of content parsed (html, markdown, text)"""


@dataclass
class CleanedContent:
    """Output of cleaner module."""
    
    original_text: str
    """Original text before cleaning"""
    
    cleaned_text: str
    """Cleaned text after normalization"""
    
    removed_patterns: Dict[str, int] = field(default_factory=dict)
    """Count of removed patterns (urls, emails, etc.)"""
    
    operations_applied: List[str] = field(default_factory=list)
    """List of cleaning operations that were applied"""


@dataclass
class ChunkBatch:
    """Batch of chunks from a single document."""
    
    document_id: str
    """ID of parent document"""
    
    chunks: List[Chunk] = field(default_factory=list)
    """List of chunks"""
    
    total_tokens: int = 0
    """Total token count across all chunks"""
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    """When the batch was created"""
    
    def __post_init__(self):
        """Validate batch after initialization."""
        if not self.document_id:
            raise ValueError("ChunkBatch document_id cannot be empty")
        self.total_tokens = sum(chunk.token_count for chunk in self.chunks)
