"""
Query Source Repository
=======================
CRUD operations for QuerySource model.
Tracks which sources (documents + chunks) were used for each query answer.
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
import logging

from backend.database.models import QuerySource, Document, DocumentChunk

logger = logging.getLogger(__name__)


class QuerySourceRepository:
    """Repository for query source tracking and retrieval."""
    
    def __init__(self, session: Session):
        """Initialize with SQLAlchemy session."""
        self.session = session
    
    def insert(
        self,
        query_id: int,
        doc_id: int,
        chunk_id: int,
        position_in_answer: Optional[int] = None
    ) -> QuerySource:
        """
        Insert a source used in query answer.
        
        Args:
            query_id: Query ID (FK)
            doc_id: Document ID (FK)
            chunk_id: Document chunk ID (FK)
            position_in_answer: Position/order in answer (1, 2, 3, ...)
        
        Returns:
            QuerySource: Created source entry
        
        Raises:
            ValueError: If required FKs don't exist
        """
        try:
            # Verify all FKs exist
            from backend.database.models import Query
            query = self.session.query(Query).filter(Query.id == query_id).first()
            if not query:
                raise ValueError(f"Query {query_id} not found")
            
            doc = self.session.query(Document).filter(Document.id == doc_id).first()
            if not doc:
                raise ValueError(f"Document {doc_id} not found")
            
            chunk = self.session.query(DocumentChunk).filter(
                DocumentChunk.id == chunk_id
            ).first()
            if not chunk:
                raise ValueError(f"Chunk {chunk_id} not found")
            
            # Create source entry
            source = QuerySource(
                query_id=query_id,
                doc_id=doc_id,
                chunk_id=chunk_id,
                position_in_answer=position_in_answer,
                created_at=datetime.utcnow(),
            )
            
            self.session.add(source)
            self.session.commit()
            
            logger.info(
                f"Query source inserted: query_id={query_id}, "
                f"doc_id={doc_id}, chunk_id={chunk_id}"
            )
            return source
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error inserting query source: {e}")
            raise
    
    def get_sources_for_query(self, query_id: int) -> List[QuerySource]:
        """
        Get all sources used for a query.
        
        Args:
            query_id: Query ID
        
        Returns:
            List of QuerySource entries ordered by position
        """
        try:
            sources = self.session.query(QuerySource).filter(
                QuerySource.query_id == query_id
            ).order_by(QuerySource.position_in_answer).all()
            
            return sources
        except Exception as e:
            logger.error(f"Error getting sources for query {query_id}: {e}")
            return []
    
    def get_sources_with_metadata(self, query_id: int) -> List[dict]:
        """
        Get all sources for a query with full metadata.
        Includes document URL, title, domain, quality_score, and chunk text snippet.
        
        Args:
            query_id: Query ID
        
        Returns:
            List of source dictionaries with metadata
        """
        try:
            sources = self.get_sources_for_query(query_id)
            
            result = []
            for source in sources:
                # Get document
                doc = self.session.query(Document).filter(
                    Document.id == source.doc_id
                ).first()
                
                # Get chunk
                chunk = self.session.query(DocumentChunk).filter(
                    DocumentChunk.id == source.chunk_id
                ).first()
                
                if doc and chunk:
                    result.append({
                        "source_id": source.id,
                        "query_id": source.query_id,
                        "doc_id": source.doc_id,
                        "chunk_id": source.chunk_id,
                        "position": source.position_in_answer,
                        "url": doc.url,
                        "title": doc.title,
                        "domain": doc.domain,
                        "quality_score": doc.quality_score,
                        "snippet": chunk.chunk_text[:200] + "..." if len(chunk.chunk_text) > 200 else chunk.chunk_text,
                        "created_at": source.created_at.isoformat() if source.created_at else None,
                    })
            
            return result
        except Exception as e:
            logger.error(f"Error getting sources with metadata for query {query_id}: {e}")
            return []
    
    def get_sources_by_doc_id(self, doc_id: int, limit: int = 100) -> List[QuerySource]:
        """
        Get all queries that used a specific document as source.
        
        Args:
            doc_id: Document ID
            limit: Maximum number of results
        
        Returns:
            List of QuerySource entries
        """
        try:
            sources = self.session.query(QuerySource).filter(
                QuerySource.doc_id == doc_id
            ).limit(limit).all()
            
            return sources
        except Exception as e:
            logger.error(f"Error getting sources by document {doc_id}: {e}")
            return []
    
    def get_by_id(self, source_id: int) -> Optional[QuerySource]:
        """
        Get a specific source entry by ID.
        
        Args:
            source_id: QuerySource ID
        
        Returns:
            QuerySource or None if not found
        """
        try:
            source = self.session.query(QuerySource).filter(
                QuerySource.id == source_id
            ).first()
            
            return source
        except Exception as e:
            logger.error(f"Error getting source {source_id}: {e}")
            return None
    
    def delete_by_id(self, source_id: int) -> bool:
        """
        Delete a specific source entry.
        
        Args:
            source_id: QuerySource ID
        
        Returns:
            True if successful, False otherwise
        """
        try:
            source = self.session.query(QuerySource).filter(
                QuerySource.id == source_id
            ).first()
            
            if not source:
                logger.warning(f"Source not found: {source_id}")
                return False
            
            self.session.delete(source)
            self.session.commit()
            
            logger.info(f"Deleted source: {source_id}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting source {source_id}: {e}")
            return False
    
    def delete_for_query(self, query_id: int) -> int:
        """
        Delete all sources for a query.
        
        Args:
            query_id: Query ID
        
        Returns:
            Number of sources deleted
        """
        try:
            sources = self.session.query(QuerySource).filter(
                QuerySource.query_id == query_id
            ).all()
            
            count = len(sources)
            for source in sources:
                self.session.delete(source)
            
            self.session.commit()
            
            logger.info(f"Deleted {count} sources for query {query_id}")
            return count
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting sources for query {query_id}: {e}")
            return 0
    
    def count_for_query(self, query_id: int) -> int:
        """
        Count sources used for a query.
        
        Args:
            query_id: Query ID
        
        Returns:
            Number of sources
        """
        try:
            return self.session.query(QuerySource).filter(
                QuerySource.query_id == query_id
            ).count()
        except Exception as e:
            logger.error(f"Error counting sources for query {query_id}: {e}")
            return 0
    
    def count_for_doc(self, doc_id: int) -> int:
        """
        Count how many queries used a specific document.
        
        Args:
            doc_id: Document ID
        
        Returns:
            Number of queries using this document
        """
        try:
            return self.session.query(QuerySource).filter(
                QuerySource.doc_id == doc_id
            ).count()
        except Exception as e:
            logger.error(f"Error counting queries for document {doc_id}: {e}")
            return 0
    
    def count_total(self) -> int:
        """Count total source entries."""
        try:
            return self.session.query(QuerySource).count()
        except Exception as e:
            logger.error(f"Error counting total sources: {e}")
            return 0
