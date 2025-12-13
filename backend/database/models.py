"""
SQLAlchemy ORM Models
====================
Database models for Query history, Cache entries, Documents, and Analytics.

Updated Schema (December 12, 2025):
- Document: Metadata only (no content) - removed: content, content_hash, fetched_at, expires_at
- DocumentChunk: Single source of truth for chunk_text with embeddings
- Query: Query responses with source_type and model_used tracking
- QuerySource: NEW - Track which sources were used in each answer
- QueryAnalytics: NEW - Performance metrics per query
- FollowupQuestion: Generated follow-up questions

Models:
- Document: Stores document metadata from web search
- DocumentChunk: Stores text chunks created from documents (chunk_text is ONLY copy)
- Query: Stores query history with cached responses
- QuerySource: NEW - Maps queries to source chunks
- QueryAnalytics: NEW - Tracks performance metrics
- FollowupQuestion: Stores generated follow-up questions
"""

from datetime import datetime
from sqlalchemy import Column, String, Text, Float, Integer, DateTime, Boolean, Index, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship

from backend.database.db import Base


class Document(Base):
    """
    Document model for storing fetched web content metadata.
    
    Stores document metadata (NOT content) from web search for deduplication and quality scoring.
    Content is stored ONLY in DocumentChunk table to avoid duplication.
    """
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True)
    url = Column(String(2000), nullable=False, unique=True, index=True)
    title = Column(String(500), nullable=True)
    domain = Column(String(255), nullable=True, index=True)
    quality_score = Column(Float, default=0.5, index=True)  # 0.0-1.0 based on source evaluation
    chunk_count = Column(Integer, default=0)  # Track number of chunks
    is_archived = Column(Boolean, default=False, index=True)  # Archive instead of delete
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    query_sources = relationship("QuerySource", back_populates="document")
    
    __table_args__ = (
        CheckConstraint('quality_score >= 0 AND quality_score <= 1', name='check_quality_score'),
    )
    
    def __repr__(self):
        return f"<Document(id={self.id}, domain={self.domain}, quality={self.quality_score}, archived={self.is_archived})>"




class DocumentChunk(Base):
    """
    Document Chunk model for storing text chunks with embeddings.
    
    IMPORTANT: This is the ONLY place where chunk_text is stored.
    Stores chunks of documents for vector similarity search and context retrieval.
    """
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True)
    doc_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_text = Column(Text, nullable=False)  # ✅ ONLY source of truth for chunk content
    embedding_id = Column(String(255), nullable=True, unique=True, index=True)  # Maps to FAISS vector index
    token_count = Column(Integer, nullable=True)
    position = Column(Integer, nullable=False)  # Position in document (0, 1, 2, ...)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    document = relationship("Document", back_populates="chunks")
    query_sources = relationship("QuerySource", back_populates="chunk")
    
    __table_args__ = (
        Index("idx_chunks_doc_id", "doc_id"),
        Index("idx_chunks_embedding_id", "embedding_id"),
        Index("idx_chunks_position", "doc_id", "position"),
    )
    
    def __repr__(self):
        return f"<DocumentChunk(id={self.id}, doc_id={self.doc_id}, position={self.position})>"





