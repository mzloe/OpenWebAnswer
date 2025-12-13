"""
Search engine integration module.

Integrates with multiple search engines (DuckDuckGo, Google, Bing, Brave)
to provide web search capabilities.

This module provides a SearchEngine class that abstracts away the details
of different search engine APIs and provides a unified interface.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Optional

from ddgs import DDGS

from .models import SearchError, SearchResult

logger = logging.getLogger(__name__)


class BaseSearchEngine(ABC):
    """Abstract base class for search engine implementations."""
    
    @abstractmethod
    def search(self, query: str, top_k: int = 10) -> List[SearchResult]:
        """
        Execute a web search query.
        
        Args:
            query: The search query string
            top_k: Maximum number of results to return
            
        Returns:
            List of SearchResult objects
            
        Raises:
            SearchError: If search fails
        """
        pass


class DuckDuckGoSearchEngine(BaseSearchEngine):
    """DuckDuckGo search engine implementation."""
    
    def __init__(self):
        """Initialize DuckDuckGo search engine."""
        self.engine_name = "duckduckgo"
        logger.info(f"Initialized {self.engine_name} search engine")
    
    def search(self, query: str, top_k: int = 10) -> List[SearchResult]:
        """
        Search using DuckDuckGo API directly (via ddgs package).
        
        Args:
            query: The search query string
            top_k: Maximum number of results to return (default: 10)
            
        Returns:
            List of SearchResult objects with rank, title, url, snippet, engine
            
        Raises:
            SearchError: If the search request fails
        """
        try:
            logger.debug(f"Searching DuckDuckGo for: {query}")
            results = []
            
            # Chinese domain patterns to exclude
            chinese_domains = [
                'baidu.com', 'zhihu.com', 'qq.com', 'sina.com.cn', 'sina.com',
                'weibo.com', 'douban.com', 'renren.com', 'tencent.com', 'aliyun.com',
                'sohu.com', 'netease.com', 'cnblogs.com', 'csdn.net', 'tmall.com',
                'taobao.com', 'jd.com', 'dazhong.com', 'weixin.qq.com'
            ]
            
            # Use ddgs for direct DuckDuckGo API access
            ddgs = DDGS()
            
            # Get results from DuckDuckGo
            search_results = list(ddgs.text(
                query, 
                max_results=top_k * 5,  # Get 5x to filter out bad sources
                tieba=False  # Exclude Baidu Tieba results
            ))
            
            logger.debug(f"DuckDuckGo returned {len(search_results)} raw results before filtering")
            
            # Filter and collect valid results
            for result in search_results:
                if len(results) >= top_k:
                    break
                    
                title = result.get("title", "")
                url = result.get("href", "")
                snippet = result.get("body", "")
                
                # Skip Chinese domains
                is_chinese = any(domain in url.lower() for domain in chinese_domains)
                if is_chinese:
                    logger.debug(f"Skipping Chinese domain: {url}")
                    continue
                
                # Count Chinese characters
                chinese_char_count = sum(1 for c in title + snippet 
                                        if ord(c) >= 0x4E00 and ord(c) <= 0x9FFF)
                if chinese_char_count > 5:
                    logger.debug(f"Skipping non-English content: {url} ({chinese_char_count} Chinese chars)")
                    continue
                
                # Ensure URL is valid
                if not url or not url.startswith(('http://', 'https://')):
                    logger.debug(f"Skipping invalid URL: {url}")
                    continue
                
                search_result = SearchResult(
                    title=title,
                    url=url,
                    snippet=snippet,
                    rank=len(results) + 1,
                    engine=self.engine_name
                )
                results.append(search_result)
                logger.debug(f"Added result #{len(results)}: {title[:60]}...")
            
            logger.info(f"Found {len(results)} valid results for query: {query}")
            return results
            
        except Exception as e:
            error_msg = f"DuckDuckGo search failed for query '{query}': {str(e)}"
            logger.error(error_msg)
            raise SearchError(error_msg) from e


class SearchEngine:
    """
    Unified search engine interface.
    
    Provides a simple API to search across multiple engines,
    with automatic fallback and aggregation capabilities.
    """
    
    def __init__(self, primary_engine: str = "duckduckgo"):
        """
        Initialize the search engine.
        
        Args:
            primary_engine: The primary search engine to use (default: "duckduckgo")
        """
        self.primary_engine = primary_engine
        self._engines = {
            "duckduckgo": DuckDuckGoSearchEngine(),
        }
        logger.info(f"SearchEngine initialized with primary: {primary_engine}")
    
    def search(self, query: str, top_k: int = 10) -> List[SearchResult]:
        """
        Execute a web search query using the primary engine.
        
        Args:
            query: The search query string
            top_k: Maximum number of results to return
            
        Returns:
            List of SearchResult objects ranked by relevance
            
        Raises:
            SearchError: If all search attempts fail
        """
        if not query or not isinstance(query, str):
            error_msg = "Query must be a non-empty string"
            logger.error(error_msg)
            raise SearchError(error_msg)
        
        engine = self._engines.get(self.primary_engine)
        if not engine:
            error_msg = f"Engine '{self.primary_engine}' not found"
            logger.error(error_msg)
            raise SearchError(error_msg)
        
        logger.debug(f"Executing search: {query} (top_k={top_k})")
        return engine.search(query, top_k)
    
    def search_multiple_engines(
        self, query: str, engines: Optional[List[str]] = None, top_k: int = 5
    ) -> List[SearchResult]:
        """
        Search across multiple engines and aggregate results.
        
        Args:
            query: The search query string
            engines: List of engine names to use (default: all available)
            top_k: Maximum results per engine
            
        Returns:
            Aggregated list of SearchResult objects
        """
        if engines is None:
            engines = list(self._engines.keys())
        
        all_results = []
        for engine_name in engines:
            if engine_name not in self._engines:
                logger.warning(f"Engine '{engine_name}' not available, skipping")
                continue
            
            try:
                engine = self._engines[engine_name]
                results = engine.search(query, top_k)
                all_results.extend(results)
                logger.debug(f"Got {len(results)} results from {engine_name}")
            except SearchError as e:
                logger.warning(f"Search failed on {engine_name}: {e}")
                continue
        
        # Sort by rank and deduplicate by URL
        seen_urls = set()
        unique_results = []
        for result in sorted(all_results, key=lambda r: r.rank):
            if result.url not in seen_urls:
                seen_urls.add(result.url)
                unique_results.append(result)
        
        return unique_results


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Demo: Search for a query
    engine = SearchEngine()
    
    query = input("Enter search query (default: 'Python web scraping'): ").strip()
    if not query:
        query = "Python web scraping"
    
    print(f"\nSearching for: {query}\n")
    
    try:
        results = engine.search(query, top_k=5)
        for result in results:
            print(f"{result.rank}. {result.title}")
            print(f"   URL: {result.url}")
            print(f"   Snippet: {result.snippet[:150]}...")
            print(f"   Engine: {result.engine}\n")
    except SearchError as e:
        print(f"Search failed: {e}")
