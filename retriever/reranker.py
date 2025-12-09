"""
Reranker Module
===============
Re-ranks search results using cross-encoder models.

Provides:
- Reranker: Cross-encoder based reranking for semantic relevance
- Optional reranking to improve result quality
- Supports multiple cross-encoder models
"""

import logging
from typing import List, Optional, Dict, Any
import time

logger = logging.getLogger(__name__)


class Reranker:
    """Re-ranks search results using cross-encoder models."""
    
    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-12-v2",
        device: str = "cpu"
    ):
        """
        Initialize reranker with cross-encoder model.
        
        Args:
            model_name: Cross-encoder model name from HuggingFace
            device: Device to use ("cpu" or "cuda")
            
        Raises:
            ValueError: If model_name is empty
            ImportError: If sentence-transformers not installed
        """
        if not model_name or not model_name.strip():
            raise ValueError("model_name cannot be empty")
        
        try:
            from sentence_transformers import CrossEncoder
        except ImportError:
            logger.error("sentence-transformers not installed")
            raise ImportError(
                "sentence-transformers required: pip install sentence-transformers"
            )
        
        self.model_name = model_name
        self.device = device
        
        try:
            logger.debug(f"Loading cross-encoder model: {model_name}")
            self.model = CrossEncoder(model_name, device=device)
            logger.info(f"Reranker initialized with {model_name} on {device}")
        except Exception as e:
            logger.error(f"Failed to load cross-encoder model {model_name}: {e}")
            raise
    
    def rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Re-rank documents by relevance to query using cross-encoder.
        
        Args:
            query: Query string
            documents: List of document dicts with 'snippet' or 'text' field
            top_k: If provided, return only top_k results
            
        Returns:
            Reranked documents sorted by relevance score (highest first)
            
        Raises:
            ValueError: If query or documents are invalid
        """
        if not query or not query.strip():
            logger.error("Rerank query is empty")
            raise ValueError("query cannot be empty")
        
        if not documents:
            logger.warning("Rerank called with empty documents list")
            return []
        
        if not isinstance(documents, list):
            logger.error(f"Documents must be list, got {type(documents)}")
            raise ValueError("documents must be a list")
        
        try:
            start_time = time.time()
            logger.debug(f"Reranking {len(documents)} documents for query: {query}")
            
            # Extract text snippets from documents
            snippets = []
            for doc in documents:
                text = doc.get("snippet") or doc.get("text") or doc.get("content", "")
                snippets.append(text)
            
            # Generate pairs: (query, snippet) for each document
            pairs = [[query, snippet] for snippet in snippets]
            
            # Score pairs using cross-encoder
            scores = self.model.predict(pairs)
            
            # Normalize scores to 0-1 range using sigmoid
            # Cross-encoder outputs logits, not probabilities
            import numpy as np
            normalized_scores = 1 / (1 + np.exp(-scores))  # Sigmoid normalization
            
            # Add scores to documents
            reranked = []
            for doc, score in zip(documents, normalized_scores):
                doc_copy = doc.copy()
                doc_copy["rerank_score"] = float(score)
                reranked.append(doc_copy)
            
            # Sort by score descending
            reranked_sorted = sorted(
                reranked,
                key=lambda x: x.get("rerank_score", 0),
                reverse=True
            )
            
            # Apply top_k if specified
            if top_k:
                reranked_sorted = reranked_sorted[:top_k]
            
            processing_time = time.time() - start_time
            logger.info(
                f"Reranked {len(documents)} docs in {processing_time:.3f}s, "
                f"returning {len(reranked_sorted)}"
            )
            
            return reranked_sorted
            
        except Exception as e:
            logger.error(f"Reranking failed: {e}")
            raise
    
    def score_pairs(
        self,
        query_document_pairs: List[tuple]
    ) -> List[float]:
        """
        Score pairs of (query, document) using cross-encoder.
        
        Args:
            query_document_pairs: List of (query, text) tuples
            
        Returns:
            List of scores (one per pair)
            
        Raises:
            ValueError: If pairs list is invalid
        """
        if not query_document_pairs:
            logger.warning("score_pairs called with empty list")
            return []
        
        if not isinstance(query_document_pairs, list):
            logger.error(f"Pairs must be list, got {type(query_document_pairs)}")
            raise ValueError("query_document_pairs must be a list")
        
        try:
            logger.debug(f"Scoring {len(query_document_pairs)} pairs")
            scores = self.model.predict(query_document_pairs)
            logger.debug(f"Generated {len(scores)} scores")
            return [float(s) for s in scores]
        except Exception as e:
            logger.error(f"Failed to score pairs: {e}")
            raise
