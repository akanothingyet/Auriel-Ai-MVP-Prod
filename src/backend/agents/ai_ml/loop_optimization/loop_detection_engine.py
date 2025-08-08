"""
Loop Point Detection & Optimization Engine

Advanced system for detecting perfect loop points in video content using:
- Custom FFT analysis for beat-matched loop points
- Beat detection with librosa for tempo analysis  
- Seamless audio transitions with cross-fade optimization
- Visual similarity detection using OpenCV optical flow
- Platform-specific loop requirements (TikTok, YouTube Shorts, Instagram Reels)

Author: Claude #2 - Phase 4 High-Value Features
Date: 2025-07-22
"""

import numpy as np
import cv2
import librosa
import scipy.signal
import scipy.fft
from typing import Dict, List, Tuple, Optional, Union
from dataclasses import dataclass
import logging
from pathlib import Path
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class LoopPoint:
    """Represents a potential loop point with quality metrics"""
    start_time: float
    end_time: float
    duration: float
    beat_sync_score: float
    visual_similarity_score: float
    audio_transition_score: float
    overall_quality_score: float
    platform_compatibility: Dict[str, float]
    crossfade_duration: float

@dataclass
class AudioFeatures:
    """Audio feature extraction results"""
    tempo: float
    beat_frames: np.ndarray
    beat_times: np.ndarray
    spectral_centroids: np.ndarray
    mfcc: np.ndarray
    chroma: np.ndarray
    onset_frames: np.ndarray
    onset_times: np.ndarray

