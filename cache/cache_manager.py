"""
Cache Manager
=============
Manages query caching, document caching, and cleanup operations.
"""

import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from sqlalchemy.orm import Session
import logging

from backend.database.repositories.document_repo import DocumentRepository
from backend.database.repositories.chunk_repo import ChunkRepository
from backend.database.repositories.query_repo import QueryRepository
from backend.database.repositories.analytics_repo import AnalyticsRepository
from backend.database.repositories.followup_repo import FollowupRepository

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Comprehensive cache management for queries and documents.
    
    Handles:
    - Query response caching with deduplication
    - Document caching with content deduplication
    - Vector store integration for chunking
    - Automatic cleanup of expired entries
    - Analytics tracking
    """
    
    def __init__(
        self,
        session: Session,
        vector_manager=None,
        embedding_engine=None,
        query_ttl_days: int = 7,
        document_ttl_days: int = 30
    ):
        """
        Initialize cache manager.
        
        Args:
            session: SQLAlchemy session
            vector_manager: Vector store manager (optional, for document caching)
            embedding_engine: Embedding engine (optional, for chunking)
            query_ttl_days: Query cache TTL in days
            document_ttl_days: Document cache TTL in days
        """
        self.session = session
        self.vector_manager = vector_manager
        self.embedding_engine = embedding_engine
        self.query_ttl_days = query_ttl_days
        self.document_ttl_days = document_ttl_days
        
        # Initialize repositories
        self.doc_repo = DocumentRepository(session)
        self.chunk_repo = ChunkRepository(session)
        self.query_repo = QueryRepository(session)
        self.analytics_repo = AnalyticsRepository(session)
        self.followup_repo = FollowupRepository(session)
        
        logger.info(f"CacheManager initialized (query_ttl={query_ttl_days}d, doc_ttl={document_ttl_days}d)")
    
    # ==================== QUERY CACHE OPERATIONS ====================
    
    def get_cached_response(self, query_text: str) -> Optional[Dict]:
        """
        Get cached query response if available and fresh.
        
        Args:
            query_text: User's query
        
        Returns:
            Dict with answer, followups, sources, or None if not cached
        """
        try:
            query_hash = QueryRepository.hash_query(query_text)
            cached_query = self.query_repo.get_by_hash(query_hash)
            
            if not cached_query or cached_query.is_expired():
                return None
            
            # Track cache hit
            self.analytics_repo.increment_cache_hit_count(query_hash)
            
            # Get followups
            followups = self.followup_repo.get_followups_by_query(cached_query.id)
            followup_texts = [f.followup_text for f in followups]
            
            # Fetch actual source documents (DISABLED - no source_ids stored)
            sources = []
            # NOTE: We no longer store source_ids to reduce memory usage
            # Cache hits return only answer and followups
            
            logger.info(f"Cache hit for query: {query_text[:50]}...")
            
            return {
                "answer": cached_query.answer,
                "sources": sources,
                "followups": followup_texts,
                "cached": True,
                "response_time_ms": cached_query.response_time_ms or 0,
            }
        except Exception as e:
            logger.error(f"Error retrieving cached response: {e}")
            return None
    
    def cache_response(
        self,
        query_text: str,
        answer: str,
        source_ids: Optional[List[int]] = None,
        response_time_ms: Optional[int] = None,
        followup_questions: Optional[List[str]] = None
    ) -> Optional[Dict]:
        """
        Cache a query response.
        
        Args:
            query_text: User's query
            answer: Generated answer
            source_ids: List of document IDs used
            response_time_ms: Time to generate response
            followup_questions: List of followup questions
        
        Returns:
            Cached query dict or None if error
        """
        try:
            # Create query in database
            query = self.query_repo.create_query(
                query_text=query_text,
                answer=answer,
                source_type="web",
                response_time_ms=response_time_ms,
                ttl_days=self.query_ttl_days
            )
            
            # Create followups if provided
            followup_objs = []
            if followup_questions:
                for i, followup_text in enumerate(followup_questions):
                    followup = self.followup_repo.create_followup(
                        query_id=query.id,
                        followup_text=followup_text,
                        relevance_score=0.8 - (i * 0.1)  # Decrease relevance for subsequent questions
                    )
                    followup_objs.append(followup)
            
            # Update analytics
            # NOTE: Commented out due to schema mismatch - QueryAnalytics doesn't have query_hash field
            # query_hash = QueryRepository.hash_query(query_text)
            # self.analytics_repo.create_or_update_analytics(
            #     query_hash=query_hash,
            #     response_time_ms=response_time_ms,
            #     cache_hit=False
            # )
            
            logger.info(f"Cached query response: {query_text[:50]}...")
            
            return {
                "answer": answer,
                "sources": source_ids or [],
                "followups": [f.followup_text for f in followup_objs],
                "cached": True,
                "response_time_ms": response_time_ms or 0,
            }
        except Exception as e:
            logger.error(f"Error caching response: {e}")
            return None
    
    def invalidate_query(self, query_text: str) -> bool:
        """Invalidate a cached query (mark as expired)."""
        try:
            query_hash = QueryRepository.hash_query(query_text)
            cached_query = self.query_repo.get_by_hash(query_hash)
            
            if not cached_query:
                return False
            
            cached_query.expires_at = datetime.utcnow()
            self.session.commit()
            return True
        except Exception as e:
            logger.error(f"Error invalidating query: {e}")
            return False
    
    # ==================== DOCUMENT CACHE OPERATIONS ====================
    
    def get_cached_document(self, source_url: str, content_hash: Optional[str] = None) -> Optional[Dict]:
        """Get cached document if available."""
        try:
            if content_hash:
                doc = self.doc_repo.get_document_by_hash(content_hash)
            else:
                content_hash = hashlib.sha256(source_url.encode()).hexdigest()
                doc = self.doc_repo.get_document_by_hash(content_hash)
            
            if not doc or doc.is_expired():
                return None
            
            chunks = self.chunk_repo.get_chunks_by_document(doc.id)
            logger.info(f"Cache hit for document: {source_url}")
            
            return {
                "document_id": doc.id,
                "source_url": doc.source_url,
                "title": doc.title,
                "domain": doc.domain,
                "quality_score": doc.quality_score,
                "chunks_count": len(chunks),
                "content_hash": doc.content_hash,
            }
        except Exception as e:
            logger.error(f"Error retrieving cached document: {e}")
            return None
    
    def cache_document(
        self,
        source_url: str,
        content: str,
        title: Optional[str] = None,
        domain: Optional[str] = None,
        quality_score: float = 0.5
    ) -> Optional[Dict]:
        """Cache a document with automatic chunking and indexing."""
        try:
            # Only store first 500 chars of content for memory efficiency
            # Full content is kept in chunks and vector store
            content_to_store = content[:500] if content else ""
            
            # Create document with limited content
            doc = self.doc_repo.create_document(
                source_url=source_url,
                content=content_to_store,  # Reduced size
                title=title,
                domain=domain,
                quality_score=quality_score,
                ttl_days=self.document_ttl_days
            )
            
            # Create chunks if embedding engine available
            chunks_created = []
            if self.embedding_engine:
                chunks = self._create_chunks(content)
                embeddings = self.embedding_engine.embed_batch([c["text"] for c in chunks])
                
                # Save chunks to database
                for i, (chunk_data, embedding) in enumerate(zip(chunks, embeddings)):
                    chunk = self.chunk_repo.create_chunk(
                        document_id=doc.id,
                        chunk_index=i,
                        chunk_text=chunk_data["text"],
                        token_count=chunk_data["token_count"],
                    )
                    chunks_created.append(chunk)
                
                # Add to vector store if available
                if self.vector_manager:
                    chunk_texts = [c["text"] for c in chunks]
                    embedding_ids = self.vector_manager.add_document_chunks(
                        doc.id,
                        chunk_texts,
                        embeddings
                    )
                    
                    # Update chunks with embedding IDs
                    for chunk, embedding_id in zip(chunks_created, embedding_ids):
                        self.chunk_repo.update_embedding_id(chunk.id, embedding_id)
                
                # Clear chunks from memory
                del chunks
                del embeddings
            
            logger.info(f"Cached document: {source_url} ({len(chunks_created)} chunks)")
            
            return {
                "document_id": doc.id,
                "source_url": doc.source_url,
                "chunks_created": len(chunks_created),
                "content_hash": doc.content_hash,
                "quality_score": doc.quality_score,
            }
        except Exception as e:
            logger.error(f"Error caching document: {e}")
            return None
    
    def reuse_document_chunks(self, document_id: int) -> Optional[Dict]:
        """Reuse chunks from a cached document."""
        try:
            doc = self.doc_repo.get_document_by_id(document_id)
            if not doc:
                return None
            
            chunks = self.chunk_repo.get_chunks_by_document(document_id)
            
            return {
                "document_id": doc.id,
                "source_url": doc.source_url,
                "title": doc.title,
                "chunks": [c.chunk_text for c in chunks],
                "quality_score": doc.quality_score,
            }
        except Exception as e:
            logger.error(f"Error reusing chunks: {e}")
            return None
    
    # ==================== CLEANUP OPERATIONS ====================
    
    def cleanup_expired_documents(self) -> int:
        """Delete expired documents from cache."""
        try:
            count = self.doc_repo.delete_expired_documents()
            logger.info(f"Cleaned up {count} expired documents")
            return count
        except Exception as e:
            logger.error(f"Error cleaning up documents: {e}")
            return 0
    
    def cleanup_expired_queries(self) -> int:
        """Delete expired queries from cache."""
        try:
            count = self.query_repo.delete_expired_queries()
            logger.info(f"Cleaned up {count} expired queries")
            return count
        except Exception as e:
            logger.error(f"Error cleaning up queries: {e}")
            return 0
    
    def cleanup_expired_vectors(self) -> int:
        """Delete expired vectors from vector store."""
        try:
            if not self.vector_manager:
                return 0
            
            cutoff_date = datetime.utcnow() - timedelta(days=self.document_ttl_days)
            count = self.vector_manager.cleanup_expired_vectors(cutoff_date)
            logger.info(f"Cleaned up {count} expired vectors")
            return count
        except Exception as e:
            logger.error(f"Error cleaning up vectors: {e}")
            return 0
    
    # ==================== STATISTICS ====================
    
    def get_cache_stats(self) -> Dict:
        """Get comprehensive cache statistics."""
        try:
            return {
                "total_documents": self.doc_repo.count_documents(),
                "expired_documents": self.doc_repo.count_expired_documents(),
                "total_queries": self.query_repo.count_queries(),
                "expired_queries": self.query_repo.count_expired_queries(),
                "total_chunks": self.chunk_repo.count_chunks(),
                "chunks_with_embeddings": self.chunk_repo.count_chunks_with_embeddings(),
                "cache_hit_rate": self.analytics_repo.get_cache_hit_rate(),
                "avg_response_time": self.analytics_repo.get_average_response_time(),
                "analytics_records": self.analytics_repo.count_analytics_records(),
            }
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}
    
    def get_hit_rate(self) -> float:
        """Get overall cache hit rate as percentage."""
        return self.analytics_repo.get_cache_hit_rate()
    
    # ==================== HELPER METHODS ====================
    
    @staticmethod
    def _create_chunks(content: str, chunk_size: int = 3000, overlap: int = 300) -> List[Dict]:
        """Split content into chunks with overlap."""
        chunks = []
        start = 0
        
        while start < len(content):
            end = min(start + chunk_size, len(content))
            chunk_text = content[start:end].strip()
            
            if chunk_text:
                token_count = len(chunk_text) // 4
                chunks.append({
                    "text": chunk_text,
                    "token_count": token_count,
                })
            
            start = end - overlap
        
        return chunks
