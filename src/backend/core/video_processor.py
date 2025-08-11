"""
Production Video Processor for Auriel AI MVP
Provides real video processing functionality using FFmpeg and OpenCV
"""

import os
import time
import json
import uuid
import asyncio
import logging
import tempfile
import threading
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor

# Video processing libraries
import cv2
import numpy as np
try:
    import ffmpeg  # ffmpeg-python library
except ImportError:
    raise ImportError("ffmpeg-python library not found. Please install with: pip install ffmpeg-python")

# Import advanced processing capabilities
try:
    from backend.agents.ai_ml.video_processing.advanced_video_processor import (
        AdvancedVideoProcessor, 
        VideoProcessingOptions,
        VideoCodec,
        AudioCodec,
        VideoContainer,
        QualityPreset,
        ProcessingResult,
        StreamingPlatform
    )
    from backend.agents.ai_ml.video_processing.intelligent_intake_system import IntelligentIntakeSystem
    ADVANCED_PROCESSING_AVAILABLE = True
except ImportError as e:
    print(f"WARNING: Advanced video processing not available: {e}")
    ADVANCED_PROCESSING_AVAILABLE = False
    # Define minimal fallback classes
    class AdvancedVideoProcessor:
        pass
    class VideoProcessingOptions:
        pass
    class IntelligentIntakeSystem:
        pass

# Import WebSocket event emitter for real-time updates
try:
    from backend.api.websocket_handlers import event_emitter
    WEBSOCKET_AVAILABLE = True
except ImportError:
    WEBSOCKET_AVAILABLE = False
    event_emitter = None

logger = logging.getLogger(__name__)


@dataclass
class ProcessingProgress:
    """Track video processing progress"""
    video_id: str
    status: str  # 'queued', 'analyzing', 'processing', 'generating_clips', 'completed', 'failed'
    progress_percent: float = 0.0
    current_step: str = ""
    estimated_time_remaining: Optional[float] = None
    start_time: float = field(default_factory=time.time)
    errors: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'video_id': self.video_id,
            'status': self.status,
            'progress_percent': self.progress_percent,
            'current_step': self.current_step,
            'estimated_time_remaining': self.estimated_time_remaining,
            'processing_time': time.time() - self.start_time,
            'errors': self.errors
        }


