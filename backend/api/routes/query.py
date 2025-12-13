"""
Query API Routes
================
Endpoint for submitting questions and getting answers.

Provides:
- POST /query: Submit a question and get an answer with sources
"""

import logging
import uuid
import gc
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.api.schemas import QueryRequest, QueryResponse, Document, ErrorResponse
from backend.api.dependencies import get_db, get_settings
from backend.core.config import Settings
from backend.pipelines.realtime_qa import RealtimeQAPipeline

logger = logging.getLogger(__name__)
router = APIRouter(tags=["query"])

# Global pipeline instance (initialize once)
_pipeline: Optional[RealtimeQAPipeline] = None


def get_pipeline(settings: Settings = Depends(get_settings)) -> RealtimeQAPipeline:
    """Get or initialize the QA pipeline."""
    global _pipeline
    
    if _pipeline is None:
        try:
            _pipeline = RealtimeQAPipeline(
                search_engine=settings.search_engine,
                llm_provider=settings.llm_provider,
                embedding_model=settings.embedding_model,
                settings=settings,
                db_session=None  # Will be passed in submit_query
            )
        except Exception as e:
            logger.error(f"Failed to initialize pipeline: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to initialize QA pipeline"
            )
    
    return _pipeline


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
    settings: Settings = Depends(get_settings),
    pipeline: RealtimeQAPipeline = Depends(get_pipeline)
) -> QueryResponse:
    """
    Submit a question and get an answer.
    
    This endpoint orchestrates the full QA pipeline:
    - Search for relevant documents (if realtime mode)
    - Retrieve documents from vector store or cache
    - Generate answer using LLM
    - Cache response and track analytics
    
    Args:
        request: QueryRequest containing question and parameters
        db: Database session
        settings: Application settings
        pipeline: Initialized QA pipeline
        
    Returns:
        QueryResponse: Answer with sources, followups, quality scores, and metadata
        
    Raises:
        HTTPException: If query processing fails
        
    Example:
        POST /api/query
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
            "followups": ["What are the types of machine learning?", ...],
            "mode": "hybrid",
            "response_time_ms": 2500.5,
            "sources_count": 3,
            "average_quality_score": 0.82,
            "timestamp": "2024-01-01T12:00:00",
            "cache_hit": false
        }
    """
    query_id = f"query_{uuid.uuid4().hex[:12]}"
    
    try:
        # Validate question
        if not request.question or not request.question.strip():
            raise ValueError("Question cannot be empty")
        
        logger.info(f"Processing query {query_id}: {request.question[:50]}...")
        
        # Reinitialize pipeline with db_session for analytics and caching
        try:
            pipeline_with_db = RealtimeQAPipeline(
                search_engine=settings.search_engine,
                llm_provider=settings.llm_provider,
                embedding_model=settings.embedding_model,
                settings=settings,
                db_session=db  # Pass database session for caching and analytics
            )
        except Exception as e:
            logger.warning(f"Failed to initialize pipeline with db: {e}, using pipeline without db")
            pipeline_with_db = pipeline  # Fallback to pipeline without db
        
        # Run the QA pipeline
        qa_result = await pipeline_with_db.run(
            question=request.question,
            top_k=request.top_k,
            stream=request.stream
        )
        
        # Convert to QueryResponse format
        sources = [
            Document(
                url=doc.url,
                title=doc.title,
                snippet=doc.snippet,
                relevance_score=doc.relevance_score,
                quality_score=doc.quality_score,
                quality_reason=doc.quality_reason,
                metadata=doc.metadata
            )
            for doc in qa_result.sources
        ]
        
        # Calculate average quality score
        avg_quality = (
            sum(doc.quality_score for doc in qa_result.sources) / len(qa_result.sources)
            if qa_result.sources else 0.0
        )
        
        response = QueryResponse(
            id=qa_result.id,
            question=qa_result.question,
            answer=qa_result.answer,
            sources=sources,
            followups=qa_result.followups,
            mode=request.mode,
            response_time_ms=qa_result.response_time_ms,
            sources_count=len(qa_result.sources),
            average_quality_score=avg_quality,
            cache_hit=qa_result.cache_hit
        )
        
        # Clean up memory after cache hit responses
        if qa_result.cache_hit:
            gc.collect()
        
        # TODO: Save to database for history/analytics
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
