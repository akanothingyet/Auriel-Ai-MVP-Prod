"""
Clip Generator - Intelligent video clip creation from AI analysis results
=======================================================================

This module analyzes results from all AI systems and generates intelligent
video clips based on interesting moments, scenes, and content analysis.
"""

import asyncio
import logging
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import tempfile

logger = logging.getLogger(__name__)

class ClipGenerator:
    """
    Intelligent clip generator that analyzes AI system results and creates
    video clips based on the most interesting or relevant moments.
    """
    
    def __init__(self, 
                 output_dir: Optional[str] = None,
                 default_clip_duration: float = 6.0,
                 max_clips: int = 10):
        """
        Initialize the clip generator
        
        Args:
            output_dir: Directory to save generated clips
            default_clip_duration: Default length for clips in seconds
            max_clips: Maximum number of clips to generate per video
        """
        self.output_dir = Path(output_dir) if output_dir else Path("storage/clips")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.default_clip_duration = default_clip_duration
        self.max_clips = max_clips
        
        # Clip generation criteria
        self.criteria = {
            'scene_changes': {'weight': 0.3, 'threshold': 0.6},
            'object_detections': {'weight': 0.25, 'threshold': 0.7},
            'emotions': {'weight': 0.2, 'threshold': 0.8},
            'audio_peaks': {'weight': 0.15, 'threshold': 0.6},
            'viral_potential': {'weight': 0.1, 'threshold': 0.7}
        }
        
        logger.info(f"Clip Generator initialized - Output: {self.output_dir}")
    
    async def generate_clips_from_analysis(self, 
                                         video_path: str,
                                         ai_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generate clips based on AI analysis results
        
        Args:
            video_path: Path to the source video
            ai_results: Results from all AI systems
            
        Returns:
            List of generated clip information
        """
        try:
            logger.info(f"Generating clips for video: {video_path}")
            
            # Validate video path
            video_file = Path(video_path)
            if not video_file.exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")
            
            # Extract transcription data for subtitle burning
            transcription_data = ai_results.get('17', {})  # System 17 is Whisper transcription
            
            # Analyze AI results to find interesting moments
            interesting_moments = await self._analyze_results_for_moments(ai_results)
            
            # Get video duration
            video_duration = await self._get_video_duration(video_path)
            
            # If no interesting moments found, create fallback clips
            if not interesting_moments:
                logger.info("No interesting moments found from AI analysis, creating fallback clips")
                interesting_moments = await self._create_fallback_moments(video_duration)
            
            # Generate clip candidates
            clip_candidates = await self._generate_clip_candidates(
                interesting_moments, 
                video_duration
            )
            
            # Select best clips
            selected_clips = await self._select_best_clips(clip_candidates)
            
            # Generate actual video clips with transcription data
            generated_clips = await self._generate_video_clips(
                video_path, 
                selected_clips,
                transcription_data
            )
            
            logger.info(f"Generated {len(generated_clips)} clips from {video_path}")
            return generated_clips
            
        except Exception as e:
            logger.error(f"Clip generation failed for {video_path}: {e}")
            return []
    
    async def _analyze_results_for_moments(self, ai_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze AI results to identify interesting moments"""
        moments = []
        
        try:
            for system_id, result in ai_results.items():
                if not isinstance(result, dict) or not result.get('success', False):
                    continue
                
                # Extract moments from different system types
                if system_id == '01':  # Scene Detection
                    moments.extend(await self._extract_scene_moments(result))
                elif system_id == '02':  # Object Detection
                    moments.extend(await self._extract_object_moments(result))
                elif system_id == '06':  # Emotion Detection
                    moments.extend(await self._extract_emotion_moments(result))
                elif system_id == '13':  # Audio Analysis
                    moments.extend(await self._extract_audio_moments(result))
                elif system_id == '23':  # Viral Prediction
                    moments.extend(await self._extract_viral_moments(result))
                
                # Extract clips from mock results
                if result.get('is_mock', False) and 'clips' in result:
                    for clip in result['clips']:
                        moments.append({
                            'start_time': clip.get('start_time', 0),
                            'end_time': clip.get('end_time', self.default_clip_duration),
                            'confidence': clip.get('confidence', 0.5),
                            'source': f'system_{system_id}',
                            'reason': clip.get('reason', f'Mock clip from system {system_id}'),
                            'type': 'mock_generated'
                        })
            
            # Sort by confidence
            moments.sort(key=lambda x: x.get('confidence', 0), reverse=True)
            
            logger.info(f"Found {len(moments)} interesting moments from AI analysis")
            return moments[:50]  # Limit to top 50 moments
            
        except Exception as e:
            logger.error(f"Error analyzing results for moments: {e}")
            return []
    
    async def _extract_scene_moments(self, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract interesting moments from scene detection results"""
        moments = []
        
        try:
            scenes = result.get('scenes', [])
            for scene in scenes:
                if scene.get('confidence', 0) > self.criteria['scene_changes']['threshold']:
                    moments.append({
                        'start_time': scene.get('start_time', 0),
                        'end_time': scene.get('end_time', self.default_clip_duration),
                        'confidence': scene.get('confidence', 0.5),
                        'source': 'scene_detection',
                        'reason': f"Scene change detected: {scene.get('description', 'Unknown')}",
                        'type': 'scene_change'
                    })
        except Exception as e:
            logger.debug(f"Error extracting scene moments: {e}")
        
        return moments
    
    async def _extract_object_moments(self, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract interesting moments from object detection results"""
        moments = []
        
        try:
            # Look for high-confidence detections or interesting objects
            detections = result.get('detections', [])
            interesting_objects = ['person', 'car', 'dog', 'cat', 'bird']
            
            for detection in detections:
                if (detection.get('confidence', 0) > self.criteria['object_detections']['threshold'] or
                    detection.get('class_name', '').lower() in interesting_objects):
                    
                    timestamp = detection.get('timestamp', 0)
                    moments.append({
                        'start_time': max(0, timestamp - self.default_clip_duration/2),
                        'end_time': timestamp + self.default_clip_duration/2,
                        'confidence': detection.get('confidence', 0.5),
                        'source': 'object_detection',
                        'reason': f"Detected {detection.get('class_name', 'object')}",
                        'type': 'object_detection'
                    })
        except Exception as e:
            logger.debug(f"Error extracting object moments: {e}")
        
        return moments
    
    async def _extract_emotion_moments(self, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract interesting moments from emotion detection results"""
        moments = []
        
        try:
            emotions = result.get('emotions', [])
            interesting_emotions = ['happy', 'surprise', 'angry', 'fear']
            
            for emotion in emotions:
                if (emotion.get('confidence', 0) > self.criteria['emotions']['threshold'] and
                    emotion.get('emotion', '').lower() in interesting_emotions):
                    
                    timestamp = emotion.get('timestamp', 0)
                    moments.append({
                        'start_time': max(0, timestamp - self.default_clip_duration/2),
                        'end_time': timestamp + self.default_clip_duration/2,
                        'confidence': emotion.get('confidence', 0.5),
                        'source': 'emotion_detection',
                        'reason': f"Strong {emotion.get('emotion', 'emotion')} detected",
                        'type': 'emotion'
                    })
        except Exception as e:
            logger.debug(f"Error extracting emotion moments: {e}")
        
        return moments
    
    async def _extract_audio_moments(self, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract interesting moments from audio analysis results"""
        moments = []
        
        try:
            # Look for audio peaks, music changes, or speech segments
            audio_events = result.get('audio_events', [])
            
            for event in audio_events:
                if event.get('confidence', 0) > self.criteria['audio_peaks']['threshold']:
                    timestamp = event.get('timestamp', 0)
                    moments.append({
                        'start_time': max(0, timestamp - self.default_clip_duration/2),
                        'end_time': timestamp + self.default_clip_duration/2,
                        'confidence': event.get('confidence', 0.5),
                        'source': 'audio_analysis',
                        'reason': f"Audio event: {event.get('type', 'unknown')}",
                        'type': 'audio_event'
                    })
        except Exception as e:
            logger.debug(f"Error extracting audio moments: {e}")
        
        return moments
    
    async def _extract_viral_moments(self, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract interesting moments from viral prediction results"""
        moments = []
        
        try:
            viral_segments = result.get('viral_segments', [])
            
            for segment in viral_segments:
                if segment.get('viral_score', 0) > self.criteria['viral_potential']['threshold']:
                    moments.append({
                        'start_time': segment.get('start_time', 0),
                        'end_time': segment.get('end_time', self.default_clip_duration),
                        'confidence': segment.get('viral_score', 0.5),
                        'source': 'viral_prediction',
                        'reason': f"High viral potential: {segment.get('reason', 'Unknown')}",
                        'type': 'viral_potential'
                    })
        except Exception as e:
            logger.debug(f"Error extracting viral moments: {e}")
        
        return moments
    
    async def _get_video_duration(self, video_path: str) -> float:
        """Get video duration using ffprobe"""
        try:
            cmd = [
                'ffprobe', 
                '-v', 'quiet',
                '-show_entries', 'format=duration',
                '-of', 'csv=p=0',
                video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                duration = float(result.stdout.strip())
                logger.debug(f"Video duration: {duration}s")
                return duration
            else:
                logger.warning(f"Failed to get video duration: {result.stderr}")
                return 60.0  # Default fallback
                
        except Exception as e:
            logger.warning(f"Error getting video duration: {e}")
            return 60.0  # Default fallback
    
    async def _generate_clip_candidates(self, 
                                      moments: List[Dict[str, Any]], 
                                      video_duration: float) -> List[Dict[str, Any]]:
        """Generate clip candidates from interesting moments"""
        candidates = []
        
        try:
            for moment in moments:
                start_time = max(0, moment['start_time'])
                end_time = min(video_duration, moment['end_time'])
                
                # Ensure minimum clip duration
                if end_time - start_time < 2.0:
                    end_time = min(video_duration, start_time + self.default_clip_duration)
                
                # Ensure maximum clip duration
                if end_time - start_time > 15.0:
                    end_time = start_time + 15.0
                
                candidates.append({
                    'start_time': start_time,
                    'end_time': end_time,
                    'duration': end_time - start_time,
                    'confidence': moment['confidence'],
                    'source': moment['source'],
                    'reason': moment['reason'],
                    'type': moment['type']
                })
            
            logger.debug(f"Generated {len(candidates)} clip candidates")
            return candidates
            
        except Exception as e:
            logger.error(f"Error generating clip candidates: {e}")
            return []
    
    async def _select_best_clips(self, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Select the best clips avoiding overlaps"""
        if not candidates:
            return []
        
        try:
            # Sort by confidence
            sorted_candidates = sorted(candidates, key=lambda x: x['confidence'], reverse=True)
            
            selected = []
            
            for candidate in sorted_candidates:
                if len(selected) >= self.max_clips:
                    break
                
                # Check for overlaps with already selected clips
                has_overlap = False
                for selected_clip in selected:
                    if (candidate['start_time'] < selected_clip['end_time'] and
                        candidate['end_time'] > selected_clip['start_time']):
                        has_overlap = True
                        break
                
                if not has_overlap:
                    selected.append(candidate)
            
            logger.info(f"Selected {len(selected)} clips from {len(candidates)} candidates")
            return selected
            
        except Exception as e:
            logger.error(f"Error selecting best clips: {e}")
            return candidates[:self.max_clips]  # Fallback selection
    
    async def _generate_video_clips(self, 
                                  video_path: str, 
                                  clips: List[Dict[str, Any]],
                                  transcription_data: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Generate actual video clip files using ffmpeg"""
        generated_clips = []
        
        try:
            video_file = Path(video_path)
            base_name = video_file.stem
            
            for i, clip in enumerate(clips):
                try:
                    # Generate unique clip filename
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    clip_filename = f"{base_name}_clip_{i+1:02d}_{timestamp}.mp4"
                    output_path = self.output_dir / clip_filename
                    
                    # Generate clip using ffmpeg with transcription data
                    success = await self._create_clip_with_ffmpeg(
                        video_path,
                        str(output_path),
                        clip['start_time'],
                        clip['duration'],
                        transcription_data
                    )
                    
                    if success and output_path.exists():
                        clip_info = {
                            'id': f"clip_{i+1:02d}_{timestamp}",
                            'filename': clip_filename,
                            'path': str(output_path),
                            'start_time': clip['start_time'],
                            'end_time': clip['end_time'],
                            'duration': clip['duration'],
                            'confidence': clip['confidence'],
                            'source': clip['source'],
                            'reason': clip['reason'],
                            'type': clip['type'],
                            'size_bytes': output_path.stat().st_size,
                            'created_at': datetime.now().isoformat()
                        }
                        
                        generated_clips.append(clip_info)
                        logger.info(f"Generated clip: {clip_filename}")
                    else:
                        logger.warning(f"Failed to generate clip {i+1}")
                        
                except Exception as e:
                    logger.error(f"Error generating clip {i+1}: {e}")
            
            logger.info(f"Successfully generated {len(generated_clips)} video clips")
            return generated_clips
            
        except Exception as e:
            logger.error(f"Error in video clip generation: {e}")
            return []
    
    async def _create_clip_with_ffmpeg(self, 
                                     input_path: str,
                                     output_path: str,
                                     start_time: float,
                                     duration: float,
                                     transcription_data: Optional[Dict[str, Any]] = None) -> bool:
        """Create a video clip using ffmpeg with vertical transformation and subtitle burning"""
        try:
            # Step 1: Extract base clip with vertical transformation
            temp_clip = output_path.replace('.mp4', '_temp.mp4')
            
            # Vertical transformation filters for social media (1080x1920)
            video_filters = [
                'scale=1920:1080:force_original_aspect_ratio=decrease',  # Scale to fit within 1920x1080
                'pad=1920:1080:(ow-iw)/2:(oh-ih)/2',  # Center pad to 1920x1080
                'transpose=1',  # Rotate 90 degrees clockwise to get 1080x1920
                'scale=1080:1920'  # Ensure final dimensions
            ]
            
            cmd = [
                'ffmpeg',
                '-y',  # Overwrite output file
                '-i', input_path,
                '-ss', str(start_time),
                '-t', str(duration),
                '-vf', ','.join(video_filters),
                '-c:v', 'libx264',  # Video codec
                '-c:a', 'aac',      # Audio codec
                '-preset', 'fast',   # Encoding preset
                '-crf', '23',        # Quality setting
                '-r', '30',          # Frame rate
                temp_clip
            ]
            
            # Run initial transformation
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=60.0
            )
            
            if process.returncode != 0:
                logger.error(f"Video transformation failed: {stderr.decode()}")
                return False
            
            # Step 2: Add subtitles if transcription data is available
            if transcription_data and transcription_data.get('success', False):
                final_output = await self._add_subtitles_to_clip(
                    temp_clip, 
                    output_path, 
                    transcription_data,
                    start_time,
                    duration
                )
                
                # Clean up temp file
                try:
                    Path(temp_clip).unlink()
                except:
                    pass
                    
                return final_output
            else:
                # No subtitles, just rename temp file to final output
                try:
                    Path(temp_clip).rename(output_path)
                    return True
                except Exception as e:
                    logger.error(f"Failed to rename temp file: {e}")
                    return False
                
        except asyncio.TimeoutError:
            logger.error(f"ffmpeg timeout creating clip: {output_path}")
            return False
        except FileNotFoundError:
            logger.error("ffmpeg not found - please install ffmpeg")
            return False
        except Exception as e:
            logger.error(f"Error running ffmpeg: {e}")
            return False
    
    async def _add_subtitles_to_clip(self, 
                                   input_clip: str, 
                                   output_clip: str, 
                                   transcription_data: Dict[str, Any],
                                   clip_start_time: float,
                                   clip_duration: float) -> bool:
        """Add burned-in subtitles to video clip"""
        try:
            # Extract transcription segments within clip timeframe
            clip_end_time = clip_start_time + clip_duration
            transcription = transcription_data.get('data', {}).get('transcription', {})
            segments = transcription.get('segments', [])
            
            if not segments:
                # No transcription segments, just copy the file
                Path(input_clip).rename(output_clip)
                return True
            
            # Filter segments that overlap with clip timeframe
            relevant_segments = []
            for segment in segments:
                seg_start = segment.get('start', 0)
                seg_end = segment.get('end', 0)
                
                # Check if segment overlaps with clip
                if seg_start < clip_end_time and seg_end > clip_start_time:
                    # Adjust timing relative to clip start
                    adjusted_segment = {
                        'start': max(0, seg_start - clip_start_time),
                        'end': min(clip_duration, seg_end - clip_start_time),
                        'text': segment.get('text', '').strip()
                    }
                    if adjusted_segment['text']:
                        relevant_segments.append(adjusted_segment)
            
            if not relevant_segments:
                # No relevant segments, just copy the file
                Path(input_clip).rename(output_clip)
                return True
            
            # Create subtitle filter
            subtitle_filters = []
            for i, segment in enumerate(relevant_segments):
                text = segment['text'].replace("'", "\\'").replace('"', '\\"')
                start_time = segment['start']
                end_time = segment['end']
                
                # Subtitle styling for vertical video
                subtitle_filter = (
                    f"drawtext=text='{text}'"
                    f":fontfile=/Windows/Fonts/arial.ttf"  # Windows font path
                    f":fontsize=32"
                    f":fontcolor=white"
                    f":borderw=2"
                    f":bordercolor=black"
                    f":x=(w-text_w)/2"  # Center horizontally
                    f":y=h-100"  # Near bottom
                    f":enable='between(t,{start_time},{end_time})'"
                )
                subtitle_filters.append(subtitle_filter)
            
            # Combine all subtitle filters
            if subtitle_filters:
                filter_complex = ','.join(subtitle_filters)
                
                cmd = [
                    'ffmpeg',
                    '-y',
                    '-i', input_clip,
                    '-vf', filter_complex,
                    '-c:v', 'libx264',
                    '-c:a', 'copy',  # Copy audio without re-encoding
                    '-preset', 'fast',
                    output_clip
                ]
                
                process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=60.0
                )
                
                if process.returncode == 0:
                    logger.info(f"Successfully added subtitles to clip: {output_clip}")
                    return True
                else:
                    logger.error(f"Subtitle burning failed: {stderr.decode()}")
                    # Fallback: just copy without subtitles
                    Path(input_clip).rename(output_clip)
                    return True
            else:
                # No subtitle filters, just copy
                Path(input_clip).rename(output_clip)
                return True
                
        except Exception as e:
            logger.error(f"Error adding subtitles: {e}")
            # Fallback: try to copy without subtitles
            try:
                Path(input_clip).rename(output_clip)
                return True
            except:
                return False
    
    def get_clips_summary(self, clips: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get summary of generated clips"""
        if not clips:
            return {
                'total_clips': 0,
                'total_duration': 0,
                'total_size_mb': 0,
                'clips_by_type': {},
                'clips_by_source': {}
            }
        
        total_duration = sum(clip['duration'] for clip in clips)
        total_size = sum(clip.get('size_bytes', 0) for clip in clips)
        
        # Group by type and source
        by_type = {}
        by_source = {}
        
        for clip in clips:
            clip_type = clip.get('type', 'unknown')
            clip_source = clip.get('source', 'unknown')
            
            by_type[clip_type] = by_type.get(clip_type, 0) + 1
            by_source[clip_source] = by_source.get(clip_source, 0) + 1
        
        return {
            'total_clips': len(clips),
            'total_duration': round(total_duration, 2),
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'average_duration': round(total_duration / len(clips), 2),
            'clips_by_type': by_type,
            'clips_by_source': by_source
        }
    
    async def _create_fallback_moments(self, video_duration: float) -> List[Dict[str, Any]]:
        """Create fallback clip moments when AI systems don't find interesting content"""
        fallback_moments = []
        
        # Create clips at regular intervals throughout the video
        clip_count = min(5, max(2, int(video_duration / 30)))  # 1 clip per 30 seconds, 2-5 clips max
        interval = video_duration / (clip_count + 1)
        
        for i in range(clip_count):
            start_time = interval * (i + 1) - (self.default_clip_duration / 2)
            start_time = max(0, start_time)  # Don't start before video begins
            end_time = min(start_time + self.default_clip_duration, video_duration)
            
            fallback_moments.append({
                'start_time': start_time,
                'end_time': end_time,
                'confidence': 0.3,  # Lower confidence for fallback clips
                'source': 'fallback_generator',
                'reason': f'Fallback clip {i+1} - regular interval sampling',
                'type': 'fallback'
            })
        
        logger.info(f"Created {len(fallback_moments)} fallback moments for {video_duration:.1f}s video")
        return fallback_moments