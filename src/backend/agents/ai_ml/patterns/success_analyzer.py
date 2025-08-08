"""
Success Analyzer
================

Analyzes patterns that lead to content success.
"""

from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import torch
from datetime import datetime, timedelta

from ..features.feature_vector import FeatureVector
from ..features.engagement_predictor import EngagementMetrics
import logging

logger = logging.getLogger(__name__)


class SuccessAnalyzer:
    """Analyzes success patterns in viral content."""
    
    def __init__(self):
        """Initialize success analyzer."""
        self.success_patterns = {}
        self.pattern_statistics = {}
        self.success_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        self.scaler = StandardScaler()
        self.is_trained = False
        
        # Success thresholds
        self.thresholds = {
            'viral': 0.8,
            'high_engagement': 0.6,
            'moderate_engagement': 0.4,
            'low_engagement': 0.2
        }
    
    def analyze_content_success(self, 
                              features: Dict[str, np.ndarray],
                              metrics: EngagementMetrics,
                              content_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Analyze what made content successful.
        
        Args:
            features: Dictionary of feature arrays
            metrics: Engagement metrics
            content_metadata: Optional metadata about content
            
        Returns:
            Success analysis results
        """
        # Calculate success score
        success_score = self._calculate_success_score(metrics)
        
        # Identify success factors
        success_factors = self._identify_success_factors(features, metrics)
        
        # Categorize success level
        success_level = self._categorize_success_level(success_score)
        
        # Extract key patterns
        key_patterns = self._extract_key_patterns(features, success_score)
        
        analysis = {
            'success_score': success_score,
            'success_level': success_level,
            'success_factors': success_factors,
            'key_patterns': key_patterns,
            'metrics_breakdown': {
                'view_completion': metrics.view_completion_rate,
                'engagement_rate': metrics.engagement_score,
                'viral_potential': metrics.viral_potential,
                'share_rate': metrics.share_rate
            }
        }
        
        # Add metadata analysis if available
        if content_metadata:
            analysis['metadata_insights'] = self._analyze_metadata(
                content_metadata, success_score
            )
        
        # Store successful pattern
        if success_score > self.thresholds['high_engagement']:
            self._store_success_pattern(features, metrics, analysis)
        
        return analysis
    
    def _calculate_success_score(self, metrics: EngagementMetrics) -> float:
        """Calculate overall success score from metrics."""
        weights = {
            'view_completion_rate': 0.2,
            'engagement_score': 0.3,
            'viral_potential': 0.2,
            'share_rate': 0.15,
            'like_rate': 0.1,
            'comment_rate': 0.05
        }
        
        score = 0.0
        for metric, weight in weights.items():
            value = getattr(metrics, metric, 0.0)
            score += value * weight
        
        return min(1.0, score)
    
    def _identify_success_factors(self, 
                                features: Dict[str, np.ndarray],
                                metrics: EngagementMetrics) -> List[Dict[str, Any]]:
        """Identify factors that contributed to success."""
        factors = []
        
        # Visual factors
        if 'visual_features' in features:
            visual_analysis = self._analyze_visual_success(features['visual_features'])
            if visual_analysis['contribution'] > 0.3:
                factors.append({
                    'type': 'visual',
                    'contribution': visual_analysis['contribution'],
                    'details': visual_analysis['details']
                })
        
        # Audio factors
        if 'audio_features' in features:
            audio_analysis = self._analyze_audio_success(features['audio_features'])
            if audio_analysis['contribution'] > 0.3:
                factors.append({
                    'type': 'audio',
                    'contribution': audio_analysis['contribution'],
                    'details': audio_analysis['details']
                })
        
        # Temporal factors
        if 'temporal_features' in features:
            temporal_analysis = self._analyze_temporal_success(features['temporal_features'])
            if temporal_analysis['contribution'] > 0.3:
                factors.append({
                    'type': 'temporal',
                    'contribution': temporal_analysis['contribution'],
                    'details': temporal_analysis['details']
                })
        
        # Emotion factors
        if 'emotion_features' in features:
            emotion_analysis = self._analyze_emotion_success(features['emotion_features'])
            if emotion_analysis['contribution'] > 0.3:
                factors.append({
                    'type': 'emotion',
                    'contribution': emotion_analysis['contribution'],
                    'details': emotion_analysis['details']
                })
        
        # Sort by contribution
        factors.sort(key=lambda x: x['contribution'], reverse=True)
        
        return factors
    
    def _analyze_visual_success(self, visual_features: np.ndarray) -> Dict[str, Any]:
        """Analyze visual contribution to success."""
        # Feature statistics
        feature_mean = np.mean(visual_features)
        feature_std = np.std(visual_features)
        feature_max = np.max(visual_features)
        
        # Simple heuristic for visual contribution
        # In practice, this would use trained models
        contribution = min(1.0, (feature_std * 2 + feature_max) / 3)
        
        details = {
            'visual_complexity': float(feature_std),
            'visual_intensity': float(feature_max),
            'visual_consistency': float(1.0 - feature_std / (feature_mean + 1e-6))
        }
        
        return {
            'contribution': contribution,
            'details': details
        }
    
    def _analyze_audio_success(self, audio_features: np.ndarray) -> Dict[str, Any]:
        """Analyze audio contribution to success."""
        # Audio feature analysis
        audio_energy = np.mean(audio_features ** 2)
        audio_variation = np.std(audio_features)
        
        contribution = min(1.0, audio_energy + audio_variation)
        
        details = {
            'audio_energy': float(audio_energy),
            'audio_variation': float(audio_variation),
            'audio_peaks': int(np.sum(audio_features > np.percentile(audio_features, 90)))
        }
        
        return {
            'contribution': contribution,
            'details': details
        }
    
    def _analyze_temporal_success(self, temporal_features: np.ndarray) -> Dict[str, Any]:
        """Analyze temporal pattern contribution to success."""
        # Temporal rhythm analysis
        if len(temporal_features.shape) > 1:
            temporal_changes = np.diff(temporal_features, axis=0)
            rhythm_score = np.mean(np.abs(temporal_changes))
        else:
            rhythm_score = np.std(temporal_features)
        
        contribution = min(1.0, rhythm_score * 2)
        
        details = {
            'rhythm_score': float(rhythm_score),
            'temporal_consistency': float(1.0 - np.std(temporal_features) / (np.mean(temporal_features) + 1e-6))
        }
        
        return {
            'contribution': contribution,
            'details': details
        }
    
    def _analyze_emotion_success(self, emotion_features: np.ndarray) -> Dict[str, Any]:
        """Analyze emotional pattern contribution to success."""
        # Emotion intensity
        emotion_intensity = np.max(emotion_features)
        emotion_variety = len(np.where(emotion_features > 0.3)[0])
        
        contribution = min(1.0, (emotion_intensity + emotion_variety / 10) / 2)
        
        details = {
            'emotion_intensity': float(emotion_intensity),
            'emotion_variety': int(emotion_variety),
            'dominant_emotion_strength': float(np.max(emotion_features))
        }
        
        return {
            'contribution': contribution,
            'details': details
        }
    
    def _categorize_success_level(self, success_score: float) -> str:
        """Categorize success level based on score."""
        for level, threshold in sorted(self.thresholds.items(), 
                                     key=lambda x: x[1], 
                                     reverse=True):
            if success_score >= threshold:
                return level
        return 'low_engagement'
    
    def _extract_key_patterns(self, features: Dict[str, np.ndarray], 
                            success_score: float) -> List[Dict[str, Any]]:
        """Extract key patterns from successful content."""
        patterns = []
        
        # Extract dominant features
        for feature_type, feature_array in features.items():
            if feature_array.size > 0:
                # Find peaks
                if len(feature_array.shape) == 1:
                    peaks = np.where(feature_array > np.percentile(feature_array, 90))[0]
                else:
                    peaks = []
                
                pattern = {
                    'feature_type': feature_type,
                    'pattern_strength': float(np.max(feature_array)),
                    'num_peaks': len(peaks),
                    'consistency': float(1.0 - np.std(feature_array) / (np.mean(feature_array) + 1e-6))
                }
                
                patterns.append(pattern)
        
        return patterns
    
    def _analyze_metadata(self, metadata: Dict[str, Any], 
                         success_score: float) -> Dict[str, Any]:
        """Analyze metadata for success insights."""
        insights = {}
        
        # Duration analysis
        if 'duration' in metadata:
            duration = metadata['duration']
            if duration < 30:
                insights['duration_category'] = 'short_form'
                insights['duration_success'] = 'optimal' if success_score > 0.6 else 'suboptimal'
            elif duration < 180:
                insights['duration_category'] = 'medium_form'
                insights['duration_success'] = 'optimal' if success_score > 0.5 else 'suboptimal'
            else:
                insights['duration_category'] = 'long_form'
                insights['duration_success'] = 'optimal' if success_score > 0.4 else 'suboptimal'
        
        # Platform analysis
        if 'platform' in metadata:
            insights['platform'] = metadata['platform']
            insights['platform_alignment'] = self._check_platform_alignment(
                metadata['platform'], success_score
            )
        
        # Time analysis
        if 'upload_time' in metadata:
            insights['timing_analysis'] = self._analyze_upload_timing(
                metadata['upload_time'], success_score
            )
        
        return insights
    
    def _check_platform_alignment(self, platform: str, success_score: float) -> str:
        """Check if content aligns with platform preferences."""
        platform_thresholds = {
            'tiktok': 0.7,
            'instagram': 0.6,
            'youtube': 0.5,
            'twitter': 0.6,
            'facebook': 0.5
        }
        
        threshold = platform_thresholds.get(platform.lower(), 0.5)
        
        if success_score >= threshold:
            return 'well_aligned'
        elif success_score >= threshold * 0.8:
            return 'moderately_aligned'
        else:
            return 'poorly_aligned'
    
    def _analyze_upload_timing(self, upload_time: Any, success_score: float) -> Dict[str, Any]:
        """Analyze upload timing impact on success."""
        # Convert to datetime if needed
        if isinstance(upload_time, str):
            upload_dt = datetime.fromisoformat(upload_time)
        else:
            upload_dt = upload_time
        
        hour = upload_dt.hour
        weekday = upload_dt.weekday()
        
        # Peak hours analysis
        peak_hours = [9, 12, 17, 20]  # 9am, 12pm, 5pm, 8pm
        is_peak_hour = any(abs(hour - peak) <= 1 for peak in peak_hours)
        
        # Weekend analysis
        is_weekend = weekday >= 5
        
        return {
            'hour': hour,
            'weekday': weekday,
            'is_peak_hour': is_peak_hour,
            'is_weekend': is_weekend,
            'timing_score': 'optimal' if (is_peak_hour and success_score > 0.6) else 'suboptimal'
        }
    
    def _store_success_pattern(self, features: Dict[str, np.ndarray],
                             metrics: EngagementMetrics,
                             analysis: Dict[str, Any]):
        """Store successful pattern for future reference."""
        pattern_id = f"success_{datetime.now().timestamp()}"
        
        self.success_patterns[pattern_id] = {
            'features': {k: v.copy() for k, v in features.items()},
            'metrics': metrics,
            'analysis': analysis,
            'timestamp': datetime.now()
        }
        
        # Update statistics
        success_level = analysis['success_level']
        if success_level not in self.pattern_statistics:
            self.pattern_statistics[success_level] = {
                'count': 0,
                'avg_score': 0.0,
                'patterns': []
            }
        
        stats = self.pattern_statistics[success_level]
        stats['count'] += 1
        stats['avg_score'] = (
            (stats['avg_score'] * (stats['count'] - 1) + analysis['success_score']) /
            stats['count']
        )
        stats['patterns'].append(pattern_id)
        
        # Limit pattern storage
        if len(stats['patterns']) > 100:
            stats['patterns'] = stats['patterns'][-100:]
    
    def train_success_predictor(self, training_data: List[Tuple[Dict[str, np.ndarray], float]]):
        """
        Train the success prediction model.
        
        Args:
            training_data: List of (features, success_score) tuples
        """
        if not training_data:
            logger.warning("No training data provided")
            return
        
        # Prepare training data
        X = []
        y = []
        
        for features, success_score in training_data:
            # Flatten and concatenate features
            feature_vector = []
            for feat_array in features.values():
                if feat_array.size > 0:
                    # Use statistics of features
                    feature_vector.extend([
                        np.mean(feat_array),
                        np.std(feat_array),
                        np.max(feat_array),
                        np.min(feat_array)
                    ])
            
            if feature_vector:
                X.append(feature_vector)
                y.append(success_score)
        
        if len(X) < 10:
            logger.warning("Insufficient training data")
            return
        
        # Convert to arrays
        X = np.array(X)
        y = np.array(y)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.success_model.fit(X_scaled, y)
        self.is_trained = True
        
        logger.info(f"Trained success predictor with {len(X)} samples")
    
    def predict_success(self, features: Dict[str, np.ndarray]) -> float:
        """
        Predict success score for given features.
        
        Args:
            features: Dictionary of feature arrays
            
        Returns:
            Predicted success score
        """
        if not self.is_trained:
            logger.warning("Success predictor not trained, returning heuristic score")
            # Simple heuristic
            scores = []
            for feat_array in features.values():
                if feat_array.size > 0:
                    scores.append(np.mean(feat_array))
            return np.mean(scores) if scores else 0.5
        
        # Prepare features
        feature_vector = []
        for feat_array in features.values():
            if feat_array.size > 0:
                feature_vector.extend([
                    np.mean(feat_array),
                    np.std(feat_array),
                    np.max(feat_array),
                    np.min(feat_array)
                ])
        
        if not feature_vector:
            return 0.5
        
        # Scale and predict
        X = np.array(feature_vector).reshape(1, -1)
        X_scaled = self.scaler.transform(X)
        
        prediction = self.success_model.predict(X_scaled)[0]
        
        return float(np.clip(prediction, 0.0, 1.0))
    
    def get_success_insights(self, time_period: Optional[int] = 7) -> Dict[str, Any]:
        """
        Get insights about successful patterns.
        
        Args:
            time_period: Time period in days to analyze
            
        Returns:
            Success insights
        """
        cutoff_date = datetime.now() - timedelta(days=time_period)
        
        # Filter recent patterns
        recent_patterns = {
            pid: pattern for pid, pattern in self.success_patterns.items()
            if pattern['timestamp'] >= cutoff_date
        }
        
        if not recent_patterns:
            return {'status': 'no_recent_data'}
        
        # Analyze patterns
        success_scores = [p['analysis']['success_score'] for p in recent_patterns.values()]
        
        # Success level distribution
        level_distribution = {}
        for pattern in recent_patterns.values():
            level = pattern['analysis']['success_level']
            level_distribution[level] = level_distribution.get(level, 0) + 1
        
        # Top success factors
        all_factors = []
        for pattern in recent_patterns.values():
            all_factors.extend(pattern['analysis']['success_factors'])
        
        factor_types = {}
        for factor in all_factors:
            ftype = factor['type']
            if ftype not in factor_types:
                factor_types[ftype] = {
                    'count': 0,
                    'avg_contribution': 0.0
                }
            factor_types[ftype]['count'] += 1
            factor_types[ftype]['avg_contribution'] += factor['contribution']
        
        # Average contributions
        for ftype in factor_types:
            count = factor_types[ftype]['count']
            factor_types[ftype]['avg_contribution'] /= count
        
        return {
            'status': 'analyzed',
            'period_days': time_period,
            'total_patterns': len(recent_patterns),
            'avg_success_score': float(np.mean(success_scores)),
            'max_success_score': float(np.max(success_scores)),
            'success_level_distribution': level_distribution,
            'top_success_factors': sorted(
                factor_types.items(),
                key=lambda x: x[1]['avg_contribution'],
                reverse=True
            ),
            'statistics': self.pattern_statistics
        }