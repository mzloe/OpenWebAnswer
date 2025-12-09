"""
Integration Tests - Vector Store Module
========================================
Integration tests for FAISSVectorStore with real embeddings.

Tests:
- Adding and searching embeddings
- Batch operations
- Persistence (save/load)
- Rate limiting
- Error handling
"""

import pytest
import os
import tempfile
from indexer.vector_stores import FAISSVectorStore
from indexer.vector_store import VectorSearchResult
from embedding import EmbeddingEngine


class TestFAISSVectorStore:
    """Test FAISSVectorStore class."""
    
    @pytest.fixture
    def store(self):
        """Create store instance."""
        return FAISSVectorStore(dimension=384)
    
    @pytest.fixture
    def engine(self):
        """Create embedding engine for testing."""
        return EmbeddingEngine(model="sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    
    def test_init_valid_dimension(self):
        """Test initialization with valid dimension."""
        store = FAISSVectorStore(dimension=384)
        assert store.dimension == 384
        assert store.get_size() == 0
    
    def test_init_invalid_dimension_raises_error(self):
        """Test that invalid dimension raises error."""
        with pytest.raises(ValueError, match="Dimension must be > 0"):
            FAISSVectorStore(dimension=0)
        
        with pytest.raises(ValueError, match="Dimension must be > 0"):
            FAISSVectorStore(dimension=-1)
    
    def test_add_single_embedding(self, store):
        """Test adding single embedding."""
        embedding = [0.1] * 384
        metadata = {"text": "Test document", "url": "https://example.com"}
        
        embedding_id = store.add(embedding, metadata)
        
        assert embedding_id == "0"
        assert store.get_size() == 1
    
    def test_add_embedding_dimension_mismatch_raises_error(self, store):
        """Test that dimension mismatch raises error."""
        embedding = [0.1] * 200  # Wrong dimension!
        
        with pytest.raises(ValueError, match="Embedding dimension mismatch"):
            store.add(embedding)
    
    def test_add_batch_embeddings(self, store):
        """Test adding batch of embeddings."""
        embeddings = [[0.1] * 384 for _ in range(3)]
        metadatas = [
            {"text": f"Document {i}", "url": f"https://example.com/{i}"}
            for i in range(3)
        ]
        
        embedding_ids = store.add_batch(embeddings, metadatas)
        
        assert len(embedding_ids) == 3
        assert embedding_ids == ["0", "1", "2"]
        assert store.get_size() == 3
    
    def test_add_batch_empty_raises_error(self, store):
        """Test that empty batch raises error."""
        with pytest.raises(ValueError, match="Embeddings list cannot be empty"):
            store.add_batch([])
    
    def test_add_batch_dimension_mismatch_raises_error(self, store):
        """Test that batch dimension mismatch raises error."""
        embeddings = [
            [0.1] * 384,
            [0.1] * 200,  # Wrong!
            [0.1] * 384
        ]
        
        with pytest.raises(ValueError, match="dimension mismatch"):
            store.add_batch(embeddings)
    
    def test_search_single_result(self, store):
        """Test searching for similar embeddings."""
        # Add embedding
        embedding = [0.1] * 384
        store.add(embedding, {"text": "Similar text"})
        
        # Search (same embedding should be most similar)
        results = store.search(embedding, top_k=1)
        
        assert len(results) == 1
        assert isinstance(results[0], VectorSearchResult)
        assert results[0].embedding_id == "0"
        assert results[0].distance == 0.0  # Exact match
    
    def test_search_multiple_results(self, store):
        """Test searching returns top_k results."""
        # Add multiple embeddings
        embeddings = [[0.1 + i*0.01] * 384 for i in range(5)]
        for emb in embeddings:
            store.add(emb)
        
        # Search
        query = [0.11] * 384
        results = store.search(query, top_k=3)
        
        assert len(results) == 3
        assert all(isinstance(r, VectorSearchResult) for r in results)
        # Results should be ordered by distance (ascending)
        distances = [r.distance for r in results]
        assert distances == sorted(distances)
    
    def test_search_empty_store(self, store):
        """Test searching in empty store returns empty list."""
        query = [0.1] * 384
        results = store.search(query, top_k=5)
        
        assert len(results) == 0
    
    def test_search_dimension_mismatch_raises_error(self, store):
        """Test that query dimension mismatch raises error."""
        query = [0.1] * 200  # Wrong dimension!
        
        with pytest.raises(ValueError, match="Query dimension mismatch"):
            store.search(query)
    
    def test_search_with_distance_threshold(self, store):
        """Test search with distance threshold."""
        # Add embeddings
        embeddings = [[0.1 + i*0.1] * 384 for i in range(3)]
        for emb in embeddings:
            store.add(emb)
        
        # Search with threshold
        query = [0.1] * 384
        results = store.search(query, top_k=10, distance_threshold=1.0)
        
        # Should only return results within threshold
        assert all(r.distance <= 1.0 for r in results)
    
    def test_delete_embedding(self, store):
        """Test deleting embedding."""
        embedding = [0.1] * 384
        embedding_id = store.add(embedding, {"text": "Temporary"})
        
        success = store.delete(embedding_id)
        
        assert success is True
        assert store.metadata_store[0]["deleted"] is True
    
    def test_delete_nonexistent_raises_warning(self, store):
        """Test deleting non-existent embedding."""
        success = store.delete("999")
        
        assert success is False
    
    def test_get_size(self, store):
        """Test getting store size."""
        assert store.get_size() == 0
        
        store.add([0.1] * 384)
        assert store.get_size() == 1
        
        store.add_batch([[0.1] * 384, [0.2] * 384])
        assert store.get_size() == 3
    
    def test_get_stats(self, store):
        """Test getting store statistics."""
        store.add([0.1] * 384)
        store.add([0.2] * 384)
        store.delete("0")
        
        stats = store.get_stats()
        
        assert stats["total_embeddings"] == 2
        assert stats["deleted_count"] == 1
        assert stats["active_embeddings"] == 1
        assert stats["dimension"] == 384
    
    def test_clear(self, store):
        """Test clearing store."""
        store.add([0.1] * 384)
        store.add([0.2] * 384)
        
        assert store.get_size() == 2
        
        store.clear()
        
        assert store.get_size() == 0
        assert len(store.metadata_store) == 0
    
    def test_save_and_load(self, store):
        """Test saving and loading store."""
        # Add embeddings
        store.add([0.1] * 384, {"text": "First"})
        store.add([0.2] * 384, {"text": "Second"})
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Save
            store.save(tmpdir)
            assert os.path.exists(os.path.join(tmpdir, "faiss.index"))
            assert os.path.exists(os.path.join(tmpdir, "metadata.json"))
            
            # Create new store and load
            new_store = FAISSVectorStore(dimension=384)
            new_store.load(tmpdir)
            
            # Verify
            assert new_store.get_size() == 2
            assert new_store.id_counter == 2
            
            # Verify search works
            results = new_store.search([0.1] * 384, top_k=1)
            assert len(results) == 1


class TestEmbeddingAndVectorStoreIntegration:
    """Integration tests with real embeddings and vector store."""
    
    @pytest.fixture
    def setup(self):
        """Set up engine and store."""
        engine = EmbeddingEngine(model="sentence-transformers/all-MiniLM-L6-v2", device="cpu")
        store = FAISSVectorStore(dimension=384)
        return engine, store
    
    def test_embed_and_store_single_text(self, setup):
        """Test embedding text and storing in vector store."""
        engine, store = setup
        
        text = "Python is a programming language"
        result = engine.embed(text)
        
        embedding_id = store.add(result.embedding, {"text": text})
        
        assert store.get_size() == 1
        assert embedding_id == "0"
    
    def test_embed_batch_and_store(self, setup):
        """Test batch embedding and storing."""
        engine, store = setup
        
        texts = [
            "Machine learning is awesome",
            "Deep learning with neural networks",
            "Natural language processing is cool"
        ]
        
        batch_result = engine.embed_batch(texts)
        
        metadatas = [{"text": t} for t in texts]
        embedding_ids = store.add_batch(batch_result.embeddings, metadatas)
        
        assert len(embedding_ids) == 3
        assert store.get_size() == 3
    
    def test_search_similar_embeddings(self, setup):
        """Test searching for similar embeddings."""
        engine, store = setup
        
        # Store similar texts
        texts = [
            "The cat is sitting on the mat",
            "A dog is playing in the park",
            "The cat is sleeping peacefully",
            "Dogs are loyal animals"
        ]
        
        for text in texts:
            result = engine.embed(text)
            store.add(result.embedding, {"text": text})
        
        # Search for similar text
        query_text = "Cats are sleeping"
        query_result = engine.embed(query_text)
        search_results = store.search(query_result.embedding, top_k=2)
        
        # Should retrieve cat-related documents
        assert len(search_results) == 2
        assert all(isinstance(r, VectorSearchResult) for r in search_results)
        
        # Results should have metadata
        assert all(r.metadata for r in search_results)
    
    def test_full_qa_pipeline_simulation(self, setup):
        """Simulate full QA pipeline: embed texts, store, and retrieve."""
        engine, store = setup
        
        # Simulate ingested documents
        documents = [
            {"title": "Python Basics", "text": "Python is a high-level programming language"},
            {"title": "ML Guide", "text": "Machine learning uses data to train models"},
            {"title": "NLP Intro", "text": "Natural language processing works with text"},
            {"title": "Deep Learning", "text": "Neural networks learn from data"}
        ]
        
        # Embed and store all documents
        for i, doc in enumerate(documents):
            result = engine.embed(doc["text"])
            store.add(
                result.embedding,
                {"title": doc["title"], "text": doc["text"], "doc_id": i}
            )
        
        # Query
        query = "How does machine learning work?"
        query_result = engine.embed(query)
        search_results = store.search(query_result.embedding, top_k=2)
        
        # Verify
        assert len(search_results) == 2
        assert all(isinstance(r, VectorSearchResult) for r in search_results)
        
        # Print top result
        top_result = search_results[0]
        assert "text" in top_result.metadata
        assert "title" in top_result.metadata
