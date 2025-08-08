"""
Pattern Success Correlator

Analyzes correlation between patterns and success metrics to identify
which patterns contribute most to viral performance.
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import defaultdict
import json
from pathlib import Path
from scipy.stats import pearsonr, spearmanr
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import pandas as pd

@dataclass
class PatternCorrelation:
    """Pattern correlation data"""
    pattern_id: str
    pattern_type: str
    correlation_score: float
    confidence_level: float
    sample_size: int
    success_rate: float
    avg_viral_score: float
    platform_performance: Dict[str, float]
    temporal_trends: Dict[str, float]

@dataclass
class CorrelationAnalysis:
    """Complete correlation analysis results"""
    clip_id: str
    timestamp: datetime
    pattern_correlations: Dict[str, PatternCorrelation]
    overall_correlation_score: float
    strongest_patterns: List[str]
    weakest_patterns: List[str]
    recommendations: List[str]
    confidence_score: float

class PatternSuccessCorrelator:
    """
    Comprehensive pattern success correlation analysis
    
    Features:
    - Pattern-to-success correlation analysis
    - Multi-platform correlation tracking
    - Temporal pattern analysis
    - Success prediction based on patterns
    - Pattern recommendation engine
    """
    
    def __init__(self, pattern_database_path: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        
        # Pattern database
        self.pattern_database = self._load_pattern_database(pattern_database_path)
        self.success_database = defaultdict(list)
        
        # Correlation cache
        self.correlation_cache = {}
        self.analysis_history = []
        
        # Configuration
        self.min_sample_size = 10
        self.correlation_threshold = 0.3
        self.confidence_threshold = 0.7
        
        # Pattern types
        self.pattern_types = [
            'visual_patterns',
            'audio_patterns',
            'temporal_patterns',
            'emotional_patterns',
            'content_patterns',
            'engagement_patterns',
            'platform_patterns'
        ]
        
        # Platform weights
        self.platform_weights = {
            'tiktok': {'temporal_patterns': 0.9, 'audio_patterns': 0.8, 'visual_patterns': 0.7},
            'instagram': {'visual_patterns': 0.9, 'content_patterns': 0.8, 'emotional_patterns': 0.7},
            'youtube': {'content_patterns': 0.9, 'engagement_patterns': 0.8, 'temporal_patterns': 0.7},
            'twitter': {'content_patterns': 0.9, 'temporal_patterns': 0.8, 'engagement_patterns': 0.7}
        }
        
        self.logger.info("PatternSuccessCorrelator initialized")
    
    def _load_pattern_database(self, database_path: Optional[str]) -> Dict[str, Any]:
        """Load pattern database from file or create empty one"""
        if database_path and Path(database_path).exists():
            try:
                with open(database_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"Failed to load pattern database: {e}")
        
        # Return empty database structure
        return {
            'patterns': {},
            'success_metrics': {},
            'correlations': {},
            'metadata': {
                'created': datetime.now().isoformat(),
                'version': '1.0',
                'total_patterns': 0,
                'total_clips': 0
            }
        }
    
    def analyze_pattern_correlation(self, clip_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Analyze pattern correlation for a clip
        
        Args:
            clip_data: Complete clip data with patterns and features
            
        Returns:
            Dictionary of pattern correlations
        """
        try:
            clip_id = clip_data.get('id', f"clip_{int(datetime.now().timestamp())}")
            
            # Extract patterns from clip
            clip_patterns = self._extract_clip_patterns(clip_data)
            
            # Analyze correlations
            pattern_correlations = {}
            
            for pattern_type in self.pattern_types:
                if pattern_type in clip_patterns:
                    correlation = self._analyze_pattern_type_correlation(
                        pattern_type, clip_patterns[pattern_type], clip_data
                    )
                    pattern_correlations[pattern_type] = correlation
            
            # Calculate overall correlation
            overall_correlation = self._calculate_overall_correlation(pattern_correlations)
            
            # Update success database
            self._update_success_database(clip_id, clip_patterns, clip_data)
            
            # Cache results
            self._cache_correlation_results(clip_id, pattern_correlations, overall_correlation)
            
            return {
                'overall_correlation': overall_correlation,
                **pattern_correlations
            }
            
        except Exception as e:
            self.logger.error(f"Failed to analyze pattern correlation: {e}")
            return {}
    
    def _extract_clip_patterns(self, clip_data: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
        """Extract patterns from clip data"""
        patterns = {}
        
        # Visual patterns
        if 'visual_analysis' in clip_data:
            visual_data = clip_data['visual_analysis']
            patterns['visual_patterns'] = [
                {
                    'id': 'color_palette',
                    'features': visual_data.get('color_features', {}),
                    'strength': visual_data.get('color_harmony', 0)
                },
                {
                    'id': 'composition',
                    'features': visual_data.get('composition_features', {}),
                    'strength': visual_data.get('composition_score', 0)
                },
                {
                    'id': 'movement',
                    'features': visual_data.get('movement_features', {}),
                    'strength': visual_data.get('movement_intensity', 0)
                }
            ]
        
        # Audio patterns
        if 'audio_analysis' in clip_data:
            audio_data = clip_data['audio_analysis']
            patterns['audio_patterns'] = [
                {
                    'id': 'rhythm',
                    'features': audio_data.get('rhythm_features', {}),
                    'strength': audio_data.get('rhythm_consistency', 0)
                },
                {
                    'id': 'melody',
                    'features': audio_data.get('melody_features', {}),
                    'strength': audio_data.get('melody_strength', 0)
                },
                {
                    'id': 'voice_pattern',
                    'features': audio_data.get('voice_features', {}),
                    'strength': audio_data.get('voice_clarity', 0)
                }
            ]
        
        # Temporal patterns
        if 'temporal_analysis' in clip_data:
            temporal_data = clip_data['temporal_analysis']
            patterns['temporal_patterns'] = [
                {
                    'id': 'pacing',
                    'features': temporal_data.get('pacing_features', {}),
                    'strength': temporal_data.get('pacing_quality', 0)
                },
                {
                    'id': 'transitions',
                    'features': temporal_data.get('transition_features', {}),
                    'strength': temporal_data.get('transition_smoothness', 0)
                },
                {
                    'id': 'timing',
                    'features': temporal_data.get('timing_features', {}),
                    'strength': temporal_data.get('timing_precision', 0)
                }
            ]
        
        # Emotional patterns
        if 'emotion_analysis' in clip_data:
            emotion_data = clip_data['emotion_analysis']
            patterns['emotional_patterns'] = [
                {
                    'id': 'emotional_arc',
                    'features': emotion_data.get('arc_features', {}),
                    'strength': emotion_data.get('arc_completeness', 0)
                },
                {
                    'id': 'peak_emotions',
                    'features': emotion_data.get('peak_features', {}),
                    'strength': emotion_data.get('peak_intensity', 0)
                },
                {
                    'id': 'emotional_consistency',
                    'features': emotion_data.get('consistency_features', {}),
                    'strength': emotion_data.get('consistency_score', 0)
                }
            ]
        
        # Content patterns
        if 'content_analysis' in clip_data:
            content_data = clip_data['content_analysis']
            patterns['content_patterns'] = [
                {
                    'id': 'story_structure',
                    'features': content_data.get('story_features', {}),
                    'strength': content_data.get('story_completeness', 0)
                },
                {
                    'id': 'hook_patterns',
                    'features': content_data.get('hook_features', {}),
                    'strength': content_data.get('hook_strength', 0)
                },
                {
                    'id': 'call_to_action',
                    'features': content_data.get('cta_features', {}),
                    'strength': content_data.get('cta_effectiveness', 0)
                }
            ]
        
        # Engagement patterns
        if 'engagement_analysis' in clip_data:
            engagement_data = clip_data['engagement_analysis']
            patterns['engagement_patterns'] = [
                {
                    'id': 'retention_curve',
                    'features': engagement_data.get('retention_features', {}),
                    'strength': engagement_data.get('predicted_retention', 0)
                },
                {
                    'id': 'interaction_triggers',
                    'features': engagement_data.get('interaction_features', {}),
                    'strength': engagement_data.get('interaction_potential', 0)
                },
                {
                    'id': 'shareability_elements',
                    'features': engagement_data.get('shareability_features', {}),
                    'strength': engagement_data.get('shareability_score', 0)
                }
            ]
        
        # Platform patterns
        target_platform = clip_data.get('target_platform', 'general')
        if 'platform_analysis' in clip_data:
            platform_data = clip_data['platform_analysis']
            patterns['platform_patterns'] = [
                {
                    'id': f'{target_platform}_optimization',
                    'features': platform_data.get(target_platform, {}),
                    'strength': platform_data.get(target_platform, {}).get('optimization_score', 0)
                }
            ]
        
        return patterns
    
    def _analyze_pattern_type_correlation(self, pattern_type: str, patterns: List[Dict[str, Any]], 
                                        clip_data: Dict[str, Any]) -> float:
        """Analyze correlation for a specific pattern type"""
        
        # Get historical data for this pattern type
        historical_data = self._get_historical_pattern_data(pattern_type)
        
        if len(historical_data) < self.min_sample_size:
            return 0.5  # Default correlation for insufficient data
        
        # Calculate correlation with success metrics
        pattern_scores = []
        success_scores = []
        
        for pattern in patterns:
            pattern_strength = pattern.get('strength', 0)
            pattern_scores.append(pattern_strength)
            
            # Get success score from viral score or engagement prediction
            success_score = clip_data.get('viral_score', 0)
            if success_score == 0:
                success_score = clip_data.get('engagement_prediction', {}).get('overall', 0)
            success_scores.append(success_score)
        
        # Add historical data
        for hist_data in historical_data:
            pattern_scores.append(hist_data['pattern_strength'])
            success_scores.append(hist_data['success_score'])
        
        # Calculate correlation
        if len(pattern_scores) >= 2 and len(success_scores) >= 2:
            correlation, p_value = pearsonr(pattern_scores, success_scores)
            
            # Adjust correlation based on confidence
            if p_value > 0.05:  # Not statistically significant
                correlation *= 0.5
            
            return max(0, min(1, correlation))
        
        return 0.5
    
    def _get_historical_pattern_data(self, pattern_type: str) -> List[Dict[str, Any]]:
        """Get historical data for pattern type"""
        if pattern_type not in self.success_database:
            return []
        
        return self.success_database[pattern_type][-100:]  # Last 100 entries
    
    def _calculate_overall_correlation(self, pattern_correlations: Dict[str, float]) -> float:
        """Calculate overall correlation score"""
        if not pattern_correlations:
            return 0.0
        
        # Weight different pattern types
        weights = {
            'visual_patterns': 0.2,
            'audio_patterns': 0.15,
            'temporal_patterns': 0.15,
            'emotional_patterns': 0.15,
            'content_patterns': 0.2,
            'engagement_patterns': 0.1,
            'platform_patterns': 0.05
        }
        
        weighted_sum = 0
        total_weight = 0
        
        for pattern_type, correlation in pattern_correlations.items():
            weight = weights.get(pattern_type, 0.1)
            weighted_sum += correlation * weight
            total_weight += weight
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0
    
    def _update_success_database(self, clip_id: str, patterns: Dict[str, List[Dict[str, Any]]], 
                               clip_data: Dict[str, Any]):
        """Update success database with new data"""
        
        # Extract success metrics
        viral_score = clip_data.get('viral_score', 0)
        engagement_score = clip_data.get('engagement_prediction', {}).get('overall', 0)
        quality_score = clip_data.get('quality_score', 0)
        
        success_score = np.mean([viral_score, engagement_score, quality_score])
        
        # Update database for each pattern type
        for pattern_type, pattern_list in patterns.items():
            for pattern in pattern_list:
                entry = {
                    'clip_id': clip_id,
                    'timestamp': datetime.now().isoformat(),
                    'pattern_id': pattern['id'],
                    'pattern_strength': pattern['strength'],
                    'success_score': success_score,
                    'viral_score': viral_score,
                    'engagement_score': engagement_score,
                    'quality_score': quality_score,
                    'platform': clip_data.get('target_platform', 'general'),
                    'features': pattern.get('features', {})
                }
                
                self.success_database[pattern_type].append(entry)
        
        # Maintain database size
        for pattern_type in self.success_database:
            if len(self.success_database[pattern_type]) > 1000:
                self.success_database[pattern_type] = self.success_database[pattern_type][-500:]
    
    def _cache_correlation_results(self, clip_id: str, pattern_correlations: Dict[str, float], 
                                 overall_correlation: float):
        """Cache correlation results"""
        self.correlation_cache[clip_id] = {
            'timestamp': datetime.now().isoformat(),
            'pattern_correlations': pattern_correlations,
            'overall_correlation': overall_correlation
        }
        
        # Maintain cache size
        if len(self.correlation_cache) > 1000:
            # Remove oldest entries
            oldest_keys = sorted(self.correlation_cache.keys(), 
                               key=lambda k: self.correlation_cache[k]['timestamp'])
            for key in oldest_keys[:100]:
                del self.correlation_cache[key]
    
    def get_pattern_success_trends(self, time_window: int = 24) -> Dict[str, Any]:
        """Get pattern success trends over time window"""
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        
        trends = {}
        
        for pattern_type in self.pattern_types:
            if pattern_type not in self.success_database:
                continue
            
            # Filter recent data
            recent_data = [
                entry for entry in self.success_database[pattern_type]
                if datetime.fromisoformat(entry['timestamp']) >= cutoff_time
            ]
            
            if not recent_data:
                continue
            
            # Calculate trends
            success_scores = [entry['success_score'] for entry in recent_data]
            pattern_strengths = [entry['pattern_strength'] for entry in recent_data]
            
            if len(success_scores) >= 2:
                correlation, p_value = pearsonr(pattern_strengths, success_scores)
                
                trends[pattern_type] = {
                    'correlation': correlation,
                    'p_value': p_value,
                    'sample_size': len(recent_data),
                    'avg_success': np.mean(success_scores),
                    'avg_strength': np.mean(pattern_strengths),
                    'success_range': [min(success_scores), max(success_scores)],
                    'strength_range': [min(pattern_strengths), max(pattern_strengths)]
                }
        
        return trends
    
    def get_top_performing_patterns(self, pattern_type: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top performing patterns of a specific type"""
        if pattern_type not in self.success_database:
            return []
        
        # Group by pattern ID and calculate average success
        pattern_performance = defaultdict(list)
        
        for entry in self.success_database[pattern_type]:
            pattern_id = entry['pattern_id']
            pattern_performance[pattern_id].append(entry['success_score'])
        
        # Calculate average performance
        pattern_averages = []
        for pattern_id, scores in pattern_performance.items():
            if len(scores) >= 3:  # Minimum sample size
                avg_score = np.mean(scores)
                std_score = np.std(scores)
                pattern_averages.append({
                    'pattern_id': pattern_id,
                    'avg_success': avg_score,
                    'std_success': std_score,
                    'sample_size': len(scores),
                    'confidence': 1.0 - (std_score / avg_score) if avg_score > 0 else 0
                })
        
        # Sort by average success and return top performers
        pattern_averages.sort(key=lambda x: x['avg_success'], reverse=True)
        return pattern_averages[:limit]
    
    def get_pattern_recommendations(self, clip_data: Dict[str, Any]) -> List[str]:
        """Get pattern-based recommendations for improving clip performance"""
        recommendations = []
        
        # Analyze current patterns
        current_patterns = self._extract_clip_patterns(clip_data)
        
        # Check each pattern type
        for pattern_type in self.pattern_types:
            top_patterns = self.get_top_performing_patterns(pattern_type, 5)
            
            if not top_patterns:
                continue
            
            # Check if current clip has weak patterns in this category
            current_strength = 0
            if pattern_type in current_patterns:
                strengths = [p['strength'] for p in current_patterns[pattern_type]]
                current_strength = np.mean(strengths) if strengths else 0
            
            if current_strength < 0.6:  # Weak pattern
                best_pattern = top_patterns[0]
                recommendations.append(
                    f"Improve {pattern_type.replace('_', ' ')}: "
                    f"Consider incorporating '{best_pattern['pattern_id']}' pattern "
                    f"(avg success: {best_pattern['avg_success']:.2f})"
                )
        
        return recommendations
    
    def get_correlation_summary(self, time_window: int = 24) -> Dict[str, Any]:
        """Get correlation analysis summary"""
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        
        # Get recent correlations
        recent_correlations = []
        for clip_id, data in self.correlation_cache.items():
            if datetime.fromisoformat(data['timestamp']) >= cutoff_time:
                recent_correlations.append(data)
        
        if not recent_correlations:
            return {}
        
        # Calculate summary statistics
        overall_correlations = [data['overall_correlation'] for data in recent_correlations]
        
        # Pattern type statistics
        pattern_stats = {}
        for pattern_type in self.pattern_types:
            pattern_correlations = []
            for data in recent_correlations:
                if pattern_type in data['pattern_correlations']:
                    pattern_correlations.append(data['pattern_correlations'][pattern_type])
            
            if pattern_correlations:
                pattern_stats[pattern_type] = {
                    'mean': np.mean(pattern_correlations),
                    'std': np.std(pattern_correlations),
                    'min': min(pattern_correlations),
                    'max': max(pattern_correlations),
                    'count': len(pattern_correlations)
                }
        
        return {
            'time_window_hours': time_window,
            'total_analyses': len(recent_correlations),
            'overall_correlation': {
                'mean': np.mean(overall_correlations),
                'std': np.std(overall_correlations),
                'min': min(overall_correlations),
                'max': max(overall_correlations)
            },
            'pattern_type_stats': pattern_stats,
            'trends': self.get_pattern_success_trends(time_window)
        }
    
    def export_correlation_data(self, format: str = 'json') -> str:
        """Export correlation data"""
        if format == 'json':
            export_data = {
                'export_timestamp': datetime.now().isoformat(),
                'correlation_cache': self.correlation_cache,
                'success_database': dict(self.success_database),
                'summary': self.get_correlation_summary()
            }
            return json.dumps(export_data, indent=2, default=str)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def save_pattern_database(self, filepath: str):
        """Save pattern database to file"""
        try:
            self.pattern_database['success_database'] = dict(self.success_database)
            self.pattern_database['correlation_cache'] = self.correlation_cache
            self.pattern_database['metadata']['last_updated'] = datetime.now().isoformat()
            
            with open(filepath, 'w') as f:
                json.dump(self.pattern_database, f, indent=2, default=str)
            
            self.logger.info(f"Pattern database saved to {filepath}")
        except Exception as e:
            self.logger.error(f"Failed to save pattern database: {e}")