"""
Text Cleaner Module
===================
Normalizes and cleans text for processing.

This module provides text normalization and cleaning functionality,
removing noise and standardizing text for embedding and retrieval.
"""

import logging
import re
import unicodedata
from typing import Optional

logger = logging.getLogger(__name__)


def clean_text(
    text: str,
    remove_urls: bool = False,
    remove_emails: bool = False,
    remove_special_chars: bool = False,
    lowercase: bool = False
) -> str:
    """
    Clean and normalize text.
    
    Performs the following normalizations:
    - Remove extra whitespace and newlines
    - Normalize unicode characters
    - Optionally remove URLs, emails, special characters
    - Strip control characters
    
    Args:
        text: Text to clean
        remove_urls: Remove URLs from text (default: False)
        remove_emails: Remove email addresses (default: False)
        remove_special_chars: Remove special characters (default: False)
        lowercase: Convert to lowercase (default: False)
        
    Returns:
        Cleaned text string
        
    Raises:
        ValueError: If text is not a string
    """
    if not isinstance(text, str):
        error_msg = "Text must be a string"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    if not text:
        return ""
    
    try:
        logger.debug(f"Cleaning text ({len(text)} chars)")
        
        # Normalize unicode
        text = _normalize_unicode(text)
        
        # Remove control characters
        text = _remove_control_characters(text)
        
        # Remove URLs if requested
        if remove_urls:
            text = _remove_urls(text)
        
        # Remove emails if requested
        if remove_emails:
            text = _remove_emails(text)
        
        # Remove special characters if requested
        if remove_special_chars:
            text = _remove_special_chars(text)
        
        # Normalize whitespace
        text = _normalize_whitespace(text)
        
        # Lowercase if requested
        if lowercase:
            text = text.lower()
        
        logger.info(f"Cleaned text to {len(text)} chars")
        return text
    
    except Exception as e:
        error_msg = f"Error cleaning text: {str(e)}"
        logger.error(error_msg)
        raise ValueError(error_msg) from e


def _normalize_unicode(text: str) -> str:
    """
    Normalize unicode characters using NFKD decomposition.
    
    Converts accented characters to their base form and normalizes
    various unicode representations.
    """
    try:
        # Use NFKD normalization (compatibility decomposition)
        normalized = unicodedata.normalize('NFKD', text)
        # Remove combining marks (accents)
        cleaned = ''.join(
            c for c in normalized if unicodedata.category(c) != 'Mn'
        )
        return cleaned
    except Exception as e:
        logger.warning(f"Unicode normalization failed: {e}, returning original text")
        return text


def _remove_control_characters(text: str) -> str:
    """Remove control characters (except whitespace)."""
    # Remove ASCII control characters (0x00-0x1F and 0x7F) except common whitespace
    return ''.join(
        c for c in text
        if unicodedata.category(c)[0] != 'C' or c in '\t\n\r'
    )


def _remove_urls(text: str) -> str:
    """Remove URLs from text."""
    # Pattern to match http/https/ftp URLs
    url_pattern = r'https?://[^\s]+|ftp://[^\s]+'
    text = re.sub(url_pattern, ' ', text, flags=re.IGNORECASE)
    # Remove www. URLs
    text = re.sub(r'www\.[^\s]+', ' ', text, flags=re.IGNORECASE)
    return text


def _remove_emails(text: str) -> str:
    """Remove email addresses from text."""
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return re.sub(email_pattern, ' ', text)


def _remove_special_chars(text: str) -> str:
    """Remove special characters, keeping only alphanumeric and basic punctuation."""
    # Keep letters, numbers, spaces, common punctuation
    text = re.sub(r'[^\w\s.!?,;\-\'\"()]', ' ', text, flags=re.UNICODE)
    return text


def _normalize_whitespace(text: str) -> str:
    """
    Normalize whitespace and newlines.
    
    - Replaces multiple spaces with single space
    - Replaces multiple newlines with single newline
    - Removes leading/trailing whitespace from lines
    - Removes leading/trailing whitespace from text
    """
    # Replace tabs with spaces
    text = text.replace('\t', ' ')
    
    # Replace multiple spaces with single space
    text = re.sub(r' +', ' ', text)
    
    # Replace multiple newlines with double newline (paragraph break)
    text = re.sub(r'\n\n+', '\n\n', text)
    
    # Remove spaces at the end of lines
    text = '\n'.join(line.rstrip() for line in text.split('\n'))
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text
