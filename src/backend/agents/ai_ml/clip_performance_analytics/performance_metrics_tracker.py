"""
Performance Metrics Tracker

Consolidates and tracks comprehensive performance metrics for clips,
providing unified tracking across all analytics components.
"""

import logging
import time
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict, deque
import json
import threading
from pathlib import Path

@dataclass
class PerformanceMetrics:
    """Comprehensive performance metrics for a clip"""
    clip_id: str
    timestamp: datetime
    processing_time: float
    viral_score: float
    pattern_correlation: float
    platform_optimization: Dict[str, float]
    engagement_prediction: Dict[str, float]
    quality_measurements: Dict[str, float]
    success_factors: Dict[str, float]
    improvement_potential: float
    confidence_score: float
    metadata: Dict[str, Any]

@dataclass
class SystemPerformanceMetrics:
    """System-level performance metrics"""
    timestamp: datetime
    total_clips_processed: int
    avg_processing_time: float
    success_rate: float
    error_rate: float
    throughput: float  # clips per hour
    resource_utilization: Dict[str, float]
    queue_size: int
    active_analyses: int

class PerformanceMetricsTracker:
    """
    Comprehensive performance metrics tracking system
    
    Features:
    - Unified metrics collection
    - Real-time performance monitoring
    - Historical trend analysis
    - System health tracking
    - Performance optimization insights
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.logger = logging.getLogger(__name__)
        self.config = config or {}
        
        # Thread safety
        self._lock = threading.Lock()
        
        # Metrics storage
        self.clip_metrics: Dict[str, PerformanceMetrics] = {}
        self.metrics_history: deque = deque(maxlen=10000)
        self.system_metrics: List[SystemPerformanceMetrics] = []
        
        # Performance tracking
        self.start_time = time.time()
        self.total_clips_processed = 0
        self.total_processing_time = 0.0
        self.error_count = 0
        
        # Real-time metrics
        self.processing_queue = deque()
        self.active_analyses = 0
        
        # Configuration
        self.metrics_retention_days = self.config.get('metrics_retention_days', 30)
        self.system_metrics_interval = self.config.get('system_metrics_interval', 300)  # 5 minutes
        
        # Performance thresholds
        self.performance_thresholds = {
            'excellent': 0.9,
            'good': 0.7,
            'moderate': 0.5,
            'poor': 0.3
        }
        
        # Start system metrics collection
        self._start_system_metrics_collection()
        
        self.logger.info("PerformanceMetricsTracker initialized")
    
    def track_clip_performance(self, clip_id: str, analytics_data: Dict[str, Any], 
                             processing_time: float) -> PerformanceMetrics:
        """
        Track performance metrics for a single clip
        
        Args:
            clip_id: Unique clip identifier
            analytics_data: Complete analytics data from all systems
            processing_time: Time taken to process the clip
            
        Returns:
            PerformanceMetrics object
        """
        try:
            with self._lock:
                # Extract metrics from analytics data
                metrics = self._extract_performance_metrics(
                    clip_id, analytics_data, processing_time
                )
                
                # Store metrics
                self.clip_metrics[clip_id] = metrics
                self.metrics_history.append(metrics)
                
                # Update system counters
                self.total_clips_processed += 1
                self.total_processing_time += processing_time
                
                self.logger.debug(f"Tracked performance metrics for clip {clip_id}")
                return metrics
                
        except Exception as e:
            self.logger.error(f"Failed to track clip performance: {e}")
            self.error_count += 1
            raise
    
    def _extract_performance_metrics(self, clip_id: str, analytics_data: Dict[str, Any], 
                                   processing_time: float) -> PerformanceMetrics:
        """Extract performance metrics from analytics data"""
        
        # Extract viral score
        viral_score = analytics_data.get('viral_score', 0.0)
        
        # Extract pattern correlation
        pattern_data = analytics_data.get('pattern_correlation', {})
        pattern_correlation = pattern_data.get('overall_correlation', 0.0)
        
        # Extract platform optimization
        platform_data = analytics_data.get('platform_metrics', {})
        platform_optimization = {}
        for platform, metrics in platform_data.items():
            if isinstance(metrics, dict):
                platform_optimization[platform] = metrics.get('optimization_score', 0.0)
        
        # Extract engagement prediction
        engagement_data = analytics_data.get('engagement_prediction', {})
        engagement_prediction = {
            'retention': engagement_data.get('retention', 0.0),
            'shares': engagement_data.get('shares', 0.0),
            'comments': engagement_data.get('comments', 0.0),
            'overall': engagement_data.get('overall', 0.0)
        }
        
        # Extract quality measurements
        quality_data = analytics_data.get('quality_measurements', {})
        quality_measurements = {
            'technical_quality': quality_data.get('technical_quality', 0.0),
            'content_quality': quality_data.get('content_quality', 0.0),
            'engagement_quality': quality_data.get('engagement_quality', 0.0),
            'overall_quality': quality_data.get('overall_quality', 0.0)
        }
        
        # Extract success factors
        success_factors = self._calculate_success_factors(analytics_data)
        
        # Calculate improvement potential
        improvement_potential = self._calculate_improvement_potential(analytics_data)
        
        # Extract confidence score
        confidence_score = analytics_data.get('confidence_score', 0.0)
        
        # Extract metadata
        metadata = analytics_data.get('metadata', {})
        metadata.update({
            'processing_timestamp': datetime.now().isoformat(),
            'analytics_version': '1.0',
            'components_used': list(analytics_data.keys())
        })
        
        return PerformanceMetrics(
            clip_id=clip_id,
            timestamp=datetime.now(),
            processing_time=processing_time,
            viral_score=viral_score,
            pattern_correlation=pattern_correlation,
            platform_optimization=platform_optimization,
            engagement_prediction=engagement_prediction,
            quality_measurements=quality_measurements,
            success_factors=success_factors,
            improvement_potential=improvement_potential,
            confidence_score=confidence_score,
            metadata=metadata
        )
    
    def _calculate_success_factors(self, analytics_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate success factors from analytics data"""
        
        success_factors = {}
        
        # Hook strength
        hook_data = analytics_data.get('hook_analysis', {})
        success_factors['hook_strength'] = hook_data.get('strength', 0.0)
        
        # Emotional impact
        emotion_data = analytics_data.get('emotion_analysis', {})
        success_factors['emotional_impact'] = emotion_data.get('peak_intensity', 0.0)
        
        # Story completeness
        story_data = analytics_data.get('story_analysis', {})
        success_factors['story_completeness'] = story_data.get('completeness', 0.0)
        
        # Trend alignment
        trend_data = analytics_data.get('trend_analysis', {})
        success_factors['trend_alignment'] = trend_data.get('alignment_score', 0.0)
        
        # Pattern match
        pattern_data = analytics_data.get('pattern_correlation', {})
        success_factors['pattern_match'] = pattern_data.get('overall_correlation', 0.0)
        
        # Platform optimization
        platform_data = analytics_data.get('platform_metrics', {})
        if platform_data:
            platform_scores = [
                metrics.get('optimization_score', 0.0) 
                for metrics in platform_data.values()
                if isinstance(metrics, dict)
            ]
            success_factors['platform_optimization'] = np.mean(platform_scores) if platform_scores else 0.0
        
        # Shareability
        shareability_data = analytics_data.get('shareability_analysis', {})
        success_factors['shareability'] = shareability_data.get('score', 0.0)
        
        # Technical quality
        quality_data = analytics_data.get('quality_measurements', {})
        success_factors['technical_quality'] = quality_data.get('technical_quality', 0.0)
        
        return success_factors
    
    def _calculate_improvement_potential(self, analytics_data: Dict[str, Any]) -> float:
        """Calculate improvement potential score"""
        
        # Get current performance scores
        viral_score = analytics_data.get('viral_score', 0.0)
        quality_score = analytics_data.get('quality_measurements', {}).get('overall_quality', 0.0)
        engagement_score = analytics_data.get('engagement_prediction', {}).get('overall', 0.0)
        
        # Calculate current overall performance
        current_performance = np.mean([viral_score, quality_score, engagement_score])
        
        # Calculate improvement potential (1 - current performance)
        improvement_potential = 1.0 - current_performance
        
        # Adjust based on confidence
        confidence = analytics_data.get('confidence_score', 0.5)
        improvement_potential *= confidence
        
        return improvement_potential
    
    def _start_system_metrics_collection(self):
        """Start system metrics collection in background"""
        def collect_system_metrics():
            while True:
                try:
                    metrics = self._collect_system_metrics()
                    with self._lock:
                        self.system_metrics.append(metrics)
                        
                        # Maintain system metrics history
                        if len(self.system_metrics) > 1000:
                            self.system_metrics = self.system_metrics[-500:]
                    
                    time.sleep(self.system_metrics_interval)
                    
                except Exception as e:
                    self.logger.error(f"Failed to collect system metrics: {e}")
                    time.sleep(60)  # Wait 1 minute before retrying
        
        # Start in daemon thread
        thread = threading.Thread(target=collect_system_metrics, daemon=True)
        thread.start()
    
    def _collect_system_metrics(self) -> SystemPerformanceMetrics:
        """Collect current system performance metrics"""
        
        uptime = time.time() - self.start_time
        
        # Calculate rates
        throughput = (self.total_clips_processed / uptime) * 3600 if uptime > 0 else 0  # clips per hour
        avg_processing_time = (self.total_processing_time / self.total_clips_processed 
                             if self.total_clips_processed > 0 else 0)
        success_rate = ((self.total_clips_processed - self.error_count) / self.total_clips_processed 
                       if self.total_clips_processed > 0 else 0)
        error_rate = (self.error_count / self.total_clips_processed 
                     if self.total_clips_processed > 0 else 0)
        
        # Resource utilization (placeholder - would be filled with actual monitoring)
        resource_utilization = {
            'cpu_usage': 0.0,  # Would be filled with actual CPU monitoring
            'memory_usage': 0.0,  # Would be filled with actual memory monitoring
            'gpu_usage': 0.0,  # Would be filled with actual GPU monitoring
            'disk_usage': 0.0   # Would be filled with actual disk monitoring
        }
        
        return SystemPerformanceMetrics(
            timestamp=datetime.now(),
            total_clips_processed=self.total_clips_processed,
            avg_processing_time=avg_processing_time,
            success_rate=success_rate,
            error_rate=error_rate,
            throughput=throughput,
            resource_utilization=resource_utilization,
            queue_size=len(self.processing_queue),
            active_analyses=self.active_analyses
        )
    
    def get_clip_metrics(self, clip_id: str) -> Optional[PerformanceMetrics]:
        """Get performance metrics for a specific clip"""
        return self.clip_metrics.get(clip_id)
    
    def get_metrics_summary(self, time_window: int = 24) -> Dict[str, Any]:
        """Get metrics summary over time window"""
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        
        # Filter recent metrics
        recent_metrics = [
            metrics for metrics in self.metrics_history
            if metrics.timestamp >= cutoff_time
        ]
        
        if not recent_metrics:
            return {}
        
        # Calculate summary statistics
        viral_scores = [m.viral_score for m in recent_metrics]
        processing_times = [m.processing_time for m in recent_metrics]
        confidence_scores = [m.confidence_score for m in recent_metrics]
        
        # Platform performance
        platform_performance = defaultdict(list)
        for metrics in recent_metrics:
            for platform, score in metrics.platform_optimization.items():
                platform_performance[platform].append(score)
        
        platform_summary = {}
        for platform, scores in platform_performance.items():
            platform_summary[platform] = {
                'mean': np.mean(scores),
                'std': np.std(scores),
                'count': len(scores)
            }
        
        # Success factors analysis
        success_factors_summary = defaultdict(list)
        for metrics in recent_metrics:
            for factor, score in metrics.success_factors.items():
                success_factors_summary[factor].append(score)
        
        success_factors_stats = {}
        for factor, scores in success_factors_summary.items():
            success_factors_stats[factor] = {
                'mean': np.mean(scores),
                'std': np.std(scores)
            }
        
        return {
            'time_window_hours': time_window,
            'total_clips': len(recent_metrics),
            'viral_score_stats': {
                'mean': np.mean(viral_scores),
                'std': np.std(viral_scores),
                'min': min(viral_scores),
                'max': max(viral_scores),
                'quartiles': {
                    'q1': np.percentile(viral_scores, 25),
                    'q2': np.percentile(viral_scores, 50),
                    'q3': np.percentile(viral_scores, 75)
                }
            },
            'processing_time_stats': {
                'mean': np.mean(processing_times),
                'std': np.std(processing_times),
                'min': min(processing_times),
                'max': max(processing_times)
            },
            'confidence_stats': {
                'mean': np.mean(confidence_scores),
                'std': np.std(confidence_scores)
            },
            'platform_performance': platform_summary,
            'success_factors': success_factors_stats,
            'performance_distribution': self._get_performance_distribution(recent_metrics)
        }
    
    def _get_performance_distribution(self, metrics: List[PerformanceMetrics]) -> Dict[str, int]:
        """Get distribution of performance levels"""
        distribution = {
            'excellent': 0,
            'good': 0,
            'moderate': 0,
            'poor': 0
        }
        
        for metric in metrics:
            # Use viral score as primary performance indicator
            score = metric.viral_score
            
            if score >= self.performance_thresholds['excellent']:
                distribution['excellent'] += 1
            elif score >= self.performance_thresholds['good']:
                distribution['good'] += 1
            elif score >= self.performance_thresholds['moderate']:
                distribution['moderate'] += 1
            else:
                distribution['poor'] += 1
        
        return distribution
    
    def get_performance_trends(self, time_window: int = 24) -> Dict[str, Any]:
        """Get performance trends over time"""
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        
        recent_metrics = [
            metrics for metrics in self.metrics_history
            if metrics.timestamp >= cutoff_time
        ]
        
        if len(recent_metrics) < 2:
            return {}
        
        # Sort by timestamp
        recent_metrics.sort(key=lambda m: m.timestamp)
        
        # Calculate trends
        viral_scores = [m.viral_score for m in recent_metrics]
        processing_times = [m.processing_time for m in recent_metrics]
        confidence_scores = [m.confidence_score for m in recent_metrics]
        
        # Calculate linear trends
        timestamps = [(m.timestamp - recent_metrics[0].timestamp).total_seconds() 
                     for m in recent_metrics]
        
        viral_trend = np.polyfit(timestamps, viral_scores, 1)[0] if len(timestamps) > 1 else 0
        processing_trend = np.polyfit(timestamps, processing_times, 1)[0] if len(timestamps) > 1 else 0
        confidence_trend = np.polyfit(timestamps, confidence_scores, 1)[0] if len(timestamps) > 1 else 0
        
        return {
            'time_window_hours': time_window,
            'viral_score_trend': {
                'slope': viral_trend,
                'direction': 'improving' if viral_trend > 0 else 'declining'
            },
            'processing_time_trend': {
                'slope': processing_trend,
                'direction': 'faster' if processing_trend < 0 else 'slower'
            },
            'confidence_trend': {
                'slope': confidence_trend,
                'direction': 'improving' if confidence_trend > 0 else 'declining'
            },
            'improvement_rate': self._calculate_improvement_rate(recent_metrics)
        }
    
    def _calculate_improvement_rate(self, metrics: List[PerformanceMetrics]) -> float:
        """Calculate overall improvement rate"""
        if len(metrics) < 2:
            return 0.0
        
        # Compare first and last quartiles
        quarter_size = len(metrics) // 4
        if quarter_size == 0:
            return 0.0
        
        first_quarter = metrics[:quarter_size]
        last_quarter = metrics[-quarter_size:]
        
        first_avg = np.mean([m.viral_score for m in first_quarter])
        last_avg = np.mean([m.viral_score for m in last_quarter])
        
        return (last_avg - first_avg) / first_avg if first_avg > 0 else 0.0
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get current system health metrics"""
        if not self.system_metrics:
            return {}
        
        latest_metrics = self.system_metrics[-1]
        
        # Calculate health score
        health_factors = {
            'success_rate': latest_metrics.success_rate,
            'error_rate': 1.0 - latest_metrics.error_rate,
            'throughput': min(latest_metrics.throughput / 100, 1.0),  # Normalize to 100 clips/hour
            'queue_health': 1.0 - min(latest_metrics.queue_size / 100, 1.0)  # Normalize to 100 queue size
        }
        
        overall_health = np.mean(list(health_factors.values()))
        
        return {
            'overall_health_score': overall_health,
            'health_status': self._get_health_status(overall_health),
            'health_factors': health_factors,
            'system_metrics': asdict(latest_metrics),
            'recommendations': self._get_health_recommendations(latest_metrics)
        }
    
    def _get_health_status(self, health_score: float) -> str:
        """Get health status description"""
        if health_score >= 0.9:
            return 'excellent'
        elif health_score >= 0.7:
            return 'good'
        elif health_score >= 0.5:
            return 'fair'
        else:
            return 'poor'
    
    def _get_health_recommendations(self, metrics: SystemPerformanceMetrics) -> List[str]:
        """Get health improvement recommendations"""
        recommendations = []
        
        if metrics.error_rate > 0.1:
            recommendations.append("High error rate detected - investigate processing issues")
        
        if metrics.avg_processing_time > 30:
            recommendations.append("High processing time - consider optimization")
        
        if metrics.queue_size > 50:
            recommendations.append("Large queue size - consider scaling processing capacity")
        
        if metrics.success_rate < 0.9:
            recommendations.append("Low success rate - review error handling")
        
        return recommendations
    
    def export_metrics(self, format: str = 'json', time_window: int = 24) -> str:
        """Export metrics data"""
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        
        # Filter recent metrics
        recent_metrics = [
            asdict(metrics) for metrics in self.metrics_history
            if metrics.timestamp >= cutoff_time
        ]
        
        export_data = {
            'export_timestamp': datetime.now().isoformat(),
            'time_window_hours': time_window,
            'metrics_summary': self.get_metrics_summary(time_window),
            'performance_trends': self.get_performance_trends(time_window),
            'system_health': self.get_system_health(),
            'detailed_metrics': recent_metrics
        }
        
        if format == 'json':
            return json.dumps(export_data, indent=2, default=str)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def cleanup_old_metrics(self):
        """Cleanup old metrics beyond retention period"""
        cutoff_time = datetime.now() - timedelta(days=self.metrics_retention_days)
        
        # Clean clip metrics
        old_clip_ids = [
            clip_id for clip_id, metrics in self.clip_metrics.items()
            if metrics.timestamp < cutoff_time
        ]
        
        for clip_id in old_clip_ids:
            del self.clip_metrics[clip_id]
        
        # Clean system metrics
        self.system_metrics = [
            metrics for metrics in self.system_metrics
            if metrics.timestamp >= cutoff_time
        ]
        
        self.logger.info(f"Cleaned up {len(old_clip_ids)} old clip metrics")
    
    def reset_metrics(self):
        """Reset all metrics (for testing or maintenance)"""
        with self._lock:
            self.clip_metrics.clear()
            self.metrics_history.clear()
            self.system_metrics.clear()
            self.total_clips_processed = 0
            self.total_processing_time = 0.0
            self.error_count = 0
            self.start_time = time.time()
        
        self.logger.info("All metrics reset")