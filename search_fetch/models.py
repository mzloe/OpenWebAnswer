"""
Search & Fetch Data Models
===========================
Dataclasses and models for search results and fetched pages.

TODO:
- [ ] Define SearchResult dataclass
- [ ] Define FetchedPage dataclass
- [ ] Define SearchError exception types
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class SearchResult:
    """Represents a single search result."""
    
    title: str
    """Title of the search result"""
    
    url: str
    """URL of the search result"""
    
    snippet: str
    """Short snippet/summary of the result"""
    
    rank: int = 0
    """Rank in search results (0-based)"""
    
    # TODO: Add more fields as needed


@dataclass
class FetchedPage:
    """Represents a fetched and scraped page."""
    
    url: str
    """Source URL"""
    
    title: str
    """Page title"""
    
    content: str
    """Main content text"""
    
    html: str
    """Original HTML (optional)"""
    
    fetch_time: datetime
    """When the page was fetched"""
    
    status_code: int = 200
    """HTTP status code"""
    
    metadata: dict = None
    """Additional metadata (author, date, etc.)"""
    
    # TODO: Add more fields as needed


# TODO: Define custom exception classes
class SearchError(Exception):
    """Base exception for search module."""
    pass


class FetchError(Exception):
    """Exception for fetch failures."""
    pass