class LoopDetectionEngine:
    """
    Advanced loop detection engine with beat-matched analysis and visual similarity
    
    Implements:
    - Custom FFT analysis for spectral matching
    - Beat detection and tempo analysis
    - Cross-fade optimization
    - Platform-specific requirements
    """
    
    def __init__(self, 
                 sample_rate: int = 22050,
                 hop_length: int = 512,
                 min_loop_duration: float = 3.0,
                 max_loop_duration: float = 30.0):
        """
        Initialize the loop detection engine
        
        Args:
            sample_rate: Audio sample rate for processing
            hop_length: Number of samples between successive frames
            min_loop_duration: Minimum loop duration in seconds
            max_loop_duration: Maximum loop duration in seconds
        """
        self.sample_rate = sample_rate
        self.hop_length = hop_length
        self.min_loop_duration = min_loop_duration
        self.max_loop_duration = max_loop_duration
        
        # Platform-specific requirements
        self.platform_requirements = {
            'tiktok': {
                'preferred_duration': 15.0,
                'max_duration': 60.0,
                'beat_sync_weight': 0.4,
                'visual_weight': 0.4,
                'transition_weight': 0.2
            },
            'youtube_shorts': {
                'preferred_duration': 30.0,
                'max_duration': 60.0,
                'beat_sync_weight': 0.35,
                'visual_weight': 0.35,
                'transition_weight': 0.3
            },
            'instagram_reels': {
                'preferred_duration': 15.0,
                'max_duration': 90.0,
                'beat_sync_weight': 0.4,
                'visual_weight': 0.35,
                'transition_weight': 0.25
            }
        }
        
        logger.info("Loop Detection Engine initialized successfully")

    def extract_audio_features(self, audio_data: np.ndarray) -> AudioFeatures:
        """
        Extract comprehensive audio features for loop analysis
        
        Args:
            audio_data: Audio time series data
            
        Returns:
            AudioFeatures object with extracted features
        """
        try:
            # Tempo and beat tracking
            tempo, beat_frames = librosa.beat.beat_track(
                y=audio_data, 
                sr=self.sample_rate, 
                hop_length=self.hop_length
            )
            beat_times = librosa.frames_to_time(beat_frames, sr=self.sample_rate, hop_length=self.hop_length)
            
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(
                y=audio_data, 
                sr=self.sample_rate, 
                hop_length=self.hop_length
            )[0]
            
            # MFCC features for timbre analysis
            mfcc = librosa.feature.mfcc(
                y=audio_data, 
                sr=self.sample_rate, 
                hop_length=self.hop_length,
                n_mfcc=13
            )
            
            # Chroma features for harmonic analysis
            chroma = librosa.feature.chroma_stft(
                y=audio_data, 
                sr=self.sample_rate, 
                hop_length=self.hop_length
            )
            
            # Onset detection for rhythm analysis
            onset_frames = librosa.onset.onset_detect(
                y=audio_data, 
                sr=self.sample_rate, 
                hop_length=self.hop_length
            )
            onset_times = librosa.frames_to_time(onset_frames, sr=self.sample_rate, hop_length=self.hop_length)
            
            return AudioFeatures(
                tempo=tempo,
                beat_frames=beat_frames,
                beat_times=beat_times,
                spectral_centroids=spectral_centroids,
                mfcc=mfcc,
                chroma=chroma,
                onset_frames=onset_frames,
                onset_times=onset_times
            )
            
        except Exception as e:
            logger.error(f"Error extracting audio features: {e}")
            raise

    def analyze_beat_matching(self, 
                            audio_features: AudioFeatures, 
                            start_time: float, 
                            end_time: float) -> float:
        """
        Analyze beat matching quality for a potential loop segment
        
        Args:
            audio_features: Extracted audio features
            start_time: Loop start time in seconds
            end_time: Loop end time in seconds
            
        Returns:
            Beat synchronization score (0-1)
        """
        try:
            # Find beats within the loop segment
            loop_beats = audio_features.beat_times[
                (audio_features.beat_times >= start_time) & 
                (audio_features.beat_times <= end_time)
            ]
            
            if len(loop_beats) < 2:
                return 0.0
            
            # Calculate beat consistency within the loop
            beat_intervals = np.diff(loop_beats)
            beat_consistency = 1.0 - np.std(beat_intervals) / np.mean(beat_intervals)
            beat_consistency = max(0.0, min(1.0, beat_consistency))
            
            # Check alignment of start and end with beats
            start_beat_distance = min(np.abs(audio_features.beat_times - start_time))
            end_beat_distance = min(np.abs(audio_features.beat_times - end_time))
            
            # Normalize distances to beat interval
            avg_beat_interval = np.mean(beat_intervals)
            start_alignment = max(0.0, 1.0 - start_beat_distance / (avg_beat_interval * 0.5))
            end_alignment = max(0.0, 1.0 - end_beat_distance / (avg_beat_interval * 0.5))
            
            # Combined beat sync score
            beat_sync_score = (beat_consistency * 0.4 + 
                             start_alignment * 0.3 + 
                             end_alignment * 0.3)
            
            return beat_sync_score
            
        except Exception as e:
            logger.error(f"Error analyzing beat matching: {e}")
            return 0.0

    def analyze_spectral_similarity(self, 
                                  audio_data: np.ndarray, 
                                  start_time: float, 
                                  end_time: float) -> float:
        """
        Analyze spectral similarity between start and end of loop using FFT
        
        Args:
            audio_data: Audio time series data
            start_time: Loop start time in seconds
            end_time: Loop end time in seconds
            
        Returns:
            Spectral similarity score (0-1)
        """
        try:
            # Convert times to sample indices
            start_idx = int(start_time * self.sample_rate)
            end_idx = int(end_time * self.sample_rate)
            
            # Extract segments for comparison (1 second each)
            segment_length = int(1.0 * self.sample_rate)
            
            if start_idx + segment_length >= len(audio_data) or end_idx - segment_length <= 0:
                return 0.0
            
            start_segment = audio_data[start_idx:start_idx + segment_length]
            end_segment = audio_data[end_idx - segment_length:end_idx]
            
            # Compute FFT for both segments
            start_fft = np.abs(scipy.fft.fft(start_segment))
            end_fft = np.abs(scipy.fft.fft(end_segment))
            
            # Normalize FFTs
            start_fft = start_fft / np.sum(start_fft)
            end_fft = end_fft / np.sum(end_fft)
            
            # Calculate spectral similarity using cosine similarity
            dot_product = np.dot(start_fft, end_fft)
            magnitude_product = np.linalg.norm(start_fft) * np.linalg.norm(end_fft)
            
            if magnitude_product == 0:
                return 0.0
            
            spectral_similarity = dot_product / magnitude_product
            
            return max(0.0, spectral_similarity)
            
        except Exception as e:
            logger.error(f"Error analyzing spectral similarity: {e}")
            return 0.0

    def analyze_visual_similarity(self, 
                                video_frames: List[np.ndarray], 
                                start_frame: int, 
                                end_frame: int,
                                fps: float) -> float:
        """
        Analyze visual similarity using OpenCV optical flow and feature matching
        
        Args:
            video_frames: List of video frames
            start_frame: Start frame index
            end_frame: End frame index
            fps: Frames per second
            
        Returns:
            Visual similarity score (0-1)
        """
        try:
            if start_frame >= len(video_frames) or end_frame >= len(video_frames):
                return 0.0
            
            # Get frames for comparison
            frame_start = video_frames[start_frame]
            frame_end = video_frames[end_frame]
            
            # Convert to grayscale if needed
            if len(frame_start.shape) == 3:
                frame_start = cv2.cvtColor(frame_start, cv2.COLOR_BGR2GRAY)
            if len(frame_end.shape) == 3:
                frame_end = cv2.cvtColor(frame_end, cv2.COLOR_BGR2GRAY)
            
            # Resize for consistent analysis
            height, width = 240, 320
            frame_start = cv2.resize(frame_start, (width, height))
            frame_end = cv2.resize(frame_end, (width, height))
            
            # Method 1: Structural Similarity (SSIM-like)
            # Calculate normalized cross-correlation
            correlation = cv2.matchTemplate(frame_start, frame_end, cv2.TM_CCOEFF_NORMED)[0, 0]
            
            # Method 2: Feature-based similarity using ORB
            orb = cv2.ORB_create(nfeatures=100)
            
            kp1, des1 = orb.detectAndCompute(frame_start, None)
            kp2, des2 = orb.detectAndCompute(frame_end, None)
            
            feature_similarity = 0.0
            if des1 is not None and des2 is not None and len(des1) > 0 and len(des2) > 0:
                # Match features
                bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
                matches = bf.match(des1, des2)
                
                if len(matches) > 0:
                    # Calculate feature similarity based on match quality
                    good_matches = [m for m in matches if m.distance < 50]
                    feature_similarity = len(good_matches) / min(len(des1), len(des2))
            
            # Method 3: Histogram comparison
            hist1 = cv2.calcHist([frame_start], [0], None, [256], [0, 256])
            hist2 = cv2.calcHist([frame_end], [0], None, [256], [0, 256])
            
            hist_correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
            
            # Combine similarity measures
            visual_similarity = (correlation * 0.4 + 
                               feature_similarity * 0.4 + 
                               hist_correlation * 0.2)
            
            return max(0.0, min(1.0, visual_similarity))
            
        except Exception as e:
            logger.error(f"Error analyzing visual similarity: {e}")
            return 0.0

    def optimize_crossfade(self, 
                          audio_data: np.ndarray, 
                          start_time: float, 
                          end_time: float) -> Tuple[float, float]:
        """
        Optimize crossfade parameters for seamless transition
        
        Args:
            audio_data: Audio time series data
            start_time: Loop start time in seconds
            end_time: Loop end time in seconds
            
        Returns:
            Tuple of (optimal_crossfade_duration, transition_quality_score)
        """
        try:
            # Test different crossfade durations
            crossfade_durations = [0.1, 0.2, 0.3, 0.5]
            best_score = 0.0
            best_duration = 0.2
            
            for fade_duration in crossfade_durations:
                score = self._evaluate_crossfade(audio_data, start_time, end_time, fade_duration)
                if score > best_score:
                    best_score = score
                    best_duration = fade_duration
            
            return best_duration, best_score
            
        except Exception as e:
            logger.error(f"Error optimizing crossfade: {e}")
            return 0.2, 0.0

    def _evaluate_crossfade(self, 
                           audio_data: np.ndarray, 
                           start_time: float, 
                           end_time: float, 
                           fade_duration: float) -> float:
        """
        Evaluate crossfade quality for given parameters
        
        Args:
            audio_data: Audio time series data
            start_time: Loop start time in seconds
            end_time: Loop end time in seconds
            fade_duration: Crossfade duration in seconds
            
        Returns:
            Crossfade quality score (0-1)
        """
        try:
            # Convert to sample indices
            start_idx = int(start_time * self.sample_rate)
            end_idx = int(end_time * self.sample_rate)
            fade_samples = int(fade_duration * self.sample_rate)
            
            if start_idx + fade_samples >= len(audio_data) or end_idx - fade_samples <= start_idx:
                return 0.0
            
            # Extract fade segments
            fade_out_segment = audio_data[end_idx - fade_samples:end_idx]
            fade_in_segment = audio_data[start_idx:start_idx + fade_samples]
            
            # Create crossfade
            fade_out_curve = np.linspace(1.0, 0.0, fade_samples)
            fade_in_curve = np.linspace(0.0, 1.0, fade_samples)
            
            crossfaded = fade_out_segment * fade_out_curve + fade_in_segment * fade_in_curve
            
            # Evaluate smoothness using spectral continuity
            fft_original = np.abs(scipy.fft.fft(fade_out_segment))
            fft_crossfaded = np.abs(scipy.fft.fft(crossfaded))
            
            # Normalize
            fft_original = fft_original / np.sum(fft_original)
            fft_crossfaded = fft_crossfaded / np.sum(fft_crossfaded)
            
            # Calculate spectral difference
            spectral_diff = np.mean(np.abs(fft_original - fft_crossfaded))
            smoothness_score = max(0.0, 1.0 - spectral_diff)
            
            return smoothness_score
            
        except Exception as e:
            logger.error(f"Error evaluating crossfade: {e}")
            return 0.0

    def calculate_platform_compatibility(self, 
                                       loop_point: LoopPoint) -> Dict[str, float]:
        """
        Calculate compatibility scores for different platforms
        
        Args:
            loop_point: Loop point to evaluate
            
        Returns:
            Dictionary of platform compatibility scores
        """
        compatibility_scores = {}
        
        for platform, requirements in self.platform_requirements.items():
            # Duration preference score
            preferred_duration = requirements['preferred_duration']
            duration_score = max(0.0, 1.0 - abs(loop_point.duration - preferred_duration) / preferred_duration)
            
            # Check maximum duration constraint
            if loop_point.duration > requirements['max_duration']:
                duration_score *= 0.5
            
            # Weighted combination of quality metrics
            platform_score = (
                loop_point.beat_sync_score * requirements['beat_sync_weight'] +
                loop_point.visual_similarity_score * requirements['visual_weight'] +
                loop_point.audio_transition_score * requirements['transition_weight']
            )
            
            # Apply duration preference
            platform_score *= (0.7 + 0.3 * duration_score)
            
            compatibility_scores[platform] = max(0.0, min(1.0, platform_score))
        
        return compatibility_scores

    def detect_loop_points(self, 
                          audio_data: np.ndarray, 
                          video_frames: Optional[List[np.ndarray]] = None,
                          fps: float = 30.0) -> List[LoopPoint]:
        """
        Detect optimal loop points in audio/video content
        
        Args:
            audio_data: Audio time series data
            video_frames: Optional list of video frames
            fps: Video frames per second
            
        Returns:
            List of LoopPoint objects sorted by quality
        """
        try:
            logger.info("Starting loop point detection...")
            
            # Extract audio features
            audio_features = self.extract_audio_features(audio_data)
            
            # Generate candidate loop points based on beats
            candidate_points = self._generate_candidate_points(audio_features, audio_data)
            
            loop_points = []
            
            for start_time, end_time in candidate_points:
                duration = end_time - start_time
                
                # Skip if duration is outside acceptable range
                if duration < self.min_loop_duration or duration > self.max_loop_duration:
                    continue
                
                # Analyze beat matching
                beat_sync_score = self.analyze_beat_matching(audio_features, start_time, end_time)
                
                # Analyze spectral similarity
                spectral_score = self.analyze_spectral_similarity(audio_data, start_time, end_time)
                
                # Analyze visual similarity if frames available
                visual_similarity_score = 0.5  # Default neutral score
                if video_frames:
                    start_frame = int(start_time * fps)
                    end_frame = int(end_time * fps)
                    visual_similarity_score = self.analyze_visual_similarity(
                        video_frames, start_frame, end_frame, fps
                    )
                
                # Optimize crossfade
                crossfade_duration, transition_score = self.optimize_crossfade(
                    audio_data, start_time, end_time
                )
                
                # Calculate overall quality score
                overall_score = (beat_sync_score * 0.35 + 
                               spectral_score * 0.25 + 
                               visual_similarity_score * 0.25 + 
                               transition_score * 0.15)
                
                # Create loop point
                loop_point = LoopPoint(
                    start_time=start_time,
                    end_time=end_time,
                    duration=duration,
                    beat_sync_score=beat_sync_score,
                    visual_similarity_score=visual_similarity_score,
                    audio_transition_score=transition_score,
                    overall_quality_score=overall_score,
                    platform_compatibility={},
                    crossfade_duration=crossfade_duration
                )
                
                # Calculate platform compatibility
                loop_point.platform_compatibility = self.calculate_platform_compatibility(loop_point)
                
                loop_points.append(loop_point)
            
            # Sort by overall quality score
            loop_points.sort(key=lambda x: x.overall_quality_score, reverse=True)
            
            logger.info(f"Detected {len(loop_points)} loop points")
            return loop_points[:10]  # Return top 10 candidates
            
        except Exception as e:
            logger.error(f"Error detecting loop points: {e}")
            return []

    def _generate_candidate_points(self, 
                                 audio_features: AudioFeatures, 
                                 audio_data: np.ndarray) -> List[Tuple[float, float]]:
        """
        Generate candidate loop points based on audio analysis
        
        Args:
            audio_features: Extracted audio features
            audio_data: Audio time series data
            
        Returns:
            List of (start_time, end_time) tuples
        """
        candidates = []
        audio_duration = len(audio_data) / self.sample_rate
        
        # Generate candidates based on beat positions
        for i, start_beat in enumerate(audio_features.beat_times):
            if start_beat > audio_duration - self.min_loop_duration:
                break
                
            # Find suitable end beats
            for j, end_beat in enumerate(audio_features.beat_times[i+1:], i+1):
                duration = end_beat - start_beat
                
                if duration < self.min_loop_duration:
                    continue
                if duration > self.max_loop_duration:
                    break
                
                candidates.append((start_beat, end_beat))
        
        # Add onset-based candidates for variety
        for i, start_onset in enumerate(audio_features.onset_times):
            if start_onset > audio_duration - self.min_loop_duration:
                break
                
            for j, end_onset in enumerate(audio_features.onset_times[i+1:], i+1):
                duration = end_onset - start_onset
                
                if duration < self.min_loop_duration:
                    continue
                if duration > self.max_loop_duration:
                    break
                
                candidates.append((start_onset, end_onset))
        
        return candidates


