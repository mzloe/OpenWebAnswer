"""
Integration Tests for Indexer Module
======================================
End-to-end tests with real components.

Tests cover:
- Full indexing workflows with real embedding engine
- Vector store integration
- Multi-document indexing and retrieval
- Update and deletion workflows
- Performance and stress scenarios
"""

import pytest
import tempfile
import time
from pathlib import Path

from embedding import EmbeddingEngine, EmbeddingCache
from indexer import Indexer
from indexer.vector_stores import FAISSVectorStore


@pytest.fixture
def embedding_engine():
    """Create real embedding engine."""
    return EmbeddingEngine()


@pytest.fixture
def vector_store(embedding_engine):
    """Create real FAISS vector store."""
    dimension = embedding_engine.get_embedding_dimension()
    return FAISSVectorStore(dimension=dimension)


@pytest.fixture
def indexer(vector_store, embedding_engine):
    """Create indexer with real components."""
    return Indexer(vector_store, embedding_engine)


class TestIndexerFullWorkflow:
    """Tests for complete indexing workflows."""
    
    def test_index_single_document(self, indexer):
        """Test indexing a single document."""
        url = "https://example.com/article1"
        chunks = [
            "Machine learning is a subset of artificial intelligence.",
            "It involves training algorithms on data.",
            "Neural networks are inspired by biological neurons."
        ]
        title = "Machine Learning Basics"
        
        doc_id = indexer.index_document(
            url=url,
            chunks=chunks,
            title=title
        )
        
        assert doc_id is not None
        
        doc = indexer.get_document(doc_id)
        assert doc is not None
        assert doc.url == url
        assert len(doc.chunks) == 3
        assert len(doc.embeddings) == 3
    
    def test_index_multiple_documents(self, indexer):
        """Test indexing multiple documents."""
        documents = [
            {
                "url": "https://example.com/python",
                "chunks": [
                    "Python is a high-level programming language.",
                    "It supports multiple programming paradigms.",
                    "Python is widely used in data science and web development."
                ],
                "title": "Python Programming"
            },
            {
                "url": "https://example.com/javascript",
                "chunks": [
                    "JavaScript is the language of web browsers.",
                    "It enables interactive web applications.",
                    "JavaScript can also be used for backend development with Node.js."
                ],
                "title": "JavaScript Basics"
            },
            {
                "url": "https://example.com/rust",
                "chunks": [
                    "Rust is a systems programming language.",
                    "It provides memory safety without garbage collection.",
                    "Rust is designed for performance and reliability."
                ],
                "title": "Rust Programming"
            }
        ]
        
        doc_ids = indexer.index_batch(documents)
        
        assert len(doc_ids) == 3
        
        stats = indexer.get_stats()
        assert stats["total_documents"] == 3
        assert stats["total_chunks"] == 9
    
    def test_update_and_verify(self, indexer):
        """Test updating a document and verifying changes."""
        # Initial indexing
        doc_id = indexer.index_document(
            url="https://example.com/article",
            chunks=["Old chunk 1", "Old chunk 2"]
        )
        
        doc_before = indexer.get_document(doc_id)
        old_chunks_count = len(doc_before.chunks)
        
        # Update document
        new_chunks = [
            "New chunk 1",
            "New chunk 2",
            "New chunk 3",
            "New chunk 4"
        ]
        success = indexer.update_document(doc_id, new_chunks)
        
        assert success is True
        
        # Verify update
        doc_after = indexer.get_document(doc_id)
        assert len(doc_after.chunks) == 4
        assert len(doc_after.chunks) != old_chunks_count
        assert doc_after.chunks == new_chunks
    
    def test_delete_and_verify(self, indexer):
        """Test deleting a document and verifying removal."""
        # Index multiple documents
        doc_id1 = indexer.index_document(
            url="https://example.com/1",
            chunks=["Chunk 1"]
        )
        doc_id2 = indexer.index_document(
            url="https://example.com/2",
            chunks=["Chunk 2"]
        )
        
        assert len(indexer.list_documents()) == 2
        
        # Delete one document
        success = indexer.delete_document(doc_id1)
        
        assert success is True
        assert len(indexer.list_documents()) == 1
        assert indexer.get_document(doc_id1) is None
        assert indexer.get_document(doc_id2) is not None
    
    def test_document_metadata_persistence(self, indexer):
        """Test that metadata is persisted correctly."""
        metadata = {
            "author": "John Doe",
            "category": "Technology",
            "keywords": ["AI", "ML", "Neural Networks"],
            "published_date": "2024-01-01"
        }
        
        doc_id = indexer.index_document(
            url="https://example.com/article",
            chunks=["Chunk 1"],
            metadata=metadata
        )
        
        doc = indexer.get_document(doc_id)
        
        assert doc.metadata == metadata
        assert doc.metadata["author"] == "John Doe"
        assert "AI" in doc.metadata["keywords"]


