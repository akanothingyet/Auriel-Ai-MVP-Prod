"""
Clip Performance Analytics Engine

Central engine for comprehensive clip performance analytics without social media integration.
Consolidates viral score tracking, pattern success correlation, platform optimization metrics,
and provides actionable insights for content optimization.
"""

import logging
import json
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import numpy as np
from pathlib import Path
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from .viral_score_tracker import ViralScoreTracker
from .pattern_success_correlator import PatternSuccessCorrelator
from .platform_optimization_analyzer import PlatformOptimizationAnalyzer
from .engagement_predictor import EngagementPredictor
from .quality_measurement_system import QualityMeasurementSystem
from .performance_metrics_tracker import PerformanceMetricsTracker
from .comparative_analyzer import ComparativeAnalyzer

@dataclass
class ClipPerformanceData:
    """Complete performance data for a single clip"""
    clip_id: str
    timestamp: datetime
    viral_score: float
    pattern_correlation: Dict[str, float]
    platform_metrics: Dict[str, Any]
    engagement_prediction: Dict[str, float]
    quality_measurements: Dict[str, float]
    improvement_suggestions: List[str]
    confidence_score: float
    metadata: Dict[str, Any]

@dataclass
class PerformanceAnalyticsConfig:
    """Configuration for performance analytics"""
    enable_real_time_tracking: bool = True
    viral_score_threshold: float = 0.7
    pattern_correlation_threshold: float = 0.6
    engagement_prediction_horizon: int = 30  # days
    quality_measurement_frequency: int = 3600  # seconds
    analytics_cache_size: int = 10000
    enable_comparative_analysis: bool = True
    enable_trend_analysis: bool = True
    platforms: List[str] = None
    
    def __post_init__(self):
        if self.platforms is None:
            self.platforms = ['tiktok', 'instagram', 'youtube', 'twitter']

