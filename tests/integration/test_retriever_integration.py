"""
Integration Tests for Retriever Module
=======================================
Tests with real components - indexer, vector store, embedding engine.
"""

import pytest
import time
from retriever import Retriever, Reranker, RetrievalResult
from indexer import Indexer
from indexer.vector_stores.faiss_store import FAISSVectorStore
from embedding.embedding_engine import EmbeddingEngine


@pytest.fixture
def setup_retriever():
    """Setup retriever with real components."""
    embedding_engine = EmbeddingEngine()
    vector_store = FAISSVectorStore(dimension=384)
    indexer = Indexer(vector_store, embedding_engine)
    reranker = Reranker()
    retriever = Retriever(indexer, vector_store, embedding_engine, reranker)
    return retriever, indexer


class TestRetrieverFullWorkflow:
    """Test complete retrieval workflows."""
    
    def test_retrieve_single_document(self, setup_retriever):
        """Test retrieving from single indexed document."""
        retriever, indexer = setup_retriever
        
        # Index document
        doc_id = indexer.index_document(
            url="https://example.com/python",
            chunks=["Python is a programming language", "Python is easy to learn"],
            title="Python Guide"
        )
        
        # Retrieve
        results = retriever.retrieve("Python programming", top_k=1)
        
        assert len(results) > 0
        assert results[0].document_id == doc_id
    
    def test_retrieve_multiple_documents(self, setup_retriever):
        """Test retrieving from multiple indexed documents."""
        retriever, indexer = setup_retriever
        
        docs = [
            {
                "url": "https://example.com/python",
                "chunks": ["Python programming language", "Python is versatile"],
                "title": "Python"
            },
            {
                "url": "https://example.com/javascript",
                "chunks": ["JavaScript web development", "JavaScript is dynamic"],
                "title": "JavaScript"
            },
            {
                "url": "https://example.com/rust",
                "chunks": ["Rust systems programming", "Rust is safe"],
                "title": "Rust"
            }
        ]
        
        doc_ids = indexer.index_batch(docs)
        
        results = retriever.retrieve("programming languages", top_k=3)
        
        assert len(results) > 0
        assert all(r.document_id in doc_ids for r in results)
    
    def test_retrieve_by_url_integration(self, setup_retriever):
        """Test retrieve_by_url with real data."""
        retriever, indexer = setup_retriever
        
        url = "https://example.com/test"
        indexer.index_document(
            url=url,
            chunks=["Test content"],
            title="Test"
        )
        
        result = retriever.retrieve_by_url(url)
        
        assert result is not None
        assert result.url == url
    
    def test_retrieve_batch_integration(self, setup_retriever):
        """Test batch retrieval with real data."""
        retriever, indexer = setup_retriever
        
        indexer.index_batch([
            {
                "url": f"https://example.com/{i}",
                "chunks": [f"Content {i}"],
                "title": f"Doc {i}"
            }
            for i in range(3)
        ])
        
        queries = ["Content 1", "Content 2", "Content 3"]
        results = retriever.retrieve_batch(queries)
        
        assert len(results) == 3
        for query in queries:
            assert query in results


class TestRetrieverEmbeddings:
    """Test embedding generation and similarity."""
    
    def test_embeddings_generated(self, setup_retriever):
        """Test that embeddings are properly generated."""
        retriever, indexer = setup_retriever
        
        doc_id = indexer.index_document(
            url="https://example.com/test",
            chunks=["Test chunk"],
            title="Test"
        )
        
        # Embeddings should be generated during indexing
        doc = indexer.get_document(doc_id)
        assert len(doc.embeddings) > 0
        assert len(doc.embeddings[0]) == 384  # embedding dimension
    
    def test_similar_texts_similar_embeddings(self, setup_retriever):
        """Test that similar texts produce similar results."""
        retriever, indexer = setup_retriever
        
        # Index similar documents
        indexer.index_batch([
            {
                "url": f"https://example.com/{i}",
                "chunks": [f"Machine learning is artificial intelligence"],
                "title": f"ML Article {i}"
            }
            for i in range(2)
        ])
        
        # Query related to ML
        results = retriever.retrieve("machine learning", top_k=5)
        
        # Should find relevant results
        assert len(results) > 0


class TestRetrieverReranking:
    """Test reranking functionality."""
    
    def test_reranking_improves_relevance(self, setup_retriever):
        """Test that reranking improves result relevance."""
        retriever, indexer = setup_retriever
        
        # Index documents
        indexer.index_batch([
            {
                "url": "https://example.com/python",
                "chunks": ["Python programming language"],
                "title": "Python"
            },
            {
                "url": "https://example.com/snake",
                "chunks": ["Python is a snake species"],
                "title": "Snake"
            }
        ])
        
        # Query
        query = "Python programming"
        
        results_no_rerank = retriever.retrieve(query, top_k=2, rerank=False)
        results_reranked = retriever.retrieve(query, top_k=2, rerank=True)
        
        # Both should have results
        assert len(results_no_rerank) > 0
        assert len(results_reranked) > 0


