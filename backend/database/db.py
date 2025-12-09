"""
Database Connection Management
==============================
SQLAlchemy engine and session setup.

Provides:
- SQLAlchemy engine from DATABASE_URL
- Session factory for database operations
- Base declarative class for ORM models
"""

import logging
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import StaticPool

from backend.core.config import Settings

logger = logging.getLogger(__name__)

# Get settings
settings = Settings()

# Create engine with appropriate settings for SQLite or PostgreSQL
if "sqlite" in settings.database_url.lower():
    # SQLite configuration
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False  # Set to True for SQL debugging
    )
    
    # Enable foreign keys for SQLite
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
else:
    # PostgreSQL or other database configuration
    engine = create_engine(
        settings.database_url,
        echo=False,  # Set to True for SQL debugging
        pool_pre_ping=True,  # Verify connections before using them
        pool_size=10,
        max_overflow=20
    )

# Create session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base class for all models
Base = declarative_base()

# Log database connection
logger.info(f"Database connection initialized: {settings.database_url[:50]}...")


def get_db():
    """
    Get database session.
    
    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
