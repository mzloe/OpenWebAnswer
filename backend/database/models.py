"""
SQLAlchemy ORM Models
====================
Database models for Query history, Cache entries, and future User preferences.

Models:
- Query: Stores query history with answers
- CacheEntry: Stores cached webpage content
- PageRevision: Archives previous versions of pages
"""

import json
from datetime import datetime
from sqlalchemy import Column, String, Text, Float, Integer, DateTime, Boolean, Index, JSON
from sqlalchemy.dialects.postgresql import UUID
import uuid

from backend.database.db import Base


class Query(Base):
    """
    Query history model.
    
    Stores user queries and their answers for history tracking and analytics.
    """
    __tablename__ = "queries"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    question = Column(String(2000), nullable=False, index=True)
    answer = Column(Text, nullable=False)
    sources = Column(JSON, nullable=True)  # List of source documents
    mode = Column(String(20), nullable=False)  # realtime, cached, hybrid
    response_time_ms = Column(Float, nullable=False)
    sources_count = Column(Integer, default=0)
    cache_hit = Column(Boolean, default=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index("idx_question_created", "question", "created_at"),
        Index("idx_mode_created", "mode", "created_at"),
    )
    
    def __repr__(self):
        return f"<Query(id={self.id}, question={self.question[:50]}...)>"


class CacheEntry(Base):
    """
    Cache entry model.
    
    Stores cached webpage content with metadata and TTL.
    """
    __tablename__ = "cache_entries"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    url = Column(String(2000), nullable=False, unique=False, index=True)
    content_hash = Column(String(64), nullable=False, index=True)  # SHA256 hash
    content = Column(Text, nullable=False)
    title = Column(String(500), nullable=True)
    metadata = Column(JSON, nullable=True)  # Additional metadata
    ttl_seconds = Column(Integer, nullable=False, default=604800)  # 7 days
    access_count = Column(Integer, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    last_accessed = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False, index=True)
    
    __table_args__ = (
        Index("idx_url_expires", "url", "expires_at"),
        Index("idx_content_hash_created", "content_hash", "created_at"),
    )
    
    def __repr__(self):
        return f"<CacheEntry(id={self.id}, url={self.url[:50]}...)>"
    
    def is_expired(self) -> bool:
        """Check if cache entry has expired."""
        return datetime.utcnow() > self.expires_at


class PageRevision(Base):
    """
    Page revision archive model.
    
    Archives previous versions of cached pages for historical tracking.
    """
    __tablename__ = "page_revisions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    cache_entry_id = Column(String(36), nullable=False, index=True)
    url = Column(String(2000), nullable=False, index=True)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False)
    metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index("idx_cache_entry_created", "cache_entry_id", "created_at"),
        Index("idx_url_created", "url", "created_at"),
    )
    
    def __repr__(self):
        return f"<PageRevision(id={self.id}, cache_entry_id={self.cache_entry_id})>"
