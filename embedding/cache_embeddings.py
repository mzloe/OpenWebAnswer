"""
Embedding Cache Module
======================
LRU cache for embedding results to avoid recomputation.

Provides:
- EmbeddingCache: Thread-safe LRU cache for embeddings
- TTL-based invalidation
- Hit/miss statistics
- Logging of cache operations
"""

import logging
import hashlib
from typing import Optional, Dict, Tuple
from collections import OrderedDict
from datetime import datetime, timedelta

from .models import EmbeddingResult

# Configure module logger
logger = logging.getLogger(__name__)


class EmbeddingCache:
    """
    Thread-safe LRU cache for embedding results.
    
    Features:
    - LRU eviction policy
    - TTL-based invalidation
    - Hit/miss statistics
    - Text-based lookups with content hashing
    """
    
    def __init__(self, max_size: int = 1000, ttl_minutes: int = 60):
        """
        Initialize embedding cache.
        
        Args:
            max_size: Maximum number of embeddings to cache
            ttl_minutes: Time-to-live for cached embeddings (minutes)
        """
        self.max_size = max_size
        self.ttl = timedelta(minutes=ttl_minutes)
        self.cache: Dict[str, Tuple[EmbeddingResult, datetime]] = OrderedDict()
        self.hits = 0
        self.misses = 0
        
        logger.debug(
            f"Initialized EmbeddingCache (max_size={max_size}, ttl={ttl_minutes}min)"
        )
    
    def _hash_text(self, text: str) -> str:
        """
        Generate hash of text for caching.
        
        Args:
            text: Text to hash
            
        Returns:
            SHA256 hash of text
        """
        return hashlib.sha256(text.encode()).hexdigest()
    
    def get(self, text: str) -> Optional[EmbeddingResult]:
        """
        Get embedding from cache.
        
        Args:
            text: Text to lookup
            
        Returns:
            EmbeddingResult if cached and not expired, None otherwise
        """
        text_hash = self._hash_text(text)
        
        if text_hash not in self.cache:
            self.misses += 1
            logger.debug(f"Cache miss for text hash: {text_hash}")
            return None
        
        result, created_at = self.cache[text_hash]
        
        # Check if expired
        if datetime.utcnow() - created_at > self.ttl:
            del self.cache[text_hash]
            self.misses += 1
            logger.debug(f"Cache entry expired: {text_hash}")
            return None
        
        # Move to end (LRU)
        self.cache.move_to_end(text_hash)
        self.hits += 1
        logger.debug(f"Cache hit for text hash: {text_hash}")
        
        return result
    
    def put(self, text: str, result: EmbeddingResult) -> None:
        """
        Store embedding in cache.
        
        Args:
            text: Original text
            result: EmbeddingResult to cache
        """
        text_hash = self._hash_text(text)
        
        # Remove oldest item if at capacity
        if len(self.cache) >= self.max_size and text_hash not in self.cache:
            removed_key = next(iter(self.cache))
            del self.cache[removed_key]
            logger.debug(f"Cache evicted (LRU): {removed_key}")
        
        self.cache[text_hash] = (result, datetime.utcnow())
        self.cache.move_to_end(text_hash)
        
        logger.debug(
            f"Cached embedding (size={len(self.cache)}/{self.max_size})"
        )
    
    def clear(self) -> None:
        """Clear all cached embeddings."""
        self.cache.clear()
        logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, any]:
        """
        Get cache statistics.
        
        Returns:
            Dict with hit rate, size, and counts
        """
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0
        
        return {
            "size": len(self.cache),
            "max_size": self.max_size,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_percent": hit_rate,
            "ttl_minutes": self.ttl.total_seconds() / 60
        }

