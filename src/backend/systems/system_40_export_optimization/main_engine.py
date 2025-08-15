"""
System 40: Export Optimization
Optimizes video exports for different platforms and quality levels
"""

import os
import sys
import json
import logging
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import ffmpeg
from PIL import Image
import yaml
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine as BaseEngine

logger = logging.getLogger(__name__)

class ExportOptimizationEngine(BaseEngine):
    """
    Export Optimization Engine for optimizing video exports
    """
    
    def __init__(self):
        super().__init__(
            engine_name="Export Optimization Engine",
            config={},
            enable_metrics=True
        )
        self.name = "export_optimization"
        self.version = "1.0.0"
        self.ffmpeg_path = self._find_ffmpeg()
        
        # Platform-specific export presets
        self.platform_presets = {
            'youtube': {
                'codec': 'h264',
                'video_bitrate': '8M',
                'audio_bitrate': '192k',
                'format': 'mp4',
                'resolution': '1920x1080',
                'fps': 30,
                'profile': 'high',
                'preset': 'slow',
                'audio_codec': 'aac'
            },
            'instagram': {
                'codec': 'h264',
                'video_bitrate': '3.5M',
                'audio_bitrate': '128k',
                'format': 'mp4',
                'resolution': '1080x1080',
                'fps': 30,
                'profile': 'main',
                'preset': 'medium',
                'audio_codec': 'aac',
                'max_duration': 60
            },
            'tiktok': {
                'codec': 'h264',
                'video_bitrate': '4M',
                'audio_bitrate': '128k',
                'format': 'mp4',
                'resolution': '1080x1920',
                'fps': 30,
                'profile': 'main',
                'preset': 'medium',
                'audio_codec': 'aac',
                'max_duration': 180
            },
            'twitter': {
                'codec': 'h264',
                'video_bitrate': '2M',
                'audio_bitrate': '96k',
                'format': 'mp4',
                'resolution': '1280x720',
                'fps': 30,
                'profile': 'baseline',
                'preset': 'fast',
                'audio_codec': 'aac',
                'max_duration': 140
            },
            'facebook': {
                'codec': 'h264',
                'video_bitrate': '4M',
                'audio_bitrate': '128k',
                'format': 'mp4',
                'resolution': '1280x720',
                'fps': 30,
                'profile': 'main',
                'preset': 'medium',
                'audio_codec': 'aac'
            },
            'web_optimized': {
                'codec': 'h264',
                'video_bitrate': '2M',
                'audio_bitrate': '128k',
                'format': 'mp4',
                'resolution': '1280x720',
                'fps': 24,
                'profile': 'main',
                'preset': 'fast',
                'audio_codec': 'aac',
                'movflags': '+faststart'
            },
            'high_quality': {
                'codec': 'h265',
                'video_bitrate': '10M',
                'audio_bitrate': '320k',
                'format': 'mp4',
                'resolution': '3840x2160',
                'fps': 60,
                'profile': 'main',
                'preset': 'slow',
                'audio_codec': 'aac'
            },
            'low_bandwidth': {
                'codec': 'h264',
                'video_bitrate': '500k',
                'audio_bitrate': '64k',
                'format': 'mp4',
                'resolution': '640x360',
                'fps': 24,
                'profile': 'baseline',
                'preset': 'ultrafast',
                'audio_codec': 'aac'
            }
        }
        
        # Quality levels
        self.quality_levels = {
            'ultra': {'crf': 18, 'preset': 'slow'},
            'high': {'crf': 23, 'preset': 'medium'},
            'medium': {'crf': 28, 'preset': 'fast'},
            'low': {'crf': 35, 'preset': 'faster'},
            'draft': {'crf': 40, 'preset': 'ultrafast'}
        }
        
        # Batch export queue
        self.export_queue = []
        self.export_executor = ThreadPoolExecutor(max_workers=2)
        
        logger.info(f"Export Optimization Engine initialized (version {self.version})")
    
    async def _load_model(self) -> bool:
        """
        Load the AI model(s) for this engine.
        For export optimization, we primarily use ffmpeg and PIL.
        """
        try:
            # Check if ffmpeg is available
            if not self.ffmpeg_path:
                logger.warning("FFmpeg not found - limited functionality")
                return False
            
            # Verify dependencies
            import ffmpeg
            from PIL import Image
            
            logger.info("All required dependencies loaded successfully")
            return True
        except ImportError as e:
            logger.error(f"Failed to load dependencies: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> Any:
        """
        Process input data through the AI system.
        
        Args:
            input_data: Video path or data to process
            **kwargs: Additional processing parameters including:
                - platform: Target platform (youtube, instagram, tiktok, etc.)
                - quality: Quality level (high, medium, low)
                - custom_settings: Custom export settings
                
        Returns:
            Processing result with export information
        """
        from agents.ai_ml.base_engine import ProcessingResult
        import time
        start_time = time.time()
        
        try:
            # Extract parameters
            if isinstance(input_data, str):
                video_path = input_data
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path'))
            else:
                raise ValueError(f"Unsupported input type: {type(input_data)}")
            
            platform = kwargs.get('platform', 'youtube')
            quality = kwargs.get('quality', 'high')
            custom_settings = kwargs.get('custom_settings', {})
            
            # Process using existing methods
            result = self.optimize_export(video_path, platform, quality, custom_settings)
            
            processing_time = time.time() - start_time
            result['processing_time'] = processing_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time,
                metadata={
                    'system_name': 'Export Optimization Engine',
                    'version': self.version
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Processing failed: {e}")
            
            return ProcessingResult(
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    def _find_ffmpeg(self) -> str:
        """Find ffmpeg executable"""
        try:
            result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
            if result.returncode == 0:
                return 'ffmpeg'
        except:
            pass
        
        # Try common locations
        common_paths = [
            'C:\\ffmpeg\\bin\\ffmpeg.exe',
            'C:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe',
            '/usr/bin/ffmpeg',
            '/usr/local/bin/ffmpeg'
        ]
        
        for path in common_paths:
            if os.path.exists(path):
                return path
        
        logger.warning("FFmpeg not found, using ffmpeg-python fallback")
        return 'ffmpeg'
    
    def analyze_video(self, video_path: str) -> Dict[str, Any]:
        """Analyze video properties"""
        try:
            probe = ffmpeg.probe(video_path)
            
            video_stream = next((s for s in probe['streams'] if s['codec_type'] == 'video'), None)
            audio_stream = next((s for s in probe['streams'] if s['codec_type'] == 'audio'), None)
            
            if not video_stream:
                return {'error': 'No video stream found'}
            
            # Extract video properties
            width = int(video_stream.get('width', 0))
            height = int(video_stream.get('height', 0))
            fps = eval(video_stream.get('r_frame_rate', '0/1'))
            if isinstance(fps, tuple) or isinstance(fps, list):
                fps = fps[0] / fps[1] if fps[1] != 0 else 0
            duration = float(probe['format'].get('duration', 0))
            bitrate = int(probe['format'].get('bit_rate', 0))
            size = int(probe['format'].get('size', 0))
            
            analysis = {
                'width': width,
                'height': height,
                'fps': fps,
                'duration': duration,
                'bitrate': bitrate,
                'size': size,
                'format': probe['format'].get('format_name', 'unknown'),
                'codec': video_stream.get('codec_name', 'unknown'),
                'has_audio': audio_stream is not None
            }
            
            if audio_stream:
                analysis['audio_codec'] = audio_stream.get('codec_name', 'unknown')
                analysis['audio_bitrate'] = int(audio_stream.get('bit_rate', 0))
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing video: {e}")
            return {'error': str(e)}
    
    def optimize_for_platform(self, video_path: str, platform: str, output_path: str = None) -> Dict[str, Any]:
        """Optimize video for specific platform"""
        try:
            if platform not in self.platform_presets:
                return {'error': f'Unknown platform: {platform}'}
            
            preset = self.platform_presets[platform]
            
            # Analyze original video
            original_analysis = self.analyze_video(video_path)
            if 'error' in original_analysis:
                return original_analysis
            
            # Generate output path if not provided
            if not output_path:
                base_name = Path(video_path).stem
                ext = preset['format']
                output_path = f"{base_name}_{platform}.{ext}"
            
            # Build ffmpeg command
            input_stream = ffmpeg.input(video_path)
            
            # Parse resolution
            width, height = map(int, preset['resolution'].split('x'))
            
            # Video filters
            video_filters = []
            
            # Scale to target resolution
            video_filters.append(f"scale={width}:{height}:force_original_aspect_ratio=decrease")
            video_filters.append(f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2")
            
            # Apply filters
            stream = input_stream.video.filter('scale', width, height)
            
            # Audio stream
            if original_analysis.get('has_audio', False):
                audio_stream = input_stream.audio
            else:
                audio_stream = None
            
            # Output parameters
            output_params = {
                'vcodec': preset['codec'],
                'b:v': preset['video_bitrate'],
                'preset': preset['preset'],
                'profile:v': preset['profile'],
                'r': preset['fps'],
                'format': preset['format']
            }
            
            if audio_stream:
                output_params['acodec'] = preset['audio_codec']
                output_params['b:a'] = preset['audio_bitrate']
            
            # Add platform-specific parameters
            if 'movflags' in preset:
                output_params['movflags'] = preset['movflags']
            
            # Handle duration limits
            if 'max_duration' in preset:
                if original_analysis['duration'] > preset['max_duration']:
                    output_params['t'] = preset['max_duration']
            
            # Execute ffmpeg
            if audio_stream:
                output = ffmpeg.output(stream, audio_stream, output_path, **output_params)
            else:
                output = ffmpeg.output(stream, output_path, **output_params)
            
            # Run with progress tracking
            ffmpeg.run(output, overwrite_output=True, capture_stdout=True, capture_stderr=True)
            
            # Analyze optimized video
            optimized_analysis = self.analyze_video(output_path)
            
            return {
                'success': True,
                'platform': platform,
                'output_path': output_path,
                'original': original_analysis,
                'optimized': optimized_analysis,
                'compression_ratio': original_analysis['size'] / optimized_analysis['size'] if optimized_analysis.get('size', 0) > 0 else 0,
                'size_reduction': f"{(1 - optimized_analysis['size'] / original_analysis['size']) * 100:.1f}%"
            }
            
        except Exception as e:
            logger.error(f"Error optimizing for platform {platform}: {e}")
            return {'error': str(e)}
    
    def optimize_quality_vs_size(self, video_path: str, target_size_mb: float = None, quality_level: str = 'medium') -> Dict[str, Any]:
        """Optimize video balancing quality and file size"""
        try:
            # Analyze original
            original_analysis = self.analyze_video(video_path)
            if 'error' in original_analysis:
                return original_analysis
            
            output_path = f"{Path(video_path).stem}_optimized.mp4"
            
            if target_size_mb:
                # Calculate target bitrate for size
                duration = original_analysis['duration']
                target_size_bytes = target_size_mb * 1024 * 1024
                # Reserve 10% for audio and overhead
                video_size = target_size_bytes * 0.9
                target_bitrate = int((video_size * 8) / duration)
                
                # Build ffmpeg command for target size
                input_stream = ffmpeg.input(video_path)
                output = ffmpeg.output(
                    input_stream,
                    output_path,
                    vcodec='h264',
                    b_v=target_bitrate,
                    preset='medium',
                    acodec='aac',
                    b_a='128k'
                )
            else:
                # Use quality level
                quality = self.quality_levels.get(quality_level, self.quality_levels['medium'])
                
                input_stream = ffmpeg.input(video_path)
                output = ffmpeg.output(
                    input_stream,
                    output_path,
                    vcodec='h264',
                    crf=quality['crf'],
                    preset=quality['preset'],
                    acodec='aac',
                    b_a='128k'
                )
            
            # Execute
            ffmpeg.run(output, overwrite_output=True, capture_stdout=True, capture_stderr=True)
            
            # Analyze result
            optimized_analysis = self.analyze_video(output_path)
            
            return {
                'success': True,
                'output_path': output_path,
                'quality_level': quality_level,
                'target_size_mb': target_size_mb,
                'original_size_mb': original_analysis['size'] / (1024 * 1024),
                'optimized_size_mb': optimized_analysis['size'] / (1024 * 1024),
                'compression_ratio': original_analysis['size'] / optimized_analysis['size'],
                'quality_settings': self.quality_levels.get(quality_level, {})
            }
            
        except Exception as e:
            logger.error(f"Error optimizing quality vs size: {e}")
            return {'error': str(e)}
    
    def batch_export(self, video_paths: List[str], settings: Dict[str, Any]) -> Dict[str, Any]:
        """Batch export multiple videos"""
        try:
            results = []
            futures = []
            
            # Submit all export jobs
            for video_path in video_paths:
                if 'platform' in settings:
                    future = self.export_executor.submit(
                        self.optimize_for_platform,
                        video_path,
                        settings['platform']
                    )
                elif 'target_size_mb' in settings or 'quality_level' in settings:
                    future = self.export_executor.submit(
                        self.optimize_quality_vs_size,
                        video_path,
                        settings.get('target_size_mb'),
                        settings.get('quality_level', 'medium')
                    )
                else:
                    continue
                
                futures.append((video_path, future))
            
            # Collect results
            for video_path, future in futures:
                try:
                    result = future.result(timeout=300)  # 5 minute timeout per video
                    results.append({
                        'video_path': video_path,
                        'result': result
                    })
                except Exception as e:
                    results.append({
                        'video_path': video_path,
                        'error': str(e)
                    })
            
            # Summary statistics
            successful = sum(1 for r in results if 'error' not in r.get('result', {}))
            failed = len(results) - successful
            
            return {
                'success': True,
                'total_videos': len(video_paths),
                'successful': successful,
                'failed': failed,
                'results': results
            }
            
        except Exception as e:
            logger.error(f"Error in batch export: {e}")
            return {'error': str(e)}
    
    def progressive_encode(self, video_path: str, output_dir: str = None) -> Dict[str, Any]:
        """Create progressive quality versions of video"""
        try:
            if not output_dir:
                output_dir = Path(video_path).parent
            
            base_name = Path(video_path).stem
            results = []
            
            # Create multiple quality versions
            qualities = ['ultra', 'high', 'medium', 'low']
            
            for quality in qualities:
                output_path = os.path.join(output_dir, f"{base_name}_{quality}.mp4")
                result = self.optimize_quality_vs_size(video_path, quality_level=quality)
                
                if 'error' not in result:
                    results.append({
                        'quality': quality,
                        'path': result['output_path'],
                        'size_mb': result['optimized_size_mb']
                    })
            
            return {
                'success': True,
                'versions': results,
                'total_versions': len(results)
            }
            
        except Exception as e:
            logger.error(f"Error in progressive encoding: {e}")
            return {'error': str(e)}
    
    def create_thumbnail(self, video_path: str, timestamp: float = None) -> Dict[str, Any]:
        """Create optimized thumbnail from video"""
        try:
            output_path = f"{Path(video_path).stem}_thumbnail.jpg"
            
            # Get video duration
            probe = ffmpeg.probe(video_path)
            duration = float(probe['format']['duration'])
            
            # Use middle frame if no timestamp specified
            if timestamp is None:
                timestamp = duration / 2
            
            # Extract frame
            stream = ffmpeg.input(video_path, ss=timestamp)
            stream = ffmpeg.output(stream, output_path, vframes=1, format='image2', vcodec='mjpeg')
            ffmpeg.run(stream, overwrite_output=True, capture_stdout=True, capture_stderr=True)
            
            # Optimize thumbnail with Pillow
            img = Image.open(output_path)
            
            # Resize to standard thumbnail size
            img.thumbnail((1280, 720), Image.Resampling.LANCZOS)
            
            # Save optimized
            img.save(output_path, 'JPEG', quality=85, optimize=True)
            
            return {
                'success': True,
                'thumbnail_path': output_path,
                'timestamp': timestamp,
                'size': os.path.getsize(output_path)
            }
            
        except Exception as e:
            logger.error(f"Error creating thumbnail: {e}")
            return {'error': str(e)}
    
    def get_export_recommendations(self, video_analysis: Dict[str, Any], target_platforms: List[str] = None) -> Dict[str, Any]:
        """Get export recommendations based on video analysis"""
        try:
            recommendations = []
            
            if not target_platforms:
                target_platforms = ['youtube', 'instagram', 'tiktok']
            
            for platform in target_platforms:
                if platform not in self.platform_presets:
                    continue
                
                preset = self.platform_presets[platform]
                
                # Check compatibility
                issues = []
                
                # Resolution check
                target_w, target_h = map(int, preset['resolution'].split('x'))
                if video_analysis['width'] < target_w or video_analysis['height'] < target_h:
                    issues.append(f"Resolution lower than platform requirement ({preset['resolution']})")
                
                # Duration check
                if 'max_duration' in preset and video_analysis['duration'] > preset['max_duration']:
                    issues.append(f"Video exceeds platform duration limit ({preset['max_duration']}s)")
                
                # Bitrate recommendation
                current_bitrate = video_analysis.get('bitrate', 0) / 1000000  # Convert to Mbps
                target_bitrate = float(preset['video_bitrate'].rstrip('M'))
                
                if current_bitrate > target_bitrate * 1.5:
                    issues.append(f"High bitrate - consider optimizing (current: {current_bitrate:.1f}Mbps)")
                
                recommendations.append({
                    'platform': platform,
                    'compatible': len(issues) == 0,
                    'issues': issues,
                    'recommended_settings': preset,
                    'estimated_size_mb': (video_analysis['duration'] * target_bitrate * 0.125)  # Rough estimate
                })
            
            return {
                'success': True,
                'recommendations': recommendations,
                'best_platform': next((r['platform'] for r in recommendations if r['compatible']), None)
            }
            
        except Exception as e:
            logger.error(f"Error getting recommendations: {e}")
            return {'error': str(e)}
    
    def process(self, video_path: str = None, config: Dict[str, Any] = None) -> Dict[str, Any]:
        """Main processing function"""
        try:
            if not video_path:
                return {'error': 'No video path provided'}
            
            if not os.path.exists(video_path):
                return {'error': f'Video file not found: {video_path}'}
            
            # Default config
            if not config:
                config = {}
            
            mode = config.get('mode', 'analyze')
            
            if mode == 'analyze':
                # Analyze video and provide recommendations
                analysis = self.analyze_video(video_path)
                if 'error' not in analysis:
                    recommendations = self.get_export_recommendations(
                        analysis,
                        config.get('target_platforms')
                    )
                    analysis['recommendations'] = recommendations
                return analysis
            
            elif mode == 'optimize_platform':
                # Optimize for specific platform
                platform = config.get('platform', 'web_optimized')
                return self.optimize_for_platform(video_path, platform, config.get('output_path'))
            
            elif mode == 'optimize_size':
                # Optimize for size/quality
                return self.optimize_quality_vs_size(
                    video_path,
                    config.get('target_size_mb'),
                    config.get('quality_level', 'medium')
                )
            
            elif mode == 'batch':
                # Batch process multiple videos
                video_paths = config.get('video_paths', [video_path])
                export_settings = config.get('export_settings', {'quality_level': 'medium'})
                return self.batch_export(video_paths, export_settings)
            
            elif mode == 'progressive':
                # Create progressive quality versions
                return self.progressive_encode(video_path, config.get('output_dir'))
            
            elif mode == 'thumbnail':
                # Create thumbnail
                return self.create_thumbnail(video_path, config.get('timestamp'))
            
            else:
                return {'error': f'Unknown mode: {mode}'}
            
        except Exception as e:
            logger.error(f"Export optimization processing error: {e}")
            return {'error': str(e)}

def main():
    """Test the engine"""
    engine = ExportOptimizationEngine()
    
    # Test with sample video
    test_video = "test_video.mp4"
    
    if os.path.exists(test_video):
        # Test analysis
        print("\n=== Video Analysis ===")
        result = engine.process(test_video, {'mode': 'analyze'})
        print(json.dumps(result, indent=2))
        
        # Test platform optimization
        print("\n=== YouTube Optimization ===")
        result = engine.process(test_video, {
            'mode': 'optimize_platform',
            'platform': 'youtube'
        })
        print(json.dumps(result, indent=2))
        
        # Test size optimization
        print("\n=== Size Optimization ===")
        result = engine.process(test_video, {
            'mode': 'optimize_size',
            'target_size_mb': 10
        })
        print(json.dumps(result, indent=2))
    else:
        print(f"Test video '{test_video}' not found")
        print("\nEngine Info:")
        print(f"Name: {engine.name}")
        print(f"Version: {engine.version}")
        print(f"Available platforms: {list(engine.platform_presets.keys())}")
        print(f"Quality levels: {list(engine.quality_levels.keys())}")

if __name__ == "__main__":
    main()