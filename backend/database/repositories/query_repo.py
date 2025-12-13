"""
Query Repository
================
CRUD operations for Query model with 7-day TTL caching.
Tracks source_type (cache/vector/web) and model_used for each query.
"""

import hashlib
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
import logging

from backend.database.models import Query, QueryAnalytics

logger = logging.getLogger(__name__)


class QueryRepository:
    """Repository for cached query response management."""
    
    def __init__(self, session: Session):
        """Initialize with SQLAlchemy session."""
        self.session = session
    
    @staticmethod
    def hash_query(query_text: str) -> str:
        """Create SHA256 hash of query text."""
        normalized = query_text.lower().strip()
        return hashlib.sha256(normalized.encode()).hexdigest()
    
    def create_query(
        self,
        query_text: str,
        answer: str,
        source_type: str = "web",
        model_used: str = "huggingface",
        response_time_ms: Optional[int] = None,
        cache_hit: bool = False,
        ttl_days: int = 7
    ) -> Query:
        """
        Create a cached query response.
        
        Args:
            query_text: User's query
            answer: Generated answer (300-500 words)
            source_type: Source type ('cache', 'vector', or 'web')
            model_used: Which LLM model generated this
            response_time_ms: Time to generate response in ms
            cache_hit: Whether this came from cache
            ttl_days: Time to live in days (default 7)
        
        Returns:
            Query: Created query record
        
        Raises:
            ValueError: If required fields are empty or invalid
        """
        if not query_text or len(query_text.strip()) == 0:
            raise ValueError("Query text cannot be empty")
        
        if not answer or len(answer.strip()) == 0:
            raise ValueError("Answer cannot be empty")
        
        if source_type not in ["cache", "vector", "web"]:
            raise ValueError(f"Invalid source_type: {source_type}")
        
        query_hash = self.hash_query(query_text)
        
        # Check if query already cached (with TTL check)
        existing = self.get_by_hash(query_hash)
        if existing:
            logger.info(f"Query already cached (hash={query_hash[:8]}...)")
            return existing
        
        expires_at = datetime.utcnow() + timedelta(days=ttl_days)
        
        query = Query(
            query_text=query_text,
            query_hash=query_hash,
            answer=answer,
            source_type=source_type,
            model_used=model_used,
            response_time_ms=response_time_ms,
            cache_hit=cache_hit,
            expires_at=expires_at,
            created_at=datetime.utcnow(),
        )
        
        try:
            self.session.add(query)
            self.session.commit()
            logger.info(f"Query cached: {query.id} (hash={query_hash[:8]}..., source={source_type})")
            return query
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error creating query: {e}")
            raise
    
    def get_by_hash(self, query_hash: str) -> Optional[Query]:
        """
        Get cached query by hash (for cache lookup).
        Checks 7-day TTL.
        
        Args:
            query_hash: SHA256 hash of query
        
        Returns:
            Query or None if not found or expired
        """
        try:
            query = self.session.query(Query).filter(
                and_(
                    Query.query_hash == query_hash,
                    Query.expires_at > datetime.utcnow()
                )
            ).first()
            
            return query
        except Exception as e:
            logger.error(f"Error querying by hash: {e}")
            return None
    
    def get_by_id(self, query_id: int) -> Optional[Query]:
        """
        Get query by ID (active only, TTL-aware).
        
        Args:
            query_id: Query ID
        
        Returns:
            Query or None if not found or expired
        """
        try:
            query = self.session.query(Query).filter(
                and_(
                    Query.id == query_id,
                    Query.expires_at > datetime.utcnow()
                )
            ).first()
            
            return query
        except Exception as e:
            logger.error(f"Error getting query {query_id}: {e}")
            return None
    
    def get_active(self, limit: int = 1000) -> List[Query]:
        """
        Get all active (non-expired) queries.
        
        Args:
            limit: Maximum number of results
        
        Returns:
            List of active queries
        """
        try:
            queries = self.session.query(Query).filter(
                Query.expires_at > datetime.utcnow()
            ).limit(limit).all()
            
            return queries
        except Exception as e:
            logger.error(f"Error getting active queries: {e}")
            return []
    
    def get_expired(self, limit: int = 100) -> List[Query]:
        """
        Get expired queries for cleanup.
        
        Args:
            limit: Maximum number of results
        
        Returns:
            List of expired queries
        """
        try:
            queries = self.session.query(Query).filter(
                Query.expires_at <= datetime.utcnow()
            ).limit(limit).all()
            
            return queries
        except Exception as e:
            logger.error(f"Error getting expired queries: {e}")
            return []
    
    def get_by_source_type(self, source_type: str, limit: int = 100) -> List[Query]:
        """
        Get queries by source type (cache, vector, or web).
        
        Args:
            source_type: Source type to filter by
            limit: Maximum number of results
        
        Returns:
            List of queries with specified source type
        """
        try:
            queries = self.session.query(Query).filter(
                and_(
                    Query.source_type == source_type,
                    Query.expires_at > datetime.utcnow()
                )
            ).limit(limit).all()
            
            return queries
        except Exception as e:
            logger.error(f"Error getting queries by source_type {source_type}: {e}")
            return []
    
    def get_all_analytics(self, query_id: int) -> Optional[QueryAnalytics]:
        """
        Get analytics for a query (timing breakdown, quality score).
        
        Args:
            query_id: Query ID
        
        Returns:
            QueryAnalytics or None if not found
        """
        try:
            analytics = self.session.query(QueryAnalytics).filter(
                QueryAnalytics.query_id == query_id
            ).first()
            
            return analytics
        except Exception as e:
            logger.error(f"Error getting analytics for query {query_id}: {e}")
            return None
    
    def delete_by_id(self, query_id: int) -> bool:
        """
        Delete a query (cascade deletes followups and sources).
        
        Args:
            query_id: Query ID
        
        Returns:
            True if successful, False otherwise
        """
        try:
            query = self.session.query(Query).filter(
                Query.id == query_id
            ).first()
            
            if not query:
                logger.warning(f"Query not found: {query_id}")
                return False
            
            self.session.delete(query)
            self.session.commit()
            
            logger.info(f"Deleted query: {query_id}")
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting query {query_id}: {e}")
            return False
    
    def delete_expired(self) -> int:
        """
        Delete all expired queries.
        
        Returns:
            Number of queries deleted
        """
        try:
            expired_queries = self.get_expired(limit=10000)
            count = len(expired_queries)
            
            for query in expired_queries:
                self.session.delete(query)
            
            self.session.commit()
            logger.info(f"Deleted {count} expired queries")
            return count
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting expired queries: {e}")
            return 0
    
    def count(self) -> int:
        """Count active (non-expired) queries."""
        try:
            return self.session.query(Query).filter(
                Query.expires_at > datetime.utcnow()
            ).count()
        except Exception as e:
            logger.error(f"Error counting active queries: {e}")
            return 0
    
    def count_expired(self) -> int:
        """Count expired queries."""
        try:
            return self.session.query(Query).filter(
                Query.expires_at <= datetime.utcnow()
            ).count()
        except Exception as e:
            logger.error(f"Error counting expired queries: {e}")
            return 0
    
    def count_by_source_type(self, source_type: str) -> int:
        """
        Count active queries by source type.
        
        Args:
            source_type: Source type to count
        
        Returns:
            Number of queries with specified source type
        """
        try:
            return self.session.query(Query).filter(
                and_(
                    Query.source_type == source_type,
                    Query.expires_at > datetime.utcnow()
                )
            ).count()
        except Exception as e:
            logger.error(f"Error counting queries by source_type: {e}")
            return 0
