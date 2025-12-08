"""
Content Parser Module
====================
Parses different content formats (HTML, Markdown, plain text).

This module provides parsing capabilities for multiple content types,
extracting readable text and metadata from each format.
"""

import logging
import re
from typing import Dict, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def parse_document(
    content: str,
    content_type: str = "html",
    source_url: Optional[str] = None
) -> Dict[str, any]:
    """
    Parse document content and extract text and metadata.
    
    Args:
        content: Raw content string to parse
        content_type: Type of content ("html", "markdown", or "text")
        source_url: Optional source URL for metadata
        
    Returns:
        Dictionary with keys:
        - title: Extracted title (if found)
        - body_text: Main content text
        - metadata: Dict with author, date, source_url, content_type, etc.
        
    Raises:
        ValueError: If content_type is unsupported or content is empty
    """
    if not content or not isinstance(content, str):
        logger.error("Content must be a non-empty string")
        raise ValueError("Content must be a non-empty string")
    
    content_type = content_type.lower().strip()
    
    if content_type == "html":
        return _parse_html(content, source_url)
    elif content_type == "markdown":
        return _parse_markdown(content, source_url)
    elif content_type == "text":
        return _parse_text(content, source_url)
    else:
        error_msg = f"Unsupported content_type: {content_type}. Use 'html', 'markdown', or 'text'"
        logger.error(error_msg)
        raise ValueError(error_msg)


def _parse_html(content: str, source_url: Optional[str] = None) -> Dict[str, any]:
    """Parse HTML content."""
    try:
        logger.debug("Parsing HTML content")
        soup = BeautifulSoup(content, 'html.parser')
        
        # Extract title
        title = ""
        title_tag = soup.find('title')
        if title_tag:
            title = title_tag.get_text().strip()
        
        if not title:
            h1 = soup.find('h1')
            if h1:
                title = h1.get_text().strip()
        
        # Remove unwanted elements
        for tag in soup.find_all(['script', 'style', 'nav', 'footer', 'noscript', 'svg']):
            tag.decompose()
        
        # Extract main content
        body_text = ""
        main = soup.find('main') or soup.find('article')
        if main:
            body_text = main.get_text(separator='\n', strip=True)
        else:
            body_text = soup.body.get_text(separator='\n', strip=True) if soup.body else soup.get_text(separator='\n', strip=True)
        
        # Extract metadata
        metadata = _extract_html_metadata(soup, source_url)
        
        logger.info(f"Parsed HTML: title={len(title)} chars, body={len(body_text)} chars")
        
        return {
            "title": title,
            "body_text": body_text,
            "metadata": metadata
        }
    except Exception as e:
        error_msg = f"Failed to parse HTML: {str(e)}"
        logger.error(error_msg)
        raise ValueError(error_msg) from e


def _parse_markdown(content: str, source_url: Optional[str] = None) -> Dict[str, any]:
    """Parse Markdown content."""
    try:
        logger.debug("Parsing Markdown content")
        
        lines = content.split('\n')
        title = ""
        body_lines = []
        title_found = False
        
        # Extract title from first H1 header
        for i, line in enumerate(lines):
            if line.startswith('# '):
                title = line[2:].strip()
                body_lines = lines[i+1:]
                title_found = True
                break
        
        # If no H1 found, use first non-empty line as title and rest as body
        if not title_found:
            for i, line in enumerate(lines):
                if line.strip():
                    title = line.strip()[:100]
                    body_lines = lines[i+1:]
                    break
        
        # Join remaining lines as body
        body_text = '\n'.join(body_lines).strip()
        
        # Extract metadata
        metadata = {
            "source_url": source_url,
            "content_type": "markdown"
        }
        
        logger.info(f"Parsed Markdown: title={len(title)} chars, body={len(body_text)} chars")
        
        return {
            "title": title,
            "body_text": body_text,
            "metadata": metadata
        }
    except Exception as e:
        error_msg = f"Failed to parse Markdown: {str(e)}"
        logger.error(error_msg)
        raise ValueError(error_msg) from e


def _parse_text(content: str, source_url: Optional[str] = None) -> Dict[str, any]:
    """Parse plain text content."""
    try:
        logger.debug("Parsing plain text content")
        
        lines = content.split('\n')
        
        # If there's a line break, use first line as title
        if len(lines) > 1:
            title = lines[0].strip()[:100] if lines[0].strip() else "Untitled"
            body_text = '\n'.join(lines[1:]).strip()
        else:
            # If no line breaks, extract first sentence as title, rest as body
            # Use sentence delimiters to find title
            sentences = re.split(r'(?<=[.!?])\s+', content)
            if len(sentences) > 1:
                title = sentences[0][:100] if sentences[0] else "Untitled"
                body_text = ' '.join(sentences[1:]).strip()
            else:
                # No sentence delimiters, just use first 100 chars as title
                title = content[:100] if content else "Untitled"
                body_text = content[100:].strip() if len(content) > 100 else ""
        
        metadata = {
            "source_url": source_url,
            "content_type": "text"
        }
        
        logger.info(f"Parsed text: title={len(title)} chars, body={len(body_text)} chars")
        
        return {
            "title": title,
            "body_text": body_text,
            "metadata": metadata
        }
    except Exception as e:
        error_msg = f"Failed to parse text: {str(e)}"
        logger.error(error_msg)
        raise ValueError(error_msg) from e


def _extract_html_metadata(soup: BeautifulSoup, source_url: Optional[str] = None) -> Dict[str, str]:
    """Extract metadata from HTML head tags."""
    metadata = {
        "source_url": source_url,
        "content_type": "html"
    }
    
    try:
        # Extract meta tags
        for meta in soup.find_all('meta'):
            name = meta.get('name', '').lower()
            prop = meta.get('property', '').lower()
            content = meta.get('content', '')
            
            if name == 'description':
                metadata['description'] = content
            elif name == 'author':
                metadata['author'] = content
            elif name == 'keywords':
                metadata['keywords'] = content
            elif prop == 'article:published_time':
                metadata['published_date'] = content
            elif prop == 'og:title':
                metadata['og_title'] = content
        
        logger.debug(f"Extracted metadata: {list(metadata.keys())}")
        return metadata
    except Exception as e:
        logger.warning(f"Failed to extract metadata: {e}")
        return metadata
        # TODO: Implement
        raise NotImplementedError
    
    def extract_text(self, content: str) -> str:
        """Extract plain text from formatted content."""
        # TODO: Implement
        raise NotImplementedError
