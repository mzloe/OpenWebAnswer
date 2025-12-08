"""
Search & Fetch Module
======================
Responsible for real-time web search and page fetching.

Components:
- search_engine.py: Integration with search APIs (Google, DuckDuckGo, Bing, Brave)
- fetcher.py: HTTP fetch with retries, timeouts, and rate limiting
- scraper.py: HTML parsing and text extraction
- models.py: Data models for search results and fetched pages

Example usage:
    from search_fetch import SearchEngine, HTTPFetcher, HTMLScraper
    
    # Search for results
    engine = SearchEngine()
    results = engine.search("Python web scraping", top_k=5)
    
    # Fetch pages
    fetcher = HTTPFetcher()
    page = fetcher.fetch_page(results[0].url)
    
    # Scrape content
    scraper = HTMLScraper()
    title, content = scraper.scrape_text(page.html)
"""

from .fetcher import HTTPFetcher
from .models import FetchError, FetchedPage, ScraperError, SearchError, SearchResult
from .scraper import HTMLScraper
from .search_engine import SearchEngine

__all__ = [
    "SearchEngine",
    "HTTPFetcher",
    "HTMLScraper",
    "SearchResult",
    "FetchedPage",
    "SearchError",
    "FetchError",
    "ScraperError",
]
