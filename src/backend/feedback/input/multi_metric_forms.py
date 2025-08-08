"""
Multi-metric feedback forms for detailed performance evaluation.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import logging
from uuid import uuid4

from ..storage.database import get_session
from ..storage.schema import FeedbackEntry, VideoClip
from ..core.validation import validate_video_clip_id, validate_metrics_dict, sanitize_input

logger = logging.getLogger(__name__)


class MetricFormTemplate:
    """Template for creating custom metric forms."""
    
    def __init__(self, name: str, metrics: List[Dict[str, Any]]):
        """Initialize a metric form template.
        
        Args:
            name: Template name
            metrics: List of metric definitions with:
                - name: str (metric name)
                - type: str (rating, score, percentage)
                - min_value: float
                - max_value: float
                - required: bool
                - description: str
        """
        self.name = name
        self.metrics = metrics
        self._validate_template()
    
    def _validate_template(self):
        """Validate template structure."""
        if not self.metrics:
            raise ValueError("Template must have at least one metric")
        
        for metric in self.metrics:
            if 'name' not in metric or 'type' not in metric:
                raise ValueError("Each metric must have 'name' and 'type'")
            
            if metric['type'] not in ['rating', 'score', 'percentage']:
                raise ValueError(f"Invalid metric type: {metric['type']}")


class MultiMetricForms:
    """Interface for multi-metric feedback collection."""
    
    # Predefined templates
    ENGAGEMENT_TEMPLATE = MetricFormTemplate(
        "engagement",
        [
            {
                'name': 'virality_potential',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'How likely is this to go viral?'
            },
            {
                'name': 'audience_engagement',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'Expected audience engagement level'
            },
            {
                'name': 'shareability',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'How shareable is this content?'
            },
            {
                'name': 'hook_strength',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'Strength of the opening hook'
            },
            {
                'name': 'retention_score',
                'type': 'percentage',
                'min_value': 0,
                'max_value': 100,
                'required': False,
                'description': 'Expected viewer retention percentage'
            }
        ]
    )
    
    QUALITY_TEMPLATE = MetricFormTemplate(
        "quality",
        [
            {
                'name': 'video_quality',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'Overall video quality'
            },
            {
                'name': 'audio_quality',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'Audio clarity and quality'
            },
            {
                'name': 'editing_quality',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'Quality of cuts and transitions'
            },
            {
                'name': 'pacing',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'Pacing and flow of content'
            },
            {
                'name': 'technical_score',
                'type': 'score',
                'min_value': 0,
                'max_value': 100,
                'required': False,
                'description': 'Overall technical score'
            }
        ]
    )
    
    PLATFORM_SPECIFIC_TEMPLATE = MetricFormTemplate(
        "platform_specific",
        [
            {
                'name': 'platform_fit',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'How well does this fit the platform?'
            },
            {
                'name': 'trend_alignment',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'Alignment with current trends'
            },
            {
                'name': 'format_optimization',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': True,
                'description': 'Format optimization for platform'
            },
            {
                'name': 'timing_relevance',
                'type': 'rating',
                'min_value': 1,
                'max_value': 10,
                'required': False,
                'description': 'Timing and relevance'
            }
        ]
    )
    
    def __init__(self):
        """Initialize the multi-metric forms interface."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.templates = {
            'engagement': self.ENGAGEMENT_TEMPLATE,
            'quality': self.QUALITY_TEMPLATE,
            'platform_specific': self.PLATFORM_SPECIFIC_TEMPLATE
        }
    
    def submit_multi_metric_feedback(
        self,
        video_clip_id: str,
        template_name: str,
        metrics: Dict[str, float],
        user_id: Optional[str] = None,
        comments: Optional[str] = None,
        tags: Optional[List[str]] = None,
        custom_fields: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Submit multi-metric feedback using a template.
        
        Args:
            video_clip_id: ID of the video clip
            template_name: Name of the template to use
            metrics: Dictionary of metric values
            user_id: Optional user identifier
            comments: Optional feedback comments
            tags: Optional list of tags
            custom_fields: Optional custom fields
            
        Returns:
            Dict containing feedback ID and submission status
        """
        # Validate inputs
        validate_video_clip_id(video_clip_id)
        
        if template_name not in self.templates:
            raise ValueError(f"Unknown template: {template_name}")
        
        template = self.templates[template_name]
        
        # Validate metrics against template
        self._validate_metrics_against_template(metrics, template)
        
        try:
            with get_session() as session:
                # Verify video clip exists
                video_clip = session.query(VideoClip).filter_by(id=video_clip_id).first()
                if not video_clip:
                    raise ValueError(f"Video clip {video_clip_id} not found")
                
                # Prepare metrics data
                all_metrics = metrics.copy()
                if custom_fields:
                    all_metrics.update(custom_fields)
                
                # Calculate overall score
                overall_score = self._calculate_overall_score(metrics, template)
                all_metrics['overall_score'] = overall_score
                all_metrics['template_used'] = template_name
                
                # Create feedback entry
                feedback = FeedbackEntry(
                    video_clip_id=video_clip_id,
                    rating=int(overall_score),  # Convert to 1-10 scale
                    feedback_type='detailed_form',
                    user_id=user_id,
                    comments=sanitize_input(comments) if comments else None,
                    tags=tags,
                    metrics=all_metrics
                )
                
                session.add(feedback)
                session.commit()
                
                self.logger.info(
                    f"Multi-metric feedback submitted for clip {video_clip_id} "
                    f"using template {template_name}"
                )
                
                return {
                    'feedback_id': feedback.id,
                    'status': 'success',
                    'message': 'Multi-metric feedback submitted successfully',
                    'overall_score': overall_score,
                    'template': template_name,
                    'video_clip_id': video_clip_id
                }
                
        except Exception as e:
            self.logger.error(f"Error submitting multi-metric feedback: {e}")
            raise
    
    def _validate_metrics_against_template(
        self,
        metrics: Dict[str, float],
        template: MetricFormTemplate
    ) -> None:
        """Validate metrics against template requirements."""
        # Check required metrics
        for metric_def in template.metrics:
            if metric_def['required'] and metric_def['name'] not in metrics:
                raise ValueError(f"Required metric missing: {metric_def['name']}")
            
            if metric_def['name'] in metrics:
                value = metrics[metric_def['name']]
                
                # Validate value type
                if not isinstance(value, (int, float)):
                    raise ValueError(
                        f"Metric {metric_def['name']} must be numeric, got {type(value).__name__}"
                    )
                
                # Validate range
                if value < metric_def['min_value'] or value > metric_def['max_value']:
                    raise ValueError(
                        f"Metric {metric_def['name']} must be between "
                        f"{metric_def['min_value']} and {metric_def['max_value']}, got {value}"
                    )
    
    def _calculate_overall_score(
        self,
        metrics: Dict[str, float],
        template: MetricFormTemplate
    ) -> float:
        """Calculate overall score from metrics."""
        scores = []
        
        for metric_def in template.metrics:
            if metric_def['name'] in metrics and metric_def['required']:
                value = metrics[metric_def['name']]
                
                # Normalize to 0-10 scale
                min_val = metric_def['min_value']
                max_val = metric_def['max_value']
                normalized = ((value - min_val) / (max_val - min_val)) * 10
                
                scores.append(normalized)
        
        if not scores:
            return 5.0  # Default middle score
        
        return round(sum(scores) / len(scores), 1)
    
    def create_custom_template(
        self,
        name: str,
        metrics: List[Dict[str, Any]]
    ) -> MetricFormTemplate:
        """Create a custom metric form template.
        
        Args:
            name: Template name
            metrics: List of metric definitions
            
        Returns:
            Created template
        """
        template = MetricFormTemplate(name, metrics)
        self.templates[name] = template
        
        self.logger.info(f"Created custom template: {name}")
        return template
    
    def get_template(self, name: str) -> Optional[MetricFormTemplate]:
        """Get a template by name."""
        return self.templates.get(name)
    
    def list_templates(self) -> List[str]:
        """List all available template names."""
        return list(self.templates.keys())