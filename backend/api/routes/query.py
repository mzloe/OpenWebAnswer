"""
Query API Routes
================
Endpoint for submitting questions and getting answers.

Provides:
- POST /query: Submit a question and get an answer with sources
"""

import logging
import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.api.schemas import QueryRequest, QueryResponse, Document, ErrorResponse
from backend.api.dependencies import get_db, get_settings
from backend.core.config import Settings

logger = logging.getLogger(__name__)
router = APIRouter(tags=["query"])


@router.post(
    "/query",
    response_model=QueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Submit a Question",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid query"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    }
)
async def submit_query(
    request: QueryRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings)
) -> QueryResponse:
    """
    Submit a question and get an answer.
    
    This endpoint orchestrates the full QA pipeline:
    - Search for relevant documents (if realtime mode)
    - Retrieve documents from vector store or cache
    - Generate answer using LLM
    
    Args:
        request: QueryRequest containing question and parameters
        db: Database session
        settings: Application settings
        
    Returns:
        QueryResponse: Answer with sources and metadata
        
    Raises:
        HTTPException: If query processing fails
        
    Example:
        POST /query
        {
            "question": "What is machine learning?",
            "mode": "hybrid",
            "top_k": 5,
            "stream": false
        }
        
        Response:
        {
            "id": "query_...",
            "question": "What is machine learning?",
            "answer": "Machine learning is...",
            "sources": [...],
            "mode": "hybrid",
            "response_time_ms": 2500.5,
            "sources_count": 3,
            "timestamp": "2024-01-01T12:00:00",
            "cache_hit": false
        }
    """
    start_time = datetime.utcnow()
    query_id = f"query_{uuid.uuid4().hex[:12]}"
    
    try:
        # TODO: Implement realtime_qa pipeline call
        # For now, return placeholder response
        
        logger.info(f"Processing query {query_id}: {request.question[:50]}...")
        
        # Placeholder response - will be replaced by actual pipeline
        response = QueryResponse(
            id=query_id,
            question=request.question,
            answer="This is a placeholder response. The real QA pipeline will be implemented in the next step.",
            sources=[],
            mode=request.mode,
            response_time_ms=(datetime.utcnow() - start_time).total_seconds() * 1000,
            sources_count=0,
            cache_hit=False
        )
        
        logger.info(f"Query {query_id} completed in {response.response_time_ms:.2f}ms")
        return response
        
    except ValueError as e:
        logger.error(f"Query validation error for {query_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Query processing error for {query_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process query. Please try again."
        )
