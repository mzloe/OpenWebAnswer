"""
API Request/Response Schemas
============================
Pydantic models for request/response validation.

Defines schemas for:
- QueryRequest: User query with mode and parameters
- Document: Retrieved source document
- QueryResponse: Complete QA response with answer and sources
- HealthStatus: Application health information
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class Document(BaseModel):
    """Retrieved source document."""
    
    url: str = Field(..., description="Source URL")
    title: Optional[str] = Field(None, description="Page title")
    snippet: str = Field(..., description="Relevant text snippet")
    relevance_score: float = Field(..., ge=0, le=1, description="Relevance score (0-1)")
    quality_score: float = Field(default=0.0, ge=0, le=1, description="Quality score based on domain authority, content quality, and freshness (0-1)")
    quality_reason: Optional[str] = Field(None, description="Explanation for quality score (e.g., 'High quality domain', 'Outdated content')")
    metadata: Optional[dict] = Field(default_factory=dict, description="Additional metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com/article",
                "title": "Example Article",
                "snippet": "This is a relevant snippet from the page...",
                "relevance_score": 0.95,
                "quality_score": 0.85,
                "quality_reason": "High quality domain with recent content",
                "metadata": {"source_type": "article", "language": "en"}
            }
        }


class QueryRequest(BaseModel):
    """Query request from user."""
    
    question: str = Field(..., min_length=1, max_length=2000, description="User's question")
    mode: str = Field(
        default="hybrid",
        pattern="^(realtime|cached|hybrid)$",
        description="Query mode: realtime (web search), cached (index only), hybrid (intelligent choice)"
    )
    top_k: int = Field(default=5, ge=1, le=20, description="Number of source documents to retrieve")
    stream: bool = Field(default=False, description="Stream LLM response line-by-line")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What is the capital of France?",
                "mode": "hybrid",
                "top_k": 5,
                "stream": False
            }
        }


class FollowupQuestion(BaseModel):
    """Follow-up question suggestion."""
    
    text: str = Field(..., description="Suggested follow-up question")
    type: Optional[str] = Field(None, description="Question type: expansion, clarification, related, deeper")
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "What are the main tourist attractions in Paris?",
                "type": "expansion"
            }
        }


class QueryResponse(BaseModel):
    """Complete QA response."""
    
    id: str = Field(..., description="Unique query ID")
    question: str = Field(..., description="Original question")
    answer: str = Field(..., description="Generated answer")
    sources: List[Document] = Field(..., description="Retrieved source documents")
    followups: List[str] = Field(default_factory=list, description="Suggested follow-up questions")
    mode: str = Field(..., description="Query mode used")
    response_time_ms: float = Field(..., ge=0, description="Total response time in milliseconds")
    sources_count: int = Field(..., ge=0, description="Number of sources retrieved")
    average_quality_score: float = Field(default=0.0, ge=0, le=1, description="Average quality score of retrieved sources (0-1)")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")
    cache_hit: bool = Field(default=False, description="Whether response was from cache")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "query_12345",
                "question": "What is the capital of France?",
                "answer": "The capital of France is Paris.",
                "sources": [
                    {
                        "url": "https://example.com",
                        "title": "Example",
                        "snippet": "Paris is the capital...",
                        "relevance_score": 0.95,
                        "quality_score": 0.85,
                        "quality_reason": "High quality domain",
                        "metadata": {}
                    }
                ],
                "followups": [
                    "What are the main tourist attractions in Paris?",
                    "What is the population of Paris?"
                ],
                "mode": "hybrid",
                "response_time_ms": 2500.5,
                "sources_count": 1,
                "average_quality_score": 0.85,
                "timestamp": "2024-01-01T12:00:00",
                "cache_hit": False
            }
        }


class ErrorResponse(BaseModel):
    """Error response."""
    
    status: str = Field(default="error", description="Status indicator")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "error",
                "message": "Invalid question",
                "detail": "Question must be between 1 and 2000 characters",
                "timestamp": "2024-01-01T12:00:00"
            }
        }


class HealthStatus(BaseModel):
    """Application health status."""
    
    status: str = Field(..., description="Overall status: healthy, degraded, unhealthy")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Status timestamp")
    version: str = Field(default="1.0.0", description="Application version")
    database: str = Field(default="ok", description="Database status")
    vector_store: str = Field(default="ok", description="Vector store status")
    llm: str = Field(default="ok", description="LLM connectivity status")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-01T12:00:00",
                "version": "1.0.0",
                "database": "ok",
                "vector_store": "ok",
                "llm": "ok"
            }
        }