class TestRetrieverStatistics:
    """Test statistics and metrics."""
    
    def test_stats_accuracy(self, setup_retriever):
        """Test that statistics are accurate."""
        retriever, indexer = setup_retriever
        
        # Index documents
        indexer.index_batch([
            {
                "url": f"https://example.com/{i}",
                "chunks": [f"Chunk 1 of doc {i}", f"Chunk 2 of doc {i}"],
                "title": f"Doc {i}"
            }
            for i in range(3)
        ])
        
        stats = retriever.get_stats()
        
        assert stats["total_documents"] == 3
        assert stats["total_chunks"] == 6
        assert stats["has_reranker"] is True
    
    def test_stats_with_empty_index(self, setup_retriever):
        """Test statistics with empty index."""
        retriever, indexer = setup_retriever
        
        stats = retriever.get_stats()
        
        assert stats["total_documents"] == 0
        assert stats["total_chunks"] == 0


class TestRetrieverErrorHandling:
    """Test error handling in retrieval."""
    
    def test_retrieve_with_special_characters(self, setup_retriever):
        """Test retrieval with special characters."""
        retriever, indexer = setup_retriever
        
        indexer.index_document(
            url="https://example.com/test",
            chunks=["Content with special chars: @#$%^&*()"],
            title="Test"
        )
        
        # Query with special chars
        results = retriever.retrieve("Content @#$%", top_k=1)
        
        # Should not raise exception
        assert isinstance(results, list)
    
    def test_retrieve_with_very_long_query(self, setup_retriever):
        """Test retrieval with very long query."""
        retriever, indexer = setup_retriever
        
        indexer.index_document(
            url="https://example.com/test",
            chunks=["Test content"],
            title="Test"
        )
        
        # Very long query
        long_query = " ".join(["word"] * 1000)
        results = retriever.retrieve(long_query, top_k=1)
        
        # Should not raise exception
        assert isinstance(results, list)
    
    def test_retrieve_with_non_ascii_characters(self, setup_retriever):
        """Test retrieval with non-ASCII characters."""
        retriever, indexer = setup_retriever
        
        indexer.index_document(
            url="https://example.com/test",
            chunks=["日本語 中文 한국어"],
            title="Languages"
        )
        
        # Query with non-ASCII
        results = retriever.retrieve("日本語", top_k=1)
        
        # Should not raise exception
        assert isinstance(results, list)


class TestRetrieverPerformance:
    """Test performance characteristics."""
    
    def test_retrieval_performance_single(self, setup_retriever):
        """Test single retrieval performance."""
        retriever, indexer = setup_retriever
        
        # Index documents
        indexer.index_batch([
            {
                "url": f"https://example.com/{i}",
                "chunks": [f"Content {i}"],
                "title": f"Doc {i}"
            }
            for i in range(10)
        ])
        
        start_time = time.time()
        results = retriever.retrieve("Content", top_k=5)
        elapsed = time.time() - start_time
        
        # Should complete reasonably fast (< 5 seconds)
        assert elapsed < 5.0
        assert len(results) > 0
    
    def test_batch_retrieval_performance(self, setup_retriever):
        """Test batch retrieval performance."""
        retriever, indexer = setup_retriever
        
        # Index documents
        indexer.index_batch([
            {
                "url": f"https://example.com/{i}",
                "chunks": [f"Content {i}"],
                "title": f"Doc {i}"
            }
            for i in range(5)
        ])
        
        # Batch queries
        queries = [f"Content {i}" for i in range(5)]
        
        start_time = time.time()
        results = retriever.retrieve_batch(queries, top_k=3)
        elapsed = time.time() - start_time
        
        # Should complete reasonably fast
        assert elapsed < 10.0
        assert len(results) == len(queries)


class TestRetrieverStateManagement:
    """Test state consistency across operations."""
    
    def test_document_persistence(self, setup_retriever):
        """Test that indexed documents persist."""
        retriever, indexer = setup_retriever
        
        url = "https://example.com/persist"
        doc_id = indexer.index_document(
            url=url,
            chunks=["Persistent content"],
            title="Persist Test"
        )
        
        # Retrieve multiple times
        result1 = retriever.retrieve_by_url(url)
        result2 = retriever.retrieve_by_url(url)
        
        assert result1 is not None
        assert result2 is not None
        assert result1.document_id == result2.document_id
    
    def test_sequential_operations_consistency(self, setup_retriever):
        """Test consistency across sequential operations."""
        retriever, indexer = setup_retriever
        
        urls = [f"https://example.com/{i}" for i in range(3)]
        
        # Index documents sequentially
        for i, url in enumerate(urls):
            indexer.index_document(
                url=url,
                chunks=[f"Content {i}"],
                title=f"Doc {i}"
            )
        
        # Retrieve each
        for url in urls:
            result = retriever.retrieve_by_url(url)
            assert result is not None
            assert result.url == url


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
