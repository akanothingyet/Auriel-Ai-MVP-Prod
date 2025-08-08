"""
Viral Intelligence Video Processing Integration
==============================================

Integration module for connecting viral intelligence system with video processing pipeline.
Provides API endpoints, orchestration, and security for viral intelligence features.
"""

import os
import sys
import asyncio
import json
import torch
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import logging
from pathlib import Path

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from agents.ai_ml.viral_intelligence.viral_intelligence_engine import (
    ViralIntelligenceEngine,
    ViralPrediction,
    ViralOptimizationResult,
    ViralOptimizationStrategy
)
from agents.ai_ml.viral_intelligence.security.secure_viral_intelligence import (
    ViralIntelligenceSecurityManager
)

logger = logging.getLogger(__name__)


class ViralIntelligencePipelineIntegration:
    """Integration layer for viral intelligence in video processing pipeline."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize viral intelligence pipeline integration."""
        self.config = config or self._get_default_config()
        
        # Initialize viral intelligence components
        self.viral_engine = ViralIntelligenceEngine()
        self.security_manager = ViralIntelligenceSecurityManager()
        
        # Pipeline state
        self.active_jobs = {}
        self.processing_queue = []
        self.results_cache = {}
        
        # Performance metrics
        self.metrics = {
            'predictions_made': 0,
            'optimizations_performed': 0,
            'average_processing_time': 0.0,
            'success_rate': 0.0,
            'security_incidents': 0
        }
        
        logger.info("Viral Intelligence Pipeline Integration initialized")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration for pipeline integration."""
        return {
            'max_concurrent_jobs': 10,
            'cache_size_limit': 1000,
            'processing_timeout': 300,  # 5 minutes
            'security_enabled': True,
            'feature_extraction_enabled': True,
            'real_time_processing': False,
            'supported_platforms': ['tiktok', 'instagram', 'youtube', 'twitter'],
            'optimization_strategies': ['conservative', 'moderate', 'aggressive'],
            'output_formats': ['json', 'video_metadata', 'report']
        }
    
    async def process_video_for_viral_intelligence(self, 
                                                 video_path: str,
                                                 job_config: Dict[str, Any]) -> Dict[str, Any]:
        """Process video for viral intelligence analysis."""
        try:
            job_id = f"viral_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self.active_jobs)}"
            
            # Validate and secure job
            security_validation = await self._validate_job_security(job_config)
            if not security_validation['is_safe']:
                return {
                    'job_id': job_id,
                    'status': 'failed',
                    'error': 'Security validation failed',
                    'security_report': security_validation
                }
            
            # Add to active jobs
            self.active_jobs[job_id] = {
                'status': 'processing',
                'video_path': video_path,
                'config': job_config,
                'start_time': datetime.now(),
                'progress': 0
            }
            
            logger.info(f"Starting viral intelligence processing for job {job_id}")
            
            # Extract features from video
            video_features = await self._extract_video_features(video_path, job_config)
            if video_features is None:
                return await self._handle_job_failure(job_id, "Feature extraction failed")
            
            self.active_jobs[job_id]['progress'] = 25
            
            # Perform viral prediction
            platform = job_config.get('target_platform', 'general')
            prediction = await self._perform_viral_prediction(video_features, platform, job_config)
            
            self.active_jobs[job_id]['progress'] = 50
            
            # Optimize content if requested
            optimization_result = None
            if job_config.get('optimize_content', False):
                strategy = ViralOptimizationStrategy(job_config.get('optimization_strategy', 'moderate'))
                optimization_result = await self._perform_content_optimization(
                    video_features, strategy, platform, job_config
                )
            
            self.active_jobs[job_id]['progress'] = 75
            
            # Generate comprehensive report
            report = await self._generate_viral_intelligence_report(
                prediction, optimization_result, job_config
            )
            
            self.active_jobs[job_id]['progress'] = 100
            
            # Store results
            result = {
                'job_id': job_id,
                'status': 'completed',
                'video_path': video_path,
                'prediction': self._serialize_prediction(prediction),
                'optimization': self._serialize_optimization(optimization_result) if optimization_result else None,
                'report': report,
                'processing_time': (datetime.now() - self.active_jobs[job_id]['start_time']).total_seconds(),
                'timestamp': datetime.now().isoformat()
            }
            
            self.results_cache[job_id] = result
            self._update_metrics(result)
            
            # Clean up active job
            del self.active_jobs[job_id]
            
            logger.info(f"Completed viral intelligence processing for job {job_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error in viral intelligence processing: {e}")
            return await self._handle_job_failure(job_id, str(e))
    
    async def _validate_job_security(self, job_config: Dict[str, Any]) -> Dict[str, Any]:
        """Validate job security using security manager."""
        if not self.config.get('security_enabled', True):
            return {'is_safe': True, 'threats': []}
        
        user_context = {
            'user_id': job_config.get('user_id', 'pipeline_user'),
            'ip_address': job_config.get('source_ip', '127.0.0.1'),
            'job_type': 'viral_intelligence'
        }
        
        # Validate request
        security_report = self.security_manager.validate_request(job_config, user_context)
        
        return {
            'is_safe': security_report.is_safe,
            'threats': [threat.threat_type for threat in security_report.threats_detected],
            'action_taken': security_report.action_taken.value,
            'security_score': security_report.security_score
        }
    
    async def _extract_video_features(self, video_path: str, 
                                    job_config: Dict[str, Any]) -> Optional[torch.Tensor]:
        """Extract features from video for viral intelligence analysis."""
        try:
            if not self.config.get('feature_extraction_enabled', True):
                # Use demo features for testing
                return torch.randn(1, 1024)
            
            # Check if video file exists
            if not os.path.exists(video_path):
                logger.error(f"Video file not found: {video_path}")
                return None
            
            # Extract video metadata
            video_info = await self._get_video_metadata(video_path)
            
            # Generate features based on video characteristics
            features = self._generate_features_from_metadata(video_info, job_config)
            
            logger.info(f"Extracted features for video: {video_path}")
            return features
            
        except Exception as e:
            logger.error(f"Feature extraction error: {e}")
            return None
    
    async def _get_video_metadata(self, video_path: str) -> Dict[str, Any]:
        """Get video metadata for feature extraction."""
        # Simplified metadata extraction (in production, use FFmpeg or similar)
        video_file = Path(video_path)
        
        return {
            'duration': 30.0,  # Default duration
            'fps': 30,
            'resolution': {'width': 1920, 'height': 1080},
            'format': video_file.suffix.lower(),
            'file_size': video_file.stat().st_size if video_file.exists() else 0,
            'creation_time': datetime.now().isoformat(),
            'has_audio': True,
            'codec': 'h264'
        }
    
    def _generate_features_from_metadata(self, video_info: Dict[str, Any], 
                                       job_config: Dict[str, Any]) -> torch.Tensor:
        """Generate feature tensor from video metadata."""
        # Create feature vector based on video characteristics
        features = torch.zeros(1, 1024)
        
        # Duration features (0-255)
        duration = min(video_info.get('duration', 30.0), 300.0)  # Cap at 5 minutes
        features[0, 0:64] = torch.tensor([duration / 300.0] * 64)
        
        # Resolution features (256-511)
        resolution = video_info.get('resolution', {'width': 1920, 'height': 1080})
        aspect_ratio = resolution['width'] / resolution['height']
        is_vertical = aspect_ratio < 1.0  # Vertical video
        features[0, 256:320] = torch.tensor([aspect_ratio] * 64)
        features[0, 320:384] = torch.tensor([1.0 if is_vertical else 0.0] * 64)
        
        # Format features (512-767)
        format_mapping = {'.mp4': 1.0, '.mov': 0.8, '.avi': 0.6, '.mkv': 0.4}
        format_score = format_mapping.get(video_info.get('format', '.mp4'), 0.5)
        features[0, 512:576] = torch.tensor([format_score] * 64)
        
        # Platform optimization features (768-1023)
        target_platform = job_config.get('target_platform', 'general')
        platform_features = self._get_platform_features(target_platform, video_info)
        features[0, 768:832] = platform_features[:64]
        
        # Content type features (832-1023)
        content_type = job_config.get('content_type', 'video')
        content_features = self._get_content_type_features(content_type)
        features[0, 832:896] = content_features[:64]
        
        # Random noise for remaining features (simulation)
        features[0, 896:] = torch.randn(128) * 0.1
        
        # Ensure features are in valid range
        features = torch.clamp(features, 0.0, 1.0)
        
        return features
    
    def _get_platform_features(self, platform: str, video_info: Dict[str, Any]) -> torch.Tensor:
        """Get platform-specific features."""
        features = torch.zeros(128)
        
        platform_profiles = {
            'tiktok': {
                'vertical_preference': 1.0,
                'short_duration_preference': 1.0,
                'music_importance': 0.9,
                'trend_sensitivity': 1.0
            },
            'instagram': {
                'vertical_preference': 0.8,
                'short_duration_preference': 0.8,
                'visual_quality_importance': 0.9,
                'story_format_preference': 0.7
            },
            'youtube': {
                'horizontal_preference': 1.0,
                'longer_duration_tolerance': 1.0,
                'thumbnail_importance': 0.9,
                'educational_content_preference': 0.7
            },
            'twitter': {
                'short_duration_preference': 0.9,
                'news_relevance': 0.8,
                'real_time_importance': 1.0,
                'engagement_focus': 0.8
            }
        }
        
        profile = platform_profiles.get(platform, {})
        
        # Apply platform preferences to features
        for i, (key, value) in enumerate(profile.items()):
            if i < 64:
                features[i] = value
        
        return features
    
    def _get_content_type_features(self, content_type: str) -> torch.Tensor:
        """Get content type specific features."""
        features = torch.zeros(128)
        
        type_profiles = {
            'video': [1.0, 0.8, 0.9, 0.7],
            'image': [0.5, 1.0, 0.3, 0.8],
            'audio': [0.3, 0.2, 1.0, 0.6],
            'text': [0.2, 0.9, 0.1, 1.0]
        }
        
        profile = type_profiles.get(content_type, [0.5] * 4)
        
        # Replicate pattern across feature vector
        for i in range(64):
            features[i] = profile[i % len(profile)]
        
        return features
    
    async def _perform_viral_prediction(self, features: torch.Tensor, 
                                      platform: str, 
                                      job_config: Dict[str, Any]) -> ViralPrediction:
        """Perform viral prediction using viral intelligence engine."""
        try:
            temporal_context = {
                'target_audience': job_config.get('target_audience', 'general'),
                'content_category': job_config.get('content_category', 'entertainment'),
                'timing_context': job_config.get('posting_time', 'peak_hours')
            }
            
            prediction = self.viral_engine.predict_viral_success(
                features,
                platform,
                temporal_context
            )
            
            self.metrics['predictions_made'] += 1
            
            return prediction
            
        except Exception as e:
            logger.error(f"Viral prediction error: {e}")
            raise
    
    async def _perform_content_optimization(self, features: torch.Tensor,
                                          strategy: ViralOptimizationStrategy,
                                          platform: str,
                                          job_config: Dict[str, Any]) -> ViralOptimizationResult:
        """Perform content optimization using viral intelligence engine."""
        try:
            optimization_result = self.viral_engine.optimize_viral_content(
                features,
                strategy,
                platform
            )
            
            self.metrics['optimizations_performed'] += 1
            
            return optimization_result
            
        except Exception as e:
            logger.error(f"Content optimization error: {e}")
            raise
    
    async def _generate_viral_intelligence_report(self, 
                                                prediction: ViralPrediction,
                                                optimization: Optional[ViralOptimizationResult],
                                                job_config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive viral intelligence report."""
        report = {
            'summary': {
                'overall_viral_score': prediction.overall_score,
                'confidence_level': prediction.confidence.value,
                'viral_probability': prediction.viral_probability,
                'predicted_reach': prediction.predicted_reach,
                'predicted_engagement': prediction.predicted_engagement
            },
            'success_factors': {
                'top_factors': prediction.success_factors.get_top_factors(5),
                'novelty_score': prediction.success_factors.novelty_score,
                'emotional_intensity': prediction.success_factors.emotional_intensity,
                'shareability': prediction.success_factors.shareability,
                'hook_strength': prediction.success_factors.hook_strength,
                'memetic_potential': prediction.success_factors.memetic_potential
            },
            'platform_analysis': prediction.platform_scores,
            'viral_moments': {
                'count': len(prediction.viral_moments),
                'moments': [
                    {
                        'start_time': moment.start_time,
                        'end_time': moment.end_time,
                        'viral_score': moment.viral_score,
                        'moment_type': moment.moment_type.value
                    }
                    for moment in prediction.viral_moments[:5]  # Top 5 moments
                ]
            },
            'risk_assessment': prediction.risk_assessment,
            'optimization_opportunities': prediction.optimization_opportunities,
            'improvement_suggestions': prediction.improvement_suggestions,
            'predicted_trajectory': prediction.predicted_trajectory
        }
        
        if optimization:
            report['optimization'] = {
                'strategy_used': optimization.optimization_strategy.value,
                'improvement_percentage': optimization.improvement_percentage,
                'before_score': optimization.original_prediction.overall_score,
                'after_score': optimization.optimized_prediction.overall_score,
                'applied_modifications': optimization.applied_modifications,
                'recommended_actions': optimization.recommended_actions,
                'ab_variants_count': len(optimization.a_b_variants),
                'confidence_interval': optimization.confidence_interval,
                'success_probability': optimization.success_probability
            }
        
        # Add metadata
        report['metadata'] = {
            'processing_timestamp': datetime.now().isoformat(),
            'platform_target': job_config.get('target_platform', 'general'),
            'content_type': job_config.get('content_type', 'video'),
            'optimization_performed': optimization is not None,
            'viral_intelligence_version': '1.15.0'
        }
        
        return report
    
    def _serialize_prediction(self, prediction: ViralPrediction) -> Dict[str, Any]:
        """Serialize viral prediction for storage/transmission."""
        return {
            'overall_score': prediction.overall_score,
            'confidence': prediction.confidence.value,
            'viral_probability': prediction.viral_probability,
            'predicted_reach': prediction.predicted_reach,
            'predicted_engagement': prediction.predicted_engagement,
            'time_to_viral': prediction.time_to_viral,
            'peak_viral_window': prediction.peak_viral_window,
            'platform_scores': prediction.platform_scores,
            'success_factors': {
                'novelty_score': prediction.success_factors.novelty_score,
                'emotional_intensity': prediction.success_factors.emotional_intensity,
                'shareability': prediction.success_factors.shareability,
                'timing_perfection': prediction.success_factors.timing_perfection,
                'hook_strength': prediction.success_factors.hook_strength,
                'memetic_potential': prediction.success_factors.memetic_potential,
                'platform_alignment': prediction.success_factors.platform_alignment,
                'trend_alignment': prediction.success_factors.trend_alignment,
                'content_quality': prediction.success_factors.content_quality,
                'engagement_prediction': prediction.success_factors.engagement_prediction
            },
            'viral_moments_count': len(prediction.viral_moments),
            'risk_assessment': prediction.risk_assessment,
            'optimization_opportunities': prediction.optimization_opportunities,
            'improvement_suggestions': prediction.improvement_suggestions
        }
    
    def _serialize_optimization(self, optimization: ViralOptimizationResult) -> Dict[str, Any]:
        """Serialize optimization result for storage/transmission."""
        return {
            'improvement_percentage': optimization.improvement_percentage,
            'optimization_strategy': optimization.optimization_strategy.value,
            'applied_modifications': optimization.applied_modifications,
            'recommended_actions': optimization.recommended_actions,
            'confidence_interval': optimization.confidence_interval,
            'success_probability': optimization.success_probability,
            'ab_variants_count': len(optimization.a_b_variants),
            'original_score': optimization.original_prediction.overall_score,
            'optimized_score': optimization.optimized_prediction.overall_score
        }
    
    async def _handle_job_failure(self, job_id: str, error_message: str) -> Dict[str, Any]:
        """Handle job failure and cleanup."""
        if job_id in self.active_jobs:
            self.active_jobs[job_id]['status'] = 'failed'
            self.active_jobs[job_id]['error'] = error_message
            
            # Store failed job for analysis
            failed_result = {
                'job_id': job_id,
                'status': 'failed',
                'error': error_message,
                'timestamp': datetime.now().isoformat()
            }
            
            self.results_cache[job_id] = failed_result
            
            # Clean up after delay
            del self.active_jobs[job_id]
        
        logger.error(f"Job {job_id} failed: {error_message}")
        
        return {
            'job_id': job_id,
            'status': 'failed',
            'error': error_message
        }
    
    def _update_metrics(self, result: Dict[str, Any]):
        """Update processing metrics."""
        if result['status'] == 'completed':
            # Update success rate
            total_jobs = self.metrics['predictions_made']
            if total_jobs > 0:
                self.metrics['success_rate'] = (total_jobs - 1) / total_jobs * self.metrics['success_rate'] + 1 / total_jobs
            
            # Update average processing time
            processing_time = result.get('processing_time', 0)
            if total_jobs > 1:
                self.metrics['average_processing_time'] = (
                    (total_jobs - 1) / total_jobs * self.metrics['average_processing_time'] + 
                    processing_time / total_jobs
                )
            else:
                self.metrics['average_processing_time'] = processing_time
    
    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a specific job."""
        if job_id in self.active_jobs:
            job = self.active_jobs[job_id]
            return {
                'job_id': job_id,
                'status': job['status'],
                'progress': job['progress'],
                'start_time': job['start_time'].isoformat(),
                'elapsed_time': (datetime.now() - job['start_time']).total_seconds()
            }
        elif job_id in self.results_cache:
            return self.results_cache[job_id]
        else:
            return {
                'job_id': job_id,
                'status': 'not_found',
                'error': 'Job not found'
            }
    
    def get_active_jobs(self) -> List[Dict[str, Any]]:
        """Get list of all active jobs."""
        return [
            {
                'job_id': job_id,
                'status': job['status'],
                'progress': job['progress'],
                'start_time': job['start_time'].isoformat()
            }
            for job_id, job in self.active_jobs.items()
        ]
    
    def get_pipeline_metrics(self) -> Dict[str, Any]:
        """Get pipeline processing metrics."""
        return {
            **self.metrics,
            'active_jobs_count': len(self.active_jobs),
            'cached_results_count': len(self.results_cache),
            'queue_length': len(self.processing_queue),
            'last_updated': datetime.now().isoformat()
        }
    
    def get_intelligence_insights(self) -> Dict[str, Any]:
        """Get viral intelligence insights from processed jobs."""
        try:
            return self.viral_engine.get_intelligence_report()
        except Exception as e:
            logger.error(f"Error getting intelligence insights: {e}")
            return {'error': str(e)}
    
    def cleanup_old_results(self, max_age_hours: int = 24):
        """Clean up old results from cache."""
        cutoff_time = datetime.now().timestamp() - (max_age_hours * 3600)
        
        to_remove = []
        for job_id, result in self.results_cache.items():
            if 'timestamp' in result:
                result_time = datetime.fromisoformat(result['timestamp']).timestamp()
                if result_time < cutoff_time:
                    to_remove.append(job_id)
        
        for job_id in to_remove:
            del self.results_cache[job_id]
        
        logger.info(f"Cleaned up {len(to_remove)} old results from cache")


# API Integration Functions
def create_viral_intelligence_api_endpoints(app, integration: ViralIntelligencePipelineIntegration):
    """Create API endpoints for viral intelligence integration."""
    
    @app.route('/api/viral-intelligence/process', methods=['POST'])
    async def process_video_viral_intelligence():
        """API endpoint for viral intelligence processing."""
        try:
            from flask import request, jsonify
            
            data = request.json
            video_path = data.get('video_path')
            job_config = data.get('config', {})
            
            if not video_path:
                return jsonify({'error': 'video_path is required'}), 400
            
            result = await integration.process_video_for_viral_intelligence(video_path, job_config)
            return jsonify(result)
            
        except Exception as e:
            logger.error(f"API error: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/viral-intelligence/status/<job_id>', methods=['GET'])
    def get_job_status(job_id):
        """API endpoint for job status."""
        try:
            from flask import jsonify
            
            status = integration.get_job_status(job_id)
            return jsonify(status)
            
        except Exception as e:
            logger.error(f"Status API error: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/viral-intelligence/metrics', methods=['GET'])
    def get_pipeline_metrics():
        """API endpoint for pipeline metrics."""
        try:
            from flask import jsonify
            
            metrics = integration.get_pipeline_metrics()
            return jsonify(metrics)
            
        except Exception as e:
            logger.error(f"Metrics API error: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/viral-intelligence/insights', methods=['GET'])
    def get_intelligence_insights():
        """API endpoint for intelligence insights."""
        try:
            from flask import jsonify
            
            insights = integration.get_intelligence_insights()
            return jsonify(insights)
            
        except Exception as e:
            logger.error(f"Insights API error: {e}")
            return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    # Example usage
    integration = ViralIntelligencePipelineIntegration()
    
    # Process a video
    job_config = {
        'target_platform': 'tiktok',
        'content_type': 'video',
        'optimize_content': True,
        'optimization_strategy': 'moderate',
        'user_id': 'test_user'
    }
    
    async def test_processing():
        result = await integration.process_video_for_viral_intelligence(
            '/path/to/test/video.mp4',
            job_config
        )
        print(json.dumps(result, indent=2))
    
    # Run test
    asyncio.run(test_processing())