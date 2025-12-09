"""
Embedding Engine Module
======================
Generates vector embeddings for text using Sentence Transformers.

Provides:
- EmbeddingEngine: Generate embeddings with batch support, logging, and rate limiting
- Support for local Sentence Transformers models
- Efficient batch embedding with progress tracking
- Rate limiting to avoid resource exhaustion
"""

import logging
import time
from typing import List, Dict, Any
from datetime import datetime, timedelta

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

from .models import EmbeddingResult, EmbeddingBatch

# Configure module logger
logger = logging.getLogger(__name__)


class EmbeddingEngine:
    """
    Generates vector embeddings for text using Sentence Transformers.
    
    Features:
    - Local model loading and caching
    - Batch embedding with progress tracking
    - Rate limiting per client/operation
    - Comprehensive logging
    - Type hints and error handling
    """
    
    def __init__(
        self,
        model: str = "sentence-transformers/all-MiniLM-L6-v2",
        device: str = "cpu",
        batch_size: int = 32,
        rate_limit_delay_ms: int = 0
    ):
        """
        Initialize embedding engine.
        
        Args:
            model: Model name or path (HuggingFace model)
            device: Device to use ('cpu' or 'cuda')
            batch_size: Batch size for embedding
            rate_limit_delay_ms: Delay in ms between batch operations
            
        Raises:
            ImportError: If sentence-transformers not installed
            ValueError: If model cannot be loaded
        """
        if SentenceTransformer is None:
            raise ImportError(
                "sentence-transformers not installed. "
                "Install with: pip install sentence-transformers"
            )
        
        self.model_name = model
        self.device = device
        self.batch_size = batch_size
        self.rate_limit_delay_ms = rate_limit_delay_ms
        self._last_batch_time = None
        
        logger.debug(
            f"Loading embedding model: {model} on device: {device}"
        )
        
        try:
            self.model = SentenceTransformer(model, device=device)
            self.embedding_dimension = self.model.get_sentence_embedding_dimension()
            logger.info(
                f"Successfully loaded model {model} "
                f"(dimension: {self.embedding_dimension})"
            )
        except Exception as e:
            logger.error(f"Failed to load model {model}: {e}")
            raise ValueError(f"Cannot load model {model}: {e}")
    
    def embed(self, text: str) -> EmbeddingResult:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            EmbeddingResult with embedding vector
            
        Raises:
            ValueError: If text is empty
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        
        logger.debug(f"Embedding text of length {len(text)}")
        
        try:
            embedding = self.model.encode(text, convert_to_tensor=False)
            embedding_list = embedding.tolist() if hasattr(embedding, 'tolist') else list(embedding)
            
            result = EmbeddingResult(
                text=text,
                embedding=embedding_list,
                dimension=self.embedding_dimension,
                model=self.model_name
            )
            
            logger.debug(
                f"Successfully embedded text ({len(text)} chars, "
                f"{len(embedding_list)} dims)"
            )
            
            # Apply rate limiting
            self._apply_rate_limit()
            
            return result
        except Exception as e:
            logger.error(f"Failed to embed text: {e}")
            raise
    
    def embed_batch(self, texts: List[str]) -> EmbeddingBatch:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            EmbeddingBatch with all embeddings
            
        Raises:
            ValueError: If texts is empty
        """
        if not texts or len(texts) == 0:
            raise ValueError("Texts list cannot be empty")
        
        # Filter empty texts
        texts = [t for t in texts if t and t.strip()]
        if not texts:
            raise ValueError("All texts are empty")
        
        logger.info(f"Batch embedding {len(texts)} texts")
        start_time = time.time()
        
        try:
            embeddings = self.model.encode(
                texts,
                batch_size=self.batch_size,
                convert_to_tensor=False,
                show_progress_bar=False
            )
            
            # Convert to list if needed
            if hasattr(embeddings, 'tolist'):
                embeddings_list = embeddings.tolist()
            else:
                embeddings_list = [emb.tolist() if hasattr(emb, 'tolist') else list(emb) 
                                 for emb in embeddings]
            
            processing_time_ms = (time.time() - start_time) * 1000
            
            result = EmbeddingBatch(
                texts=texts,
                embeddings=embeddings_list,
                dimension=self.embedding_dimension,
                model=self.model_name,
                processing_time_ms=processing_time_ms
            )
            
            logger.info(
                f"Batch embedding complete: {len(texts)} texts, "
                f"{processing_time_ms:.2f}ms, "
                f"{len(texts) / (processing_time_ms / 1000):.0f} texts/sec"
            )
            
            # Apply rate limiting
            self._apply_rate_limit()
            
            return result
        except Exception as e:
            logger.error(f"Batch embedding failed: {e}")
            raise
    
    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of embeddings.
        
        Returns:
            Embedding dimension (int)
        """
        return self.embedding_dimension
    
    def _apply_rate_limit(self) -> None:
        """Apply rate limiting between operations."""
        if self.rate_limit_delay_ms <= 0:
            return
        
        if self._last_batch_time is not None:
            elapsed_ms = (time.time() - self._last_batch_time) * 1000
            remaining_ms = self.rate_limit_delay_ms - elapsed_ms
            
            if remaining_ms > 0:
                logger.debug(f"Rate limiting: sleeping {remaining_ms:.0f}ms")
                time.sleep(remaining_ms / 1000)
        
        self._last_batch_time = time.time()
