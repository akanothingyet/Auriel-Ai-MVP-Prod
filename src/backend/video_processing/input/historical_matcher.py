"""
Historical Video Matching System
Finds and analyzes similar past videos for pattern application
"""

import numpy as np
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from collections import defaultdict

from backend.agents.ai_ml.patterns.pattern_database import PatternDatabase
from backend.agents.ai_ml.patterns.success_analyzer import SuccessAnalyzer
from backend.agents.ai_ml.features.feature_store import FeatureStore
from backend.core.database import DatabaseManager

logger = logging.getLogger(__name__)

@dataclass
class HistoricalVideo:
    """Historical video record"""
    video_id: str
    upload_date: datetime
    content_type: str
    duration: float
    resolution: Tuple[int, int]
    performance_metrics: Dict[str, float]
    patterns: List[str]
    feature_vector: np.ndarray
    processing_settings: Dict[str, Any]
    
@dataclass
class HistoricalMatch:
    """Match result with historical video"""
    video: HistoricalVideo
    similarity_score: float
    matching_patterns: List[str]
    performance_comparison: Dict[str, float]
    success_indicators: List[str]
    risk_factors: List[str]
    
@dataclass
class PatternApplication:
    """Pattern to apply from successful videos"""
    pattern_name: str
    source_videos: List[str]
    success_rate: float
    application_confidence: float
    specific_settings: Dict[str, Any]
    expected_improvement: float