class Query(Base):
    """
    Query model for storing cached query responses.
    
    Stores user queries and their generated answers for cache reuse and analytics.
    NEW: Tracks source_type (cache/vector/web) and model_used for monitoring.
    """
    __tablename__ = "queries"
    
    id = Column(Integer, primary_key=True)
    query_text = Column(String(2000), nullable=False)
    query_hash = Column(String(64), nullable=False, unique=True, index=True)  # SHA256 hash of query
    answer = Column(Text, nullable=False)  # ✅ Changed from response_text to answer
    response_time_ms = Column(Integer, nullable=True)  # Response generation time
    cache_hit = Column(Boolean, default=False)  # ✅ Track if this was a cache hit
    source_type = Column(String(20), default='web', index=True)  # ✅ NEW: 'cache', 'vector', or 'web'
    model_used = Column(String(50), default='huggingface')  # ✅ NEW: Which LLM was used
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True, index=True)  # 7 days TTL by default
    
    # Relationships
    sources = relationship("QuerySource", back_populates="query", cascade="all, delete-orphan")
    followups = relationship("FollowupQuestion", back_populates="query", cascade="all, delete-orphan")
    analytics = relationship("QueryAnalytics", back_populates="query", cascade="all, delete-orphan")
    
    __table_args__ = (
        CheckConstraint("source_type IN ('cache', 'vector', 'web')", name='check_source_type'),
    )
    
    def __repr__(self):
        return f"<Query(id={self.id}, source_type={self.source_type}, model={self.model_used}, query={self.query_text[:50]}...)>"
    
    def is_expired(self) -> bool:
        """Check if query response has expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at





class QuerySource(Base):
    """
    Query Source model for tracking which sources were used in answers.
    
    NEW TABLE: Maps queries to the specific document chunks used in generating answers.
    Enables complete source attribution and verification.
    """
    __tablename__ = "query_sources"
    
    id = Column(Integer, primary_key=True)
    query_id = Column(Integer, ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True)
    doc_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_id = Column(Integer, ForeignKey("document_chunks.id", ondelete="CASCADE"), nullable=False, index=True)
    position_in_answer = Column(Integer, nullable=True)  # Order in which source appears in answer
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    query = relationship("Query", back_populates="sources")
    document = relationship("Document", back_populates="query_sources")
    chunk = relationship("DocumentChunk", back_populates="query_sources")
    
    __table_args__ = (
        Index("idx_query_sources_query_id", "query_id"),
        Index("idx_query_sources_doc_id", "doc_id"),
        Index("idx_query_sources_chunk_id", "chunk_id"),
    )
    
    def __repr__(self):
        return f"<QuerySource(query_id={self.query_id}, doc_id={self.doc_id}, chunk_id={self.chunk_id}, position={self.position_in_answer})>"


class QueryAnalytics(Base):
    """
    Query Analytics model for tracking query performance metrics.
    
    NEW TABLE: Stores detailed timing and quality metrics for each query execution.
    """
    __tablename__ = "query_analytics"
    
    id = Column(Integer, primary_key=True)
    query_id = Column(Integer, ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True)
    vector_search_time_ms = Column(Integer, nullable=True)  # FAISS search time
    web_search_time_ms = Column(Integer, nullable=True)  # Web search time (if triggered)
    embedding_time_ms = Column(Integer, nullable=True)  # Embedding generation time
    llm_generation_time_ms = Column(Integer, nullable=True)  # LLM answer generation time
    chunk_retrieval_time_ms = Column(Integer, nullable=True)  # SQLite lookup time
    total_time_ms = Column(Integer, nullable=True)  # Total response time
    cache_hit_count = Column(Integer, default=0)  # Reuse count if from cache
    quality_score = Column(Float, nullable=True)  # Answer quality score (0.0-1.0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    query = relationship("Query", back_populates="analytics")
    
    __table_args__ = (
        Index("idx_analytics_query_id", "query_id"),
        Index("idx_analytics_created_at", "created_at"),
    )
    
    def __repr__(self):
        return f"<QueryAnalytics(query_id={self.query_id}, total_time_ms={self.total_time_ms})>"





class FollowupQuestion(Base):
    """
    Followup Question model for storing generated follow-up questions.
    
    Stores follow-up questions generated from answers for user engagement.
    """
    __tablename__ = "followup_questions"
    
    id = Column(Integer, primary_key=True)
    query_id = Column(Integer, ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True)
    followup_text = Column(String(2000), nullable=False)
    question_type = Column(String(50), nullable=True)  # ✅ NEW: expansion, deepening, practical, etc.
    relevance_score = Column(Float, default=0.5)  # 0.0-1.0 relevance score
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationship to query
    query = relationship("Query", back_populates="followups")
    
    def __repr__(self):
        return f"<FollowupQuestion(id={self.id}, query_id={self.query_id}, type={self.question_type}, relevance={self.relevance_score})>"


