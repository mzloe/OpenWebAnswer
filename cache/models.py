"""
Cache Data Models
=================
Dataclasses for cache entries and metadata.

TODO:
- [ ] Define CacheEntry dataclass
- [ ] Define CacheMetadata dataclass
- [ ] Define CachePolicy dataclass
"""

from dataclasses import dataclass, field
from typing import Optional, Dict
from datetime import datetime


@dataclass
class CacheEntry:
    """Cached page or document."""
    
    url: str
    """Source URL"""
    
    content: str
    """Cached content"""
    
    content_hash: str
    """SHA256 hash of content"""
    
    created_at: datetime
    """When cached"""
    
    ttl_seconds: int
    """Time-to-live in seconds"""
    
    expiry_timestamp: datetime
    """When the cache entry expires"""
    
    access_count: int = 0
    """Number of times accessed"""
    
    last_accessed: Optional[datetime] = None
    """Last access timestamp"""
    
    metadata: Dict = field(default_factory=dict)
    """Additional metadata (title, domain, etc.)"""
    
    # TODO: Add more fields as needed


@dataclass
class CacheMetadata:
    """Metadata about cache state."""
    
    total_entries: int = 0
    """Total cached entries"""
    
    total_size_bytes: int = 0
    """Total cache size"""
    
    oldest_entry_age: int = 0
    """Age of oldest entry in seconds"""
    
    access_frequency: float = 0.0
    """Average accesses per entry"""
    
    # TODO: Add more fields


@dataclass
class CachePolicy:
    """Cache policy configuration."""
    
    default_ttl_seconds: int = 604800  # 7 days
    ttl_news_seconds: int = 7200  # 2 hours
    ttl_static_seconds: int = 2592000  # 30 days
    ttl_academic_seconds: int = 604800  # 7 days
    similarity_threshold: float = 0.85
    max_entries: int = 10000
    max_size_gb: float = 5.0
    
    # TODO: Add more policy settings
