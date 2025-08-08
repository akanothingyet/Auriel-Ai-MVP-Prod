"""
Quality Prediction Integration
=============================

Integration of quality prediction system with video processing pipeline.
"""

import logging
import json
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path
import numpy as np

from agents.ai_ml.quality_prediction.quality_prediction_engine import QualityPredictionEngine
from agents.ai_ml.quality_prediction.security.secure_quality_predictor import SecureQualityPredictor
from core.gpu.manager import GPUManager

logger = logging.getLogger(__name__)


class QualityPredictionIntegration:
    """Integration layer for quality prediction in video processing pipeline."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize quality prediction integration.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.gpu_manager = GPUManager()
        
        # Initialize quality prediction components
        self.quality_engine = None
        self.secure_predictor = None
        
        # Processing state
        self.processing_jobs = {}
        self.prediction_cache = {}
        
        # Initialize components
        self._initialize_components()
        
    def _initialize_components(self):
        """Initialize quality prediction components."""
        try:
            # Quality prediction engine configuration
            quality_config = {
                'success_predictor': {
                    'input_dim': 512,
                    'hidden_dims': [512, 256, 128],
                    'learning_rate': 1e-4,
                    'weight_decay': 1e-5
                },
                'platform_predictor': {
                    'input_dim': 512,
                    'platform_embedding_dim': 64,
                    'hidden_dims': [512, 256, 128],
                    'learning_rate': 1e-4
                },
                'confidence_level': 0.95,
                'min_samples': 10,
                'min_impact_threshold': 0.1,
                'cache_max_size': 1000
            }
            
            # Override with provided config
            if 'quality_prediction' in self.config:
                quality_config.update(self.config['quality_prediction'])
                
            # Initialize quality engine
            self.quality_engine = QualityPredictionEngine(quality_config, self.gpu_manager)
            
            # Initialize secure wrapper
            self.secure_predictor = SecureQualityPredictor(
                self.quality_engine,
                max_requests_per_minute=self.config.get('max_requests_per_minute', 120),
                max_requests_per_hour=self.config.get('max_requests_per_hour', 2000),
                enable_adversarial_detection=self.config.get('enable_adversarial_detection', True)
            )
            
            logger.info("Quality prediction integration initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize quality prediction integration: {e}")
            raise
            
    def process_video_quality(self, 
                            video_path: str,
                            video_features: Dict[str, Any],
                            platform: str = 'general',
                            client_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Process video quality prediction.
        
        Args:
            video_path: Path to video file
            video_features: Extracted video features
            platform: Target platform
            client_id: Client identifier
            
        Returns:
            Quality prediction results
        """
        try:
            # Generate job ID
            job_id = f"quality_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(video_path) % 10000}"
            
            # Store processing job
            self.processing_jobs[job_id] = {
                'video_path': video_path,
                'platform': platform,
                'client_id': client_id,
                'status': 'processing',
                'start_time': datetime.now(),
                'stage': 'feature_extraction'
            }
            
            # Extract quality-relevant features
            quality_features = self._extract_quality_features(video_features, video_path)
            
            # Update job status
            self.processing_jobs[job_id]['stage'] = 'quality_prediction'
            
            # Perform secure quality prediction
            prediction_result = self.secure_predictor.secure_predict_quality(
                video_features=quality_features,
                platform=platform,
                client_id=client_id,
                include_suggestions=True,
                include_confidence=True
            )
            
            # Update job status
            self.processing_jobs[job_id]['stage'] = 'post_processing'
            
            # Post-process results
            processed_result = self._post_process_results(prediction_result, video_path, platform)
            
            # Update job status
            self.processing_jobs[job_id]['status'] = 'completed'
            self.processing_jobs[job_id]['end_time'] = datetime.now()
            self.processing_jobs[job_id]['result'] = processed_result
            
            return {
                'job_id': job_id,
                'status': 'success',
                'result': processed_result,
                'processing_time': (datetime.now() - self.processing_jobs[job_id]['start_time']).total_seconds()
            }
            
        except Exception as e:
            logger.error(f"Error in video quality processing: {e}")
            
            # Update job status
            if job_id in self.processing_jobs:
                self.processing_jobs[job_id]['status'] = 'failed'
                self.processing_jobs[job_id]['error'] = str(e)
                self.processing_jobs[job_id]['end_time'] = datetime.now()
            
            return {
                'job_id': job_id if 'job_id' in locals() else 'unknown',
                'status': 'error',
                'error': str(e)
            }
            
    def _extract_quality_features(self, video_features: Dict[str, Any], video_path: str) -> Dict[str, Any]:
        """Extract quality-relevant features from video analysis."""
        try:
            quality_features = {}
            
            # Content quality features
            quality_features['hook_strength'] = video_features.get('hook_analysis', {}).get('strength', 0.5)
            quality_features['story_coherence'] = video_features.get('narrative_analysis', {}).get('coherence', 0.5)
            quality_features['emotional_peaks'] = video_features.get('emotion_analysis', {}).get('peak_intensity', 0.5)
            quality_features['engagement_triggers'] = video_features.get('engagement_analysis', {}).get('trigger_count', 0) / 10.0
            
            # Visual quality features
            visual_analysis = video_features.get('visual_analysis', {})
            quality_features['visual_quality'] = visual_analysis.get('overall_quality', 0.5)
            quality_features['color_harmony'] = visual_analysis.get('color_harmony', 0.5)
            quality_features['composition_score'] = visual_analysis.get('composition_score', 0.5)
            quality_features['lighting_quality'] = visual_analysis.get('lighting_quality', 0.5)
            
            # Audio quality features
            audio_analysis = video_features.get('audio_analysis', {})
            quality_features['audio_quality'] = audio_analysis.get('overall_quality', 0.5)
            quality_features['clarity_score'] = audio_analysis.get('clarity_score', 0.5)
            quality_features['volume_consistency'] = audio_analysis.get('volume_consistency', 0.5)
            quality_features['noise_level'] = 1.0 - audio_analysis.get('noise_level', 0.5)
            
            # Technical quality features
            technical_analysis = video_features.get('technical_analysis', {})
            quality_features['resolution_score'] = technical_analysis.get('resolution_score', 0.5)
            quality_features['frame_rate_consistency'] = technical_analysis.get('frame_rate_consistency', 0.5)
            quality_features['compression_quality'] = technical_analysis.get('compression_quality', 0.5)
            quality_features['stability_score'] = technical_analysis.get('stability_score', 0.5)
            
            # Structural features
            structure_analysis = video_features.get('structure_analysis', {})
            quality_features['pacing_score'] = structure_analysis.get('pacing_score', 0.5)
            quality_features['transition_quality'] = structure_analysis.get('transition_quality', 0.5)
            quality_features['rhythm_consistency'] = structure_analysis.get('rhythm_consistency', 0.5)
            
            # Metadata features
            metadata = video_features.get('metadata', {})
            quality_features['duration'] = metadata.get('duration', 60)
            quality_features['aspect_ratio'] = metadata.get('aspect_ratio', '16:9')
            quality_features['file_size'] = metadata.get('file_size', 1024 * 1024)
            
            # Viral potential features
            viral_analysis = video_features.get('viral_analysis', {})
            quality_features['surprise_elements'] = viral_analysis.get('surprise_elements', 0.5)
            quality_features['shareability_score'] = viral_analysis.get('shareability_score', 0.5)
            quality_features['memetic_potential'] = viral_analysis.get('memetic_potential', 0.5)
            
            # Trending features
            trending_analysis = video_features.get('trending_analysis', {})
            quality_features['trending_elements'] = trending_analysis.get('trending_elements', 0.5)
            quality_features['hashtag_relevance'] = trending_analysis.get('hashtag_relevance', 0.5)
            quality_features['topic_relevance'] = trending_analysis.get('topic_relevance', 0.5)
            
            # Platform-specific features
            platform_analysis = video_features.get('platform_analysis', {})
            for platform in ['tiktok', 'youtube', 'instagram', 'twitter']:
                platform_data = platform_analysis.get(platform, {})
                quality_features[f'{platform}_optimization'] = platform_data.get('optimization_score', 0.5)
                quality_features[f'{platform}_compliance'] = platform_data.get('compliance_score', 0.5)
                
            # Engagement prediction features
            engagement_analysis = video_features.get('engagement_analysis', {})
            quality_features['predicted_engagement'] = engagement_analysis.get('predicted_engagement', 0.5)
            quality_features['retention_curve'] = engagement_analysis.get('retention_curve', 0.5)
            quality_features['click_through_rate'] = engagement_analysis.get('click_through_rate', 0.5)
            
            # Face and emotion features
            face_analysis = video_features.get('face_analysis', {})
            quality_features['face_count'] = min(face_analysis.get('face_count', 0), 10) / 10.0
            quality_features['expression_variety'] = face_analysis.get('expression_variety', 0.5)
            quality_features['attention_capture'] = face_analysis.get('attention_capture', 0.5)
            
            # Transcription features
            transcription_analysis = video_features.get('transcription_analysis', {})
            quality_features['speech_clarity'] = transcription_analysis.get('speech_clarity', 0.5)
            quality_features['keyword_density'] = transcription_analysis.get('keyword_density', 0.5)
            quality_features['sentiment_score'] = transcription_analysis.get('sentiment_score', 0.5)
            
            # Normalize all features to [0, 1] range
            for key, value in quality_features.items():
                if isinstance(value, (int, float)) and key not in ['duration', 'file_size']:
                    quality_features[key] = max(0.0, min(1.0, float(value)))
                    
            return quality_features
            
        except Exception as e:
            logger.error(f"Error extracting quality features: {e}")
            return self._get_default_features()
            
    def _get_default_features(self) -> Dict[str, Any]:
        """Get default feature values."""
        return {
            'hook_strength': 0.5,
            'visual_quality': 0.5,
            'audio_quality': 0.5,
            'engagement_triggers': 0.5,
            'story_coherence': 0.5,
            'emotional_peaks': 0.5,
            'duration': 60,
            'aspect_ratio': '16:9',
            'content_quality': 0.5,
            'technical_quality': 0.5,
            'trending_elements': 0.5,
            'shareability_score': 0.5,
            'platform_optimization': 0.5
        }
        
    def _post_process_results(self, 
                            prediction_result: Dict[str, Any],
                            video_path: str,
                            platform: str) -> Dict[str, Any]:
        """Post-process quality prediction results."""
        try:
            # Extract key metrics
            overall_assessment = prediction_result.get('overall_assessment', {})
            quality_breakdown = prediction_result.get('quality_breakdown', {})
            improvement_suggestions = prediction_result.get('improvement_suggestions', [])
            
            # Create processed result
            processed_result = {
                'video_path': video_path,
                'platform': platform,
                'timestamp': datetime.now().isoformat(),
                'quality_score': overall_assessment.get('overall_score', 0.5),
                'quality_level': overall_assessment.get('quality_level', 'unknown'),
                'success_probability': overall_assessment.get('success_probability', 0.5),
                'recommendation': overall_assessment.get('recommendation', 'Review video quality'),
                'detailed_scores': quality_breakdown,
                'improvement_count': len(improvement_suggestions),
                'top_suggestions': []
            }
            
            # Extract top suggestions
            if improvement_suggestions:
                processed_result['top_suggestions'] = [
                    {
                        'title': suggestion.title,
                        'category': suggestion.category.value,
                        'priority': suggestion.priority.value,
                        'impact': suggestion.expected_impact,
                        'time_to_implement': suggestion.time_to_implement
                    }
                    for suggestion in improvement_suggestions[:5]  # Top 5 suggestions
                ]
                
            # Add confidence information
            confidence_analysis = prediction_result.get('confidence_analysis', {})
            processed_result['confidence'] = {
                'level': confidence_analysis.get('reliability', 'unknown'),
                'margin_of_error': confidence_analysis.get('margin_of_error', 0.1),
                'uncertainty': confidence_analysis.get('uncertainty', 0.5)
            }
            
            # Add platform-specific information
            platform_prediction = prediction_result.get('platform_prediction', {})
            processed_result['platform_analysis'] = {
                'optimization_score': platform_prediction.get('optimization_score', 0.5),
                'compliance_issues': len(platform_prediction.get('compliance', {}).get('issues', [])),
                'recommendations': len(platform_prediction.get('recommendations', []))
            }
            
            # Add processing metadata
            processed_result['processing_info'] = {
                'model_version': prediction_result.get('success_prediction', {}).get('model_version', 'unknown'),
                'processing_time': prediction_result.get('security', {}).get('processing_time', 0),
                'from_cache': prediction_result.get('from_cache', False)
            }
            
            return processed_result
            
        except Exception as e:
            logger.error(f"Error post-processing results: {e}")
            return {
                'video_path': video_path,
                'platform': platform,
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'quality_score': 0.5,
                'quality_level': 'unknown'
            }
            
    def batch_process_quality(self, 
                            video_batch: List[Dict[str, Any]],
                            platform: str = 'general',
                            client_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Process batch quality predictions.
        
        Args:
            video_batch: List of video data with paths and features
            platform: Target platform
            client_id: Client identifier
            
        Returns:
            List of quality prediction results
        """
        try:
            results = []
            
            for video_data in video_batch:
                video_path = video_data.get('video_path', '')
                video_features = video_data.get('video_features', {})
                
                # Process individual video
                result = self.process_video_quality(
                    video_path=video_path,
                    video_features=video_features,
                    platform=platform,
                    client_id=client_id
                )
                
                results.append(result)
                
            return results
            
        except Exception as e:
            logger.error(f"Error in batch quality processing: {e}")
            return [{'status': 'error', 'error': str(e)}]
            
    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get processing job status."""
        try:
            if job_id in self.processing_jobs:
                job = self.processing_jobs[job_id]
                return {
                    'job_id': job_id,
                    'status': job['status'],
                    'stage': job.get('stage', 'unknown'),
                    'start_time': job['start_time'].isoformat(),
                    'end_time': job['end_time'].isoformat() if 'end_time' in job else None,
                    'error': job.get('error'),
                    'result_available': 'result' in job
                }
            else:
                return {
                    'job_id': job_id,
                    'status': 'not_found',
                    'error': 'Job not found'
                }
                
        except Exception as e:
            logger.error(f"Error getting job status: {e}")
            return {
                'job_id': job_id,
                'status': 'error',
                'error': str(e)
            }
            
    def get_job_result(self, job_id: str) -> Dict[str, Any]:
        """Get processing job result."""
        try:
            if job_id in self.processing_jobs:
                job = self.processing_jobs[job_id]
                if job['status'] == 'completed' and 'result' in job:
                    return {
                        'job_id': job_id,
                        'status': 'success',
                        'result': job['result']
                    }
                elif job['status'] == 'failed':
                    return {
                        'job_id': job_id,
                        'status': 'failed',
                        'error': job.get('error', 'Processing failed')
                    }
                else:
                    return {
                        'job_id': job_id,
                        'status': 'processing',
                        'message': 'Job still processing'
                    }
            else:
                return {
                    'job_id': job_id,
                    'status': 'not_found',
                    'error': 'Job not found'
                }
                
        except Exception as e:
            logger.error(f"Error getting job result: {e}")
            return {
                'job_id': job_id,
                'status': 'error',
                'error': str(e)
            }
            
    def cleanup_jobs(self, max_age_hours: int = 24):
        """Clean up old processing jobs."""
        try:
            current_time = datetime.now()
            jobs_to_remove = []
            
            for job_id, job in self.processing_jobs.items():
                job_age = current_time - job['start_time']
                if job_age.total_seconds() > max_age_hours * 3600:
                    jobs_to_remove.append(job_id)
                    
            for job_id in jobs_to_remove:
                del self.processing_jobs[job_id]
                
            logger.info(f"Cleaned up {len(jobs_to_remove)} old processing jobs")
            
        except Exception as e:
            logger.error(f"Error cleaning up jobs: {e}")
            
    def get_system_stats(self) -> Dict[str, Any]:
        """Get system statistics."""
        try:
            stats = {
                'total_jobs': len(self.processing_jobs),
                'active_jobs': len([j for j in self.processing_jobs.values() if j['status'] == 'processing']),
                'completed_jobs': len([j for j in self.processing_jobs.values() if j['status'] == 'completed']),
                'failed_jobs': len([j for j in self.processing_jobs.values() if j['status'] == 'failed']),
                'cache_size': len(self.prediction_cache),
                'gpu_available': self.gpu_manager.is_available(),
                'quality_engine_initialized': self.quality_engine is not None,
                'secure_predictor_initialized': self.secure_predictor is not None
            }
            
            # Add quality engine stats
            if self.quality_engine:
                performance_metrics = self.quality_engine.get_performance_metrics()
                stats['engine_metrics'] = performance_metrics['engine_metrics']
                
            # Add security stats
            if self.secure_predictor:
                security_metrics = self.secure_predictor.get_security_metrics()
                stats['security_metrics'] = security_metrics['security_metrics']
                
            return stats
            
        except Exception as e:
            logger.error(f"Error getting system stats: {e}")
            return {'error': str(e)}
            
    def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        try:
            health = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'components': {
                    'quality_engine': 'unknown',
                    'secure_predictor': 'unknown',
                    'gpu_manager': 'unknown'
                },
                'issues': []
            }
            
            # Check quality engine
            if self.quality_engine:
                try:
                    engine_health = self.quality_engine.get_system_health()
                    health['components']['quality_engine'] = engine_health['status']
                    if engine_health['status'] != 'healthy':
                        health['issues'].append('Quality engine degraded')
                except Exception as e:
                    health['components']['quality_engine'] = 'error'
                    health['issues'].append(f'Quality engine error: {str(e)}')
                    
            # Check secure predictor
            if self.secure_predictor:
                try:
                    predictor_health = self.secure_predictor.get_health_status()
                    health['components']['secure_predictor'] = predictor_health['status']
                    if predictor_health['status'] != 'healthy':
                        health['issues'].append('Secure predictor degraded')
                except Exception as e:
                    health['components']['secure_predictor'] = 'error'
                    health['issues'].append(f'Secure predictor error: {str(e)}')
                    
            # Check GPU manager
            try:
                gpu_available = self.gpu_manager.is_available()
                health['components']['gpu_manager'] = 'healthy' if gpu_available else 'no_gpu'
                if not gpu_available:
                    health['issues'].append('GPU not available (using CPU)')
            except Exception as e:
                health['components']['gpu_manager'] = 'error'
                health['issues'].append(f'GPU manager error: {str(e)}')
                
            # Overall health assessment
            if health['issues']:
                health['status'] = 'degraded'
                
            return health
            
        except Exception as e:
            logger.error(f"Error in health check: {e}")
            return {
                'status': 'error',
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }