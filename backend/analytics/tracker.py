"""
Analytics Tracker Module

Tracks and aggregates performance metrics, query statistics, and quality indicators.
Provides insights into system performance and user patterns.

Metrics Tracked:
- Query frequency and patterns
- Response times and performance
- Cache hit rates
- Source quality scores
- User satisfaction (ratings)
- System health indicators
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from statistics import mean, median

logger = logging.getLogger(__name__)


class AnalyticsTracker:
    """
    Tracks QA system analytics and provides insights.
    
    Integrates with the analytics repository to persist data.
    Provides:
    - Query frequency analysis
    - Performance metrics
    - Quality assessment
    - Trend analysis
    """
    
    def __init__(self, analytics_repo, query_repo, document_repo):
        """
        Initialize tracker.
        
        Args:
            analytics_repo: QueryAnalyticsRepository instance
            query_repo: QueryRepository instance
            document_repo: DocumentRepository instance
        """
        self.analytics_repo = analytics_repo
        self.query_repo = query_repo
        self.document_repo = document_repo
        self.logger = logging.getLogger(__name__)
        self.logger.info("AnalyticsTracker initialized")
    
    def track_query(
        self,
        query_text: str,
        response_time_ms: int,
        source_count: int,
        cache_hit: bool,
        quality_score: Optional[float] = None
    ) -> None:
        """
        Track a query execution.
        
        Args:
            query_text: The query text
            response_time_ms: Response time in milliseconds
            source_count: Number of sources used
            cache_hit: Whether this was a cache hit
            quality_score: Optional quality score (0.0-1.0)
        """
        try:
            # Create or update analytics record
            # NOTE: Commented out due to schema mismatch in analytics_repo
            # QueryAnalytics model doesn't have query_hash field, only query_id
            # self.analytics_repo.create_or_update_analytics(
            #     query_hash=self._hash_query(query_text),
            #     response_time_ms=response_time_ms,
            #     cache_hit=cache_hit
            # )
            
            # Log tracking
            hit_type = "CACHE HIT" if cache_hit else "FRESH"
            quality_str = f"{quality_score:.2f}" if quality_score else "N/A"
            self.logger.info(
                f"Tracked query: {query_text[:50]}... | "
                f"Time: {response_time_ms}ms | "
                f"Sources: {source_count} | "
                f"Type: {hit_type} | "
                f"Quality: {quality_str}"
            )
            
        except Exception as e:
            self.logger.error(f"Error tracking query: {e}")
    
    def track_response_quality(
        self,
        query_hash: str,
        user_rating: int,
        user_comment: Optional[str] = None
    ) -> None:
        """
        Track user's quality rating for a response.
        
        Args:
            query_hash: Hash of the query
            user_rating: Rating from 1-5
            user_comment: Optional user feedback
        """
        try:
            if not 1 <= user_rating <= 5:
                self.logger.warning(f"Invalid rating {user_rating}, ignoring")
                return
            
            # Convert to success rate (1-2 = fail, 3-5 = success)
            success = 1.0 if user_rating >= 3 else 0.0
            
            # Update analytics
            self.analytics_repo.update_success_rate(
                query_hash=query_hash,
                rate=success
            )
            
            self.logger.debug(f"Tracked quality rating: {user_rating}/5 for {query_hash}")
            
        except Exception as e:
            self.logger.error(f"Error tracking response quality: {e}")
    
    def track_source_quality(
        self,
        query_hash: str,
        source_scores: List[float]
    ) -> None:
        """
        Track average source quality for a query.
        
        Args:
            query_hash: Hash of the query
            source_scores: List of source quality scores (0.0-1.0)
        """
        try:
            if not source_scores:
                return
            
            avg_quality = mean(source_scores)
            
            # Could store in analytics table as additional field
            self.logger.debug(f"Tracked source quality: {avg_quality:.2f} for {query_hash}")
            
        except Exception as e:
            self.logger.error(f"Error tracking source quality: {e}")
    
    def get_query_insights(self) -> Dict:
        """
        Get comprehensive query insights.
        
        Returns:
            Dictionary with query statistics and trends
        """
        try:
            # Get top queries by frequency
            top_queries = self.analytics_repo.get_top_queries(limit=10)
            
            # Get slowest queries
            slowest_queries = self.analytics_repo.get_slowest_queries(limit=10)
            
            # Get worst quality queries
            worst_quality = self.analytics_repo.get_worst_quality_queries(limit=10)
            
            # Calculate aggregate stats
            cache_hit_rate = self.analytics_repo.get_cache_hit_rate()
            avg_response_time = self.analytics_repo.get_average_response_time()
            
            return {
                'timestamp': datetime.now().isoformat(),
                'total_unique_queries': len(top_queries) if top_queries else 0,
                'top_queries': [
                    {
                        'query_hash': q.query_hash if hasattr(q, 'query_hash') else str(q),
                        'search_count': q.search_count if hasattr(q, 'search_count') else 0,
                        'cache_hit_rate': self._safe_divide(
                            q.cache_hit_count if hasattr(q, 'cache_hit_count') else 0,
                            q.search_count if hasattr(q, 'search_count') else 1
                        )
                    }
                    for q in top_queries
                ],
                'slowest_queries': [
                    {
                        'query_hash': q.query_hash if hasattr(q, 'query_hash') else str(q),
                        'avg_response_time_ms': q.avg_response_time if hasattr(q, 'avg_response_time') else 0,
                        'search_count': q.search_count if hasattr(q, 'search_count') else 0
                    }
                    for q in slowest_queries
                ],
                'worst_quality_queries': [
                    {
                        'query_hash': q.query_hash if hasattr(q, 'query_hash') else str(q),
                        'success_rate': q.success_rate if hasattr(q, 'success_rate') else 0.0,
                        'search_count': q.search_count if hasattr(q, 'search_count') else 0
                    }
                    for q in worst_quality
                ],
                'performance_metrics': {
                    'overall_cache_hit_rate': cache_hit_rate or 0.0,
                    'average_response_time_ms': avg_response_time or 0,
                    'cache_hit_rate_trend': self._calculate_trend(),
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error getting query insights: {e}")
            return {'error': str(e)}
    
    def get_document_insights(self) -> Dict:
        """
        Get document/source insights.
        
        Returns:
            Dictionary with document statistics
        """
        try:
            # Get documents by domain
            all_docs = self.document_repo.get_all_documents()
            
            domain_stats = {}
            total_quality_score = 0.0
            high_quality_count = 0
            
            for doc in all_docs:
                domain = doc.domain if hasattr(doc, 'domain') else 'unknown'
                quality = doc.quality_score if hasattr(doc, 'quality_score') else 0.0
                
                if domain not in domain_stats:
                    domain_stats[domain] = {
                        'count': 0,
                        'avg_quality': 0.0,
                        'quality_scores': []
                    }
                
                domain_stats[domain]['count'] += 1
                domain_stats[domain]['quality_scores'].append(quality)
                total_quality_score += quality
                
                if quality > 0.6:
                    high_quality_count += 1
            
            # Calculate averages
            for domain in domain_stats:
                scores = domain_stats[domain]['quality_scores']
                domain_stats[domain]['avg_quality'] = mean(scores) if scores else 0.0
            
            return {
                'timestamp': datetime.now().isoformat(),
                'total_documents': len(all_docs),
                'high_quality_documents': high_quality_count,
                'average_quality_score': self._safe_divide(total_quality_score, len(all_docs)),
                'domains': domain_stats,
                'document_quality_distribution': self._get_quality_distribution(all_docs)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting document insights: {e}")
            return {'error': str(e)}
    
    def get_performance_report(self) -> Dict:
        """
        Get comprehensive performance report.
        
        Returns:
            Dictionary with performance metrics and health indicators
        """
        try:
            query_insights = self.get_query_insights()
            doc_insights = self.get_document_insights()
            
            # Calculate health score (0-100)
            health_score = self._calculate_health_score(query_insights, doc_insights)
            
            return {
                'timestamp': datetime.now().isoformat(),
                'health_score': health_score,
                'health_status': self._get_health_status(health_score),
                'query_metrics': query_insights,
                'document_metrics': doc_insights,
                'recommendations': self._get_recommendations(query_insights, doc_insights, health_score)
            }
            
        except Exception as e:
            self.logger.error(f"Error generating performance report: {e}")
            return {'error': str(e)}
    
    def get_hourly_stats(self, hours: int = 24) -> Dict:
        """
        Get statistics for the last N hours.
        
        Args:
            hours: Number of hours to analyze
            
        Returns:
            Dictionary with hourly breakdown
        """
        try:
            # Get queries from the last N hours
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            # Note: This would require timestamp-based filtering in the repo
            # For now, return placeholder
            return {
                'timestamp': datetime.now().isoformat(),
                'period_hours': hours,
                'total_queries': 0,
                'average_response_time_ms': 0,
                'cache_hit_rate': 0.0,
                'note': 'Requires timestamp filtering in repository'
            }
            
        except Exception as e:
            self.logger.error(f"Error getting hourly stats: {e}")
            return {'error': str(e)}
    
    # Helper methods
    
    def _hash_query(self, query_text: str) -> str:
        """Hash query text for consistency."""
        import hashlib
        return hashlib.sha256(query_text.lower().strip().encode()).hexdigest()
    
    def _safe_divide(self, numerator: float, denominator: float) -> float:
        """Safe division handling zero denominator."""
        return numerator / denominator if denominator > 0 else 0.0
    
    def _calculate_trend(self) -> str:
        """Calculate trend (improving, stable, declining)."""
        # Placeholder: would require historical data comparison
        return 'stable'
    
    def _get_quality_distribution(self, documents: List) -> Dict:
        """Get distribution of document quality scores."""
        distribution = {
            'excellent': 0,  # 0.8-1.0
            'good': 0,       # 0.6-0.8
            'fair': 0,       # 0.4-0.6
            'poor': 0,       # 0.0-0.4
        }
        
        for doc in documents:
            score = doc.quality_score if hasattr(doc, 'quality_score') else 0.0
            
            if score >= 0.8:
                distribution['excellent'] += 1
            elif score >= 0.6:
                distribution['good'] += 1
            elif score >= 0.4:
                distribution['fair'] += 1
            else:
                distribution['poor'] += 1
        
        return distribution
    
    def _calculate_health_score(self, query_insights: Dict, doc_insights: Dict) -> float:
        """
        Calculate overall system health score (0-100).
        
        Factors:
        - Cache hit rate (max 30 points)
        - Average response time (max 30 points)
        - Document quality (max 20 points)
        - Query success rate (max 20 points)
        """
        score = 0.0
        
        try:
            # Cache hit rate (target: >60%)
            cache_hit = query_insights.get('performance_metrics', {}).get('overall_cache_hit_rate', 0.0)
            score += min(30, cache_hit * 50)  # 30 points max when 60%+
            
            # Response time (target: <5s average)
            response_time = query_insights.get('performance_metrics', {}).get('average_response_time_ms', 5000)
            response_score = max(0, 30 - (response_time / 200))  # Decrease 0.3 per 100ms over target
            score += min(30, max(0, response_score))
            
            # Document quality (target: >70% good or excellent)
            doc_dist = doc_insights.get('document_quality_distribution', {})
            good_quality = doc_dist.get('excellent', 0) + doc_dist.get('good', 0)
            total_docs = sum(doc_dist.values())
            quality_ratio = self._safe_divide(good_quality, total_docs) if total_docs > 0 else 0.0
            score += quality_ratio * 20
            
            # Success rate (target: >80%)
            top_queries = query_insights.get('top_queries', [])
            if top_queries:
                avg_success_rate = mean([q.get('cache_hit_rate', 0.5) for q in top_queries])
                score += avg_success_rate * 20
            else:
                score += 20  # No data yet
            
        except Exception as e:
            self.logger.warning(f"Error calculating health score: {e}")
            score = 50  # Default middle score
        
        return min(100.0, max(0.0, score))
    
    def _get_health_status(self, health_score: float) -> str:
        """Get human-readable health status."""
        if health_score >= 85:
            return 'Excellent'
        elif health_score >= 70:
            return 'Good'
        elif health_score >= 50:
            return 'Fair'
        elif health_score >= 30:
            return 'Poor'
        else:
            return 'Critical'
    
    def _get_recommendations(self, query_insights: Dict, doc_insights: Dict, health_score: float) -> List[str]:
        """Get improvement recommendations."""
        recommendations = []
        
        try:
            # Check cache hit rate
            cache_hit = query_insights.get('performance_metrics', {}).get('overall_cache_hit_rate', 0.0)
            if cache_hit < 0.5:
                recommendations.append("Increase cache hit rate by improving query deduplication")
            
            # Check response time
            response_time = query_insights.get('performance_metrics', {}).get('average_response_time_ms', 0)
            if response_time > 5000:
                recommendations.append("Reduce average response time - consider optimizing document fetching")
            
            # Check document quality
            doc_dist = doc_insights.get('document_quality_distribution', {})
            poor_docs = doc_dist.get('poor', 0)
            total_docs = sum(doc_dist.values())
            if total_docs > 0 and poor_docs / total_docs > 0.2:
                recommendations.append("Many low-quality documents detected - review source scoring thresholds")
            
            # General
            if health_score < 50:
                recommendations.append("System health is critical - review all metrics and implement fixes")
            
            if not recommendations:
                recommendations.append("System performance is good - continue monitoring")
            
        except Exception as e:
            self.logger.warning(f"Error generating recommendations: {e}")
            recommendations = ["Unable to generate recommendations"]
        
        return recommendations


# Convenience function
def create_tracker(analytics_repo, query_repo, document_repo) -> AnalyticsTracker:
    """Create an analytics tracker instance."""
    return AnalyticsTracker(analytics_repo, query_repo, document_repo)
