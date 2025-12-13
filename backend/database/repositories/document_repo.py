"""
Document Repository
===================
CRUD operations for Document model (metadata only - no content stored).
Archive strategy for old documents instead of deletion.
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
import logging

from backend.database.models import Document

logger = logging.getLogger(__name__)


class DocumentRepository:
    """Repository for document management with archive strategy."""
    
    def __init__(self, session: Session):
        """Initialize with SQLAlchemy session."""
        self.session = session
    
    def create_document(
        self,
        url: str,
        title: Optional[str] = None,
        domain: Optional[str] = None,
        quality_score: float = 0.5,
        chunk_count: int = 0
    ) -> Document:
        """
        Create a new document (metadata only, no content stored).
        
        Args:
            url: Document URL (UNIQUE)
            title: Document title
            domain: Domain extracted from URL
            quality_score: Quality score 0.0-1.0
            chunk_count: Number of chunks (set when chunks are created)
        
        Returns:
            Document: Created document
        
        Raises:
            ValueError: If URL is empty
        """
        if not url or len(url.strip()) == 0:
            raise ValueError("Document URL cannot be empty")
        
        # Check for duplicate URL
        existing = self.get_by_url(url)
        if existing and not existing.is_archived:
            logger.info(f"Document already exists: {url}")
            return existing
        
        # Create new document
        doc = Document(
            url=url,
            title=title,
            domain=domain,
            quality_score=max(0.0, min(1.0, quality_score)),
            chunk_count=chunk_count,
            is_archived=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        
        try:
            self.session.add(doc)
            self.session.commit()
            logger.info(f"Document created: {doc.id} (url={url})")
            return doc
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error creating document: {e}")
            raise
    
    def get_by_id(self, document_id: int) -> Optional[Document]:
        """
        Get unarchived document by ID.
        
        Args:
            document_id: Document ID
        
        Returns:
            Document or None if not found or archived
        """
        try:
            doc = self.session.query(Document).filter(
                and_(
                    Document.id == document_id,
                    Document.is_archived == False
                )
            ).first()
            
            return doc
        except Exception as e:
            logger.error(f"Error getting document {document_id}: {e}")
            return None
    
    def get_by_url(self, url: str) -> Optional[Document]:
        """
        Get unarchived document by URL.
        
        Args:
            url: Document URL
        
        Returns:
            Document or None if not found or archived
        """
        try:
            doc = self.session.query(Document).filter(
                and_(
                    Document.url == url,
                    Document.is_archived == False
                )
            ).first()
            
            return doc
        except Exception as e:
            logger.error(f"Error getting document by URL {url}: {e}")
            return None
    
    def get_unarchived(self, limit: int = 1000) -> List[Document]:
        """
        Get all unarchived documents.
        
        Args:
            limit: Maximum number of results
        
        Returns:
            List of unarchived documents
        """
        try:
            docs = self.session.query(Document).filter(
                Document.is_archived == False
            ).limit(limit).all()
            
            return docs
        except Exception as e:
            logger.error(f"Error getting unarchived documents: {e}")
            return []
    
    def get_by_domain(self, domain: str, limit: int = 50) -> List[Document]:
        """
        Get unarchived documents by domain.
        
        Args:
            domain: Domain name
            limit: Maximum number of results
        
        Returns:
            List of unarchived documents
        """
        try:
            docs = self.session.query(Document).filter(
                and_(
                    Document.domain == domain,
                    Document.is_archived == False
                )
            ).limit(limit).all()
            
            return docs
        except Exception as e:
            logger.error(f"Error getting documents by domain {domain}: {e}")
            return []
    
    def update_quality_score(self, document_id: int, quality_score: float) -> bool:
        """
        Update document quality score.
        
        Args:
            document_id: Document ID
            quality_score: New quality score 0.0-1.0
        
        Returns:
            True if successful, False otherwise
        """
        try:
            doc = self.session.query(Document).filter(
                Document.id == document_id
            ).first()
            
            if not doc:
                logger.warning(f"Document not found: {document_id}")
                return False
            
            doc.quality_score = max(0.0, min(1.0, quality_score))
            doc.updated_at = datetime.utcnow()
            self.session.commit()
            
            logger.info(f"Updated document {document_id} quality score to {quality_score}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error updating quality score: {e}")
            return False
    
    def update_chunk_count(self, document_id: int, chunk_count: int) -> bool:
        """
        Update document chunk count.
        
        Args:
            document_id: Document ID
            chunk_count: Number of chunks in document
        
        Returns:
            True if successful, False otherwise
        """
        try:
            doc = self.session.query(Document).filter(
                Document.id == document_id
            ).first()
            
            if not doc:
                logger.warning(f"Document not found: {document_id}")
                return False
            
            doc.chunk_count = chunk_count
            doc.updated_at = datetime.utcnow()
            self.session.commit()
            
            logger.info(f"Updated document {document_id} chunk count to {chunk_count}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error updating chunk count: {e}")
            return False
    
    def archive_document(self, document_id: int) -> bool:
        """
        Archive a document instead of deleting it.
        
        Args:
            document_id: Document ID
        
        Returns:
            True if successful, False otherwise
        """
        try:
            doc = self.session.query(Document).filter(
                Document.id == document_id
            ).first()
            
            if not doc:
                logger.warning(f"Document not found: {document_id}")
                return False
            
            doc.is_archived = True
            doc.updated_at = datetime.utcnow()
            self.session.commit()
            
            logger.info(f"Archived document: {document_id}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error archiving document {document_id}: {e}")
            return False
    
    def delete_document(self, document_id: int) -> bool:
        """
        Delete a document (cascade deletes chunks).
        NOTE: Consider using archive_document() to preserve history.
        
        Args:
            document_id: Document ID
        
        Returns:
            True if successful, False otherwise
        """
        try:
            doc = self.session.query(Document).filter(
                Document.id == document_id
            ).first()
            
            if not doc:
                logger.warning(f"Document not found: {document_id}")
                return False
            
            self.session.delete(doc)
            self.session.commit()
            
            logger.info(f"Deleted document: {document_id}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting document {document_id}: {e}")
            return False
    
    def count_unarchived(self) -> int:
        """Count unarchived documents."""
        try:
            return self.session.query(Document).filter(
                Document.is_archived == False
            ).count()
        except Exception as e:
            logger.error(f"Error counting unarchived documents: {e}")
            return 0
    
    def count_archived(self) -> int:
        """Count archived documents."""
        try:
            return self.session.query(Document).filter(
                Document.is_archived == True
            ).count()
        except Exception as e:
            logger.error(f"Error counting archived documents: {e}")
            return 0
    
    def get_archived(self, limit: int = 1000) -> List[Document]:
        """Get all archived documents."""
        try:
            docs = self.session.query(Document).filter(
                Document.is_archived == True
            ).limit(limit).all()
            
            return docs
        except Exception as e:
            logger.error(f"Error getting archived documents: {e}")
            return []
    
    def permanently_delete_archived(self, days_archived: int = 90) -> int:
        """
        Permanently delete archived documents older than specified days.
        
        Args:
            days_archived: Days since archival before permanent deletion
        
        Returns:
            Number of documents deleted
        """
        try:
            from datetime import timedelta
            cutoff_date = datetime.utcnow() - timedelta(days=days_archived)
            
            archived_docs = self.session.query(Document).filter(
                and_(
                    Document.is_archived == True,
                    Document.updated_at <= cutoff_date
                )
            ).limit(10000).all()
            
            count = len(archived_docs)
            for doc in archived_docs:
                self.session.delete(doc)
            
            self.session.commit()
            logger.info(f"Permanently deleted {count} archived documents older than {days_archived} days")
            return count
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting archived documents: {e}")
            return 0