class ClipPerformanceAnalyticsEngine:
    """
    Main engine for comprehensive clip performance analytics
    
    Features:
    - Real-time viral score tracking
    - Pattern success correlation analysis
    - Platform optimization metrics
    - Engagement prediction
    - Quality measurement system
    - Comparative analysis
    - Trend identification
    - Improvement recommendations
    """
    
    def __init__(self, config: Optional[PerformanceAnalyticsConfig] = None):
        self.config = config or PerformanceAnalyticsConfig()
        self.logger = logging.getLogger(__name__)
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=4)
        
        # Initialize components
        self._init_components()
        
        # Performance cache
        self._performance_cache: Dict[str, ClipPerformanceData] = {}
        self._analytics_history: List[ClipPerformanceData] = []
        
        # Metrics tracking
        self._processed_clips = 0
        self._total_processing_time = 0
        self._start_time = time.time()
        
        self.logger.info("ClipPerformanceAnalyticsEngine initialized")
    
    def _init_components(self):
        """Initialize all analytics components"""
        try:
            self.viral_score_tracker = ViralScoreTracker()
            self.pattern_correlator = PatternSuccessCorrelator()
            self.platform_analyzer = PlatformOptimizationAnalyzer(self.config.platforms)
            self.engagement_predictor = EngagementPredictor()
            self.quality_system = QualityMeasurementSystem()
            self.metrics_tracker = PerformanceMetricsTracker()
            self.comparative_analyzer = ComparativeAnalyzer()
            
            self.logger.info("All analytics components initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize analytics components: {e}")
            raise
    
    def analyze_clip_performance(self, clip_data: Dict[str, Any]) -> ClipPerformanceData:
        """
        Perform comprehensive performance analysis on a single clip
        
        Args:
            clip_data: Complete clip data including video, audio, metadata
            
        Returns:
            ClipPerformanceData with complete analytics
        """
        start_time = time.time()
        clip_id = clip_data.get('id', f"clip_{int(time.time())}")
        
        try:
            # Parallel analysis of different aspects
            with ThreadPoolExecutor(max_workers=6) as executor:
                # Submit all analysis tasks
                future_viral = executor.submit(self._analyze_viral_score, clip_data)
                future_patterns = executor.submit(self._analyze_pattern_correlation, clip_data)
                future_platform = executor.submit(self._analyze_platform_metrics, clip_data)
                future_engagement = executor.submit(self._predict_engagement, clip_data)
                future_quality = executor.submit(self._measure_quality, clip_data)
                future_improvements = executor.submit(self._generate_improvements, clip_data)
                
                # Collect results
                viral_score = future_viral.result()
                pattern_correlation = future_patterns.result()
                platform_metrics = future_platform.result()
                engagement_prediction = future_engagement.result()
                quality_measurements = future_quality.result()
                improvement_suggestions = future_improvements.result()
            
            # Calculate overall confidence score
            confidence_score = self._calculate_confidence_score(
                viral_score, pattern_correlation, platform_metrics,
                engagement_prediction, quality_measurements
            )
            
            # Create performance data
            performance_data = ClipPerformanceData(
                clip_id=clip_id,
                timestamp=datetime.now(),
                viral_score=viral_score,
                pattern_correlation=pattern_correlation,
                platform_metrics=platform_metrics,
                engagement_prediction=engagement_prediction,
                quality_measurements=quality_measurements,
                improvement_suggestions=improvement_suggestions,
                confidence_score=confidence_score,
                metadata=clip_data.get('metadata', {})
            )
            
            # Cache and track
            self._cache_performance_data(performance_data)
            self._track_processing_metrics(time.time() - start_time)
            
            self.logger.info(f"Clip performance analysis completed for {clip_id}")
            return performance_data
            
        except Exception as e:
            self.logger.error(f"Failed to analyze clip performance: {e}")
            raise
    
    def _analyze_viral_score(self, clip_data: Dict[str, Any]) -> float:
        """Analyze viral potential score"""
        return self.viral_score_tracker.calculate_viral_score(clip_data)
    
    def _analyze_pattern_correlation(self, clip_data: Dict[str, Any]) -> Dict[str, float]:
        """Analyze pattern success correlation"""
        return self.pattern_correlator.analyze_pattern_correlation(clip_data)
    
    def _analyze_platform_metrics(self, clip_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze platform optimization metrics"""
        return self.platform_analyzer.analyze_platform_metrics(clip_data)
    
    def _predict_engagement(self, clip_data: Dict[str, Any]) -> Dict[str, float]:
        """Predict engagement metrics"""
        return self.engagement_predictor.predict_engagement(clip_data)
    
    def _measure_quality(self, clip_data: Dict[str, Any]) -> Dict[str, float]:
        """Measure quality metrics"""
        return self.quality_system.measure_quality(clip_data)
    
    def _generate_improvements(self, clip_data: Dict[str, Any]) -> List[str]:
        """Generate improvement suggestions"""
        # This will be implemented based on all analytics results
        suggestions = []
        
        # Analyze current performance and suggest improvements
        viral_score = self.viral_score_tracker.calculate_viral_score(clip_data)
        if viral_score < self.config.viral_score_threshold:
            suggestions.append("Consider enhancing viral elements (hooks, emotional peaks)")
        
        pattern_correlation = self.pattern_correlator.analyze_pattern_correlation(clip_data)
        if max(pattern_correlation.values()) < self.config.pattern_correlation_threshold:
            suggestions.append("Incorporate more successful patterns from top-performing content")
        
        platform_metrics = self.platform_analyzer.analyze_platform_metrics(clip_data)
        for platform, metrics in platform_metrics.items():
            if metrics.get('optimization_score', 0) < 0.7:
                suggestions.append(f"Optimize for {platform} platform requirements")
        
        return suggestions
    
    def _calculate_confidence_score(self, viral_score: float, pattern_correlation: Dict[str, float],
                                  platform_metrics: Dict[str, Any], engagement_prediction: Dict[str, float],
                                  quality_measurements: Dict[str, float]) -> float:
        """Calculate overall confidence score for the analysis"""
        scores = []
        
        # Viral score confidence
        scores.append(min(viral_score, 1.0))
        
        # Pattern correlation confidence
        if pattern_correlation:
            scores.append(max(pattern_correlation.values()))
        
        # Platform metrics confidence
        platform_scores = []
        for platform, metrics in platform_metrics.items():
            if 'confidence' in metrics:
                platform_scores.append(metrics['confidence'])
        if platform_scores:
            scores.append(np.mean(platform_scores))
        
        # Engagement prediction confidence
        if 'confidence' in engagement_prediction:
            scores.append(engagement_prediction['confidence'])
        
        # Quality measurement confidence
        if 'overall_confidence' in quality_measurements:
            scores.append(quality_measurements['overall_confidence'])
        
        return np.mean(scores) if scores else 0.5
    
    def _cache_performance_data(self, performance_data: ClipPerformanceData):
        """Cache performance data with size limit"""
        with self._lock:
            self._performance_cache[performance_data.clip_id] = performance_data
            self._analytics_history.append(performance_data)
            
            # Maintain cache size
            if len(self._performance_cache) > self.config.analytics_cache_size:
                # Remove oldest entries
                oldest_keys = sorted(self._performance_cache.keys(), 
                                   key=lambda k: self._performance_cache[k].timestamp)
                for key in oldest_keys[:100]:  # Remove 100 oldest
                    del self._performance_cache[key]
    
    def _track_processing_metrics(self, processing_time: float):
        """Track processing performance metrics"""
        with self._lock:
            self._processed_clips += 1
            self._total_processing_time += processing_time
    
    def get_clip_performance(self, clip_id: str) -> Optional[ClipPerformanceData]:
        """Get performance data for a specific clip"""
        return self._performance_cache.get(clip_id)
    
    def get_performance_trends(self, time_window: int = 24) -> Dict[str, Any]:
        """Get performance trends over time window (hours)"""
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        
        recent_data = [
            data for data in self._analytics_history
            if data.timestamp >= cutoff_time
        ]
        
        if not recent_data:
            return {}
        
        # Calculate trends
        viral_scores = [data.viral_score for data in recent_data]
        confidence_scores = [data.confidence_score for data in recent_data]
        
        # Platform performance trends
        platform_trends = {}
        for platform in self.config.platforms:
            platform_scores = []
            for data in recent_data:
                if platform in data.platform_metrics:
                    platform_scores.append(data.platform_metrics[platform].get('optimization_score', 0))
            if platform_scores:
                platform_trends[platform] = {
                    'mean': np.mean(platform_scores),
                    'trend': 'up' if len(platform_scores) > 1 and platform_scores[-1] > platform_scores[0] else 'down'
                }
        
        return {
            'time_window_hours': time_window,
            'total_clips': len(recent_data),
            'viral_score_trend': {
                'mean': np.mean(viral_scores),
                'std': np.std(viral_scores),
                'trend': 'up' if len(viral_scores) > 1 and viral_scores[-1] > viral_scores[0] else 'down'
            },
            'confidence_trend': {
                'mean': np.mean(confidence_scores),
                'std': np.std(confidence_scores)
            },
            'platform_trends': platform_trends,
            'top_patterns': self._get_top_patterns(recent_data),
            'improvement_frequency': self._get_improvement_frequency(recent_data)
        }
    
    def _get_top_patterns(self, performance_data: List[ClipPerformanceData]) -> List[str]:
        """Get most successful patterns from recent data"""
        pattern_counts = {}
        for data in performance_data:
            for pattern, score in data.pattern_correlation.items():
                if score > 0.7:  # High correlation threshold
                    pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
        
        # Sort by frequency and return top 10
        sorted_patterns = sorted(pattern_counts.items(), key=lambda x: x[1], reverse=True)
        return [pattern for pattern, count in sorted_patterns[:10]]
    
    def _get_improvement_frequency(self, performance_data: List[ClipPerformanceData]) -> Dict[str, int]:
        """Get frequency of improvement suggestions"""
        suggestion_counts = {}
        for data in performance_data:
            for suggestion in data.improvement_suggestions:
                suggestion_counts[suggestion] = suggestion_counts.get(suggestion, 0) + 1
        
        return dict(sorted(suggestion_counts.items(), key=lambda x: x[1], reverse=True))
    
    def get_comparative_analysis(self, clip_ids: List[str]) -> Dict[str, Any]:
        """Get comparative analysis between multiple clips"""
        clips_data = []
        for clip_id in clip_ids:
            if clip_id in self._performance_cache:
                clips_data.append(self._performance_cache[clip_id])
        
        if not clips_data:
            return {}
        
        return self.comparative_analyzer.compare_clips(clips_data)
    
    def get_analytics_summary(self) -> Dict[str, Any]:
        """Get comprehensive analytics summary"""
        with self._lock:
            uptime = time.time() - self._start_time
            avg_processing_time = (self._total_processing_time / self._processed_clips 
                                 if self._processed_clips > 0 else 0)
        
        return {
            'system_metrics': {
                'uptime_hours': uptime / 3600,
                'processed_clips': self._processed_clips,
                'average_processing_time': avg_processing_time,
                'cache_size': len(self._performance_cache),
                'history_size': len(self._analytics_history)
            },
            'performance_trends': self.get_performance_trends(),
            'platform_summary': self._get_platform_summary(),
            'quality_distribution': self._get_quality_distribution(),
            'viral_score_distribution': self._get_viral_score_distribution()
        }
    
    def _get_platform_summary(self) -> Dict[str, Any]:
        """Get summary of platform performance"""
        platform_summary = {}
        for platform in self.config.platforms:
            platform_scores = []
            for data in self._analytics_history:
                if platform in data.platform_metrics:
                    platform_scores.append(data.platform_metrics[platform].get('optimization_score', 0))
            
            if platform_scores:
                platform_summary[platform] = {
                    'mean_score': np.mean(platform_scores),
                    'clips_analyzed': len(platform_scores),
                    'top_quartile': np.percentile(platform_scores, 75),
                    'bottom_quartile': np.percentile(platform_scores, 25)
                }
        
        return platform_summary
    
    def _get_quality_distribution(self) -> Dict[str, Any]:
        """Get quality score distribution"""
        quality_scores = []
        for data in self._analytics_history:
            if 'overall_quality' in data.quality_measurements:
                quality_scores.append(data.quality_measurements['overall_quality'])
        
        if not quality_scores:
            return {}
        
        return {
            'mean': np.mean(quality_scores),
            'std': np.std(quality_scores),
            'quartiles': {
                'q1': np.percentile(quality_scores, 25),
                'q2': np.percentile(quality_scores, 50),
                'q3': np.percentile(quality_scores, 75)
            },
            'distribution': {
                'excellent': len([s for s in quality_scores if s >= 0.9]),
                'good': len([s for s in quality_scores if 0.7 <= s < 0.9]),
                'fair': len([s for s in quality_scores if 0.5 <= s < 0.7]),
                'poor': len([s for s in quality_scores if s < 0.5])
            }
        }
    
    def _get_viral_score_distribution(self) -> Dict[str, Any]:
        """Get viral score distribution"""
        viral_scores = [data.viral_score for data in self._analytics_history]
        
        if not viral_scores:
            return {}
        
        return {
            'mean': np.mean(viral_scores),
            'std': np.std(viral_scores),
            'quartiles': {
                'q1': np.percentile(viral_scores, 25),
                'q2': np.percentile(viral_scores, 50),
                'q3': np.percentile(viral_scores, 75)
            },
            'distribution': {
                'high_viral': len([s for s in viral_scores if s >= 0.8]),
                'moderate_viral': len([s for s in viral_scores if 0.6 <= s < 0.8]),
                'low_viral': len([s for s in viral_scores if 0.4 <= s < 0.6]),
                'poor_viral': len([s for s in viral_scores if s < 0.4])
            }
        }
    
    def export_analytics_data(self, format: str = 'json') -> str:
        """Export analytics data in specified format"""
        if format == 'json':
            export_data = {
                'export_timestamp': datetime.now().isoformat(),
                'analytics_summary': self.get_analytics_summary(),
                'performance_history': [
                    asdict(data) for data in self._analytics_history
                ]
            }
            return json.dumps(export_data, indent=2, default=str)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def cleanup(self):
        """Cleanup resources"""
        self._executor.shutdown(wait=True)
        self.logger.info("ClipPerformanceAnalyticsEngine cleanup completed")


# Orchestration Integration Wrapper
class ClipPerformanceAnalyticsIntelligence:
    """Integration wrapper for Clip Performance Analytics Engine system"""
    
    def __init__(self, config: Optional[PerformanceAnalyticsConfig] = None):
        self.engine = ClipPerformanceAnalyticsEngine(config)
        self.name = "Clip Performance Analytics Engine"
        self.version = "1.0.0"
        self.system_id = 42  # AI System #42 in the 52-system architecture
        
    def analyze(self, clip_data: Dict[str, Any], context: Dict = None) -> Dict:
        """
        Analyze clip performance for orchestration
        
        Args:
            clip_data: Clip data to analyze
            context: Optional context information
            
        Returns:
            Dict containing performance analysis results
        """
        try:
            context = context or {}
            
            # Perform comprehensive performance analysis
            performance_data = self.engine.analyze_clip_performance(clip_data)
            
            # Convert to serializable format for orchestration
            results = {
                'success': True,
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time(),
                'performance_data': asdict(performance_data),
                'context': context
            }
            
            return results
            
        except Exception as e:
            logger.error(f"Clip performance analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time()
            }
    
    def get_performance_trends(self, time_window: int = 24) -> Dict[str, Any]:
        """Get performance trends"""
        return self.engine.get_performance_trends(time_window)
    
    def get_analytics_summary(self) -> Dict[str, Any]:
        """Get analytics summary"""
        return self.engine.get_analytics_summary()