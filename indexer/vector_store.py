"""
Vector Store Abstract Interface
===============================
Abstract base class for vector store implementations.

Provides:
- VectorStore: Abstract interface for all vector store backends
- VectorSearchResult: Dataclass for search results
- Common interface for FAISS, Weaviate, Pinecone, etc.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class VectorSearchResult:
    """Result of vector search operation."""
    
    embedding_id: str
    """ID of the embedding"""
    
    distance: float
    """Distance/similarity score (lower is more similar)"""
    
    metadata: Dict[str, Any]
    """Associated metadata (document info, chunk index, etc.)"""


class VectorStore(ABC):
    """
    Abstract base class for vector store implementations.
    
    Defines the interface that all vector store backends must implement.
    Supports FAISS, Weaviate, Pinecone, Qdrant, and similar systems.
    
    Features:
    - Single and batch embeddings
    - Efficient similarity search
    - Metadata persistence
    - Disk persistence
    """
    
    @abstractmethod
    def __init__(self, dimension: int, **kwargs):
        """
        Initialize vector store.
        
        Args:
            dimension: Embedding dimension
            **kwargs: Implementation-specific arguments
        """
        self.dimension = dimension
    
    @abstractmethod
    def add(
        self,
        embedding: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Add embedding to store.
        
        Args:
            embedding: Embedding vector (list of floats)
            metadata: Optional metadata dict
            
        Returns:
            ID of added embedding
        """
        pass
    
    @abstractmethod
    def add_batch(
        self,
        embeddings: List[List[float]],
        metadatas: Optional[List[Dict[str, Any]]] = None
    ) -> List[str]:
        """
        Add multiple embeddings to store.
        
        Args:
            embeddings: List of embedding vectors
            metadatas: Optional list of metadata dicts
            
        Returns:
            List of added embedding IDs
        """
        pass
    
    @abstractmethod
    def search(
        self,
        embedding: List[float],
        top_k: int = 5,
        distance_threshold: Optional[float] = None
    ) -> List[VectorSearchResult]:
        """
        Search for similar embeddings.
        
        Args:
            embedding: Query embedding vector
            top_k: Number of results to return
            distance_threshold: Optional distance threshold
            
        Returns:
            List of search results with distances
        """
        pass
    
    @abstractmethod
    def delete(self, embedding_id: str) -> bool:
        """
        Delete embedding by ID.
        
        Args:
            embedding_id: ID of embedding to delete
            
        Returns:
            True if deleted, False if not found
        """
        pass
    
    @abstractmethod
    def get_size(self) -> int:
        """
        Get number of embeddings in store.
        
        Returns:
            Number of stored embeddings
        """
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector store.
        
        Returns:
            Dict with size, memory usage, etc.
        """
        pass
    
    @abstractmethod
    def save(self, path: str) -> None:
        """
        Persist store to disk.
        
        Args:
            path: Path to save to
        """
        pass
    
    @abstractmethod
    def load(self, path: str) -> None:
        """
        Load store from disk.
        
        Args:
            path: Path to load from
        """
        pass
    
    @abstractmethod
    def clear(self) -> None:
        """Clear all embeddings from store."""
        pass
    
    @abstractmethod
    def verify_integrity(self) -> bool:
        """
        Verify store integrity and consistency.
        
        Returns:
            True if store is consistent, False if issues found
        """
        pass
    
    @abstractmethod
    def rebuild_from_chunks(self, chunks_data: List[Dict[str, Any]]) -> bool:
        """
        Rebuild store from chunk data.
        
        Useful for recovering from corruption or migration.
        
        Args:
            chunks_data: List of dicts with embedding and metadata
            
        Returns:
            True if rebuild successful
        """
        pass
    
    @abstractmethod
    def get_metadata(self, embedding_id: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for an embedding.
        
        Args:
            embedding_id: ID of embedding
            
        Returns:
            Metadata dict or None if not found
        """
        pass
