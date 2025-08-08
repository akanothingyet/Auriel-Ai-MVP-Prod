"""
Failure Analyzer
================

Analyzes patterns that lead to content failure and identifies common pitfalls.
"""

from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from collections import defaultdict
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import torch
from datetime import datetime, timedelta

from ..features.feature_vector import FeatureVector
from ..features.engagement_predictor import EngagementMetrics
import logging

logger = logging.getLogger(__name__)


class FailureAnalyzer:
    """Analyzes failure patterns in content to identify common pitfalls."""
    
    def __init__(self):
        """Initialize failure analyzer."""
        self.failure_patterns = {}
        self.error_categories = {
            'poor_hook': 'Failed to capture attention in first 3 seconds',
            'low_quality': 'Technical quality issues (video/audio)',
            'pacing_issues': 'Poor pacing or rhythm',
            'engagement_drop': 'Significant viewer drop-off',
            'emotional_mismatch': "Emotional tone doesn't match content",
            'platform_mismatch': "Content doesn't fit platform expectations",
            'timing_failure': 'Poor upload timing',
            'oversaturation': 'Content type is oversaturated',
            'audience_mismatch': 'Wrong target audience',
            'technical_errors': 'Processing or rendering errors'
        }
        
        self.failure_thresholds = {
            'critical': 0.1,  # <10% engagement
            'severe': 0.2,    # <20% engagement
            'moderate': 0.3,  # <30% engagement
            'minor': 0.4      # <40% engagement
        }
        
        # Failure pattern clustering
        self.failure_clusters = {}
        self.cluster_model = None
    
    def analyze_failure(self, 
                       features: Dict[str, np.ndarray],
                       metrics: EngagementMetrics,
                       content_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Analyze what caused content to fail.
        
        Args:
            features: Dictionary of feature arrays
            metrics: Engagement metrics
            content_metadata: Optional metadata about content
            
        Returns:
            Failure analysis results
        """
        # Calculate failure severity
        failure_severity = self._calculate_failure_severity(metrics)
        
        # Identify failure factors
        failure_factors = self._identify_failure_factors(features, metrics)
        
        # Categorize error types
        error_types = self._categorize_errors(features, metrics, failure_factors)
        
        # Extract failure patterns
        failure_patterns = self._extract_failure_patterns(features, failure_severity)
        
        analysis = {
            'failure_severity': failure_severity,
            'failure_level': self._get_failure_level(failure_severity),
            'failure_factors': failure_factors,
            'error_types': error_types,
            'failure_patterns': failure_patterns,
            'metrics_breakdown': {
                'view_completion': metrics.view_completion_rate,
                'engagement_rate': metrics.engagement_score,
                'drop_off_rate': 1.0 - metrics.view_completion_rate,
                'share_rate': metrics.share_rate
            }
        }
        
        # Add metadata analysis if available
        if content_metadata:
            analysis['metadata_insights'] = self._analyze_failure_metadata(
                content_metadata, failure_severity
            )
        
        # Store failure pattern for learning
        if failure_severity > self.failure_thresholds['moderate']:
            self._store_failure_pattern(features, metrics, analysis)
        
        # Generate recommendations
        analysis['recommendations'] = self._generate_recommendations(
            error_types, failure_factors
        )
        
        return analysis
    
    def _calculate_failure_severity(self, metrics: EngagementMetrics) -> float:
        """Calculate failure severity score (1.0 = complete failure)."""
        # Invert success metrics
        weights = {
            'view_completion_rate': 0.3,
            'engagement_score': 0.3,
            'viral_potential': 0.2,
            'share_rate': 0.1,
            'like_rate': 0.1
        }
        
        severity = 0.0
        for metric, weight in weights.items():
            value = getattr(metrics, metric, 0.0)
            # Invert the metric (1 - value) to get failure score
            severity += (1.0 - value) * weight
        
        return min(1.0, severity)
    
    def _get_failure_level(self, severity: float) -> str:
        """Get failure level based on severity."""
        # Invert thresholds for failure levels
        for level, threshold in sorted(self.failure_thresholds.items(), 
                                     key=lambda x: x[1]):
            if severity >= (1.0 - threshold):
                return level
        return 'minor'
    
    def _identify_failure_factors(self, 
                                features: Dict[str, np.ndarray],
                                metrics: EngagementMetrics) -> List[Dict[str, Any]]:
        """Identify factors that contributed to failure."""
        factors = []
        
        # Check hook failure (first 3 seconds)
        if metrics.first_3s_retention < 0.5:
            factors.append({
                'type': 'hook_failure',
                'severity': 1.0 - metrics.first_3s_retention,
                'description': 'Failed to capture attention in opening',
                'metric': 'first_3s_retention',
                'value': metrics.first_3s_retention
            })
        
        # Check engagement drop
        if metrics.engagement_score < 0.3:
            factors.append({
                'type': 'low_engagement',
                'severity': 1.0 - metrics.engagement_score,
                'description': 'Overall engagement below threshold',
                'metric': 'engagement_score',
                'value': metrics.engagement_score
            })
        
        # Check view completion
        if metrics.view_completion_rate < 0.3:
            factors.append({
                'type': 'high_drop_off',
                'severity': 1.0 - metrics.view_completion_rate,
                'description': 'Viewers not completing content',
                'metric': 'view_completion_rate',
                'value': metrics.view_completion_rate
            })
        
        # Visual quality issues
        if 'visual_features' in features:
            visual_quality = self._assess_visual_quality(features['visual_features'])
            if visual_quality < 0.4:
                factors.append({
                    'type': 'visual_quality',
                    'severity': 1.0 - visual_quality,
                    'description': 'Poor visual quality detected',
                    'details': {
                        'blur_score': visual_quality,
                        'consistency': np.std(features['visual_features'])
                    }
                })
        
        # Audio quality issues
        if 'audio_features' in features:
            audio_quality = self._assess_audio_quality(features['audio_features'])
            if audio_quality < 0.4:
                factors.append({
                    'type': 'audio_quality',
                    'severity': 1.0 - audio_quality,
                    'description': 'Poor audio quality detected',
                    'details': {
                        'clarity_score': audio_quality,
                        'noise_level': np.std(features['audio_features'])
                    }
                })
        
        # Sort by severity
        factors.sort(key=lambda x: x['severity'], reverse=True)
        
        return factors
    
    def _assess_visual_quality(self, visual_features: np.ndarray) -> float:
        """Assess visual quality from features."""
        # Simple heuristic based on feature statistics
        # In practice, this would use trained quality assessment models
        
        # Check for low variance (potentially blurry or static)
        variance = np.var(visual_features)
        if variance < 0.1:
            return 0.3
        
        # Check for extreme values (over/under exposure)
        extreme_ratio = np.sum((visual_features < 0.1) | (visual_features > 0.9)) / visual_features.size
        if extreme_ratio > 0.3:
            return 0.4
        
        # Default quality score
        return 0.5 + min(0.5, variance)
    
    def _assess_audio_quality(self, audio_features: np.ndarray) -> float:
        """Assess audio quality from features."""
        # Check for silence or very low audio
        mean_level = np.mean(np.abs(audio_features))
        if mean_level < 0.05:
            return 0.2
        
        # Check for clipping
        clipping_ratio = np.sum(np.abs(audio_features) > 0.95) / audio_features.size
        if clipping_ratio > 0.1:
            return 0.3
        
        # Check for consistent levels
        consistency = 1.0 - np.std(audio_features) / (mean_level + 1e-6)
        
        return min(1.0, consistency * 0.7 + 0.3)
    
    def _categorize_errors(self, 
                         features: Dict[str, np.ndarray],
                         metrics: EngagementMetrics,
                         failure_factors: List[Dict[str, Any]]) -> List[str]:
        """Categorize the types of errors present."""
        error_types = []
        
        # Map failure factors to error categories
        for factor in failure_factors:
            if factor['type'] == 'hook_failure' and factor['severity'] > 0.5:
                error_types.append('poor_hook')
            
            elif factor['type'] in ['visual_quality', 'audio_quality'] and factor['severity'] > 0.6:
                error_types.append('low_quality')
            
            elif factor['type'] == 'high_drop_off':
                # Analyze drop-off pattern
                if hasattr(metrics, 'drop_off_points'):
                    error_types.append('pacing_issues')
                else:
                    error_types.append('engagement_drop')
        
        # Check for platform mismatch
        if hasattr(metrics, 'platform_score') and metrics.platform_score < 0.4:
            error_types.append('platform_mismatch')
        
        # Check for emotional mismatch
        if 'emotion_features' in features:
            emotion_consistency = self._check_emotion_consistency(features['emotion_features'])
            if emotion_consistency < 0.5:
                error_types.append('emotional_mismatch')
        
        return list(set(error_types))  # Remove duplicates
    
    def _check_emotion_consistency(self, emotion_features: np.ndarray) -> float:
        """Check emotional consistency throughout content."""
        if len(emotion_features.shape) == 1:
            return 1.0  # Single emotion vector
        
        # Calculate variance in emotions over time
        emotion_variance = np.var(emotion_features, axis=0)
        
        # High variance indicates inconsistent emotions
        consistency = 1.0 - np.mean(emotion_variance)
        
        return max(0.0, min(1.0, consistency))
    
    def _extract_failure_patterns(self, 
                                features: Dict[str, np.ndarray],
                                failure_severity: float) -> List[Dict[str, Any]]:
        """Extract common failure patterns."""
        patterns = []
        
        # Pattern: Poor opening
        if 'temporal_features' in features and len(features['temporal_features']) > 10:
            opening_energy = np.mean(features['temporal_features'][:10])
            if opening_energy < 0.3:
                patterns.append({
                    'pattern': 'weak_opening',
                    'confidence': 0.8,
                    'description': 'Low energy in opening sequence'
                })
        
        # Pattern: Declining engagement
        if 'temporal_features' in features and len(features['temporal_features']) > 20:
            # Check for declining trend
            first_half = np.mean(features['temporal_features'][:len(features['temporal_features'])//2])
            second_half = np.mean(features['temporal_features'][len(features['temporal_features'])//2:])
            
            if second_half < first_half * 0.7:
                patterns.append({
                    'pattern': 'declining_engagement',
                    'confidence': 0.9,
                    'description': 'Content loses viewer interest over time'
                })
        
        # Pattern: Inconsistent quality
        quality_scores = []
        for feature_type, feature_array in features.items():
            if feature_array.size > 0:
                quality_scores.append(np.std(feature_array))
        
        if quality_scores and np.mean(quality_scores) > 0.5:
            patterns.append({
                'pattern': 'inconsistent_quality',
                'confidence': 0.7,
                'description': 'High variance in content quality'
            })
        
        return patterns
    
    def _analyze_failure_metadata(self, 
                                metadata: Dict[str, Any],
                                failure_severity: float) -> Dict[str, Any]:
        """Analyze metadata for failure insights."""
        insights = {}
        
        # Duration analysis
        if 'duration' in metadata:
            duration = metadata['duration']
            if duration < 15 and failure_severity > 0.7:
                insights['duration_issue'] = 'Too short to build engagement'
            elif duration > 300 and failure_severity > 0.7:
                insights['duration_issue'] = 'Too long for platform/audience'
        
        # Upload timing
        if 'upload_time' in metadata:
            timing_score = self._analyze_upload_timing(metadata['upload_time'])
            if timing_score < 0.5:
                insights['timing_issue'] = 'Suboptimal upload time'
        
        # Platform fit
        if 'platform' in metadata:
            platform_fit = self._assess_platform_fit(metadata, failure_severity)
            insights['platform_fit'] = platform_fit
        
        return insights
    
    def _analyze_upload_timing(self, upload_time: Any) -> float:
        """Analyze if upload timing contributed to failure."""
        if isinstance(upload_time, str):
            upload_dt = datetime.fromisoformat(upload_time)
        else:
            upload_dt = upload_time
        
        hour = upload_dt.hour
        weekday = upload_dt.weekday()
        
        # Score based on optimal posting times
        score = 1.0
        
        # Penalize late night/early morning posts
        if hour < 6 or hour > 23:
            score *= 0.5
        
        # Boost for peak hours
        if hour in [9, 12, 17, 20]:
            score *= 1.2
        
        # Weekend adjustment
        if weekday >= 5:  # Weekend
            score *= 0.9
        
        return min(1.0, score)
    
    def _assess_platform_fit(self, metadata: Dict[str, Any], 
                           failure_severity: float) -> str:
        """Assess if content fits platform requirements."""
        platform = metadata.get('platform', '').lower()
        duration = metadata.get('duration', 0)
        
        fit_issues = []
        
        # Platform-specific checks
        if platform == 'tiktok':
            if duration > 60:
                fit_issues.append('Duration too long for TikTok')
        elif platform == 'youtube':
            if duration < 120 and failure_severity > 0.7:
                fit_issues.append('Too short for YouTube audience expectations')
        elif platform == 'instagram':
            if duration > 90:
                fit_issues.append('Exceeds Instagram Reels optimal length')
        
        if fit_issues:
            return f"Poor fit: {', '.join(fit_issues)}"
        else:
            return "Adequate platform fit"
    
    def _store_failure_pattern(self, 
                             features: Dict[str, np.ndarray],
                             metrics: EngagementMetrics,
                             analysis: Dict[str, Any]):
        """Store failure pattern for future learning."""
        pattern_id = f"failure_{datetime.now().timestamp()}"
        
        self.failure_patterns[pattern_id] = {
            'features': {k: v.copy() for k, v in features.items()},
            'metrics': metrics,
            'analysis': analysis,
            'timestamp': datetime.now()
        }
        
        # Update failure clusters
        self._update_failure_clusters()
    
    def _update_failure_clusters(self):
        """Update failure pattern clusters."""
        if len(self.failure_patterns) < 10:
            return
        
        # Extract features for clustering
        pattern_features = []
        pattern_ids = []
        
        for pid, pattern in self.failure_patterns.items():
            # Create feature vector from pattern
            feature_vec = []
            for feat_array in pattern['features'].values():
                if feat_array.size > 0:
                    feature_vec.extend([
                        np.mean(feat_array),
                        np.std(feat_array),
                        np.max(feat_array)
                    ])
            
            if feature_vec:
                pattern_features.append(feature_vec)
                pattern_ids.append(pid)
        
        if len(pattern_features) < 5:
            return
        
        # Normalize features
        pattern_features = np.array(pattern_features)
        pattern_features = (pattern_features - np.mean(pattern_features, axis=0)) / (np.std(pattern_features, axis=0) + 1e-6)
        
        # Cluster failure patterns
        n_clusters = min(5, len(pattern_features) // 3)
        self.cluster_model = KMeans(n_clusters=n_clusters, random_state=42)
        labels = self.cluster_model.fit_predict(pattern_features)
        
        # Group patterns by cluster
        self.failure_clusters = defaultdict(list)
        for idx, label in enumerate(labels):
            self.failure_clusters[int(label)].append(pattern_ids[idx])
    
    def _generate_recommendations(self, 
                                error_types: List[str],
                                failure_factors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate recommendations to avoid similar failures."""
        recommendations = []
        
        # Map error types to recommendations
        recommendation_map = {
            'poor_hook': {
                'priority': 'high',
                'action': 'Improve opening hook',
                'details': [
                    'Start with high-energy visual or surprising element',
                    'Ensure first 3 seconds clearly communicate value',
                    'Use pattern interrupts or curiosity gaps'
                ]
            },
            'low_quality': {
                'priority': 'high',
                'action': 'Enhance technical quality',
                'details': [
                    'Check video resolution and stability',
                    'Ensure clear audio without background noise',
                    'Maintain consistent lighting and framing'
                ]
            },
            'pacing_issues': {
                'priority': 'medium',
                'action': 'Optimize content pacing',
                'details': [
                    'Analyze viewer retention graphs',
                    'Add variety in visual and audio elements',
                    'Maintain rhythm with strategic cuts'
                ]
            },
            'engagement_drop': {
                'priority': 'high',
                'action': 'Boost engagement elements',
                'details': [
                    'Add interactive elements or calls-to-action',
                    'Include emotional peaks throughout content',
                    'Ensure content delivers on initial promise'
                ]
            },
            'emotional_mismatch': {
                'priority': 'medium',
                'action': 'Align emotional tone',
                'details': [
                    'Ensure consistent emotional journey',
                    'Match music and visuals to intended emotion',
                    'Avoid jarring tonal shifts'
                ]
            },
            'platform_mismatch': {
                'priority': 'medium',
                'action': 'Optimize for platform',
                'details': [
                    'Study platform-specific best practices',
                    'Adjust content length to platform norms',
                    'Use platform-native features and formats'
                ]
            }
        }
        
        # Generate recommendations based on error types
        for error_type in error_types:
            if error_type in recommendation_map:
                rec = recommendation_map[error_type].copy()
                rec['error_type'] = error_type
                
                # Add specific metrics if available
                for factor in failure_factors:
                    if factor['type'].replace('_', '') in error_type.replace('_', ''):
                        rec['metric_value'] = factor.get('value', 'N/A')
                        rec['severity'] = factor['severity']
                        break
                
                recommendations.append(rec)
        
        # Sort by priority
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations.sort(key=lambda x: priority_order.get(x['priority'], 3))
        
        return recommendations
    
    def get_common_failure_patterns(self, min_occurrences: int = 5) -> List[Dict[str, Any]]:
        """
        Get common failure patterns across content.
        
        Args:
            min_occurrences: Minimum times pattern must occur
            
        Returns:
            List of common failure patterns
        """
        pattern_counts = defaultdict(int)
        pattern_examples = defaultdict(list)
        
        # Count pattern occurrences
        for pattern_data in self.failure_patterns.values():
            for pattern in pattern_data['analysis'].get('failure_patterns', []):
                pattern_key = pattern['pattern']
                pattern_counts[pattern_key] += 1
                pattern_examples[pattern_key].append({
                    'severity': pattern_data['analysis']['failure_severity'],
                    'error_types': pattern_data['analysis']['error_types']
                })
        
        # Filter and format common patterns
        common_patterns = []
        for pattern_key, count in pattern_counts.items():
            if count >= min_occurrences:
                examples = pattern_examples[pattern_key]
                avg_severity = np.mean([ex['severity'] for ex in examples])
                
                # Get most common error types
                all_errors = []
                for ex in examples:
                    all_errors.extend(ex['error_types'])
                
                error_freq = defaultdict(int)
                for error in all_errors:
                    error_freq[error] += 1
                
                common_errors = sorted(error_freq.items(), 
                                     key=lambda x: x[1], 
                                     reverse=True)[:3]
                
                common_patterns.append({
                    'pattern': pattern_key,
                    'occurrences': count,
                    'avg_severity': float(avg_severity),
                    'common_errors': [err[0] for err in common_errors],
                    'description': self._get_pattern_description(pattern_key)
                })
        
        # Sort by occurrences
        common_patterns.sort(key=lambda x: x['occurrences'], reverse=True)
        
        return common_patterns
    
    def _get_pattern_description(self, pattern_key: str) -> str:
        """Get human-readable description for pattern."""
        descriptions = {
            'weak_opening': 'Content fails to capture attention in the first few seconds',
            'declining_engagement': 'Viewer interest decreases significantly during playback',
            'inconsistent_quality': 'Technical quality varies throughout the content',
            'abrupt_ending': 'Content ends without proper closure or call-to-action',
            'monotonous_pacing': 'Lack of rhythm or variety in content delivery'
        }
        
        return descriptions.get(pattern_key, f"Pattern: {pattern_key}")
    
    def get_failure_insights(self, time_period: Optional[int] = 7) -> Dict[str, Any]:
        """
        Get insights about failure patterns over time.
        
        Args:
            time_period: Time period in days to analyze
            
        Returns:
            Failure insights
        """
        cutoff_date = datetime.now() - timedelta(days=time_period)
        
        # Filter recent failures
        recent_failures = {
            pid: pattern for pid, pattern in self.failure_patterns.items()
            if pattern['timestamp'] >= cutoff_date
        }
        
        if not recent_failures:
            return {'status': 'no_recent_failures'}
        
        # Analyze failure trends
        severity_scores = [p['analysis']['failure_severity'] for p in recent_failures.values()]
        error_types_all = []
        
        for pattern in recent_failures.values():
            error_types_all.extend(pattern['analysis']['error_types'])
        
        # Count error type frequency
        error_freq = defaultdict(int)
        for error in error_types_all:
            error_freq[error] += 1
        
        # Get top error types
        top_errors = sorted(error_freq.items(), 
                          key=lambda x: x[1], 
                          reverse=True)[:5]
        
        # Cluster analysis
        cluster_insights = {}
        if self.failure_clusters:
            for cluster_id, pattern_ids in self.failure_clusters.items():
                recent_in_cluster = [pid for pid in pattern_ids if pid in recent_failures]
                if recent_in_cluster:
                    cluster_insights[f'cluster_{cluster_id}'] = {
                        'size': len(recent_in_cluster),
                        'percentage': len(recent_in_cluster) / len(recent_failures) * 100
                    }
        
        return {
            'status': 'analyzed',
            'period_days': time_period,
            'total_failures': len(recent_failures),
            'avg_severity': float(np.mean(severity_scores)),
            'max_severity': float(np.max(severity_scores)),
            'top_error_types': top_errors,
            'cluster_distribution': cluster_insights,
            'improvement_areas': self._identify_improvement_areas(top_errors)
        }
    
    def _identify_improvement_areas(self, 
                                   top_errors: List[Tuple[str, int]]) -> List[str]:
        """Identify key areas for improvement based on errors."""
        areas = []
        
        for error_type, count in top_errors[:3]:
            if error_type == 'poor_hook':
                areas.append('Opening engagement strategy')
            elif error_type == 'low_quality':
                areas.append('Technical production quality')
            elif error_type == 'pacing_issues':
                areas.append('Content rhythm and pacing')
            elif error_type == 'engagement_drop':
                areas.append('Viewer retention tactics')
            elif error_type == 'platform_mismatch':
                areas.append('Platform optimization')
        
        return areas