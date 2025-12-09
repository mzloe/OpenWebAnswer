"""
Indexer Data Models
===================
Dataclasses for indexed documents and related metadata.

Provides:
- IndexedDoc: Represents a document in the index
- IndexMetadata: Metadata about indexing operations
- ChunkIndexingResult: Result of chunk indexing operation
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime


@dataclass
class IndexedDoc:
    """Document stored in the vector index."""
    
    doc_id: str
    """Unique document ID (UUID)"""
    
    url: str
    """Source URL of the document"""
    
    title: str
    """Document title for display"""
    
    chunks: List[str]
    """List of text chunks extracted from document"""
    
    embeddings: List[List[float]]
    """List of embedding vectors for each chunk"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Additional metadata (author, category, keywords, etc.)"""
    
    indexed_at: datetime = field(default_factory=datetime.utcnow)
    """When document was indexed"""
    
    updated_at: Optional[datetime] = None
    """When document was last updated"""
    
    def __post_init__(self):
        """Validate document after initialization."""
        if not self.doc_id or not self.doc_id.strip():
            raise ValueError("doc_id cannot be empty")
        
        if not self.url or not self.url.strip():
            raise ValueError("url cannot be empty")
        
        if not self.title or not self.title.strip():
            raise ValueError("title cannot be empty")
        
        if not self.chunks:
            raise ValueError("chunks list cannot be empty")
        
        if not self.embeddings:
            raise ValueError("embeddings list cannot be empty")
        
        if len(self.chunks) != len(self.embeddings):
            raise ValueError(
                f"chunks ({len(self.chunks)}) and embeddings "
                f"({len(self.embeddings)}) count mismatch"
            )
        
        # Verify all embeddings are valid
        for i, emb in enumerate(self.embeddings):
            if not isinstance(emb, (list, tuple)):
                raise ValueError(
                    f"embedding {i} is not a list/tuple, "
                    f"got {type(emb)}"
                )
            if not all(isinstance(x, (int, float)) for x in emb):
                raise ValueError(
                    f"embedding {i} contains non-numeric values"
                )


@dataclass
class IndexMetadata:
    """Metadata about an indexing operation."""
    
    doc_id: str
    """Document ID that was indexed"""
    
    chunks_count: int
    """Number of chunks indexed"""
    
    embeddings_generated: int
    """Number of embeddings generated"""
    
    embeddings_stored: int
    """Number of embeddings successfully stored"""
    
    processing_time_ms: float
    """Total processing time in milliseconds"""
    
    embedding_time_ms: float
    """Embedding generation time in milliseconds"""
    
    storage_time_ms: float
    """Vector store storage time in milliseconds"""
    
    status: str
    """Status: 'success', 'partial', or 'failed'"""
    
    error_message: Optional[str] = None
    """Error message if operation failed"""
    
    indexed_at: datetime = field(default_factory=datetime.utcnow)
    """When indexing operation occurred"""
    
    url: str = ""
    """Source URL (for reference)"""


@dataclass
class ChunkIndexingResult:
    """Result of indexing a single chunk."""
    
    chunk_index: int
    """Index of chunk in original list"""
    
    embedding_id: str
    """ID assigned to this chunk's embedding"""
    
    chunk_text: str
    """The chunk text (or preview if truncated)"""
    
    embedding_dimension: int
    """Dimension of generated embedding"""
    
    success: bool = True
    """Whether indexing succeeded"""
    
    error_message: Optional[str] = None
    """Error message if indexing failed"""


@dataclass
class IndexingBatchResult:
    """Result of batch indexing operation."""
    
    total_documents: int
    """Total documents in batch"""
    
    successful_documents: int
    """Documents successfully indexed"""
    
    failed_documents: int
    """Documents that failed indexing"""
    
    total_chunks: int
    """Total chunks indexed"""
    
    total_embeddings: int
    """Total embeddings stored"""
    
    total_time_ms: float
    """Total processing time in milliseconds"""
    
    processing_time_per_doc_ms: float
    """Average time per document"""
    
    chunk_results: List[ChunkIndexingResult] = field(default_factory=list)
    """Detailed results for each chunk"""
    
    document_ids: List[str] = field(default_factory=list)
    """IDs of successfully indexed documents"""
    
    errors: List[Dict[str, Any]] = field(default_factory=list)
    """List of errors encountered"""
    
    indexed_at: datetime = field(default_factory=datetime.utcnow)
    """When batch operation occurred"""
