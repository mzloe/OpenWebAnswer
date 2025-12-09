"""
Unit tests for embedding module.

Tests:
- EmbeddingEngine initialization and embedding
- Batch embedding operations
- EmbeddingCache functionality
- Rate limiting
- Error handling
"""

import pytest
from embedding import EmbeddingEngine, EmbeddingCache, EmbeddingResult, EmbeddingBatch


class TestEmbeddingEngine:
    """Test EmbeddingEngine class."""
    
    @pytest.fixture
    def engine(self):
        """Create engine instance."""
        return EmbeddingEngine(
            model="sentence-transformers/all-MiniLM-L6-v2",
            device="cpu"
        )
    
    def test_init_default_model(self):
        """Test initialization with default model."""
        engine = EmbeddingEngine()
        assert engine.model_name == "sentence-transformers/all-MiniLM-L6-v2"
        assert engine.device == "cpu"
        assert engine.batch_size == 32
    
    def test_init_custom_model(self):
        """Test initialization with custom parameters."""
        engine = EmbeddingEngine(
            model="sentence-transformers/all-MiniLM-L6-v2",
            device="cpu",
            batch_size=16,
            rate_limit_delay_ms=100
        )
        assert engine.batch_size == 16
        assert engine.rate_limit_delay_ms == 100
    
    def test_get_embedding_dimension(self, engine):
        """Test getting embedding dimension."""
        dim = engine.get_embedding_dimension()
        assert dim == 384  # all-MiniLM-L6-v2 dimension
    
    def test_embed_single_text(self, engine):
        """Test embedding single text."""
        text = "This is a test sentence."
        result = engine.embed(text)
        
        assert isinstance(result, EmbeddingResult)
        assert result.text == text
        assert len(result.embedding) == 384
        assert result.dimension == 384
        assert result.model == "sentence-transformers/all-MiniLM-L6-v2"
    
    def test_embed_empty_text_raises_error(self, engine):
        """Test that empty text raises error."""
        with pytest.raises(ValueError, match="Text cannot be empty"):
            engine.embed("")
    
    def test_embed_whitespace_only_raises_error(self, engine):
        """Test that whitespace-only text raises error."""
        with pytest.raises(ValueError, match="Text cannot be empty"):
            engine.embed("   ")
    
    def test_embed_batch_multiple_texts(self, engine):
        """Test batch embedding of multiple texts."""
        texts = [
            "First text",
            "Second text",
            "Third text"
        ]
        result = engine.embed_batch(texts)
        
        assert isinstance(result, EmbeddingBatch)
        assert result.texts == texts
        assert len(result.embeddings) == 3
        assert all(len(emb) == 384 for emb in result.embeddings)
        assert result.dimension == 384
        assert result.batch_size == 3
        assert result.processing_time_ms > 0
    
    def test_embed_batch_empty_raises_error(self, engine):
        """Test that empty batch raises error."""
        with pytest.raises(ValueError, match="Texts list cannot be empty"):
            engine.embed_batch([])
    
    def test_embed_batch_with_empty_strings(self, engine):
        """Test batch with some empty strings (should filter them)."""
        texts = ["Valid text", "", "Another valid"]
        result = engine.embed_batch(texts)
        
        assert len(result.embeddings) == 2
        assert result.batch_size == 2
    
    def test_embedding_dimension_consistency(self, engine):
        """Test that embeddings have consistent dimensions."""
        texts = ["Short", "This is a much longer text with more words and content"]
        result = engine.embed_batch(texts)
        
        assert all(len(emb) == engine.get_embedding_dimension() for emb in result.embeddings)
    
    def test_embeddings_are_vectors(self, engine):
        """Test that embeddings are valid numeric vectors."""
        result = engine.embed("Test text")
        
        assert all(isinstance(x, (int, float)) for x in result.embedding)
        assert not any(x is None for x in result.embedding)