class HistoricalMatcher:
    """Matches new videos with historical data for pattern analysis"""
    
    def __init__(self):
        self.pattern_db = PatternDatabase()
        self.success_analyzer = SuccessAnalyzer()
        self.feature_store = FeatureStore()
        self.db_manager = DatabaseManager()
        
        # Cache for performance
        self._video_cache = {}
        self._pattern_cache = {}
        self._performance_cache = {}
        
    async def find_historical_matches(
        self, 
        feature_vector: np.ndarray,
        content_type: str,
        metadata: Dict[str, Any],
        limit: int = 20
    ) -> List[HistoricalMatch]:
        """Find similar videos from historical data"""
        
        # Query feature store for similar vectors
        similar_videos = await self.feature_store.find_similar_features(
            feature_vector,
            content_type=content_type,
            limit=limit * 2  # Get extra for filtering
        )
        
        matches = []
        for video_data in similar_videos:
            # Load historical video data
            historical_video = await self._load_historical_video(video_data['video_id'])
            if not historical_video:
                continue
                
            # Calculate detailed similarity
            similarity_score = self._calculate_similarity(
                feature_vector, 
                historical_video.feature_vector,
                metadata,
                historical_video
            )
            
            # Find matching patterns
            matching_patterns = await self._find_matching_patterns(
                video_data['video_id'],
                content_type
            )
            
            # Compare performance
            performance_comparison = await self._compare_performance(
                historical_video.performance_metrics,
                content_type
            )
            
            # Analyze success/risk factors
            success_indicators = self._identify_success_indicators(
                historical_video,
                performance_comparison
            )
            
            risk_factors = self._identify_risk_factors(
                historical_video,
                performance_comparison
            )
            
            match = HistoricalMatch(
                video=historical_video,
                similarity_score=similarity_score,
                matching_patterns=matching_patterns,
                performance_comparison=performance_comparison,
                success_indicators=success_indicators,
                risk_factors=risk_factors
            )
            
            matches.append(match)
            
        # Sort by similarity and limit
        matches.sort(key=lambda x: x.similarity_score, reverse=True)
        return matches[:limit]
        
    async def analyze_success_patterns(
        self,
        historical_matches: List[HistoricalMatch],
        threshold: float = 0.7
    ) -> List[PatternApplication]:
        """Analyze successful patterns from historical matches"""
        
        # Filter successful videos
        successful_matches = [
            m for m in historical_matches 
            if m.video.performance_metrics.get('success_score', 0) >= threshold
        ]
        
        if not successful_matches:
            return []
            
        # Aggregate patterns from successful videos
        pattern_stats = defaultdict(lambda: {
            'count': 0,
            'total_success': 0,
            'videos': [],
            'settings': []
        })
        
        for match in successful_matches:
            for pattern in match.matching_patterns:
                stats = pattern_stats[pattern]
                stats['count'] += 1
                stats['total_success'] += match.video.performance_metrics.get('success_score', 0)
                stats['videos'].append(match.video.video_id)
                stats['settings'].append(match.video.processing_settings)
                
        # Create pattern applications
        applications = []
        for pattern_name, stats in pattern_stats.items():
            if stats['count'] < 2:  # Need at least 2 instances
                continue
                
            avg_success = stats['total_success'] / stats['count']
            
            # Extract common settings
            common_settings = self._extract_common_settings(stats['settings'])
            
            # Calculate expected improvement
            baseline_success = 0.5  # Default baseline
            expected_improvement = (avg_success - baseline_success) / baseline_success
            
            application = PatternApplication(
                pattern_name=pattern_name,
                source_videos=stats['videos'][:5],  # Top 5 sources
                success_rate=avg_success,
                application_confidence=min(stats['count'] / 10, 1.0),  # Confidence based on sample size
                specific_settings=common_settings,
                expected_improvement=expected_improvement
            )
            
            applications.append(application)
            
        # Sort by expected improvement
        applications.sort(key=lambda x: x.expected_improvement, reverse=True)
        return applications
        
    async def compare_with_similar_videos(
        self,
        feature_vector: np.ndarray,
        historical_matches: List[HistoricalMatch]
    ) -> Dict[str, Any]:
        """Compare predicted performance with similar videos"""
        
        if not historical_matches:
            return {
                'comparison_available': False,
                'message': 'No similar videos found for comparison'
            }
            
        # Calculate average metrics from similar videos
        avg_metrics = defaultdict(list)
        for match in historical_matches[:10]:  # Top 10 most similar
            for metric, value in match.video.performance_metrics.items():
                avg_metrics[metric].append(value)
                
        # Calculate averages
        comparison_metrics = {}
        for metric, values in avg_metrics.items():
            comparison_metrics[metric] = {
                'average': np.mean(values),
                'std_dev': np.std(values),
                'min': np.min(values),
                'max': np.max(values),
                'sample_size': len(values)
            }
            
        # Identify performance tier
        avg_success = comparison_metrics.get('success_score', {}).get('average', 0.5)
        performance_tier = self._classify_performance_tier(avg_success)
        
        # Generate insights
        insights = self._generate_comparison_insights(
            comparison_metrics,
            historical_matches
        )
        
        return {
            'comparison_available': True,
            'similar_video_count': len(historical_matches),
            'metrics': comparison_metrics,
            'performance_tier': performance_tier,
            'insights': insights,
            'top_performers': [
                {
                    'video_id': m.video.video_id,
                    'success_score': m.video.performance_metrics.get('success_score', 0),
                    'key_patterns': m.matching_patterns[:3]
                }
                for m in sorted(
                    historical_matches,
                    key=lambda x: x.video.performance_metrics.get('success_score', 0),
                    reverse=True
                )[:3]
            ]
        }
        
    async def get_pattern_evolution(
        self,
        pattern_name: str,
        time_window: timedelta = timedelta(days=90)
    ) -> Dict[str, Any]:
        """Track how a pattern's effectiveness has evolved over time"""
        
        end_date = datetime.now()
        start_date = end_date - time_window
        
        # Query pattern performance over time
        pattern_history = await self.pattern_db.get_pattern_history(
            pattern_name,
            start_date,
            end_date
        )
        
        if not pattern_history:
            return {
                'pattern': pattern_name,
                'evolution_available': False
            }
            
        # Analyze trend
        timestamps = [h['timestamp'] for h in pattern_history]
        success_rates = [h['success_rate'] for h in pattern_history]
        
        # Calculate trend
        if len(timestamps) > 1:
            trend = np.polyfit(
                [(t - timestamps[0]).total_seconds() for t in timestamps],
                success_rates,
                1
            )[0]
            trend_direction = 'increasing' if trend > 0 else 'decreasing'
        else:
            trend = 0
            trend_direction = 'stable'
            
        return {
            'pattern': pattern_name,
            'evolution_available': True,
            'current_success_rate': success_rates[-1] if success_rates else 0,
            'average_success_rate': np.mean(success_rates),
            'trend': trend_direction,
            'trend_strength': abs(trend),
            'data_points': len(pattern_history),
            'time_range': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            }
        }
        
    # Helper methods
    
    async def _load_historical_video(self, video_id: str) -> Optional[HistoricalVideo]:
        """Load historical video data from database"""
        if video_id in self._video_cache:
            return self._video_cache[video_id]
            
        try:
            # Query database for video data
            video_data = await self.db_manager.get_video_data(video_id)
            if not video_data:
                return None
                
            # Load feature vector
            feature_vector = await self.feature_store.get_features(video_id)
            if feature_vector is None:
                return None
                
            historical_video = HistoricalVideo(
                video_id=video_id,
                upload_date=video_data['upload_date'],
                content_type=video_data['content_type'],
                duration=video_data['duration'],
                resolution=(video_data['width'], video_data['height']),
                performance_metrics=video_data['performance_metrics'],
                patterns=video_data['patterns'],
                feature_vector=feature_vector,
                processing_settings=video_data.get('processing_settings', {})
            )
            
            self._video_cache[video_id] = historical_video
            return historical_video
            
        except Exception as e:
            logger.error(f"Error loading historical video {video_id}: {e}")
            return None
            
    def _calculate_similarity(
        self,
        vector1: np.ndarray,
        vector2: np.ndarray,
        metadata1: Dict[str, Any],
        video2: HistoricalVideo
    ) -> float:
        """Calculate comprehensive similarity score"""
        
        # Cosine similarity for feature vectors
        cosine_sim = np.dot(vector1, vector2) / (
            np.linalg.norm(vector1) * np.linalg.norm(vector2)
        )
        
        # Metadata similarity
        duration_sim = 1 - abs(metadata1.get('duration', 0) - video2.duration) / max(
            metadata1.get('duration', 1), video2.duration
        )
        
        resolution_sim = 1 - abs(
            metadata1.get('resolution', [0, 0])[1] - video2.resolution[1]
        ) / 2160  # Normalize by 4K
        
        # Content type match
        content_match = 1.0 if metadata1.get('content_type') == video2.content_type else 0.7
        
        # Weighted combination
        similarity = (
            0.6 * cosine_sim +
            0.2 * duration_sim +
            0.1 * resolution_sim +
            0.1 * content_match
        )
        
        return float(np.clip(similarity, 0, 1))
        
    async def _find_matching_patterns(
        self,
        video_id: str,
        content_type: str
    ) -> List[str]:
        """Find patterns that match between videos"""
        
        if video_id in self._pattern_cache:
            return self._pattern_cache[video_id]
            
        patterns = await self.pattern_db.get_video_patterns(video_id)
        
        # Filter by relevance to content type
        relevant_patterns = [
            p for p in patterns
            if self._is_pattern_relevant(p, content_type)
        ]
        
        self._pattern_cache[video_id] = relevant_patterns
        return relevant_patterns
        
    async def _compare_performance(
        self,
        metrics: Dict[str, float],
        content_type: str
    ) -> Dict[str, float]:
        """Compare performance metrics with content type baseline"""
        
        # Get baseline metrics for content type
        baseline = await self._get_content_type_baseline(content_type)
        
        comparison = {}
        for metric, value in metrics.items():
            baseline_value = baseline.get(metric, 0.5)
            if baseline_value > 0:
                comparison[f"{metric}_ratio"] = value / baseline_value
            else:
                comparison[f"{metric}_ratio"] = 1.0
                
        return comparison
        
    def _identify_success_indicators(
        self,
        video: HistoricalVideo,
        performance: Dict[str, float]
    ) -> List[str]:
        """Identify factors that indicate success"""
        
        indicators = []
        
        # High performance metrics
        if video.performance_metrics.get('success_score', 0) > 0.8:
            indicators.append('High overall success score')
            
        if video.performance_metrics.get('engagement_rate', 0) > 0.7:
            indicators.append('Strong engagement metrics')
            
        # Above baseline performance
        for metric, ratio in performance.items():
            if ratio > 1.2:  # 20% above baseline
                metric_name = metric.replace('_ratio', '')
                indicators.append(f'Above average {metric_name}')
                
        # Successful patterns
        if len(video.patterns) > 5:
            indicators.append('Multiple successful patterns detected')
            
        return indicators
        
    def _identify_risk_factors(
        self,
        video: HistoricalVideo,
        performance: Dict[str, float]
    ) -> List[str]:
        """Identify potential risk factors"""
        
        risks = []
        
        # Low performance metrics
        if video.performance_metrics.get('success_score', 0) < 0.3:
            risks.append('Low historical success rate')
            
        if video.performance_metrics.get('completion_rate', 1) < 0.5:
            risks.append('Poor viewer retention')
            
        # Below baseline performance
        for metric, ratio in performance.items():
            if ratio < 0.8:  # 20% below baseline
                metric_name = metric.replace('_ratio', '')
                risks.append(f'Below average {metric_name}')
                
        # Video characteristics
        if video.duration > 1800:  # 30+ minutes
            risks.append('Long duration may impact engagement')
            
        return risks
        
    def _extract_common_settings(
        self,
        settings_list: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Extract common settings from multiple videos"""
        
        if not settings_list:
            return {}
            
        common_settings = {}
        
        # Find settings that appear in majority of videos
        all_keys = set()
        for settings in settings_list:
            all_keys.update(settings.keys())
            
        for key in all_keys:
            values = [s.get(key) for s in settings_list if key in s]
            if len(values) > len(settings_list) / 2:
                # Use most common value
                if all(isinstance(v, (int, float)) for v in values):
                    common_settings[key] = np.median(values)
                else:
                    # For non-numeric, use most frequent
                    from collections import Counter
                    common_settings[key] = Counter(values).most_common(1)[0][0]
                    
        return common_settings
        
    def _classify_performance_tier(self, avg_success: float) -> str:
        """Classify performance into tiers"""
        if avg_success >= 0.8:
            return 'top_performer'
        elif avg_success >= 0.6:
            return 'above_average'
        elif avg_success >= 0.4:
            return 'average'
        else:
            return 'below_average'
            
    def _generate_comparison_insights(
        self,
        metrics: Dict[str, Dict[str, float]],
        matches: List[HistoricalMatch]
    ) -> List[str]:
        """Generate insights from comparison data"""
        
        insights = []
        
        # Success score insights
        if 'success_score' in metrics:
            avg = metrics['success_score']['average']
            if avg > 0.7:
                insights.append(f"Similar videos typically perform well (avg: {avg:.2f})")
            elif avg < 0.4:
                insights.append(f"Similar videos face challenges (avg: {avg:.2f})")
                
        # Pattern insights
        all_patterns = []
        for match in matches[:5]:
            all_patterns.extend(match.matching_patterns)
            
        if all_patterns:
            from collections import Counter
            common_patterns = Counter(all_patterns).most_common(3)
            if common_patterns:
                patterns_str = ', '.join([p[0] for p in common_patterns])
                insights.append(f"Common successful patterns: {patterns_str}")
                
        return insights
        
    def _is_pattern_relevant(self, pattern: str, content_type: str) -> bool:
        """Check if pattern is relevant to content type"""
        # Simple relevance check - could be more sophisticated
        relevance_map = {
            'gaming': ['action', 'gameplay', 'commentary'],
            'tutorial': ['explanation', 'step_by_step', 'demonstration'],
            'vlog': ['personal', 'story', 'daily'],
            'entertainment': ['humor', 'surprise', 'reaction']
        }
        
        relevant_terms = relevance_map.get(content_type, [])
        return any(term in pattern.lower() for term in relevant_terms)
        
    async def _get_content_type_baseline(self, content_type: str) -> Dict[str, float]:
        """Get baseline performance metrics for content type"""
        
        cache_key = f"baseline_{content_type}"
        if cache_key in self._performance_cache:
            return self._performance_cache[cache_key]
            
        # Query database for content type averages
        baseline = await self.db_manager.get_content_type_baseline(content_type)
        
        if not baseline:
            # Default baseline
            baseline = {
                'success_score': 0.5,
                'engagement_rate': 0.5,
                'completion_rate': 0.5,
                'share_rate': 0.1
            }
            
        self._performance_cache[cache_key] = baseline
        return baseline