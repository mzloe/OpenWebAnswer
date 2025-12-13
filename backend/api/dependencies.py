"""
FastAPI Dependency Injection
============================
Shared dependencies for API endpoints.

Provides:
- get_db: Database session dependency
- get_settings: Application settings dependency
"""

from typing import Generator
from functools import lru_cache
from sqlalchemy.orm import Session

from backend.database.db import SessionLocal
from backend.core.config import Settings, settings


@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings.
    
    Returns:
        Settings: Application configuration
    """
    return settings


def get_db() -> Generator[Session, None, None]:
    """
    Get database session.
    
    Yields:
        Session: SQLAlchemy database session
        
    Usage:
        @app.get("/example")
        def example(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
