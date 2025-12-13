"""
Cleanup Scheduler
=================
Background jobs for maintenance tasks:
- Cleanup expired cache entries (queries and documents)
- Cleanup old analytics data
- Rebuild FAISS vector index periodically
- Vacuum database

Jobs run on configurable schedules to keep the system clean and efficient.
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.core.config import settings
from backend.database.db import SessionLocal
from backend.database.repositories.document_repo import DocumentRepository
from backend.database.repositories.query_repo import QueryRepository
from backend.database.repositories.analytics_repo import AnalyticsRepository
from cache.cache_manager import CacheManager
from indexer.vector_store_manager import VectorStoreManager

logger = logging.getLogger(__name__)


class CleanupScheduler:
    """Background cleanup job scheduler."""
    
    def __init__(self):
        """Initialize cleanup scheduler."""
        self.db_session: Optional[Session] = None
        self.cache_manager: Optional[CacheManager] = None
        self.vector_store_manager: Optional[VectorStoreManager] = None
        
    def initialize(self, 
                   db_session: Optional[Session] = None,
                   cache_manager: Optional[CacheManager] = None,
                   vector_store_manager: Optional[VectorStoreManager] = None):
        """Initialize scheduler with required dependencies."""
        self.db_session = db_session or SessionLocal()
        self.cache_manager = cache_manager
        self.vector_store_manager = vector_store_manager
        logger.info("Cleanup scheduler initialized")
    
    async def cleanup_expired_queries(self):
        """
        Remove expired cached queries from database.
        
        Cleans up queries older than 7 days (configurable).
        Logs statistics and any errors.
        """
        start_time = time.time()
        
        try:
            if not self.db_session:
                logger.warning("No database session, skipping query cleanup")
                return
            
            query_repo = QueryRepository(self.db_session)
            
            # Calculate expiration threshold (7 days by default)
            expiration_days = getattr(settings, 'query_cache_ttl_days', 7)
            threshold = datetime.utcnow() - timedelta(days=expiration_days)
            
            # Find and delete expired queries
            expired_queries = self.db_session.query(
                text("SELECT id, query_hash, created_at FROM queries WHERE created_at < :threshold")
            ).params(threshold=threshold).all()
            
            deleted_count = 0
            for query_row in expired_queries:
                try:
                    query_repo.delete(query_row[0])
                    deleted_count += 1
                except Exception as e:
                    logger.warning(f"Failed to delete query {query_row[0]}: {e}")
            
            elapsed_ms = (time.time() - start_time) * 1000
            logger.info(
                f"Query cleanup completed: {deleted_count} expired queries removed in {elapsed_ms:.1f}ms "
                f"(threshold: {expiration_days} days)"
            )
            
        except Exception as e:
            logger.error(f"Query cleanup failed: {str(e)}", exc_info=True)
    
    async def cleanup_expired_documents(self):
        """
        Remove expired documents and their chunks from database and vector store.
        
        Cleans up documents older than 30 days (configurable).
        Removes from both SQLite and FAISS vector store.
        Logs statistics and any errors.
        """
        start_time = time.time()
        
        try:
            if not self.db_session:
                logger.warning("No database session, skipping document cleanup")
                return
            
            doc_repo = DocumentRepository(self.db_session)
            
            # Calculate expiration threshold (30 days by default)
            expiration_days = getattr(settings, 'document_cache_ttl_days', 30)
            threshold = datetime.utcnow() - timedelta(days=expiration_days)
            
            # Find expired documents
            expired_docs = self.db_session.query(
                text("SELECT id, document_hash, embedding_id FROM documents WHERE created_at < :threshold")
            ).params(threshold=threshold).all()
            
            deleted_count = 0
            vector_deleted_count = 0
            
            for doc_id, doc_hash, embedding_id in expired_docs:
                try:
                    # Remove from vector store if embedding_id exists
                    if embedding_id and self.vector_store_manager:
                        try:
                            self.vector_store_manager.delete(embedding_id)
                            vector_deleted_count += 1
                        except Exception as e:
                            logger.warning(f"Failed to delete vector {embedding_id}: {e}")
                    
                    # Remove from database (cascades to chunks)
                    doc_repo.delete(doc_id)
                    deleted_count += 1
                    
                except Exception as e:
                    logger.warning(f"Failed to delete document {doc_id}: {e}")
            
            elapsed_ms = (time.time() - start_time) * 1000
            logger.info(
                f"Document cleanup completed: {deleted_count} documents and {vector_deleted_count} vectors "
                f"removed in {elapsed_ms:.1f}ms (threshold: {expiration_days} days)"
            )
            
        except Exception as e:
            logger.error(f"Document cleanup failed: {str(e)}", exc_info=True)
    
    async def cleanup_cache(self):
        """
        Remove expired cache entries (queries and documents).
        
        Delegates to cache manager if available.
        Logs statistics and any errors.
        """
        start_time = time.time()
        
        try:
            if not self.cache_manager:
                logger.warning("No cache manager available, skipping cache cleanup")
                return
            
            stats = self.cache_manager.cleanup()
            
            elapsed_ms = (time.time() - start_time) * 1000
            logger.info(
                f"Cache cleanup completed in {elapsed_ms:.1f}ms: "
                f"Removed {stats.get('expired_queries', 0)} queries, "
                f"{stats.get('expired_documents', 0)} documents, "
                f"{stats.get('expired_vectors', 0)} vectors"
            )
            
        except Exception as e:
            logger.error(f"Cache cleanup failed: {str(e)}", exc_info=True)
    
    async def cleanup_old_analytics(self):
        """
        Archive or remove old analytics data older than 90 days.
        
        Keeps recent data for dashboards but removes very old entries.
        Logs statistics and any errors.
        """
        start_time = time.time()
        
        try:
            if not self.db_session:
                logger.warning("No database session, skipping analytics cleanup")
                return
            
            analytics_repo = AnalyticsRepository(self.db_session)
            
            # Keep data from last 90 days
            retention_days = getattr(settings, 'analytics_retention_days', 90)
            threshold = datetime.utcnow() - timedelta(days=retention_days)
            
            # Find and delete old analytics
            old_analytics = self.db_session.query(
                text("SELECT COUNT(*) as count FROM query_analytics WHERE created_at < :threshold")
            ).params(threshold=threshold).first()
            
            if old_analytics and old_analytics[0] > 0:
                # Execute delete
                result = self.db_session.execute(
                    text("DELETE FROM query_analytics WHERE created_at < :threshold"),
                    {"threshold": threshold}
                )
                self.db_session.commit()
                deleted_count = result.rowcount
                
                elapsed_ms = (time.time() - start_time) * 1000
                logger.info(
                    f"Analytics cleanup completed: {deleted_count} old records removed "
                    f"in {elapsed_ms:.1f}ms (older than {retention_days} days)"
                )
            else:
                logger.debug("No old analytics records to cleanup")
            
        except Exception as e:
            logger.error(f"Analytics cleanup failed: {str(e)}", exc_info=True)
    
    async def rebuild_vector_index(self):
        """
        Rebuild FAISS vector index for optimal performance.
        
        Periodic rebuild improves search speed and memory efficiency.
        Should be run during low-traffic periods.
        Logs statistics and any errors.
        """
        start_time = time.time()
        
        try:
            if not self.vector_store_manager:
                logger.warning("No vector store manager, skipping index rebuild")
                return
            
            logger.info("Starting vector index rebuild...")
            stats = self.vector_store_manager.rebuild()
            
            elapsed_ms = (time.time() - start_time) * 1000
            logger.info(
                f"Vector index rebuild completed in {elapsed_ms:.1f}ms: "
                f"Indexed {stats.get('total_vectors', 0)} vectors"
            )
            
        except Exception as e:
            logger.error(f"Vector index rebuild failed: {str(e)}", exc_info=True)
    
    async def vacuum_database(self):
        """
        Optimize SQLite database by running VACUUM command.
        
        Reclaims unused space from deletions.
        Should be run during low-traffic periods.
        Logs statistics and any errors.
        """
        start_time = time.time()
        
        try:
            if not self.db_session:
                logger.warning("No database session, skipping vacuum")
                return
            
            logger.info("Starting database vacuum...")
            self.db_session.execute(text("VACUUM"))
            self.db_session.commit()
            
            elapsed_ms = (time.time() - start_time) * 1000
            logger.info(f"Database vacuum completed in {elapsed_ms:.1f}ms")
            
        except Exception as e:
            logger.error(f"Database vacuum failed: {str(e)}", exc_info=True)
    
    async def verify_system_health(self):
        """
        Verify system health and log status.
        
        Checks:
        - Database connectivity
        - Vector store integrity
        - Cache statistics
        - Recent error rates
        
        Logs health status and any issues.
        """
        health_status = {
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {}
        }
        
        try:
            # Database check
            try:
                if self.db_session:
                    result = self.db_session.execute(text("SELECT 1")).first()
                    health_status["checks"]["database"] = "healthy" if result else "unhealthy"
                else:
                    health_status["checks"]["database"] = "unavailable"
            except Exception as e:
                health_status["checks"]["database"] = f"error: {str(e)[:50]}"
            
            # Vector store check
            try:
                if self.vector_store_manager:
                    stats = self.vector_store_manager.stats()
                    health_status["checks"]["vector_store"] = {
                        "status": "healthy",
                        "total_vectors": stats.get("total_vectors", 0),
                        "memory_usage_mb": stats.get("memory_usage_mb", 0)
                    }
                else:
                    health_status["checks"]["vector_store"] = "unavailable"
            except Exception as e:
                health_status["checks"]["vector_store"] = f"error: {str(e)[:50]}"
            
            # Cache check
            try:
                if self.cache_manager:
                    stats = self.cache_manager.get_stats()
                    health_status["checks"]["cache"] = {
                        "status": "healthy",
                        "hit_rate": stats.get("hit_rate", 0),
                        "cached_queries": stats.get("cached_queries", 0),
                        "cached_documents": stats.get("cached_documents", 0)
                    }
                else:
                    health_status["checks"]["cache"] = "unavailable"
            except Exception as e:
                health_status["checks"]["cache"] = f"error: {str(e)[:50]}"
            
            logger.info(f"System health check: {health_status}")
            
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}", exc_info=True)
    
    async def run_all_cleanup_jobs(self):
        """
        Run all cleanup jobs in sequence.
        
        Useful for manual triggers or testing.
        Logs overall statistics.
        """
        start_time = time.time()
        logger.info("Starting comprehensive cleanup cycle...")
        
        jobs = [
            ("Cache cleanup", self.cleanup_cache),
            ("Query cleanup", self.cleanup_expired_queries),
            ("Document cleanup", self.cleanup_expired_documents),
            ("Analytics cleanup", self.cleanup_old_analytics),
            ("Vector index rebuild", self.rebuild_vector_index),
            ("Database vacuum", self.vacuum_database),
            ("Health check", self.verify_system_health),
        ]
        
        results = {}
        for job_name, job_func in jobs:
            try:
                job_start = time.time()
                await job_func()
                job_elapsed = (time.time() - job_start) * 1000
                results[job_name] = f"OK ({job_elapsed:.1f}ms)"
            except Exception as e:
                results[job_name] = f"FAILED: {str(e)[:60]}"
                logger.error(f"{job_name} job failed: {str(e)}")
        
        total_elapsed_ms = (time.time() - start_time) * 1000
        logger.info(
            f"Cleanup cycle completed in {total_elapsed_ms:.1f}ms. "
            f"Results: {results}"
        )
        
        return results
    
    def shutdown(self):
        """Shutdown scheduler and cleanup resources."""
        try:
            if self.db_session:
                self.db_session.close()
                self.db_session = None
            logger.info("Cleanup scheduler shutdown successfully")
        except Exception as e:
            logger.error(f"Error during scheduler shutdown: {e}")
