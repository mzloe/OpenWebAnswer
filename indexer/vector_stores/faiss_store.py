"""
FAISS Vector Store Implementation
==================================
In-memory vector store backed by Facebook FAISS for efficient similarity search.

Provides:
- FAISSVectorStore: FAISS-based implementation of VectorStore interface
- Efficient similarity search with L2 distance
- Batch operations for high throughput
- Disk persistence and loading
- Comprehensive logging and rate limiting
"""

import logging
import os
import time
import json
from typing import List, Dict, Any, Optional
from datetime import datetime

try:
    import faiss
    import numpy as np
except ImportError:
    faiss = None
    np = None

from ..vector_store import VectorStore, VectorSearchResult

# Configure module logger
logger = logging.getLogger(__name__)


class FAISSVectorStore(VectorStore):
    """
    FAISS-based vector store implementation.
    
    Features:
    - L2 distance-based similarity search
    - Efficient batch operations
    - Disk persistence
    - Comprehensive logging
    - Rate limiting support
    """
    
    def __init__(
        self,
        dimension: int,
        index_path: Optional[str] = None,
        rate_limit_delay_ms: int = 0
    ):
        """
        Initialize FAISS vector store.
        
        Args:
            dimension: Embedding dimension
            index_path: Path to save/load index (optional)
            rate_limit_delay_ms: Delay in ms between operations
            
        Raises:
            ImportError: If faiss not installed
            ValueError: If dimension invalid
        """
        if faiss is None or np is None:
            raise ImportError(
                "faiss not installed. "
                "Install with: pip install faiss-cpu"
            )
        
        if dimension <= 0:
            raise ValueError(f"Dimension must be > 0, got {dimension}")
        
        super().__init__(dimension)
        
        self.index_path = index_path
        self.rate_limit_delay_ms = rate_limit_delay_ms
        self._last_operation_time = None
        
        # Initialize FAISS index
        self.index = faiss.IndexFlatL2(dimension)
        
        # Store metadata separately
        self.metadata_store: Dict[int, Dict[str, Any]] = {}
        self.id_counter = 0
        
        logger.info(
            f"Initialized FAISSVectorStore (dimension={dimension}, "
            f"index_path={index_path})"
        )
    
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
            
        Raises:
            ValueError: If embedding dimension incorrect
        """
        if len(embedding) != self.dimension:
            raise ValueError(
                f"Embedding dimension mismatch: "
                f"expected {self.dimension}, got {len(embedding)}"
            )
        
        logger.debug(f"Adding embedding (id={self.id_counter})")
        
        # Convert to numpy array
        embedding_array = np.array([embedding], dtype=np.float32)
        
        # Add to FAISS index
        self.index.add(embedding_array)
        
        # Store metadata
        embedding_id = str(self.id_counter)
        self.metadata_store[self.id_counter] = {
            "embedding_id": embedding_id,
            **(metadata or {}),
            "added_at": datetime.utcnow().isoformat()
        }
        
        self.id_counter += 1
        
        self._apply_rate_limit()
        
        return embedding_id
    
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
            
        Raises:
            ValueError: If dimensions mismatch
        """
        if not embeddings:
            raise ValueError("Embeddings list cannot be empty")
        
        logger.info(f"Batch adding {len(embeddings)} embeddings")
        start_time = time.time()
        
        # Validate dimensions
        for i, emb in enumerate(embeddings):
            if len(emb) != self.dimension:
                raise ValueError(
                    f"Embedding {i} dimension mismatch: "
                    f"expected {self.dimension}, got {len(emb)}"
                )
        
        # Convert to numpy array
        embeddings_array = np.array(embeddings, dtype=np.float32)
        
        # Add to FAISS index
        self.index.add(embeddings_array)
        
        # Store metadata
        embedding_ids = []
        for i, metadata in enumerate(metadatas or [{}] * len(embeddings)):
            embedding_id = str(self.id_counter)
            self.metadata_store[self.id_counter] = {
                "embedding_id": embedding_id,
                **(metadata or {}),
                "added_at": datetime.utcnow().isoformat()
            }
            embedding_ids.append(embedding_id)
            self.id_counter += 1
        
        elapsed_ms = (time.time() - start_time) * 1000
        logger.info(
            f"Batch add complete: {len(embeddings)} embeddings "
            f"in {elapsed_ms:.2f}ms"
        )
        
        self._apply_rate_limit()
        
        return embedding_ids
    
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
            
        Raises:
            ValueError: If embedding dimension incorrect
        """
        if len(embedding) != self.dimension:
            raise ValueError(
                f"Query dimension mismatch: "
                f"expected {self.dimension}, got {len(embedding)}"
            )
        
        logger.debug(f"Searching for top {top_k} similar embeddings")
        
        if self.index.ntotal == 0:
            logger.debug("Index is empty, returning no results")
            return []
        
        # Ensure top_k doesn't exceed index size
        effective_k = min(top_k, self.index.ntotal)
        
        # Convert query to numpy array
        query_array = np.array([embedding], dtype=np.float32)
        
        # Search
        distances, indices = self.index.search(query_array, effective_k)
        
        # Convert results
        results = []
        for idx, distance in zip(indices[0], distances[0]):
            if distance_threshold is not None and distance > distance_threshold:
                continue
            
            metadata = self.metadata_store.get(int(idx), {})
            results.append(
                VectorSearchResult(
                    embedding_id=metadata.get("embedding_id", str(idx)),
                    distance=float(distance),
                    metadata=metadata
                )
            )
        
        logger.debug(f"Search returned {len(results)} results")
        
        self._apply_rate_limit()
        
        return results
    
    def delete(self, embedding_id: str) -> bool:
        """
        Delete embedding by ID.
        
        Note: FAISS doesn't support deletion, so we mark as deleted in metadata.
        
        Args:
            embedding_id: ID of embedding to delete
            
        Returns:
            True if deleted, False if not found
        """
        logger.debug(f"Deleting embedding: {embedding_id}")
        
        # Find and mark as deleted
        for idx, metadata in self.metadata_store.items():
            if metadata.get("embedding_id") == embedding_id:
                metadata["deleted"] = True
                metadata["deleted_at"] = datetime.utcnow().isoformat()
                logger.info(f"Marked embedding as deleted: {embedding_id}")
                return True
        
        logger.warning(f"Embedding not found: {embedding_id}")
        return False
    
    def get_size(self) -> int:
        """
        Get number of embeddings in store.
        
        Returns:
            Number of stored embeddings
        """
        size = self.index.ntotal
        logger.debug(f"Index size: {size}")
        return size
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector store.
        
        Returns:
            Dict with size, memory usage, etc.
        """
        total_count = self.index.ntotal
        deleted_count = sum(
            1 for m in self.metadata_store.values()
            if m.get("deleted", False)
        )
        
        stats = {
            "total_embeddings": total_count,
            "deleted_count": deleted_count,
            "active_embeddings": total_count - deleted_count,
            "dimension": self.dimension,
            "index_type": "FlatL2",
            "memory_estimated_mb": (total_count * self.dimension * 4) / (1024 * 1024)
        }
        
        logger.debug(f"Stats: {stats}")
        return stats
    
    def save(self, path: str) -> None:
        """
        Persist store to disk.
        
        Args:
            path: Path to save to
        """
        logger.info(f"Saving vector store to {path}")
        
        os.makedirs(path, exist_ok=True)
        
        # Save FAISS index
        index_file = os.path.join(path, "faiss.index")
        faiss.write_index(self.index, index_file)
        logger.debug(f"Saved FAISS index to {index_file}")
        
        # Save metadata
        metadata_file = os.path.join(path, "metadata.json")
        with open(metadata_file, "w") as f:
            # Convert int keys to strings for JSON
            metadata_dict = {
                str(k): v for k, v in self.metadata_store.items()
            }
            json.dump(
                {
                    "id_counter": self.id_counter,
                    "metadata": metadata_dict,
                    "dimension": self.dimension,
                    "saved_at": datetime.utcnow().isoformat()
                },
                f,
                indent=2
            )
        logger.debug(f"Saved metadata to {metadata_file}")
        
        logger.info(f"Vector store saved successfully")
    
    def load(self, path: str) -> None:
        """
        Load store from disk.
        
        Args:
            path: Path to load from
        """
        logger.info(f"Loading vector store from {path}")
        
        # Load FAISS index
        index_file = os.path.join(path, "faiss.index")
        if not os.path.exists(index_file):
            raise FileNotFoundError(f"Index file not found: {index_file}")
        
        self.index = faiss.read_index(index_file)
        logger.debug(f"Loaded FAISS index from {index_file}")
        
        # Load metadata
        metadata_file = os.path.join(path, "metadata.json")
        if os.path.exists(metadata_file):
            with open(metadata_file, "r") as f:
                data = json.load(f)
                self.id_counter = data.get("id_counter", 0)
                # Convert string keys back to ints
                self.metadata_store = {
                    int(k): v for k, v in data.get("metadata", {}).items()
                }
            logger.debug(f"Loaded metadata from {metadata_file}")
        
        logger.info(f"Vector store loaded successfully")
    
    def clear(self) -> None:
        """Clear all embeddings from store."""
        logger.warning("Clearing vector store")
        
        # Reset FAISS index
        self.index = faiss.IndexFlatL2(self.dimension)
        
        # Clear metadata
        self.metadata_store.clear()
        self.id_counter = 0
        
        logger.info("Vector store cleared")
    
    def _apply_rate_limit(self) -> None:
        """Apply rate limiting between operations."""
        if self.rate_limit_delay_ms <= 0:
            return
        
        if self._last_operation_time is not None:
            elapsed_ms = (time.time() - self._last_operation_time) * 1000
            remaining_ms = self.rate_limit_delay_ms - elapsed_ms
            
            if remaining_ms > 0:
                logger.debug(f"Rate limiting: sleeping {remaining_ms:.0f}ms")
                time.sleep(remaining_ms / 1000)
        
        self._last_operation_time = time.time()
