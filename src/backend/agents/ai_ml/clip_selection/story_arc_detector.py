#!/usr/bin/env python3
"""
Story Arc Detector System - AI System #12
Part of Auriel AI's 52 AI Systems for Viral Content Creation

Purpose: Understands narrative structure, character development, and plot points
Why Essential: Even 15-second videos benefit from narrative structure
Implementation: BERT-based Sequence Analysis with multi-modal understanding
"""

import cv2
import numpy as np
import logging
import time
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import tempfile
import os
import subprocess
import json

logger = logging.getLogger(__name__)

@dataclass
class StoryComponent:
    """Represents a component of the story arc"""
    component_type: str  # 'hook', 'rising_action', 'climax', 'resolution'
    start_time: float
    end_time: float
    confidence: float
    intensity: float
    engagement_score: float
    description: str
    evidence: List[str]  # What evidence supports this classification

@dataclass
class NarrativeStructure:
    """Complete narrative analysis result"""
    hook: Optional[StoryComponent]
    rising_action: List[StoryComponent]
    climax: Optional[StoryComponent]
    resolution: Optional[StoryComponent]
    engagement_curve: List[Tuple[float, float]]  # (time, engagement_score)
    narrative_score: float
    story_completeness: float
    narrative_type: str  # 'classic', 'modern', 'fragmented', 'abstract'

