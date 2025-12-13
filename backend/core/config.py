"""
Configuration Module
====================
Settings and environment variable management using Pydantic.

Loads configuration from environment variables with sensible defaults.
All settings can be overridden via .env file or OS environment variables.
"""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All settings can be overridden via environment variables or .env file.
    Uses BaseSettings from pydantic-settings for automatic environment loading.
    """
    
    # ====================
    # Backend Configuration
    # ====================
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    log_level: str = "INFO"
    debug: bool = False
    
    # ====================
    # Database Configuration
    # ====================
    # Default: SQLite at /app/database/openwebanswer.db (Docker volume)
    # For local development: sqlite:///./storage/metadata/openwebanswer.db
    # For PostgreSQL: postgresql://user:password@localhost:5432/openwebanswer
    database_url: str = "sqlite:////app/database/openwebanswer.db"
    
    # ====================
    # Search API Configuration
    # ====================
    search_engine: str = "duckduckgo"
    google_api_key: Optional[str] = None
    serpapi_key: Optional[str] = None
    bing_api_key: Optional[str] = None
    brave_api_key: Optional[str] = None
    
    # ====================
    # LLM Configuration
    # ====================
    llm_provider: str = "huggingface"
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-3.5-turbo"
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-2"
    ollama_model: str = "mistral"
    huggingface_model: str = Field(
        default="gpt2-medium",
        description="Hugging Face model for text generation"
    )
    huggingface_use_gpu: bool = False
    
    # ====================
    # Embedding Model Configuration
    # ====================
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    use_openai_embeddings: bool = False
    
    # ====================
    # Vector Store Configuration
    # ====================
    vector_store_type: str = "faiss"
    faiss_index_path: str = "/app/storage/vector_store/index.faiss"
    faiss_metadata_path: str = "/app/storage/metadata/"
    weaviate_url: str = "http://localhost:8080"
    pinecone_api_key: Optional[str] = None
    pinecone_index: Optional[str] = None
    
    # ====================
    # Cache Configuration
    # ====================
    enable_cache: bool = True
    enable_hybrid_mode: bool = True
    cache_default_ttl_seconds: int = 604800  # 7 days
    cache_ttl_news_seconds: int = 7200  # 2 hours
    cache_ttl_static_seconds: int = 2592000  # 30 days
    similarity_threshold: float = 0.85
    
    # ====================
    # Storage Configuration
    # ====================
    storage_path: str = "/app/storage"
    max_cache_size_gb: int = 5
    max_cache_entries: int = 10000
    
    # ====================
    # Frontend Configuration
    # ====================
    frontend_url: str = "http://localhost:3000"
    
    class Config:
        """Pydantic configuration."""
        # Load from .env file if it exists
        env_file = ".env"
        # Use lowercase field names with underscores when reading env vars
        case_sensitive = False
        # Allow population from environment variables
        from_attributes = True
        # Allow extra fields from .env file (feature flags, etc.)
        extra = "ignore"


# Create global settings instance for import
settings = Settings()
