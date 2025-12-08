"""
Vector Store Abstract Interface
===============================
Abstract base class for vector store implementations.

TODO:
- [ ] Define VectorStore abstract class
- [ ] Define required methods: add, search, delete, batch_add
- [ ] Define IndexMetadata structure
"""


class VectorStore:
    """Abstract interface for vector stores."""
    
    def add(self, embedding: list, metadata: dict = None) -> str:
        """
        Add an embedding to the store.
        
        Args:
            embedding: Embedding vector
            metadata: Associated metadata (url, chunk_index, etc.)
            
        Returns:
            ID of the stored embedding
        """
        raise NotImplementedError
    
    def search(self, embedding: list, top_k: int = 5) -> list:
        """
        Search for similar embeddings.
        
        Args:
            embedding: Query embedding vector
            top_k: Number of results to return
            
        Returns:
            List of (id, score, metadata) tuples
        """
        raise NotImplementedError
    
    def delete(self, embedding_id: str) -> bool:
        """
        Delete an embedding from the store.
        
        Args:
            embedding_id: ID of embedding to delete
            
        Returns:
            True if deleted, False if not found
        """
        raise NotImplementedError
    
    def batch_add(self, embeddings: list, metadatas: list = None) -> list:
        """
        Add multiple embeddings at once.
        
        Args:
            embeddings: List of embedding vectors
            metadatas: List of metadata dicts (optional)
            
        Returns:
            List of embedding IDs
        """
        raise NotImplementedError
    
    def get_stats(self) -> dict:
        """
        Get statistics about the vector store.
        
        Returns:
            Dict with size, memory usage, etc.
        """
        raise NotImplementedError
