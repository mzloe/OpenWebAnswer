"""
Indexer Data Models
===================
Dataclasses for indexed documents.

TODO:
- [ ] Define IndexedDoc dataclass
- [ ] Define IndexMetadata dataclass
"""

from dataclasses import dataclass, field
from typing import Dict, List
from datetime import datetime


@dataclass
class IndexedDoc:
    """Document stored in the vector index."""
    
    doc_id: str
    """Unique document ID"""
    
    url: str
    """Source URL"""
    
    title: str
    """Document title"""
    
    chunks: List[str]
    """Text chunks"""
    
    embeddings: List[List[float]]
    """Embedding vectors for each chunk"""
    
    metadata: Dict = field(default_factory=dict)
    """Additional metadata"""
    
    indexed_at: datetime = field(default_factory=datetime.utcnow)
    """When document was indexed"""
    
    # TODO: Add more fields as needed


# TODO: Define other index-related models
