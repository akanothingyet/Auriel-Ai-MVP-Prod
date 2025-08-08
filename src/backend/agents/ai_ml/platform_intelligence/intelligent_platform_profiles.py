"""
Intelligent Platform Profiles
============================

Main orchestrator for the platform intelligence system that integrates all components,
provides performance monitoring, and manages the learning system.
"""

import torch
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime, timedelta
import logging
import json
import threading
import time
from collections import defaultdict, deque
import asyncio
from concurrent.futures import ThreadPoolExecutor
import pickle
import os

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig
from .algorithm_understanding import AlgorithmUnderstanding, Platform
from .trend_cycles_mapper import TrendCyclesMapper, TrendPhase
from .audience_behavior_analyzer import AudienceBehaviorAnalyzer, AudienceSegment, ContentCategory
from .optimal_timing_detector import OptimalTimingDetector, TimingRecommendation
from .feature_preferences_analyzer import FeaturePreferencesAnalyzer, FeatureType
from .adaptive_optimization_engine import AdaptiveOptimizationEngine, OptimizationStrategy
from .trend_prediction_system import TrendPredictionSystem, TrendForecast
from .cross_platform_learning_network import CrossPlatformLearningNetwork, SharedPattern
from .security_manager import PlatformIntelligenceSecurityManager, SecurityThreat

logger = logging.getLogger(__name__)


class SystemStatus(Enum):
    """System status levels."""
    INITIALIZING = "initializing"
    RUNNING = "running"
    LEARNING = "learning"
    OPTIMIZING = "optimizing"
    MAINTENANCE = "maintenance"
    ERROR = "error"


class ProfileType(Enum):
    """Types of platform intelligence profiles."""
    ALGORITHM_PROFILE = "algorithm_profile"
    AUDIENCE_PROFILE = "audience_profile"
    TIMING_PROFILE = "timing_profile"
    FEATURE_PROFILE = "feature_profile"
    TREND_PROFILE = "trend_profile"
    OPTIMIZATION_PROFILE = "optimization_profile"


@dataclass
class PlatformProfile:
    """Complete platform intelligence profile."""
    platform: Platform
    profile_type: ProfileType
    algorithm_understanding: Dict[str, Any]
    audience_behavior: Dict[str, Any]
    timing_patterns: Dict[str, Any]
    feature_preferences: Dict[str, Any]
    trend_cycles: Dict[str, Any]
    optimization_strategies: Dict[str, Any]
    performance_metrics: Dict[str, float]
    confidence_scores: Dict[str, float]
    last_updated: datetime
    learning_status: str
    version: str


@dataclass
class IntelligenceRecommendation:
    """Intelligence-based recommendation."""
    recommendation_id: str
    platform: Platform
    recommendation_type: str
    title: str
    description: str
    priority: str
    confidence: float
    expected_impact: float
    implementation_steps: List[str]
    success_metrics: List[str]
    risk_factors: List[str]
    related_components: List[str]
    timestamp: datetime


@dataclass
class PerformanceMetrics:
    """System performance metrics."""
    processing_time: float
    memory_usage: float
    cpu_usage: float
    accuracy_score: float
    confidence_score: float
    throughput: float
    error_rate: float
    learning_rate: float
    optimization_effectiveness: float
    timestamp: datetime


@dataclass
class LearningProgress:
    """Learning system progress tracking."""
    total_patterns_learned: int
    successful_predictions: int
    failed_predictions: int
    adaptation_successes: int
    optimization_improvements: int
    cross_platform_transfers: int
    security_threats_prevented: int
    learning_sessions: int
    model_updates: int
    last_learning_session: datetime


