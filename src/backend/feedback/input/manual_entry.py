"""
Manual entry interface for ad-hoc feedback and performance data.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import logging
from uuid import uuid4

from ..storage.database import get_session
from ..storage.schema import VideoClip, PerformanceMetric, FeedbackEntry
from ..core.validation import (
    validate_video_clip_id, validate_platform, validate_metric_type,
    validate_metrics_dict, sanitize_input
)
from ..processing.platform_mapping import PlatformMetricMapper

logger = logging.getLogger(__name__)


class ManualEntryInterface:
    """Interface for manual performance data and feedback entry."""
    
    def __init__(self):
        """Initialize manual entry interface."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.platform_mapper = PlatformMetricMapper()
    
    def add_performance_metric(
        self,
        video_clip_id: str,
        platform: str,
        metric_type: str,
        value: float,
        recorded_at: Optional[datetime] = None,
        normalize: bool = True
    ) -> Dict[str, Any]:
        """Add a single performance metric.
        
        Args:
            video_clip_id: ID of the video clip
            platform: Platform name
            metric_type: Type of metric
            value: Metric value
            recorded_at: When metric was recorded
            normalize: Whether to normalize the metric
            
        Returns:
            Result dictionary
        """
        # Validate inputs
        validate_video_clip_id(video_clip_id)
        validate_platform(platform)
        
        try:
            validate_metric_type(metric_type)
        except ValueError:
            self.logger.warning(f"Using custom metric type: {metric_type}")
        
        if value < 0:
            raise ValueError("Metric value must be non-negative")
        
        try:
            with get_session() as session:
                # Verify video clip exists
                video_clip = session.query(VideoClip).filter_by(id=video_clip_id).first()
                if not video_clip:
                    raise ValueError(f"Video clip {video_clip_id} not found")
                
                # Normalize if requested
                normalized_value = None
                if normalize:
                    _, normalized_value, _ = self.platform_mapper.map_metric(
                        platform, metric_type, value
                    )
                
                # Create metric
                metric = PerformanceMetric(
                    video_clip_id=video_clip_id,
                    platform=platform.lower(),
                    metric_type=metric_type.lower(),
                    value=value,
                    is_normalized=normalize,
                    normalized_value=normalized_value,
                    recorded_at=recorded_at or datetime.utcnow()
                )
                
                session.add(metric)
                session.commit()
                
                self.logger.info(
                    f"Added {platform} {metric_type}: {value} for clip {video_clip_id}"
                )
                
                return {
                    'status': 'success',
                    'metric_id': metric.id,
                    'message': 'Performance metric added successfully',
                    'normalized_value': normalized_value
                }
                
        except Exception as e:
            self.logger.error(f"Error adding performance metric: {e}")
            raise
    
    def add_multiple_metrics(
        self,
        video_clip_id: str,
        platform: str,
        metrics: Dict[str, float],
        recorded_at: Optional[datetime] = None,
        normalize: bool = True
    ) -> Dict[str, Any]:
        """Add multiple performance metrics at once.
        
        Args:
            video_clip_id: ID of the video clip
            platform: Platform name
            metrics: Dictionary of metric_type -> value
            recorded_at: When metrics were recorded
            normalize: Whether to normalize metrics
            
        Returns:
            Result dictionary
        """
        # Validate inputs
        validate_video_clip_id(video_clip_id)
        validate_platform(platform)
        validate_metrics_dict(metrics)
        
        results = {
            'total': len(metrics),
            'successful': 0,
            'failed': 0,
            'metrics': []
        }
        
        for metric_type, value in metrics.items():
            try:
                result = self.add_performance_metric(
                    video_clip_id=video_clip_id,
                    platform=platform,
                    metric_type=metric_type,
                    value=value,
                    recorded_at=recorded_at,
                    normalize=normalize
                )
                results['successful'] += 1
                results['metrics'].append({
                    'metric_type': metric_type,
                    'metric_id': result['metric_id'],
                    'normalized_value': result.get('normalized_value')
                })
            except Exception as e:
                results['failed'] += 1
                self.logger.warning(f"Failed to add {metric_type}: {e}")
        
        return results
    
    def add_custom_feedback(
        self,
        video_clip_id: str,
        feedback_data: Dict[str, Any],
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Add custom feedback with flexible structure.
        
        Args:
            video_clip_id: ID of the video clip
            feedback_data: Custom feedback data
            user_id: Optional user identifier
            
        Returns:
            Result dictionary
        """
        validate_video_clip_id(video_clip_id)
        
        try:
            with get_session() as session:
                # Verify video clip exists
                video_clip = session.query(VideoClip).filter_by(id=video_clip_id).first()
                if not video_clip:
                    raise ValueError(f"Video clip {video_clip_id} not found")
                
                # Extract rating if present
                rating = None
                if 'rating' in feedback_data:
                    try:
                        rating = int(feedback_data['rating'])
                        if rating < 1 or rating > 10:
                            rating = None
                    except (ValueError, TypeError):
                        pass
                
                # Extract comments if present
                comments = None
                if 'comments' in feedback_data:
                    comments = sanitize_input(str(feedback_data['comments']))
                
                # Extract tags if present
                tags = None
                if 'tags' in feedback_data and isinstance(feedback_data['tags'], list):
                    tags = feedback_data['tags']
                
                # Create feedback entry
                feedback = FeedbackEntry(
                    video_clip_id=video_clip_id,
                    rating=rating,
                    feedback_type='manual_entry',
                    user_id=user_id,
                    comments=comments,
                    tags=tags,
                    metrics=feedback_data
                )
                
                session.add(feedback)
                session.commit()
                
                self.logger.info(f"Added custom feedback for clip {video_clip_id}")
                
                return {
                    'status': 'success',
                    'feedback_id': feedback.id,
                    'message': 'Custom feedback added successfully'
                }
                
        except Exception as e:
            self.logger.error(f"Error adding custom feedback: {e}")
            raise
    
    def update_metric(
        self,
        metric_id: int,
        new_value: float,
        recalculate_normalized: bool = True
    ) -> Dict[str, Any]:
        """Update an existing performance metric.
        
        Args:
            metric_id: ID of the metric to update
            new_value: New metric value
            recalculate_normalized: Whether to recalculate normalized value
            
        Returns:
            Result dictionary
        """
        if new_value < 0:
            raise ValueError("Metric value must be non-negative")
        
        try:
            with get_session() as session:
                metric = session.query(PerformanceMetric).filter_by(id=metric_id).first()
                if not metric:
                    raise ValueError(f"Metric {metric_id} not found")
                
                old_value = metric.value
                metric.value = new_value
                
                # Recalculate normalized value if requested
                if recalculate_normalized and metric.is_normalized:
                    _, normalized_value, _ = self.platform_mapper.map_metric(
                        metric.platform, metric.metric_type, new_value
                    )
                    metric.normalized_value = normalized_value
                
                session.commit()
                
                self.logger.info(
                    f"Updated metric {metric_id}: {old_value} -> {new_value}"
                )
                
                return {
                    'status': 'success',
                    'metric_id': metric_id,
                    'old_value': old_value,
                    'new_value': new_value,
                    'normalized_value': metric.normalized_value
                }
                
        except Exception as e:
            self.logger.error(f"Error updating metric: {e}")
            raise
    
    def delete_metric(self, metric_id: int) -> Dict[str, Any]:
        """Delete a performance metric.
        
        Args:
            metric_id: ID of the metric to delete
            
        Returns:
            Result dictionary
        """
        try:
            with get_session() as session:
                metric = session.query(PerformanceMetric).filter_by(id=metric_id).first()
                if not metric:
                    raise ValueError(f"Metric {metric_id} not found")
                
                session.delete(metric)
                session.commit()
                
                self.logger.info(f"Deleted metric {metric_id}")
                
                return {
                    'status': 'success',
                    'message': 'Metric deleted successfully'
                }
                
        except Exception as e:
            self.logger.error(f"Error deleting metric: {e}")
            raise
    
    def get_video_metrics(
        self,
        video_clip_id: str,
        platform: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """Get all metrics for a video clip.
        
        Args:
            video_clip_id: ID of the video clip
            platform: Optional platform filter
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            List of metric dictionaries
        """
        validate_video_clip_id(video_clip_id)
        
        try:
            with get_session() as session:
                query = session.query(PerformanceMetric).filter(
                    PerformanceMetric.video_clip_id == video_clip_id
                )
                
                if platform:
                    query = query.filter(PerformanceMetric.platform == platform.lower())
                if start_date:
                    query = query.filter(PerformanceMetric.recorded_at >= start_date)
                if end_date:
                    query = query.filter(PerformanceMetric.recorded_at <= end_date)
                
                metrics = []
                for metric in query.order_by(PerformanceMetric.recorded_at.desc()):
                    metrics.append({
                        'id': metric.id,
                        'platform': metric.platform,
                        'metric_type': metric.metric_type,
                        'value': metric.value,
                        'normalized_value': metric.normalized_value,
                        'recorded_at': metric.recorded_at.isoformat()
                    })
                
                return metrics
                
        except Exception as e:
            self.logger.error(f"Error getting video metrics: {e}")
            raise