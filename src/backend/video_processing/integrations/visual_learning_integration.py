"""
Visual Learning Integration
==========================

Integrates the IntelligentVisualLearningSystem with the existing video processing
pipeline, providing seamless visual analysis, optimization, and enhancement
capabilities across all video processing workflows.
"""

from typing import Dict, List, Any, Optional, Tuple, Union, Callable
import numpy as np
import cv2
import asyncio
import logging
from pathlib import Path
from datetime import datetime
import json

# Import existing video processing components
from ..core.processor import VideoProcessor
from ..ai.analyzer import VideoAnalyzer
from ..input.handler import VideoInputHandler
from ..effects_integration import EffectsProcessor
from ..optimization.manager import OptimizationManager
from ..audio.processor import AudioProcessor

# Import visual learning system
from ...agents.ai_ml.visual_learning import IntelligentVisualLearningSystem

logger = logging.getLogger(__name__)


class VisualLearningVideoIntegration:
    """Integrates Visual Learning System with video processing pipeline."""
    
    def __init__(self):
        """Initialize the visual learning integration."""
        
        # Initialize visual learning system
        self.visual_learning_system = IntelligentVisualLearningSystem()
        
        # Initialize existing video processing components
        self.video_processor = VideoProcessor()
        self.video_analyzer = VideoAnalyzer()
        self.video_input_handler = VideoInputHandler()
        self.effects_processor = EffectsProcessor()
        self.optimization_manager = OptimizationManager()
        self.audio_processor = AudioProcessor()
        
        # Integration state
        self.active_sessions = {}
        self.processing_queue = []
        self.cache_enabled = True
        
        # Performance monitoring
        self.performance_metrics = {
            'total_videos_processed': 0,
            'average_processing_time': 0.0,
            'visual_improvements_applied': 0,
            'success_rate': 0.0
        }
        
        logger.info("Visual Learning Video Integration initialized")
    
    async def process_video_with_visual_learning(self,
                                               video_path: str,
                                               platform: str = 'general',
                                               content_type: str = 'general',
                                               optimization_level: str = 'standard',
                                               output_path: Optional[str] = None,
                                               apply_optimizations: bool = True,
                                               progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
        """
        Process video through complete pipeline with visual learning integration.
        
        Args:
            video_path: Path to input video
            platform: Target platform (tiktok, instagram, youtube, general)
            content_type: Type of content (general, educational, entertainment, etc.)
            optimization_level: Level of optimization (light, standard, aggressive)
            output_path: Path for optimized video output
            apply_optimizations: Whether to apply visual optimizations
            progress_callback: Callback for progress updates
            
        Returns:
            Complete processing results with visual learning insights
        """
        
        session_id = f"vl_{datetime.now().timestamp()}"
        
        try:
            # Initialize session
            self.active_sessions[session_id] = {
                'status': 'initializing',
                'start_time': datetime.now(),
                'video_path': video_path,
                'platform': platform
            }
            
            if progress_callback:
                progress_callback(0, "Initializing video processing...")
            
            # Step 1: Input validation and preprocessing
            validation_result = await self._validate_and_preprocess(
                video_path, session_id, progress_callback
            )
            if not validation_result['success']:
                return validation_result
            
            # Step 2: Extract video metadata and frames
            extraction_result = await self._extract_video_data(
                video_path, session_id, progress_callback
            )
            if not extraction_result['success']:
                return extraction_result
            
            frames = extraction_result['frames']
            metadata = extraction_result['metadata']
            
            # Step 3: Visual learning analysis
            if progress_callback:
                progress_callback(30, "Analyzing visual characteristics...")
            
            visual_analysis = await self._perform_visual_analysis(
                frames, platform, content_type, session_id
            )
            
            # Step 4: Generate optimization recommendations
            if progress_callback:
                progress_callback(50, "Generating optimization recommendations...")
            
            optimization_recommendations = await self._generate_optimization_plan(
                visual_analysis, metadata, platform, optimization_level
            )
            
            # Step 5: Apply optimizations if requested
            optimized_video_path = None
            if apply_optimizations and optimization_recommendations['recommendations']:
                if progress_callback:
                    progress_callback(70, "Applying visual optimizations...")
                
                optimized_video_path = await self._apply_visual_optimizations(
                    video_path, optimization_recommendations, output_path, session_id
                )
            
            # Step 6: Performance prediction and insights
            if progress_callback:
                progress_callback(90, "Generating performance predictions...")
            
            performance_insights = await self._generate_performance_insights(
                visual_analysis, optimization_recommendations, platform
            )
            
            # Step 7: Compile final results
            final_result = {
                'success': True,
                'session_id': session_id,
                'processing_metadata': {
                    'video_path': video_path,
                    'optimized_video_path': optimized_video_path,
                    'platform': platform,
                    'content_type': content_type,
                    'optimization_level': optimization_level,
                    'processing_time': (datetime.now() - self.active_sessions[session_id]['start_time']).total_seconds()
                },
                'video_metadata': metadata,
                'visual_analysis': visual_analysis,
                'optimization_recommendations': optimization_recommendations,
                'performance_insights': performance_insights,
                'applied_optimizations': optimized_video_path is not None
            }
            
            # Update performance metrics
            self._update_performance_metrics(final_result)
            
            if progress_callback:
                progress_callback(100, "Processing complete!")
            
            # Clean up session
            self.active_sessions[session_id]['status'] = 'completed'
            
            return final_result
            
        except Exception as e:
            logger.error(f"Error in visual learning video processing: {e}")
            
            error_result = {
                'success': False,
                'error': str(e),
                'session_id': session_id,
                'partial_results': self.active_sessions.get(session_id, {})
            }
            
            if session_id in self.active_sessions:
                self.active_sessions[session_id]['status'] = 'error'
            
            return error_result
    
    async def _validate_and_preprocess(self, video_path: str, session_id: str, 
                                     progress_callback: Optional[Callable]) -> Dict[str, Any]:
        """Validate and preprocess video input."""
        
        try:
            # Update progress
            if progress_callback:
                progress_callback(5, "Validating video input...")
            
            # Validate video file
            validation_result = self.video_input_handler.validate_video(video_path)
            if not validation_result['is_valid']:
                return {
                    'success': False,
                    'error': f"Video validation failed: {validation_result['error']}",
                    'validation_details': validation_result
                }
            
            # Extract basic metadata
            metadata = self.video_input_handler.extract_metadata(video_path)
            
            # Update session
            self.active_sessions[session_id].update({
                'status': 'validated',
                'metadata': metadata,
                'validation_result': validation_result
            })
            
            return {
                'success': True,
                'metadata': metadata,
                'validation_result': validation_result
            }
            
        except Exception as e:
            logger.error(f"Error in video validation: {e}")
            return {
                'success': False,
                'error': f"Validation error: {str(e)}"
            }
    
    async def _extract_video_data(self, video_path: str, session_id: str,
                                progress_callback: Optional[Callable]) -> Dict[str, Any]:
        """Extract frames and detailed metadata from video."""
        
        try:
            if progress_callback:
                progress_callback(15, "Extracting video frames...")
            
            # Extract frames for analysis
            frames = self.video_processor.extract_frames(
                video_path, 
                max_frames=30,  # Limit for performance
                frame_interval=1.0  # 1 frame per second
            )
            
            if not frames:
                return {
                    'success': False,
                    'error': "No frames could be extracted from video"
                }
            
            # Get detailed metadata
            metadata = self.video_analyzer.analyze_video_properties(video_path)
            
            # Update session
            self.active_sessions[session_id].update({
                'status': 'frames_extracted',
                'frame_count': len(frames),
                'detailed_metadata': metadata
            })
            
            return {
                'success': True,
                'frames': frames,
                'metadata': metadata,
                'frame_count': len(frames)
            }
            
        except Exception as e:
            logger.error(f"Error extracting video data: {e}")
            return {
                'success': False,
                'error': f"Frame extraction error: {str(e)}"
            }
    
    async def _perform_visual_analysis(self, frames: List[np.ndarray], 
                                     platform: str, content_type: str,
                                     session_id: str) -> Dict[str, Any]:
        """Perform comprehensive visual learning analysis."""
        
        try:
            # Run visual learning analysis
            analysis_result = await self.visual_learning_system.analyze_and_optimize_video(
                frames=frames,
                platform=platform,
                content_type=content_type,
                analysis_mode='comprehensive'
            )
            
            # Update session
            self.active_sessions[session_id].update({
                'status': 'visual_analysis_complete',
                'analysis_summary': analysis_result.get('analysis_summary', {})
            })
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"Error in visual analysis: {e}")
            return {
                'error': f"Visual analysis error: {str(e)}",
                'analysis_summary': {},
                'optimization_recommendations': []
            }
    
    async def _generate_optimization_plan(self, visual_analysis: Dict[str, Any],
                                        metadata: Dict[str, Any], platform: str,
                                        optimization_level: str) -> Dict[str, Any]:
        """Generate comprehensive optimization plan."""
        
        try:
            recommendations = visual_analysis.get('optimization_recommendations', [])
            
            # Filter recommendations based on optimization level
            filtered_recommendations = self._filter_recommendations_by_level(
                recommendations, optimization_level
            )
            
            # Add platform-specific optimizations
            platform_optimizations = self._generate_platform_optimizations(
                visual_analysis, metadata, platform
            )
            
            # Combine all recommendations
            final_recommendations = filtered_recommendations + platform_optimizations
            
            # Sort by priority and expected impact
            final_recommendations.sort(
                key=lambda x: (x.get('priority_score', 0.5), x.get('expected_improvement', 0.0)),
                reverse=True
            )
            
            return {
                'recommendations': final_recommendations,
                'optimization_level': optimization_level,
                'platform': platform,
                'total_recommendations': len(final_recommendations),
                'high_priority_count': len([r for r in final_recommendations if r.get('priority') == 'high']),
                'expected_overall_improvement': sum(r.get('expected_improvement', 0.0) for r in final_recommendations[:5])
            }
            
        except Exception as e:
            logger.error(f"Error generating optimization plan: {e}")
            return {
                'recommendations': [],
                'error': f"Optimization planning error: {str(e)}"
            }
    
    async def _apply_visual_optimizations(self, video_path: str,
                                        optimization_plan: Dict[str, Any],
                                        output_path: Optional[str],
                                        session_id: str) -> Optional[str]:
        """Apply visual optimizations to the video."""
        
        try:
            recommendations = optimization_plan.get('recommendations', [])
            if not recommendations:
                return None
            
            # Generate output path if not provided
            if not output_path:
                input_path = Path(video_path)
                output_path = str(input_path.parent / f"{input_path.stem}_optimized{input_path.suffix}")
            
            # Apply optimizations through effects processor
            optimization_effects = self._convert_recommendations_to_effects(recommendations)
            
            # Process video with optimizations
            result = await self.effects_processor.process_video_with_effects(
                input_path=video_path,
                output_path=output_path,
                effects=optimization_effects,
                optimization_settings={
                    'quality': 'high',
                    'performance_mode': 'balanced'
                }
            )
            
            if result.get('success'):
                # Update session
                self.active_sessions[session_id].update({
                    'status': 'optimizations_applied',
                    'output_path': output_path,
                    'applied_effects': len(optimization_effects)
                })
                
                self.performance_metrics['visual_improvements_applied'] += len(optimization_effects)
                
                return output_path
            else:
                logger.error(f"Failed to apply optimizations: {result.get('error')}")
                return None
                
        except Exception as e:
            logger.error(f"Error applying visual optimizations: {e}")
            return None
    
    async def _generate_performance_insights(self, visual_analysis: Dict[str, Any],
                                           optimization_plan: Dict[str, Any],
                                           platform: str) -> Dict[str, Any]:
        """Generate performance predictions and insights."""
        
        try:
            # Extract performance data from visual analysis
            performance_data = visual_analysis.get('performance_prediction', {})
            
            # Calculate improvement potential
            recommendations = optimization_plan.get('recommendations', [])
            potential_improvement = sum(r.get('expected_improvement', 0.0) for r in recommendations[:3])
            
            # Generate platform-specific insights
            platform_insights = self._generate_platform_insights(visual_analysis, platform)
            
            # Compile insights
            insights = {
                'current_performance_score': performance_data.get('overall_score', 0.0),
                'potential_improvement': min(potential_improvement, 0.3),  # Cap at 30% improvement
                'platform_compatibility': performance_data.get('platform_scores', {}).get(platform, 0.0),
                'key_strengths': self._identify_key_strengths(visual_analysis),
                'improvement_areas': self._identify_improvement_areas(recommendations),
                'platform_insights': platform_insights,
                'engagement_prediction': performance_data.get('engagement_metrics', {}),
                'confidence_score': performance_data.get('confidence', 0.0)
            }
            
            return insights
            
        except Exception as e:
            logger.error(f"Error generating performance insights: {e}")
            return {
                'error': f"Performance insights error: {str(e)}",
                'current_performance_score': 0.0,
                'potential_improvement': 0.0
            }
    
    def _filter_recommendations_by_level(self, recommendations: List[Dict[str, Any]],
                                       optimization_level: str) -> List[Dict[str, Any]]:
        """Filter recommendations based on optimization level."""
        
        level_filters = {
            'light': lambda r: r.get('priority') == 'high' and r.get('processing_complexity', 'low') == 'low',
            'standard': lambda r: r.get('priority') in ['high', 'medium'],
            'aggressive': lambda r: True  # Apply all recommendations
        }
        
        filter_func = level_filters.get(optimization_level, level_filters['standard'])
        return [r for r in recommendations if filter_func(r)]
    
    def _generate_platform_optimizations(self, visual_analysis: Dict[str, Any],
                                       metadata: Dict[str, Any], platform: str) -> List[Dict[str, Any]]:
        """Generate platform-specific optimization recommendations."""
        
        platform_optimizations = []
        
        # Get video dimensions
        width = metadata.get('width', 1920)
        height = metadata.get('height', 1080)
        aspect_ratio = width / height if height > 0 else 16/9
        
        # Platform-specific recommendations
        if platform == 'tiktok':
            if aspect_ratio < 0.5 or aspect_ratio > 0.6:  # Not 9:16
                platform_optimizations.append({
                    'type': 'aspect_ratio_adjustment',
                    'description': 'Adjust to 9:16 aspect ratio for TikTok optimization',
                    'priority': 'high',
                    'expected_improvement': 0.15,
                    'processing_complexity': 'medium',
                    'parameters': {'target_aspect_ratio': 9/16}
                })
        
        elif platform == 'instagram':
            if aspect_ratio < 0.75 or aspect_ratio > 1.35:  # Not square or 4:5
                platform_optimizations.append({
                    'type': 'aspect_ratio_adjustment', 
                    'description': 'Optimize aspect ratio for Instagram (1:1 or 4:5)',
                    'priority': 'medium',
                    'expected_improvement': 0.10,
                    'processing_complexity': 'medium',
                    'parameters': {'target_aspect_ratio': 1.0}
                })
        
        elif platform == 'youtube':
            if abs(aspect_ratio - 16/9) > 0.1:  # Not 16:9
                platform_optimizations.append({
                    'type': 'aspect_ratio_adjustment',
                    'description': 'Optimize for YouTube 16:9 aspect ratio',
                    'priority': 'medium',
                    'expected_improvement': 0.08,
                    'processing_complexity': 'low',
                    'parameters': {'target_aspect_ratio': 16/9}
                })
        
        return platform_optimizations
    
    def _convert_recommendations_to_effects(self, recommendations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert visual learning recommendations to effects processor format."""
        
        effects = []
        
        for rec in recommendations:
            effect_type = rec.get('type', 'unknown')
            
            if effect_type == 'color_adjustment':
                effects.append({
                    'type': 'color_correction',
                    'parameters': rec.get('parameters', {}),
                    'strength': rec.get('strength', 0.5)
                })
            
            elif effect_type == 'brightness_adjustment':
                effects.append({
                    'type': 'brightness',
                    'parameters': {'adjustment': rec.get('parameters', {}).get('adjustment', 0.0)},
                    'strength': rec.get('strength', 0.5)
                })
            
            elif effect_type == 'contrast_enhancement':
                effects.append({
                    'type': 'contrast',
                    'parameters': {'factor': rec.get('parameters', {}).get('factor', 1.0)},
                    'strength': rec.get('strength', 0.5)
                })
            
            elif effect_type == 'saturation_boost':
                effects.append({
                    'type': 'saturation',
                    'parameters': {'factor': rec.get('parameters', {}).get('factor', 1.0)},
                    'strength': rec.get('strength', 0.5)
                })
            
            elif effect_type == 'aspect_ratio_adjustment':
                effects.append({
                    'type': 'resize',
                    'parameters': {'aspect_ratio': rec.get('parameters', {}).get('target_aspect_ratio', 16/9)},
                    'strength': 1.0
                })
        
        return effects
    
    def _generate_platform_insights(self, visual_analysis: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Generate platform-specific performance insights."""
        
        analysis_summary = visual_analysis.get('analysis_summary', {})
        
        platform_tips = {
            'tiktok': [
                "Use bright, vibrant colors for better engagement",
                "Maintain high energy and movement throughout",
                "Center important content for mobile viewing",
                "Use trending effects and filters"
            ],
            'instagram': [
                "Focus on aesthetic appeal and visual consistency",
                "Use soft, warm lighting for better reception",
                "Maintain brand color palette",
                "High-quality, crisp visuals are essential"
            ],
            'youtube': [
                "Professional color grading enhances perceived quality",
                "Good lighting equals professional appearance",
                "Consistent branding improves recognition",
                "Eye-catching thumbnails boost click-through rates"
            ]
        }
        
        return {
            'platform': platform,
            'compatibility_score': analysis_summary.get('platform_compatibility', 0.0),
            'optimization_tips': platform_tips.get(platform, platform_tips['youtube']),
            'trend_alignment': analysis_summary.get('trend_alignment', 0.0),
            'style_match': analysis_summary.get('style_alignment', 0.0)
        }
    
    def _identify_key_strengths(self, visual_analysis: Dict[str, Any]) -> List[str]:
        """Identify key visual strengths from analysis."""
        
        strengths = []
        analysis_summary = visual_analysis.get('analysis_summary', {})
        
        if analysis_summary.get('color_harmony_score', 0.0) > 0.7:
            strengths.append("Excellent color harmony and palette")
        
        if analysis_summary.get('composition_score', 0.0) > 0.7:
            strengths.append("Strong visual composition")
        
        if analysis_summary.get('lighting_quality', 0.0) > 0.7:
            strengths.append("Good lighting quality")
        
        if analysis_summary.get('visual_clarity', 0.0) > 0.7:
            strengths.append("High visual clarity and sharpness")
        
        return strengths if strengths else ["Content has potential for optimization"]
    
    def _identify_improvement_areas(self, recommendations: List[Dict[str, Any]]) -> List[str]:
        """Identify key improvement areas from recommendations."""
        
        areas = []
        
        for rec in recommendations[:3]:  # Top 3 recommendations
            rec_type = rec.get('type', '')
            
            if 'color' in rec_type:
                areas.append("Color optimization")
            elif 'brightness' in rec_type:
                areas.append("Lighting enhancement")
            elif 'contrast' in rec_type:
                areas.append("Contrast improvement")
            elif 'composition' in rec_type:
                areas.append("Composition refinement")
            else:
                areas.append("Visual quality enhancement")
        
        return list(set(areas))  # Remove duplicates
    
    def _update_performance_metrics(self, result: Dict[str, Any]):
        """Update performance tracking metrics."""
        
        self.performance_metrics['total_videos_processed'] += 1
        
        # Update average processing time
        processing_time = result['processing_metadata']['processing_time']
        total_videos = self.performance_metrics['total_videos_processed']
        current_avg = self.performance_metrics['average_processing_time']
        
        self.performance_metrics['average_processing_time'] = (
            (current_avg * (total_videos - 1) + processing_time) / total_videos
        )
        
        # Update success rate
        if result['success']:
            success_count = self.performance_metrics.get('successful_processes', 0) + 1
            self.performance_metrics['successful_processes'] = success_count
            self.performance_metrics['success_rate'] = success_count / total_videos
    
    def get_integration_status(self) -> Dict[str, Any]:
        """Get current integration status and metrics."""
        
        return {
            'active_sessions': len(self.active_sessions),
            'performance_metrics': self.performance_metrics.copy(),
            'components_status': {
                'visual_learning_system': bool(self.visual_learning_system),
                'video_processor': bool(self.video_processor),
                'video_analyzer': bool(self.video_analyzer),
                'effects_processor': bool(self.effects_processor),
                'optimization_manager': bool(self.optimization_manager)
            },
            'cache_enabled': self.cache_enabled,
            'queue_size': len(self.processing_queue)
        }
    
    async def batch_process_videos(self, video_paths: List[str],
                                 platform: str = 'general',
                                 optimization_level: str = 'standard',
                                 progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
        """Process multiple videos with visual learning integration."""
        
        batch_results = {
            'total_videos': len(video_paths),
            'processed_videos': 0,
            'successful_processes': 0,
            'failed_processes': 0,
            'results': [],
            'batch_summary': {}
        }
        
        for i, video_path in enumerate(video_paths):
            try:
                if progress_callback:
                    overall_progress = int((i / len(video_paths)) * 100)
                    progress_callback(overall_progress, f"Processing video {i+1}/{len(video_paths)}")
                
                # Process individual video
                result = await self.process_video_with_visual_learning(
                    video_path=video_path,
                    platform=platform,
                    optimization_level=optimization_level,
                    apply_optimizations=True
                )
                
                batch_results['results'].append(result)
                batch_results['processed_videos'] += 1
                
                if result['success']:
                    batch_results['successful_processes'] += 1
                else:
                    batch_results['failed_processes'] += 1
                    
            except Exception as e:
                logger.error(f"Error processing video {video_path}: {e}")
                batch_results['results'].append({
                    'success': False,
                    'video_path': video_path,
                    'error': str(e)
                })
                batch_results['failed_processes'] += 1
        
        # Generate batch summary
        if batch_results['successful_processes'] > 0:
            successful_results = [r for r in batch_results['results'] if r.get('success')]
            
            batch_results['batch_summary'] = {
                'average_processing_time': np.mean([
                    r['processing_metadata']['processing_time'] 
                    for r in successful_results
                ]),
                'average_quality_improvement': np.mean([
                    r['performance_insights']['potential_improvement']
                    for r in successful_results
                ]),
                'success_rate': batch_results['successful_processes'] / batch_results['total_videos']
            }
        
        return batch_results


# Convenience function for easy integration
async def process_video_with_visual_learning(video_path: str, **kwargs) -> Dict[str, Any]:
    """Convenience function for processing a single video with visual learning."""
    integration = VisualLearningVideoIntegration()
    return await integration.process_video_with_visual_learning(video_path, **kwargs)