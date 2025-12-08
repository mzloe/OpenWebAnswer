"""
Ingestion Module
================
Responsible for parsing, chunking, and cleaning content for indexing.

Components:
- parser.py: Parse HTML, Markdown, plain text
- chunker.py: Split text into chunks with overlap
- cleaner.py: Text normalization and cleaning
- models.py: Data models for documents and chunks

Example usage:
    from ingestion import parse_document, clean_text, chunk_text
    
    # Parse document
    result = parse_document(html_content, content_type="html")
    title = result['title']
    body = result['body_text']
    
    # Clean text
    cleaned = clean_text(body, remove_urls=True)
    
    # Chunk for embedding
    chunks = chunk_text(cleaned, mode="token", chunk_size=512, overlap=50)
"""

from .parser import parse_document
from .cleaner import clean_text
from .chunker import chunk_text, estimate_tokens
from .models import Document, Chunk, ParsedContent, CleanedContent, ChunkBatch

__all__ = [
    "parse_document",
    "clean_text",
    "chunk_text",
    "estimate_tokens",
    "Document",
    "Chunk",
    "ParsedContent",
    "CleanedContent",
    "ChunkBatch",
]
