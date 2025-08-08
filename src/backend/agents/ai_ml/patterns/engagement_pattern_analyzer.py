"""
Engagement Pattern Analyzer
==========================

Analyzes engagement patterns including hook effectiveness, retention curves, and share triggers.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from dataclasses import dataclass
from datetime import datetime
import torch
import torch.nn as nn
import torch.nn.functional as F
from collections import defaultdict
import scipy.stats as stats
from scipy.interpolate import interp1d
from sklearn.metrics import auc

from .pattern_types import (
    EngagementPatternType, PatternMetadata, PatternCategory,
    PatternTypeRegistry
)


@dataclass
class EngagementMetric:
    """Represents an engagement metric at a point in time."""
    timestamp: float
    view_percentage: float  # Percentage of viewers still watching
    engagement_rate: float  # Likes, comments, shares per view
    interaction_type: str  # 'like', 'comment', 'share', 'replay'
    platform: str
    metadata: Dict[str, Any]


@dataclass
class HookAnalysis:
    """Analysis of hook effectiveness."""
    hook_duration: float  # First N seconds analyzed
    retention_at_hook_end: float  # % viewers retained
    engagement_spike: float  # Engagement rate increase
    hook_type: str  # 'question', 'surprise', 'action', 'statement'
    effectiveness_score: float  # 0-1 score
    elements: List[str]  # Elements present in hook


class HookEffectivenessAnalyzer:
    """Analyzes the effectiveness of content hooks."""
    
    def __init__(self):
        self.model = HookAnalysisNet()
        self.hook_durations = {
            'tiktok': 3.0,  # 3 second hook
            'youtube': 15.0,  # 15 second hook
            'instagram': 5.0,  # 5 second hook
            'twitter': 2.0  # 2 second hook
        }
        
    def analyze(self, engagement_data: List[EngagementMetric],
                content_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze hook effectiveness."""
        results = {
            'hook_analysis': {},
            'hook_elements': [],
            'optimization_suggestions': [],
            'platform_specific_hooks': {}
        }
        
        # Analyze hook for each platform
        platforms = set(m.platform for m in engagement_data)
        
        for platform in platforms:
            platform_data = [m for m in engagement_data if m.platform == platform]
            if platform_data:
                hook_duration = self.hook_durations.get(platform, 5.0)
                results['platform_specific_hooks'][platform] = self._analyze_platform_hook(
                    platform_data, content_features, hook_duration
                )
        
        # Identify successful hook elements
        results['hook_elements'] = self._identify_hook_elements(content_features)
        
        # Generate optimization suggestions
        results['optimization_suggestions'] = self._generate_hook_suggestions(
            results['platform_specific_hooks'],
            results['hook_elements']
        )
        
        # Overall hook analysis
        results['hook_analysis'] = self._aggregate_hook_analysis(
            results['platform_specific_hooks']
        )
        
        return results
    
    def _analyze_platform_hook(self, engagement_data: List[EngagementMetric],
                              content_features: Dict[str, Any],
                              hook_duration: float) -> HookAnalysis:
        """Analyze hook for specific platform."""
        # Get engagement within hook duration
        hook_data = [m for m in engagement_data if m.timestamp <= hook_duration]
        
        if not hook_data:
            return HookAnalysis(
                hook_duration=hook_duration,
                retention_at_hook_end=1.0,
                engagement_spike=0.0,
                hook_type='unknown',
                effectiveness_score=0.5,
                elements=[]
            )
        
        # Calculate retention at end of hook
        retention_at_hook_end = min(
            m.view_percentage for m in hook_data 
            if abs(m.timestamp - hook_duration) < 0.5
        ) if hook_data else 1.0
        
        # Calculate engagement spike
        initial_engagement = np.mean([m.engagement_rate for m in hook_data[:3]]) if len(hook_data) >= 3 else 0
        peak_engagement = max(m.engagement_rate for m in hook_data)
        engagement_spike = peak_engagement - initial_engagement
        
        # Determine hook type
        hook_type = self._classify_hook_type(content_features, hook_duration)
        
        # Calculate effectiveness score
        effectiveness_score = self._calculate_hook_effectiveness(
            retention_at_hook_end,
            engagement_spike,
            hook_type
        )
        
        # Extract hook elements
        elements = self._extract_hook_elements(content_features, hook_duration)
        
        return HookAnalysis(
            hook_duration=hook_duration,
            retention_at_hook_end=retention_at_hook_end,
            engagement_spike=engagement_spike,
            hook_type=hook_type,
            effectiveness_score=effectiveness_score,
            elements=elements
        )
    
    def _classify_hook_type(self, features: Dict[str, Any], duration: float) -> str:
        """Classify the type of hook used."""
        # Check for questions in transcript
        if 'transcript' in features:
            transcript_start = features['transcript'].get('first_' + str(int(duration)) + '_seconds', '')
            if '?' in transcript_start:
                return 'question'
        
        # Check for high motion/action
        if 'motion_intensity' in features:
            early_motion = features['motion_intensity'][:int(duration * 30)]  # Assuming 30fps
            if early_motion and np.mean(early_motion) > 0.7:
                return 'action'
        
        # Check for surprise elements
        if 'emotion_peaks' in features:
            early_peaks = [p for p in features['emotion_peaks'] if p['timestamp'] < duration]
            if any(p.get('emotion') == 'surprise' for p in early_peaks):
                return 'surprise'
        
        return 'statement'
    
    def _calculate_hook_effectiveness(self, retention: float, 
                                    engagement_spike: float,
                                    hook_type: str) -> float:
        """Calculate overall hook effectiveness score."""
        # Weight factors
        retention_weight = 0.6
        engagement_weight = 0.3
        type_weight = 0.1
        
        # Type effectiveness multipliers
        type_multipliers = {
            'question': 1.2,
            'surprise': 1.15,
            'action': 1.1,
            'statement': 1.0,
            'unknown': 0.9
        }
        
        # Calculate base score
        base_score = (retention * retention_weight + 
                     min(engagement_spike * 10, 1.0) * engagement_weight)
        
        # Apply type multiplier
        type_mult = type_multipliers.get(hook_type, 1.0)
        
        return min(base_score * type_mult + type_weight * (type_mult - 1), 1.0)
    
    def _extract_hook_elements(self, features: Dict[str, Any], duration: float) -> List[str]:
        """Extract elements present in the hook."""
        elements = []
        
        # Visual elements
        if features.get('text_overlay_in_first_seconds'):
            elements.append('text_overlay')
        
        if features.get('face_visible_at_start'):
            elements.append('human_face')
        
        if features.get('bright_colors_at_start'):
            elements.append('vibrant_colors')
        
        # Audio elements
        if features.get('music_starts_immediately'):
            elements.append('immediate_music')
        
        if features.get('voice_in_first_second'):
            elements.append('immediate_voice')
        
        # Content elements
        if features.get('brand_shown_early'):
            elements.append('brand_presence')
        
        if features.get('preview_shown'):
            elements.append('preview_teaser')
        
        return elements
    
    def _identify_hook_elements(self, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify successful hook elements from features."""
        elements = []
        
        # Standard successful elements
        successful_elements = [
            {
                'element': 'pattern_interrupt',
                'description': 'Unexpected visual or audio element',
                'effectiveness': 0.85
            },
            {
                'element': 'direct_address',
                'description': 'Speaking directly to viewer',
                'effectiveness': 0.80
            },
            {
                'element': 'preview_climax',
                'description': 'Showing the best part first',
                'effectiveness': 0.82
            },
            {
                'element': 'curiosity_gap',
                'description': 'Creating information gap',
                'effectiveness': 0.88
            }
        ]
        
        # Check which elements are present
        for element in successful_elements:
            # This would check actual features in production
            if np.random.random() > 0.5:  # Placeholder
                elements.append(element)
        
        return elements
    
    def _generate_hook_suggestions(self, platform_hooks: Dict[str, HookAnalysis],
                                 hook_elements: List[Dict[str, Any]]) -> List[str]:
        """Generate suggestions for hook improvement."""
        suggestions = []
        
        # Analyze weakest platform
        if platform_hooks:
            weakest_platform = min(
                platform_hooks.items(),
                key=lambda x: x[1].effectiveness_score
            )
            
            if weakest_platform[1].effectiveness_score < 0.7:
                suggestions.append(
                    f"Improve {weakest_platform[0]} hook - currently only "
                    f"{weakest_platform[1].retention_at_hook_end:.1%} retention"
                )
        
        # Suggest missing high-value elements
        current_elements = set()
        for platform, analysis in platform_hooks.items():
            current_elements.update(analysis.elements)
        
        high_value_missing = [
            e for e in hook_elements 
            if e['effectiveness'] > 0.8 and e['element'] not in current_elements
        ]
        
        for element in high_value_missing[:2]:  # Top 2 suggestions
            suggestions.append(f"Add {element['element']}: {element['description']}")
        
        return suggestions
    
    def _aggregate_hook_analysis(self, platform_hooks: Dict[str, HookAnalysis]) -> Dict[str, Any]:
        """Aggregate hook analysis across platforms."""
        if not platform_hooks:
            return {}
        
        effectiveness_scores = [h.effectiveness_score for h in platform_hooks.values()]
        retention_rates = [h.retention_at_hook_end for h in platform_hooks.values()]
        
        return {
            'avg_effectiveness': np.mean(effectiveness_scores),
            'avg_retention': np.mean(retention_rates),
            'best_platform': max(platform_hooks.items(), key=lambda x: x[1].effectiveness_score)[0],
            'consistency': 1.0 - np.std(effectiveness_scores)
        }


class RetentionCurveAnalyzer:
    """Analyzes viewer retention patterns throughout content."""
    
    def __init__(self):
        self.model = RetentionPredictionRNN()
        self.critical_points = {
            'intro_end': 0.1,  # 10% through content
            'mid_point': 0.5,  # 50% through content
            'climax': 0.8,  # 80% through content
        }
        
    def analyze(self, retention_data: List[Tuple[float, float]]) -> Dict[str, Any]:
        """Analyze retention curve patterns."""
        results = {
            'retention_curve': [],
            'retention_metrics': {},
            'drop_points': [],
            'retention_pattern': None,
            'optimization_points': []
        }
        
        if not retention_data:
            return results
        
        # Sort by timestamp
        retention_data.sort(key=lambda x: x[0])
        timestamps = [r[0] for r in retention_data]
        retention_values = [r[1] for r in retention_data]
        
        # Smooth retention curve
        results['retention_curve'] = self._smooth_retention_curve(
            timestamps, retention_values
        )
        
        # Calculate key metrics
        results['retention_metrics'] = self._calculate_retention_metrics(
            results['retention_curve']
        )
        
        # Identify drop points
        results['drop_points'] = self._identify_drop_points(
            results['retention_curve']
        )
        
        # Classify retention pattern
        results['retention_pattern'] = self._classify_retention_pattern(
            results['retention_curve']
        )
        
        # Find optimization opportunities
        results['optimization_points'] = self._find_optimization_points(
            results['retention_curve'],
            results['drop_points']
        )
        
        return results
    
    def _smooth_retention_curve(self, timestamps: List[float], 
                               values: List[float]) -> List[Dict[str, float]]:
        """Smooth retention curve using interpolation."""
        if len(timestamps) < 2:
            return [{'timestamp': timestamps[0], 'retention': values[0]}]
        
        # Create interpolation function
        f = interp1d(timestamps, values, kind='cubic', fill_value='extrapolate')
        
        # Generate smooth curve
        smooth_timestamps = np.linspace(timestamps[0], timestamps[-1], 100)
        smooth_values = f(smooth_timestamps)
        
        # Ensure values stay in valid range
        smooth_values = np.clip(smooth_values, 0, 1)
        
        return [
            {'timestamp': t, 'retention': v}
            for t, v in zip(smooth_timestamps, smooth_values)
        ]
    
    def _calculate_retention_metrics(self, curve: List[Dict[str, float]]) -> Dict[str, Any]:
        """Calculate key retention metrics."""
        if not curve:
            return {}
        
        retention_values = [p['retention'] for p in curve]
        timestamps = [p['timestamp'] for p in curve]
        
        total_duration = timestamps[-1] - timestamps[0]
        
        metrics = {
            'initial_retention': retention_values[0],
            'final_retention': retention_values[-1],
            'average_retention': np.mean(retention_values),
            'retention_half_life': self._calculate_half_life(timestamps, retention_values),
            'area_under_curve': auc(
                np.array(timestamps) / total_duration,  # Normalize to 0-1
                retention_values
            )
        }
        
        # Calculate retention at critical points
        for point_name, point_pct in self.critical_points.items():
            point_idx = int(len(curve) * point_pct)
            if point_idx < len(curve):
                metrics[f'retention_at_{point_name}'] = retention_values[point_idx]
        
        return metrics
    
    def _calculate_half_life(self, timestamps: List[float], 
                           values: List[float]) -> Optional[float]:
        """Calculate retention half-life (time to lose 50% of audience)."""
        if not values or values[0] == 0:
            return None
        
        half_value = values[0] * 0.5
        
        for i, v in enumerate(values):
            if v <= half_value:
                return timestamps[i]
        
        return None  # Never reached 50% drop
    
    def _identify_drop_points(self, curve: List[Dict[str, float]]) -> List[Dict[str, Any]]:
        """Identify significant retention drop points."""
        drop_points = []
        
        if len(curve) < 3:
            return drop_points
        
        retention_values = [p['retention'] for p in curve]
        timestamps = [p['timestamp'] for p in curve]
        
        # Calculate derivative (rate of change)
        derivatives = np.gradient(retention_values)
        
        # Find significant drops (large negative derivatives)
        drop_threshold = -0.02  # 2% drop per time unit
        
        for i, deriv in enumerate(derivatives):
            if deriv < drop_threshold:
                # Find the extent of the drop
                start_retention = retention_values[i]
                end_idx = i
                
                # Continue until derivative improves
                while end_idx < len(derivatives) - 1 and derivatives[end_idx] < 0:
                    end_idx += 1
                
                end_retention = retention_values[end_idx]
                drop_magnitude = start_retention - end_retention
                
                if drop_magnitude > 0.05:  # At least 5% drop
                    drop_points.append({
                        'timestamp': timestamps[i],
                        'duration': timestamps[end_idx] - timestamps[i],
                        'magnitude': drop_magnitude,
                        'start_retention': start_retention,
                        'end_retention': end_retention,
                        'severity': 'major' if drop_magnitude > 0.15 else 'moderate'
                    })
        
        return drop_points
    
    def _classify_retention_pattern(self, curve: List[Dict[str, float]]) -> Dict[str, Any]:
        """Classify the overall retention pattern."""
        if not curve:
            return {'type': 'unknown'}
        
        retention_values = [p['retention'] for p in curve]
        
        # Calculate pattern characteristics
        initial = retention_values[0]
        final = retention_values[-1]
        average = np.mean(retention_values)
        
        # Linear regression for trend
        x = np.arange(len(retention_values))
        slope, intercept = np.polyfit(x, retention_values, 1)
        
        # Classify pattern
        if slope > -0.001:  # Very gradual decline
            pattern_type = 'steady'
        elif initial - final < 0.2:  # Less than 20% total drop
            pattern_type = 'gradual_decline'
        elif initial > 0.9 and final < 0.3:  # Steep cliff
            pattern_type = 'cliff_drop'
        elif self._has_plateau(retention_values):
            pattern_type = 'plateau'
        else:
            pattern_type = 'standard_decline'
        
        return {
            'type': pattern_type,
            'slope': float(slope),
            'total_drop': initial - final,
            'volatility': np.std(np.diff(retention_values))
        }
    
    def _has_plateau(self, values: List[float]) -> bool:
        """Check if retention curve has a plateau pattern."""
        if len(values) < 20:
            return False
        
        # Look for extended flat sections
        window_size = 10
        for i in range(len(values) - window_size):
            window = values[i:i+window_size]
            if np.std(window) < 0.02:  # Very low variation
                return True
        
        return False
    
    def _find_optimization_points(self, curve: List[Dict[str, float]],
                                drop_points: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Find specific points where retention can be optimized."""
        optimization_points = []
        
        # Add optimization for each major drop
        for drop in drop_points:
            if drop['severity'] == 'major':
                optimization_points.append({
                    'timestamp': drop['timestamp'],
                    'type': 'major_drop',
                    'suggestion': f"Address content issue causing {drop['magnitude']:.1%} drop",
                    'priority': 'high'
                })
        
        # Check for early abandonment
        if curve and len(curve) > 10:
            early_retention = [p['retention'] for p in curve[:10]]
            if early_retention[-1] < 0.7:  # Lost 30% in first 10%
                optimization_points.append({
                    'timestamp': curve[5]['timestamp'],
                    'type': 'early_abandonment',
                    'suggestion': "Strengthen opening to reduce early viewer loss",
                    'priority': 'critical'
                })
        
        return optimization_points


class ShareTriggerAnalyzer:
    """Analyzes patterns that trigger sharing behavior."""
    
    def __init__(self):
        self.model = SharePredictionNet()
        self.share_triggers = {
            'emotional': ['joy', 'surprise', 'anger'],
            'content': ['reveal', 'transformation', 'achievement'],
            'social': ['relatable', 'controversial', 'inspiring'],
            'utility': ['educational', 'helpful', 'informative']
        }
        
    def analyze(self, engagement_data: List[EngagementMetric],
                content_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze share triggers in content."""
        results = {
            'share_moments': [],
            'share_patterns': [],
            'viral_potential': 0.0,
            'share_optimization': []
        }
        
        # Identify moments with high share rates
        share_data = [m for m in engagement_data if m.interaction_type == 'share']
        
        if share_data:
            results['share_moments'] = self._identify_share_moments(
                share_data, engagement_data
            )
        
        # Analyze share patterns
        results['share_patterns'] = self._analyze_share_patterns(
            share_data, content_features
        )
        
        # Calculate viral potential
        results['viral_potential'] = self._calculate_viral_potential(
            engagement_data, content_features
        )
        
        # Generate optimization recommendations
        results['share_optimization'] = self._generate_share_optimizations(
            results['share_patterns'],
            content_features
        )
        
        return results
    
    def _identify_share_moments(self, share_data: List[EngagementMetric],
                              all_data: List[EngagementMetric]) -> List[Dict[str, Any]]:
        """Identify specific moments that triggered shares."""
        share_moments = []
        
        # Group shares by timestamp windows
        time_windows = defaultdict(list)
        window_size = 5.0  # 5 second windows
        
        for share in share_data:
            window = int(share.timestamp / window_size)
            time_windows[window].append(share)
        
        # Find windows with high share concentration
        for window, shares in time_windows.items():
            if len(shares) >= 3:  # At least 3 shares in window
                timestamp = window * window_size
                
                # Find what happened in this window
                moment_features = self._extract_moment_features(
                    timestamp, window_size, all_data
                )
                
                share_moments.append({
                    'timestamp': timestamp,
                    'share_count': len(shares),
                    'share_rate': len(shares) / window_size,
                    'features': moment_features,
                    'trigger_type': self._classify_share_trigger(moment_features)
                })
        
        return sorted(share_moments, key=lambda x: x['share_count'], reverse=True)
    
    def _extract_moment_features(self, timestamp: float, duration: float,
                                all_data: List[EngagementMetric]) -> Dict[str, Any]:
        """Extract features for a specific moment."""
        features = {
            'engagement_spike': False,
            'emotion_peak': False,
            'content_type': 'unknown'
        }
        
        # Check for engagement spike
        moment_data = [
            m for m in all_data 
            if timestamp <= m.timestamp <= timestamp + duration
        ]
        
        if moment_data:
            avg_engagement = np.mean([m.engagement_rate for m in moment_data])
            overall_avg = np.mean([m.engagement_rate for m in all_data])
            
            if avg_engagement > overall_avg * 1.5:
                features['engagement_spike'] = True
        
        return features
    
    def _classify_share_trigger(self, features: Dict[str, Any]) -> str:
        """Classify the type of share trigger."""
        if features.get('emotion_peak'):
            return 'emotional'
        elif features.get('engagement_spike'):
            return 'viral_moment'
        else:
            return 'general'
    
    def _analyze_share_patterns(self, share_data: List[EngagementMetric],
                              content_features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze patterns in sharing behavior."""
        patterns = []
        
        if not share_data:
            return patterns
        
        # Temporal patterns
        timestamps = [s.timestamp for s in share_data]
        
        # Check for early vs late sharing
        total_duration = max(timestamps) if timestamps else 1
        early_shares = sum(1 for t in timestamps if t < total_duration * 0.3)
        late_shares = sum(1 for t in timestamps if t > total_duration * 0.7)
        
        if early_shares > len(share_data) * 0.5:
            patterns.append({
                'type': 'early_sharing',
                'description': 'Most shares occur in first 30% of content',
                'implication': 'Strong hook drives immediate sharing'
            })
        elif late_shares > len(share_data) * 0.5:
            patterns.append({
                'type': 'late_sharing',
                'description': 'Most shares occur in final 30% of content',
                'implication': 'Payoff or conclusion drives sharing'
            })
        
        # Platform patterns
        platform_shares = defaultdict(int)
        for share in share_data:
            platform_shares[share.platform] += 1
        
        if platform_shares:
            dominant_platform = max(platform_shares.items(), key=lambda x: x[1])
            patterns.append({
                'type': 'platform_preference',
                'platform': dominant_platform[0],
                'share_percentage': dominant_platform[1] / len(share_data)
            })
        
        return patterns
    
    def _calculate_viral_potential(self, engagement_data: List[EngagementMetric],
                                 content_features: Dict[str, Any]) -> float:
        """Calculate overall viral potential score."""
        if not engagement_data:
            return 0.0
        
        # Calculate key metrics
        total_engagements = len(engagement_data)
        shares = sum(1 for m in engagement_data if m.interaction_type == 'share')
        comments = sum(1 for m in engagement_data if m.interaction_type == 'comment')
        
        share_rate = shares / total_engagements if total_engagements > 0 else 0
        comment_rate = comments / total_engagements if total_engagements > 0 else 0
        
        # Viral potential factors
        factors = {
            'share_rate': min(share_rate * 10, 1.0),  # Normalize to 0-1
            'comment_rate': min(comment_rate * 5, 1.0),
            'emotion_intensity': content_features.get('avg_emotion_intensity', 0.5),
            'controversy_score': content_features.get('controversy_score', 0.0),
            'novelty_score': content_features.get('novelty_score', 0.5)
        }
        
        # Weighted combination
        weights = {
            'share_rate': 0.4,
            'comment_rate': 0.2,
            'emotion_intensity': 0.2,
            'controversy_score': 0.1,
            'novelty_score': 0.1
        }
        
        viral_potential = sum(
            factors[key] * weights[key] 
            for key in factors
        )
        
        return min(viral_potential, 1.0)
    
    def _generate_share_optimizations(self, patterns: List[Dict[str, Any]],
                                    features: Dict[str, Any]) -> List[str]:
        """Generate recommendations to increase sharing."""
        optimizations = []
        
        # Check for missing high-value triggers
        if not any(p['type'] == 'emotional' for p in patterns):
            optimizations.append(
                "Add emotional peaks (joy, surprise) to trigger sharing"
            )
        
        # Platform-specific optimizations
        platform_prefs = [p for p in patterns if p['type'] == 'platform_preference']
        if platform_prefs:
            dominant = platform_prefs[0]['platform']
            if dominant == 'tiktok':
                optimizations.append(
                    "Include trend participation elements for TikTok sharing"
                )
            elif dominant == 'instagram':
                optimizations.append(
                    "Ensure visually appealing moments for Instagram shares"
                )
        
        # Timing optimizations
        if any(p['type'] == 'late_sharing' for p in patterns):
            optimizations.append(
                "Add shareable moments earlier to increase total shares"
            )
        
        return optimizations


class EngagementPatternAnalyzer:
    """Main engagement pattern analyzer combining all components."""
    
    def __init__(self):
        self.hook_analyzer = HookEffectivenessAnalyzer()
        self.retention_analyzer = RetentionCurveAnalyzer()
        self.share_analyzer = ShareTriggerAnalyzer()
        
    def analyze(self, engagement_data: List[Dict[str, Any]],
                content_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze all engagement patterns."""
        results = {
            'hook_effectiveness': {},
            'retention_analysis': {},
            'share_triggers': {},
            'engagement_insights': []
        }
        
        # Convert raw data to EngagementMetric objects
        metrics = self._create_engagement_metrics(engagement_data)
        
        # Analyze hook effectiveness
        results['hook_effectiveness'] = self.hook_analyzer.analyze(
            metrics, content_features
        )
        
        # Analyze retention patterns
        retention_data = self._extract_retention_data(metrics)
        results['retention_analysis'] = self.retention_analyzer.analyze(
            retention_data
        )
        
        # Analyze share triggers
        results['share_triggers'] = self.share_analyzer.analyze(
            metrics, content_features
        )
        
        # Generate comprehensive insights
        results['engagement_insights'] = self._generate_engagement_insights(results)
        
        return results
    
    def _create_engagement_metrics(self, raw_data: List[Dict[str, Any]]) -> List[EngagementMetric]:
        """Convert raw engagement data to metric objects."""
        metrics = []
        
        for data in raw_data:
            metric = EngagementMetric(
                timestamp=data.get('timestamp', 0),
                view_percentage=data.get('view_percentage', 1.0),
                engagement_rate=data.get('engagement_rate', 0),
                interaction_type=data.get('interaction_type', 'view'),
                platform=data.get('platform', 'unknown'),
                metadata=data.get('metadata', {})
            )
            metrics.append(metric)
        
        return sorted(metrics, key=lambda m: m.timestamp)
    
    def _extract_retention_data(self, metrics: List[EngagementMetric]) -> List[Tuple[float, float]]:
        """Extract retention curve data from metrics."""
        retention_points = {}
        
        for metric in metrics:
            if metric.view_percentage < 1.0:  # Only include actual drop-off data
                retention_points[metric.timestamp] = metric.view_percentage
        
        # Convert to sorted list of tuples
        return sorted(retention_points.items())
    
    def _generate_engagement_insights(self, analysis_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate actionable insights from engagement analysis."""
        insights = []
        
        # Hook insights
        hook_data = analysis_results.get('hook_effectiveness', {})
        hook_analysis = hook_data.get('hook_analysis', {})
        
        if hook_analysis.get('avg_effectiveness', 0) < 0.7:
            insights.append({
                'type': 'hook_improvement',
                'priority': 'high',
                'insight': 'Hook effectiveness below optimal threshold',
                'recommendation': hook_data.get('optimization_suggestions', ['Improve hook'])[0]
            })
        
        # Retention insights
        retention_data = analysis_results.get('retention_analysis', {})
        drop_points = retention_data.get('drop_points', [])
        
        for drop in drop_points[:2]:  # Top 2 drop points
            if drop['severity'] == 'major':
                insights.append({
                    'type': 'retention_drop',
                    'priority': 'high',
                    'timestamp': drop['timestamp'],
                    'insight': f"Major retention drop of {drop['magnitude']:.1%}",
                    'recommendation': 'Review content at this timestamp for issues'
                })
        
        # Share insights
        share_data = analysis_results.get('share_triggers', {})
        viral_potential = share_data.get('viral_potential', 0)
        
        if viral_potential > 0.7:
            insights.append({
                'type': 'viral_potential',
                'priority': 'medium',
                'insight': 'High viral potential detected',
                'recommendation': 'Optimize distribution timing and hashtags'
            })
        elif viral_potential < 0.3:
            share_opts = share_data.get('share_optimization', [])
            if share_opts:
                insights.append({
                    'type': 'low_shareability',
                    'priority': 'medium',
                    'insight': 'Low share potential',
                    'recommendation': share_opts[0]
                })
        
        # Pattern insights
        retention_pattern = retention_data.get('retention_pattern', {})
        if retention_pattern.get('type') == 'cliff_drop':
            insights.append({
                'type': 'retention_pattern',
                'priority': 'critical',
                'insight': 'Cliff drop retention pattern detected',
                'recommendation': 'Major content restructuring needed'
            })
        
        return insights
    
    def create_pattern_metadata(self, pattern_data: Dict[str, Any], pattern_id: str) -> PatternMetadata:
        """Create pattern metadata for storage."""
        # Determine subcategory
        if 'hook_type' in pattern_data:
            subcategory = EngagementPatternType.HOOK_PATTERN.value
        elif 'retention_pattern' in pattern_data:
            subcategory = EngagementPatternType.RETENTION_CURVE.value
        elif 'share_trigger' in pattern_data:
            subcategory = EngagementPatternType.SHARE_TRIGGER.value
        else:
            subcategory = EngagementPatternType.INTERACTION_PATTERN.value
        
        return PatternMetadata(
            pattern_id=pattern_id,
            category=PatternCategory.ENGAGEMENT,
            subcategory=subcategory,
            name=pattern_data.get('name', 'Engagement Pattern'),
            description=pattern_data.get('description', ''),
            platforms=pattern_data.get('platforms', ['tiktok', 'instagram', 'youtube']),
            content_types=pattern_data.get('content_types', ['general']),
            success_metrics={
                'engagement_rate': pattern_data.get('engagement_rate', 0.5),
                'retention_score': pattern_data.get('retention_score', 0.5),
                'viral_potential': pattern_data.get('viral_potential', 0.5)
            },
            tags=pattern_data.get('tags', []),
            confidence_score=pattern_data.get('confidence', 0.7)
        )


# Neural network models for engagement analysis
class HookAnalysisNet(nn.Module):
    """Neural network for hook effectiveness analysis."""
    
    def __init__(self, input_size=64, hidden_size=128):
        super(HookAnalysisNet, self).__init__()
        self.fc1 = nn.Linear(input_size, hidden_size)
        self.fc2 = nn.Linear(hidden_size, hidden_size // 2)
        self.fc3 = nn.Linear(hidden_size // 2, 1)
        self.dropout = nn.Dropout(0.2)
        
    def forward(self, x):
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        x = F.relu(self.fc2(x))
        x = self.dropout(x)
        x = torch.sigmoid(self.fc3(x))
        return x


class RetentionPredictionRNN(nn.Module):
    """RNN for retention curve prediction."""
    
    def __init__(self, input_size=10, hidden_size=64, num_layers=2):
        super(RetentionPredictionRNN, self).__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, 
                           batch_first=True, dropout=0.2)
        self.fc = nn.Linear(hidden_size, 1)
        
    def forward(self, x):
        lstm_out, _ = self.lstm(x)
        output = torch.sigmoid(self.fc(lstm_out))
        return output


class SharePredictionNet(nn.Module):
    """Network for predicting share likelihood."""
    
    def __init__(self, feature_size=32, hidden_size=64):
        super(SharePredictionNet, self).__init__()
        self.feature_extractor = nn.Sequential(
            nn.Linear(feature_size, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU()
        )
        self.share_predictor = nn.Linear(hidden_size // 2, 1)
        
    def forward(self, x):
        features = self.feature_extractor(x)
        share_prob = torch.sigmoid(self.share_predictor(features))
        return share_prob