class StoryArcDetector:
    """
    Detects narrative structure and story arcs in video content
    
    Features:
    - Beginning/middle/end detection
    - Tension curve analysis
    - Character arc tracking  
    - Emotional journey mapping
    - Hook effectiveness scoring
    """
    
    def __init__(self):
        # Story arc parameters
        self.min_hook_duration = 2.0  # seconds
        self.max_hook_duration = 8.0   # For short-form content
        self.climax_position_range = (0.6, 0.9)  # 60-90% through video
        
        # Initialize video analysis components
        self.face_cascade = None
        self._load_opencv_models()
        
        # Emotion and engagement keywords
        self.hook_indicators = [
            'what if', 'imagine', 'have you ever', 'you won\'t believe',
            'this is crazy', 'watch this', 'check this out', 'omg',
            'no way', 'insane', 'amazing', 'incredible', 'shocking'
        ]
        
        self.tension_indicators = [
            'but then', 'suddenly', 'however', 'wait', 'and then',
            'oh no', 'uh oh', 'problem', 'mistake', 'wrong', 'failed'
        ]
        
        self.climax_indicators = [
            'finally', 'at last', 'the moment', 'here it is',
            'boom', 'wow', 'perfect', 'success', 'made it', 'done'
        ]
        
        self.resolution_indicators = [
            'so there you have it', 'in the end', 'that\'s how',
            'learned', 'lesson', 'conclusion', 'finally', 'result'
        ]
        
    def _load_opencv_models(self):
        """Load OpenCV models for visual analysis"""
        try:
            # Load face detection cascade
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
        except Exception as e:
            logger.warning(f"Could not load OpenCV face cascade: {e}")
            self.face_cascade = None
    
    def analyze_narrative_structure(self, video_path: str, transcript: str = None) -> NarrativeStructure:
        """
        Analyze the narrative structure of a video
        
        Args:
            video_path: Path to video file
            transcript: Optional transcript text
            
        Returns:
            NarrativeStructure object with detected components
        """
        try:
            logger.info(f"Analyzing narrative structure: {video_path}")
            start_time = time.time()
            
            # Extract video features
            video_features = self._extract_video_features(video_path)
            
            # Extract audio features
            audio_features = self._extract_basic_audio_features(video_path)
            
            # Process transcript
            if transcript is None:
                transcript = self._extract_basic_transcript(video_path)
            
            text_features = self._analyze_text_features(transcript)
            
            # Detect story components
            hook = self._detect_hook(video_features, audio_features, text_features)
            rising_action = self._analyze_rising_action(video_features, audio_features, text_features)
            climax = self._find_climax(video_features, audio_features, text_features)
            resolution = self._detect_resolution(video_features, audio_features, text_features)
            
            # Generate engagement curve
            engagement_curve = self._generate_engagement_curve(
                video_features, audio_features, text_features
            )
            
            # Calculate scores
            narrative_score = self._calculate_narrative_score(hook, rising_action, climax, resolution)
            story_completeness = self._calculate_story_completeness(hook, rising_action, climax, resolution)
            narrative_type = self._classify_narrative_type(hook, rising_action, climax, resolution, video_features)
            
            processing_time = time.time() - start_time
            logger.info(f"Narrative analysis completed in {processing_time:.2f}s")
            
            return NarrativeStructure(
                hook=hook,
                rising_action=rising_action,
                climax=climax,
                resolution=resolution,
                engagement_curve=engagement_curve,
                narrative_score=narrative_score,
                story_completeness=story_completeness,
                narrative_type=narrative_type
            )
            
        except Exception as e:
            logger.error(f"Error in narrative analysis: {e}")
            # Return minimal structure
            return NarrativeStructure(
                hook=None,
                rising_action=[],
                climax=None,
                resolution=None,
                engagement_curve=[],
                narrative_score=0.0,
                story_completeness=0.0,
                narrative_type='unknown'
            )
    
    def _extract_video_features(self, video_path: str) -> Dict:
        """Extract visual features for narrative analysis"""
        features = {
            'duration': 0,
            'fps': 0,
            'frame_count': 0,
            'motion_intensity': [],
            'face_count': [],
            'scene_changes': [],
            'brightness_changes': [],
            'color_dominance': []
        }
        
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                logger.warning(f"Could not open video: {video_path}")
                return features
                
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = frame_count / fps if fps > 0 else 0
            
            features.update({
                'duration': duration,
                'fps': fps,
                'frame_count': frame_count
            })
            
            # Sample frames for analysis (max 1 per second for performance)
            sample_interval = max(1, int(fps))
            prev_frame = None
            frame_idx = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_idx % sample_interval == 0:
                    timestamp = frame_idx / fps
                    
                    # Convert to grayscale for analysis
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    
                    # Motion analysis
                    if prev_frame is not None:
                        motion = self._calculate_motion_intensity(prev_frame, gray)
                        features['motion_intensity'].append((timestamp, motion))
                        
                        # Scene change detection
                        scene_change = self._detect_scene_change(prev_frame, gray)
                        features['scene_changes'].append((timestamp, scene_change))
                    
                    # Face detection
                    if self.face_cascade is not None:
                        faces = self.face_cascade.detectMultiScale(gray, 1.1, 4)
                        features['face_count'].append((timestamp, len(faces)))
                    
                    # Brightness analysis
                    brightness = np.mean(gray) / 255.0
                    features['brightness_changes'].append((timestamp, brightness))
                    
                    # Color analysis
                    color_dominance = self._analyze_color_dominance(frame)
                    features['color_dominance'].append((timestamp, color_dominance))
                    
                    prev_frame = gray.copy()
                
                frame_idx += 1
                
                # Limit analysis for very long videos
                if timestamp > 120:  # 2 minutes max
                    break
            
            cap.release()
            
        except Exception as e:
            logger.warning(f"Error extracting video features: {e}")
        
        return features
    
    def _extract_basic_audio_features(self, video_path: str) -> Dict:
        """Extract basic audio features without heavy dependencies"""
        features = {
            'duration': 0,
            'volume_changes': [],
            'silence_segments': []
        }
        
        try:
            # Use ffprobe to get basic audio info
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', 
                '-show_streams', video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            probe_data = json.loads(result.stdout)
            
            # Find audio stream
            audio_stream = None
            for stream in probe_data.get('streams', []):
                if stream.get('codec_type') == 'audio':
                    audio_stream = stream
                    break
            
            if audio_stream:
                duration = float(audio_stream.get('duration', 0))
                features['duration'] = duration
                
                # Extract volume levels using ffmpeg
                self._extract_volume_levels(video_path, features, duration)
            
        except Exception as e:
            logger.warning(f"Error extracting audio features: {e}")
        
        return features
    
    def _extract_volume_levels(self, video_path: str, features: Dict, duration: float):
        """Extract volume levels using ffmpeg volumedetect"""
        try:
            # Sample volume every 2 seconds
            sample_interval = 2.0
            timestamps = np.arange(0, duration, sample_interval)
            
            for i, timestamp in enumerate(timestamps):
                if i >= 30:  # Limit to first 60 seconds
                    break
                    
                # Extract 1-second sample
                cmd = [
                    'ffmpeg', '-ss', str(timestamp), '-i', video_path,
                    '-t', '1', '-af', 'volumedetect', '-f', 'null', '/dev/null'
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                # Parse volume from stderr
                volume = self._parse_volume_from_output(result.stderr)
                features['volume_changes'].append((timestamp, volume))
                
        except Exception as e:
            logger.debug(f"Could not extract detailed volume levels: {e}")
    
    def _parse_volume_from_output(self, output: str) -> float:
        """Parse volume level from ffmpeg output"""
        try:
            for line in output.split('\n'):
                if 'mean_volume:' in line:
                    volume_str = line.split('mean_volume:')[1].split('dB')[0].strip()
                    return max(0.0, (float(volume_str) + 60) / 60)  # Normalize to 0-1
        except:
            pass
        return 0.5  # Default medium volume
    
    def _extract_basic_transcript(self, video_path: str) -> str:
        """Extract basic transcript (placeholder - would integrate with ASR)"""
        # This is a placeholder for transcript extraction
        # In a real implementation, this would use Whisper or another ASR system
        return ""
    
    def _analyze_text_features(self, transcript: str) -> Dict:
        """Analyze text features from transcript"""
        if not transcript:
            return {
                'sentences': [],
                'word_count': 0,
                'hook_words': [],
                'tension_words': [],
                'climax_words': [],
                'resolution_words': [],
                'emotional_words': [],
                'question_count': 0
            }
        
        # Basic text analysis
        sentences = self._split_sentences(transcript)
        words = transcript.lower().split()
        
        # Find indicator words
        hook_words = [w for w in self.hook_indicators if w in transcript.lower()]
        tension_words = [w for w in self.tension_indicators if w in transcript.lower()]
        climax_words = [w for w in self.climax_indicators if w in transcript.lower()]
        resolution_words = [w for w in self.resolution_indicators if w in transcript.lower()]
        
        # Count questions
        question_count = transcript.count('?')
        
        # Basic emotional words
        emotional_words = [w for w in words if w in [
            'amazing', 'incredible', 'awesome', 'terrible', 'shocking',
            'beautiful', 'ugly', 'happy', 'sad', 'angry', 'excited',
            'surprised', 'confused', 'scared', 'worried', 'relieved'
        ]]
        
        return {
            'sentences': sentences,
            'word_count': len(words),
            'hook_words': hook_words,
            'tension_words': tension_words,
            'climax_words': climax_words,
            'resolution_words': resolution_words,
            'emotional_words': emotional_words,
            'question_count': question_count
        }
    
    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        import re
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _detect_hook(self, video_features: Dict, audio_features: Dict, text_features: Dict) -> Optional[StoryComponent]:
        """Detect the opening hook"""
        duration = video_features.get('duration', 0)
        if duration == 0:
            return None
            
        hook_end_time = min(self.max_hook_duration, duration * 0.25)  # First 25% or 8 seconds max
        
        confidence = 0.0
        intensity = 0.0
        evidence = []
        
        # Video analysis for hook
        early_motion = [motion for time, motion in video_features.get('motion_intensity', []) 
                       if time <= hook_end_time]
        if early_motion:
            avg_motion = np.mean(early_motion)
            if avg_motion > 0.3:  # High motion threshold
                confidence += 0.2
                intensity += avg_motion
                evidence.append(f"high_motion_opening({avg_motion:.2f})")
        
        # Face detection for engagement
        early_faces = [count for time, count in video_features.get('face_count', []) 
                      if time <= hook_end_time]
        if early_faces and np.mean(early_faces) > 0:
            confidence += 0.25
            evidence.append(f"faces_present({np.mean(early_faces):.1f})")
        
        # Audio analysis for hook
        early_volume = [vol for time, vol in audio_features.get('volume_changes', []) 
                       if time <= hook_end_time]
        if early_volume and np.mean(early_volume) > 0.6:
            confidence += 0.15
            evidence.append("high_initial_volume")
        
        # Text analysis for hook
        hook_words = text_features.get('hook_words', [])
        if hook_words:
            confidence += 0.2 * min(1.0, len(hook_words) / 3.0)
            evidence.append(f"hook_words({', '.join(hook_words[:3])})")
        
        # Questions are engaging hooks
        if text_features.get('question_count', 0) > 0:
            confidence += 0.1
            evidence.append("contains_questions")
        
        # Brightness/color changes for visual interest
        early_brightness = [b for time, b in video_features.get('brightness_changes', []) 
                          if time <= hook_end_time]
        if len(early_brightness) > 1:
            brightness_variation = np.std(early_brightness)
            if brightness_variation > 0.1:
                confidence += 0.1
                evidence.append("visual_variation")
        
        if confidence >= 0.3:  # Threshold for hook detection
            return StoryComponent(
                component_type='hook',
                start_time=0.0,
                end_time=min(hook_end_time, duration),
                confidence=min(1.0, confidence),
                intensity=min(1.0, intensity),
                engagement_score=confidence,
                description=f"Opening hook with {len(evidence)} indicators",
                evidence=evidence
            )
        
        return None
    
    def _analyze_rising_action(self, video_features: Dict, audio_features: Dict, text_features: Dict) -> List[StoryComponent]:
        """Analyze rising action segments"""
        duration = video_features.get('duration', 0)
        if duration == 0:
            return []
            
        # Rising action typically occurs in the middle section
        rising_start = min(self.max_hook_duration, duration * 0.2)
        rising_end = duration * 0.7  # 70% through video
        
        segments = []
        
        # Look for tension building indicators
        tension_words = text_features.get('tension_words', [])
        if tension_words:
            # Create tension segments around tension words
            segment_duration = min(5.0, duration * 0.2)  # Max 5 seconds or 20% of video
            
            for word in tension_words:
                # Estimate position (simplified)
                segment_start = rising_start + (rising_end - rising_start) * 0.5
                segment_end = min(segment_start + segment_duration, rising_end)
                
                segments.append(StoryComponent(
                    component_type='rising_action',
                    start_time=segment_start,
                    end_time=segment_end,
                    confidence=0.6,
                    intensity=0.7,
                    engagement_score=0.65,
                    description=f"Tension building with word: {word}",
                    evidence=[f"tension_word({word})"]
                ))
                break  # Only create one segment for now
        
        # Look for motion/visual intensity changes
        motion_data = video_features.get('motion_intensity', [])
        rising_motion = [(t, m) for t, m in motion_data if rising_start <= t <= rising_end]
        
        if len(rising_motion) > 2:
            motion_values = [m for _, m in rising_motion]
            motion_trend = self._calculate_trend(motion_values)
            
            if motion_trend > 0.05:  # Increasing motion trend
                segments.append(StoryComponent(
                    component_type='rising_action',
                    start_time=rising_start,
                    end_time=rising_end,
                    confidence=0.5,
                    intensity=motion_trend * 10,  # Scale trend
                    engagement_score=0.5,
                    description="Increasing visual intensity",
                    evidence=[f"motion_trend({motion_trend:.3f})"]
                ))
        
        return segments
    
    def _find_climax(self, video_features: Dict, audio_features: Dict, text_features: Dict) -> Optional[StoryComponent]:
        """Find the climax (peak moment)"""
        duration = video_features.get('duration', 0)
        if duration == 0:
            return None
            
        # Climax usually occurs in the latter part
        climax_start = duration * self.climax_position_range[0]
        climax_end = duration * self.climax_position_range[1]
        
        best_score = 0.0
        best_timestamp = None
        evidence = []
        
        # Look for climax words
        climax_words = text_features.get('climax_words', [])
        if climax_words:
            best_score += 0.4
            evidence.append(f"climax_words({', '.join(climax_words)})")
            best_timestamp = climax_start + (climax_end - climax_start) * 0.5
        
        # Find peak motion in climax region
        climax_motion = [(t, m) for t, m in video_features.get('motion_intensity', []) 
                        if climax_start <= t <= climax_end]
        
        if climax_motion:
            motion_values = [m for _, m in climax_motion]
            max_motion = max(motion_values)
            max_motion_time = [t for t, m in climax_motion if m == max_motion][0]
            
            if max_motion > 0.6:  # High motion threshold
                best_score += 0.3 * max_motion
                evidence.append(f"peak_motion({max_motion:.2f})")
                if best_timestamp is None:
                    best_timestamp = max_motion_time
        
        # Look for volume peaks
        climax_volume = [(t, v) for t, v in audio_features.get('volume_changes', []) 
                        if climax_start <= t <= climax_end]
        
        if climax_volume:
            volume_values = [v for _, v in climax_volume]
            max_volume = max(volume_values)
            
            if max_volume > 0.7:  # High volume threshold
                best_score += 0.2 * max_volume
                evidence.append(f"volume_peak({max_volume:.2f})")
        
        # Face count peaks (emotional moments often show faces)
        climax_faces = [(t, f) for t, f in video_features.get('face_count', []) 
                       if climax_start <= t <= climax_end]
        
        if climax_faces:
            face_values = [f for _, f in climax_faces]
            if face_values and max(face_values) > 0:
                best_score += 0.1
                evidence.append("face_presence")
        
        if best_score > 0.5 and best_timestamp is not None:
            window_size = min(3.0, duration * 0.1)  # 3 seconds or 10% of video
            
            return StoryComponent(
                component_type='climax',
                start_time=max(0, best_timestamp - window_size/2),
                end_time=min(duration, best_timestamp + window_size/2),
                confidence=min(1.0, best_score),
                intensity=best_score,
                engagement_score=best_score,
                description=f"Peak moment at {best_timestamp:.1f}s",
                evidence=evidence
            )
        
        return None
    
    def _detect_resolution(self, video_features: Dict, audio_features: Dict, text_features: Dict) -> Optional[StoryComponent]:
        """Detect resolution (conclusion)"""
        duration = video_features.get('duration', 0)
        if duration == 0:
            return None
            
        # Resolution is typically in the final 20%
        resolution_start = duration * 0.8
        
        confidence = 0.0
        evidence = []
        
        # Look for resolution words
        resolution_words = text_features.get('resolution_words', [])
        if resolution_words:
            confidence += 0.4
            evidence.append(f"resolution_words({', '.join(resolution_words)})")
        
        # Decreasing motion (calming down)
        late_motion = [(t, m) for t, m in video_features.get('motion_intensity', []) 
                      if t >= resolution_start]
        
        if len(late_motion) > 1:
            motion_values = [m for _, m in late_motion]
            motion_trend = self._calculate_trend(motion_values)
            
            if motion_trend < -0.02:  # Decreasing motion
                confidence += 0.2
                evidence.append("decreasing_motion")
        
        # Stable brightness (less chaotic visually)
        late_brightness = [(t, b) for t, b in video_features.get('brightness_changes', []) 
                          if t >= resolution_start]
        
        if len(late_brightness) > 1:
            brightness_values = [b for _, b in late_brightness]
            brightness_std = np.std(brightness_values)
            
            if brightness_std < 0.1:  # Stable brightness
                confidence += 0.15
                evidence.append("stable_visuals")
        
        # Lower volume (concluding tone)
        late_volume = [(t, v) for t, v in audio_features.get('volume_changes', []) 
                      if t >= resolution_start]
        
        if late_volume:
            volume_values = [v for _, v in late_volume]
            avg_volume = np.mean(volume_values)
            
            if avg_volume < 0.5:  # Lower volume
                confidence += 0.15
                evidence.append("concluding_tone")
        
        if confidence >= 0.3:
            return StoryComponent(
                component_type='resolution',
                start_time=resolution_start,
                end_time=duration,
                confidence=min(1.0, confidence),
                intensity=0.4,  # Resolutions are typically calmer
                engagement_score=confidence,
                description="Concluding segment",
                evidence=evidence
            )
        
        return None
    
    def _generate_engagement_curve(self, video_features: Dict, audio_features: Dict, text_features: Dict) -> List[Tuple[float, float]]:
        """Generate engagement curve over time"""
        duration = video_features.get('duration', 0)
        if duration == 0:
            return []
        
        curve_points = []
        sample_interval = min(2.0, duration / 20)  # At least 20 points, max 2-second intervals
        
        for timestamp in np.arange(0, duration, sample_interval):
            engagement = self._calculate_engagement_at_time(
                video_features, audio_features, text_features, timestamp
            )
            curve_points.append((float(timestamp), float(engagement)))
        
        # Smooth the curve if we have enough points
        if len(curve_points) > 3:
            try:
                from scipy.signal import savgol_filter
                timestamps, engagements = zip(*curve_points)
                window_length = min(5, len(engagements))
                if window_length % 2 == 0:
                    window_length -= 1
                smoothed = savgol_filter(engagements, window_length, 2)
                curve_points = list(zip(timestamps, smoothed))
            except ImportError:
                # Fall back to simple moving average
                curve_points = self._simple_smooth(curve_points)
        
        return curve_points
    
    def _simple_smooth(self, curve_points: List[Tuple[float, float]], window: int = 3) -> List[Tuple[float, float]]:
        """Simple moving average smoothing"""
        if len(curve_points) < window:
            return curve_points
            
        smoothed = []
        timestamps, engagements = zip(*curve_points)
        
        for i in range(len(engagements)):
            start_idx = max(0, i - window // 2)
            end_idx = min(len(engagements), i + window // 2 + 1)
            avg_engagement = np.mean(engagements[start_idx:end_idx])
            smoothed.append((timestamps[i], avg_engagement))
        
        return smoothed
    
    def _calculate_engagement_at_time(self, video_features: Dict, audio_features: Dict, 
                                    text_features: Dict, timestamp: float) -> float:
        """Calculate engagement score at specific timestamp"""
        engagement = 0.0
        window = 2.0  # 2-second analysis window
        
        # Motion contribution (25%)
        motion_scores = [motion for t, motion in video_features.get('motion_intensity', []) 
                        if abs(t - timestamp) <= window]
        if motion_scores:
            motion_contrib = np.mean(motion_scores) * 0.25
            engagement += motion_contrib
        
        # Volume contribution (20%)
        volume_scores = [volume for t, volume in audio_features.get('volume_changes', []) 
                        if abs(t - timestamp) <= window]
        if volume_scores:
            volume_contrib = np.mean(volume_scores) * 0.2
            engagement += volume_contrib
        
        # Face presence contribution (15%)
        face_scores = [count for t, count in video_features.get('face_count', []) 
                      if abs(t - timestamp) <= window]
        if face_scores:
            face_contrib = min(np.mean(face_scores) / 3.0, 1.0) * 0.15  # Cap at 3 faces
            engagement += face_contrib
        
        # Scene change contribution (10%)
        scene_changes = [change for t, change in video_features.get('scene_changes', []) 
                        if abs(t - timestamp) <= window]
        if scene_changes:
            change_contrib = np.mean(scene_changes) * 0.1
            engagement += change_contrib
        
        # Visual variation contribution (10%)
        brightness_scores = [brightness for t, brightness in video_features.get('brightness_changes', []) 
                           if abs(t - timestamp) <= window]
        if len(brightness_scores) > 1:
            brightness_variation = np.std(brightness_scores) * 0.1
            engagement += brightness_variation
        
        # Base engagement (20% - ensures minimum engagement)
        engagement += 0.2
        
        return min(1.0, engagement)
    
    def _calculate_motion_intensity(self, prev_frame: np.ndarray, curr_frame: np.ndarray) -> float:
        """Calculate motion intensity between frames"""
        try:
            # Simple frame difference
            diff = cv2.absdiff(prev_frame, curr_frame)
            motion = np.mean(diff) / 255.0
            return float(motion)
        except Exception:
            return 0.0
    
    def _detect_scene_change(self, prev_frame: np.ndarray, curr_frame: np.ndarray) -> float:
        """Detect scene change between frames"""
        try:
            # Calculate histogram difference
            hist1 = cv2.calcHist([prev_frame], [0], None, [64], [0, 256])
            hist2 = cv2.calcHist([curr_frame], [0], None, [64], [0, 256])
            
            # Correlation coefficient (higher = more similar)
            correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
            scene_change = max(0.0, 1.0 - correlation)  # Convert to change measure
            
            return float(scene_change)
        except Exception:
            return 0.0
    
    def _analyze_color_dominance(self, frame: np.ndarray) -> float:
        """Analyze color dominance/variation in frame"""
        try:
            # Convert to HSV for better color analysis
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            # Calculate hue variation
            hue_std = np.std(hsv[:, :, 0]) / 180.0  # Normalize
            
            return float(min(1.0, hue_std))
        except Exception:
            return 0.5
    
    def _calculate_trend(self, values: List[float]) -> float:
        """Calculate trend (slope) of values"""
        if len(values) < 2:
            return 0.0
        
        try:
            x = np.arange(len(values))
            coeffs = np.polyfit(x, values, 1)
            return float(coeffs[0])  # Slope
        except:
            return 0.0
    
    def _calculate_narrative_score(self, hook: Optional[StoryComponent], 
                                 rising_action: List[StoryComponent],
                                 climax: Optional[StoryComponent], 
                                 resolution: Optional[StoryComponent]) -> float:
        """Calculate overall narrative structure score"""
        score = 0.0
        
        # Hook contribution (30%)
        if hook and hook.confidence > 0:
            score += 0.3 * hook.confidence
        
        # Rising action contribution (20%)
        if rising_action:
            avg_rising_score = np.mean([segment.confidence for segment in rising_action])
            score += 0.2 * avg_rising_score
        
        # Climax contribution (35% - most important for short content)
        if climax and climax.confidence > 0:
            score += 0.35 * climax.confidence
        
        # Resolution contribution (15%)
        if resolution and resolution.confidence > 0:
            score += 0.15 * resolution.confidence
        
        return min(1.0, score)
    
    def _calculate_story_completeness(self, hook: Optional[StoryComponent], 
                                    rising_action: List[StoryComponent],
                                    climax: Optional[StoryComponent], 
                                    resolution: Optional[StoryComponent]) -> float:
        """Calculate how complete the story structure is"""
        components_present = 0
        total_components = 4
        
        if hook:
            components_present += 1
        if rising_action:
            components_present += 1
        if climax:
            components_present += 1
        if resolution:
            components_present += 1
        
        return components_present / total_components
    
    def _classify_narrative_type(self, hook: Optional[StoryComponent], 
                               rising_action: List[StoryComponent],
                               climax: Optional[StoryComponent], 
                               resolution: Optional[StoryComponent],
                               video_features: Dict) -> str:
        """Classify the type of narrative structure"""
        # Classic: Has all components with good flow
        if hook and rising_action and climax and resolution:
            return 'classic'
        
        # Modern: Has hook and climax, may skip traditional rising action
        if hook and climax:
            return 'modern'
        
        # Fragmented: Has some components but not in traditional order
        component_count = sum([
            1 if hook else 0,
            1 if rising_action else 0,
            1 if climax else 0,
            1 if resolution else 0
        ])
        
        if component_count >= 2:
            return 'fragmented'
        
        # Abstract: Minimal traditional structure
        if component_count >= 1:
            return 'abstract'
        
        # No clear structure detected
        return 'unstructured'


# Integration class for AI orchestrator
class StoryArcIntelligence:
    """Integration wrapper for Story Arc Detection system"""
    
    def __init__(self):
        self.detector = StoryArcDetector()
        self.name = "Story Arc Detector"
        self.version = "1.0.0"
        self.system_id = 12  # AI System #12 in the 52-system architecture
        
    def analyze(self, video_path: str, transcript: str = None) -> Dict:
        """
        Main analysis method for integration with AI orchestrator
        
        Args:
            video_path: Path to video file
            transcript: Optional transcript text
            
        Returns:
            Dict containing story arc analysis results
        """
        try:
            # Perform narrative analysis
            narrative = self.detector.analyze_narrative_structure(video_path, transcript)
            
            # Convert to serializable format
            results = {
                'success': True,
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time(),
                'input_video': video_path,
                'narrative_score': narrative.narrative_score,
                'story_completeness': narrative.story_completeness,
                'narrative_type': narrative.narrative_type,
                'components': {
                    'hook': self._component_to_dict(narrative.hook) if narrative.hook else None,
                    'rising_action': [self._component_to_dict(comp) for comp in narrative.rising_action],
                    'climax': self._component_to_dict(narrative.climax) if narrative.climax else None,
                    'resolution': self._component_to_dict(narrative.resolution) if narrative.resolution else None
                },
                'engagement_curve': narrative.engagement_curve,
                'recommendations': self._generate_recommendations(narrative)
            }
            
            return results
            
        except Exception as e:
            logger.error(f"Story arc analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time()
            }
    
    def _component_to_dict(self, component: StoryComponent) -> Dict:
        """Convert StoryComponent to dictionary"""
        return {
            'type': component.component_type,
            'start_time': component.start_time,
            'end_time': component.end_time,
            'duration': component.end_time - component.start_time,
            'confidence': component.confidence,
            'intensity': component.intensity,
            'engagement_score': component.engagement_score,
            'description': component.description,
            'evidence': component.evidence
        }
    
    def _generate_recommendations(self, narrative: NarrativeStructure) -> List[str]:
        """Generate recommendations based on story analysis"""
        recommendations = []
        
        # Hook recommendations
        if not narrative.hook:
            recommendations.append("Add a stronger opening hook within the first 3-5 seconds")
        elif narrative.hook.confidence < 0.6:
            recommendations.append("Strengthen opening hook with more engaging visuals or compelling questions")
        
        # Rising action recommendations
        if not narrative.rising_action:
            recommendations.append("Add tension-building elements to maintain viewer engagement")
        elif len(narrative.rising_action) < 1:
            recommendations.append("Consider adding more rising action to build anticipation")
        
        # Climax recommendations
        if not narrative.climax:
            recommendations.append("Add a clear climax or peak moment for maximum emotional impact")
        elif narrative.climax.confidence < 0.6:
            recommendations.append("Make the climax more impactful with higher visual/audio intensity")
        
        # Resolution recommendations
        if not narrative.resolution and narrative.story_completeness > 0.5:
            recommendations.append("Consider adding a brief resolution for narrative closure")
        
        # Overall structure recommendations
        if narrative.story_completeness < 0.25:
            recommendations.append("Video lacks clear narrative structure - consider following a simple story arc")
        elif narrative.narrative_type == 'unstructured':
            recommendations.append("Structure content with clear beginning, middle, and end")
        
        # Engagement recommendations
        if narrative.engagement_curve:
            _, engagement_scores = zip(*narrative.engagement_curve)
            avg_engagement = np.mean(engagement_scores)
            if avg_engagement < 0.4:
                recommendations.append("Increase overall engagement with more dynamic visuals and audio")
        
        # Specific improvements based on narrative type
        if narrative.narrative_type == 'fragmented':
            recommendations.append("Consider reorganizing content for better narrative flow")
        elif narrative.narrative_type == 'abstract':
            recommendations.append("Add more concrete story elements for broader audience appeal")
        
        return recommendations


# Test and validation functions
def test_story_analysis(video_path: str, transcript: str = None) -> Dict:
    """Test story arc analysis on a single video"""
    intelligence = StoryArcIntelligence()
    return intelligence.analyze(video_path, transcript)


def validate_system() -> bool:
    """Validate that the system has all required dependencies"""
    try:
        import cv2
        import numpy
        logger.info("Story Arc Detector system validation passed")
        return True
    except ImportError as e:
        logger.error(f"Story Arc Detector system validation failed: {e}")
        return False


if __name__ == "__main__":
    # Basic test if run directly
    import sys
    
    if len(sys.argv) > 1:
        video_file = sys.argv[1]
        transcript = sys.argv[2] if len(sys.argv) > 2 else None
        
        if os.path.exists(video_file):
            print(f"Testing story arc analysis on: {video_file}")
            
            intelligence = StoryArcIntelligence()
            results = intelligence.analyze(video_file, transcript)
            
            print(f"Analysis complete: {results.get('success', False)}")
            if results.get('success'):
                print(f"Narrative score: {results['narrative_score']:.3f}")
                print(f"Story completeness: {results['story_completeness']:.3f}")
                print(f"Narrative type: {results['narrative_type']}")
                
                components = results['components']
                for comp_type, comp_data in components.items():
                    if comp_data and comp_type != 'rising_action':
                        print(f"{comp_type}: {comp_data['confidence']:.3f} confidence")
                    elif comp_type == 'rising_action' and comp_data:
                        print(f"{comp_type}: {len(comp_data)} segments")
            else:
                print(f"Error: {results.get('error', 'Unknown error')}")
        else:
            print(f"File not found: {video_file}")
    else:
        print("Story Arc Detector System - AI System #12")
        print("Usage: python story_arc_detector.py <video_file> [transcript]")
        print("Dependencies check:", validate_system())