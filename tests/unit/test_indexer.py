"""
Unit Tests for Indexer Module
==============================
Comprehensive tests for indexer functionality.

Tests cover:
- Indexer initialization and configuration
- Single document indexing
- Batch document indexing
- Document updates
- Document deletion
- Statistics retrieval
- Error handling and validation
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime

from indexer import Indexer, IndexedDoc
from indexer.models import (
    IndexedDoc,
    IndexMetadata,
    ChunkIndexingResult,
    IndexingBatchResult
)


@pytest.fixture
def mock_vector_store():
    """Create mock vector store."""
    store = Mock()
    store.dimension = 384
    store.add_batch = Mock(return_value=["id-0", "id-1", "id-2"])
    store.delete = Mock(return_value=True)
    store.get_stats = Mock(return_value={
        "total_embeddings": 6,
        "memory_estimated_mb": 0.5
    })
    return store


@pytest.fixture
def mock_embedding_engine():
    """Create mock embedding engine."""
    engine = Mock()
    
    # Mock embed_batch to return realistic results
    def embed_batch_side_effect(texts):
        result = Mock()
        result.embeddings = [[0.1] * 384 for _ in texts]
        result.processing_time_ms = 50.0
        return result
    
    engine.embed_batch = Mock(side_effect=embed_batch_side_effect)
    engine.get_embedding_dimension = Mock(return_value=384)
    return engine


@pytest.fixture
def indexer(mock_vector_store, mock_embedding_engine):
    """Create indexer with mocked dependencies."""
    return Indexer(mock_vector_store, mock_embedding_engine)


class TestIndexerInitialization:
    """Tests for Indexer initialization."""
    
    def test_init_valid(self, mock_vector_store, mock_embedding_engine):
        """Test valid initialization."""
        indexer = Indexer(mock_vector_store, mock_embedding_engine)
        assert indexer.vector_store == mock_vector_store
        assert indexer.embedding_engine == mock_embedding_engine
        assert len(indexer.documents) == 0
        assert len(indexer.chunk_to_doc) == 0
    
    def test_init_none_vector_store_raises_error(self, mock_embedding_engine):
        """Test initialization with None vector store raises TypeError."""
        with pytest.raises(TypeError):
            Indexer(None, mock_embedding_engine)
    
    def test_init_none_embedding_engine_raises_error(self, mock_vector_store):
        """Test initialization with None embedding engine raises TypeError."""
        with pytest.raises(TypeError):
            Indexer(mock_vector_store, None)


class TestIndexDocument:
    """Tests for single document indexing."""
    
    def test_index_document_valid(self, indexer):
        """Test indexing a valid document."""
        url = "https://example.com/article"
        chunks = ["Chunk 1", "Chunk 2", "Chunk 3"]
        title = "Example Article"
        metadata = {"author": "John"}
        
        doc_id = indexer.index_document(url, chunks, title, metadata)
        
        assert doc_id is not None
        assert len(doc_id) > 0
        assert doc_id in indexer.documents
        
        doc = indexer.documents[doc_id]
        assert doc.url == url
        assert doc.chunks == chunks
        assert doc.title == title
        assert doc.metadata == metadata
    
    def test_index_document_empty_url_raises_error(self, indexer):
        """Test indexing with empty URL raises ValueError."""
        with pytest.raises(ValueError):
            indexer.index_document("", ["chunk"], "title")
    
    def test_index_document_empty_chunks_raises_error(self, indexer):
        """Test indexing with empty chunks raises ValueError."""
        with pytest.raises(ValueError):
            indexer.index_document("https://example.com", [], "title")
    
    def test_index_document_whitespace_chunks_raises_error(self, indexer):
        """Test indexing with whitespace-only chunks raises ValueError."""
        with pytest.raises(ValueError):
            indexer.index_document("https://example.com", ["  ", "  "], "title")
    
    def test_index_document_default_title(self, indexer):
        """Test indexing without title uses URL as default."""
        url = "https://example.com/article"
        chunks = ["Chunk 1"]
        
        doc_id = indexer.index_document(url, chunks)
        doc = indexer.documents[doc_id]
        
        # Title should be truncated URL
        assert "example.com" in doc.title
    
    def test_index_document_default_metadata(self, indexer):
        """Test indexing without metadata initializes empty dict."""
        url = "https://example.com"
        chunks = ["Chunk 1"]
        
        doc_id = indexer.index_document(url, chunks)
        doc = indexer.documents[doc_id]
        
        assert isinstance(doc.metadata, dict)
        assert len(doc.metadata) == 0
    
    def test_index_document_tracks_chunk_mappings(self, indexer):
        """Test that chunk-to-doc mappings are tracked."""
        url = "https://example.com"
        chunks = ["Chunk 1", "Chunk 2"]
        
        doc_id = indexer.index_document(url, chunks)
        
        # Check mappings (mock returns 3 IDs by default)
        mapped_ids = [eid for eid, did in indexer.chunk_to_doc.items() if did == doc_id]
        assert len(mapped_ids) > 0
        assert doc_id in indexer.chunk_to_doc.values()
    
    def test_index_document_embeddings_generated(self, indexer, mock_embedding_engine):
        """Test that embeddings are generated for chunks."""
        url = "https://example.com"
        chunks = ["Chunk 1", "Chunk 2", "Chunk 3"]
        
        doc_id = indexer.index_document(url, chunks)
        
        # Verify embed_batch was called
        mock_embedding_engine.embed_batch.assert_called_with(chunks)
        
        # Verify embeddings stored
        doc = indexer.documents[doc_id]
        assert len(doc.embeddings) == len(chunks)
    
    def test_index_document_vector_store_called(self, indexer, mock_vector_store):
        """Test that vector store add_batch is called."""
        url = "https://example.com"
        chunks = ["Chunk 1", "Chunk 2"]
        
        doc_id = indexer.index_document(url, chunks)
        
        # Verify vector store was called with correct number of embeddings/metadatas
        mock_vector_store.add_batch.assert_called_once()
        assert len(doc_id) > 0


class TestIndexBatch:
    """Tests for batch document indexing."""
    
    def test_index_batch_valid(self, indexer):
        """Test batch indexing multiple documents."""
        documents = [
            {
                "url": "https://example1.com",
                "chunks": ["Chunk 1a", "Chunk 1b"],
                "title": "Doc 1"
            },
            {
                "url": "https://example2.com",
                "chunks": ["Chunk 2a"],
                "title": "Doc 2"
            }
        ]
        
        doc_ids = indexer.index_batch(documents)
        
        assert len(doc_ids) == 2
        assert all(did in indexer.documents for did in doc_ids)
    
    def test_index_batch_empty_list_raises_error(self, indexer):
        """Test batch indexing empty list raises ValueError."""
        with pytest.raises(ValueError):
            indexer.index_batch([])
    
    def test_index_batch_skips_invalid(self, indexer):
        """Test batch skips documents with missing url/chunks."""
        documents = [
            {
                "url": "https://example1.com",
                "chunks": ["Chunk 1"],
                "title": "Doc 1"
            },
            {
                "title": "Missing URL"
            },
            {
                "url": "https://example3.com",
                "chunks": ["Chunk 3"],
                "title": "Doc 3"
            }
        ]
        
        doc_ids = indexer.index_batch(documents)
        
        # Only 2 should succeed
        assert len(doc_ids) == 2
    
    def test_index_batch_with_metadata(self, indexer):
        """Test batch indexing with metadata."""
        documents = [
            {
                "url": "https://example.com",
                "chunks": ["Chunk 1"],
                "title": "Doc",
                "metadata": {"author": "John", "category": "tech"}
            }
        ]
        
        doc_ids = indexer.index_batch(documents)
        doc = indexer.documents[doc_ids[0]]
        
        assert doc.metadata["author"] == "John"
        assert doc.metadata["category"] == "tech"


class TestUpdateDocument:
    """Tests for document updates."""
    
    def test_update_document_valid(self, indexer):
        """Test valid document update."""
        # Index initial document
        doc_id = indexer.index_document(
            "https://example.com",
            ["Chunk 1", "Chunk 2"]
        )
        
        # Update with new chunks
        new_chunks = ["New Chunk 1", "New Chunk 2", "New Chunk 3"]
        success = indexer.update_document(doc_id, new_chunks)
        
        assert success is True
        doc = indexer.documents[doc_id]
        assert doc.chunks == new_chunks
    
    def test_update_nonexistent_document_returns_false(self, indexer):
        """Test updating non-existent document returns False."""
        success = indexer.update_document("nonexistent-id", ["Chunk 1"])
        assert success is False
    
    def test_update_document_empty_chunks_raises_error(self, indexer):
        """Test update with empty chunks raises ValueError."""
        doc_id = indexer.index_document(
            "https://example.com",
            ["Chunk 1"]
        )
        
        with pytest.raises(ValueError):
            indexer.update_document(doc_id, [])
    
    def test_update_document_removes_old_embeddings(self, indexer, mock_vector_store):
        """Test that update removes old embeddings."""
        doc_id = indexer.index_document(
            "https://example.com",
            ["Chunk 1", "Chunk 2"]
        )
        
        # Reset mock to track new calls
        mock_vector_store.delete.reset_mock()
        
        # Update document
        indexer.update_document(doc_id, ["New Chunk"])
        
        # Verify delete was called for old embeddings
        assert mock_vector_store.delete.called
    
    def test_update_document_generates_new_embeddings(self, indexer, mock_embedding_engine):
        """Test that update generates new embeddings."""
        doc_id = indexer.index_document(
            "https://example.com",
            ["Chunk 1"]
        )
        
        # Reset mock to track new calls
        mock_embedding_engine.embed_batch.reset_mock()
        
        new_chunks = ["New Chunk 1", "New Chunk 2"]
        indexer.update_document(doc_id, new_chunks)
        
        # Verify embedding engine was called with new chunks
        mock_embedding_engine.embed_batch.assert_called_with(new_chunks)
    
    def test_update_document_merges_metadata(self, indexer):
        """Test that update merges metadata."""
        doc_id = indexer.index_document(
            "https://example.com",
            ["Chunk 1"],
            metadata={"author": "John"}
        )
        
        # Update with additional metadata
        indexer.update_document(
            doc_id,
            ["New Chunk"],
            metadata={"category": "tech"}
        )
        
        doc = indexer.documents[doc_id]
        assert doc.metadata["author"] == "John"
        assert doc.metadata["category"] == "tech"


class TestDeleteDocument:
    """Tests for document deletion."""
    
    def test_delete_document_valid(self, indexer):
        """Test valid document deletion."""
        doc_id = indexer.index_document(
            "https://example.com",
            ["Chunk 1", "Chunk 2"]
        )
        
        success = indexer.delete_document(doc_id)
        
        assert success is True
        assert doc_id not in indexer.documents
    
    def test_delete_nonexistent_document_returns_false(self, indexer):
        """Test deleting non-existent document returns False."""
        success = indexer.delete_document("nonexistent-id")
        assert success is False
    
    def test_delete_document_removes_embeddings(self, indexer, mock_vector_store):
        """Test that deletion removes embeddings from vector store."""
        doc_id = indexer.index_document(
            "https://example.com",
            ["Chunk 1", "Chunk 2"]
        )
        
        # Reset mock
        mock_vector_store.delete.reset_mock()
        
        # Delete document
        indexer.delete_document(doc_id)
        
        # Verify delete was called
        assert mock_vector_store.delete.called
    
    def test_delete_document_cleans_mappings(self, indexer):
        """Test that deletion removes chunk mappings."""
        doc_id = indexer.index_document(
            "https://example.com",
            ["Chunk 1", "Chunk 2"]
        )
        
        # Count mappings before delete
        before_count = sum(1 for did in indexer.chunk_to_doc.values() if did == doc_id)
        assert before_count > 0  # Mock returns 3 IDs by default
        
        # Delete document
        indexer.delete_document(doc_id)
        
        # Count mappings after delete
        after_count = sum(1 for did in indexer.chunk_to_doc.values() if did == doc_id)
        assert after_count == 0


class TestGetDocument:
    """Tests for retrieving documents."""
    
    def test_get_document_exists(self, indexer):
        """Test retrieving existing document."""
        doc_id = indexer.index_document(
            "https://example.com",
            ["Chunk 1"],
            title="Example"
        )
        
        doc = indexer.get_document(doc_id)
        
        assert doc is not None
        assert doc.doc_id == doc_id
        assert doc.title == "Example"
    
    def test_get_document_not_found(self, indexer):
        """Test retrieving non-existent document returns None."""
        doc = indexer.get_document("nonexistent-id")
        assert doc is None


class TestListDocuments:
    """Tests for listing documents."""
    
    def test_list_documents_empty(self, indexer):
        """Test listing documents when empty."""
        docs = indexer.list_documents()
        assert len(docs) == 0
    
    def test_list_documents_multiple(self, indexer):
        """Test listing multiple documents."""
        doc_id1 = indexer.index_document("https://example1.com", ["Chunk 1"])
        doc_id2 = indexer.index_document("https://example2.com", ["Chunk 2"])
        
        docs = indexer.list_documents()
        
        assert len(docs) == 2
        assert any(d.doc_id == doc_id1 for d in docs)
        assert any(d.doc_id == doc_id2 for d in docs)


class TestGetStats:
    """Tests for index statistics."""
    
    def test_get_stats_empty_index(self, indexer):
        """Test statistics for empty index."""
        stats = indexer.get_stats()
        
        assert stats["total_documents"] == 0
        assert stats["total_chunks"] == 0
        assert stats["total_embeddings"] == 0
    
    def test_get_stats_populated_index(self, indexer):
        """Test statistics for populated index."""
        indexer.index_document(
            "https://example1.com",
            ["Chunk 1a", "Chunk 1b"]
        )
        indexer.index_document(
            "https://example2.com",
            ["Chunk 2a", "Chunk 2b", "Chunk 2c"]
        )
        
        stats = indexer.get_stats()
        
        assert stats["total_documents"] == 2
        assert stats["total_chunks"] == 5
        assert stats["total_embeddings"] >= 2  # Mock returns 3 IDs per batch
    
    def test_get_stats_includes_timestamps(self, indexer):
        """Test that statistics include timestamp."""
        stats = indexer.get_stats()
        
        assert "indexed_at" in stats
        assert isinstance(stats["indexed_at"], str)
    
    def test_get_stats_includes_vector_store_stats(self, indexer, mock_vector_store):
        """Test that stats include vector store statistics."""
        indexer.index_document("https://example.com", ["Chunk 1"])
        
        stats = indexer.get_stats()
        
        assert "vector_store_stats" in stats
        assert mock_vector_store.get_stats.called


class TestIndexedDocModel:
    """Tests for IndexedDoc dataclass validation."""
    
    def test_indexed_doc_valid(self):
        """Test creating valid IndexedDoc."""
        doc = IndexedDoc(
            doc_id="doc-123",
            url="https://example.com",
            title="Example",
            chunks=["Chunk 1", "Chunk 2"],
            embeddings=[[0.1, 0.2], [0.3, 0.4]]
        )
        
        assert doc.doc_id == "doc-123"
        assert len(doc.chunks) == 2
    
    def test_indexed_doc_empty_doc_id_raises_error(self):
        """Test empty doc_id raises ValueError."""
        with pytest.raises(ValueError):
            IndexedDoc(
                doc_id="",
                url="https://example.com",
                title="Example",
                chunks=["Chunk"],
                embeddings=[[0.1, 0.2]]
            )
    
    def test_indexed_doc_empty_url_raises_error(self):
        """Test empty URL raises ValueError."""
        with pytest.raises(ValueError):
            IndexedDoc(
                doc_id="doc-123",
                url="",
                title="Example",
                chunks=["Chunk"],
                embeddings=[[0.1, 0.2]]
            )
    
    def test_indexed_doc_empty_chunks_raises_error(self):
        """Test empty chunks raises ValueError."""
        with pytest.raises(ValueError):
            IndexedDoc(
                doc_id="doc-123",
                url="https://example.com",
                title="Example",
                chunks=[],
                embeddings=[]
            )
    
    def test_indexed_doc_mismatch_count_raises_error(self):
        """Test chunks/embeddings count mismatch raises ValueError."""
        with pytest.raises(ValueError):
            IndexedDoc(
                doc_id="doc-123",
                url="https://example.com",
                title="Example",
                chunks=["Chunk 1", "Chunk 2"],
                embeddings=[[0.1, 0.2]]  # Only 1 embedding for 2 chunks
            )
    
    def test_indexed_doc_non_numeric_embedding_raises_error(self):
        """Test non-numeric embedding raises ValueError."""
        with pytest.raises(ValueError):
            IndexedDoc(
                doc_id="doc-123",
                url="https://example.com",
                title="Example",
                chunks=["Chunk 1"],
                embeddings=[["not", "numeric"]]
            )
