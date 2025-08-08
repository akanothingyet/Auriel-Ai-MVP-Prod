"""
Feedback aggregation system for efficient data processing.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import numpy as np
import logging
from enum import Enum

from ..storage.database import get_session
from ..storage.schema import PerformanceMetric, AggregatedMetrics, VideoClip, FeedbackEntry
from sqlalchemy import func

logger = logging.getLogger(__name__)


class AggregationType(Enum):
    """Types of aggregation."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    PLATFORM = "platform"
    METRIC = "metric"
    CLIP = "clip"


class FeedbackAggregator:
    """Aggregates feedback and performance data for efficient querying."""
    
    def __init__(self):
        """Initialize feedback aggregator."""
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def aggregate_metrics(
        self,
        aggregation_type: AggregationType,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        platforms: Optional[List[str]] = None,
        metric_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Aggregate metrics based on specified criteria.
        
        Args:
            aggregation_type: Type of aggregation
            start_date: Start date for aggregation
            end_date: End date for aggregation
            platforms: Filter by platforms
            metric_types: Filter by metric types
            
        Returns:
            Aggregation results
        """
        if end_date is None:
            end_date = datetime.utcnow()
        if start_date is None:
            start_date = end_date - timedelta(days=30)
        
        with get_session() as session:
            # Build base query
            query = session.query(PerformanceMetric).filter(
                PerformanceMetric.recorded_at >= start_date,
                PerformanceMetric.recorded_at <= end_date
            )
            
            if platforms:
                query = query.filter(PerformanceMetric.platform.in_(platforms))
            if metric_types:
                query = query.filter(PerformanceMetric.metric_type.in_(metric_types))
            
            # Perform aggregation based on type
            if aggregation_type == AggregationType.HOURLY:
                results = self._aggregate_hourly(query, session)
            elif aggregation_type == AggregationType.DAILY:
                results = self._aggregate_daily(query, session)
            elif aggregation_type == AggregationType.WEEKLY:
                results = self._aggregate_weekly(query, session)
            elif aggregation_type == AggregationType.PLATFORM:
                results = self._aggregate_by_platform(query, session)
            elif aggregation_type == AggregationType.METRIC:
                results = self._aggregate_by_metric(query, session)
            elif aggregation_type == AggregationType.CLIP:
                results = self._aggregate_by_clip(query, session)
            else:
                raise ValueError(f"Unknown aggregation type: {aggregation_type}")
            
            # Store aggregated results
            self._store_aggregated_metrics(results, aggregation_type, session)
            
            return {
                'aggregation_type': aggregation_type.value,
                'start_date': start_date,
                'end_date': end_date,
                'filters': {
                    'platforms': platforms,
                    'metric_types': metric_types
                },
                'results': results
            }
    
    def _aggregate_hourly(self, query, session) -> List[Dict[str, Any]]:
        """Aggregate metrics by hour."""
        # PostgreSQL/MySQL specific date truncation
        # For SQLite, use different approach
        from sqlalchemy import extract
        
        aggregated = session.query(
            extract('year', PerformanceMetric.recorded_at).label('year'),
            extract('month', PerformanceMetric.recorded_at).label('month'),
            extract('day', PerformanceMetric.recorded_at).label('day'),
            extract('hour', PerformanceMetric.recorded_at).label('hour'),
            PerformanceMetric.platform,
            PerformanceMetric.metric_type,
            func.avg(PerformanceMetric.value).label('avg_value'),
            func.min(PerformanceMetric.value).label('min_value'),
            func.max(PerformanceMetric.value).label('max_value'),
            func.sum(PerformanceMetric.value).label('sum_value'),
            func.count(PerformanceMetric.id).label('count')
        ).filter(
            PerformanceMetric.id.in_(query.with_entities(PerformanceMetric.id))
        ).group_by(
            'year', 'month', 'day', 'hour',
            PerformanceMetric.platform,
            PerformanceMetric.metric_type
        ).all()
        
        results = []
        for row in aggregated:
            hour_key = f"{row.year:04d}-{row.month:02d}-{row.day:02d}T{row.hour:02d}:00:00"
            results.append({
                'time_period': hour_key,
                'platform': row.platform,
                'metric_type': row.metric_type,
                'statistics': {
                    'avg': float(row.avg_value),
                    'min': float(row.min_value),
                    'max': float(row.max_value),
                    'sum': float(row.sum_value),
                    'count': row.count
                }
            })
        
        return results
    
    def _aggregate_daily(self, query, session) -> List[Dict[str, Any]]:
        """Aggregate metrics by day."""
        from sqlalchemy import cast, Date
        
        aggregated = session.query(
            cast(PerformanceMetric.recorded_at, Date).label('date'),
            PerformanceMetric.platform,
            PerformanceMetric.metric_type,
            func.avg(PerformanceMetric.value).label('avg_value'),
            func.min(PerformanceMetric.value).label('min_value'),
            func.max(PerformanceMetric.value).label('max_value'),
            func.sum(PerformanceMetric.value).label('sum_value'),
            func.count(PerformanceMetric.id).label('count'),
            func.stddev(PerformanceMetric.value).label('std_dev')
        ).filter(
            PerformanceMetric.id.in_(query.with_entities(PerformanceMetric.id))
        ).group_by(
            'date',
            PerformanceMetric.platform,
            PerformanceMetric.metric_type
        ).all()
        
        results = []
        for row in aggregated:
            results.append({
                'date': row.date.isoformat(),
                'platform': row.platform,
                'metric_type': row.metric_type,
                'statistics': {
                    'avg': float(row.avg_value),
                    'min': float(row.min_value),
                    'max': float(row.max_value),
                    'sum': float(row.sum_value),
                    'count': row.count,
                    'std_dev': float(row.std_dev) if row.std_dev else 0
                }
            })
        
        return results
    
    def _aggregate_weekly(self, query, session) -> List[Dict[str, Any]]:
        """Aggregate metrics by week."""
        from sqlalchemy import extract
        
        aggregated = session.query(
            extract('year', PerformanceMetric.recorded_at).label('year'),
            extract('week', PerformanceMetric.recorded_at).label('week'),
            PerformanceMetric.platform,
            PerformanceMetric.metric_type,
            func.avg(PerformanceMetric.value).label('avg_value'),
            func.min(PerformanceMetric.value).label('min_value'),
            func.max(PerformanceMetric.value).label('max_value'),
            func.sum(PerformanceMetric.value).label('sum_value'),
            func.count(PerformanceMetric.id).label('count')
        ).filter(
            PerformanceMetric.id.in_(query.with_entities(PerformanceMetric.id))
        ).group_by(
            'year', 'week',
            PerformanceMetric.platform,
            PerformanceMetric.metric_type
        ).all()
        
        results = []
        for row in aggregated:
            week_key = f"{row.year:04d}-W{row.week:02d}"
            results.append({
                'week': week_key,
                'platform': row.platform,
                'metric_type': row.metric_type,
                'statistics': {
                    'avg': float(row.avg_value),
                    'min': float(row.min_value),
                    'max': float(row.max_value),
                    'sum': float(row.sum_value),
                    'count': row.count
                }
            })
        
        return results
    
    def _aggregate_by_platform(self, query, session) -> List[Dict[str, Any]]:
        """Aggregate metrics by platform."""
        aggregated = session.query(
            PerformanceMetric.platform,
            PerformanceMetric.metric_type,
            func.avg(PerformanceMetric.value).label('avg_value'),
            func.min(PerformanceMetric.value).label('min_value'),
            func.max(PerformanceMetric.value).label('max_value'),
            func.sum(PerformanceMetric.value).label('sum_value'),
            func.count(PerformanceMetric.id).label('count')
        ).filter(
            PerformanceMetric.id.in_(query.with_entities(PerformanceMetric.id))
        ).group_by(
            PerformanceMetric.platform,
            PerformanceMetric.metric_type
        ).all()
        
        results = []
        for row in aggregated:
            results.append({
                'platform': row.platform,
                'metric_type': row.metric_type,
                'statistics': {
                    'avg': float(row.avg_value),
                    'min': float(row.min_value),
                    'max': float(row.max_value),
                    'sum': float(row.sum_value),
                    'count': row.count
                }
            })
        
        return results
    
    def _aggregate_by_metric(self, query, session) -> List[Dict[str, Any]]:
        """Aggregate by metric type."""
        aggregated = session.query(
            PerformanceMetric.metric_type,
            PerformanceMetric.platform,
            func.avg(PerformanceMetric.value).label('avg_value'),
            func.min(PerformanceMetric.value).label('min_value'),
            func.max(PerformanceMetric.value).label('max_value'),
            func.sum(PerformanceMetric.value).label('sum_value'),
            func.count(PerformanceMetric.id).label('count')
        ).filter(
            PerformanceMetric.id.in_(query.with_entities(PerformanceMetric.id))
        ).group_by(
            PerformanceMetric.metric_type,
            PerformanceMetric.platform
        ).all()
        
        results = []
        for row in aggregated:
            results.append({
                'metric_type': row.metric_type,
                'platform': row.platform,
                'statistics': {
                    'avg': float(row.avg_value),
                    'min': float(row.min_value),
                    'max': float(row.max_value),
                    'sum': float(row.sum_value),
                    'count': row.count
                }
            })
        
        return results
    
    def _aggregate_by_clip(self, query, session) -> List[Dict[str, Any]]:
        """Aggregate by video clip."""
        aggregated = session.query(
            PerformanceMetric.video_clip_id,
            PerformanceMetric.platform,
            PerformanceMetric.metric_type,
            func.avg(PerformanceMetric.value).label('avg_value'),
            func.min(PerformanceMetric.value).label('min_value'),
            func.max(PerformanceMetric.value).label('max_value'),
            func.sum(PerformanceMetric.value).label('sum_value'),
            func.count(PerformanceMetric.id).label('count')
        ).filter(
            PerformanceMetric.id.in_(query.with_entities(PerformanceMetric.id))
        ).group_by(
            PerformanceMetric.video_clip_id,
            PerformanceMetric.platform,
            PerformanceMetric.metric_type
        ).all()
        
        results = []
        for row in aggregated:
            results.append({
                'video_clip_id': row.video_clip_id,
                'platform': row.platform,
                'metric_type': row.metric_type,
                'statistics': {
                    'avg': float(row.avg_value),
                    'min': float(row.min_value),
                    'max': float(row.max_value),
                    'sum': float(row.sum_value),
                    'count': row.count
                }
            })
        
        return results
    
    def _store_aggregated_metrics(
        self,
        results: List[Dict[str, Any]],
        aggregation_type: AggregationType,
        session
    ) -> None:
        """Store aggregated metrics in database."""
        for result in results:
            try:
                # Create aggregation key based on type
                if aggregation_type in [AggregationType.HOURLY, AggregationType.DAILY, AggregationType.WEEKLY]:
                    agg_key = result.get('time_period') or result.get('date') or result.get('week')
                    metric_name = f"{result['platform']}_{result['metric_type']}"
                elif aggregation_type == AggregationType.PLATFORM:
                    agg_key = result['platform']
                    metric_name = result['metric_type']
                elif aggregation_type == AggregationType.METRIC:
                    agg_key = result['metric_type']
                    metric_name = result['platform']
                elif aggregation_type == AggregationType.CLIP:
                    agg_key = result['video_clip_id']
                    metric_name = f"{result['platform']}_{result['metric_type']}"
                else:
                    continue
                
                stats = result['statistics']
                
                # Check if aggregation already exists
                existing = session.query(AggregatedMetrics).filter_by(
                    aggregation_type=aggregation_type.value,
                    aggregation_key=agg_key,
                    metric_name=metric_name
                ).first()
                
                if existing:
                    # Update existing
                    existing.average_value = stats['avg']
                    existing.min_value = stats['min']
                    existing.max_value = stats['max']
                    existing.sum_value = stats['sum']
                    existing.count = stats['count']
                    existing.computed_at = datetime.utcnow()
                else:
                    # Create new
                    aggregated = AggregatedMetrics(
                        aggregation_type=aggregation_type.value,
                        aggregation_key=agg_key,
                        metric_name=metric_name,
                        average_value=stats['avg'],
                        min_value=stats['min'],
                        max_value=stats['max'],
                        sum_value=stats['sum'],
                        count=stats['count']
                    )
                    session.add(aggregated)
                
            except Exception as e:
                self.logger.warning(f"Failed to store aggregated metric: {e}")
        
        session.commit()
    
    def get_cached_aggregations(
        self,
        aggregation_type: AggregationType,
        aggregation_keys: Optional[List[str]] = None,
        metric_names: Optional[List[str]] = None,
        max_age_hours: int = 24
    ) -> List[Dict[str, Any]]:
        """Get cached aggregations from database.
        
        Args:
            aggregation_type: Type of aggregation
            aggregation_keys: Specific keys to retrieve
            metric_names: Specific metrics to retrieve
            max_age_hours: Maximum age of cached data
            
        Returns:
            List of cached aggregations
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
        
        with get_session() as session:
            query = session.query(AggregatedMetrics).filter(
                AggregatedMetrics.aggregation_type == aggregation_type.value,
                AggregatedMetrics.computed_at >= cutoff_time
            )
            
            if aggregation_keys:
                query = query.filter(
                    AggregatedMetrics.aggregation_key.in_(aggregation_keys)
                )
            if metric_names:
                query = query.filter(
                    AggregatedMetrics.metric_name.in_(metric_names)
                )
            
            results = []
            for agg in query.all():
                results.append({
                    'aggregation_key': agg.aggregation_key,
                    'metric_name': agg.metric_name,
                    'statistics': {
                        'avg': agg.average_value,
                        'min': agg.min_value,
                        'max': agg.max_value,
                        'sum': agg.sum_value,
                        'count': agg.count
                    },
                    'computed_at': agg.computed_at,
                    'age_hours': (datetime.utcnow() - agg.computed_at).total_seconds() / 3600
                })
            
            return results
    
    def aggregate_feedback_ratings(
        self,
        group_by: str = 'platform',
        min_ratings: int = 5
    ) -> Dict[str, Any]:
        """Aggregate feedback ratings.
        
        Args:
            group_by: 'platform', 'clip', 'user', 'template'
            min_ratings: Minimum ratings required
            
        Returns:
            Aggregated feedback data
        """
        with get_session() as session:
            if group_by == 'platform':
                # Join with video clips to get platform info
                aggregated = session.query(
                    PerformanceMetric.platform.label('group_key'),
                    func.avg(FeedbackEntry.rating).label('avg_rating'),
                    func.count(FeedbackEntry.id).label('rating_count'),
                    func.stddev(FeedbackEntry.rating).label('rating_std')
                ).join(
                    VideoClip,
                    FeedbackEntry.video_clip_id == VideoClip.id
                ).join(
                    PerformanceMetric,
                    PerformanceMetric.video_clip_id == VideoClip.id
                ).filter(
                    FeedbackEntry.rating.isnot(None)
                ).group_by(
                    PerformanceMetric.platform
                ).having(
                    func.count(FeedbackEntry.id) >= min_ratings
                ).all()
                
            elif group_by == 'clip':
                aggregated = session.query(
                    FeedbackEntry.video_clip_id.label('group_key'),
                    func.avg(FeedbackEntry.rating).label('avg_rating'),
                    func.count(FeedbackEntry.id).label('rating_count'),
                    func.stddev(FeedbackEntry.rating).label('rating_std')
                ).filter(
                    FeedbackEntry.rating.isnot(None)
                ).group_by(
                    FeedbackEntry.video_clip_id
                ).having(
                    func.count(FeedbackEntry.id) >= min_ratings
                ).all()
                
            elif group_by == 'user':
                aggregated = session.query(
                    FeedbackEntry.user_id.label('group_key'),
                    func.avg(FeedbackEntry.rating).label('avg_rating'),
                    func.count(FeedbackEntry.id).label('rating_count'),
                    func.stddev(FeedbackEntry.rating).label('rating_std')
                ).filter(
                    FeedbackEntry.rating.isnot(None),
                    FeedbackEntry.user_id.isnot(None)
                ).group_by(
                    FeedbackEntry.user_id
                ).having(
                    func.count(FeedbackEntry.id) >= min_ratings
                ).all()
                
            else:
                raise ValueError(f"Unknown group_by option: {group_by}")
            
            results = []
            for row in aggregated:
                results.append({
                    'group': row.group_key,
                    'average_rating': float(row.avg_rating),
                    'rating_count': row.rating_count,
                    'rating_std': float(row.rating_std) if row.rating_std else 0,
                    'confidence': self._calculate_confidence(
                        row.rating_count,
                        float(row.rating_std) if row.rating_std else 0
                    )
                })
            
            # Sort by average rating
            results.sort(key=lambda x: x['average_rating'], reverse=True)
            
            return {
                'group_by': group_by,
                'groups_analyzed': len(results),
                'results': results,
                'summary': self._summarize_ratings(results)
            }
    
    def _calculate_confidence(self, count: int, std_dev: float) -> float:
        """Calculate confidence score for ratings."""
        # Higher count and lower std dev = higher confidence
        count_factor = min(1.0, count / 100)  # Normalize to 0-1
        std_factor = 1 / (1 + std_dev)  # Lower std = higher factor
        
        return round(count_factor * std_factor, 3)
    
    def _summarize_ratings(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize rating aggregations."""
        if not results:
            return {'status': 'no_data'}
        
        ratings = [r['average_rating'] for r in results]
        
        return {
            'overall_average': float(np.mean(ratings)),
            'rating_range': {
                'min': float(np.min(ratings)),
                'max': float(np.max(ratings))
            },
            'top_rated': results[0] if results else None,
            'bottom_rated': results[-1] if results else None,
            'high_confidence_count': sum(1 for r in results if r['confidence'] > 0.7)
        }