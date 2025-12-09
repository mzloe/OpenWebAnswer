"""
Admin API Routes
================
Admin endpoints for cache/index management and statistics.

Phase 2 will implement:
- GET /admin/stats: Cache and index statistics
- POST /admin/cleanup: Trigger cleanup
- POST /admin/refresh: Trigger refresh
"""

from fastapi import APIRouter

router = APIRouter(tags=["admin"], prefix="/admin")

# Placeholder - will be implemented in Phase 2
