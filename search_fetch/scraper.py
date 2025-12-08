"""
HTML Scraper Module
===================
Extracts text content from HTML pages with boilerplate removal.

This module provides robust HTML parsing and content extraction,
removing boilerplate and focusing on main content text.
"""

import logging
import re
from typing import Optional, Tuple

from bs4 import BeautifulSoup

from .models import ScraperError

logger = logging.getLogger(__name__)


class HTMLScraper:
    """
    Extracts readable text content from HTML pages.
    
    Features:
    - Removes boilerplate (navigation, ads, scripts, styles)
    - Extracts main content text
    - Preserves paragraph structure
    - Handles common HTML formats
    """
    
    def __init__(self):
        """Initialize HTML scraper."""
        # Tags to remove completely
        self.remove_tags = {
            "script", "style", "meta", "noscript", "svg",
            "nav", "footer", "header", "aside", "ads",
            "advertisement", "related", "widget", "sidebar"
        }
        
        # Tags considered part of main content
        self.content_tags = {
            "article", "main", "section", "p", "div",
            "h1", "h2", "h3", "h4", "h5", "h6",
            "li", "dd", "dt", "blockquote", "pre"
        }
        
        logger.info("HTMLScraper initialized")
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text.
        
        Args:
            text: Raw text with potential whitespace issues
            
        Returns:
            Cleaned text with normalized whitespace
        """
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep punctuation
        text = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F]', '', text)
        return text.strip()
    
    def scrape_text(self, html: str) -> Tuple[str, str]:
        """
        Extract readable text from HTML.
        
        Args:
            html: HTML content as string
            
        Returns:
            Tuple of (title, content) both as strings
            
        Raises:
            ScraperError: If HTML parsing fails
        """
        if not html or not isinstance(html, str):
            error_msg = "HTML must be a non-empty string"
            logger.error(error_msg)
            raise ScraperError(error_msg)
        
        try:
            logger.debug("Parsing HTML")
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract title
            title = ""
            title_tag = soup.find('title')
            if title_tag:
                title = self._clean_text(title_tag.get_text())
            
            if not title:
                h1 = soup.find('h1')
                if h1:
                    title = self._clean_text(h1.get_text())
            
            # Remove unwanted tags
            for tag in soup.find_all(self.remove_tags):
                tag.decompose()
            
            # Try to find main content container
            content_container = None
            for selector in ['article', 'main', '[role="main"]']:
                if selector.startswith('['):
                    # Attribute selector
                    container = soup.find(attrs={"role": "main"})
                else:
                    container = soup.find(selector)
                
                if container:
                    content_container = container
                    break
            
            # If no main container found, use body
            if not content_container:
                content_container = soup.find('body') or soup
            
            # Extract text from content container
            paragraphs = []
            for tag in content_container.find_all(self.content_tags):
                text = tag.get_text(strip=True)
                if text and len(text) > 10:  # Skip very short text
                    paragraphs.append(self._clean_text(text))
            
            content = '\n\n'.join(paragraphs)
            
            # Ensure we have some content
            if not content:
                # Fallback to all text
                content = self._clean_text(content_container.get_text())
            
            logger.info(f"Scraped {len(content)} chars from HTML")
            return title, content
            
        except Exception as e:
            error_msg = f"Failed to scrape HTML: {str(e)}"
            logger.error(error_msg)
            raise ScraperError(error_msg) from e
    
    def extract_metadata(self, html: str) -> dict:
        """
        Extract metadata from HTML head.
        
        Args:
            html: HTML content as string
            
        Returns:
            Dictionary with metadata fields (title, description, author, date, etc.)
        """
        metadata = {}
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract basic title
            title_tag = soup.find('title')
            if title_tag:
                metadata['title'] = self._clean_text(title_tag.get_text())
            
            # Extract meta tags
            for meta in soup.find_all('meta'):
                name = meta.get('name', '').lower()
                prop = meta.get('property', '').lower()
                content = meta.get('content', '')
                
                if name == 'description' or prop == 'og:description':
                    metadata['description'] = content
                elif name == 'author':
                    metadata['author'] = content
                elif name == 'keywords':
                    metadata['keywords'] = content
                elif prop == 'og:title':
                    metadata['og_title'] = content
                elif prop == 'og:image':
                    metadata['og_image'] = content
                elif prop == 'article:published_time':
                    metadata['published_date'] = content
            
            logger.debug(f"Extracted metadata: {list(metadata.keys())}")
            return metadata
            
        except Exception as e:
            logger.warning(f"Failed to extract metadata: {e}")
            return {}


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Demo: Scrape a sample HTML
    scraper = HTMLScraper()
    
    sample_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Sample Article</title>
        <meta name="description" content="A sample article for testing">
        <meta name="author" content="John Doe">
    </head>
    <body>
        <nav>Navigation</nav>
        <article>
            <h1>Main Article Title</h1>
            <p>This is the first paragraph of the article with some content.</p>
            <p>This is the second paragraph with more information.</p>
            <p>And here's a third paragraph to complete the content.</p>
        </article>
        <footer>Footer content</footer>
    </body>
    </html>
    """
    
    print("Demo: Scraping sample HTML\n")
    
    try:
        title, content = scraper.scrape_text(sample_html)
        print(f"Title: {title}")
        print(f"Content:\n{content[:200]}...\n")
        
        metadata = scraper.extract_metadata(sample_html)
        print(f"Metadata: {metadata}")
    except ScraperError as e:
        print(f"Scraping failed: {e}")
