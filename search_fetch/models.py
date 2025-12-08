"""
Search & Fetch Data Models
===========================
Dataclasses and models for search results and fetched pages.
"""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class SearchResult:
    """
    Represents a single search result from a web search.
    
    Attributes:
        title: Title of the search result
        url: URL of the search result
        snippet: Short snippet/summary of the result
        rank: Rank in search results (0-based index)
        engine: Search engine that returned this result
    """
    
    title: str
    url: str
    snippet: str
    rank: int = 0
    engine: str = "unknown"


@dataclass
class FetchedPage:
    """
    Represents a fetched and scraped web page.
    
    Attributes:
        url: Source URL
        title: Page title
        content: Main content text (cleaned)
        html: Original HTML content
        fetch_time: Timestamp when page was fetched
        status_code: HTTP status code
        metadata: Additional metadata (author, date, etc.)
    """
    
    url: str
    title: str
    content: str
    html: str
    fetch_time: datetime = field(default_factory=datetime.now)
    status_code: int = 200
    metadata: dict = field(default_factory=dict)


# Custom exception classes
class SearchError(Exception):
    """Base exception for search module."""
    pass


class FetchError(Exception):
    """Exception raised when fetching a page fails."""
    pass


class ScraperError(Exception):
    """Exception raised when scraping content fails."""
    pass
    """Exception for fetch failures."""
    pass
