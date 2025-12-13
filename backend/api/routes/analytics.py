"""
Analytics API Endpoints

Provides REST API access to analytics data and insights.
Endpoints:
- GET /api/analytics/insights - Query pattern analysis
- GET /api/analytics/top-queries - Most frequently searched queries
- GET /api/analytics/performance - System performance metrics
- GET /api/analytics/documents - Document/source quality analysis
- GET /api/analytics/health - System health score and status
- POST /api/analytics/rate-query - Submit user quality rating
- GET /api/analytics/report - Comprehensive performance report
"""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

logger = logging.getLogger(__name__)


# Request/Response Models
class RatingRequest(BaseModel):
    """User quality rating for a response."""
    query_hash: str
    rating: int  # 1-5
    comment: Optional[str] = None


class InsightsResponse(BaseModel):
    """Query insights response."""
    timestamp: str
    total_unique_queries: int
    top_queries: list
    slowest_queries: list
    worst_quality_queries: list
    performance_metrics: dict


class PerformanceResponse(BaseModel):
    """Performance metrics response."""
    timestamp: str
    health_score: float
    health_status: str
    query_metrics: dict
    document_metrics: dict
    recommendations: list


class DocumentMetricsResponse(BaseModel):
    """Document quality metrics response."""
    timestamp: str
    total_documents: int
    high_quality_documents: int
    average_quality_score: float
    domains: dict
    document_quality_distribution: dict


def get_analytics_tracker():
    """Dependency injection for analytics tracker.
    
    Note: This is a placeholder. In real implementation, this would be
    injected from the application context with proper initialization.
    """
    # This would be initialized in main.py or app startup
    return None


# Create router at module level for FastAPI app initialization
router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/insights", response_model=dict)
async def get_insights(tracker_dep=Depends(get_analytics_tracker)):
    """
    Get query insights and patterns.
    
    Returns:
        - Total unique queries
        - Top queries by frequency
        - Slowest queries
        - Worst quality queries
        - Performance metrics
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        insights = tracker_dep.get_query_insights()
        return insights
        
    except Exception as e:
        logger.error(f"Error getting insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/top-queries")
async def get_top_queries(
    limit: int = Query(10, ge=1, le=100),
    tracker_dep=Depends(get_analytics_tracker)
):
    """
    Get most frequently searched queries.
    
    Args:
        limit: Number of queries to return (max 100)
        
    Returns:
        List of top queries with search counts and cache hit rates
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        insights = tracker_dep.get_query_insights()
        top_queries = insights.get('top_queries', [])[:limit]
        
        return {
            'timestamp': insights.get('timestamp'),
            'limit': limit,
            'count': len(top_queries),
            'queries': top_queries
        }
        
    except Exception as e:
        logger.error(f"Error getting top queries: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/slowest-queries")
async def get_slowest_queries(
    limit: int = Query(10, ge=1, le=100),
    tracker_dep=Depends(get_analytics_tracker)
):
    """
    Get slowest performing queries.
    
    Args:
        limit: Number of queries to return
        
    Returns:
        List of slow queries with response times
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        insights = tracker_dep.get_query_insights()
        slowest = insights.get('slowest_queries', [])[:limit]
        
        return {
            'timestamp': insights.get('timestamp'),
            'limit': limit,
            'count': len(slowest),
            'queries': slowest
        }
        
    except Exception as e:
        logger.error(f"Error getting slowest queries: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/performance", response_model=dict)
async def get_performance(tracker_dep=Depends(get_analytics_tracker)):
    """
    Get system performance metrics and health report.
    
    Returns:
        - Health score (0-100)
        - Health status
        - Query metrics
        - Document metrics
        - Recommendations
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        report = tracker_dep.get_performance_report()
        return report
        
    except Exception as e:
        logger.error(f"Error getting performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/documents", response_model=dict)
