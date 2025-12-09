"""
Retriever Module
================
Retrieves relevant documents from the vector store using semantic similarity.

Provides:
- Retriever: Main class for document retrieval
- Similarity search using embeddings
- Optional cross-encoder reranking
- Metadata filtering and result formatting
"""

import logging
import time
from typing import List, Optional, Dict, Any

from retriever.models import RetrievalResult, RetrievalMetadata
from retriever.reranker import Reranker

logger = logging.getLogger(__name__)


class Retriever:
    """Retrieves relevant documents from vector store using semantic similarity."""
    
    def __init__(
        self,
        indexer,
        vector_store,
        embedding_engine,
        reranker: Optional[Reranker] = None
    ):
        """
        Initialize retriever.
        
        Args:
            indexer: Indexer instance for accessing indexed documents
            vector_store: VectorStore instance for similarity search
            embedding_engine: EmbeddingEngine for query embedding
            reranker: Optional Reranker for cross-encoder reranking
            
        Raises:
            ValueError: If any required component is None
        """
        if indexer is None:
            logger.error("indexer cannot be None")
            raise ValueError("indexer cannot be None")
        
        if vector_store is None:
            logger.error("vector_store cannot be None")
            raise ValueError("vector_store cannot be None")
        
        if embedding_engine is None:
            logger.error("embedding_engine cannot be None")
            raise ValueError("embedding_engine cannot be None")
        
        self.indexer = indexer
        self.vector_store = vector_store
        self.embedding_engine = embedding_engine
        self.reranker = reranker
        
        logger.info("Retriever initialized successfully")
    
    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        rerank: bool = False,
        metadata_filters: Optional[Dict[str, Any]] = None
    ) -> List[RetrievalResult]:
        """
        Retrieve top-k documents similar to query.
        
        Args:
            query: Query string
            top_k: Number of results to return
            rerank: Whether to apply cross-encoder reranking
            metadata_filters: Optional filters on metadata (not yet implemented)
            
        Returns:
            List of RetrievalResult objects sorted by relevance
            
        Raises:
            ValueError: If query is empty or top_k invalid
        """
        if not query or not query.strip():
            logger.error("Query is empty")
            raise ValueError("query cannot be empty")
        
        if top_k < 1:
            logger.error(f"top_k must be >= 1, got {top_k}")
            raise ValueError("top_k must be >= 1")
        
        if not isinstance(query, str):
            logger.error(f"query must be string, got {type(query)}")
            raise ValueError("query must be a string")
        
        try:
            start_time = time.time()
            logger.debug(f"Retrieving top {top_k} documents for query: {query}")
            
            # Generate embedding for query
            logger.debug("Generating query embedding")
            embedding_result = self.embedding_engine.embed(query)
            
            if not embedding_result or not embedding_result.embedding:
                logger.error("Failed to generate query embedding")
                raise RuntimeError("Failed to generate query embedding")
            
            query_embedding = embedding_result.embedding
            
            # Search vector store
            logger.debug(f"Searching vector store with query embedding")
            search_results = self.vector_store.search(query_embedding, top_k=top_k*2)
            
            if not search_results:
                logger.warning(f"No results found for query: {query}")
                return []
            
            logger.debug(f"Found {len(search_results)} initial results")
            
            # Convert search results to RetrievalResults
            retrieval_results = []
            for result in search_results:
                try:
                    # Get document from indexer
                    doc_id = result.metadata.get("doc_id") or result.metadata.get("document_id")
                    chunk_index = result.metadata.get("chunk_index", 0)
                    
                    if not doc_id:
                        logger.warning("Search result missing document_id")
                        continue
                    
                    indexed_doc = self.indexer.get_document(doc_id)
                    if not indexed_doc:
                        logger.warning(f"Document {doc_id} not found in indexer")
                        continue
                    
                    # Extract snippet from chunk
                    if chunk_index >= len(indexed_doc.chunks):
                        logger.warning(
                            f"Chunk index {chunk_index} out of range for doc {doc_id}"
                        )
                        continue
                    
                    snippet = indexed_doc.chunks[chunk_index]
                    
                    # Calculate relevance score (convert distance to score)
                    # Distance: lower is better, Score: higher is better
                    score = 1.0 / (1.0 + result.distance)
                    
                    retrieval_result = RetrievalResult(
                        document_id=doc_id,
                        url=indexed_doc.url,
                        title=indexed_doc.title,
                        snippet=snippet,
                        score=score,
                        chunk_index=chunk_index,
                        metadata=indexed_doc.metadata
                    )
                    retrieval_results.append(retrieval_result)
                    
                except Exception as e:
                    logger.error(f"Error processing search result: {e}")
                    continue
            
            # Apply reranking if requested
            if rerank and self.reranker:
                logger.debug("Applying cross-encoder reranking")
                retrieval_results = self._apply_reranking(query, retrieval_results)
            
            # Return top_k results
            final_results = retrieval_results[:top_k]
            
            processing_time = time.time() - start_time
            logger.info(
                f"Retrieved {len(final_results)} documents in {processing_time:.3f}s"
            )
            
            return final_results
            
        except Exception as e:
            logger.error(f"Retrieval failed for query '{query}': {e}")
            raise
    
    def retrieve_by_url(self, url: str) -> Optional[RetrievalResult]:
        """
        Retrieve document by URL.
        
        Args:
            url: Document URL
            
        Returns:
            RetrievalResult for first chunk, or None if not found
            
        Raises:
            ValueError: If URL is empty
        """
        if not url or not url.strip():
            logger.error("URL is empty")
            raise ValueError("url cannot be empty")
        
        try:
            logger.debug(f"Retrieving document by URL: {url}")
            
            # List all documents and find by URL
            all_docs = self.indexer.list_documents()
            
            for doc in all_docs:
                if doc.url == url:
                    logger.debug(f"Found document at URL: {url}")
                    
                    # Return first chunk as RetrievalResult
                    score = 1.0  # Perfect match
                    
                    result = RetrievalResult(
                        document_id=doc.doc_id,
                        url=doc.url,
                        title=doc.title,
                        snippet=doc.chunks[0] if doc.chunks else "",
                        score=score,
                        chunk_index=0,
                        metadata=doc.metadata
                    )
                    logger.info(f"Retrieved document by URL: {url}")
                    return result
            
            logger.warning(f"Document not found at URL: {url}")
            return None
            
        except Exception as e:
            logger.error(f"Failed to retrieve by URL '{url}': {e}")
            raise
    
    def retrieve_batch(
        self,
        queries: List[str],
        top_k: int = 5,
        rerank: bool = False
    ) -> Dict[str, List[RetrievalResult]]:
        """
        Retrieve results for multiple queries.
        
        Args:
            queries: List of query strings
            top_k: Number of results per query
            rerank: Whether to apply reranking
            
        Returns:
            Dict mapping query → list of RetrievalResults
            
        Raises:
            ValueError: If queries list is empty
        """
        if not queries:
            logger.error("Queries list is empty")
            raise ValueError("queries list cannot be empty")
        
        if not isinstance(queries, list):
            logger.error(f"queries must be list, got {type(queries)}")
            raise ValueError("queries must be a list")
        
        try:
            start_time = time.time()
            logger.debug(f"Batch retrieving for {len(queries)} queries")
            
            results = {}
            failed = 0
            
            for query in queries:
                try:
                    results[query] = self.retrieve(query, top_k, rerank)
                except Exception as e:
                    logger.warning(f"Failed to retrieve for query '{query}': {e}")
                    results[query] = []
                    failed += 1
            
            processing_time = time.time() - start_time
            logger.info(
                f"Batch retrieval completed: {len(queries)-failed}/{len(queries)} "
                f"successful in {processing_time:.3f}s"
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Batch retrieval failed: {e}")
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about retriever and underlying components.
        
        Returns:
            Dictionary with stats about indexed documents, vector store, etc.
        """
        try:
            logger.debug("Generating retriever stats")
            
            indexer_stats = self.indexer.get_stats()
            vector_store_stats = self.vector_store.get_stats() if hasattr(
                self.vector_store, "get_stats"
            ) else {}
            
            stats = {
                "total_documents": indexer_stats.get("total_documents", 0),
                "total_chunks": indexer_stats.get("total_chunks", 0),
                "total_embeddings": indexer_stats.get("total_embeddings", 0),
                "has_reranker": self.reranker is not None,
                "vector_store": vector_store_stats
            }
            
            logger.info(f"Retriever stats: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Failed to generate stats: {e}")
            raise
    
    def _apply_reranking(
        self,
        query: str,
        results: List[RetrievalResult]
    ) -> List[RetrievalResult]:
        """
        Apply cross-encoder reranking to results.
        
        Args:
            query: Original query
            results: List of RetrievalResults to rerank
            
        Returns:
            Reranked results sorted by rerank score
        """
        if not self.reranker:
            logger.warning("Reranker not available")
            return results
        
        try:
            logger.debug(f"Reranking {len(results)} results")
            
            # Convert results to dict format for reranker
            docs = [
                {
                    "document_id": r.document_id,
                    "url": r.url,
                    "title": r.title,
                    "snippet": r.snippet,
                    "score": r.score,
                    "chunk_index": r.chunk_index,
                    "metadata": r.metadata
                }
                for r in results
            ]
            
            # Rerank
            reranked_docs = self.reranker.rerank(query, docs)
            
            # Convert back to RetrievalResults
            reranked_results = [
                RetrievalResult(
                    document_id=doc["document_id"],
                    url=doc["url"],
                    title=doc["title"],
                    snippet=doc["snippet"],
                    score=doc.get("rerank_score", doc["score"]),
                    chunk_index=doc["chunk_index"],
                    metadata=doc["metadata"]
                )
                for doc in reranked_docs
            ]
            
            logger.debug(f"Reranking completed for {len(reranked_results)} results")
            return reranked_results
            
        except Exception as e:
            logger.error(f"Reranking failed: {e}")
            # Return original results on reranking failure
            return results


# Demo script
if __name__ == "__main__":
    import sys
    from indexer import Indexer
    from indexer.vector_stores.faiss_store import FAISSVectorStore
    from embedding.embedding_engine import EmbeddingEngine
    
    try:
        # Initialize components
        print("\n" + "="*60)
        print("RETRIEVER DEMO")
        print("="*60)
        
        print("\n[Step 1] Initializing components...")
        embedding_engine = EmbeddingEngine()
        vector_store = FAISSVectorStore(dimension=384)
        indexer = Indexer(vector_store, embedding_engine)
        reranker = Reranker()
        retriever = Retriever(indexer, vector_store, embedding_engine, reranker)
        print("✅ All components initialized")
        
        # Index sample documents
        print("\n[Step 2] Indexing sample documents...")
        docs = [
            {
                "url": "https://example.com/python",
                "chunks": [
                    "Python is a high-level programming language",
                    "Python supports multiple programming paradigms",
                    "Python has a large standard library"
                ],
                "title": "Python Guide"
            },
            {
                "url": "https://example.com/javascript",
                "chunks": [
                    "JavaScript is a versatile language for web development",
                    "JavaScript runs in web browsers and Node.js",
                    "JavaScript supports asynchronous programming"
                ],
                "title": "JavaScript Guide"
            },
            {
                "url": "https://example.com/rust",
                "chunks": [
                    "Rust is a systems programming language",
                    "Rust guarantees memory safety without garbage collection",
                    "Rust has excellent performance characteristics"
                ],
                "title": "Rust Guide"
            }
        ]
        
        doc_ids = indexer.index_batch(docs)
        print(f"✅ Indexed {len(doc_ids)} documents")
        
        # Interactive retrieval
        print("\n[Step 3] Interactive retrieval...")
        print("\nEnter queries (empty to skip):")
        
        sample_queries = [
            "What is Python?",
            "Web development languages",
            "Memory safety in programming",
            "q"  # Quit
        ]
        
        for sample_query in sample_queries:
            if sample_query.lower() == "q":
                break
            
            query = sample_query.strip()
            if not query:
                continue
            
            print(f"\n--- Query: '{query}' ---")
            
            # Retrieve without reranking
            results = retriever.retrieve(query, top_k=3, rerank=False)
            print(f"\n📄 Retrieved {len(results)} results:")
            for i, result in enumerate(results, 1):
                print(f"\n{i}. {result.title} ({result.url})")
                print(f"   Score: {result.score:.3f}")
                print(f"   Snippet: {result.snippet[:80]}...")
            
            # Retrieve with reranking
            results_reranked = retriever.retrieve(query, top_k=3, rerank=True)
            print(f"\n📄 With Reranking:")
            for i, result in enumerate(results_reranked, 1):
                print(f"{i}. {result.title} (Score: {result.score:.3f})")
        
        # Show stats
        print("\n[Step 4] Retriever statistics...")
        stats = retriever.get_stats()
        print(f"\n📊 Stats:")
        print(f"  Documents: {stats['total_documents']}")
        print(f"  Chunks: {stats['total_chunks']}")
        print(f"  Has Reranker: {stats['has_reranker']}")
        
        print("\n" + "="*60)
        print("✅ Demo completed successfully!")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
