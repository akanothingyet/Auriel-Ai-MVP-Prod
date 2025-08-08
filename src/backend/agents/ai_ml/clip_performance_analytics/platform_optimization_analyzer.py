"""
Platform Optimization Analyzer

Analyzes platform-specific performance metrics and optimization opportunities
for TikTok, Instagram, YouTube, Twitter, and other platforms.
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import defaultdict
import json

@dataclass
class PlatformMetrics:
    """Platform-specific performance metrics"""
    platform: str
    optimization_score: float
    format_compliance: float
    duration_optimization: float
    aspect_ratio_score: float
    content_suitability: float
    engagement_prediction: float
    viral_potential: float
    platform_trends_alignment: float
    algorithm_compatibility: float
    recommendations: List[str]
    confidence: float

@dataclass
class PlatformComparison:
    """Cross-platform comparison data"""
    clip_id: str
    timestamp: datetime
    platform_metrics: Dict[str, PlatformMetrics]
    best_platform: str
    worst_platform: str
    optimization_opportunities: List[str]
    cross_platform_score: float

class PlatformOptimizationAnalyzer:
    """
    Comprehensive platform optimization analysis
    
    Features:
    - Platform-specific metric analysis
    - Cross-platform performance comparison
    - Optimization recommendations
    - Trend alignment analysis
    - Algorithm compatibility assessment
    """
    
    def __init__(self, platforms: List[str] = None):
        self.logger = logging.getLogger(__name__)
        
        self.platforms = platforms or ['tiktok', 'instagram', 'youtube', 'twitter']
        
        # Platform specifications
        self.platform_specs = {
            'tiktok': {
                'aspect_ratios': {'9:16': 1.0, '1:1': 0.7, '16:9': 0.3},
                'duration_range': (15, 60),  # seconds
                'optimal_duration': 30,
                'max_file_size': 72 * 1024 * 1024,  # 72MB
                'preferred_formats': ['mp4', 'mov'],
                'frame_rate_range': (23, 60),
                'resolution_preferences': {'1080x1920': 1.0, '720x1280': 0.8},
                'content_preferences': {
                    'trending_audio': 0.9,
                    'quick_cuts': 0.8,
                    'text_overlay': 0.7,
                    'trending_effects': 0.8,
                    'hook_in_3s': 0.9
                }
            },
            'instagram': {
                'aspect_ratios': {'1:1': 1.0, '4:5': 0.9, '9:16': 0.8, '16:9': 0.6},
                'duration_range': (3, 60),
                'optimal_duration': 15,
                'max_file_size': 100 * 1024 * 1024,  # 100MB
                'preferred_formats': ['mp4', 'mov'],
                'frame_rate_range': (23, 60),
                'resolution_preferences': {'1080x1080': 1.0, '1080x1350': 0.9},
                'content_preferences': {
                    'visual_appeal': 0.9,
                    'aesthetic_consistency': 0.8,
                    'story_narrative': 0.7,
                    'user_generated': 0.6,
                    'branded_content': 0.5
                }
            },
            'youtube': {
                'aspect_ratios': {'16:9': 1.0, '9:16': 0.7, '1:1': 0.5},
                'duration_range': (60, 900),  # 1-15 minutes for shorts
                'optimal_duration': 90,
                'max_file_size': 256 * 1024 * 1024,  # 256MB
                'preferred_formats': ['mp4', 'mov', 'webm'],
                'frame_rate_range': (24, 60),
                'resolution_preferences': {'1920x1080': 1.0, '1280x720': 0.8},
                'content_preferences': {
                    'educational_value': 0.8,
                    'retention_hooks': 0.9,
                    'thumbnail_quality': 0.7,
                    'title_optimization': 0.8,
                    'description_detail': 0.6
                }
            },
            'twitter': {
                'aspect_ratios': {'16:9': 1.0, '1:1': 0.8, '9:16': 0.6},
                'duration_range': (3, 140),
                'optimal_duration': 30,
                'max_file_size': 512 * 1024 * 1024,  # 512MB
                'preferred_formats': ['mp4', 'mov'],
                'frame_rate_range': (24, 60),
                'resolution_preferences': {'1280x720': 1.0, '1920x1080': 0.9},
                'content_preferences': {
                    'news_relevance': 0.8,
                    'viral_potential': 0.9,
                    'conversation_starter': 0.8,
                    'trending_topics': 0.7,
                    'shareability': 0.9
                }
            }
        }
        
        # Performance tracking
        self.performance_history = defaultdict(list)
        self.platform_trends = defaultdict(dict)
        
        self.logger.info(f"PlatformOptimizationAnalyzer initialized for platforms: {self.platforms}")
    
    def analyze_platform_metrics(self, clip_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze platform-specific metrics for a clip
        
        Args:
            clip_data: Complete clip data with technical and content features
            
        Returns:
            Dictionary of platform metrics and analysis
        """
        try:
            clip_id = clip_data.get('id', f"clip_{int(datetime.now().timestamp())}")
            
            # Analyze each platform
            platform_metrics = {}
            
            for platform in self.platforms:
                metrics = self._analyze_single_platform(platform, clip_data)
                platform_metrics[platform] = metrics
            
            # Create comparison
            comparison = self._create_platform_comparison(clip_id, platform_metrics)
            
            # Update performance history
            self._update_performance_history(clip_id, platform_metrics)
            
            return {
                'platform_metrics': platform_metrics,
                'comparison': comparison,
                'recommendations': self._generate_platform_recommendations(platform_metrics),
                'optimization_opportunities': self._identify_optimization_opportunities(platform_metrics)
            }
            
        except Exception as e:
            self.logger.error(f"Failed to analyze platform metrics: {e}")
            return {}
    
    def _analyze_single_platform(self, platform: str, clip_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze metrics for a single platform"""
        
        if platform not in self.platform_specs:
            return {'error': f'Unsupported platform: {platform}'}
        
        specs = self.platform_specs[platform]
        
        # Technical compliance analysis
        format_compliance = self._analyze_format_compliance(clip_data, specs)
        duration_optimization = self._analyze_duration_optimization(clip_data, specs)
        aspect_ratio_score = self._analyze_aspect_ratio(clip_data, specs)
        
        # Content analysis
        content_suitability = self._analyze_content_suitability(clip_data, specs)
        engagement_prediction = self._predict_platform_engagement(clip_data, platform)
        viral_potential = self._analyze_viral_potential(clip_data, platform)
        
        # Trend analysis
        trends_alignment = self._analyze_trends_alignment(clip_data, platform)
        algorithm_compatibility = self._analyze_algorithm_compatibility(clip_data, platform)
        
        # Calculate overall optimization score
        optimization_score = np.mean([
            format_compliance,
            duration_optimization,
            aspect_ratio_score,
            content_suitability,
            engagement_prediction,
            viral_potential,
            trends_alignment,
            algorithm_compatibility
        ])
        
        # Generate recommendations
        recommendations = self._generate_platform_specific_recommendations(
            platform, clip_data, {
                'format_compliance': format_compliance,
                'duration_optimization': duration_optimization,
                'aspect_ratio_score': aspect_ratio_score,
                'content_suitability': content_suitability,
                'engagement_prediction': engagement_prediction,
                'viral_potential': viral_potential,
                'trends_alignment': trends_alignment,
                'algorithm_compatibility': algorithm_compatibility
            }
        )
        
        # Calculate confidence
        confidence = self._calculate_platform_confidence(platform, optimization_score)
        
        return {
            'platform': platform,
            'optimization_score': optimization_score,
            'format_compliance': format_compliance,
            'duration_optimization': duration_optimization,
            'aspect_ratio_score': aspect_ratio_score,
            'content_suitability': content_suitability,
            'engagement_prediction': engagement_prediction,
            'viral_potential': viral_potential,
            'trends_alignment': trends_alignment,
            'algorithm_compatibility': algorithm_compatibility,
            'recommendations': recommendations,
            'confidence': confidence
        }
    
    def _analyze_format_compliance(self, clip_data: Dict[str, Any], specs: Dict[str, Any]) -> float:
        """Analyze format compliance score"""
        score = 0.0
        
        # Check video format
        video_format = clip_data.get('technical_specs', {}).get('format', '').lower()
        if video_format in specs['preferred_formats']:
            score += 0.3
        
        # Check file size
        file_size = clip_data.get('technical_specs', {}).get('file_size', 0)
        if file_size <= specs['max_file_size']:
            score += 0.2
        else:
            # Penalty for oversized files
            ratio = specs['max_file_size'] / file_size
            score += 0.2 * ratio
        
        # Check frame rate
        frame_rate = clip_data.get('technical_specs', {}).get('frame_rate', 30)
        min_fps, max_fps = specs['frame_rate_range']
        if min_fps <= frame_rate <= max_fps:
            score += 0.2
        
        # Check resolution
        resolution = clip_data.get('technical_specs', {}).get('resolution', '')
        if resolution in specs['resolution_preferences']:
            score += 0.3 * specs['resolution_preferences'][resolution]
        
        return min(score, 1.0)
    
    def _analyze_duration_optimization(self, clip_data: Dict[str, Any], specs: Dict[str, Any]) -> float:
        """Analyze duration optimization score"""
        duration = clip_data.get('technical_specs', {}).get('duration', 0)
        
        min_duration, max_duration = specs['duration_range']
        optimal_duration = specs['optimal_duration']
        
        # Check if within range
        if duration < min_duration or duration > max_duration:
            # Penalty for out-of-range duration
            if duration < min_duration:
                ratio = duration / min_duration
            else:
                ratio = max_duration / duration
            return max(0.1, ratio * 0.5)
        
        # Calculate optimization based on distance from optimal
        distance_from_optimal = abs(duration - optimal_duration)
        max_distance = max(optimal_duration - min_duration, max_duration - optimal_duration)
        
        if max_distance > 0:
            score = 1.0 - (distance_from_optimal / max_distance)
        else:
            score = 1.0
        
        return max(0.1, score)
    
    def _analyze_aspect_ratio(self, clip_data: Dict[str, Any], specs: Dict[str, Any]) -> float:
        """Analyze aspect ratio score"""
        width = clip_data.get('technical_specs', {}).get('width', 1920)
        height = clip_data.get('technical_specs', {}).get('height', 1080)
        
        # Calculate aspect ratio
        aspect_ratio = width / height
        
        # Convert to standard ratio strings
        ratio_string = self._get_aspect_ratio_string(aspect_ratio)
        
        return specs['aspect_ratios'].get(ratio_string, 0.1)
    
    def _get_aspect_ratio_string(self, ratio: float) -> str:
        """Convert aspect ratio to string format"""
        if abs(ratio - 16/9) < 0.1:
            return '16:9'
        elif abs(ratio - 9/16) < 0.1:
            return '9:16'
        elif abs(ratio - 1.0) < 0.1:
            return '1:1'
        elif abs(ratio - 4/5) < 0.1:
            return '4:5'
        else:
            return 'custom'
    
    def _analyze_content_suitability(self, clip_data: Dict[str, Any], specs: Dict[str, Any]) -> float:
        """Analyze content suitability for platform"""
        content_score = 0.0
        content_preferences = specs['content_preferences']
        
        # Check each content preference
        for preference, weight in content_preferences.items():
            feature_score = self._evaluate_content_feature(clip_data, preference)
            content_score += feature_score * weight
        
        # Normalize by total weight
        total_weight = sum(content_preferences.values())
        return content_score / total_weight if total_weight > 0 else 0.0
    
    def _evaluate_content_feature(self, clip_data: Dict[str, Any], feature: str) -> float:
        """Evaluate specific content feature"""
        content_analysis = clip_data.get('content_analysis', {})
        
        feature_mapping = {
            'trending_audio': content_analysis.get('audio_trends', 0),
            'quick_cuts': content_analysis.get('edit_pace', 0),
            'text_overlay': content_analysis.get('text_presence', 0),
            'trending_effects': content_analysis.get('effects_trend_alignment', 0),
            'hook_in_3s': content_analysis.get('hook_timing', 0),
            'visual_appeal': content_analysis.get('visual_quality', 0),
            'aesthetic_consistency': content_analysis.get('aesthetic_score', 0),
            'story_narrative': content_analysis.get('story_completeness', 0),
            'user_generated': content_analysis.get('ugc_style', 0),
            'branded_content': content_analysis.get('brand_elements', 0),
            'educational_value': content_analysis.get('educational_content', 0),
            'retention_hooks': content_analysis.get('retention_elements', 0),
            'thumbnail_quality': content_analysis.get('thumbnail_score', 0),
            'title_optimization': content_analysis.get('title_quality', 0),
            'description_detail': content_analysis.get('description_quality', 0),
            'news_relevance': content_analysis.get('news_value', 0),
            'viral_potential': content_analysis.get('viral_elements', 0),
            'conversation_starter': content_analysis.get('discussion_potential', 0),
            'trending_topics': content_analysis.get('trend_relevance', 0),
            'shareability': content_analysis.get('shareability_score', 0)
        }
        
        return feature_mapping.get(feature, 0.5)
    
    def _predict_platform_engagement(self, clip_data: Dict[str, Any], platform: str) -> float:
        """Predict engagement for specific platform"""
        engagement_features = clip_data.get('engagement_features', {})
        
        # Platform-specific engagement factors
        platform_factors = {
            'tiktok': ['retention_rate', 'shares', 'comments', 'completion_rate'],
            'instagram': ['likes', 'shares', 'saves', 'comments'],
            'youtube': ['watch_time', 'subscribers', 'comments', 'likes'],
            'twitter': ['retweets', 'likes', 'replies', 'impressions']
        }
        
        factors = platform_factors.get(platform, ['engagement_rate'])
        
        # Calculate weighted engagement prediction
        engagement_scores = []
        for factor in factors:
            score = engagement_features.get(f'predicted_{factor}', 0.5)
            engagement_scores.append(score)
        
        return np.mean(engagement_scores) if engagement_scores else 0.5
    
    def _analyze_viral_potential(self, clip_data: Dict[str, Any], platform: str) -> float:
        """Analyze viral potential for specific platform"""
        viral_score = clip_data.get('viral_score', 0.5)
        
        # Platform-specific viral factors
        platform_viral_factors = {
            'tiktok': 1.2,  # Higher viral potential
            'instagram': 1.0,
            'youtube': 0.8,
            'twitter': 1.1
        }
        
        platform_factor = platform_viral_factors.get(platform, 1.0)
        adjusted_score = viral_score * platform_factor
        
        return min(adjusted_score, 1.0)
    
    def _analyze_trends_alignment(self, clip_data: Dict[str, Any], platform: str) -> float:
        """Analyze alignment with current platform trends"""
        trend_analysis = clip_data.get('trend_analysis', {})
        
        # Get platform-specific trend alignment
        platform_trends = trend_analysis.get(platform, {})
        
        trend_scores = []
        for trend_type in ['content_trends', 'audio_trends', 'visual_trends', 'hashtag_trends']:
            score = platform_trends.get(trend_type, 0.5)
            trend_scores.append(score)
        
        return np.mean(trend_scores) if trend_scores else 0.5
    
    def _analyze_algorithm_compatibility(self, clip_data: Dict[str, Any], platform: str) -> float:
        """Analyze compatibility with platform algorithm"""
        algorithm_score = 0.0
        
        # Platform-specific algorithm factors
        algorithm_factors = {
            'tiktok': {
                'completion_rate': 0.3,
                'early_engagement': 0.25,
                'trending_elements': 0.2,
                'user_interaction': 0.15,
                'watch_time': 0.1
            },
            'instagram': {
                'engagement_rate': 0.3,
                'saves': 0.2,
                'time_spent': 0.2,
                'shares': 0.15,
                'comments': 0.15
            },
            'youtube': {
                'watch_time': 0.4,
                'click_through_rate': 0.2,
                'engagement_rate': 0.2,
                'subscriber_growth': 0.1,
                'retention_rate': 0.1
            },
            'twitter': {
                'retweet_rate': 0.3,
                'engagement_velocity': 0.25,
                'relevance_score': 0.2,
                'conversation_rate': 0.15,
                'impression_rate': 0.1
            }
        }
        
        factors = algorithm_factors.get(platform, {})
        
        for factor, weight in factors.items():
            # Get factor score from clip data
            factor_score = clip_data.get('algorithm_analysis', {}).get(factor, 0.5)
            algorithm_score += factor_score * weight
        
        return algorithm_score
    
    def _generate_platform_specific_recommendations(self, platform: str, clip_data: Dict[str, Any], 
                                                  scores: Dict[str, float]) -> List[str]:
        """Generate platform-specific recommendations"""
        recommendations = []
        
        # Check each score and generate recommendations
        if scores['format_compliance'] < 0.7:
            recommendations.append(f"Optimize technical format for {platform}")
        
        if scores['duration_optimization'] < 0.7:
            optimal_duration = self.platform_specs[platform]['optimal_duration']
            recommendations.append(f"Adjust duration closer to {optimal_duration}s for {platform}")
        
        if scores['aspect_ratio_score'] < 0.7:
            best_ratio = max(self.platform_specs[platform]['aspect_ratios'].items(), 
                           key=lambda x: x[1])[0]
            recommendations.append(f"Consider {best_ratio} aspect ratio for {platform}")
        
        if scores['content_suitability'] < 0.7:
            recommendations.append(f"Enhance content elements preferred by {platform}")
        
        if scores['trends_alignment'] < 0.7:
            recommendations.append(f"Incorporate current {platform} trends")
        
        if scores['algorithm_compatibility'] < 0.7:
            recommendations.append(f"Optimize for {platform} algorithm preferences")
        
        return recommendations
    
    def _calculate_platform_confidence(self, platform: str, optimization_score: float) -> float:
        """Calculate confidence in platform analysis"""
        base_confidence = 0.8
        
        # Adjust based on optimization score
        score_adjustment = optimization_score * 0.2
        
        # Adjust based on historical data availability
        historical_data = len(self.performance_history[platform])
        if historical_data > 100:
            data_adjustment = 0.1
        elif historical_data > 50:
            data_adjustment = 0.05
        else:
            data_adjustment = 0.0
        
        confidence = base_confidence + score_adjustment + data_adjustment
        return min(confidence, 1.0)
    
    def _create_platform_comparison(self, clip_id: str, platform_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Create cross-platform comparison"""
        
        # Find best and worst platforms
        platform_scores = {
            platform: metrics['optimization_score'] 
            for platform, metrics in platform_metrics.items()
        }
        
        best_platform = max(platform_scores, key=platform_scores.get)
        worst_platform = min(platform_scores, key=platform_scores.get)
        
        # Calculate cross-platform score
        cross_platform_score = np.mean(list(platform_scores.values()))
        
        # Identify optimization opportunities
        optimization_opportunities = []
        for platform, score in platform_scores.items():
            if score < 0.7:
                optimization_opportunities.append(f"Significant improvement potential for {platform}")
        
        return {
            'clip_id': clip_id,
            'timestamp': datetime.now(),
            'platform_metrics': platform_metrics,
            'best_platform': best_platform,
            'worst_platform': worst_platform,
            'platform_scores': platform_scores,
            'cross_platform_score': cross_platform_score,
            'optimization_opportunities': optimization_opportunities
        }
    
    def _generate_platform_recommendations(self, platform_metrics: Dict[str, Any]) -> List[str]:
        """Generate cross-platform recommendations"""
        recommendations = []
        
        # Find platforms with low scores
        low_scoring_platforms = [
            platform for platform, metrics in platform_metrics.items()
            if metrics['optimization_score'] < 0.7
        ]
        
        if low_scoring_platforms:
            recommendations.append(f"Focus optimization efforts on: {', '.join(low_scoring_platforms)}")
        
        # Find best performing platform
        best_platform = max(platform_metrics, key=lambda p: platform_metrics[p]['optimization_score'])
        recommendations.append(f"Consider prioritizing {best_platform} for maximum impact")
        
        return recommendations
    
    def _identify_optimization_opportunities(self, platform_metrics: Dict[str, Any]) -> List[str]:
        """Identify optimization opportunities across platforms"""
        opportunities = []
        
        # Check for common issues across platforms
        common_issues = defaultdict(int)
        
        for platform, metrics in platform_metrics.items():
            for recommendation in metrics['recommendations']:
                common_issues[recommendation] += 1
        
        # Identify issues affecting multiple platforms
        for issue, count in common_issues.items():
            if count > 1:
                opportunities.append(f"Universal improvement: {issue} (affects {count} platforms)")
        
        return opportunities
    
    def _update_performance_history(self, clip_id: str, platform_metrics: Dict[str, Any]):
        """Update performance history for trend analysis"""
        timestamp = datetime.now()
        
        for platform, metrics in platform_metrics.items():
            entry = {
                'clip_id': clip_id,
                'timestamp': timestamp.isoformat(),
                'optimization_score': metrics['optimization_score'],
                'metrics': metrics
            }
            
            self.performance_history[platform].append(entry)
            
            # Maintain history size
            if len(self.performance_history[platform]) > 1000:
                self.performance_history[platform] = self.performance_history[platform][-500:]
    
    def get_platform_performance_trends(self, platform: str, time_window: int = 24) -> Dict[str, Any]:
        """Get performance trends for a specific platform"""
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        
        if platform not in self.performance_history:
            return {}
        
        # Filter recent data
        recent_data = [
            entry for entry in self.performance_history[platform]
            if datetime.fromisoformat(entry['timestamp']) >= cutoff_time
        ]
        
        if not recent_data:
            return {}
        
        # Calculate trends
        scores = [entry['optimization_score'] for entry in recent_data]
        
        return {
            'platform': platform,
            'time_window_hours': time_window,
            'total_clips': len(recent_data),
            'avg_score': np.mean(scores),
            'score_trend': 'up' if len(scores) > 1 and scores[-1] > scores[0] else 'down',
            'score_range': [min(scores), max(scores)],
            'improvement_rate': (scores[-1] - scores[0]) / len(scores) if len(scores) > 1 else 0
        }
    
    def get_cross_platform_summary(self, time_window: int = 24) -> Dict[str, Any]:
        """Get cross-platform performance summary"""
        platform_summaries = {}
        
        for platform in self.platforms:
            platform_summaries[platform] = self.get_platform_performance_trends(platform, time_window)
        
        # Calculate overall metrics
        all_scores = []
        for platform_data in platform_summaries.values():
            if platform_data:
                all_scores.append(platform_data['avg_score'])
        
        return {
            'time_window_hours': time_window,
            'platform_summaries': platform_summaries,
            'overall_performance': {
                'avg_score': np.mean(all_scores) if all_scores else 0,
                'best_platform': max(platform_summaries, key=lambda p: platform_summaries[p].get('avg_score', 0)),
                'platform_count': len([p for p in platform_summaries.values() if p])
            }
        }