class VideoProcessor:
    """Production video processor with real FFmpeg/OpenCV implementation"""
    
    def __init__(self, working_directory: Optional[str] = None, max_workers: int = 4):
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "video_processing"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Validate max_workers parameter
        max_workers = max(1, max_workers)  # Ensure max_workers is at least 1
        
        # Processing components
        self.advanced_processor = AdvancedVideoProcessor(str(self.working_dir), max_workers)
        self.intake_system = IntelligentIntakeSystem()
        
        # Progress tracking
        self.processing_progress: Dict[str, ProcessingProgress] = {}
        self.progress_lock = threading.Lock()
        
        # Thread pool for parallel processing
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        
        # Processing results cache
        self.processed_videos = {}
        
        logger.info(f"✅ Production video processor initialized with {max_workers} workers")
        
    def process_video(self, video_path: str, options: Optional[Dict] = None, transcription_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Process a video file with real video processing
        
        Args:
            video_path: Path to the video file
            options: Optional processing options
            transcription_data: Optional transcription data for karaoke subtitles
            
        Returns:
            Processing result dictionary
        """
        # Store transcription data for subtitle generation
        if transcription_data:
            self._current_transcription = transcription_data
        else:
            self._current_transcription = None
        video_id = str(uuid.uuid4())
        
        # Initialize progress tracking
        progress = ProcessingProgress(
            video_id=video_id,
            status='queued',
            current_step='Initializing'
        )
        
        with self.progress_lock:
            self.processing_progress[video_id] = progress
        
        # Run async processing in background
        future = self.executor.submit(self._process_video_async, video_id, video_path, options)
        
        # Return immediately with video ID for progress tracking
        return {
            'id': video_id,
            'status': 'processing',
            'message': 'Video processing started',
            'progress_url': f'/api/video/{video_id}/progress'
        }
        
    def _process_video_async(self, video_id: str, video_path: str, options: Optional[Dict] = None) -> Dict[str, Any]:
        """Async video processing implementation with performance optimizations"""
        try:
            start_time = time.time()
            progress = self.processing_progress[video_id]
            
            # Initialize performance optimizations
            processing_options = options or {}
            processing_options['speed_priority'] = True  # Enable speed optimizations
            
            # Step 1: Video intake and analysis (15% of progress) - OPTIMIZED
            self._update_progress(video_id, 'analyzing', 5, 'Analyzing video content')
            analysis_result = asyncio.run(self.intake_system.analyze_video_async(video_path))
            
            if not analysis_result['success']:
                raise Exception(f"Video analysis failed: {analysis_result.get('error', 'Unknown error')}")
            
            video_metadata = analysis_result['analysis']['video_metadata']
            duration = video_metadata.get('duration', 0)
            
            # Aggressive processing optimization for <5 minute target
            processing_options_optimized = self._optimize_processing_options(video_metadata, processing_options)
            
            self._update_progress(video_id, 'analyzing', 15, 'Analysis completed')
            
            # Step 2: PARALLEL frame extraction and scene detection (35% of progress)
            self._update_progress(video_id, 'processing', 20, 'Parallel frame and scene analysis')
            
            # Run frame extraction and scene detection in parallel
            try:
                # Use existing event loop or create new one
                loop = asyncio.get_event_loop()
                if loop.is_closed():
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            try:
                frame_future = loop.run_in_executor(None, self._extract_key_frames, video_path, duration)
                scene_future = loop.run_in_executor(None, self._detect_scenes_opencv, video_path)
                
                # Wait for both to complete
                key_frames, scenes = loop.run_until_complete(asyncio.gather(frame_future, scene_future))
            except Exception as e:
                logger.warning(f"Parallel processing failed, falling back to sequential: {e}")
                # Fallback to sequential processing
                key_frames = self._extract_key_frames(video_path, duration)
                scenes = self._detect_scenes_opencv(video_path)
            finally:
                # Don't close the loop if it was already running
                if not loop.is_running():
                    try:
                        loop.close()
                    except:
                        pass
            
            self._update_progress(video_id, 'processing', 35, f'Extracted {len(key_frames)} frames, {len(scenes)} scenes')
            
            # Step 3: Fast clip identification (45% of progress)
            self._update_progress(video_id, 'processing', 40, 'Identifying optimal clips')
            clips = self._identify_best_clips(scenes, key_frames, analysis_result['analysis'])
            
            # Limit clips more aggressively for speed
            max_clips = 3 if duration > 300 else 5  # Fewer clips for long videos
            clips = clips[:max_clips]
            
            self._update_progress(video_id, 'processing', 45, f'Selected {len(clips)} clips for generation')
            
            # Step 4: PARALLEL clip generation (75% of progress)
            self._update_progress(video_id, 'generating_clips', 50, 'Generating clips in parallel')
            
            # Generate clips in parallel using ThreadPoolExecutor
            generated_clips = []
            
            with ThreadPoolExecutor(max_workers=max(1, min(len(clips), 3))) as executor:
                clip_futures = []
                for clip in clips:
                    future = executor.submit(self._generate_clip, video_path, clip, processing_options_optimized)
                    clip_futures.append(future)
                
                # Collect results as they complete
                for i, future in enumerate(clip_futures):
                    try:
                        clip_result = future.result(timeout=60)  # 60 second timeout per clip
                        if clip_result:
                            generated_clips.append(clip_result)
                        
                        # Update progress
                        progress_val = 50 + ((i + 1) / len(clip_futures)) * 25
                        self._update_progress(video_id, 'generating_clips', progress_val, 
                                            f'Generated {i+1}/{len(clips)} clips')
                    except Exception as e:
                        logger.warning(f"Clip generation failed: {e}")
            
            self._update_progress(video_id, 'generating_clips', 75, f'{len(generated_clips)} clips generated')
            
            # Step 5: PARALLEL thumbnail generation (85% of progress)
            self._update_progress(video_id, 'processing', 80, 'Generating thumbnails in parallel')
            
            # Generate thumbnails in parallel
            with ThreadPoolExecutor(max_workers=max(1, min(len(generated_clips), 4))) as executor:
                thumbnail_futures = [
                    executor.submit(self._generate_thumbnail, clip) 
                    for clip in generated_clips
                ]
                
                # Wait for all thumbnails with timeout
                for future in thumbnail_futures:
                    try:
                        future.result(timeout=10)  # 10 second timeout per thumbnail
                    except Exception as e:
                        logger.warning(f"Thumbnail generation failed: {e}")
            
            self._update_progress(video_id, 'processing', 85, 'Thumbnails generated')
            
            # Step 6: Fast result compilation (100% of progress)
            self._update_progress(video_id, 'processing', 90, 'Finalizing results')
            
            processing_time = time.time() - start_time
            
            # Streamlined result compilation
            result = {
                'id': video_id,
                'status': 'completed',
                'input_path': video_path,
                'processed_at': datetime.now().isoformat(),
                'processing_time': processing_time,
                'duration': duration,
                'resolution': video_metadata.get('resolution', 'unknown'),
                'fps': video_metadata.get('fps', 30),
                'clips_generated': len(generated_clips),
                'clips': generated_clips,
                'analysis': {
                    'viral_score': self._calculate_viral_score(analysis_result['analysis']),
                    'engagement_prediction': analysis_result['analysis']['technical_analysis'].get('video_quality', 0.7),
                    'quality_score': analysis_result['analysis']['technical_analysis'].get('overall_quality', 0.8),
                    'content_analysis': analysis_result['analysis']['content_overview'],
                    'recommendations': analysis_result['analysis']['recommendations']
                },
                'metadata': analysis_result['analysis'],
                'performance_optimizations': {
                    'parallel_processing_used': True,
                    'speed_mode_enabled': True,
                    'clips_limited': max_clips,
                    'target_achieved': processing_time < 300  # 5 minutes
                }
            }
            
            # Cache results
            self.processed_videos[video_id] = result
            
            # Update final progress
            self._update_progress(video_id, 'completed', 100, 'Processing completed successfully')
            
            # Emit completion event via WebSocket
            try:
                loop = asyncio.get_event_loop() if asyncio.get_event_loop().is_running() else asyncio.new_event_loop()
                if not loop.is_running():
                    loop.run_until_complete(event_emitter.emit_completed(video_id, result))
                else:
                    asyncio.run_coroutine_threadsafe(event_emitter.emit_completed(video_id, result), loop)
            except Exception as e:
                logger.warning(f"Failed to emit completion WebSocket event: {e}")
            
            # Log performance achievement
            target_met = "✅ TARGET MET" if processing_time < 300 else "⚠️ TARGET MISSED"
            logger.info(f"{target_met} Video processing completed in {processing_time:.2f}s for {video_path}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Video processing failed: {e}")
            self._update_progress(video_id, 'failed', 0, f'Processing failed: {str(e)}', errors=[str(e)])
            
            # Emit error event via WebSocket
            try:
                loop = asyncio.get_event_loop() if asyncio.get_event_loop().is_running() else asyncio.new_event_loop()
                error_details = {
                    'error_type': type(e).__name__,
                    'error_message': str(e),
                    'video_path': video_path
                }
                if not loop.is_running():
                    loop.run_until_complete(event_emitter.emit_error(video_id, str(e), error_details))
                else:
                    asyncio.run_coroutine_threadsafe(event_emitter.emit_error(video_id, str(e), error_details), loop)
            except Exception as ws_e:
                logger.warning(f"Failed to emit error WebSocket event: {ws_e}")
            
            # Return error result
            error_result = {
                'id': video_id,
                'status': 'failed',
                'error': str(e),
                'input_path': video_path,
                'processed_at': datetime.now().isoformat()
            }
            
            self.processed_videos[video_id] = error_result
            return error_result
    
    def _optimize_processing_options(self, video_metadata: Dict[str, Any], 
                                   user_options: Optional[Dict] = None) -> VideoProcessingOptions:
        """Optimize processing options to ensure < 5 minute processing time"""
        duration = video_metadata.get('duration', 0)
        resolution = video_metadata.get('resolution', '1920x1080')
        
        # Base options optimized for performance
        options = VideoProcessingOptions(
            video_codec=VideoCodec.H264,
            audio_codec=AudioCodec.AAC,
            container=VideoContainer.MP4,
            quality_preset=QualityPreset.MEDIUM,
            preset='ultrafast'  # Fastest encoding for development
        )
        
        # Aggressive optimization for <5 minute target
        if duration > 600:  # Videos longer than 10 minutes
            options.quality_preset = QualityPreset.LOW
            options.preset = 'ultrafast'
            options.crf = 30  # Lower quality for speed
            options.resolution = (720, 1280)  # Downscale to 720p vertical for speed
        elif duration > 300:  # Videos longer than 5 minutes
            options.quality_preset = QualityPreset.LOW
            options.preset = 'veryfast'
            options.crf = 26
            options.resolution = (864, 1536)  # Slight downscale from 1080p
        elif duration > 120:  # Videos longer than 2 minutes
            options.quality_preset = QualityPreset.MEDIUM
            options.preset = 'faster'
            options.crf = 24
            options.resolution = (1080, 1920)  # Full 9:16 vertical resolution
        else:
            options.quality_preset = QualityPreset.MEDIUM
            options.preset = 'fast'
            options.crf = 22
            options.resolution = (1080, 1920)  # Full 9:16 vertical resolution
        
        # Handle original video resolution for optimization
        try:
            width, height = map(int, resolution.split('x'))
            # For very high resolution videos, ensure we don't exceed processing limits
            if width > 1920 or height > 1920:
                # Keep 9:16 aspect ratio but limit resolution for processing speed
                if not hasattr(options, 'resolution') or options.resolution is None:
                    options.resolution = (1080, 1920)  # Standard 9:16 vertical
                options.maintain_aspect_ratio = True
        except (ValueError, AttributeError):
            # Fallback if resolution parsing fails
            if not hasattr(options, 'resolution') or options.resolution is None:
                options.resolution = (1080, 1920)  # Default 9:16 vertical
            options.maintain_aspect_ratio = True
        
        # Performance optimizations
        options.threads = min(8, os.cpu_count())  # Use multiple threads
        options.use_gpu = True  # Enable GPU encoding if available (correct attribute name)
        options.two_pass = False  # Single pass for speed
        
        # Apply user options if provided
        if user_options:
            if 'quality' in user_options:
                quality_map = {
                    'low': QualityPreset.LOW,
                    'medium': QualityPreset.MEDIUM,
                    'high': QualityPreset.HIGH
                }
                options.quality_preset = quality_map.get(user_options['quality'], QualityPreset.MEDIUM)
            
            if 'speed_priority' in user_options and user_options['speed_priority']:
                # Maximum speed optimization
                options.preset = 'ultrafast'
                options.crf = min(32, options.crf + 4)
                # For speed priority, use lower resolution if not already set
                if options.resolution and options.resolution[0] > 720:
                    options.resolution = (720, 1280)  # Lower res for speed
        
        return options
    
    def _extract_key_frames(self, video_path: str, duration: float, 
                           frames_per_second: float = 1.0) -> List[np.ndarray]:
        """Extract key frames from video for analysis - optimized for speed"""
        key_frames = []
        
        try:
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # More aggressive sampling for faster processing
            frame_interval = max(int(fps / frames_per_second), 1)
            
            # Limit key frames more aggressively for <5min target
            max_key_frames = min(20, max(5, int(duration * 0.2)))  # Fewer frames
            
            # Skip frames more aggressively for long videos
            if duration > 300:  # 5+ minutes
                frame_interval *= 2
                max_key_frames = min(15, max_key_frames)
            
            # Use strategic frame selection (beginning, middle, end + some random)
            strategic_positions = []
            if total_frames > 0:
                # Always include beginning, middle, end
                strategic_positions.extend([
                    0,
                    total_frames // 4,
                    total_frames // 2,
                    3 * total_frames // 4,
                    total_frames - 1
                ])
                
                # Add some evenly spaced frames
                remaining_frames = max_key_frames - len(strategic_positions)
                if remaining_frames > 0:
                    step = total_frames // (remaining_frames + 1)
                    strategic_positions.extend(range(step, total_frames, step))
            
            # Remove duplicates and sort
            strategic_positions = sorted(list(set(strategic_positions)))[:max_key_frames]
            
            for frame_pos in strategic_positions:
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_pos)
                ret, frame = cap.read()
                
                if ret:
                    # Aggressive resize for faster processing
                    frame = cv2.resize(frame, (320, 180))  # Even smaller for speed
                    key_frames.append(frame)
                    
                if len(key_frames) >= max_key_frames:
                    break
            
            cap.release()
            
        except Exception as e:
            logger.error(f"Error extracting key frames: {e}")
        
        return key_frames
    
    def _detect_scenes_opencv(self, video_path: str, threshold: float = 35.0) -> List[Dict[str, Any]]:
        """Detect scene changes using OpenCV - optimized for speed"""
        scenes = []
        
        try:
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Skip frames for faster processing
            frame_skip = max(1, int(fps / 2))  # Sample at 2 FPS max
            if total_frames > fps * 300:  # Long videos
                frame_skip = max(2, int(fps))  # Sample at 1 FPS for long videos
            
            prev_frame = None
            frame_count = 0
            scene_start = 0
            processed_frames = 0
            max_processing_time = 60  # Max 60 seconds for scene detection
            
            while processed_frames < (max_processing_time * fps / frame_skip):
                # Skip to next frame
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_count)
                ret, frame = cap.read()
                if not ret:
                    break
                
                # More aggressive resize for faster processing
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                gray = cv2.resize(gray, (160, 90))  # Very small for speed
                
                if prev_frame is not None:
                    # Fast difference calculation
                    diff_mean = np.mean(np.abs(gray.astype(np.float32) - prev_frame.astype(np.float32)))
                    
                    # Detect scene change
                    if diff_mean > threshold:
                        timestamp = frame_count / fps
                        scenes.append({
                            'start_time': scene_start / fps,
                            'end_time': timestamp,
                            'duration': (timestamp - scene_start / fps),
                            'change_magnitude': diff_mean
                        })
                        scene_start = frame_count
                
                prev_frame = gray
                frame_count += frame_skip
                processed_frames += 1
                
                # Early termination for very long videos
                if len(scenes) > 20:  # Limit to 20 scenes max
                    break
            
            # Add final scene
            if scene_start < frame_count:
                scenes.append({
                    'start_time': scene_start / fps,
                    'end_time': frame_count / fps,
                    'duration': (frame_count - scene_start) / fps,
                    'change_magnitude': 0
                })
            
            cap.release()
            
            # If no scenes detected, create default scenes
            if not scenes:
                # Create 3 default scenes for any video
                video_duration = total_frames / fps
                scene_duration = video_duration / 3
                for i in range(3):
                    scenes.append({
                        'start_time': i * scene_duration,
                        'end_time': (i + 1) * scene_duration,
                        'duration': scene_duration,
                        'change_magnitude': 20
                    })
            
        except Exception as e:
            logger.error(f"Error detecting scenes: {e}")
            # Fallback: create simple time-based scenes
            try:
                cap = cv2.VideoCapture(video_path)
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                duration = total_frames / fps
                cap.release()
                
                # Create 30-second scenes
                scene_duration = 30
                num_scenes = max(1, int(duration / scene_duration))
                
                for i in range(num_scenes):
                    start_time = i * scene_duration
                    end_time = min((i + 1) * scene_duration, duration)
                    scenes.append({
                        'start_time': start_time,
                        'end_time': end_time,
                        'duration': end_time - start_time,
                        'change_magnitude': 25
                    })
            except:
                pass
        
        return scenes
    
    def _identify_best_clips(self, scenes: List[Dict[str, Any]], 
                           key_frames: List[np.ndarray],
                           analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify the best clips based on scenes and analysis"""
        clips = []
        
        # Target clip duration based on recommendations
        target_duration = analysis['recommendations'].get('suggested_target_duration', 30.0)
        
        for i, scene in enumerate(scenes):
            scene_duration = scene['duration']
            
            # Skip very short scenes
            if scene_duration < 3:
                continue
            
            # Create clips from longer scenes
            if scene_duration > target_duration:
                # Split into multiple clips
                num_clips = int(scene_duration / target_duration)
                for j in range(num_clips):
                    clip_start = scene['start_time'] + (j * target_duration)
                    clip_end = min(clip_start + target_duration, scene['end_time'])
                    
                    clips.append({
                        'id': str(uuid.uuid4()),
                        'scene_index': i,
                        'start_time': clip_start,
                        'end_time': clip_end,
                        'duration': clip_end - clip_start,
                        'viral_score': self._estimate_clip_score(scene, analysis),
                        'type': 'scene_segment'
                    })
            else:
                # Use entire scene as clip
                clips.append({
                    'id': str(uuid.uuid4()),
                    'scene_index': i,
                    'start_time': scene['start_time'],
                    'end_time': scene['end_time'],
                    'duration': scene_duration,
                    'viral_score': self._estimate_clip_score(scene, analysis),
                    'type': 'full_scene'
                })
        
        # Sort by viral score and return top clips
        clips.sort(key=lambda x: x['viral_score'], reverse=True)
        
        return clips[:10]  # Return top 10 clips
    
    def _estimate_clip_score(self, scene: Dict[str, Any], analysis: Dict[str, Any]) -> float:
        """Estimate viral potential score for a clip"""
        base_score = 0.5
        
        # Scene change magnitude indicates visual interest
        if scene.get('change_magnitude', 0) > 40:
            base_score += 0.2
        
        # Technical quality
        quality_score = analysis['technical_analysis'].get('video_quality', 0.7)
        base_score += quality_score * 0.2
        
        # Content factors
        if analysis['content_overview'].get('motion_level') in ['moderate', 'high']:
            base_score += 0.1
        
        if analysis['content_overview'].get('face_detection_confidence', 0) > 0.8:
            base_score += 0.1
        
        # Platform suitability
        if analysis['recommendations'].get('suitable_for_short_form'):
            base_score += 0.1
        
        return min(base_score, 1.0)
    
    def _generate_clip(self, video_path: str, clip_info: Dict[str, Any], 
                      options: VideoProcessingOptions) -> Optional[Dict[str, Any]]:
        """Generate a single video clip using FFmpeg with karaoke subtitles"""
        try:
            clip_id = clip_info['id']
            output_dir = self.working_dir / 'clips'
            output_dir.mkdir(exist_ok=True)
            
            # Create storage/clips directory for final output
            storage_clips_dir = Path("storage/clips")
            storage_clips_dir.mkdir(parents=True, exist_ok=True)
            
            output_path = storage_clips_dir / f"clip_{clip_id}.mp4"
            
            # Generate karaoke subtitles if we have transcription data
            subtitle_path = None
            if hasattr(self, '_current_transcription') and self._current_transcription:
                subtitle_path = self._generate_karaoke_subtitles_for_clip(
                    clip_info, output_dir
                )
            elif 'text' in clip_info:  # Fallback: use clip text if available
                subtitle_path = self._generate_karaoke_subtitles_for_clip(
                    clip_info, output_dir
                )
            
            # Configure options for 9:16 vertical video with TikTok preset
            clip_options = VideoProcessingOptions(
                video_codec=VideoCodec.H264,
                audio_codec=AudioCodec.AAC,
                container=VideoContainer.MP4,
                quality_preset=QualityPreset.MEDIUM,
                crf=23,
                bitrate="4M",
                max_bitrate="6M",
                audio_bitrate="128k",
                resolution=(1080, 1920),  # 9:16 vertical format
                fps=30,
                preset="fast",
                use_gpu=True,
                maintain_aspect_ratio=True,
                platform_preset=StreamingPlatform.TIKTOK,
                additional_filters=[
                    "scale=1080:1920:force_original_aspect_ratio=decrease",
                    "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black"
                ],
                custom_flags={
                    "movflags": "+faststart",
                    "profile:v": "baseline",
                    "pix_fmt": "yuv420p"
                }
            )
            
            # Add ASS subtitle burning with fixed filter configuration
            if subtitle_path and subtitle_path.exists():
                # CRITICAL FIX: Use forward slashes to prevent excessive backslash escaping
                # ffmpeg-python excessively escapes backslashes but handles forward slashes correctly
                subtitle_path_str = str(subtitle_path).replace('\\', '/')
                
                # Use forward slashes - ffmpeg-python will properly escape colons if needed
                ass_filter = f"ass={subtitle_path_str}"
                clip_options.additional_filters.insert(0, ass_filter)
            
            # Extract clip using advanced processor with enhanced options
            result = self.advanced_processor.extract_segment(
                video_path,
                str(output_path),
                clip_info['start_time'],
                clip_info['duration'],
                clip_options
            )
            
            if result.success:
                clip_info['output_path'] = str(output_path)
                clip_info['file_size'] = output_path.stat().st_size
                clip_info['format'] = '1080x1920'
                clip_info['has_karaoke_subtitles'] = subtitle_path is not None
                if subtitle_path:
                    clip_info['subtitle_path'] = str(subtitle_path)
                logger.info(f"✅ Generated 9:16 clip: {output_path} ({clip_info['file_size']} bytes)")
                return clip_info
            else:
                logger.error(f"Failed to generate clip: {result.error_message}")
                return None
                
        except Exception as e:
            logger.error(f"Error generating clip: {e}")
            return None
    
    def _generate_karaoke_subtitles_for_clip(self, clip_info: Dict[str, Any], 
                                           output_dir: Path) -> Optional[Path]:
        """Generate ASS karaoke subtitles for a specific clip"""
        try:
            # Import subtitle intelligence engine
            from backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine import (
                SubtitleIntelligenceEngine, SubtitleSegment, SubtitleStyle
            )
            
            # Create subtitle engine
            subtitle_engine = SubtitleIntelligenceEngine()
            
            # Get transcription segments for this clip
            clip_segments = []
            
            # Check if we have transcription data
            if hasattr(self, '_current_transcription') and self._current_transcription:
                segments = self._current_transcription.get('segments', [])
                clip_start = clip_info['start_time']
                clip_end = clip_info['start_time'] + clip_info['duration']
                
                # Extract segments that overlap with this clip
                for segment in segments:
                    seg_start = segment.get('start', 0.0)
                    seg_end = segment.get('end', 0.0)
                    
                    # Check if segment overlaps with clip
                    if seg_end > clip_start and seg_start < clip_end:
                        # Adjust timing relative to clip start
                        relative_start = max(0, seg_start - clip_start)
                        relative_end = min(clip_info['duration'], seg_end - clip_start)
                        
                        # Extract words for this segment
                        words = []
                        if 'words' in segment:
                            for word_data in segment['words']:
                                word_start = word_data.get('start', 0) - clip_start
                                word_end = word_data.get('end', 0) - clip_start
                                
                                # Only include words within clip bounds
                                if word_end > 0 and word_start < clip_info['duration']:
                                    words.append({
                                        'word': word_data.get('word', ''),
                                        'start': max(0, word_start),
                                        'end': min(clip_info['duration'], word_end),
                                        'absolute_start': max(0, word_start),
                                        'absolute_end': min(clip_info['duration'], word_end),
                                        'probability': word_data.get('probability', 0.9)
                                    })
                        
                        # Create subtitle segment
                        clip_segments.append(
                            SubtitleSegment(
                                start_time=relative_start,
                                end_time=relative_end,
                                text=segment.get('text', '').strip(),
                                confidence=segment.get('confidence', 0.9),
                                style=SubtitleStyle.VIRAL,
                                words=words if words else None
                            )
                        )
            
            # Fallback to clip text if no transcription segments
            if not clip_segments and 'text' in clip_info:
                # Create segments from clip text (split into chunks)
                text = clip_info['text']
                words = text.split()
                words_per_segment = 5  # Show 5 words at a time
                segment_duration = clip_info['duration'] / max(1, len(words) // words_per_segment)
                
                for i in range(0, len(words), words_per_segment):
                    segment_words = words[i:i+words_per_segment]
                    segment_text = ' '.join(segment_words)
                    segment_start = i * segment_duration / words_per_segment
                    segment_end = min(segment_start + segment_duration, clip_info['duration'])
                    
                    # Create word timing for karaoke effect
                    word_duration = (segment_end - segment_start) / len(segment_words)
                    word_data = []
                    for j, word in enumerate(segment_words):
                        word_start = segment_start + j * word_duration
                        word_end = word_start + word_duration
                        word_data.append({
                            'word': word,
                            'start': word_start,
                            'end': word_end,
                            'absolute_start': word_start,
                            'absolute_end': word_end,
                            'probability': 0.9
                        })
                    
                    clip_segments.append(
                        SubtitleSegment(
                            start_time=segment_start,
                            end_time=segment_end,
                            text=segment_text,
                            confidence=0.9,
                            style=SubtitleStyle.VIRAL,
                            words=word_data
                        )
                    )
            
            # Generate ASS karaoke subtitles
            ass_content = subtitle_engine.export_ass_with_karaoke(clip_segments)
            
            # Save ASS file
            ass_path = output_dir / f"clip_{clip_info['id']}_karaoke.ass"
            with open(ass_path, 'w', encoding='utf-8') as f:
                f.write(ass_content)
            
            logger.info(f"Generated ASS karaoke subtitles: {ass_path}")
            return ass_path
            
        except Exception as e:
            logger.error(f"Error generating karaoke subtitles: {e}")
            return None
    
    def _generate_thumbnail(self, clip_info: Dict[str, Any]) -> None:
        """Generate thumbnail for a clip"""
        try:
            if 'output_path' not in clip_info:
                return
            
            cap = cv2.VideoCapture(clip_info['output_path'])
            
            # Get frame from middle of clip
            fps = cap.get(cv2.CAP_PROP_FPS)
            middle_frame = int(fps * clip_info['duration'] / 2)
            
            cap.set(cv2.CAP_PROP_POS_FRAMES, middle_frame)
            ret, frame = cap.read()
            
            if ret:
                # Generate thumbnail path
                thumbnail_path = clip_info['output_path'].replace('.mp4', '_thumb.jpg')
                
                # Resize to thumbnail size
                thumbnail = cv2.resize(frame, (320, 180))
                
                # Save thumbnail
                cv2.imwrite(thumbnail_path, thumbnail)
                clip_info['thumbnail'] = thumbnail_path
            
            cap.release()
            
        except Exception as e:
            logger.error(f"Error generating thumbnail: {e}")
    
    def _calculate_viral_score(self, analysis: Dict[str, Any]) -> float:
        """Calculate overall viral potential score"""
        scores = []
        
        # Technical quality
        tech_analysis = analysis.get('technical_analysis', {})
        scores.append(tech_analysis.get('video_quality', 0.7))
        
        # Content factors
        content = analysis.get('content_overview', {})
        if content.get('motion_level') == 'high':
            scores.append(0.9)
        elif content.get('motion_level') == 'moderate':
            scores.append(0.7)
        else:
            scores.append(0.5)
        
        # Recommendations
        recommendations = analysis.get('recommendations', {})
        if recommendations.get('suitable_for_short_form'):
            scores.append(0.8)
        
        if recommendations.get('estimated_clip_potential') == 'high':
            scores.append(0.9)
        elif recommendations.get('estimated_clip_potential') == 'medium':
            scores.append(0.7)
        else:
            scores.append(0.5)
        
        return sum(scores) / len(scores) if scores else 0.7
    
    def _update_progress(self, video_id: str, status: str, progress: float, 
                        step: str, errors: Optional[List[str]] = None) -> None:
        """Update processing progress and emit WebSocket event"""
        with self.progress_lock:
            if video_id in self.processing_progress:
                progress_obj = self.processing_progress[video_id]
                progress_obj.status = status
                progress_obj.progress_percent = progress
                progress_obj.current_step = step
                
                if errors:
                    progress_obj.errors.extend(errors)
                
                # Estimate time remaining based on progress
                elapsed = time.time() - progress_obj.start_time
                if progress > 0:
                    total_estimated = elapsed / (progress / 100)
                    progress_obj.estimated_time_remaining = max(0, total_estimated - elapsed)
                
                # Emit WebSocket event asynchronously
                try:
                    # Create event loop if needed
                    try:
                        loop = asyncio.get_event_loop()
                    except RuntimeError:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                    
                    # Create coroutine for WebSocket emission
                    async def emit_ws_event():
                        await event_emitter.emit_progress(
                            video_id=video_id,
                            status=status,
                            progress_percent=progress,
                            current_step=step,
                            estimated_time_remaining=progress_obj.estimated_time_remaining,
                            processing_time=elapsed,
                            errors=errors or []
                        )
                    
                    # Run coroutine in thread-safe manner
                    if loop.is_running():
                        # Schedule coroutine to run in the existing loop
                        asyncio.run_coroutine_threadsafe(emit_ws_event(), loop)
                    else:
                        # Run in new event loop
                        loop.run_until_complete(emit_ws_event())
                        
                except Exception as e:
                    logger.warning(f"Failed to emit WebSocket event: {e}")
                    # Don't fail the video processing due to WebSocket issues
    
    def get_status(self, video_id: str) -> Dict[str, Any]:
        """Get processing status for a video"""
        # Check completed videos first - they have the full result with clips
        if video_id in self.processed_videos:
            return self.processed_videos[video_id]
        
        # Check progress for in-progress videos
        with self.progress_lock:
            if video_id in self.processing_progress:
                return self.processing_progress[video_id].to_dict()
        
        return {
            'id': video_id,
            'status': 'not_found',
            'error': 'Video ID not found'
        }
    
    def get_progress(self, video_id: str) -> Dict[str, Any]:
        """Get detailed progress information"""
        with self.progress_lock:
            if video_id in self.processing_progress:
                return self.processing_progress[video_id].to_dict()
        
        if video_id in self.processed_videos:
            return {
                'video_id': video_id,
                'status': 'completed',
                'progress_percent': 100,
                'current_step': 'Processing complete'
            }
        
        return {
            'video_id': video_id,
            'status': 'not_found',
            'progress_percent': 0,
            'current_step': 'Unknown'
        }
    
    def extract_clips(self, video_path: str, num_clips: int = 5) -> List[Dict[str, Any]]:
        """Extract clips from a video (synchronous version for compatibility)"""
        # Process video first if not already processed
        result = self.process_video(video_path, {'num_clips': num_clips})
        video_id = result['id']
        
        # Wait for processing to complete (with timeout)
        timeout = 300  # 5 minutes
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status = self.get_status(video_id)
            
            if status['status'] == 'completed':
                return status.get('clips', [])
            elif status['status'] == 'failed':
                logger.error(f"Video processing failed: {status.get('error')}")
                return []
            
            time.sleep(1)
        
        logger.error("Video processing timed out")
        return []
    
    def cleanup_old_files(self, days: int = 7) -> None:
        """Clean up old processed files"""
        try:
            cutoff_time = time.time() - (days * 24 * 60 * 60)
            
            for file_path in self.working_dir.rglob('*'):
                if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
                    file_path.unlink()
                    logger.info(f"Cleaned up old file: {file_path}")
                    
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def __del__(self):
        """Cleanup resources"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)
        if hasattr(self, 'advanced_processor'):
            del self.advanced_processor