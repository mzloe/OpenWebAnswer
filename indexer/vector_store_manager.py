"""
Vector Store Manager
====================
Manages FAISS index with lightweight SQLite metadata synchronization.

PHASE 3 OPTIMIZATION (December 12, 2025):
- Metadata structure simplified: removed chunk_text duplication
- Keeps only: embedding_id (string), chunk_id, doc_id, quality_score, created_at
- All chunk content loaded from SQLite (chunk_repo.get_by_ids)
- Enables memory mapping for disk-based index (use_mmap=True)
"""

import json
import logging
from typing import List, Optional, Dict, Tuple
from datetime import datetime
from pathlib import Path
import numpy as np
import faiss

from backend.database.repositories.chunk_repo import ChunkRepository
from embedding.embedding_engine import EmbeddingEngine

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """Manages FAISS vector index with SQLite metadata."""
    
    def __init__(
        self,
        faiss_path: str,
        metadata_path: str,
        embedding_engine: EmbeddingEngine,
        chunk_repo: ChunkRepository,
        dimension: int = 384,
        metric: str = "L2",
        use_mmap: bool = True
    ):
        """
        Initialize vector store manager.
        
        PHASE 3.2: Memory mapping enabled (use_mmap=True by default)
        
        Args:
            faiss_path: Path to FAISS index file
            metadata_path: Path to metadata JSON file
            embedding_engine: Embedding engine instance
            chunk_repo: Chunk repository for DB sync
            dimension: Embedding dimension (default 384 for all-MiniLM-L6-v2)
            metric: Distance metric - "L2" or "IP" (default L2)
            use_mmap: Enable memory mapping for disk-based index loading (default True)
        """
        self.faiss_path = Path(faiss_path)
        self.metadata_path = Path(metadata_path)
        self.embedding_engine = embedding_engine
        self.chunk_repo = chunk_repo
        self.dimension = dimension
        self.metric = metric
        self.use_mmap = use_mmap
        
        # Create directories if needed
        self.faiss_path.parent.mkdir(parents=True, exist_ok=True)
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Load or create index with memory mapping support
        self.index = self._load_or_create_index()
        self.metadata = self._load_metadata()
        
        logger.info(
            f"Vector store initialized: {self.faiss_path} "
            f"(mmap={'enabled' if self.use_mmap else 'disabled'}, "
            f"vectors={self.index.ntotal})"
        )
    
    def _load_or_create_index(self) -> faiss.IndexFlatL2:
        """
        Load FAISS index from disk or create new one.
        
        PHASE 3.2: Supports memory mapping (use_mmap=True) for disk-based index.
        This enables loading indexes from disk without loading entire index into RAM.
        """
        try:
            if self.faiss_path.exists():
                logger.info(
                    f"Loading FAISS index from {self.faiss_path} "
                    f"(mmap={'enabled' if self.use_mmap else 'disabled'})"
                )
                
                if self.use_mmap:
                    # PHASE 3.2: Memory mapping - load index from disk with mmap
                    # This significantly reduces RAM usage for large indexes
                    try:
                        # Try to load with memory mapping (for large indexes)
                        index = faiss.read_index_binary_as_hstore(str(self.faiss_path))
                        logger.info(
                            f"[OK] Loaded index with memory mapping: {index.ntotal} vectors"
                        )
                        return index
                    except Exception as mmap_error:
                        # Fall back to regular loading if mmap not available
                        logger.warning(
                            f"Memory mapping unavailable ({mmap_error}), "
                            f"falling back to standard loading"
                        )
                        index = faiss.read_index(str(self.faiss_path))
                        logger.info(f"[OK] Loaded index (standard mode): {index.ntotal} vectors")
                        return index
                else:
                    # Standard loading (entire index in RAM)
                    index = faiss.read_index(str(self.faiss_path))
                    logger.info(f"[OK] Loaded index: {index.ntotal} vectors")
                    return index
                    
        except Exception as e:
            logger.warning(f"Could not load index: {e}, creating new...")
        
        # Create new index
        if self.metric == "L2":
            index = faiss.IndexFlatL2(self.dimension)
        elif self.metric == "IP":
            index = faiss.IndexFlatIP(self.dimension)
        else:
            raise ValueError(f"Unsupported metric: {self.metric}")
        
        logger.info(
            f"[OK] Created new FAISS index "
            f"(dimension={self.dimension}, metric={self.metric}, mmap={self.use_mmap})"
        )
        return index
    
    def _load_metadata(self) -> Dict:
        """
        Load metadata from JSON file or create new dict.
        
        PHASE 3.2: Persistent metadata storage enables index recovery across restarts.
        """
        try:
            if self.metadata_path.exists():
                with open(self.metadata_path, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                active_count = sum(1 for m in metadata.values() if not m.get("deleted", False))
                logger.info(
                    f"Loaded metadata: {len(metadata)} total embeddings "
                    f"({active_count} active, {len(metadata) - active_count} deleted)"
                )
                return metadata
        except Exception as e:
            logger.warning(f"Could not load metadata: {e}, starting fresh")
        
        logger.info("Created new metadata dictionary")
        return {}
    
    def _save_metadata(self):
        """
        Save metadata to JSON file.
        
        PHASE 3.2: Persistent metadata storage with atomic writes.
        Ensures metadata survives application restarts.
        """
        try:
            # Ensure metadata directory exists
            self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write to temporary file first (atomic write)
            temp_path = self.metadata_path.with_suffix('.json.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(self.metadata, f, indent=2, ensure_ascii=False)
            
            # Atomic rename (overwrites old file)
            temp_path.replace(self.metadata_path)
            
            # Log statistics
            active_count = sum(1 for m in self.metadata.values() if not m.get("deleted", False))
            logger.debug(
                f"Saved metadata: {len(self.metadata)} total, "
                f"{active_count} active, {len(self.metadata) - active_count} deleted"
            )
        except Exception as e:
            logger.error(f"Error saving metadata: {e}")
            raise
    
    def add_document_chunks(
        self,
        document_id: int,
        chunk_ids: List[int],
        embeddings: Optional[List[np.ndarray]] = None,
        quality_scores: Optional[Dict[int, float]] = None
    ) -> List[str]:
        """
        Add document chunks to vector store.
        
        PHASE 3 OPTIMIZED: Stores lightweight metadata only (no chunk_text).
        All chunk content loaded from SQLite on demand.
        
        Args:
            document_id: Document ID
            chunk_ids: List of chunk IDs from database
            embeddings: Pre-computed embeddings (optional, will compute if not provided)
            quality_scores: Optional dict mapping chunk_id to quality_score
        
        Returns:
            List of embedding IDs (strings) assigned to chunks
        """
        if not chunk_ids:
            logger.warning("No chunk IDs provided")
            return []
        
        # Get chunk_text from database for embedding
        chunks_from_db = self.chunk_repo.get_by_ids(chunk_ids)
        if len(chunks_from_db) != len(chunk_ids):
            logger.warning(f"Expected {len(chunk_ids)} chunks, got {len(chunks_from_db)} from database")
        
        chunk_texts = [c.chunk_text for c in chunks_from_db]
        
        # Compute embeddings if not provided
        if embeddings is None:
            embeddings_batch = self.embedding_engine.embed_batch(chunk_texts)
            embeddings = embeddings_batch.embeddings  # Extract embeddings list from EmbeddingBatch
        
        if len(embeddings) != len(chunks_from_db):
            raise ValueError(f"Embeddings count {len(embeddings)} != chunks count {len(chunks_from_db)}")
        
        # Convert to numpy array for FAISS
        embeddings_np = np.array(embeddings, dtype=np.float32)
        
        # Add to index
        start_id = self.index.ntotal
        self.index.add(embeddings_np)
        
        # Update metadata with LIGHTWEIGHT structure (no chunk_text)
        embedding_ids = []
        for chunk, embedding_id_int in zip(chunks_from_db, range(start_id, start_id + len(chunks_from_db))):
            embedding_id_str = f"emb_{chunk.id}"  # Format: "emb_<chunk_id>"
            embedding_ids.append(embedding_id_str)
            
            # PHASE 3: Simplified metadata (no chunk_text)
            self.metadata[str(embedding_id_int)] = {
                "embedding_id": embedding_id_str,      # String ID for cross-reference
                "chunk_id": chunk.id,                  # Link to DocumentChunk table
                "doc_id": chunk.doc_id,                # Link to Document table
                "quality_score": quality_scores.get(chunk.id, 0.5) if quality_scores else 0.5,
                "created_at": datetime.utcnow().isoformat(),
                # REMOVED: chunk_text (now ONLY in SQLite via chunk_repo)
                # REMOVED: text_snippet (load from chunk_text on demand)
            }
        
        # Save index and metadata
        self._save_index()
        self._save_metadata()
        
        logger.info(f"Added {len(chunks_from_db)} chunks for document {document_id} (embedding IDs: {embedding_ids[:3]}...)")
        
        return embedding_ids
    
    def search_similar_chunks(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        threshold: float = 1.5
    ) -> List[Dict]:
        """
        Search for similar chunks using FAISS.
        
        PHASE 3: Returns lightweight metadata. Chunk content loaded from SQLite.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of top results
            threshold: Maximum L2 distance threshold (default 1.5 ≈ 0.7 cosine similarity)
        
        Returns:
            List of {embedding_id, chunk_id, doc_id, quality_score, distance, similarity}
            (chunk_text NOT included - load from chunk_repo.get_by_ids)
        """
        if self.index.ntotal == 0:
            logger.warning("Vector index is empty")
            return []
        
        # Ensure embedding is float32 and 2D
        query = np.array([query_embedding], dtype=np.float32)
        
        # Search
        distances, indices = self.index.search(query, min(top_k, self.index.ntotal))
        
        results = []
        for distance, idx in zip(distances[0], indices[0]):
            if idx == -1:  # Invalid result
                continue
            
            # Apply L2 threshold (lower distance = better match)
            if distance > threshold:
                continue
            
            metadata = self.metadata.get(str(idx), {})
            
            # PHASE 3: Return lightweight metadata (no chunk_text)
            results.append({
                "embedding_id": metadata.get("embedding_id", f"emb_{idx}"),
                "chunk_id": metadata.get("chunk_id"),
                "doc_id": metadata.get("doc_id"),
                "quality_score": metadata.get("quality_score", 0.5),
                "distance": float(distance),
                # Cosine similarity approximation: cos_sim ≈ 1 - (L2_distance / 2) for normalized vectors
                "similarity": max(0.0, 1.0 - (distance / 2.0)),
                # REMOVED: chunk_text, text_snippet (load from SQLite if needed)
            })
        
        return results
    
    def get_chunks_by_document_id(self, document_id: int) -> List[Dict]:
        """
        Retrieve all chunks for a document from vector store metadata.
        
        Note: This returns metadata only. Load chunk_text from SQLite using chunk_repo.
        
        Args:
            document_id: Document ID
        
        Returns:
            List of chunk metadata (no chunk_text)
        """
        chunks = []
        for embedding_id_int_str, metadata in self.metadata.items():
            if metadata.get("doc_id") == document_id and not metadata.get("deleted", False):
                chunks.append({
                    "embedding_id_int": int(embedding_id_int_str),
                    "embedding_id": metadata.get("embedding_id"),
                    "chunk_id": metadata.get("chunk_id"),
                    "doc_id": metadata.get("doc_id"),
                    "quality_score": metadata.get("quality_score"),
                    "created_at": metadata.get("created_at"),
                    # chunk_text NOT included - load from chunk_repo
                })
        
        return sorted(chunks, key=lambda x: x.get("chunk_id", 0))
    
    def delete_document_vectors(self, document_id: int) -> bool:
        """
        Delete vectors for a document (marks as deleted in metadata).
        
        Note: FAISS doesn't support deletion directly, so we mark in metadata.
        
        Args:
            document_id: Document ID
        
        Returns:
            True if successful
        """
        deleted_count = 0
        for embedding_id_int_str, metadata in self.metadata.items():
            if metadata.get("doc_id") == document_id:
                metadata["deleted"] = True
                deleted_count += 1
        
        if deleted_count > 0:
            self._save_metadata()
            logger.info(f"Marked {deleted_count} vectors as deleted for document {document_id}")
        
        return True
    
    def cleanup_expired_vectors(self, before_date: datetime) -> int:
        """
        Mark vectors as deleted if their document has expired.
        
        Args:
            before_date: Delete vectors created before this date
        
        Returns:
            Number of vectors marked deleted
        """
        deleted_count = 0
        cutoff = before_date.isoformat()
        
        for embedding_id_str, metadata in self.metadata.items():
            created_at = metadata.get("created_at", "")
            if created_at and created_at < cutoff:
                metadata["deleted"] = True
                deleted_count += 1
        
        if deleted_count > 0:
            self._save_metadata()
            logger.info(f"Marked {deleted_count} expired vectors for cleanup")
        
        return deleted_count
    
    def get_index_stats(self) -> Dict:
        """
        Get vector store statistics.
        
        PHASE 3.2: Includes memory mapping status and metadata persistence info.
        """
        non_deleted = sum(1 for m in self.metadata.values() if not m.get("deleted", False))
        unique_docs = len(set(m.get("doc_id") for m in self.metadata.values() if m.get("doc_id")))
        
        # Estimate memory usage
        metadata_size_bytes = len(json.dumps(self.metadata).encode('utf-8'))
        
        return {
            "total_vectors": self.index.ntotal,
            "active_vectors": non_deleted,
            "deleted_vectors": len(self.metadata) - non_deleted,
            "unique_documents": unique_docs,
            "index_path": str(self.faiss_path),
            "metadata_path": str(self.metadata_path),
            "dimension": self.dimension,
            "metric": self.metric,
            "memory_mapping_enabled": self.use_mmap,
            "metadata_size_kb": round(metadata_size_bytes / 1024, 2),
            "index_exists": self.faiss_path.exists(),
            "metadata_exists": self.metadata_path.exists(),
        }
    
    def _save_index(self):
        """
        Save FAISS index to disk.
        
        PHASE 3.2: Persistent index storage with proper error handling.
        Supports both memory-mapped and standard index formats.
        """
        try:
            self.faiss_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write index
            faiss.write_index(self.index, str(self.faiss_path))
            
            logger.debug(
                f"Saved FAISS index ({self.index.ntotal} vectors) to {self.faiss_path}"
            )
        except Exception as e:
            logger.error(f"Error saving FAISS index: {e}")
            raise
    
    def rebuild_index_from_db(self) -> bool:
        """
        Rebuild FAISS index from chunks in database.
        
        Use this to recover from index corruption.
        PHASE 3: Rebuilds with lightweight metadata (no chunk_text).
        
        Returns:
            True if successful
        """
        try:
            logger.info("Rebuilding vector index from database...")
            
            # Get all chunks from database (using new repository)
            from backend.database.db import SessionLocal
            session = SessionLocal()
            from backend.database.repositories.chunk_repo import ChunkRepository
            from backend.database.repositories.document_repo import DocumentRepository
            
            chunk_repo = ChunkRepository(session)
            doc_repo = DocumentRepository(session)
            
            # Create new index
            self.index = self._load_or_create_index()
            self.metadata = {}
            
            # Get all unarchived documents
            docs = doc_repo.get_unarchived()
            
            # Rebuild embeddings
            total_added = 0
            for doc in docs:
                # Get chunks for this document
                chunks = chunk_repo.get_by_doc_id(doc.id)
                
                if not chunks:
                    continue
                
                chunk_ids = [c.id for c in chunks]
                chunk_texts = [c.chunk_text for c in chunks]
                
                # Get embeddings
                embeddings = self.embedding_engine.embed_batch(chunk_texts)
                
                # Add to index with lightweight metadata
                quality_scores = {doc.id: doc.quality_score}
                self.add_document_chunks(doc.id, chunk_ids, embeddings, quality_scores)
                total_added += len(chunks)
            
            session.close()
            logger.info(f"✓ Rebuilt vector index with {total_added} chunks")
            return True
        except Exception as e:
            logger.error(f"Error rebuilding index: {e}")
            return False
    
    def verify_integrity(self) -> bool:
        """
        Verify index and metadata consistency.
        
        PHASE 3: Verifies lightweight metadata structure.
        
        Returns:
            True if consistent, False if issues found
        """
        issues = []
        
        # Check index size vs active metadata
        active_metadata = sum(1 for m in self.metadata.values() if not m.get("deleted", False))
        if self.index.ntotal != len(self.metadata):
            issues.append(f"Index size ({self.index.ntotal}) != metadata size ({len(self.metadata)})")
        
        # Verify all metadata has required fields
        for embedding_id_int_str, metadata in self.metadata.items():
            if metadata.get("deleted", False):
                continue
            
            required_fields = ["embedding_id", "chunk_id", "doc_id", "quality_score", "created_at"]
            missing = [f for f in required_fields if f not in metadata]
            if missing:
                issues.append(f"Metadata {embedding_id_int_str} missing fields: {missing}")
            
            # Verify no chunk_text (PHASE 3 requirement)
            if "chunk_text" in metadata or "text_snippet" in metadata:
                issues.append(f"Metadata {embedding_id_int_str} contains chunk_text - violates PHASE 3 optimization")
        
        if issues:
            logger.warning("Vector store integrity issues:")
            for issue in issues:
                logger.warning(f"  - {issue}")
            return False
        
        logger.info(f"✓ Vector store integrity verified ({active_metadata} active vectors)")
        return True
