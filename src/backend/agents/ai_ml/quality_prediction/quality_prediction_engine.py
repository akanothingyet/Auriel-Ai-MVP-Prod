"""
Quality Prediction Engine
=========================

Main orchestrator for the quality prediction system.
Coordinates all components to provide comprehensive quality prediction and improvement suggestions.
"""

import torch
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor

from .success_predictor import SuccessPredictor
from .confidence_calculator import ConfidenceCalculator
from .platform_predictor import PlatformPredictor
from .improvement_suggester import ImprovementSuggester
from ..core.gpu_manager import GPUManager

logger = logging.getLogger(__name__)


class QualityPredictionEngine:
    """Main quality prediction engine that orchestrates all components."""
    
    def __init__(self, 
                 config: Dict[str, Any] = None,
                 gpu_manager: Optional[GPUManager] = None):
        """
        Initialize quality prediction engine.
        
        Args:
            config: Configuration dictionary
            gpu_manager: GPU manager instance
        """
        self.config = config or {}
        self.gpu_manager = gpu_manager or GPUManager()
        
        # Initialize components
        self._initialize_components()
        
        # Prediction cache
        self.prediction_cache = {}
        self.cache_max_size = self.config.get('cache_max_size', 1000)
        
        # Performance tracking
        self.performance_metrics = {
            'total_predictions': 0,
            'avg_prediction_time': 0.0,
            'cache_hit_rate': 0.0,
            'accuracy_over_time': []
        }
        
        # Thread pool for parallel processing
        self.thread_pool = ThreadPoolExecutor(max_workers=4)
        
    def _initialize_components(self):
        """Initialize all prediction components."""
        try:
            # Success predictor
            self.success_predictor = SuccessPredictor(
                config=self.config.get('success_predictor', {}),
                gpu_manager=self.gpu_manager
            )
            
            # Confidence calculator
            self.confidence_calculator = ConfidenceCalculator(
                confidence_level=self.config.get('confidence_level', 0.95),
                min_samples=self.config.get('min_samples', 10)
            )
            
            # Platform predictor
            self.platform_predictor = PlatformPredictor(
                config=self.config.get('platform_predictor', {}),
                gpu_manager=self.gpu_manager
            )
            
            # Improvement suggester
            self.improvement_suggester = ImprovementSuggester(
                min_impact_threshold=self.config.get('min_impact_threshold', 0.1)
            )
            
            logger.info("Quality prediction engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing quality prediction engine: {e}")
            raise
            
    def predict_quality(self, 
                       video_features: Dict[str, Any],
                       platform: str = 'general',
                       include_suggestions: bool = True,
                       include_confidence: bool = True) -> Dict[str, Any]:
        """
        Comprehensive quality prediction for a video.
        
        Args:
            video_features: Video feature dictionary
            platform: Target platform
            include_suggestions: Whether to include improvement suggestions
            include_confidence: Whether to include confidence intervals
            
        Returns:
            Complete quality prediction results
        """
        start_time = datetime.now()
        
        try:
            # Check cache first
            cache_key = self._generate_cache_key(video_features, platform)
            if cache_key in self.prediction_cache:
                cached_result = self.prediction_cache[cache_key]
                cached_result['from_cache'] = True
                self._update_cache_metrics(True)
                return cached_result
                
            # Perform predictions
            prediction_results = self._perform_predictions(
                video_features, platform, include_suggestions, include_confidence
            )
            
            # Cache results
            self._cache_prediction(cache_key, prediction_results)
            
            # Update performance metrics
            prediction_time = (datetime.now() - start_time).total_seconds()
            self._update_performance_metrics(prediction_time)
            
            return prediction_results
            
        except Exception as e:
            logger.error(f"Error in quality prediction: {e}")
            return {
                'error': str(e),
                'timestamp': datetime.now().isoformat(),
                'platform': platform
            }
            
    def _perform_predictions(self, 
                           video_features: Dict[str, Any],
                           platform: str,
                           include_suggestions: bool,
                           include_confidence: bool) -> Dict[str, Any]:
        """Perform all predictions and analysis."""
        results = {
            'timestamp': datetime.now().isoformat(),
            'platform': platform,
            'from_cache': False
        }
        
        # Success prediction
        success_prediction = self.success_predictor.predict_success(
            video_features, platform
        )
        results['success_prediction'] = success_prediction
        
        # Platform-specific prediction
        platform_prediction = self.platform_predictor.predict_platform_success(
            video_features, platform
        )
        results['platform_prediction'] = platform_prediction
        
        # Confidence intervals
        if include_confidence:
            confidence_result = self.confidence_calculator.calculate_confidence_interval(
                success_prediction['success_probability'],
                video_features
            )
            results['confidence_analysis'] = confidence_result
            
        # Improvement suggestions
        if include_suggestions:
            suggestions = self.improvement_suggester.generate_suggestions(
                video_features, platform
            )
            results['improvement_suggestions'] = suggestions
            results['suggestion_summary'] = self.improvement_suggester.get_suggestion_summary(suggestions)
            
        # Overall quality assessment
        results['overall_assessment'] = self._generate_overall_assessment(
            success_prediction, platform_prediction, results.get('confidence_analysis')
        )
        
        # Quality score breakdown
        results['quality_breakdown'] = self._generate_quality_breakdown(
            video_features, success_prediction, platform_prediction
        )
        
        return results
        
    def _generate_overall_assessment(self, 
                                   success_prediction: Dict[str, Any],
                                   platform_prediction: Dict[str, Any],
                                   confidence_analysis: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate overall quality assessment."""
        # Calculate weighted score
        success_score = success_prediction['success_probability']
        platform_score = platform_prediction['success_probability']
        
        # Weight platform-specific score more heavily
        overall_score = (success_score * 0.4) + (platform_score * 0.6)
        
        # Determine quality level
        if overall_score >= 0.8:
            quality_level = 'excellent'
            recommendation = 'Ready to publish - high viral potential'
        elif overall_score >= 0.6:
            quality_level = 'good'
            recommendation = 'Good quality with some optimization opportunities'
        elif overall_score >= 0.4:
            quality_level = 'average'
            recommendation = 'Significant improvements needed before publishing'
        elif overall_score >= 0.2:
            quality_level = 'poor'
            recommendation = 'Major revisions required'
        else:
            quality_level = 'very_poor'
            recommendation = 'Consider recreating with different approach'
            
        assessment = {
            'overall_score': float(overall_score),
            'quality_level': quality_level,
            'recommendation': recommendation,
            'success_probability': float(success_score),
            'platform_optimization': float(platform_score),
            'confidence_rating': 'unknown'
        }
        
        # Add confidence rating
        if confidence_analysis:
            reliability = confidence_analysis.get('reliability', 'unknown')
            assessment['confidence_rating'] = reliability
            assessment['margin_of_error'] = confidence_analysis.get('margin_of_error', 0.0)
            
        return assessment
        
    def _generate_quality_breakdown(self, 
                                  video_features: Dict[str, Any],
                                  success_prediction: Dict[str, Any],
                                  platform_prediction: Dict[str, Any]) -> Dict[str, Any]:
        """Generate detailed quality breakdown."""
        breakdown = {
            'content_quality': self._calculate_content_quality(video_features),
            'technical_quality': self._calculate_technical_quality(video_features),
            'engagement_potential': self._calculate_engagement_potential(video_features),
            'platform_alignment': platform_prediction.get('optimization_score', 0.5),
            'viral_potential': self._calculate_viral_potential(video_features),
            'production_value': self._calculate_production_value(video_features)
        }
        
        # Add factor importance
        breakdown['factor_importance'] = {
            'content_quality': 0.25,
            'technical_quality': 0.15,
            'engagement_potential': 0.25,
            'platform_alignment': 0.20,
            'viral_potential': 0.10,
            'production_value': 0.05
        }
        
        # Calculate weighted average
        total_score = 0.0
        for factor, score in breakdown.items():
            if factor != 'factor_importance' and isinstance(score, (int, float)):
                weight = breakdown['factor_importance'].get(factor, 0.0)
                total_score += score * weight
                
        breakdown['weighted_average'] = total_score
        
        return breakdown
        
    def _calculate_content_quality(self, video_features: Dict[str, Any]) -> float:
        """Calculate content quality score."""
        content_factors = [
            'story_coherence',
            'narrative_arc',
            'information_value',
            'entertainment_value',
            'originality_score'
        ]
        
        scores = []
        for factor in content_factors:
            score = video_features.get(factor, 0.5)
            scores.append(score)
            
        return np.mean(scores) if scores else 0.5
        
    def _calculate_technical_quality(self, video_features: Dict[str, Any]) -> float:
        """Calculate technical quality score."""
        technical_factors = [
            'video_quality',
            'audio_quality',
            'stability_score',
            'compression_quality',
            'resolution_score'
        ]
        
        scores = []
        for factor in technical_factors:
            score = video_features.get(factor, 0.5)
            scores.append(score)
            
        return np.mean(scores) if scores else 0.5
        
    def _calculate_engagement_potential(self, video_features: Dict[str, Any]) -> float:
        """Calculate engagement potential score."""
        engagement_factors = [
            'hook_strength',
            'emotional_peaks',
            'engagement_triggers',
            'shareability_score',
            'call_to_action_strength'
        ]
        
        scores = []
        for factor in engagement_factors:
            score = video_features.get(factor, 0.5)
            scores.append(score)
            
        return np.mean(scores) if scores else 0.5
        
    def _calculate_viral_potential(self, video_features: Dict[str, Any]) -> float:
        """Calculate viral potential score."""
        viral_factors = [
            'surprise_elements',
            'trending_elements',
            'memetic_potential',
            'controversy_level',
            'timing_relevance'
        ]
        
        scores = []
        for factor in viral_factors:
            score = video_features.get(factor, 0.5)
            scores.append(score)
            
        return np.mean(scores) if scores else 0.5
        
    def _calculate_production_value(self, video_features: Dict[str, Any]) -> float:
        """Calculate production value score."""
        production_factors = [
            'visual_aesthetics',
            'audio_production',
            'editing_quality',
            'color_grading',
            'overall_polish'
        ]
        
        scores = []
        for factor in production_factors:
            score = video_features.get(factor, 0.5)
            scores.append(score)
            
        return np.mean(scores) if scores else 0.5
        
    def batch_predict_quality(self, 
                            video_list: List[Dict[str, Any]],
                            platform: str = 'general',
                            max_workers: int = 4) -> List[Dict[str, Any]]:
        """
        Batch quality prediction for multiple videos.
        
        Args:
            video_list: List of video feature dictionaries
            platform: Target platform
            max_workers: Maximum parallel workers
            
        Returns:
            List of prediction results
        """
        try:
            # Use thread pool for parallel processing
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = []
                
                for video_features in video_list:
                    future = executor.submit(
                        self.predict_quality,
                        video_features,
                        platform,
                        include_suggestions=True,
                        include_confidence=True
                    )
                    futures.append(future)
                    
                # Collect results
                results = []
                for future in futures:
                    try:
                        result = future.result(timeout=30)  # 30 second timeout
                        results.append(result)
                    except Exception as e:
                        logger.error(f"Error in batch prediction: {e}")
                        results.append({
                            'error': str(e),
                            'timestamp': datetime.now().isoformat(),
                            'platform': platform
                        })
                        
                return results
                
        except Exception as e:
            logger.error(f"Error in batch quality prediction: {e}")
            return []
            
    def compare_platforms(self, 
                         video_features: Dict[str, Any],
                         platforms: List[str] = ['tiktok', 'youtube', 'instagram']) -> Dict[str, Any]:
        """
        Compare quality predictions across multiple platforms.
        
        Args:
            video_features: Video feature dictionary
            platforms: List of platforms to compare
            
        Returns:
            Platform comparison results
        """
        try:
            comparison_results = {
                'timestamp': datetime.now().isoformat(),
                'platforms': {},
                'best_platform': None,
                'platform_ranking': [],
                'optimization_opportunities': {}
            }
            
            # Get predictions for each platform
            for platform in platforms:
                platform_result = self.predict_quality(
                    video_features,
                    platform,
                    include_suggestions=True,
                    include_confidence=False
                )
                comparison_results['platforms'][platform] = platform_result
                
            # Rank platforms by success probability
            platform_scores = []
            for platform in platforms:
                result = comparison_results['platforms'][platform]
                if 'error' not in result:
                    score = result['overall_assessment']['overall_score']
                    platform_scores.append((platform, score))
                    
            # Sort by score
            platform_scores.sort(key=lambda x: x[1], reverse=True)
            comparison_results['platform_ranking'] = platform_scores
            
            if platform_scores:
                comparison_results['best_platform'] = platform_scores[0][0]
                
            # Identify optimization opportunities
            for platform in platforms:
                result = comparison_results['platforms'][platform]
                if 'error' not in result and 'improvement_suggestions' in result:
                    suggestions = result['improvement_suggestions']
                    if suggestions:
                        comparison_results['optimization_opportunities'][platform] = [
                            s.title for s in suggestions[:3]  # Top 3 suggestions
                        ]
                        
            return comparison_results
            
        except Exception as e:
            logger.error(f"Error in platform comparison: {e}")
            return {
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            
    def update_performance_feedback(self, 
                                  prediction_id: str,
                                  actual_performance: Dict[str, Any]):
        """
        Update models with actual performance feedback.
        
        Args:
            prediction_id: ID of the prediction
            actual_performance: Actual performance metrics
        """
        try:
            # Update success predictor
            if 'success_score' in actual_performance:
                # Find the original prediction
                # This would require storing predictions with IDs
                pass
                
            # Update confidence calculator
            if 'confidence_accuracy' in actual_performance:
                # Update confidence model
                pass
                
            # Update improvement suggester
            if 'improvement_results' in actual_performance:
                # Track suggestion effectiveness
                pass
                
        except Exception as e:
            logger.error(f"Error updating performance feedback: {e}")
            
    def _generate_cache_key(self, video_features: Dict[str, Any], platform: str) -> str:
        """Generate cache key for prediction."""
        # Create a hash of the video features and platform
        import hashlib
        import json
        
        # Sort features for consistent hashing
        sorted_features = json.dumps(video_features, sort_keys=True)
        cache_string = f"{sorted_features}_{platform}"
        
        return hashlib.md5(cache_string.encode()).hexdigest()
        
    def _cache_prediction(self, cache_key: str, prediction_results: Dict[str, Any]):
        """Cache prediction results."""
        try:
            # Remove timestamp for caching
            cached_results = prediction_results.copy()
            cached_results.pop('timestamp', None)
            
            # Add to cache
            self.prediction_cache[cache_key] = cached_results
            
            # Maintain cache size
            if len(self.prediction_cache) > self.cache_max_size:
                # Remove oldest entries
                oldest_keys = list(self.prediction_cache.keys())[:len(self.prediction_cache) - self.cache_max_size]
                for key in oldest_keys:
                    del self.prediction_cache[key]
                    
        except Exception as e:
            logger.error(f"Error caching prediction: {e}")
            
    def _update_cache_metrics(self, cache_hit: bool):
        """Update cache performance metrics."""
        try:
            total_requests = self.performance_metrics['total_predictions']
            current_hit_rate = self.performance_metrics['cache_hit_rate']
            
            # Update hit rate with exponential moving average
            if total_requests > 0:
                alpha = 0.1
                new_hit_rate = 1.0 if cache_hit else 0.0
                self.performance_metrics['cache_hit_rate'] = (
                    (1 - alpha) * current_hit_rate + alpha * new_hit_rate
                )
                
        except Exception as e:
            logger.error(f"Error updating cache metrics: {e}")
            
    def _update_performance_metrics(self, prediction_time: float):
        """Update performance metrics."""
        try:
            self.performance_metrics['total_predictions'] += 1
            
            # Update average prediction time
            total_predictions = self.performance_metrics['total_predictions']
            current_avg = self.performance_metrics['avg_prediction_time']
            
            self.performance_metrics['avg_prediction_time'] = (
                (current_avg * (total_predictions - 1) + prediction_time) / total_predictions
            )
            
        except Exception as e:
            logger.error(f"Error updating performance metrics: {e}")
            
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics."""
        return {
            'engine_metrics': self.performance_metrics.copy(),
            'success_predictor_metrics': self.success_predictor.get_performance_stats(),
            'platform_predictor_metrics': self.platform_predictor.get_platform_performance(),
            'confidence_calculator_metrics': self.confidence_calculator.get_prediction_statistics(),
            'improvement_suggester_metrics': self.improvement_suggester.get_effectiveness_report(),
            'cache_size': len(self.prediction_cache),
            'cache_max_size': self.cache_max_size
        }
        
    def clear_cache(self):
        """Clear prediction cache."""
        self.prediction_cache.clear()
        logger.info("Prediction cache cleared")
        
    def save_models(self, save_path: Path):
        """Save all models to disk."""
        try:
            save_path = Path(save_path)
            save_path.mkdir(parents=True, exist_ok=True)
            
            # Save success predictor
            self.success_predictor.save(save_path / 'success_predictor.pt')
            
            # Save platform predictor
            self.platform_predictor.save(save_path / 'platform_predictor.pt')
            
            # Save configuration
            import json
            with open(save_path / 'config.json', 'w') as f:
                json.dump(self.config, f, indent=2)
                
            logger.info(f"Models saved to {save_path}")
            
        except Exception as e:
            logger.error(f"Error saving models: {e}")
            
    def load_models(self, load_path: Path):
        """Load all models from disk."""
        try:
            load_path = Path(load_path)
            
            # Load success predictor
            if (load_path / 'success_predictor.pt').exists():
                self.success_predictor.load(load_path / 'success_predictor.pt')
                
            # Load platform predictor
            if (load_path / 'platform_predictor.pt').exists():
                self.platform_predictor.load(load_path / 'platform_predictor.pt')
                
            logger.info(f"Models loaded from {load_path}")
            
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            
    def get_system_health(self) -> Dict[str, Any]:
        """Get system health status."""
        health = {
            'timestamp': datetime.now().isoformat(),
            'status': 'healthy',
            'components': {
                'success_predictor': 'healthy',
                'platform_predictor': 'healthy',
                'confidence_calculator': 'healthy',
                'improvement_suggester': 'healthy'
            },
            'performance': self.performance_metrics.copy(),
            'gpu_available': self.gpu_manager.is_available(),
            'memory_usage': self.gpu_manager.get_memory_usage() if self.gpu_manager.is_available() else None
        }
        
        # Check component health
        try:
            # Test success predictor
            test_features = {'test': 0.5}
            self.success_predictor.predict_success(test_features)
        except Exception as e:
            health['components']['success_predictor'] = f'error: {str(e)}'
            health['status'] = 'degraded'
            
        try:
            # Test platform predictor
            self.platform_predictor.predict_platform_success(test_features, 'general')
        except Exception as e:
            health['components']['platform_predictor'] = f'error: {str(e)}'
            health['status'] = 'degraded'
            
        return health