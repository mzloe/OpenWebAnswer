"""
HTTP Fetcher Module
===================
Handles page fetching with retries, timeouts, and rate limiting.

This module provides robust HTTP fetching with automatic retry logic,
rate limiting per domain, and proper error handling.
"""

import logging
import time
from typing import Dict, Optional
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .models import FetchError, FetchedPage

logger = logging.getLogger(__name__)


class HTTPFetcher:
    """
    HTTP fetcher with retry logic and rate limiting.
    
    Features:
    - Automatic retries with exponential backoff
    - Per-domain rate limiting to avoid overwhelming servers
    - Configurable timeout and user-agent
    - Proper handling of HTTP errors and redirects
    """
    
    def __init__(
        self,
        timeout: int = 10,
        max_retries: int = 3,
        backoff_factor: float = 0.5,
        rate_limit_delay: float = 1.0
    ):
        """
        Initialize HTTP fetcher.
        
        Args:
            timeout: Request timeout in seconds (default: 10)
            max_retries: Maximum number of retries (default: 3)
            backoff_factor: Exponential backoff factor (default: 0.5)
            rate_limit_delay: Minimum delay between requests to same domain (default: 1.0 sec)
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.rate_limit_delay = rate_limit_delay
        
        # Track last request time per domain for rate limiting
        self._domain_last_request: Dict[str, float] = {}
        
        # Setup session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "HEAD"],
            backoff_factor=backoff_factor
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Default user-agent and headers to look like browser
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        })
        
        logger.info(f"HTTPFetcher initialized (timeout={timeout}s, retries={max_retries})")
    
    def _get_domain(self, url: str) -> str:
        """Extract domain from URL for rate limiting."""
        parsed = urlparse(url)
        return parsed.netloc
    
    def _apply_rate_limit(self, domain: str) -> None:
        """Apply rate limiting delay for a domain."""
        now = time.time()
        last_request = self._domain_last_request.get(domain, 0)
        
        if last_request > 0:
            elapsed = now - last_request
            if elapsed < self.rate_limit_delay:
                delay = self.rate_limit_delay - elapsed
                logger.debug(f"Rate limiting {domain}: sleeping {delay:.2f}s")
                time.sleep(delay)
        
        self._domain_last_request[domain] = time.time()
    
    def fetch_page(self, url: str) -> FetchedPage:
        """
        Fetch a single page from URL with retries and rate limiting.
        
        Args:
            url: URL to fetch
            
        Returns:
            FetchedPage object with content, metadata, and status
            
        Raises:
            FetchError: If fetch fails after retries or invalid URL
        """
        if not url or not isinstance(url, str):
            error_msg = "URL must be a non-empty string"
            logger.error(error_msg)
            raise FetchError(error_msg)
        
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        
        domain = self._get_domain(url)
        
        try:
            # Apply rate limiting
            self._apply_rate_limit(domain)
            
            logger.debug(f"Fetching: {url}")
            response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            response.raise_for_status()
            
            # Extract title from response or URL
            title = response.url.split('/')[-1] or domain
            
            page = FetchedPage(
                url=response.url,
                title=title,
                content="",  # Will be populated by scraper
                html=response.text,
                fetch_time=__import__('datetime').datetime.now(),
                status_code=response.status_code,
                metadata={
                    "content_type": response.headers.get("content-type"),
                    "content_length": len(response.content),
                }
            )
            
            logger.info(f"Successfully fetched: {url} ({response.status_code})")
            return page
            
        except requests.exceptions.Timeout:
            error_msg = f"Timeout fetching {url} (timeout={self.timeout}s)"
            logger.error(error_msg)
            raise FetchError(error_msg)
        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP error {e.response.status_code} for {url}: {e}"
            logger.error(error_msg)
            raise FetchError(error_msg)
        except requests.exceptions.ConnectionError as e:
            error_msg = f"Connection error for {url}: {e}"
            logger.error(error_msg)
            raise FetchError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error fetching {url}: {str(e)}"
            logger.error(error_msg)
            raise FetchError(error_msg) from e
    
    def fetch_batch(self, urls: list) -> Dict[str, FetchedPage]:
        """
        Fetch multiple URLs sequentially with rate limiting.
        
        Args:
            urls: List of URLs to fetch
            
        Returns:
            Dictionary mapping URLs to FetchedPage objects
        """
        results = {}
        errors = {}
        
        for url in urls:
            try:
                page = self.fetch_page(url)
                results[url] = page
            except FetchError as e:
                errors[url] = str(e)
                logger.warning(f"Failed to fetch {url}: {e}")
        
        if errors:
            logger.warning(f"Failed to fetch {len(errors)}/{len(urls)} URLs")
        
        return results


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Demo: Fetch a page
    fetcher = HTTPFetcher()
    
    url = input("Enter URL to fetch (default: 'https://www.python.org'): ").strip()
    if not url:
        url = "https://www.python.org"
    
    print(f"\nFetching: {url}\n")
    
    try:
        page = fetcher.fetch_page(url)
        print(f"Status: {page.status_code}")
        print(f"Title: {page.title}")
        print(f"URL: {page.url}")
        print(f"Content length: {len(page.html)} characters")
        print(f"Metadata: {page.metadata}")
        print(f"First 300 chars of HTML:\n{page.html[:300]}...\n")
    except FetchError as e:
        print(f"Fetch failed: {e}")
