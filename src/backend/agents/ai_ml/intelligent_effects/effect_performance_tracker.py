"""
Effect Performance Tracker
==========================

Tracks and analyzes the performance of video effects across different contexts.
Provides insights into which effects work best for different content types and platforms.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from collections import defaultdict, deque
import json
from pathlib import Path
import logging
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum

from .effect_engagement_mapper import EffectType, EffectApplication, EngagementMetrics

logger = logging.getLogger(__name__)


class PerformanceMetric(Enum):
    """Types of performance metrics"""
    RETENTION_RATE = "retention_rate"
    COMPLETION_RATE = "completion_rate"
    REPLAY_RATE = "replay_rate"
    SHARE_RATE = "share_rate"
    VIRAL_SCORE = "viral_score"
    PLATFORM_ENGAGEMENT = "platform_engagement"
    OVERALL_SCORE = "overall_score"


@dataclass
class EffectPerformanceRecord:
    """Record of an effect's performance"""
    effect_application: EffectApplication
    metrics: EngagementMetrics
    context: Dict[str, Any]
    timestamp: datetime
    video_id: str
    performance_score: float


@dataclass
class PerformanceInsights:
    """Insights about effect performance"""
    effect_type: EffectType
    platform: str
    content_type: str
    total_applications: int
    average_performance: float
    best_performance: float
    worst_performance: float
    performance_trend: str
    optimal_parameters: Dict[str, Any]
    recommendations: List[str]


