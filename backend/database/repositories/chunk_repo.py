"""
Document Chunk Repository
=========================
CRUD operations for DocumentChunk model.
chunk_text is the ONLY source of truth for chunk content.
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
import logging

from backend.database.models import DocumentChunk, Document

logger = logging.getLogger(__name__)


class ChunkRepository:
    """Repository for document chunk management."""
    
    def __init__(self, session: Session):
        """Initialize with SQLAlchemy session."""
        self.session = session
    
    def create_chunk(
        self,
        doc_id: int,
        chunk_text: str,
        position: int,
        token_count: Optional[int] = None,
        embedding_id: Optional[str] = None
    ) -> DocumentChunk:
        """
        Create a new document chunk.
        
        Args:
            doc_id: ID of parent document (FK)
            chunk_text: Text content of chunk (ONLY source of truth)
            position: Position/index in document (0, 1, 2, ...)
            token_count: Number of tokens in chunk
            embedding_id: ID of embedding in FAISS vector store
        
        Returns:
            DocumentChunk: Created chunk
        
        Raises:
            ValueError: If document not found or data invalid
        """
        if not chunk_text or len(chunk_text.strip()) == 0:
            raise ValueError("Chunk text cannot be empty")
        
        # Verify document exists
        doc = self.session.query(Document).filter(
            Document.id == doc_id
        ).first()
        
        if not doc:
            raise ValueError(f"Document {doc_id} not found")
        
        chunk = DocumentChunk(
            doc_id=doc_id,
            chunk_text=chunk_text,
            position=position,
            token_count=token_count,
            embedding_id=embedding_id,
            created_at=datetime.utcnow(),
        )
        
        try:
            self.session.add(chunk)
            self.session.commit()
            logger.info(f"Chunk created: {chunk.id} (doc={doc_id}, position={position})")
            return chunk
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error creating chunk: {e}")
            raise
    
    def get_by_id(self, chunk_id: int) -> Optional[DocumentChunk]:
        """
        Get chunk by ID.
        
        Args:
            chunk_id: Chunk ID
        
        Returns:
            DocumentChunk or None if not found
        """
        try:
            chunk = self.session.query(DocumentChunk).filter(
                DocumentChunk.id == chunk_id
            ).first()
            
            return chunk
        except Exception as e:
            logger.error(f"Error getting chunk {chunk_id}: {e}")
            return None
    
    def get_by_ids(self, chunk_ids: List[int]) -> List[DocumentChunk]:
        """
        Get multiple chunks by IDs (batch fetch).
        IMPORTANT: Returns chunks with chunk_text (ONLY source of truth).
        
        Args:
            chunk_ids: List of chunk IDs
        
        Returns:
            List of DocumentChunks in same order as input IDs
        """
        try:
            if not chunk_ids:
                return []
            
            # Query in order of IDs provided
            chunks_dict = {}
            chunks = self.session.query(DocumentChunk).filter(
                DocumentChunk.id.in_(chunk_ids)
            ).all()
            
            for chunk in chunks:
                chunks_dict[chunk.id] = chunk
            
            # Return in original order
            ordered_chunks = [chunks_dict.get(chunk_id) for chunk_id in chunk_ids]
            return [c for c in ordered_chunks if c is not None]
        except Exception as e:
            logger.error(f"Error getting chunks by IDs: {e}")
            return []
    
    def get_by_embedding_id(self, embedding_id: str) -> Optional[DocumentChunk]:
        """
        Get chunk by embedding ID (for FAISS index lookup).
        
        Args:
            embedding_id: ID in FAISS vector store (format: "emb_<chunk_id>")
        
        Returns:
            DocumentChunk or None if not found
        """
        try:
            chunk = self.session.query(DocumentChunk).filter(
                DocumentChunk.embedding_id == embedding_id
            ).first()
            
            return chunk
        except Exception as e:
            logger.error(f"Error getting chunk by embedding {embedding_id}: {e}")
            return None
    
    def get_by_doc_id(self, doc_id: int) -> List[DocumentChunk]:
        """
        Get all chunks for a document, ordered by position.
        
        Args:
            doc_id: Document ID
        
        Returns:
            List of chunks ordered by position
        """
        try:
            chunks = self.session.query(DocumentChunk).filter(
                DocumentChunk.doc_id == doc_id
            ).order_by(DocumentChunk.position).all()
            
            return chunks
        except Exception as e:
            logger.error(f"Error getting chunks for document {doc_id}: {e}")
            return []
    
    def get_by_doc_id_first(self, doc_id: int) -> Optional[DocumentChunk]:
        """
        Get first chunk of a document (position=0).
        
        Args:
            doc_id: Document ID
        
        Returns:
            First DocumentChunk or None if not found
        """
        try:
            chunk = self.session.query(DocumentChunk).filter(
                and_(
                    DocumentChunk.doc_id == doc_id,
                    DocumentChunk.position == 0
                )
            ).first()
            
            return chunk
        except Exception as e:
            logger.error(f"Error getting first chunk for document {doc_id}: {e}")
            return None
    
    def update_embedding_id(self, chunk_id: int, embedding_id: str) -> bool:
        """
        Update embedding ID for a chunk (after adding to FAISS).
        
        Args:
            chunk_id: Chunk ID
            embedding_id: New embedding ID in FAISS (format: "emb_<chunk_id>")
        
        Returns:
            True if successful, False otherwise
        """
        try:
            chunk = self.session.query(DocumentChunk).filter(
                DocumentChunk.id == chunk_id
            ).first()
            
            if not chunk:
                logger.warning(f"Chunk not found: {chunk_id}")
                return False
            
            chunk.embedding_id = embedding_id
            self.session.commit()
            
            logger.info(f"Updated chunk {chunk_id} embedding ID to {embedding_id}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error updating embedding ID: {e}")
            return False
    
    def delete_by_doc_id(self, doc_id: int) -> int:
        """
        Delete all chunks for a document.
        
        Args:
            doc_id: Document ID
        
        Returns:
            Number of chunks deleted
        """
        try:
            chunks = self.session.query(DocumentChunk).filter(
                DocumentChunk.doc_id == doc_id
            ).all()
            
            count = len(chunks)
            for chunk in chunks:
                self.session.delete(chunk)
            
            self.session.commit()
            logger.info(f"Deleted {count} chunks for document {doc_id}")
            return count
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting chunks: {e}")
            return 0
    
    def delete_by_id(self, chunk_id: int) -> bool:
        """
        Delete a single chunk by ID.
        
        Args:
            chunk_id: Chunk ID
        
        Returns:
            True if successful, False otherwise
        """
        try:
            chunk = self.session.query(DocumentChunk).filter(
                DocumentChunk.id == chunk_id
            ).first()
            
            if not chunk:
                logger.warning(f"Chunk not found: {chunk_id}")
                return False
            
            self.session.delete(chunk)
            self.session.commit()
            
            logger.info(f"Deleted chunk: {chunk_id}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting chunk {chunk_id}: {e}")
            return False
    
    def get_all(self, limit: int = 10000) -> List[DocumentChunk]:
        """
        Get all chunks (for rebuilding vector store).
        
        Args:
            limit: Maximum number of results
        
        Returns:
            List of all chunks
        """
        try:
            chunks = self.session.query(DocumentChunk).limit(limit).all()
            return chunks
        except Exception as e:
            logger.error(f"Error getting all chunks: {e}")
            return []
    
    def count(self) -> int:
        """Count total chunks in database."""
        try:
            return self.session.query(DocumentChunk).count()
        except Exception as e:
            logger.error(f"Error counting chunks: {e}")
            return 0
    
    def count_with_embeddings(self) -> int:
        """Count chunks that have been added to vector store."""
        try:
            return self.session.query(DocumentChunk).filter(
                DocumentChunk.embedding_id != None
            ).count()
        except Exception as e:
            logger.error(f"Error counting chunks with embeddings: {e}")
            return 0
    
    def get_without_embeddings(self, limit: int = 100) -> List[DocumentChunk]:
        """
        Get chunks that haven't been added to vector store yet.
        
        Args:
            limit: Maximum number of results
        
        Returns:
            List of chunks without embeddings
        """
        try:
            chunks = self.session.query(DocumentChunk).filter(
                DocumentChunk.embedding_id == None
            ).limit(limit).all()
            
            return chunks
        except Exception as e:
            logger.error(f"Error getting chunks without embeddings: {e}")
            return []
