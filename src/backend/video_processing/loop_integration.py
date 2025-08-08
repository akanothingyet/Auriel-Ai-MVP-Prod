"""
Loop Detection Integration with Video Processing Pipeline

Seamless integration of loop optimization with the existing video processing system.
Provides hooks for automatic loop detection and optimization during video processing.

Author: Claude #2 - Phase 4 High-Value Features
Date: 2025-07-22
"""

import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import logging
import json
import numpy as np

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

try:
    from agents.ai_ml.loop_optimization.loop_detection_engine import LoopDetectionEngine, LoopOptimizationAPI
except ImportError as e:
    logging.warning(f"Could not import loop detection engine: {e}")
    LoopDetectionEngine = None
    LoopOptimizationAPI = None

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LoopOptimizationIntegration:
    """
    Integration layer for loop optimization within video processing pipeline
    
    Provides:
    - Automatic loop detection during video processing
    - Platform-specific loop optimization
    - Integration with existing video processing workflows
    - Performance monitoring and caching
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize loop optimization integration
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or self._get_default_config()
        
        # Initialize engines if available
        if LoopDetectionEngine and LoopOptimizationAPI:
            self.loop_engine = LoopDetectionEngine(
                sample_rate=self.config.get('sample_rate', 22050),
                min_loop_duration=self.config.get('min_loop_duration', 3.0),
                max_loop_duration=self.config.get('max_loop_duration', 30.0)
            )
            self.loop_api = LoopOptimizationAPI()
            self.available = True
        else:
            self.loop_engine = None
            self.loop_api = None
            self.available = False
            logger.warning("Loop optimization engines not available")
        
        # Performance tracking
        self.processing_stats = {
            'total_processed': 0,
            'loops_detected': 0,
            'average_processing_time': 0.0,
            'cache_hits': 0
        }
        
        # Simple cache for processed files
        self.loop_cache = {}
        
        logger.info(f"Loop optimization integration initialized (available: {self.available})")
        
    def _get_default_config(self) -> Dict:
        """Get default configuration"""
        return {
            'sample_rate': 22050,
            'min_loop_duration': 3.0,
            'max_loop_duration': 30.0,
            'auto_optimize': True,
            'cache_enabled': True,
            'platforms': ['tiktok', 'youtube_shorts', 'instagram_reels'],
            'quality_threshold': 0.6
        }
    
    def process_video_for_loops(self, 
                              video_path: str,
                              audio_path: Optional[str] = None,
                              target_platforms: Optional[List[str]] = None,
                              enable_caching: bool = True) -> Dict[str, Any]:
        """
        Process video content for loop optimization
        
        Args:
            video_path: Path to video file
            audio_path: Optional path to separate audio file
            target_platforms: List of target platforms
            enable_caching: Whether to use caching
            
        Returns:
            Dictionary containing loop analysis results and recommendations
        """
        if not self.available:
            return {'error': 'Loop optimization not available', 'available': False}
        
        try:
            import time
            start_time = time.time()
            
            # Check cache first
            cache_key = f"{video_path}_{audio_path}_{str(target_platforms)}"
            if enable_caching and self.config.get('cache_enabled', True) and cache_key in self.loop_cache:
                logger.info(f"Using cached loop analysis for {video_path}")
                self.processing_stats['cache_hits'] += 1
                return self.loop_cache[cache_key]
            
            # Use audio from video if no separate audio provided
            analysis_audio_path = audio_path or video_path
            
            # Perform loop analysis
            logger.info(f"Analyzing loops for video: {video_path}")
            loop_results = self.loop_api.analyze_content_for_loops(
                audio_path=analysis_audio_path,
                video_path=video_path
            )
            
            # Apply platform filtering if specified
            platforms = target_platforms or self.config.get('platforms', ['tiktok', 'youtube_shorts', 'instagram_reels'])
            filtered_results = self._filter_results_for_platforms(loop_results, platforms)
            
            # Add processing metadata
            processing_time = time.time() - start_time
            filtered_results['processing_metadata'] = {
                'video_path': video_path,
                'audio_path': analysis_audio_path,
                'target_platforms': platforms,
                'processing_time': processing_time,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'engine_version': '1.0'
            }
            
            # Update stats
            self._update_processing_stats(processing_time, len(loop_results.get('loop_points', [])))
            
            # Cache results
            if enable_caching and self.config.get('cache_enabled', True):
                self.loop_cache[cache_key] = filtered_results
            
            logger.info(f"Loop analysis complete for {video_path} in {processing_time:.2f}s")
            return filtered_results
            
        except Exception as e:
            logger.error(f"Error processing video for loops: {e}")
            return {
                'error': str(e),
                'available': self.available,
                'processing_metadata': {
                    'video_path': video_path,
                    'failed_at': time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }
    
    def get_platform_optimized_loops(self, 
                                   video_path: str, 
                                   platform: str,
                                   audio_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Get loops optimized for specific platform
        
        Args:
            video_path: Path to video file
            platform: Target platform ('tiktok', 'youtube_shorts', 'instagram_reels')
            audio_path: Optional path to separate audio file
            
        Returns:
            Platform-optimized loop recommendations
        """
        # Get general loop analysis
        results = self.process_video_for_loops(video_path, audio_path, [platform])
        
        if 'error' in results:
            return results
        
        # Extract platform-specific recommendations
        platform_recs = results.get('platform_recommendations', {}).get(platform, {})
        
        if not platform_recs:
            return {
                'error': f'No recommendations available for platform: {platform}',
                'platform': platform
            }
        
        # Add platform-specific metadata
        platform_recs['platform'] = platform
        platform_recs['video_path'] = video_path
        platform_recs['audio_path'] = audio_path
        
        return platform_recs
    
    def integrate_with_video_processor(self, processor_instance: Any) -> bool:
        """
        Integrate with existing video processor instance
        
        Args:
            processor_instance: Instance of video processor to integrate with
            
        Returns:
            True if integration successful, False otherwise
        """
        if not self.available:
            logger.warning("Cannot integrate - loop optimization not available")
            return False
        
        try:
            # Add loop optimization hooks to processor
            if hasattr(processor_instance, 'add_preprocessing_hook'):
                processor_instance.add_preprocessing_hook(self._preprocessing_hook)
                
            if hasattr(processor_instance, 'add_postprocessing_hook'):
                processor_instance.add_postprocessing_hook(self._postprocessing_hook)
                
            if hasattr(processor_instance, 'add_analysis_step'):
                processor_instance.add_analysis_step('loop_optimization', self.process_video_for_loops)
            
            logger.info("Successfully integrated with video processor")
            return True
            
        except Exception as e:
            logger.error(f"Error integrating with video processor: {e}")
            return False
    
    def _preprocessing_hook(self, video_data: Dict) -> Dict:
        """
        Preprocessing hook for video processing pipeline
        
        Args:
            video_data: Video processing data
            
        Returns:
            Modified video data with loop optimization info
        """
        if not self.available or not self.config.get('auto_optimize', True):
            return video_data
        
        try:
            video_path = video_data.get('video_path') or video_data.get('input_path')
            if video_path and Path(video_path).exists():
                # Perform loop analysis
                loop_results = self.process_video_for_loops(video_path)
                video_data['loop_analysis'] = loop_results
                
                # Add recommendations to processing metadata
                if 'platform_recommendations' in loop_results:
                    video_data['loop_recommendations'] = loop_results['platform_recommendations']
                
                logger.info(f"Added loop analysis to preprocessing for {video_path}")
            
        except Exception as e:
            logger.error(f"Error in loop preprocessing hook: {e}")
        
        return video_data
    
    def _postprocessing_hook(self, video_data: Dict, processed_output: Dict) -> Dict:
        """
        Postprocessing hook for video processing pipeline
        
        Args:
            video_data: Original video processing data
            processed_output: Processed video output data
            
        Returns:
            Enhanced output with loop optimization results
        """
        if not self.available:
            return processed_output
        
        try:
            # Add loop analysis to output if available
            if 'loop_analysis' in video_data:
                processed_output['loop_optimization'] = video_data['loop_analysis']
                
            # Add performance recommendations
            if 'loop_recommendations' in video_data:
                processed_output['platform_loop_recommendations'] = video_data['loop_recommendations']
                
        except Exception as e:
            logger.error(f"Error in loop postprocessing hook: {e}")
        
        return processed_output
    
    def _filter_results_for_platforms(self, results: Dict, platforms: List[str]) -> Dict:
        """
        Filter loop results for specific platforms
        
        Args:
            results: Full loop analysis results
            platforms: List of target platforms
            
        Returns:
            Filtered results
        """
        if 'platform_recommendations' not in results:
            return results
        
        # Filter platform recommendations
        filtered_recs = {
            platform: rec for platform, rec in results['platform_recommendations'].items()
            if platform in platforms
        }
        
        results['platform_recommendations'] = filtered_recs
        return results
    
    def _update_processing_stats(self, processing_time: float, loops_found: int):
        """Update processing statistics"""
        self.processing_stats['total_processed'] += 1
        self.processing_stats['loops_detected'] += loops_found
        
        # Update average processing time
        current_avg = self.processing_stats['average_processing_time']
        total_processed = self.processing_stats['total_processed']
        new_avg = ((current_avg * (total_processed - 1)) + processing_time) / total_processed
        self.processing_stats['average_processing_time'] = new_avg
    
    def get_processing_stats(self) -> Dict:
        """Get processing statistics"""
        return self.processing_stats.copy()
    
    def clear_cache(self):
        """Clear loop analysis cache"""
        self.loop_cache.clear()
        logger.info("Loop analysis cache cleared")
    
    def export_analysis_results(self, 
                              results: Dict, 
                              output_path: str, 
                              format: str = 'json') -> bool:
        """
        Export loop analysis results
        
        Args:
            results: Analysis results to export
            output_path: Path to save results
            format: Export format ('json' or 'txt')
            
        Returns:
            True if export successful, False otherwise
        """
        try:
            if format.lower() == 'json':
                with open(output_path, 'w') as f:
                    json.dump(results, f, indent=2)
                    
            elif format.lower() == 'txt':
                with open(output_path, 'w') as f:
                    self._write_text_report(f, results)
                    
            else:
                raise ValueError(f"Unsupported export format: {format}")
            
            logger.info(f"Loop analysis results exported to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting analysis results: {e}")
            return False
    
    def _write_text_report(self, file_handle, results: Dict):
        """Write text report of analysis results"""
        file_handle.write("Loop Analysis Report\n")
        file_handle.write("=" * 50 + "\n\n")
        
        metadata = results.get('processing_metadata', {})
        file_handle.write(f"Video: {metadata.get('video_path', 'Unknown')}\n")
        file_handle.write(f"Processing Time: {metadata.get('processing_time', 0):.2f}s\n")
        file_handle.write(f"Timestamp: {metadata.get('timestamp', 'Unknown')}\n\n")
        
        loop_points = results.get('loop_points', [])
        file_handle.write(f"Detected Loop Points: {len(loop_points)}\n\n")
        
        for i, loop in enumerate(loop_points, 1):
            file_handle.write(f"Loop #{i}:\n")
            file_handle.write(f"  Start: {loop['start_time']:.2f}s\n")
            file_handle.write(f"  End: {loop['end_time']:.2f}s\n")
            file_handle.write(f"  Duration: {loop['duration']:.2f}s\n")
            file_handle.write(f"  Quality Score: {loop['overall_quality_score']:.3f}\n")
            file_handle.write(f"  Beat Sync: {loop['beat_sync_score']:.3f}\n")
            file_handle.write(f"  Visual Similarity: {loop['visual_similarity_score']:.3f}\n")
            file_handle.write(f"  Audio Transition: {loop['audio_transition_score']:.3f}\n\n")
        
        # Platform recommendations
        platform_recs = results.get('platform_recommendations', {})
        if platform_recs:
            file_handle.write("Platform Recommendations:\n")
            file_handle.write("-" * 30 + "\n")
            
            for platform, rec in platform_recs.items():
                file_handle.write(f"\n{platform.replace('_', ' ').title()}:\n")
                file_handle.write(f"  Compatibility Score: {rec.get('compatibility_score', 0):.3f}\n")
                
                tips = rec.get('optimization_tips', [])
                if tips:
                    file_handle.write("  Optimization Tips:\n")
                    for tip in tips:
                        file_handle.write(f"    • {tip}\n")