class TestIndexerEmbeddings:
    """Tests for embedding generation and storage."""
    
    def test_embeddings_generated_for_chunks(self, indexer):
        """Test that embeddings are generated for all chunks."""
        chunks = [
            "The quick brown fox",
            "Jumps over the lazy dog",
            "In a very interesting way"
        ]
        
        doc_id = indexer.index_document(
            url="https://example.com",
            chunks=chunks
        )
        
        doc = indexer.get_document(doc_id)
        
        assert len(doc.embeddings) == len(chunks)
        assert all(isinstance(e, list) for e in doc.embeddings)
        assert all(len(e) > 0 for e in doc.embeddings)
    
    def test_embeddings_are_vectors(self, indexer):
        """Test that embeddings are numeric vectors."""
        chunks = ["Sample text for embedding"]
        
        doc_id = indexer.index_document(
            url="https://example.com",
            chunks=chunks
        )
        
        doc = indexer.get_document(doc_id)
        embeddings = doc.embeddings[0]
        
        assert all(isinstance(x, (int, float)) for x in embeddings)
        assert len(embeddings) > 0
    
    def test_similar_texts_similar_embeddings(self, indexer, vector_store):
        """Test that similar texts produce similar embeddings."""
        # Index two documents with similar content
        doc_id1 = indexer.index_document(
            url="https://example.com/1",
            chunks=["Machine learning is a powerful AI technique"]
        )
        
        doc_id2 = indexer.index_document(
            url="https://example.com/2",
            chunks=["Machine learning is an important artificial intelligence method"]
        )
        
        doc1 = indexer.get_document(doc_id1)
        doc2 = indexer.get_document(doc_id2)
        
        # Get embeddings
        embedding1 = doc1.embeddings[0]
        embedding2 = doc2.embeddings[0]
        
        # Calculate L2 distance (lower = more similar)
        distance = sum((a - b) ** 2 for a, b in zip(embedding1, embedding2)) ** 0.5
        
        # Should be relatively small for similar texts
        assert distance < 5.0  # Empirically determined threshold


class TestIndexerStatistics:
    """Tests for statistics and monitoring."""
    
    def test_stats_accuracy(self, indexer):
        """Test that statistics are accurate."""
        # Index documents with known structure
        indexer.index_document(
            url="https://example.com/1",
            chunks=["Chunk 1a", "Chunk 1b", "Chunk 1c"]
        )
        indexer.index_document(
            url="https://example.com/2",
            chunks=["Chunk 2a"]
        )
        
        stats = indexer.get_stats()
        
        assert stats["total_documents"] == 2
        assert stats["total_chunks"] == 4
        assert stats["total_embeddings"] >= 2
    
    def test_stats_document_breakdown(self, indexer):
        """Test that stats include per-document breakdown."""
        doc_id1 = indexer.index_document(
            url="https://example.com/1",
            chunks=["A", "B"]
        )
        doc_id2 = indexer.index_document(
            url="https://example.com/2",
            chunks=["C", "D", "E"]
        )
        
        stats = indexer.get_stats()
        
        assert doc_id1 in stats["documents"]
        assert doc_id2 in stats["documents"]
        assert stats["documents"][doc_id1] == 2
        assert stats["documents"][doc_id2] == 3
    
    def test_stats_vector_store_integration(self, indexer):
        """Test that stats include vector store information."""
        indexer.index_document(
            url="https://example.com",
            chunks=["Chunk 1", "Chunk 2"]
        )
        
        stats = indexer.get_stats()
        
        assert "vector_store_stats" in stats
        assert "total_embeddings" in stats["vector_store_stats"]


