"""
Ingestion Data Models
====================
Dataclasses for documents and chunks.

TODO:
- [ ] Define Document dataclass
- [ ] Define Chunk dataclass
- [ ] Define ParsedContent dataclass
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict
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
    
    metadata: Dict = field(default_factory=dict)
    """Document metadata (author, date, etc.)"""
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    """When the document was created"""
    
    # TODO: Add more fields as needed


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
    
    metadata: Dict = field(default_factory=dict)
    """Chunk metadata"""
    
    # TODO: Add more fields as needed


# TODO: Define other data models as needed
