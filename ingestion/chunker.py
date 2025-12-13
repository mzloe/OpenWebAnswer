"""
Text Chunker Module
===================
Splits text into chunks with configurable overlap for embedding.

This module provides flexible text chunking with support for token-based
and sentence-based strategies, including overlap for context preservation.
"""

import logging
import re
from typing import List, Optional

logger = logging.getLogger(__name__)

# Simple heuristic: average ~1.3 tokens per word (rough estimate for English)
TOKENS_PER_WORD_RATIO = 1.3


def chunk_text(
    text: str,
    mode: str = "token",
    chunk_size: int = 1000,
    overlap: int = 100
) -> List[str]:
    """
    Split text into chunks with optional overlap.
    
    Supports two chunking modes:
    - "token": Split by approximate token count (word-based heuristic)
    - "sentence": Split by sentence boundaries, ensuring chunks are readable
    
    Args:
        text: Text to chunk
        mode: Chunking mode ("token" or "sentence")
        chunk_size: Size of each chunk in tokens or sentences
        overlap: Number of tokens/sentences to overlap between chunks
        
    Returns:
        List of text chunks
        
    Raises:
        ValueError: If text is not a string or invalid mode
    """
    if not isinstance(text, str):
        error_msg = "Text must be a string"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    if not text.strip():
        logger.warning("Empty or whitespace-only text, returning empty list")
        return []
    
    if chunk_size <= 0:
        error_msg = "chunk_size must be positive"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    if overlap < 0:
        error_msg = "overlap cannot be negative"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    if overlap >= chunk_size:
        error_msg = "overlap must be less than chunk_size"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    mode = mode.lower().strip()
    
    try:
        if mode == "token":
            chunks = _chunk_by_tokens(text, chunk_size, overlap)
        elif mode == "sentence":
            chunks = _chunk_by_sentences(text, chunk_size, overlap)
        else:
            error_msg = f"Invalid mode: {mode}. Use 'token' or 'sentence'"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        logger.info(f"Chunked text into {len(chunks)} chunks (mode={mode}, size={chunk_size})")
        return chunks
    
    except Exception as e:
        error_msg = f"Error chunking text: {str(e)}"
        logger.error(error_msg)
        raise ValueError(error_msg) from e


def _chunk_by_tokens(text: str, chunk_size: int, overlap: int) -> List[str]:
    """
    Chunk text by approximate token count.
    
    Uses word count as a proxy for token count (1.3 tokens per word avg).
    Creates overlapping chunks to preserve context.
    """
    # Split into words
    words = text.split()
    
    if not words:
        return []
    
    # Convert token counts to word counts (rough estimate)
    words_per_chunk = max(1, int(chunk_size / TOKENS_PER_WORD_RATIO))
    words_overlap = max(0, int(overlap / TOKENS_PER_WORD_RATIO))
    
    chunks = []
    step = words_per_chunk - words_overlap
    
    if step <= 0:
        # If overlap >= chunk_size, just return whole text
        return [text]
    
    for i in range(0, len(words), step):
        chunk_words = words[i:i + words_per_chunk]
        if chunk_words:
            chunk_text = ' '.join(chunk_words)
            chunks.append(chunk_text)
        
        # Avoid creating final tiny chunk if it's too small
        if i + words_per_chunk >= len(words) and chunks:
            break
    
    return chunks


def _chunk_by_sentences(text: str, chunk_size: int, overlap: int) -> List[str]:
    """
    Chunk text by sentence boundaries.
    
    Splits on sentence delimiters (., !, ?) and groups sentences
    into chunks, preserving readability.
    """
    # Split into sentences (keeping delimiters)
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    # Filter out empty sentences and strip whitespace
    sentences = [s.strip() for s in sentences if s.strip()]
    
    if not sentences:
        return []
    
    chunks = []
    step = max(1, chunk_size - overlap)
    
    for i in range(0, len(sentences), step):
        chunk_sentences = sentences[i:i + chunk_size]
        if chunk_sentences:
            chunk_text = ' '.join(chunk_sentences)
            chunks.append(chunk_text)
        
        # Avoid creating final tiny chunk
        if i + chunk_size >= len(sentences) and chunks:
            break
    
    return chunks


def estimate_tokens(text: str) -> int:
    """
    Estimate token count for text.
    
    Uses heuristic: approximate 1.3 tokens per word for English text.
    More accurate estimations would require using tiktoken or similar.
    
    Args:
        text: Text to estimate tokens for
        
    Returns:
        Approximate token count
    """
    if not text:
        return 0
    
    word_count = len(text.split())
    return int(word_count * TOKENS_PER_WORD_RATIO)