class TestEmbeddingCache:
    """Test EmbeddingCache class."""
    
    @pytest.fixture
    def cache(self):
        """Create cache instance."""
        return EmbeddingCache(max_size=100, ttl_minutes=60)
    
    def test_init_default(self):
        """Test initialization with defaults."""
        cache = EmbeddingCache()
        assert cache.max_size == 1000
        assert cache.hits == 0
        assert cache.misses == 0
    
    def test_init_custom(self):
        """Test initialization with custom parameters."""
        cache = EmbeddingCache(max_size=50, ttl_minutes=30)
        assert cache.max_size == 50
    
    def test_put_and_get(self, cache):
        """Test storing and retrieving embeddings."""
        text = "Test text"
        embedding = [0.1, 0.2, 0.3] * 128  # 384 dims
        result = EmbeddingResult(
            text=text,
            embedding=embedding,
            dimension=384,
            model="test"
        )
        
        cache.put(text, result)
        retrieved = cache.get(text)
        
        assert retrieved is not None
        assert retrieved.text == text
        assert retrieved.embedding == embedding
    
    def test_cache_hit(self, cache):
        """Test cache hit tracking."""
        text = "Test"
        embedding = [0.1] * 384
        result = EmbeddingResult(text=text, embedding=embedding, dimension=384, model="test")
        
        cache.put(text, result)
        cache.get(text)
        
        assert cache.hits == 1
        assert cache.misses == 0
    
    def test_cache_miss(self, cache):
        """Test cache miss tracking."""
        cache.get("Non-existent text")
        
        assert cache.hits == 0
        assert cache.misses == 1
    
    def test_cache_miss_then_hit(self, cache):
        """Test cache miss followed by hit."""
        text = "Test"
        embedding = [0.1] * 384
        result = EmbeddingResult(text=text, embedding=embedding, dimension=384, model="test")
        
        cache.get(text)  # Miss
        cache.put(text, result)
        cache.get(text)  # Hit
        
        assert cache.hits == 1
        assert cache.misses == 1
    
    def test_cache_lru_eviction(self):
        """Test LRU eviction when cache is full."""
        cache = EmbeddingCache(max_size=3)
        
        texts = ["text1", "text2", "text3", "text4"]
        embedding = [0.1] * 384
        
        for text in texts[:3]:
            result = EmbeddingResult(text=text, embedding=embedding, dimension=384, model="test")
            cache.put(text, result)
        
        # Cache is full, adding new item should evict first
        result = EmbeddingResult(text=texts[3], embedding=embedding, dimension=384, model="test")
        cache.put(texts[3], result)
        
        # text1 should be evicted
        assert cache.get(texts[0]) is None
        # text2, text3, text4 should still be there
        assert cache.get(texts[1]) is not None
        assert cache.get(texts[2]) is not None
        assert cache.get(texts[3]) is not None
    
    def test_cache_clear(self, cache):
        """Test clearing cache."""
        text = "Test"
        embedding = [0.1] * 384
        result = EmbeddingResult(text=text, embedding=embedding, dimension=384, model="test")
        
        cache.put(text, result)
        assert len(cache.cache) == 1
        
        cache.clear()
        assert len(cache.cache) == 0
    
    def test_cache_stats(self, cache):
        """Test cache statistics."""
        text = "Test"
        embedding = [0.1] * 384
        result = EmbeddingResult(text=text, embedding=embedding, dimension=384, model="test")
        
        cache.put(text, result)
        cache.get(text)  # Hit
        cache.get("other")  # Miss
        
        stats = cache.get_stats()
        
        assert stats["size"] == 1
        assert stats["max_size"] == 100
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["hit_rate_percent"] == 50.0
    
    def test_cache_text_hash_consistency(self, cache):
        """Test that same text always generates same hash."""
        text = "Consistent text"
        hash1 = cache._hash_text(text)
        hash2 = cache._hash_text(text)
        
        assert hash1 == hash2


class TestEmbeddingModels:
    """Test EmbeddingResult and EmbeddingBatch models."""
    
    def test_embedding_result_valid(self):
        """Test valid EmbeddingResult creation."""
        result = EmbeddingResult(
            text="Test",
            embedding=[0.1, 0.2, 0.3],
            dimension=3,
            model="test"
        )
        assert result.text == "Test"
        assert len(result.embedding) == 3
    
    def test_embedding_result_empty_text_raises_error(self):
        """Test that empty text raises error."""
        with pytest.raises(ValueError, match="Text cannot be empty"):
            EmbeddingResult(
                text="",
                embedding=[0.1, 0.2],
                dimension=2,
                model="test"
            )
    
    def test_embedding_result_dimension_mismatch_raises_error(self):
        """Test that dimension mismatch raises error."""
        with pytest.raises(ValueError, match="Embedding dimension mismatch"):
            EmbeddingResult(
                text="Test",
                embedding=[0.1, 0.2],
                dimension=3,  # Mismatch!
                model="test"
            )
    
    def test_embedding_batch_valid(self):
        """Test valid EmbeddingBatch creation."""
        batch = EmbeddingBatch(
            texts=["Text1", "Text2"],
            embeddings=[[0.1, 0.2], [0.3, 0.4]],
            dimension=2,
            model="test"
        )
        assert batch.batch_size == 2
    
    def test_embedding_batch_length_mismatch_raises_error(self):
        """Test that length mismatch raises error."""
        with pytest.raises(ValueError, match="length mismatch"):
            EmbeddingBatch(
                texts=["Text1", "Text2"],
                embeddings=[[0.1, 0.2]],  # Only 1 embedding!
                dimension=2,
                model="test"
            )
    
    def test_embedding_batch_dimension_mismatch_raises_error(self):
        """Test that embedding dimension mismatch raises error."""
        with pytest.raises(ValueError, match="dimension mismatch"):
            EmbeddingBatch(
                texts=["Text1"],
                embeddings=[[0.1, 0.2, 0.3]],
                dimension=2,  # Mismatch!
                model="test"
            )