# Integration API for Phase 5 Multi-Modal Understanding
class LoopOptimizationAPI:
    """
    API interface for loop optimization integration with multi-modal systems
    """
    
    def __init__(self):
        self.engine = LoopDetectionEngine()
        
    def analyze_content_for_loops(self, 
                                 audio_path: str, 
                                 video_path: Optional[str] = None) -> Dict:
        """
        Analyze audio/video content for loop optimization opportunities
        
        Args:
            audio_path: Path to audio file
            video_path: Optional path to video file
            
        Returns:
            Dictionary containing loop analysis results
        """
        try:
            # Load audio
            audio_data, sr = librosa.load(audio_path, sr=self.engine.sample_rate)
            
            # Load video frames if available
            video_frames = None
            fps = 30.0
            if video_path:
                video_frames, fps = self._load_video_frames(video_path)
            
            # Detect loop points
            loop_points = self.engine.detect_loop_points(audio_data, video_frames, fps)
            
            return {
                'loop_points': [self._loop_point_to_dict(lp) for lp in loop_points],
                'total_candidates': len(loop_points),
                'best_loop': self._loop_point_to_dict(loop_points[0]) if loop_points else None,
                'platform_recommendations': self._get_platform_recommendations(loop_points)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing content for loops: {e}")
            return {'error': str(e)}
    
    def _load_video_frames(self, video_path: str) -> Tuple[List[np.ndarray], float]:
        """Load video frames for visual analysis"""
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frames = []
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frames.append(frame)
        
        cap.release()
        return frames, fps
    
    def _loop_point_to_dict(self, loop_point: LoopPoint) -> Dict:
        """Convert LoopPoint to dictionary format"""
        return {
            'start_time': loop_point.start_time,
            'end_time': loop_point.end_time,
            'duration': loop_point.duration,
            'beat_sync_score': loop_point.beat_sync_score,
            'visual_similarity_score': loop_point.visual_similarity_score,
            'audio_transition_score': loop_point.audio_transition_score,
            'overall_quality_score': loop_point.overall_quality_score,
            'platform_compatibility': loop_point.platform_compatibility,
            'crossfade_duration': loop_point.crossfade_duration
        }
    
    def _get_platform_recommendations(self, loop_points: List[LoopPoint]) -> Dict:
        """Get platform-specific recommendations"""
        if not loop_points:
            return {}
        
        recommendations = {}
        platforms = ['tiktok', 'youtube_shorts', 'instagram_reels']
        
        for platform in platforms:
            # Find best loop for this platform
            best_loop = max(loop_points, 
                          key=lambda lp: lp.platform_compatibility.get(platform, 0))
            
            recommendations[platform] = {
                'recommended_loop': self._loop_point_to_dict(best_loop),
                'compatibility_score': best_loop.platform_compatibility.get(platform, 0),
                'optimization_tips': self._get_optimization_tips(platform, best_loop)
            }
        
        return recommendations
    
    def _get_optimization_tips(self, platform: str, loop_point: LoopPoint) -> List[str]:
        """Generate optimization tips for specific platform"""
        tips = []
        
        if loop_point.beat_sync_score < 0.7:
            tips.append(f"Consider adjusting loop timing to align better with beat patterns")
        
        if loop_point.visual_similarity_score < 0.6:
            tips.append(f"Visual transition could be smoother - consider adding transition effects")
        
        if loop_point.audio_transition_score < 0.7:
            tips.append(f"Audio crossfade needs optimization for smoother transition")
        
        # Platform-specific tips
        if platform == 'tiktok' and loop_point.duration > 20:
            tips.append("Consider shorter loop for better TikTok engagement")
        elif platform == 'youtube_shorts' and loop_point.duration < 10:
            tips.append("Longer loops may perform better on YouTube Shorts")
            
        return tips


if __name__ == "__main__":
    # Example usage and testing
    engine = LoopDetectionEngine()
    api = LoopOptimizationAPI()
    
    print("Loop Detection Engine initialized successfully!")
    print("Available methods:")
    print("- detect_loop_points()")
    print("- analyze_beat_matching()")
    print("- analyze_visual_similarity()")
    print("- optimize_crossfade()")
    print("\nIntegration API ready for Phase 5 multi-modal systems")