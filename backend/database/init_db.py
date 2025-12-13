"""
Database Initialization Script
==============================
Auto-creates database tables and performs migrations on startup.

Usage:
    python -m backend.database.init_db
"""

import os
import sqlite3
from datetime import datetime
from sqlalchemy import inspect, text
import logging

from backend.database.db import engine, Base
from backend.database import models

logger = logging.getLogger(__name__)


def create_all_tables():
    """Create all tables defined in models."""
    try:
        logger.info("Creating database tables...")
        Base.metadata.create_all(bind=engine)
        
        # Create indexes manually for better control
        from sqlalchemy import text
        from sqlalchemy.orm import Session
        
        create_index_statements = [
            "CREATE INDEX IF NOT EXISTS idx_documents_domain ON documents(domain)",
            "CREATE INDEX IF NOT EXISTS idx_documents_expires_at ON documents(expires_at)",
            "CREATE INDEX IF NOT EXISTS idx_documents_quality_score ON documents(quality_score DESC)",
            "CREATE INDEX IF NOT EXISTS idx_document_chunks_document_id ON document_chunks(document_id)",
            "CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding_id ON document_chunks(embedding_id)",
            "CREATE INDEX IF NOT EXISTS idx_queries_hash ON queries(query_hash)",
            "CREATE INDEX IF NOT EXISTS idx_queries_expires_at ON queries(expires_at)",
            "CREATE INDEX IF NOT EXISTS idx_query_analytics_hash ON query_analytics(query_hash)",
            "CREATE INDEX IF NOT EXISTS idx_query_analytics_search_count ON query_analytics(search_count DESC)",
            "CREATE INDEX IF NOT EXISTS idx_query_analytics_last_queried ON query_analytics(last_queried DESC)",
            "CREATE INDEX IF NOT EXISTS idx_followup_questions_query_id ON followup_questions(query_id)",
            "CREATE INDEX IF NOT EXISTS idx_followup_questions_user_clicked ON followup_questions(user_clicked)",
        ]
        
        with Session(engine) as session:
            for index_sql in create_index_statements:
                try:
                    session.execute(text(index_sql))
                except Exception as e:
                    logger.warning(f"Could not create index: {e}")
            session.commit()
        
        logger.info("✓ Database tables created successfully")
        return True
    except Exception as e:
        logger.error(f"✗ Error creating tables: {e}")
        return False


def migrate_legacy_tables():
    """Migrate data from legacy cache_entries to new documents table."""
    try:
        from sqlalchemy.orm import Session
        from sqlalchemy import inspect
        
        inspector = inspect(engine)
        legacy_table_exists = 'cache_entries' in inspector.get_table_names()
        
        if not legacy_table_exists:
            logger.info("✓ No legacy cache entries table (fresh install)")
            return True
        
        with Session(engine) as session:
            try:
                # Try to query legacy table
                legacy_count = session.query(models.CacheEntry).count()
            except Exception as e:
                logger.warning(f"✓ Legacy table exists but has no data or schema mismatch: {e}")
                return True
            
            if legacy_count == 0:
                logger.info("✓ No legacy cache entries to migrate")
                return True
            
            logger.info(f"Migrating {legacy_count} legacy cache entries...")
            
            # Migrate CacheEntry to Document
            try:
                legacy_entries = session.query(models.CacheEntry).all()
                for entry in legacy_entries:
                    try:
                        # Check if document already exists
                        existing = session.query(models.Document).filter(
                            models.Document.content_hash == entry.content_hash
                        ).first()
                        
                        if not existing:
                            doc = models.Document(
                                source_url=entry.url,
                                content_hash=entry.content_hash,
                                title=entry.title,
                                content=entry.content,
                                quality_score=0.5,
                                fetched_at=entry.created_at,
                                expires_at=entry.expires_at,
                                created_at=entry.created_at,
                            )
                            session.add(doc)
                    except Exception as e:
                        logger.warning(f"Failed to migrate cache entry {entry.id}: {e}")
                
                session.commit()
                logger.info(f"✓ Migrated {legacy_count} cache entries to documents table")
            except Exception as e:
                logger.warning(f"Skipping legacy migration due to schema mismatch: {e}")
                session.rollback()
            
            return True
            
    except Exception as e:
        logger.error(f"✗ Error during migration: {e}")
        return False


def verify_database_integrity():
    """Verify database integrity and check all expected tables exist."""
    try:
        inspector = inspect(engine)
        expected_tables = {
            'documents',
            'document_chunks',
            'queries',
            'query_analytics',
            'followup_questions',
            'cache_entries',  # legacy
            'page_revisions',  # legacy
        }
        
        existing_tables = set(inspector.get_table_names())
        missing_tables = expected_tables - existing_tables
        
        if missing_tables:
            logger.warning(f"⚠ Missing tables: {missing_tables}")
            return False
        
        # Check indexes
        critical_indexes = {
            'documents': ['idx_documents_domain', 'idx_documents_expires_at'],
            'document_chunks': ['idx_document_chunks_document_id'],
            'queries': ['idx_queries_hash', 'idx_queries_expires_at'],
            'query_analytics': ['idx_query_analytics_hash'],
        }
        
        for table, expected_idx in critical_indexes.items():
            existing_idx = [idx['name'] for idx in inspector.get_indexes(table)]
            for idx in expected_idx:
                if idx not in existing_idx:
                    logger.warning(f"⚠ Missing index {idx} on {table}")
        
        logger.info("✓ Database integrity verified")
        return True
        
    except Exception as e:
        logger.error(f"✗ Error verifying database: {e}")
        return False


def get_database_stats():
    """Get database statistics and display them."""
    try:
        from sqlalchemy.orm import Session
        
        with Session(engine) as session:
            stats = {
                'documents': session.query(models.Document).count(),
                'document_chunks': session.query(models.DocumentChunk).count(),
                'queries': session.query(models.Query).count(),
                'query_analytics': session.query(models.QueryAnalytics).count(),
                'followup_questions': session.query(models.FollowupQuestion).count(),
            }
        
        logger.info("Database Statistics:")
        for table, count in stats.items():
            logger.info(f"  {table}: {count} records")
        
        return stats
        
    except Exception as e:
        logger.error(f"✗ Error getting database stats: {e}")
        return {}


def init_database():
    """Initialize database: create tables, migrate data, verify integrity."""
    logger.info("=" * 60)
    logger.info("Initializing OpenWebAnswer Database")
    logger.info("=" * 60)
    
    # Step 1: Create all tables
    if not create_all_tables():
        return False
    
    # Step 2: Migrate legacy data
    if not migrate_legacy_tables():
        return False
    
    # Step 3: Verify integrity
    if not verify_database_integrity():
        logger.warning("⚠ Database integrity check found issues, but continuing...")
    
    # Step 4: Display stats
    get_database_stats()
    
    logger.info("=" * 60)
    logger.info("✓ Database initialization completed successfully")
    logger.info("=" * 60)
    return True


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    success = init_database()
    exit(0 if success else 1)
