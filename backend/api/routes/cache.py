"""
Cache Management API Routes
==========================
Endpoints for cache statistics and manual invalidation.

Phase 2 will implement:
- GET /cache/status: Cache statistics
- DELETE /cache/{url}: Invalidate cache
- POST /cache/refresh: Trigger refresh
"""

from fastapi import APIRouter

router = APIRouter(tags=["cache"], prefix="/cache")

# Placeholder - will be implemented in Phase 2
