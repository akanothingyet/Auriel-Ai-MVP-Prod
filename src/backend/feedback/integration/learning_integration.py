"""
Feedback-to-learning integration layer.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import logging
import json
from pathlib import Path
import numpy as np

from ...agents.ai_ml.learning.continuous_learner import ContinuousLearner
from ...agents.ai_ml.patterns.pattern_database import PatternDatabase
from ...agents.ai_ml.features.feature_store import FeatureStore
from ..storage.database import get_session
from ..storage.schema import PerformanceMetric, FeedbackEntry, VideoClip, TriggerEvent
from ..analytics.pattern_correlation import PatternCorrelator
from ..processing.aggregation import FeedbackAggregator

logger = logging.getLogger(__name__)


class FeedbackLearningIntegration:
    """Integrates feedback system with ML learning components."""
    
    def __init__(self, ml_config_path: Optional[Path] = None):
        """Initialize integration layer.
        
        Args:
            ml_config_path: Path to ML configuration
        """
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Initialize ML components
        self.continuous_learner = ContinuousLearner()
        self.pattern_db = PatternDatabase()
        self.feature_store = FeatureStore()
        
        # Initialize feedback components
        self.pattern_correlator = PatternCorrelator()
        self.aggregator = FeedbackAggregator()
        
        # Training data cache
        self._training_cache = {
            'last_update': None,
            'data': None
        }
    
    def prepare_training_data(
        self,
        min_feedback_count: int = 10,
        time_window_days: int = 30,
        platforms: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Prepare training data from feedback.
        
        Args:
            min_feedback_count: Minimum feedback entries per clip
            time_window_days: Time window for data collection
            platforms: Filter by platforms
            
        Returns:
            Training data dictionary
        """
        cutoff_date = datetime.utcnow() - timedelta(days=time_window_days)
        
        with get_session() as session:
            # Get clips with sufficient feedback
            query = session.query(
                VideoClip.id,
                VideoClip.processing_params,
                func.avg(FeedbackEntry.rating).label('avg_rating'),
                func.count(FeedbackEntry.id).label('feedback_count')
            ).join(
                FeedbackEntry
            ).filter(
                FeedbackEntry.created_at >= cutoff_date
            ).group_by(
                VideoClip.id
            ).having(
                func.count(FeedbackEntry.id) >= min_feedback_count
            )
            
            clips_with_feedback = query.all()
            
            if not clips_with_feedback:
                return {
                    'status': 'insufficient_data',
                    'clips': 0
                }
            
            # Prepare training samples
            training_samples = []
            
            for clip_id, processing_params, avg_rating, feedback_count in clips_with_feedback:
                # Get performance metrics
                metrics_query = session.query(
                    PerformanceMetric.platform,
                    PerformanceMetric.metric_type,
                    func.avg(PerformanceMetric.normalized_value).label('avg_normalized')
                ).filter(
                    PerformanceMetric.video_clip_id == clip_id,
                    PerformanceMetric.is_normalized == True
                )
                
                if platforms:
                    metrics_query = metrics_query.filter(
                        PerformanceMetric.platform.in_(platforms)
                    )
                
                metrics = metrics_query.group_by(
                    PerformanceMetric.platform,
                    PerformanceMetric.metric_type
                ).all()
                
                if not metrics:
                    continue
                
                # Create feature vector
                features = {}
                
                # Add processing parameters as features
                if processing_params:
                    for key, value in processing_params.items():
                        if isinstance(value, (int, float)):
                            features[f'param_{key}'] = value
                
                # Add performance metrics as features
                for platform, metric_type, avg_value in metrics:
                    features[f'{platform}_{metric_type}'] = avg_value or 0.0
                
                # Create training sample
                sample = {
                    'clip_id': clip_id,
                    'features': features,
                    'target': float(avg_rating),
                    'feedback_count': feedback_count,
                    'metadata': {
                        'platforms': list(set(m[0] for m in metrics))
                    }
                }
                
                training_samples.append(sample)
            
            # Cache training data
            self._training_cache = {
                'last_update': datetime.utcnow(),
                'data': training_samples
            }
            
            return {
                'status': 'success',
                'samples': len(training_samples),
                'feature_count': len(training_samples[0]['features']) if training_samples else 0,
                'platforms': list(set(
                    platform 
                    for sample in training_samples 
                    for platform in sample['metadata']['platforms']
                )),
                'training_data': training_samples
            }
    
    def extract_success_patterns(
        self,
        success_threshold_percentile: float = 80,
        min_samples: int = 20
    ) -> Dict[str, Any]:
        """Extract patterns from successful content.
        
        Args:
            success_threshold_percentile: Percentile for success
            min_samples: Minimum samples required
            
        Returns:
            Extracted patterns
        """
        # Use pattern correlator to find success patterns
        success_analysis = self.pattern_correlator.find_success_patterns(
            success_metric='views',
            success_threshold_percentile=success_threshold_percentile,
            min_correlation=0.3
        )
        
        if success_analysis['status'] == 'no_success_data':
            return success_analysis
        
        # Extract patterns for ML
        patterns = []
        
        for pattern_info in success_analysis['top_patterns']:
            pattern = {
                'pattern_id': f"{pattern_info['platform']}_{pattern_info['metric_type']}",
                'pattern_type': 'success_correlation',
                'platform': pattern_info['platform'],
                'metric_type': pattern_info['metric_type'],
                'importance': pattern_info['pattern_strength'],
                'target_value': pattern_info['successful_mean'],
                'effect_size': pattern_info['effect_size'],
                'metadata': {
                    'p_value': pattern_info['p_value'],
                    'is_significant': pattern_info['is_significant'],
                    'recommendation': pattern_info['recommendation']
                }
            }
            
            patterns.append(pattern)
        
        # Store patterns in ML pattern database
        stored_count = 0
        for pattern in patterns:
            try:
                self.pattern_db.add_pattern(
                    pattern_type=pattern['pattern_type'],
                    pattern_data=pattern,
                    confidence=pattern['importance']
                )
                stored_count += 1
            except Exception as e:
                self.logger.warning(f"Failed to store pattern: {e}")
        
        return {
            'status': 'success',
            'patterns_extracted': len(patterns),
            'patterns_stored': stored_count,
            'top_patterns': patterns[:10],
            'success_threshold': success_analysis['success_threshold'],
            'clips_analyzed': success_analysis['total_clips']
        }
    
    def trigger_learning_cycle(
        self,
        trigger_reason: str,
        trigger_event_id: Optional[int] = None,
        force_retrain: bool = False
    ) -> Dict[str, Any]:
        """Trigger a learning cycle based on feedback.
        
        Args:
            trigger_reason: Reason for triggering
            trigger_event_id: Associated trigger event ID
            force_retrain: Force full retraining
            
        Returns:
            Learning cycle results
        """
        try:
            # Prepare training data
            training_data = self.prepare_training_data()
            
            if training_data['status'] != 'success':
                return {
                    'status': 'failed',
                    'reason': 'insufficient_training_data',
                    'details': training_data
                }
            
            # Extract features for ML
            feature_data = self._prepare_ml_features(training_data['training_data'])
            
            # Trigger continuous learning
            learning_results = self.continuous_learner.trigger_retraining(
                reason=trigger_reason,
                training_data=feature_data,
                force_full_retrain=force_retrain
            )
            
            # Update trigger event if provided
            if trigger_event_id:
                self._update_trigger_event(
                    trigger_event_id,
                    'completed' if learning_results['status'] == 'success' else 'failed'
                )
            
            # Extract and store new patterns
            if learning_results['status'] == 'success':
                pattern_results = self.extract_success_patterns()
                learning_results['patterns'] = pattern_results
            
            return learning_results
            
        except Exception as e:
            self.logger.error(f"Learning cycle failed: {e}")
            
            if trigger_event_id:
                self._update_trigger_event(trigger_event_id, 'failed')
            
            return {
                'status': 'failed',
                'reason': 'exception',
                'error': str(e)
            }
    
    def _prepare_ml_features(
        self,
        training_samples: List[Dict[str, Any]]
    ) -> Dict[str, np.ndarray]:
        """Prepare features for ML training.
        
        Args:
            training_samples: Raw training samples
            
        Returns:
            Feature arrays for ML
        """
        if not training_samples:
            return {
                'features': np.array([]),
                'targets': np.array([]),
                'weights': np.array([])
            }
        
        # Get all feature names
        all_features = set()
        for sample in training_samples:
            all_features.update(sample['features'].keys())
        
        feature_names = sorted(all_features)
        
        # Create feature matrix
        n_samples = len(training_samples)
        n_features = len(feature_names)
        
        features = np.zeros((n_samples, n_features))
        targets = np.zeros(n_samples)
        weights = np.zeros(n_samples)
        
        for i, sample in enumerate(training_samples):
            # Fill feature values
            for j, feature_name in enumerate(feature_names):
                features[i, j] = sample['features'].get(feature_name, 0.0)
            
            # Set target (rating)
            targets[i] = sample['target']
            
            # Set weight based on feedback count
            weights[i] = np.log1p(sample['feedback_count'])
        
        # Normalize weights
        if weights.sum() > 0:
            weights = weights / weights.sum() * len(weights)
        
        return {
            'features': features,
            'targets': targets,
            'weights': weights,
            'feature_names': feature_names,
            'n_samples': n_samples
        }
    
    def _update_trigger_event(
        self,
        event_id: int,
        status: str
    ) -> None:
        """Update trigger event status."""
        try:
            with get_session() as session:
                event = session.query(TriggerEvent).filter_by(id=event_id).first()
                if event:
                    event.status = status
                    session.commit()
        except Exception as e:
            self.logger.error(f"Failed to update trigger event: {e}")
    
    def get_learning_insights(
        self,
        time_window_days: int = 30
    ) -> Dict[str, Any]:
        """Get insights about learning from feedback.
        
        Args:
            time_window_days: Time window for analysis
            
        Returns:
            Learning insights
        """
        insights = {
            'feedback_coverage': self._analyze_feedback_coverage(),
            'pattern_evolution': self._analyze_pattern_evolution(time_window_days),
            'learning_effectiveness': self._analyze_learning_effectiveness(),
            'recommendations': []
        }
        
        # Generate recommendations
        if insights['feedback_coverage']['coverage_percentage'] < 50:
            insights['recommendations'].append(
                "Increase feedback collection - only {}% of clips have feedback".format(
                    insights['feedback_coverage']['coverage_percentage']
                )
            )
        
        if insights['pattern_evolution']['emerging_patterns']:
            insights['recommendations'].append(
                "New patterns detected: {}".format(
                    ', '.join(p['pattern_id'] for p in insights['pattern_evolution']['emerging_patterns'][:3])
                )
            )
        
        if insights['learning_effectiveness']['improvement_rate'] < 0:
            insights['recommendations'].append(
                "Model performance declining - consider full retraining"
            )
        
        return insights
    
    def _analyze_feedback_coverage(self) -> Dict[str, Any]:
        """Analyze feedback coverage across clips."""
        with get_session() as session:
            total_clips = session.query(func.count(VideoClip.id)).scalar()
            clips_with_feedback = session.query(
                func.count(func.distinct(FeedbackEntry.video_clip_id))
            ).scalar()
            
            # Platform coverage
            platform_coverage = session.query(
                PerformanceMetric.platform,
                func.count(func.distinct(PerformanceMetric.video_clip_id))
            ).group_by(
                PerformanceMetric.platform
            ).all()
            
            return {
                'total_clips': total_clips,
                'clips_with_feedback': clips_with_feedback,
                'coverage_percentage': round(
                    clips_with_feedback / total_clips * 100 if total_clips > 0 else 0,
                    1
                ),
                'platform_coverage': {
                    platform: count 
                    for platform, count in platform_coverage
                }
            }
    
    def _analyze_pattern_evolution(
        self,
        time_window_days: int
    ) -> Dict[str, Any]:
        """Analyze how patterns evolve over time."""
        # This would integrate with the ML pattern database
        # For now, return a simplified version
        
        recent_patterns = self.pattern_db.search_patterns(
            min_confidence=0.7,
            limit=20
        )
        
        return {
            'total_patterns': len(recent_patterns),
            'high_confidence_patterns': sum(
                1 for p in recent_patterns 
                if p.get('confidence', 0) > 0.8
            ),
            'emerging_patterns': [
                p for p in recent_patterns
                if p.get('first_seen', datetime.min) > datetime.utcnow() - timedelta(days=7)
            ][:5]
        }
    
    def _analyze_learning_effectiveness(self) -> Dict[str, Any]:
        """Analyze effectiveness of learning cycles."""
        # This would track model performance over time
        # For now, return a simplified version
        
        return {
            'learning_cycles_completed': 0,  # Would come from ML system
            'average_improvement': 0.0,
            'improvement_rate': 0.0,
            'last_learning_date': None
        }
    
    def export_training_dataset(
        self,
        output_path: Path,
        format: str = 'json'
    ) -> Dict[str, Any]:
        """Export training dataset for offline analysis.
        
        Args:
            output_path: Output file path
            format: 'json' or 'numpy'
            
        Returns:
            Export results
        """
        # Prepare fresh training data
        training_data = self.prepare_training_data()
        
        if training_data['status'] != 'success':
            return training_data
        
        try:
            if format == 'json':
                # Export as JSON
                with open(output_path, 'w') as f:
                    json.dump(training_data, f, indent=2, default=str)
                    
            elif format == 'numpy':
                # Export as numpy arrays
                ml_features = self._prepare_ml_features(training_data['training_data'])
                np.savez(
                    output_path,
                    features=ml_features['features'],
                    targets=ml_features['targets'],
                    weights=ml_features['weights'],
                    feature_names=ml_features['feature_names']
                )
            else:
                raise ValueError(f"Unknown format: {format}")
            
            return {
                'status': 'success',
                'output_path': str(output_path),
                'samples_exported': training_data['samples'],
                'format': format
            }
            
        except Exception as e:
            self.logger.error(f"Export failed: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }


# Import sqlalchemy func
from sqlalchemy import func