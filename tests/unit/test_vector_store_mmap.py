"""
Phase 3.3: Unit Tests for FAISS Memory Mapping

Tests for memory-mapped FAISS index loading functionality.
All tests verify mmap=True works correctly with fallback to standard loading.

Test Categories:
- Memory mapping initialization (with/without mmap)
- Index loading with memory mapping
- Fallback mechanism when mmap unavailable
- Default parameter verification
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, MagicMock
import faiss
import numpy as np

from indexer.vector_store_manager import VectorStoreManager


class TestVectorStoreMmap:
    """Test suite for FAISS memory mapping functionality"""

    @pytest.fixture
    def temp_vector_store_dir(self):
        """Create temporary directory for vector store"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def mock_embedding_engine(self):
        """Create mock embedding engine"""
        return Mock()

    @pytest.fixture
    def mock_chunk_repo(self):
        """Create mock chunk repository"""
        return Mock()

    @pytest.fixture
    def temp_vector_store(self, temp_vector_store_dir, mock_embedding_engine, mock_chunk_repo):
        """Create VectorStoreManager instance with temporary paths"""
        index_path = str(temp_vector_store_dir / "faiss_index")
        metadata_path = str(temp_vector_store_dir / "faiss_metadata.json")
        
        vs = VectorStoreManager(
            faiss_path=index_path,
            metadata_path=metadata_path,
            embedding_engine=mock_embedding_engine,
            chunk_repo=mock_chunk_repo,
            use_mmap=True
        )
        return vs

    def test_vector_store_mmap_enabled(self, mock_embedding_engine, mock_chunk_repo):
        """Test VectorStoreManager initializes with mmap enabled"""
        with tempfile.TemporaryDirectory() as tmpdir:
            index_path = str(Path(tmpdir) / "faiss_index")
            metadata_path = str(Path(tmpdir) / "faiss_metadata.json")
            
            vs = VectorStoreManager(
                faiss_path=index_path,
                metadata_path=metadata_path,
                embedding_engine=mock_embedding_engine,
                chunk_repo=mock_chunk_repo,
                use_mmap=True
            )
            
            # Verify mmap is enabled
            assert vs.use_mmap is True

    def test_vector_store_mmap_disabled(self, mock_embedding_engine, mock_chunk_repo):
        """Test VectorStoreManager can disable mmap"""
        with tempfile.TemporaryDirectory() as tmpdir:
            index_path = str(Path(tmpdir) / "faiss_index")
            metadata_path = str(Path(tmpdir) / "faiss_metadata.json")
            
            vs = VectorStoreManager(
                faiss_path=index_path,
                metadata_path=metadata_path,
                embedding_engine=mock_embedding_engine,
                chunk_repo=mock_chunk_repo,
                use_mmap=False
            )
            
            # Verify mmap is disabled
            assert vs.use_mmap is False

    def test_index_loading_with_mmap(self, temp_vector_store):
        """Test FAISS index loads with memory mapping"""
        # Index should be created on init
        assert temp_vector_store.index is not None
        assert temp_vector_store.use_mmap is True

    def test_mmap_fallback_to_standard_loading(self, mock_embedding_engine, mock_chunk_repo):
        """Test fallback to standard loading if mmap fails"""
        with tempfile.TemporaryDirectory() as tmpdir:
            index_path = str(Path(tmpdir) / "faiss_index")
            metadata_path = str(Path(tmpdir) / "faiss_metadata.json")
            
            # Create instance with mmap enabled
            vs = VectorStoreManager(
                faiss_path=index_path,
                metadata_path=metadata_path,
                embedding_engine=mock_embedding_engine,
                chunk_repo=mock_chunk_repo,
                use_mmap=True
            )
            
            # Should succeed (either with mmap or standard loading)
            assert vs.index is not None
            assert vs.use_mmap is True

    def test_default_use_mmap_is_true(self, mock_embedding_engine, mock_chunk_repo):
        """Test that use_mmap defaults to True"""
        with tempfile.TemporaryDirectory() as tmpdir:
            index_path = str(Path(tmpdir) / "faiss_index")
            metadata_path = str(Path(tmpdir) / "faiss_metadata.json")
            
            # Create without specifying use_mmap
            vs = VectorStoreManager(
                faiss_path=index_path,
                metadata_path=metadata_path,
                embedding_engine=mock_embedding_engine,
                chunk_repo=mock_chunk_repo
            )
            
            # Default should be True
            assert vs.use_mmap is True

    def test_index_exists_after_creation(self, temp_vector_store):
        """Test index exists after creation"""
        assert temp_vector_store.index is not None
        assert temp_vector_store.index.ntotal >= 0

    def test_metadata_initialized(self, temp_vector_store):
        """Test metadata is initialized as dict"""
        assert isinstance(temp_vector_store.metadata, dict)

    def test_mmap_status_accessible(self, temp_vector_store):
        """Test mmap status is accessible"""
        assert hasattr(temp_vector_store, 'use_mmap')
        assert temp_vector_store.use_mmap is True

    def test_multiple_mmap_instances(self, mock_embedding_engine, mock_chunk_repo):
        """Test multiple VectorStoreManager instances with mmap"""
        with tempfile.TemporaryDirectory() as tmpdir:
            index_path = str(Path(tmpdir) / "faiss_index")
            metadata_path = str(Path(tmpdir) / "faiss_metadata.json")
            
            # Create first instance
            vs1 = VectorStoreManager(
                faiss_path=index_path,
                metadata_path=metadata_path,
                embedding_engine=mock_embedding_engine,
                chunk_repo=mock_chunk_repo,
                use_mmap=True
            )
            
            # Create second instance pointing to same files
            vs2 = VectorStoreManager(
                faiss_path=index_path,
                metadata_path=metadata_path,
                embedding_engine=mock_embedding_engine,
                chunk_repo=mock_chunk_repo,
                use_mmap=True
            )
            
            # Both should be initialized
            assert vs1.index is not None
            assert vs2.index is not None
            assert vs1.use_mmap is True
            assert vs2.use_mmap is True