class IntelligentPlatformProfiles(BaseModel):
    """Main orchestrator for platform intelligence system."""
    
    def __init__(self, config: ModelConfig):
        super().__init__(config)
        self.config = config
        self.status = SystemStatus.INITIALIZING
        
        # Initialize all components
        self.algorithm_understanding = AlgorithmUnderstanding(config)
        self.trend_cycles_mapper = TrendCyclesMapper(config)
        self.audience_behavior_analyzer = AudienceBehaviorAnalyzer(config)
        self.optimal_timing_detector = OptimalTimingDetector(config)
        self.feature_preferences_analyzer = FeaturePreferencesAnalyzer(config)
        self.adaptive_optimization_engine = AdaptiveOptimizationEngine(config)
        self.trend_prediction_system = TrendPredictionSystem(config)
        self.cross_platform_learning_network = CrossPlatformLearningNetwork(config)
        self.security_manager = PlatformIntelligenceSecurityManager(config)
        
        # Platform profiles storage
        self.platform_profiles: Dict[Platform, PlatformProfile] = {}
        
        # Performance monitoring
        self.performance_history = deque(maxlen=1000)
        self.performance_lock = threading.Lock()
        
        # Learning system
        self.learning_progress = LearningProgress(
            total_patterns_learned=0,
            successful_predictions=0,
            failed_predictions=0,
            adaptation_successes=0,
            optimization_improvements=0,
            cross_platform_transfers=0,
            security_threats_prevented=0,
            learning_sessions=0,
            model_updates=0,
            last_learning_session=datetime.now()
        )
        
        # Recommendations system
        self.recommendations = deque(maxlen=100)
        self.recommendation_lock = threading.Lock()
        
        # System statistics
        self.system_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'average_response_time': 0.0,
            'uptime_start': time.time(),
            'last_maintenance': datetime.now(),
            'version': '1.0.0'
        }
        
        # Background tasks
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.background_tasks = []
        
        # Initialize platform profiles
        self._initialize_platform_profiles()
        
        # Start background monitoring
        self._start_background_monitoring()
        
        self.status = SystemStatus.RUNNING
        logger.info("Intelligent Platform Profiles system initialized successfully")
    
    def _initialize_platform_profiles(self):
        """Initialize platform profiles for all supported platforms."""
        for platform in Platform:
            profile = PlatformProfile(
                platform=platform,
                profile_type=ProfileType.ALGORITHM_PROFILE,
                algorithm_understanding={},
                audience_behavior={},
                timing_patterns={},
                feature_preferences={},
                trend_cycles={},
                optimization_strategies={},
                performance_metrics={},
                confidence_scores={},
                last_updated=datetime.now(),
                learning_status="initializing",
                version="1.0.0"
            )
            self.platform_profiles[platform] = profile
    
    def _start_background_monitoring(self):
        """Start background monitoring tasks."""
        # Performance monitoring
        self.background_tasks.append(
            self.executor.submit(self._performance_monitor_loop)
        )
        
        # Learning system
        self.background_tasks.append(
            self.executor.submit(self._learning_system_loop)
        )
        
        # Recommendation generation
        self.background_tasks.append(
            self.executor.submit(self._recommendation_generation_loop)
        )
    
    def analyze_platform(self, platform: Platform, content_data: Dict[str, Any],
                        user_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Comprehensive platform analysis."""
        start_time = time.time()
        
        try:
            # Security validation
            client_id = user_context.get('client_id', 'anonymous') if user_context else 'anonymous'
            source_ip = user_context.get('source_ip') if user_context else None
            
            is_valid, validation_errors = self.security_manager.validate_request(
                content_data, client_id, source_ip
            )
            
            if not is_valid:
                self.system_stats['failed_requests'] += 1
                return {
                    'success': False,
                    'error': 'Security validation failed',
                    'details': validation_errors
                }
            
            # Perform comprehensive analysis
            analysis_result = {
                'platform': platform.value,
                'timestamp': datetime.now().isoformat(),
                'algorithm_analysis': self.algorithm_understanding.analyze_algorithm_compatibility(
                    platform, content_data
                ),
                'audience_analysis': self.audience_behavior_analyzer.analyze_audience_behavior(
                    content_data, platform
                ),
                'timing_analysis': self.optimal_timing_detector.detect_optimal_timing(
                    content_data, platform
                ),
                'feature_analysis': self.feature_preferences_analyzer.analyze_feature_preferences(
                    content_data, platform
                ),
                'trend_analysis': self.trend_cycles_mapper.map_trend_cycles(
                    content_data, platform
                ),
                'optimization_recommendations': self.adaptive_optimization_engine.generate_optimization_strategies(
                    content_data, platform
                ),
                'trend_predictions': self.trend_prediction_system.predict_trend_performance(
                    content_data, platform
                ),
                'cross_platform_insights': self.cross_platform_learning_network.identify_universal_elements(
                    {platform: content_data}
                )
            }
            
            # Update performance metrics
            processing_time = time.time() - start_time
            self._update_performance_metrics(processing_time, True)
            
            # Update platform profile
            self._update_platform_profile(platform, analysis_result)
            
            # Generate recommendations
            self._generate_recommendations(platform, analysis_result)
            
            self.system_stats['successful_requests'] += 1
            
            return {
                'success': True,
                'analysis': analysis_result,
                'processing_time': processing_time,
                'recommendations': self._get_platform_recommendations(platform)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing platform {platform.value}: {str(e)}")
            self.system_stats['failed_requests'] += 1
            self._update_performance_metrics(time.time() - start_time, False)
            
            return {
                'success': False,
                'error': str(e),
                'processing_time': time.time() - start_time
            }
        
        finally:
            self.system_stats['total_requests'] += 1
    
    def batch_analyze_platforms(self, content_data: Dict[str, Any],
                              platforms: List[Platform] = None,
                              user_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Batch analysis across multiple platforms."""
        if platforms is None:
            platforms = list(Platform)
        
        start_time = time.time()
        results = {}
        
        try:
            # Security validation
            client_id = user_context.get('client_id', 'anonymous') if user_context else 'anonymous'
            source_ip = user_context.get('source_ip') if user_context else None
            
            is_valid, validation_errors = self.security_manager.validate_request(
                content_data, client_id, source_ip
            )
            
            if not is_valid:
                return {
                    'success': False,
                    'error': 'Security validation failed',
                    'details': validation_errors
                }
            
            # Parallel analysis using thread pool
            futures = {}
            for platform in platforms:
                future = self.executor.submit(
                    self.analyze_platform, platform, content_data, user_context
                )
                futures[platform] = future
            
            # Collect results
            for platform, future in futures.items():
                try:
                    result = future.result(timeout=30)  # 30 second timeout
                    results[platform.value] = result
                except Exception as e:
                    logger.error(f"Error in batch analysis for {platform.value}: {str(e)}")
                    results[platform.value] = {
                        'success': False,
                        'error': str(e)
                    }
            
            # Cross-platform analysis
            successful_results = {
                platform: result for platform, result in results.items()
                if result.get('success', False)
            }
            
            cross_platform_analysis = {}
            if len(successful_results) > 1:
                # Reconstruct platform data for cross-platform analysis
                platform_data = {}
                for platform_name, result in successful_results.items():
                    platform_enum = Platform(platform_name)
                    platform_data[platform_enum] = content_data
                
                # Perform cross-platform learning
                shared_patterns = self.cross_platform_learning_network.discover_shared_patterns(
                    platform_data
                )
                
                cross_platform_analysis = {
                    'shared_patterns': len(shared_patterns),
                    'universal_elements': self.cross_platform_learning_network.identify_universal_elements(
                        platform_data
                    ),
                    'platform_differences': [
                        self.cross_platform_learning_network.analyze_platform_differences(
                            list(platform_data.keys())[0], platform
                        )
                        for platform in list(platform_data.keys())[1:]
                    ]
                }
            
            processing_time = time.time() - start_time
            
            return {
                'success': True,
                'batch_results': results,
                'cross_platform_analysis': cross_platform_analysis,
                'processing_time': processing_time,
                'platforms_analyzed': len(platforms),
                'successful_analyses': len(successful_results)
            }
            
        except Exception as e:
            logger.error(f"Error in batch platform analysis: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'processing_time': time.time() - start_time
            }
    
    def get_platform_profile(self, platform: Platform) -> Dict[str, Any]:
        """Get complete platform profile."""
        profile = self.platform_profiles.get(platform)
        if not profile:
            return {'error': f'Profile not found for platform {platform.value}'}
        
        return {
            'platform': profile.platform.value,
            'profile_type': profile.profile_type.value,
            'algorithm_understanding': profile.algorithm_understanding,
            'audience_behavior': profile.audience_behavior,
            'timing_patterns': profile.timing_patterns,
            'feature_preferences': profile.feature_preferences,
            'trend_cycles': profile.trend_cycles,
            'optimization_strategies': profile.optimization_strategies,
            'performance_metrics': profile.performance_metrics,
            'confidence_scores': profile.confidence_scores,
            'last_updated': profile.last_updated.isoformat(),
            'learning_status': profile.learning_status,
            'version': profile.version
        }
    
    def get_optimization_recommendations(self, platform: Platform,
                                       content_data: Dict[str, Any]) -> List[IntelligenceRecommendation]:
        """Get optimization recommendations for specific platform."""
        recommendations = []
        
        try:
            # Generate algorithm-specific recommendations
            algorithm_recs = self.algorithm_understanding.get_platform_recommendations(
                platform, content_data
            )
            
            # Generate timing recommendations
            timing_recs = self.optimal_timing_detector.get_timing_recommendations(
                content_data, platform
            )
            
            # Generate feature optimization recommendations
            feature_recs = self.feature_preferences_analyzer.get_optimization_recommendations(
                content_data, platform
            )
            
            # Generate trend-based recommendations
            trend_recs = self.trend_prediction_system.get_trend_recommendations(
                content_data, platform
            )
            
            # Combine and prioritize recommendations
            all_recommendations = []
            all_recommendations.extend(algorithm_recs)
            all_recommendations.extend(timing_recs)
            all_recommendations.extend(feature_recs)
            all_recommendations.extend(trend_recs)
            
            # Convert to IntelligenceRecommendation format
            for i, rec in enumerate(all_recommendations):
                recommendation = IntelligenceRecommendation(
                    recommendation_id=f"rec_{platform.value}_{i}",
                    platform=platform,
                    recommendation_type=rec.get('type', 'optimization'),
                    title=rec.get('title', 'Optimization Recommendation'),
                    description=rec.get('description', 'No description available'),
                    priority=rec.get('priority', 'medium'),
                    confidence=rec.get('confidence', 0.5),
                    expected_impact=rec.get('expected_impact', 0.0),
                    implementation_steps=rec.get('implementation_steps', []),
                    success_metrics=rec.get('success_metrics', []),
                    risk_factors=rec.get('risk_factors', []),
                    related_components=rec.get('related_components', []),
                    timestamp=datetime.now()
                )
                recommendations.append(recommendation)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating optimization recommendations: {str(e)}")
            return []
    
    def predict_content_performance(self, platform: Platform,
                                  content_data: Dict[str, Any]) -> Dict[str, Any]:
        """Predict content performance across platforms."""
        try:
            # Get trend predictions
            trend_predictions = self.trend_prediction_system.predict_trend_performance(
                content_data, platform
            )
            
            # Get optimization predictions
            optimization_predictions = self.adaptive_optimization_engine.predict_optimization_impact(
                content_data, platform
            )
            
            # Get timing predictions
            timing_predictions = self.optimal_timing_detector.predict_timing_impact(
                content_data, platform
            )
            
            # Combine predictions
            performance_prediction = {
                'platform': platform.value,
                'overall_score': np.mean([
                    trend_predictions.get('performance_score', 0.5),
                    optimization_predictions.get('performance_score', 0.5),
                    timing_predictions.get('performance_score', 0.5)
                ]),
                'trend_performance': trend_predictions,
                'optimization_performance': optimization_predictions,
                'timing_performance': timing_predictions,
                'confidence': np.mean([
                    trend_predictions.get('confidence', 0.5),
                    optimization_predictions.get('confidence', 0.5),
                    timing_predictions.get('confidence', 0.5)
                ]),
                'timestamp': datetime.now().isoformat()
            }
            
            return performance_prediction
            
        except Exception as e:
            logger.error(f"Error predicting content performance: {str(e)}")
            return {
                'error': str(e),
                'platform': platform.value,
                'timestamp': datetime.now().isoformat()
            }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            'status': self.status.value,
            'uptime_hours': (time.time() - self.system_stats['uptime_start']) / 3600,
            'system_stats': self.system_stats,
            'performance_metrics': self._get_latest_performance_metrics(),
            'learning_progress': asdict(self.learning_progress),
            'security_status': self.security_manager.get_security_status(),
            'component_status': {
                'algorithm_understanding': 'active',
                'trend_cycles_mapper': 'active',
                'audience_behavior_analyzer': 'active',
                'optimal_timing_detector': 'active',
                'feature_preferences_analyzer': 'active',
                'adaptive_optimization_engine': 'active',
                'trend_prediction_system': 'active',
                'cross_platform_learning_network': 'active',
                'security_manager': 'active'
            },
            'platform_profiles': len(self.platform_profiles),
            'recommendations_generated': len(self.recommendations),
            'background_tasks': len(self.background_tasks),
            'version': self.system_stats['version']
        }
    
    def export_intelligence_data(self, filepath: str, platforms: List[Platform] = None):
        """Export intelligence data to file."""
        if platforms is None:
            platforms = list(Platform)
        
        try:
            export_data = {
                'export_timestamp': datetime.now().isoformat(),
                'system_version': self.system_stats['version'],
                'platform_profiles': {
                    platform.value: self.get_platform_profile(platform)
                    for platform in platforms
                },
                'learning_progress': asdict(self.learning_progress),
                'performance_history': [
                    asdict(metric) for metric in list(self.performance_history)[-100:]
                ],
                'recent_recommendations': [
                    asdict(rec) for rec in list(self.recommendations)[-20:]
                ],
                'system_statistics': self.system_stats,
                'cross_platform_patterns': self.cross_platform_learning_network.get_learning_statistics()
            }
            
            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            logger.info(f"Intelligence data exported to {filepath}")
            
        except Exception as e:
            logger.error(f"Error exporting intelligence data: {str(e)}")
    
    def load_intelligence_data(self, filepath: str):
        """Load intelligence data from file."""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            # Update learning progress
            if 'learning_progress' in data:
                progress_data = data['learning_progress']
                self.learning_progress = LearningProgress(**progress_data)
            
            # Update system statistics
            if 'system_statistics' in data:
                self.system_stats.update(data['system_statistics'])
            
            logger.info(f"Intelligence data loaded from {filepath}")
            
        except Exception as e:
            logger.error(f"Error loading intelligence data: {str(e)}")
    
    def _update_performance_metrics(self, processing_time: float, success: bool):
        """Update performance metrics."""
        with self.performance_lock:
            # Calculate current metrics
            memory_usage = self._get_memory_usage()
            cpu_usage = self._get_cpu_usage()
            
            metrics = PerformanceMetrics(
                processing_time=processing_time,
                memory_usage=memory_usage,
                cpu_usage=cpu_usage,
                accuracy_score=0.85 if success else 0.0,  # Placeholder
                confidence_score=0.9 if success else 0.0,  # Placeholder
                throughput=1.0 / processing_time if processing_time > 0 else 0.0,
                error_rate=0.0 if success else 1.0,
                learning_rate=0.01,  # Placeholder
                optimization_effectiveness=0.8 if success else 0.0,  # Placeholder
                timestamp=datetime.now()
            )
            
            self.performance_history.append(metrics)
            
            # Update average response time
            if self.system_stats['total_requests'] > 0:
                self.system_stats['average_response_time'] = (
                    self.system_stats['average_response_time'] * (self.system_stats['total_requests'] - 1) + 
                    processing_time
                ) / self.system_stats['total_requests']
    
    def _get_latest_performance_metrics(self) -> Dict[str, Any]:
        """Get latest performance metrics."""
        if not self.performance_history:
            return {}
        
        latest = self.performance_history[-1]
        return asdict(latest)
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage."""
        try:
            import psutil
            return psutil.Process().memory_percent()
        except ImportError:
            return 0.0
    
    def _get_cpu_usage(self) -> float:
        """Get current CPU usage."""
        try:
            import psutil
            return psutil.cpu_percent(interval=1)
        except ImportError:
            return 0.0
    
    def _update_platform_profile(self, platform: Platform, analysis_result: Dict[str, Any]):
        """Update platform profile with analysis results."""
        profile = self.platform_profiles[platform]
        
        # Update profile components
        profile.algorithm_understanding.update(analysis_result.get('algorithm_analysis', {}))
        profile.audience_behavior.update(analysis_result.get('audience_analysis', {}))
        profile.timing_patterns.update(analysis_result.get('timing_analysis', {}))
        profile.feature_preferences.update(analysis_result.get('feature_analysis', {}))
        profile.trend_cycles.update(analysis_result.get('trend_analysis', {}))
        profile.optimization_strategies.update(analysis_result.get('optimization_recommendations', {}))
        
        # Update metadata
        profile.last_updated = datetime.now()
        profile.learning_status = "active"
        
        # Update confidence scores
        profile.confidence_scores.update({
            'algorithm': analysis_result.get('algorithm_analysis', {}).get('confidence', 0.0),
            'audience': analysis_result.get('audience_analysis', {}).get('confidence', 0.0),
            'timing': analysis_result.get('timing_analysis', {}).get('confidence', 0.0),
            'features': analysis_result.get('feature_analysis', {}).get('confidence', 0.0),
            'trends': analysis_result.get('trend_analysis', {}).get('confidence', 0.0),
            'optimization': analysis_result.get('optimization_recommendations', {}).get('confidence', 0.0)
        })
    
    def _generate_recommendations(self, platform: Platform, analysis_result: Dict[str, Any]):
        """Generate recommendations based on analysis results."""
        with self.recommendation_lock:
            # Generate recommendations based on analysis
            recommendations = []
            
            # Algorithm recommendations
            if analysis_result.get('algorithm_analysis', {}).get('compatibility_score', 0) < 0.7:
                recommendations.append(IntelligenceRecommendation(
                    recommendation_id=f"algo_{platform.value}_{len(self.recommendations)}",
                    platform=platform,
                    recommendation_type="algorithm_optimization",
                    title="Improve Algorithm Compatibility",
                    description="Content may not align well with platform algorithm preferences",
                    priority="high",
                    confidence=0.8,
                    expected_impact=0.3,
                    implementation_steps=["Analyze algorithm preferences", "Adjust content strategy"],
                    success_metrics=["compatibility_score", "engagement_rate"],
                    risk_factors=["may_reduce_reach"],
                    related_components=["algorithm_understanding"],
                    timestamp=datetime.now()
                ))
            
            # Timing recommendations
            if analysis_result.get('timing_analysis', {}).get('optimal_score', 0) < 0.6:
                recommendations.append(IntelligenceRecommendation(
                    recommendation_id=f"timing_{platform.value}_{len(self.recommendations)}",
                    platform=platform,
                    recommendation_type="timing_optimization",
                    title="Optimize Publishing Time",
                    description="Current timing may not be optimal for audience engagement",
                    priority="medium",
                    confidence=0.7,
                    expected_impact=0.2,
                    implementation_steps=["Analyze audience activity", "Adjust publishing schedule"],
                    success_metrics=["engagement_rate", "reach"],
                    risk_factors=["scheduling_conflicts"],
                    related_components=["optimal_timing_detector"],
                    timestamp=datetime.now()
                ))
            
            # Add recommendations to queue
            for rec in recommendations:
                self.recommendations.append(rec)
    
    def _get_platform_recommendations(self, platform: Platform, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recommendations for specific platform."""
        with self.recommendation_lock:
            platform_recs = [
                asdict(rec) for rec in self.recommendations
                if rec.platform == platform
            ]
            return sorted(platform_recs, key=lambda x: x['confidence'], reverse=True)[:limit]
    
    def _performance_monitor_loop(self):
        """Background performance monitoring loop."""
        while self.status != SystemStatus.ERROR:
            try:
                # Monitor system performance
                time.sleep(60)  # Check every minute
                
                # Update performance metrics
                self._update_performance_metrics(0.0, True)
                
                # Check for performance issues
                if self.performance_history:
                    latest_metrics = self.performance_history[-1]
                    if latest_metrics.memory_usage > 80:
                        logger.warning("High memory usage detected")
                    if latest_metrics.cpu_usage > 80:
                        logger.warning("High CPU usage detected")
                
            except Exception as e:
                logger.error(f"Error in performance monitoring: {str(e)}")
                time.sleep(5)
    
    def _learning_system_loop(self):
        """Background learning system loop."""
        while self.status != SystemStatus.ERROR:
            try:
                # Learning system updates
                time.sleep(300)  # Check every 5 minutes
                
                self.status = SystemStatus.LEARNING
                
                # Update learning progress
                self.learning_progress.learning_sessions += 1
                self.learning_progress.last_learning_session = datetime.now()
                
                # Trigger cross-platform learning
                # This would be implemented based on available data
                
                self.status = SystemStatus.RUNNING
                
            except Exception as e:
                logger.error(f"Error in learning system: {str(e)}")
                time.sleep(10)
    
    def _recommendation_generation_loop(self):
        """Background recommendation generation loop."""
        while self.status != SystemStatus.ERROR:
            try:
                # Generate recommendations
                time.sleep(600)  # Check every 10 minutes
                
                # Clean old recommendations
                with self.recommendation_lock:
                    cutoff_time = datetime.now() - timedelta(hours=24)
                    current_recs = [
                        rec for rec in self.recommendations
                        if rec.timestamp > cutoff_time
                    ]
                    self.recommendations.clear()
                    self.recommendations.extend(current_recs)
                
            except Exception as e:
                logger.error(f"Error in recommendation generation: {str(e)}")
                time.sleep(10)
    
    def __del__(self):
        """Cleanup on destruction."""
        try:
            self.status = SystemStatus.MAINTENANCE
            self.executor.shutdown(wait=False)
        except:
            pass