async def get_document_metrics(tracker_dep=Depends(get_analytics_tracker)):
    """
    Get document quality and source metrics.
    
    Returns:
        - Total documents in cache
        - High quality document count
        - Average quality score
        - Quality distribution by domain
        - Quality score breakdown
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        doc_insights = tracker_dep.get_document_insights()
        return doc_insights
        
    except Exception as e:
        logger.error(f"Error getting document metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/health")
async def get_health_status(tracker_dep=Depends(get_analytics_tracker)):
    """
    Get system health score and status.
    
    Returns:
        - Health score (0-100)
        - Health status (Excellent/Good/Fair/Poor/Critical)
        - Timestamp
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        report = tracker_dep.get_performance_report()
        return {
            'timestamp': report.get('timestamp'),
            'health_score': report.get('health_score'),
            'health_status': report.get('health_status'),
            'recommendations': report.get('recommendations', [])
        }
        
    except Exception as e:
        logger.error(f"Error getting health status: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/cache-hit-rate")
async def get_cache_hit_rate(tracker_dep=Depends(get_analytics_tracker)):
    """
    Get cache hit rate statistics.
    
    Returns:
        - Overall cache hit rate
        - Cache hit count
        - Total queries
        - Trend
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        insights = tracker_dep.get_query_insights()
        perf = insights.get('performance_metrics', {})
        
        return {
            'timestamp': insights.get('timestamp'),
            'cache_hit_rate': perf.get('overall_cache_hit_rate', 0.0),
            'average_response_time_ms': perf.get('average_response_time_ms', 0),
            'cache_hit_rate_trend': perf.get('cache_hit_rate_trend', 'unknown')
        }
        
    except Exception as e:
        logger.error(f"Error getting cache hit rate: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.post("/rate-query")
async def rate_query(
    request: RatingRequest,
    tracker_dep=Depends(get_analytics_tracker)
):
    """
    Submit a quality rating for a query response.
    
    Args:
        request: RatingRequest with query_hash and rating (1-5)
        
    Returns:
        - Success confirmation
        - Updated metrics
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        # Validate rating
        if not 1 <= request.rating <= 5:
            raise HTTPException(status_code=400, detail="Rating must be 1-5")
        
        # Track the rating
        tracker_dep.track_response_quality(
            query_hash=request.query_hash,
            user_rating=request.rating,
            user_comment=request.comment
        )
        
        return {
            'status': 'success',
            'message': 'Rating recorded',
            'timestamp': datetime.now().isoformat(),
            'query_hash': request.query_hash,
            'rating': request.rating
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rating query: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/report")
async def get_full_report(
    include_sources: bool = Query(True),
    tracker_dep=Depends(get_analytics_tracker)
):
    """
    Get comprehensive performance report.
    
    Args:
        include_sources: Whether to include source/document metrics
        
    Returns:
        Full performance report with all metrics and recommendations
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        report = tracker_dep.get_performance_report()
        
        if not include_sources:
            report.pop('document_metrics', None)
        
        return report
        
    except Exception as e:
        logger.error(f"Error generating report: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/summary")
async def get_summary(tracker_dep=Depends(get_analytics_tracker)):
    """
    Get summary statistics.
    
    Returns:
        Quick summary of key metrics
    """
    try:
        if tracker_dep is None:
            raise HTTPException(status_code=503, detail="Analytics service unavailable")
        
        query_insights = tracker_dep.get_query_insights()
        doc_insights = tracker_dep.get_document_insights()
        report = tracker_dep.get_performance_report()
        
        return {
            'timestamp': datetime.now().isoformat(),
            'system': {
                'health_score': report.get('health_score'),
                'health_status': report.get('health_status')
            },
            'queries': {
                'total_unique': query_insights.get('total_unique_queries', 0),
                'cache_hit_rate': query_insights.get('performance_metrics', {}).get('overall_cache_hit_rate', 0.0),
                'avg_response_time_ms': query_insights.get('performance_metrics', {}).get('average_response_time_ms', 0)
            },
            'documents': {
                'total_cached': doc_insights.get('total_documents', 0),
                'average_quality': doc_insights.get('average_quality_score', 0.0),
                'high_quality_count': doc_insights.get('high_quality_documents', 0)
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Export router for use in main.py
__all__ = ['router', 'RatingRequest', 'InsightsResponse', 'PerformanceResponse']
