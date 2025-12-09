"""
Indexer Module
==============
High-level API for managing indexed documents and their embeddings.

This module provides the Indexer class which orchestrates:
- Document embedding generation
- Storage in vector index
- Metadata persistence
- Document lifecycle management (create, update, delete)
- Index statistics and monitoring

The Indexer acts as the central orchestration point between:
- EmbeddingEngine: generates embeddings from text
- VectorStore: stores embeddings and enables similarity search
- Document tracking: maintains document-to-embedding mappings
"""

import logging
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime

from .vector_store import VectorStore
from .models import IndexedDoc

# Configure module logger
logger = logging.getLogger(__name__)


class Indexer:
    """
    High-level indexing API for managing documents.
    
    Orchestrates embedding generation, vector storage, and metadata persistence.
    Provides a clean interface for document indexing workflows.
    
    Features:
    - Single and batch document indexing
    - Document update and deletion
    - Metadata persistence
    - Index statistics and monitoring
    - Error handling and logging
    """
    
    def __init__(self, vector_store: VectorStore, embedding_engine: Any):
        """
        Initialize indexer.
        
        Args:
            vector_store: VectorStore implementation (FAISS, Weaviate, etc.)
            embedding_engine: EmbeddingEngine instance for generating embeddings
            
        Raises:
            TypeError: If vector_store or embedding_engine invalid
            
        Example:
            >>> from indexer import Indexer
            >>> from indexer.vector_stores import FAISSVectorStore
            >>> from embedding import EmbeddingEngine
            >>> 
            >>> store = FAISSVectorStore(dimension=384)
            >>> engine = EmbeddingEngine()
            >>> indexer = Indexer(store, engine)
        """
        if vector_store is None:
            raise TypeError("vector_store cannot be None")
        if embedding_engine is None:
            raise TypeError("embedding_engine cannot be None")
        
        self.vector_store = vector_store
        self.embedding_engine = embedding_engine
        
        # Track indexed documents: doc_id -> IndexedDoc
        self.documents: Dict[str, IndexedDoc] = {}
        
        # Track chunk-to-doc mappings: embedding_id -> doc_id
        self.chunk_to_doc: Dict[str, str] = {}
        
        logger.info(
            "Initialized Indexer with vector_store and embedding_engine"
        )
    
    def index_document(
        self,
        url: str,
        chunks: List[str],
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Index a document and its text chunks.
        
        Generates embeddings for all chunks, stores them in the vector index,
        and maintains metadata for retrieval.
        
        Args:
            url: Source URL of the document
            chunks: List of text chunks to index
            title: Document title (optional, defaults to URL)
            metadata: Additional metadata dict (optional)
            
        Returns:
            Document ID for future reference
            
        Raises:
            ValueError: If url or chunks empty
            RuntimeError: If embedding or storage fails
            
        Example:
            >>> doc_id = indexer.index_document(
            ...     url="https://example.com/article",
            ...     chunks=["Introduction text...", "Body text..."],
            ...     title="Example Article",
            ...     metadata={"author": "John Doe", "category": "tech"}
            ... )
            >>> print(f"Indexed as: {doc_id}")
        """
        if not url or not url.strip():
            raise ValueError("URL cannot be empty")
        
        if not chunks:
            raise ValueError("Chunks list cannot be empty")
        
        # Filter empty chunks
        chunks = [c.strip() for c in chunks if c.strip()]
        if not chunks:
            raise ValueError("All chunks were empty after filtering")
        
        try:
            # Generate document ID
            doc_id = str(uuid.uuid4())
            
            # Use URL as title if not provided
            if title is None:
                title = url[:50]  # Truncate long URLs
            
            # Initialize metadata
            if metadata is None:
                metadata = {}
            
            logger.info(
                f"Starting to index document: url={url}, "
                f"chunks={len(chunks)}, doc_id={doc_id}"
            )
            
            # Generate embeddings for all chunks
            try:
                batch_result = self.embedding_engine.embed_batch(chunks)
                embeddings = batch_result.embeddings
                processing_time_ms = batch_result.processing_time_ms
                
                logger.info(
                    f"Generated embeddings for {len(embeddings)} chunks "
                    f"in {processing_time_ms:.2f}ms"
                )
            except Exception as e:
                logger.error(f"Failed to generate embeddings: {e}")
                raise RuntimeError(f"Embedding generation failed: {e}")
            
            # Store embeddings in vector store
            try:
                embedding_ids = self.vector_store.add_batch(
                    embeddings,
                    metadatas=[
                        {
                            "doc_id": doc_id,
                            "chunk_index": i,
                            "chunk_text": chunk[:200],  # Store preview
                            "url": url
                        }
                        for i, chunk in enumerate(chunks)
                    ]
                )
                
                logger.info(
                    f"Stored {len(embedding_ids)} embeddings "
                    f"in vector store for doc_id={doc_id}"
                )
            except Exception as e:
                logger.error(f"Failed to store embeddings: {e}")
                raise RuntimeError(f"Vector store insertion failed: {e}")
            
            # Create and store document record
            doc = IndexedDoc(
                doc_id=doc_id,
                url=url,
                title=title,
                chunks=chunks,
                embeddings=embeddings,
                metadata=metadata
            )
            self.documents[doc_id] = doc
            
            # Track chunk-to-doc mappings
            for embedding_id in embedding_ids:
                self.chunk_to_doc[embedding_id] = doc_id
            
            logger.info(
                f"Successfully indexed document: doc_id={doc_id}, "
                f"url={url}, chunks={len(chunks)}"
            )
            
            return doc_id
        
        except Exception as e:
            logger.error(f"Failed to index document: {e}")
            raise
    
    def index_batch(
        self,
        documents: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Index multiple documents efficiently.
        
        Processes multiple documents, generating embeddings and storing
        them in batch operations for better performance.
        
        Args:
            documents: List of dicts with keys:
                - url (str, required): Document URL
                - chunks (List[str], required): Text chunks
                - title (str, optional): Document title
                - metadata (Dict, optional): Additional metadata
        
        Returns:
            List of document IDs for indexed documents
            
        Raises:
            ValueError: If documents list empty or invalid format
            RuntimeError: If indexing fails
            
        Example:
            >>> docs = [
            ...     {
            ...         "url": "https://example1.com",
            ...         "chunks": ["Text chunk 1", "Text chunk 2"],
            ...         "title": "Example 1"
            ...     },
            ...     {
            ...         "url": "https://example2.com",
            ...         "chunks": ["Another chunk"],
            ...         "title": "Example 2"
            ...     }
            ... ]
            >>> doc_ids = indexer.index_batch(docs)
        """
        if not documents:
            raise ValueError("Documents list cannot be empty")
        
        doc_ids = []
        failed = []
        
        logger.info(f"Starting batch indexing of {len(documents)} documents")
        
        for i, doc in enumerate(documents):
            try:
                url = doc.get("url")
                chunks = doc.get("chunks", [])
                title = doc.get("title")
                metadata = doc.get("metadata")
                
                if not url or not chunks:
                    logger.warning(
                        f"Skipping document {i}: missing url or chunks"
                    )
                    failed.append((i, "Missing url or chunks"))
                    continue
                
                doc_id = self.index_document(
                    url=url,
                    chunks=chunks,
                    title=title,
                    metadata=metadata
                )
                doc_ids.append(doc_id)
                
            except Exception as e:
                logger.error(f"Failed to index document {i}: {e}")
                failed.append((i, str(e)))
        
        logger.info(
            f"Batch indexing complete: {len(doc_ids)} succeeded, "
            f"{len(failed)} failed"
        )
        
        if failed:
            logger.warning(f"Failed documents: {failed}")
        
        return doc_ids
    
    def update_document(
        self,
        doc_id: str,
        chunks: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update an existing document's chunks and embeddings.
        
        Deletes old embeddings, generates new ones, and updates vector store.
        
        Args:
            doc_id: Document ID to update
            chunks: New list of text chunks
            metadata: Updated metadata (optional, merges with existing)
            
        Returns:
            True if successful, False if document not found
            
        Raises:
            ValueError: If chunks empty
            RuntimeError: If update fails
            
        Example:
            >>> success = indexer.update_document(
            ...     doc_id="abc-123",
            ...     chunks=["Updated chunk 1", "Updated chunk 2"],
            ...     metadata={"updated_at": "2024-01-01"}
            ... )
        """
        if doc_id not in self.documents:
            logger.warning(f"Document not found: doc_id={doc_id}")
            return False
        
        if not chunks:
            raise ValueError("Chunks list cannot be empty")
        
        chunks = [c.strip() for c in chunks if c.strip()]
        if not chunks:
            raise ValueError("All chunks were empty after filtering")
        
        try:
            doc = self.documents[doc_id]
            
            logger.info(
                f"Updating document: doc_id={doc_id}, "
                f"old_chunks={len(doc.chunks)}, new_chunks={len(chunks)}"
            )
            
            # Delete old embeddings from vector store
            old_chunk_count = len(doc.chunks)
            for embedding_id in self.chunk_to_doc.copy():
                if self.chunk_to_doc[embedding_id] == doc_id:
                    try:
                        self.vector_store.delete(embedding_id)
                        del self.chunk_to_doc[embedding_id]
                    except Exception as e:
                        logger.warning(f"Failed to delete embedding: {e}")
            
            logger.info(f"Deleted {old_chunk_count} old embeddings")
            
            # Generate new embeddings
            try:
                batch_result = self.embedding_engine.embed_batch(chunks)
                embeddings = batch_result.embeddings
            except Exception as e:
                logger.error(f"Failed to generate embeddings: {e}")
                raise RuntimeError(f"Embedding generation failed: {e}")
            
            # Store new embeddings
            try:
                embedding_ids = self.vector_store.add_batch(
                    embeddings,
                    metadatas=[
                        {
                            "doc_id": doc_id,
                            "chunk_index": i,
                            "chunk_text": chunk[:200],
                            "url": doc.url
                        }
                        for i, chunk in enumerate(chunks)
                    ]
                )
            except Exception as e:
                logger.error(f"Failed to store embeddings: {e}")
                raise RuntimeError(f"Vector store insertion failed: {e}")
            
            # Update document record
            doc.chunks = chunks
            doc.embeddings = embeddings
            if metadata:
                doc.metadata.update(metadata)
            
            # Update mappings
            for embedding_id in embedding_ids:
                self.chunk_to_doc[embedding_id] = doc_id
            
            logger.info(
                f"Successfully updated document: doc_id={doc_id}, "
                f"new_chunks={len(chunks)}"
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to update document: {e}")
            raise
    
    def delete_document(self, doc_id: str) -> bool:
        """
        Delete a document and its embeddings from index.
        
        Removes all associated embeddings from vector store and cleans up
        metadata and mappings.
        
        Args:
            doc_id: Document ID to delete
            
        Returns:
            True if deleted, False if not found
            
        Example:
            >>> success = indexer.delete_document("abc-123")
            >>> print(f"Document deleted: {success}")
        """
        if doc_id not in self.documents:
            logger.warning(f"Document not found for deletion: doc_id={doc_id}")
            return False
        
        try:
            logger.info(f"Deleting document: doc_id={doc_id}")
            
            doc = self.documents[doc_id]
            deleted_count = 0
            
            # Delete all embeddings for this document
            for embedding_id in self.chunk_to_doc.copy():
                if self.chunk_to_doc[embedding_id] == doc_id:
                    try:
                        self.vector_store.delete(embedding_id)
                        del self.chunk_to_doc[embedding_id]
                        deleted_count += 1
                    except Exception as e:
                        logger.warning(f"Failed to delete embedding: {e}")
            
            # Remove document record
            del self.documents[doc_id]
            
            logger.info(
                f"Successfully deleted document: doc_id={doc_id}, "
                f"embeddings_deleted={deleted_count}"
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to delete document: {e}")
            raise
    
    def get_document(self, doc_id: str) -> Optional[IndexedDoc]:
        """
        Retrieve a document by ID.
        
        Args:
            doc_id: Document ID
            
        Returns:
            IndexedDoc object if found, None otherwise
        """
        return self.documents.get(doc_id)
    
    def list_documents(self) -> List[IndexedDoc]:
        """
        List all indexed documents.
        
        Returns:
            List of all IndexedDoc objects
        """
        return list(self.documents.values())
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive index statistics.
        
        Returns:
            Dict with statistics:
            - total_documents: Total indexed documents
            - total_chunks: Total text chunks
            - total_embeddings: Total embeddings in store
            - documents: Dict of document IDs to chunk counts
            - vector_store_stats: Stats from vector store
            - indexed_at: Timestamp
        """
        try:
            vector_stats = self.vector_store.get_stats()
            
            total_chunks = sum(len(doc.chunks) for doc in self.documents.values())
            
            stats = {
                "total_documents": len(self.documents),
                "total_chunks": total_chunks,
                "total_embeddings": len(self.chunk_to_doc),
                "documents": {
                    doc_id: len(doc.chunks)
                    for doc_id, doc in self.documents.items()
                },
                "vector_store_stats": vector_stats,
                "indexed_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Index stats: {len(self.documents)} documents, "
                f"{total_chunks} chunks, {len(self.chunk_to_doc)} embeddings"
            )
            
            return stats
        
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            raise


if __name__ == "__main__":
    """
    Demo: Index sample documents and perform searches.
    """
    import sys
    from embedding import EmbeddingEngine
    from vector_stores import FAISSVectorStore
    
    # Initialize components
    print("\n" + "="*60)
    print("INDEXER DEMO")
    print("="*60)
    
    print("\n1. Initializing embedding engine...")
    embedding_engine = EmbeddingEngine()
    print(f"   ✓ Embedding dimension: {embedding_engine.get_embedding_dimension()}")
    
    print("\n2. Initializing vector store...")
    vector_store = FAISSVectorStore(
        dimension=embedding_engine.get_embedding_dimension()
    )
    print("   ✓ FAISS vector store ready")
    
    print("\n3. Initializing indexer...")
    indexer = Indexer(vector_store, embedding_engine)
    print("   ✓ Indexer ready")
    
    # Sample documents
    sample_docs = [
        {
            "url": "https://example.com/python",
            "title": "Python Programming",
            "chunks": [
                "Python is a high-level programming language.",
                "It emphasizes code readability and simplicity.",
                "Python supports multiple programming paradigms."
            ],
            "metadata": {"category": "programming", "language": "en"}
        },
        {
            "url": "https://example.com/machine-learning",
            "title": "Machine Learning Basics",
            "chunks": [
                "Machine learning is a subset of artificial intelligence.",
                "It involves training algorithms on data.",
                "Neural networks are powerful for deep learning tasks."
            ],
            "metadata": {"category": "ml", "language": "en"}
        },
        {
            "url": "https://example.com/web-dev",
            "title": "Web Development",
            "chunks": [
                "Web development involves frontend and backend work.",
                "JavaScript is essential for frontend development.",
                "Frameworks like React and Vue simplify frontend coding."
            ],
            "metadata": {"category": "web", "language": "en"}
        }
    ]
    
    # Demo 1: Index single document
    print("\n4. Indexing single document...")
    doc_id = indexer.index_document(
        url=sample_docs[0]["url"],
        chunks=sample_docs[0]["chunks"],
        title=sample_docs[0]["title"],
        metadata=sample_docs[0]["metadata"]
    )
    print(f"   ✓ Indexed: {doc_id[:8]}...")
    
    # Demo 2: Batch indexing
    print("\n5. Batch indexing remaining documents...")
    remaining_docs = sample_docs[1:]
    doc_ids = indexer.index_batch(remaining_docs)
    print(f"   ✓ Indexed {len(doc_ids)} documents")
    
    # Demo 3: Show index stats
    print("\n6. Index statistics:")
    stats = indexer.get_stats()
    print(f"   Total documents: {stats['total_documents']}")
    print(f"   Total chunks: {stats['total_chunks']}")
    print(f"   Total embeddings: {stats['total_embeddings']}")
    
    # Demo 4: List documents
    print("\n7. Indexed documents:")
    for i, doc in enumerate(indexer.list_documents(), 1):
        print(f"   {i}. {doc.title} ({len(doc.chunks)} chunks)")
    
    # Demo 5: Update document
    print("\n8. Updating a document...")
    updated_chunks = [
        "Python was created by Guido van Rossum in 1989.",
        "It's used for web development, data science, and automation.",
        "Python has a large and active community."
    ]
    success = indexer.update_document(doc_id, updated_chunks)
    print(f"   ✓ Updated: {success}")
    
    # Demo 6: Get document
    print("\n9. Retrieving document by ID...")
    doc = indexer.get_document(doc_id)
    if doc:
        print(f"   ✓ Retrieved: {doc.title}")
        print(f"   ✓ Chunks: {len(doc.chunks)}")
    
    # Demo 7: Delete document
    print("\n10. Deleting a document...")
    success = indexer.delete_document(doc_id)
    print(f"   ✓ Deleted: {success}")
    
    # Demo 8: Final stats
    print("\n11. Final statistics:")
    stats = indexer.get_stats()
    print(f"   Total documents: {stats['total_documents']}")
    print(f"   Total chunks: {stats['total_chunks']}")
    print(f"   Total embeddings: {stats['total_embeddings']}")
    
    print("\n" + "="*60)
    print("DEMO COMPLETE")
    print("="*60 + "\n")