class TestIndexerErrorHandling:
    """Tests for error handling and edge cases."""
    
    def test_handle_large_batch(self, indexer):
        """Test handling large batch of documents."""
        documents = [
            {
                "url": f"https://example.com/doc{i}",
                "chunks": [f"Chunk {i}-{j}" for j in range(3)],
                "title": f"Document {i}"
            }
            for i in range(10)
        ]
        
        doc_ids = indexer.index_batch(documents)
        
        assert len(doc_ids) == 10
        assert len(indexer.list_documents()) == 10
    
    def test_handle_mixed_batch_success_and_errors(self, indexer):
        """Test batch handling with mixed valid and invalid documents."""
        documents = [
            {
                "url": "https://example.com/1",
                "chunks": ["Valid chunk"]
            },
            {
                "url": "",  # Invalid: empty URL
                "chunks": ["Chunk"]
            },
            {
                "url": "https://example.com/3",
                "chunks": ["Another valid chunk"]
            }
        ]
        
        doc_ids = indexer.index_batch(documents)
        
        # Should skip invalid document
        assert len(doc_ids) == 2
    
    def test_handle_very_long_chunks(self, indexer):
        """Test handling very long text chunks."""
        long_text = "This is a sample text. " * 100  # ~2400 characters
        
        doc_id = indexer.index_document(
            url="https://example.com",
            chunks=[long_text]
        )
        
        assert doc_id is not None
        doc = indexer.get_document(doc_id)
        assert len(doc.chunks) == 1
    
    def test_handle_special_characters(self, indexer):
        """Test handling special characters in text."""
        chunks = [
            "Special chars: @#$%^&*()",
            "Unicode: 你好世界 🌍",
            "Quotes: \"test\" 'test' `test`"
        ]
        
        doc_id = indexer.index_document(
            url="https://example.com",
            chunks=chunks
        )
        
        assert doc_id is not None
        doc = indexer.get_document(doc_id)
        assert doc.chunks == chunks


class TestIndexerPerformance:
    """Performance and stress tests."""
    
    def test_indexing_performance(self, indexer):
        """Test indexing performance."""
        start_time = time.time()
        
        doc_id = indexer.index_document(
            url="https://example.com",
            chunks=[f"Chunk {i}" for i in range(10)]
        )
        
        elapsed = time.time() - start_time
        
        assert doc_id is not None
        # Should complete in reasonable time (< 5 seconds for 10 chunks)
        assert elapsed < 5.0
    
    def test_batch_indexing_performance(self, indexer):
        """Test batch indexing performance."""
        documents = [
            {
                "url": f"https://example.com/doc{i}",
                "chunks": [f"Chunk {i}-{j}" for j in range(5)],
                "title": f"Document {i}"
            }
            for i in range(5)
        ]
        
        start_time = time.time()
        doc_ids = indexer.index_batch(documents)
        elapsed = time.time() - start_time
        
        assert len(doc_ids) == 5
        # Should complete reasonably (< 10 seconds for 25 chunks total)
        assert elapsed < 10.0
    
    def test_many_documents_stress(self, indexer):
        """Stress test with many documents."""
        for i in range(10):
            indexer.index_document(
                url=f"https://example.com/stress-{i}",
                chunks=[f"Text chunk {j}" for j in range(3)]
            )
        
        stats = indexer.get_stats()
        assert stats["total_documents"] == 10
        assert stats["total_chunks"] == 30


class TestIndexerStateManagement:
    """Tests for state consistency and management."""
    
    def test_document_isolation(self, indexer):
        """Test that documents are properly isolated."""
        doc_id1 = indexer.index_document(
            url="https://example.com/1",
            chunks=["Doc1 Chunk1", "Doc1 Chunk2"]
        )
        
        doc_id2 = indexer.index_document(
            url="https://example.com/2",
            chunks=["Doc2 Chunk1"]
        )
        
        # Verify documents are separate
        doc1 = indexer.get_document(doc_id1)
        doc2 = indexer.get_document(doc_id2)
        
        assert doc1.url != doc2.url
        assert len(doc1.chunks) != len(doc2.chunks)
        assert len(doc1.embeddings) != len(doc2.embeddings)
    
    def test_sequential_operations_consistency(self, indexer):
        """Test consistency across sequential operations."""
        doc_id = indexer.index_document(
            url="https://example.com",
            chunks=["Chunk 1"]
        )
        
        # Get initial stats
        stats1 = indexer.get_stats()
        
        # Update document
        indexer.update_document(doc_id, ["Updated Chunk"])
        
        # Get stats after update
        stats2 = indexer.get_stats()
        
        # Documents and chunks count should remain same
        assert stats1["total_documents"] == stats2["total_documents"]
        assert stats1["total_chunks"] == stats2["total_chunks"]
    
    def test_mapping_consistency(self, indexer):
        """Test that chunk-to-doc mappings stay consistent."""
        doc_id = indexer.index_document(
            url="https://example.com",
            chunks=["Chunk1", "Chunk2", "Chunk3"]
        )
        
        # Count mappings for this doc
        mappings = [did for did in indexer.chunk_to_doc.values() if did == doc_id]
        assert len(mappings) == 3
        
        # Delete and verify mappings removed
        indexer.delete_document(doc_id)
        mappings_after = [did for did in indexer.chunk_to_doc.values() if did == doc_id]
        assert len(mappings_after) == 0
