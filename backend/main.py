"""
FastAPI Backend Application
===========================
Main entry point for the OpenWebAnswer backend.

The application provides:
- Real-time QA endpoint (POST /query)
- Health monitoring (GET /health)
- Background cleanup scheduler (APScheduler)
- Analytics and monitoring endpoints
- CORS and security middleware
- Structured logging and error handling
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.openapi.utils import get_openapi

from backend.core.config import settings
from backend.core.logging import setup_logging
from backend.api.routes import query, health, analytics
from backend.database.db import engine, Base, SessionLocal
from backend.database.repositories.chunk_repo import ChunkRepository
from backend.jobs.cleanup_scheduler import CleanupScheduler
from backend.jobs.scheduler import initialize_scheduler, start_scheduler, stop_scheduler
from cache.cache_manager import CacheManager
from embedding.embedding_engine import EmbeddingEngine
from indexer.vector_store_manager import VectorStoreManager

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan context manager.
    
    Handles startup and shutdown events including:
    - Database initialization
    - Background scheduler setup
    - Resource cleanup on shutdown
    """
    # Startup
    logger.info("Starting OpenWebAnswer backend...")
    logger.info(f"Environment: {settings.backend_host}:{settings.backend_port}")
    logger.info(f"LLM Provider: {settings.llm_provider}")
    logger.info(f"Embedding Model: {settings.embedding_model}")
    
    # Create database tables if they don't exist
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized")
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}", exc_info=True)
    
    # Initialize background scheduler
    scheduler = None
    try:
        logger.info("Initializing background scheduler...")
        
        # Create cleanup scheduler with required components
        db_session = SessionLocal()
        cache_manager = CacheManager(session=db_session)
        
        # Initialize embedding engine and chunk repository for vector store
        embedding_engine = EmbeddingEngine()
        chunk_repo = ChunkRepository(db_session)
        
        vector_store_manager = VectorStoreManager(
            embedding_engine=embedding_engine,
            faiss_path=settings.faiss_index_path,
            metadata_path=settings.faiss_metadata_path,
            chunk_repo=chunk_repo
        )
        
        cleanup_scheduler = CleanupScheduler()
        cleanup_scheduler.initialize(
            db_session=db_session,
            cache_manager=cache_manager,
            vector_store_manager=vector_store_manager
        )
        
        # Initialize APScheduler with cleanup jobs
        scheduler = initialize_scheduler(
            cleanup_scheduler=cleanup_scheduler,
            enable_jobs=getattr(settings, 'enable_background_jobs', True)
        )
        
        # Start scheduler
        start_scheduler()
        logger.info("Background scheduler started successfully")
        
    except Exception as e:
        logger.warning(f"Failed to initialize background scheduler: {str(e)}")
        logger.warning("Application will continue without background jobs")
    
    yield
    
    # Shutdown
    logger.info("Shutting down OpenWebAnswer backend...")
    
    try:
        if scheduler:
            stop_scheduler()
            logger.info("Background scheduler stopped")
    except Exception as e:
        logger.error(f"Error stopping scheduler: {str(e)}", exc_info=True)


# Create FastAPI app
app = FastAPI(
    title="OpenWebAnswer API",
    description="Real-time QA system with semantic search and caching",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# CORS Middleware - Allow frontend to make requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Trusted Host Middleware - Security
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "0.0.0.0", "testserver"]
)


# Custom OpenAPI schema
def custom_openapi():
    """
    Custom OpenAPI schema with additional documentation.
    """
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="OpenWebAnswer API",
        version="1.0.0",
        description="""
        OpenWebAnswer - Real-time QA System
        
        ## Features
        - 🔍 Semantic search with vector embeddings
        - 💬 Multi-provider LLM support (OpenAI, Anthropic, Ollama)
        - 📚 Persistent caching with TTL-based invalidation
        - ⚡ Hybrid mode: intelligent cache vs real-time decision
        - 🎯 Cross-encoder reranking for relevance
        - 📊 Query analytics and monitoring
        
        ## Modes
        - **realtime**: Always perform web search, ideal for fresh/recent info
        - **cached**: Use cached data only, no web search
        - **hybrid**: Intelligent decision based on query analysis (recommended)
        
        ## Getting Started
        1. Submit a question: `POST /query`
        2. Get real-time answer with sources
        3. Repeat queries benefit from cache hits
        """,
        routes=app.routes,
    )
    
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


# Register API routes
app.include_router(health.router, prefix="/api")
app.include_router(query.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")


# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """
    Root endpoint.
    
    Returns basic API information and links to documentation.
    """
    return {
        "message": "OpenWebAnswer API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/api/health",
        "query": "/api/query"
    }


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handle 404 errors."""
    return {
        "status": "error",
        "message": "Resource not found",
        "detail": str(exc)
    }


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {str(exc)}", exc_info=True)
    return {
        "status": "error",
        "message": "Internal server error",
        "detail": "An unexpected error occurred"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "backend.main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        access_log=True
    )
