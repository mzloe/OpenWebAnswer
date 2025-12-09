"""
Query History API Routes
========================
Endpoints for retrieving query history.

Phase 2 will implement:
- GET /history: List recent queries with pagination
- GET /history/{id}: Get query details
"""

from fastapi import APIRouter

router = APIRouter(tags=["history"], prefix="/history")

# Placeholder - will be implemented in Phase 2
