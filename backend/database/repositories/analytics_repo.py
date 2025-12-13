"""
Query Analytics Repository
===========================
CRUD operations for QueryAnalytics model tracking query performance.
"""

from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import logging

from backend.database.models import QueryAnalytics

logger = logging.getLogger(__name__)


class AnalyticsRepository:
    """Repository for query analytics and performance tracking."""
    
    def __init__(self, session: Session):
        """Initialize with SQLAlchemy session."""
        self.session = session
    
    def create_or_update_analytics(
        self,
        query_hash: str,
        response_time_ms: Optional[int] = None,
        cache_hit: bool = False
    ) -> QueryAnalytics:
        """
        Create or update analytics for a query hash.
        
        Args:
            query_hash: SHA256 hash of query
            response_time_ms: Response time in milliseconds
            cache_hit: Whether this was a cache hit
        
        Returns:
            QueryAnalytics: Created or updated record
        """
        try:
            # Check if exists
            analytics = self.session.query(QueryAnalytics).filter(
                QueryAnalytics.query_hash == query_hash
            ).first()
            
            if analytics:
                # Update existing
                analytics.search_count += 1
                if cache_hit:
                    analytics.cache_hit_count += 1
                
                # Update average response time
                if response_time_ms is not None:
                    old_avg = analytics.avg_response_time
                    new_count = analytics.search_count
                    analytics.avg_response_time = (
                        (old_avg * (new_count - 1) + response_time_ms) / new_count
                    )
                
                analytics.last_queried = datetime.utcnow()
                analytics.updated_at = datetime.utcnow()
            else:
                # Create new
                analytics = QueryAnalytics(
                    query_hash=query_hash,
                    search_count=1,
                    cache_hit_count=1 if cache_hit else 0,
                    avg_response_time=response_time_ms or 0.0,
                    success_rate=1.0,
                    last_queried=datetime.utcnow(),
                )
            
            self.session.add(analytics)
            self.session.commit()
            return analytics
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error updating analytics for {query_hash[:8]}...: {e}")
            raise
    
    def get_analytics_by_hash(self, query_hash: str) -> Optional[QueryAnalytics]:
        """
        Get analytics by query hash.
        
        Args:
            query_hash: SHA256 hash of query
        
        Returns:
            QueryAnalytics or None if not found
        """
        try:
            analytics = self.session.query(QueryAnalytics).filter(
                QueryAnalytics.query_hash == query_hash
            ).first()
            
            return analytics
        except Exception as e:
            logger.error(f"Error getting analytics: {e}")
            return None
    
    def get_top_queries(self, limit: int = 10) -> List[QueryAnalytics]:
        """
        Get most frequently searched queries.
        
        Args:
            limit: Number of results
        
        Returns:
            List of analytics sorted by search count
        """
        try:
            analytics = self.session.query(QueryAnalytics).order_by(
                desc(QueryAnalytics.search_count)
            ).limit(limit).all()
            
            return analytics
        except Exception as e:
            logger.error(f"Error getting top queries: {e}")
            return []
    
    def get_slowest_queries(self, limit: int = 10) -> List[QueryAnalytics]:
        """
        Get queries with slowest average response time.
        
        Args:
            limit: Number of results
        
        Returns:
            List of analytics sorted by response time
        """
        try:
            analytics = self.session.query(QueryAnalytics).order_by(
                desc(QueryAnalytics.avg_response_time)
            ).limit(limit).all()
            
            return analytics
        except Exception as e:
            logger.error(f"Error getting slowest queries: {e}")
            return []
    
    def get_worst_quality_queries(self, limit: int = 10) -> List[QueryAnalytics]:
        """
        Get queries with lowest success rate.
        
        Args:
            limit: Number of results
        
        Returns:
            List of analytics sorted by success rate
        """
        try:
            analytics = self.session.query(QueryAnalytics).order_by(
                QueryAnalytics.success_rate
            ).limit(limit).all()
            
            return analytics
        except Exception as e:
            logger.error(f"Error getting worst quality queries: {e}")
            return []
    
    def increment_search_count(self, query_hash: str) -> int:
        """
        Increment search count for a query.
        
        Args:
            query_hash: SHA256 hash of query
        
        Returns:
            New search count
        """
        try:
            analytics = self.session.query(QueryAnalytics).filter(
                QueryAnalytics.query_hash == query_hash
            ).first()
            
            if not analytics:
                logger.warning(f"Analytics not found for {query_hash[:8]}...")
                return 0
            
            analytics.search_count += 1
            analytics.updated_at = datetime.utcnow()
            self.session.commit()
            
            return analytics.search_count
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error incrementing search count: {e}")
            return 0
    
    def increment_cache_hit_count(self, query_hash: str) -> int:
        """
        Increment cache hit count for a query.
        
        Args:
            query_hash: SHA256 hash of query
        
        Returns:
            New cache hit count
        """
        try:
            analytics = self.session.query(QueryAnalytics).filter(
                QueryAnalytics.query_hash == query_hash
            ).first()
            
            if not analytics:
                logger.warning(f"Analytics not found for {query_hash[:8]}...")
                return 0
            
            analytics.cache_hit_count += 1
            analytics.updated_at = datetime.utcnow()
            self.session.commit()
            
            return analytics.cache_hit_count
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error incrementing cache hit count: {e}")
            return 0
    
    def update_success_rate(self, query_hash: str, success_rate: float) -> bool:
        """
        Update success rate for a query.
        
        Args:
            query_hash: SHA256 hash of query
            success_rate: Success rate 0.0-1.0
        
        Returns:
            True if successful
        """
        try:
            analytics = self.session.query(QueryAnalytics).filter(
                QueryAnalytics.query_hash == query_hash
            ).first()
            
            if not analytics:
                logger.warning(f"Analytics not found for {query_hash[:8]}...")
                return False
            
            analytics.success_rate = max(0.0, min(1.0, success_rate))
            analytics.updated_at = datetime.utcnow()
            self.session.commit()
            
            return True
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error updating success rate: {e}")
            return False
    
    def get_cache_hit_rate(self) -> float:
        """
        Calculate overall cache hit rate.
        
        Returns:
            Cache hit rate as percentage 0-100
        """
        try:
            total_searches = self.session.query(QueryAnalytics).count()
            if total_searches == 0:
                return 0.0
            
            total_hits = 0
            for analytics in self.session.query(QueryAnalytics).all():
                if analytics.search_count > 0:
                    total_hits += analytics.cache_hit_count
            
            return (total_hits / total_searches) * 100
        except Exception as e:
            logger.error(f"Error calculating cache hit rate: {e}")
            return 0.0
    
    def get_average_response_time(self) -> float:
        """
        Calculate average response time across all queries.
        
        Returns:
            Average response time in milliseconds
        """
        try:
            analytics_list = self.session.query(QueryAnalytics).all()
            if not analytics_list:
                return 0.0
            
            total = sum(a.avg_response_time for a in analytics_list)
            return total / len(analytics_list)
        except Exception as e:
            logger.error(f"Error calculating average response time: {e}")
            return 0.0
    
    def count_analytics_records(self) -> int:
        """Count total analytics records."""
        try:
            return self.session.query(QueryAnalytics).count()
        except Exception as e:
            logger.error(f"Error counting analytics: {e}")
            return 0
    
    def delete_old_analytics(self, days_before: int = 90) -> int:
        """
        Delete analytics records older than specified days.
        
        Args:
            days_before: Delete records older than this many days
        
        Returns:
            Number of records deleted
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_before)
            
            old_records = self.session.query(QueryAnalytics).filter(
                QueryAnalytics.last_queried < cutoff_date
            ).all()
            
            count = len(old_records)
            for record in old_records:
                self.session.delete(record)
            
            self.session.commit()
            logger.info(f"Deleted {count} old analytics records (>{days_before} days old)")
            return count
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting old analytics: {e}")
            return 0