class EffectPerformanceTracker:
    """Tracks and analyzes effect performance"""
    
    def __init__(self, data_path: Optional[Path] = None):
        """
        Initialize performance tracker.
        
        Args:
            data_path: Path to store performance data
        """
        self.data_path = data_path or Path("data/effect_performance")
        self.data_path.mkdir(parents=True, exist_ok=True)
        
        # Performance records
        self.performance_records = defaultdict(list)
        self.recent_records = deque(maxlen=1000)  # Keep last 1000 records
        
        # Aggregated statistics
        self.performance_stats = defaultdict(lambda: defaultdict(dict))
        self.trend_data = defaultdict(lambda: deque(maxlen=100))
        
        # Performance thresholds
        self.performance_thresholds = {
            'excellent': 0.8,
            'good': 0.6,
            'average': 0.4,
            'poor': 0.2
        }
        
        # Load existing data
        self._load_data()
        
        logger.info("Effect performance tracker initialized")
    
    def record_performance(self, effect_application: EffectApplication,
                          metrics: EngagementMetrics,
                          context: Dict[str, Any],
                          video_id: str) -> None:
        """
        Record performance of an effect application.
        
        Args:
            effect_application: The applied effect
            metrics: Engagement metrics
            context: Context information
            video_id: Unique video identifier
        """
        # Calculate overall performance score
        performance_score = self._calculate_performance_score(metrics)
        
        # Create performance record
        record = EffectPerformanceRecord(
            effect_application=effect_application,
            metrics=metrics,
            context=context,
            timestamp=datetime.now(),
            video_id=video_id,
            performance_score=performance_score
        )
        
        # Store record
        key = self._get_performance_key(effect_application, context)
        self.performance_records[key].append(record)
        self.recent_records.append(record)
        
        # Update statistics
        self._update_statistics(key, record)
        
        # Update trend data
        self._update_trends(key, record)
        
        logger.info(f"Recorded performance for {effect_application.effect_type.value}: {performance_score:.3f}")
    
    def _calculate_performance_score(self, metrics: EngagementMetrics) -> float:
        """Calculate overall performance score from metrics"""
        # Weighted average of different metrics
        weights = {
            'retention_rate': 0.25,
            'completion_rate': 0.20,
            'replay_rate': 0.15,
            'share_rate': 0.15,
            'viral_score': 0.15,
            'platform_engagement': 0.10
        }
        
        score = (
            metrics.retention_rate * weights['retention_rate'] +
            metrics.completion_rate * weights['completion_rate'] +
            metrics.replay_rate * weights['replay_rate'] +
            metrics.share_rate * weights['share_rate'] +
            metrics.viral_score * weights['viral_score'] +
            metrics.platform_engagement * weights['platform_engagement']
        )
        
        return np.clip(score, 0.0, 1.0)
    
    def _get_performance_key(self, effect_application: EffectApplication, context: Dict[str, Any]) -> str:
        """Generate key for performance grouping"""
        platform = context.get('platform', 'unknown').lower()
        content_type = context.get('content_type', 'unknown').lower()
        return f"{effect_application.effect_type.value}_{platform}_{content_type}"
    
    def _update_statistics(self, key: str, record: EffectPerformanceRecord) -> None:
        """Update aggregated statistics"""
        if key not in self.performance_stats:
            self.performance_stats[key] = {
                'count': 0,
                'sum': 0.0,
                'sum_sq': 0.0,
                'min': float('inf'),
                'max': float('-inf'),
                'recent_scores': deque(maxlen=20)
            }
        
        stats = self.performance_stats[key]
        score = record.performance_score
        
        stats['count'] += 1
        stats['sum'] += score
        stats['sum_sq'] += score ** 2
        stats['min'] = min(stats['min'], score)
        stats['max'] = max(stats['max'], score)
        stats['recent_scores'].append(score)
    
    def _update_trends(self, key: str, record: EffectPerformanceRecord) -> None:
        """Update trend data"""
        self.trend_data[key].append({
            'timestamp': record.timestamp,
            'score': record.performance_score,
            'intensity': record.effect_application.intensity
        })
    
    def get_performance_insights(self, effect_type: EffectType,
                               platform: str,
                               content_type: str,
                               min_samples: int = 5) -> Optional[PerformanceInsights]:
        """
        Get performance insights for specific effect/platform/content combination.
        
        Args:
            effect_type: Type of effect
            platform: Platform name
            content_type: Content type
            min_samples: Minimum samples needed for insights
            
        Returns:
            Performance insights or None if insufficient data
        """
        key = f"{effect_type.value}_{platform.lower()}_{content_type.lower()}"
        
        if key not in self.performance_stats:
            return None
        
        stats = self.performance_stats[key]
        
        if stats['count'] < min_samples:
            return None
        
        # Calculate statistics
        mean_performance = stats['sum'] / stats['count']
        variance = (stats['sum_sq'] / stats['count']) - (mean_performance ** 2)
        std_dev = np.sqrt(max(0, variance))
        
        # Determine trend
        recent_scores = list(stats['recent_scores'])
        if len(recent_scores) >= 5:
            trend = self._calculate_trend(recent_scores)
        else:
            trend = "insufficient_data"
        
        # Find optimal parameters
        optimal_params = self._find_optimal_parameters(key)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            effect_type, platform, content_type, mean_performance, trend
        )
        
        return PerformanceInsights(
            effect_type=effect_type,
            platform=platform,
            content_type=content_type,
            total_applications=stats['count'],
            average_performance=mean_performance,
            best_performance=stats['max'],
            worst_performance=stats['min'],
            performance_trend=trend,
            optimal_parameters=optimal_params,
            recommendations=recommendations
        )
    
    def _calculate_trend(self, scores: List[float]) -> str:
        """Calculate performance trend"""
        if len(scores) < 3:
            return "insufficient_data"
        
        # Linear regression to find trend
        x = np.arange(len(scores))
        y = np.array(scores)
        
        try:
            slope, _ = np.polyfit(x, y, 1)
            
            if slope > 0.01:
                return "improving"
            elif slope < -0.01:
                return "declining"
            else:
                return "stable"
        except:
            return "unclear"
    
    def _find_optimal_parameters(self, key: str) -> Dict[str, Any]:
        """Find optimal parameters for the effect"""
        records = self.performance_records.get(key, [])
        
        if not records:
            return {}
        
        # Find best performing record
        best_record = max(records, key=lambda r: r.performance_score)
        
        # Extract parameters
        optimal_params = {
            'intensity': best_record.effect_application.intensity,
            'start_time': best_record.effect_application.start_time,
            'duration': best_record.effect_application.duration
        }
        
        # Add effect-specific parameters
        if best_record.effect_application.parameters:
            optimal_params.update(best_record.effect_application.parameters)
        
        return optimal_params
    
    def _generate_recommendations(self, effect_type: EffectType, platform: str,
                                content_type: str, mean_performance: float, trend: str) -> List[str]:
        """Generate recommendations based on performance"""
        recommendations = []
        
        # Performance-based recommendations
        if mean_performance >= self.performance_thresholds['excellent']:
            recommendations.append(f"{effect_type.value} performs excellently on {platform} for {content_type}")
        elif mean_performance >= self.performance_thresholds['good']:
            recommendations.append(f"{effect_type.value} performs well on {platform} for {content_type}")
        elif mean_performance >= self.performance_thresholds['average']:
            recommendations.append(f"{effect_type.value} has moderate performance on {platform} for {content_type}")
        else:
            recommendations.append(f"{effect_type.value} underperforms on {platform} for {content_type}")
        
        # Trend-based recommendations
        if trend == "improving":
            recommendations.append("Performance is improving - continue using this effect")
        elif trend == "declining":
            recommendations.append("Performance is declining - consider adjusting parameters or trying alternatives")
        elif trend == "stable":
            recommendations.append("Performance is stable - effect is reliable")
        
        # Platform-specific recommendations
        if platform.lower() == 'tiktok':
            if mean_performance < 0.6:
                recommendations.append("Consider higher intensity effects for TikTok's fast-paced environment")
        elif platform.lower() == 'youtube':
            if mean_performance < 0.6:
                recommendations.append("Consider more subtle effects for YouTube's longer-form content")
        elif platform.lower() == 'instagram':
            if mean_performance < 0.6:
                recommendations.append("Consider aesthetic-focused effects for Instagram's visual platform")
        
        return recommendations
    
    def get_top_performing_effects(self, platform: str, content_type: str,
                                  limit: int = 5) -> List[Tuple[EffectType, float]]:
        """
        Get top performing effects for platform and content type.
        
        Args:
            platform: Platform name
            content_type: Content type
            limit: Maximum number of effects to return
            
        Returns:
            List of (effect_type, average_performance) tuples
        """
        platform_lower = platform.lower()
        content_lower = content_type.lower()
        
        effect_performances = []
        
        for key, stats in self.performance_stats.items():
            if key.endswith(f"_{platform_lower}_{content_lower}"):
                effect_name = key.split('_')[0]
                try:
                    effect_type = EffectType(effect_name)
                    avg_performance = stats['sum'] / stats['count']
                    effect_performances.append((effect_type, avg_performance))
                except ValueError:
                    continue
        
        # Sort by performance
        effect_performances.sort(key=lambda x: x[1], reverse=True)
        
        return effect_performances[:limit]
    
    def get_effect_comparison(self, effect_types: List[EffectType],
                            platform: str, content_type: str) -> Dict[str, Any]:
        """
        Compare performance of multiple effects.
        
        Args:
            effect_types: List of effect types to compare
            platform: Platform name
            content_type: Content type
            
        Returns:
            Comparison results
        """
        comparison = {
            'platform': platform,
            'content_type': content_type,
            'effects': {},
            'best_effect': None,
            'performance_gap': 0.0
        }
        
        performances = []
        
        for effect_type in effect_types:
            insights = self.get_performance_insights(effect_type, platform, content_type)
            
            if insights:
                comparison['effects'][effect_type.value] = {
                    'average_performance': insights.average_performance,
                    'total_applications': insights.total_applications,
                    'trend': insights.performance_trend,
                    'recommendations': insights.recommendations
                }
                performances.append((effect_type, insights.average_performance))
        
        if performances:
            # Find best performing effect
            best_effect, best_performance = max(performances, key=lambda x: x[1])
            worst_effect, worst_performance = min(performances, key=lambda x: x[1])
            
            comparison['best_effect'] = best_effect.value
            comparison['performance_gap'] = best_performance - worst_performance
        
        return comparison
    
    def get_performance_summary(self, days: int = 30) -> Dict[str, Any]:
        """
        Get overall performance summary.
        
        Args:
            days: Number of days to include in summary
            
        Returns:
            Performance summary
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Filter recent records
        recent_records = [
            record for record in self.recent_records
            if record.timestamp >= cutoff_date
        ]
        
        if not recent_records:
            return {'status': 'no_data', 'days': days}
        
        # Calculate statistics
        scores = [record.performance_score for record in recent_records]
        
        # Group by effect type
        effect_counts = defaultdict(int)
        effect_scores = defaultdict(list)
        
        for record in recent_records:
            effect_type = record.effect_application.effect_type.value
            effect_counts[effect_type] += 1
            effect_scores[effect_type].append(record.performance_score)
        
        # Calculate per-effect statistics
        effect_stats = {}
        for effect_type, effect_score_list in effect_scores.items():
            effect_stats[effect_type] = {
                'count': len(effect_score_list),
                'average': np.mean(effect_score_list),
                'std': np.std(effect_score_list),
                'min': np.min(effect_score_list),
                'max': np.max(effect_score_list)
            }
        
        return {
            'status': 'success',
            'days': days,
            'total_records': len(recent_records),
            'overall_average': np.mean(scores),
            'overall_std': np.std(scores),
            'overall_min': np.min(scores),
            'overall_max': np.max(scores),
            'effect_statistics': effect_stats,
            'most_used_effect': max(effect_counts, key=effect_counts.get),
            'best_performing_effect': max(effect_stats, key=lambda x: effect_stats[x]['average'])
        }
    
    def export_performance_data(self, output_path: Path) -> None:
        """Export performance data to file"""
        export_data = {
            'performance_records': {},
            'statistics': dict(self.performance_stats),
            'export_timestamp': datetime.now().isoformat()
        }
        
        # Convert records to serializable format
        for key, records in self.performance_records.items():
            export_data['performance_records'][key] = [
                {
                    'effect_type': record.effect_application.effect_type.value,
                    'intensity': record.effect_application.intensity,
                    'start_time': record.effect_application.start_time,
                    'duration': record.effect_application.duration,
                    'parameters': record.effect_application.parameters,
                    'platform': record.effect_application.platform,
                    'content_type': record.effect_application.content_type,
                    'metrics': asdict(record.metrics),
                    'context': record.context,
                    'timestamp': record.timestamp.isoformat(),
                    'video_id': record.video_id,
                    'performance_score': record.performance_score
                }
                for record in records
            ]
        
        # Save to file
        with open(output_path, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        logger.info(f"Performance data exported to {output_path}")
    
    def _load_data(self) -> None:
        """Load existing performance data"""
        data_file = self.data_path / "performance_data.json"
        
        if data_file.exists():
            try:
                with open(data_file, 'r') as f:
                    data = json.load(f)
                
                # Load statistics
                if 'statistics' in data:
                    for key, stats in data['statistics'].items():
                        self.performance_stats[key] = defaultdict(dict)
                        self.performance_stats[key].update(stats)
                
                logger.info(f"Loaded performance data from {data_file}")
            except Exception as e:
                logger.error(f"Failed to load performance data: {e}")
    
    def _save_data(self) -> None:
        """Save performance data"""
        data_file = self.data_path / "performance_data.json"
        
        try:
            data = {
                'statistics': dict(self.performance_stats),
                'save_timestamp': datetime.now().isoformat()
            }
            
            with open(data_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save performance data: {e}")
    
    def __del__(self):
        """Save data on destruction"""
        try:
            self._save_data()
        except:
            pass