# Factory function for easy integration
def create_loop_integration(config: Optional[Dict] = None) -> LoopOptimizationIntegration:
    """
    Factory function to create loop optimization integration
    
    Args:
        config: Optional configuration dictionary
        
    Returns:
        LoopOptimizationIntegration instance
    """
    return LoopOptimizationIntegration(config)


# Example usage and integration helpers
class VideoProcessorWithLoops:
    """
    Example video processor class showing how to integrate loop optimization
    """
    
    def __init__(self):
        self.loop_integration = create_loop_integration()
        self.preprocessing_hooks = []
        self.postprocessing_hooks = []
        self.analysis_steps = {}
        
    def add_preprocessing_hook(self, hook_function):
        """Add preprocessing hook"""
        self.preprocessing_hooks.append(hook_function)
        
    def add_postprocessing_hook(self, hook_function):
        """Add postprocessing hook"""
        self.postprocessing_hooks.append(hook_function)
        
    def add_analysis_step(self, name: str, analysis_function):
        """Add analysis step"""
        self.analysis_steps[name] = analysis_function
        
    def process_video(self, video_path: str, options: Optional[Dict] = None) -> Dict:
        """
        Process video with integrated loop optimization
        
        Args:
            video_path: Path to video file
            options: Processing options
            
        Returns:
            Processing results with loop optimization
        """
        video_data = {
            'video_path': video_path,
            'options': options or {}
        }
        
        # Run preprocessing hooks
        for hook in self.preprocessing_hooks:
            video_data = hook(video_data)
        
        # Simulate video processing
        processed_output = {
            'video_path': video_path,
            'status': 'processed',
            'processing_complete': True
        }
        
        # Run analysis steps
        for step_name, analysis_func in self.analysis_steps.items():
            try:
                analysis_result = analysis_func(video_path)
                processed_output[step_name] = analysis_result
            except Exception as e:
                processed_output[f"{step_name}_error"] = str(e)
        
        # Run postprocessing hooks
        for hook in self.postprocessing_hooks:
            processed_output = hook(video_data, processed_output)
        
        return processed_output


if __name__ == "__main__":
    # Example usage
    print("Loop Optimization Integration")
    print("=" * 40)
    
    # Create integration instance
    loop_integration = create_loop_integration()
    print(f"Loop optimization available: {loop_integration.available}")
    
    # Example video processor with integrated loop optimization
    processor = VideoProcessorWithLoops()
    
    # Integrate loop optimization
    if loop_integration.integrate_with_video_processor(processor):
        print("Loop optimization successfully integrated with video processor")
    
    print("\nIntegration ready for video processing pipeline")