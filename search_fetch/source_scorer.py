"""
Source Quality Scorer Module

Evaluates the credibility and quality of search results based on:
- Domain authority (trusted sources, blacklisted domains)
- Content quality (length, structure, keyword density)
- Freshness (when content was last updated)

Quality scores range from 0.0 (lowest) to 1.0 (highest).
Default filtering threshold: 0.3
"""

import re
import logging
from datetime import datetime, timedelta
from typing import Tuple, Optional, Dict, List
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class SourceScorer:
    """
    Scores source credibility and content quality.
    
    Scoring Breakdown:
    - Domain Authority (0.0-0.4): Based on domain reputation
    - Content Quality (0.0-0.3): Based on length, structure, relevance
    - Freshness (0.0-0.3): Based on content age
    
    Total normalized to 0.0-1.0 scale
    """
    
    # High-authority domains (whitelist)
    TRUSTED_DOMAINS = {
        'wikipedia.org': 0.4,
        'python.org': 0.4,
        'nodejs.org': 0.4,
        'official-python-docs': 0.4,
        'github.com': 0.3,  # Official repos higher than random repos
        'stackoverflow.com': 0.3,
        'docs.python.org': 0.4,
        'developer.mozilla.org': 0.4,
        'docs.microsoft.com': 0.4,
        'aws.amazon.com': 0.4,
        'cloud.google.com': 0.4,
        'kubernetes.io': 0.4,
        'docker.com': 0.4,
        'npm.org': 0.3,
        'npmjs.com': 0.3,
        'pypi.org': 0.3,
        'crates.io': 0.3,
        'rubygems.org': 0.3,
        'medium.com': 0.15,  # Blogs can be unreliable
        'dev.to': 0.15,
        'hashnode.com': 0.15,
    }
    
    # Low-quality or unreliable domains (blacklist with penalties)
    BLACKLIST_DOMAINS = {
        'linkedin.com': -0.3,
        'twitter.com': -0.2,
        'facebook.com': -0.3,
        'instagram.com': -0.5,
        'tiktok.com': -0.5,
        'youtube.com': -0.2,  # Video platforms less useful for text search
        'quora.com': -0.1,  # Unreliable info
        'reddit.com': -0.1,  # User-generated, variable quality
        'pinterest.com': -0.5,
        'tumblr.com': -0.3,
        'wix.com': -0.2,  # Generic website builders
        'squarespace.com': -0.2,
        'wordpress.com': -0.1,  # Some good blogs, some bad
        'blogspot.com': -0.2,
        'pastebin.com': -0.3,  # Code snippets without context
        'gist.github.com': 0.0,  # Gists are neutral (code-only)
    }
    
    # Keywords that indicate high-quality content
    QUALITY_KEYWORDS = {
        'tutorial': 0.1,
        'guide': 0.1,
        'documentation': 0.15,
        'reference': 0.1,
        'api': 0.1,
        'official': 0.2,
        'example': 0.05,
        'implementation': 0.05,
        'best practices': 0.15,
        'standards': 0.1,
        'specification': 0.1,
    }
    
    def __init__(self):
        """Initialize the scorer with domain configurations."""
        self.logger = logging.getLogger(__name__)
        self.logger.debug("SourceScorer initialized with %d trusted and %d blacklist domains",
                         len(self.TRUSTED_DOMAINS), len(self.BLACKLIST_DOMAINS))
    
    def score_source(self, url: str, content: str, title: Optional[str] = None) -> Tuple[float, str]:
        """
        Score a source based on multiple criteria.
        
        Args:
            url: Source URL
            content: Source content text
            title: Source title (optional)
            
        Returns:
            Tuple of (score, reason_string)
            - score: float 0.0-1.0
            - reason: Human-readable explanation of score
        """
        try:
            # Validate inputs
            if not url or not isinstance(url, str):
                return 0.0, "Invalid URL"
            if not content or not isinstance(content, str):
                return 0.0, "No content provided"
            
            # Extract domain
            domain = self._get_domain_from_url(url)
            if not domain:
                return 0.2, "Could not parse domain from URL"
            
            # Calculate component scores
            domain_score = self._score_domain(domain)
            content_score = self._score_content(content, title or "")
            freshness_score = self._score_freshness(content)
            
            # Normalize to 0.0-1.0 scale (max possible: 0.4 + 0.3 + 0.3 = 1.0)
            total_score = min(1.0, max(0.0, domain_score + content_score + freshness_score))
            
            # Generate explanation
            reason = self._generate_reason(domain, total_score, domain_score, content_score, freshness_score)
            
            self.logger.debug(
                "Scored %s: %.2f (domain=%.2f, content=%.2f, freshness=%.2f)",
                domain, total_score, domain_score, content_score, freshness_score
            )
            
            return total_score, reason
            
        except Exception as e:
            self.logger.error("Error scoring source %s: %s", url, str(e))
            return 0.1, f"Error scoring source: {str(e)}"
    
    def _get_domain_from_url(self, url: str) -> Optional[str]:
        """
        Extract domain from URL.
        
        Args:
            url: URL string
            
        Returns:
            Domain string (e.g., 'github.com') or None
        """
        try:
            # Add scheme if missing
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            
            # Remove 'www.' prefix
            if domain.startswith('www.'):
                domain = domain[4:]
            
            return domain if domain else None
            
        except Exception as e:
            self.logger.error("Error parsing domain from URL %s: %s", url, str(e))
            return None
    
    def _score_domain(self, domain: str) -> float:
        """
        Score domain based on authority and reputation.
        
        Args:
            domain: Domain string (e.g., 'github.com')
            
        Returns:
            Score 0.0-0.4
        """
        domain_lower = domain.lower()
        
        # Check trusted domains (direct match or partial match)
        for trusted_domain, score in self.TRUSTED_DOMAINS.items():
            if trusted_domain in domain_lower or domain_lower in trusted_domain:
                return score
        
        # Check blacklist domains
        for blacklist_domain, penalty in self.BLACKLIST_DOMAINS.items():
            if blacklist_domain in domain_lower or domain_lower in blacklist_domain:
                # Penalties can go negative, but we'll handle in normalization
                return max(-0.5, penalty)
        
        # Unknown domain - neutral score
        return 0.1
    
    def _score_content(self, content: str, title: str) -> float:
        """
        Score content quality based on length, structure, and relevance.
        
        Args:
            content: Content text
            title: Content title
            
        Returns:
            Score 0.0-0.3
        """
        score = 0.0
        
        # Length check (0.0-0.15)
        content_length = len(content)
        if content_length > 500:
            score += 0.15
        elif content_length > 250:
            score += 0.10
        elif content_length > 100:
            score += 0.05
        else:
            score -= 0.1  # Very short content is less reliable
        
        # Structure check (0.0-0.08)
        # Check for common quality indicators
        headings = len(re.findall(r'#{1,6}\s', content)) or len(re.findall(r'<h[1-6]', content))
        if headings > 3:
            score += 0.08
        elif headings > 1:
            score += 0.04
        
        # Code blocks or lists (0.0-0.04)
        code_blocks = len(re.findall(r'```|<code|<pre', content))
        lists = len(re.findall(r'[-*]\s|<li>|\n\d+\.', content))
        if code_blocks > 0 or lists > 2:
            score += 0.04
        
        # Keyword density (0.0-0.08)
        title_words = set(re.findall(r'\w+', title.lower())) if title else set()
        content_lower = content.lower()
        keyword_count = sum(
            1 for keyword in self.QUALITY_KEYWORDS.keys()
            if keyword in content_lower
        )
        
        title_keyword_matches = sum(
            1 for word in title_words
            if len(word) > 3 and word in content_lower
        )
        
        if keyword_count > 3:
            score += 0.08
        elif keyword_count > 1:
            score += 0.04
        
        if title_keyword_matches > 2:
            score += 0.04
        
        # Normalize to max 0.3
        return min(0.3, max(-0.1, score))
    
    def _score_freshness(self, content: str) -> float:
        """
        Score content freshness based on dates mentioned.
        
        Args:
            content: Content text
            
        Returns:
            Score 0.0-0.3
        """
        score = 0.1  # Default for unknown freshness
        
        try:
            # Look for recent dates in content (current year or last year)
            current_year = datetime.now().year
            last_year = current_year - 1
            
            # Find year mentions
            years_found = re.findall(r'\b(20\d{2})\b', content)
            
            if years_found:
                max_year = max(int(year) for year in years_found)
                
                if max_year == current_year:
                    score = 0.30  # Very recent
                elif max_year == last_year:
                    score = 0.20  # Recent
                elif max_year >= current_year - 2:
                    score = 0.10  # Within 2 years
                else:
                    score = -0.10  # Outdated (more than 2 years old)
            
            # Look for common date patterns (YYYY-MM-DD, MM/DD/YYYY, etc.)
            date_pattern = r'\b(\d{4}[-/]\d{2}[-/]\d{2}|\d{1,2}[-/]\d{1,2}[-/]\d{4})\b'
            dates_found = re.findall(date_pattern, content)
            
            if dates_found:
                # Assume most recent date indicates freshness
                score = max(score, 0.20)
            
            # Look for "last updated" or "published" mentions
            if re.search(r'(last\s+updated|published|updated).*\b(20\d{2})\b', content, re.IGNORECASE):
                score = max(score, 0.25)
            
        except Exception as e:
            self.logger.warning("Error scoring freshness: %s", str(e))
            score = 0.1  # Default on error
        
        return min(0.3, max(-0.1, score))
    
    def _generate_reason(self, domain: str, total_score: float, 
                        domain_score: float, content_score: float, 
                        freshness_score: float) -> str:
        """
        Generate human-readable explanation of score.
        
        Args:
            domain: Source domain
            total_score: Total score
            domain_score: Domain score component
            content_score: Content quality score component
            freshness_score: Freshness score component
            
        Returns:
            Reason string
        """
        reasons = []
        
        # Domain assessment
        if domain_score > 0.35:
            reasons.append(f"Trusted domain ({domain})")
        elif domain_score > 0.0:
            reasons.append(f"Neutral domain ({domain})")
        elif domain_score == 0.1:
            reasons.append(f"Unknown domain ({domain})")
        else:
            reasons.append(f"Potentially unreliable domain ({domain})")
        
        # Content assessment
        if content_score > 0.2:
            reasons.append("High-quality content")
        elif content_score > 0.1:
            reasons.append("Decent content quality")
        else:
            reasons.append("Limited content quality")
        
        # Freshness assessment
        if freshness_score > 0.25:
            reasons.append("Recently updated")
        elif freshness_score > 0.15:
            reasons.append("Moderately recent")
        elif freshness_score > 0.05:
            reasons.append("Potentially outdated")
        else:
            reasons.append("Content freshness unclear")
        
        # Overall assessment
        quality_label = self._get_quality_label(total_score)
        
        return f"{quality_label}: {', '.join(reasons)} (score: {total_score:.2f})"
    
    def _get_quality_label(self, score: float) -> str:
        """
        Get human-readable quality label for score.
        
        Args:
            score: Quality score 0.0-1.0
            
        Returns:
            Quality label string
        """
        if score >= 0.8:
            return "Excellent"
        elif score >= 0.6:
            return "Good"
        elif score >= 0.4:
            return "Fair"
        elif score >= 0.3:
            return "Marginal"
        else:
            return "Poor"
    
    def is_trusted_domain(self, domain: str) -> bool:
        """
        Check if domain is in trusted list.
        
        Args:
            domain: Domain string
            
        Returns:
            True if domain is trusted, False otherwise
        """
        domain_lower = domain.lower()
        return any(
            trusted in domain_lower or domain_lower in trusted
            for trusted in self.TRUSTED_DOMAINS.keys()
        )
    
    def get_domain_category(self, domain: str) -> str:
        """
        Get category of domain (trusted, blacklist, or unknown).
        
        Args:
            domain: Domain string
            
        Returns:
            Category string: 'trusted', 'blacklist', or 'unknown'
        """
        domain_lower = domain.lower()
        
        # Check trusted
        if any(trusted in domain_lower or domain_lower in trusted
               for trusted in self.TRUSTED_DOMAINS.keys()):
            return 'trusted'
        
        # Check blacklist
        if any(blacklist in domain_lower or domain_lower in blacklist
               for blacklist in self.BLACKLIST_DOMAINS.keys()):
            return 'blacklist'
        
        return 'unknown'
    
    def filter_sources_by_quality(self, sources: List[Dict], threshold: float = 0.3) -> List[Dict]:
        """
        Filter list of sources by quality score.
        
        Args:
            sources: List of source dicts with 'url', 'content', and optional 'title'
            threshold: Minimum quality score to keep (default 0.3)
            
        Returns:
            Filtered list of sources sorted by score (descending)
        """
        scored_sources = []
        
        for source in sources:
            url = source.get('url', '')
            content = source.get('content', '')
            title = source.get('title', '')
            
            score, reason = self.score_source(url, content, title)
            
            scored_source = {
                **source,
                'quality_score': score,
                'quality_reason': reason,
            }
            
            if score >= threshold:
                scored_sources.append(scored_source)
        
        # Sort by score descending
        scored_sources.sort(key=lambda x: x['quality_score'], reverse=True)
        
        return scored_sources
    
    def get_scoring_breakdown(self, url: str, content: str, title: Optional[str] = None) -> Dict:
        """
        Get detailed breakdown of quality score components.
        
        Args:
            url: Source URL
            content: Source content text
            title: Source title (optional)
            
        Returns:
            Dictionary with score breakdown
        """
        domain = self._get_domain_from_url(url)
        domain_score = self._score_domain(domain) if domain else 0.0
        content_score = self._score_content(content, title or "")
        freshness_score = self._score_freshness(content)
        
        total_score = min(1.0, max(0.0, domain_score + content_score + freshness_score))
        
        return {
            'url': url,
            'domain': domain,
            'total_score': total_score,
            'components': {
                'domain_authority': {
                    'score': domain_score,
                    'max': 0.4,
                    'category': self.get_domain_category(domain) if domain else 'unknown'
                },
                'content_quality': {
                    'score': content_score,
                    'max': 0.3,
                    'factors': {
                        'length': 'good' if len(content) > 500 else 'fair' if len(content) > 250 else 'poor',
                        'structure': 'good' if len(re.findall(r'#{1,6}\s', content)) > 3 else 'fair',
                        'keywords': 'present' if any(kw in content.lower() for kw in self.QUALITY_KEYWORDS.keys()) else 'absent'
                    }
                },
                'freshness': {
                    'score': freshness_score,
                    'max': 0.3,
                    'indication': 'recent' if freshness_score > 0.2 else 'old' if freshness_score < 0 else 'unknown'
                }
            },
            'quality_label': self._get_quality_label(total_score)
        }


# Global instance for convenience
_scorer_instance: Optional[SourceScorer] = None


def get_source_scorer() -> SourceScorer:
    """Get or create global scorer instance (singleton pattern)."""
    global _scorer_instance
    if _scorer_instance is None:
        _scorer_instance = SourceScorer()
    return _scorer_instance


def score_source(url: str, content: str, title: Optional[str] = None) -> Tuple[float, str]:
    """
    Convenience function to score a source.
    
    Args:
        url: Source URL
        content: Source content text
        title: Source title (optional)
        
    Returns:
        Tuple of (score, reason_string)
    """
    return get_source_scorer().score_source(url, content, title)
