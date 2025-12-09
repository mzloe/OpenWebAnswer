"""
Unit Tests for Retriever Module
================================
Tests for retriever, reranker, and related models.
All dependencies mocked for fast testing.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime

from retriever import Retriever, Reranker, RetrievalResult, RetrievalBatchResult
from retriever.models import RetrievalMetadata
from indexer.models import IndexedDoc


class TestRetrieverInitialization:
    """Test Retriever initialization and validation."""
    
    def test_init_valid(self):
        """Test valid initialization."""
        indexer = Mock()
        vector_store = Mock()
        embedding_engine = Mock()
        
        retriever = Retriever(indexer, vector_store, embedding_engine)
        
        assert retriever.indexer == indexer
        assert retriever.vector_store == vector_store
        assert retriever.embedding_engine == embedding_engine
        assert retriever.reranker is None
    
    def test_init_with_reranker(self):
        """Test initialization with reranker."""
        indexer = Mock()
        vector_store = Mock()
        embedding_engine = Mock()
        reranker = Mock()
        
        retriever = Retriever(indexer, vector_store, embedding_engine, reranker)
        
        assert retriever.reranker == reranker
    
    def test_init_none_indexer_raises_error(self):
        """Test that None indexer raises ValueError."""
        with pytest.raises(ValueError, match="indexer cannot be None"):
            Retriever(None, Mock(), Mock())
    
    def test_init_none_vector_store_raises_error(self):
        """Test that None vector_store raises ValueError."""
        with pytest.raises(ValueError, match="vector_store cannot be None"):
            Retriever(Mock(), None, Mock())
    
    def test_init_none_embedding_engine_raises_error(self):
        """Test that None embedding_engine raises ValueError."""
        with pytest.raises(ValueError, match="embedding_engine cannot be None"):
            Retriever(Mock(), Mock(), None)


class TestRetrieve:
    """Test Retriever.retrieve() method."""
    
    @pytest.fixture
    def retriever_setup(self):
        """Setup retriever with mocked components."""
        indexer = Mock()
        vector_store = Mock()
        embedding_engine = Mock()
        return Retriever(indexer, vector_store, embedding_engine)
    
    def test_retrieve_valid_query(self, retriever_setup):
        """Test retrieve with valid query."""
        retriever = retriever_setup
        
        # Mock embedding
        retriever.embedding_engine.embed.return_value = [0.1] * 384
        
        # Mock vector store search
        from indexer.vector_store import VectorSearchResult
        search_result = VectorSearchResult(
            embedding_id="emb1",
            distance=0.5,
            metadata={"document_id": "doc1", "chunk_index": 0}
        )
        retriever.vector_store.search.return_value = [search_result]
        
        # Mock indexer
        doc = IndexedDoc(
            doc_id="doc1",
            url="https://example.com",
            title="Test Doc",
            chunks=["Test chunk"],
            embeddings=[[0.1] * 384]
        )
        retriever.indexer.get_document.return_value = doc
        
        results = retriever.retrieve("test query", top_k=5)
        
        assert len(results) == 1
        assert results[0].document_id == "doc1"
        assert results[0].title == "Test Doc"
    
    def test_retrieve_empty_query_raises_error(self, retriever_setup):
        """Test retrieve with empty query raises ValueError."""
        with pytest.raises(ValueError, match="query cannot be empty"):
            retriever_setup.retrieve("")
    
    def test_retrieve_invalid_top_k_raises_error(self, retriever_setup):
        """Test retrieve with invalid top_k raises ValueError."""
        with pytest.raises(ValueError, match="top_k must be >= 1"):
            retriever_setup.retrieve("query", top_k=0)
    
    def test_retrieve_non_string_query_raises_error(self, retriever_setup):
        """Test retrieve with non-string query raises ValueError."""
        with pytest.raises(ValueError, match="query must be a string"):
            retriever_setup.retrieve(123)
    
    def test_retrieve_no_results(self, retriever_setup):
        """Test retrieve when vector store returns no results."""
        retriever = retriever_setup
        
        retriever.embedding_engine.embed.return_value = [0.1] * 384
        retriever.vector_store.search.return_value = []
        
        results = retriever.retrieve("query")
        
        assert results == []
    
    def test_retrieve_with_top_k(self, retriever_setup):
        """Test retrieve respects top_k limit."""
        retriever = retriever_setup
        
        retriever.embedding_engine.embed.return_value = [0.1] * 384
        
        from indexer.vector_store import VectorSearchResult
        search_results = [
            VectorSearchResult(
                embedding_id=f"emb{i}",
                distance=0.5,
                metadata={"document_id": f"doc{i}", "chunk_index": 0}
            )
            for i in range(10)
        ]
        retriever.vector_store.search.return_value = search_results
        
        doc = IndexedDoc(
            doc_id="doc0",
            url="https://example.com",
            title="Test",
            chunks=["chunk"],
            embeddings=[[0.1] * 384]
        )
        retriever.indexer.get_document.return_value = doc
        
        results = retriever.retrieve("query", top_k=3)
        
        assert len(results) <= 3


class TestRetrieveByUrl:
    """Test Retriever.retrieve_by_url() method."""
    
    @pytest.fixture
    def retriever_setup(self):
        """Setup retriever with mocked components."""
        indexer = Mock()
        vector_store = Mock()
        embedding_engine = Mock()
        return Retriever(indexer, vector_store, embedding_engine)
    
    def test_retrieve_by_url_found(self, retriever_setup):
        """Test retrieve_by_url when document found."""
        retriever = retriever_setup
        
        doc = IndexedDoc(
            doc_id="doc1",
            url="https://example.com",
            title="Test",
            chunks=["chunk"],
            embeddings=[[0.1] * 384]
        )
        retriever.indexer.list_documents.return_value = [doc]
        
        result = retriever.retrieve_by_url("https://example.com")
        
        assert result is not None
        assert result.document_id == "doc1"
        assert result.url == "https://example.com"
    
    def test_retrieve_by_url_not_found(self, retriever_setup):
        """Test retrieve_by_url when document not found."""
        retriever = retriever_setup
        retriever.indexer.list_documents.return_value = []
        
        result = retriever.retrieve_by_url("https://nonexistent.com")
        
        assert result is None
    
    def test_retrieve_by_url_empty_url_raises_error(self, retriever_setup):
        """Test retrieve_by_url with empty URL raises ValueError."""
        with pytest.raises(ValueError, match="url cannot be empty"):
            retriever_setup.retrieve_by_url("")


class TestRetrieveBatch:
    """Test Retriever.retrieve_batch() method."""
    
    @pytest.fixture
    def retriever_setup(self):
        """Setup retriever with mocked components."""
        indexer = Mock()
        vector_store = Mock()
        embedding_engine = Mock()
        return Retriever(indexer, vector_store, embedding_engine)
    
    def test_retrieve_batch_valid(self, retriever_setup):
        """Test batch retrieval."""
        retriever = retriever_setup
        
        retriever.embedding_engine.embed.return_value = [0.1] * 384
        retriever.vector_store.search.return_value = []
        
        results = retriever.retrieve_batch(["query1", "query2"])
        
        assert len(results) == 2
        assert "query1" in results
        assert "query2" in results
    
    def test_retrieve_batch_empty_list_raises_error(self, retriever_setup):
        """Test batch retrieval with empty list raises ValueError."""
        with pytest.raises(ValueError, match="queries list cannot be empty"):
            retriever_setup.retrieve_batch([])
    
    def test_retrieve_batch_non_list_raises_error(self, retriever_setup):
        """Test batch retrieval with non-list raises ValueError."""
        with pytest.raises(ValueError, match="queries must be a list"):
            retriever_setup.retrieve_batch("not a list")


class TestGetStats:
    """Test Retriever.get_stats() method."""
    
    def test_get_stats(self):
        """Test get_stats returns correct structure."""
        indexer = Mock()
        indexer.get_stats.return_value = {
            "total_documents": 10,
            "total_chunks": 50,
            "total_embeddings": 50
        }
        
        vector_store = Mock()
        vector_store.get_stats.return_value = {"vector_store": "info"}
        
        embedding_engine = Mock()
        
        retriever = Retriever(indexer, vector_store, embedding_engine)
        stats = retriever.get_stats()
        
        assert stats["total_documents"] == 10
        assert stats["has_reranker"] is False


class TestRetrievalResult:
    """Test RetrievalResult dataclass."""
    
    def test_retrieval_result_valid(self):
        """Test valid RetrievalResult."""
        result = RetrievalResult(
            document_id="doc1",
            url="https://example.com",
            title="Test",
            snippet="Test snippet",
            score=0.9
        )
        
        assert result.document_id == "doc1"
        assert result.score == 0.9
    
    def test_retrieval_result_empty_document_id_raises_error(self):
        """Test empty document_id raises ValueError."""
        with pytest.raises(ValueError):
            RetrievalResult(
                document_id="",
                url="https://example.com",
                title="Test",
                snippet="Test",
                score=0.9
            )
    
    def test_retrieval_result_empty_url_raises_error(self):
        """Test empty URL raises ValueError."""
        with pytest.raises(ValueError):
            RetrievalResult(
                document_id="doc1",
                url="",
                title="Test",
                snippet="Test",
                score=0.9
            )
    
    def test_retrieval_result_invalid_score_raises_error(self):
        """Test invalid score raises ValueError."""
        with pytest.raises(ValueError, match="score must be between 0 and 1"):
            RetrievalResult(
                document_id="doc1",
                url="https://example.com",
                title="Test",
                snippet="Test",
                score=1.5
            )


class TestRerankerInitialization:
    """Test Reranker initialization."""
    
    @patch("retriever.reranker.CrossEncoder")
    def test_reranker_init_valid(self, mock_cross_encoder):
        """Test valid reranker initialization."""
        reranker = Reranker(device="cpu")
        assert reranker.model_name == "cross-encoder/ms-marco-MiniLM-L-12-v2"
    
    def test_reranker_empty_model_name_raises_error(self):
        """Test empty model_name raises ValueError."""
        with pytest.raises(ValueError, match="model_name cannot be empty"):
            Reranker(model_name="")


class TestRerankerRerank:
    """Test Reranker.rerank() method."""
    
    @patch("retriever.reranker.CrossEncoder")
    def test_rerank_valid(self, mock_cross_encoder):
        """Test rerank with valid documents."""
        mock_model = Mock()
        mock_cross_encoder.return_value = mock_model
        mock_model.predict.return_value = [0.9, 0.5, 0.3]
        
        reranker = Reranker()
        
        documents = [
            {"document_id": "1", "snippet": "text1"},
            {"document_id": "2", "snippet": "text2"},
            {"document_id": "3", "snippet": "text3"}
        ]
        
        results = reranker.rerank("query", documents)
        
        assert len(results) == 3
        assert results[0]["rerank_score"] == 0.9
    
    @patch("retriever.reranker.CrossEncoder")
    def test_rerank_empty_query_raises_error(self, mock_cross_encoder):
        """Test rerank with empty query raises ValueError."""
        reranker = Reranker()
        
        with pytest.raises(ValueError, match="query cannot be empty"):
            reranker.rerank("", [])
    
    @patch("retriever.reranker.CrossEncoder")
    def test_rerank_empty_documents(self, mock_cross_encoder):
        """Test rerank with empty documents returns empty list."""
        reranker = Reranker()
        
        results = reranker.rerank("query", [])
        
        assert results == []


class TestRetrievalBatchResult:
    """Test RetrievalBatchResult dataclass."""
    
    def test_batch_result_valid(self):
        """Test valid RetrievalBatchResult."""
        result = RetrievalBatchResult(
            total_queries=10,
            total_results=25,
            successful_queries=9
        )
        
        assert result.total_queries == 10
        assert result.total_results == 25


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
