#!/usr/bin/env python3
"""
Loop Point Detection System - AI System #41
Part of Auriel AI's 52 AI Systems for Viral Content Creation

Purpose: Creates perfect audio loops for hypnotic effect
Why Essential: Perfect loops increase watch time by 3-5x
Implementation: Custom FFT Analysis with beat-matching
"""

import librosa
import numpy as np
import scipy.signal
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import logging
import time
import tempfile
import os
import subprocess

logger = logging.getLogger(__name__)

@dataclass
class LoopPoint:
    """Represents a potential loop point in audio"""
    start_time: float
    end_time: float
    confidence: float
    tempo: float
    seamless_score: float
    beat_alignment: float
    loop_type: str  # 'beat_aligned', 'spectral_similar', 'onset_pattern'

class LoopPointDetector:
    """
    Detects optimal loop points in audio for creating hypnotic effects
    
    Features:
    - Beat-matched loop points
    - Seamless transitions
    - Multiple loop suggestions
    - Tempo-locked loops
    - Cross-fade optimization
    """
    
    def __init__(self, sample_rate: int = 44100):
        self.sample_rate = sample_rate
        self.hop_length = 512
        self.frame_length = 2048
        self.min_loop_duration = 2.0  # seconds
        self.max_loop_duration = 30.0  # seconds
        
    def find_loop_points(self, audio_path: str) -> Dict:
        """
        Find all potential loop points in audio
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Dict containing loop points, tempo, and analysis
        """
        try:
            logger.info(f"Analyzing audio for loop points: {audio_path}")
            start_time = time.time()
            
            # Load audio
            y, sr = librosa.load(audio_path, sr=self.sample_rate)
            duration = len(y) / sr
            
            if duration < self.min_loop_duration:
                return self._empty_result(duration, "Audio too short for looping")
            
            # Extract tempo and beats
            tempo, beats = librosa.beat.beat_track(
                y=y, 
                sr=sr,
                hop_length=self.hop_length
            )
            
            # Find onset frames for pattern analysis
            onset_frames = librosa.onset.onset_detect(
                y=y, 
                sr=sr,
                hop_length=self.hop_length
            )
            
            # Convert to time
            onset_times = librosa.frames_to_time(
                onset_frames, 
                sr=sr, 
                hop_length=self.hop_length
            )
            
            # Extract spectral features for similarity analysis
            stft = librosa.stft(y, hop_length=self.hop_length)
            spectral_centroids = librosa.feature.spectral_centroid(S=np.abs(stft))
            mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            
            # Find loop points using multiple methods
            loop_points = []
            
            # Method 1: Beat-aligned loops
            beat_loops = self._find_beat_aligned_loops(beats, tempo, sr)
            loop_points.extend(beat_loops)
            
            # Method 2: Spectral similarity loops
            similarity_loops = self._find_similarity_loops(
                mfcc, spectral_centroids, sr
            )
            loop_points.extend(similarity_loops)
            
            # Method 3: Onset pattern loops
            onset_loops = self._find_onset_pattern_loops(
                onset_times, tempo
            )
            loop_points.extend(onset_loops)
            
            # Filter and rank loop points
            filtered_loops = self._filter_and_rank_loops(
                loop_points, y, sr, tempo
            )
            
            processing_time = time.time() - start_time
            logger.info(f"Loop detection completed in {processing_time:.2f}s, found {len(filtered_loops)} loops")
            
            return {
                'success': True,
                'tempo': float(tempo),
                'loop_points': [self._loop_to_dict(loop) for loop in filtered_loops],
                'total_duration': duration,
                'confidence': self._calculate_overall_confidence(filtered_loops),
                'recommended_loop': self._loop_to_dict(filtered_loops[0]) if filtered_loops else None,
                'processing_time': processing_time,
                'analysis_metadata': {
                    'sample_rate': sr,
                    'total_beats': len(beats),
                    'total_onsets': len(onset_times),
                    'spectral_frames': mfcc.shape[1]
                }
            }
            
        except Exception as e:
            logger.error(f"Error in loop point detection: {e}")
            return self._empty_result(0, f"Error: {str(e)}")
    
    def _find_beat_aligned_loops(self, beats: np.ndarray, tempo: float, sr: int) -> List[LoopPoint]:
        """Find loops aligned to musical beats"""
        beat_times = librosa.frames_to_time(beats, sr=sr)
        loops = []
        
        # Common loop lengths in beats (2, 4, 8, 16, 32 beats)
        beat_lengths = [2, 4, 8, 16, 32]
        
        for beat_length in beat_lengths:
            beat_duration = (beat_length * 60.0) / tempo
            
            # Skip if beat duration is outside our limits
            if beat_duration < self.min_loop_duration or beat_duration > self.max_loop_duration:
                continue
                
            for start_beat in range(len(beat_times) - beat_length):
                if start_beat + beat_length >= len(beat_times):
                    break
                    
                start_time = beat_times[start_beat]
                end_time = beat_times[start_beat + beat_length]
                
                # Validate duration
                actual_duration = end_time - start_time
                if self.min_loop_duration <= actual_duration <= self.max_loop_duration:
                    # Calculate beat alignment confidence
                    beat_confidence = self._calculate_beat_alignment_confidence(
                        beat_times, start_beat, beat_length
                    )
                    
                    loops.append(LoopPoint(
                        start_time=float(start_time),
                        end_time=float(end_time),
                        confidence=0.8 * beat_confidence,  # High base confidence for beat alignment
                        tempo=float(tempo),
                        seamless_score=0.0,  # Will be calculated later
                        beat_alignment=float(beat_confidence),
                        loop_type='beat_aligned'
                    ))
        
        return loops
    
    def _find_similarity_loops(self, mfcc: np.ndarray, spectral_centroids: np.ndarray, sr: int) -> List[LoopPoint]:
        """Find loops based on spectral similarity"""
        loops = []
        
        # Calculate self-similarity matrix
        similarity_matrix = self._calculate_similarity_matrix(mfcc)
        
        # Define frame ranges for loop detection
        min_loop_frames = int(self.min_loop_duration * sr / self.hop_length)
        max_loop_frames = int(self.max_loop_duration * sr / self.hop_length)
        
        # Step size for searching (trade-off between accuracy and speed)
        step_size = min_loop_frames // 4
        
        for loop_length in range(min_loop_frames, max_loop_frames, step_size):
            for start_frame in range(0, len(similarity_matrix) - loop_length * 2, step_size):
                end_frame = start_frame + loop_length
                next_start = end_frame
                next_end = next_start + loop_length
                
                # Ensure we don't go beyond the audio
                if next_end >= len(similarity_matrix):
                    break
                
                # Calculate similarity between potential loop segments
                similarity = self._calculate_segment_similarity(
                    similarity_matrix, start_frame, end_frame, next_start, next_end
                )
                
                if similarity > 0.65:  # Similarity threshold
                    start_time = librosa.frames_to_time(start_frame, sr=sr, hop_length=self.hop_length)
                    end_time = librosa.frames_to_time(end_frame, sr=sr, hop_length=self.hop_length)
                    
                    loops.append(LoopPoint(
                        start_time=float(start_time),
                        end_time=float(end_time),
                        confidence=float(similarity),
                        tempo=0.0,  # Will be calculated later
                        seamless_score=float(similarity),
                        beat_alignment=0.0,  # Will be calculated later
                        loop_type='spectral_similar'
                    ))
        
        return loops
    
    def _find_onset_pattern_loops(self, onset_times: np.ndarray, tempo: float) -> List[LoopPoint]:
        """Find loops based on onset pattern repetition"""
        loops = []
        
        if len(onset_times) < 4:  # Need at least 4 onsets
            return loops
        
        # Define pattern lengths based on tempo
        pattern_lengths = []
        for beats in [2, 4, 8]:
            pattern_length = (beats * 60.0) / tempo
            if self.min_loop_duration <= pattern_length <= self.max_loop_duration:
                pattern_lengths.append(pattern_length)
        
        for pattern_length in pattern_lengths:
            for i in range(len(onset_times) - 2):
                pattern_start = onset_times[i]
                pattern_end = pattern_start + pattern_length
                
                # Find onsets in this pattern
                pattern_onsets = onset_times[
                    (onset_times >= pattern_start) & (onset_times < pattern_end)
                ]
                
                if len(pattern_onsets) < 2:  # Need at least 2 onsets
                    continue
                
                # Look for similar patterns later
                for j in range(i + 2, len(onset_times) - 1):
                    next_start = onset_times[j]
                    next_end = next_start + pattern_length
                    
                    # Don't search beyond audio
                    if next_end > onset_times[-1]:
                        break
                    
                    next_onsets = onset_times[
                        (onset_times >= next_start) & (onset_times < next_end)
                    ]
                    
                    if len(next_onsets) < 2:
                        continue
                    
                    # Calculate pattern similarity
                    similarity = self._calculate_onset_similarity(
                        pattern_onsets - pattern_start,
                        next_onsets - next_start
                    )
                    
                    if similarity > 0.7:  # Pattern similarity threshold
                        loops.append(LoopPoint(
                            start_time=float(pattern_start),
                            end_time=float(pattern_end),
                            confidence=float(similarity),
                            tempo=float(tempo),
                            seamless_score=0.0,  # Will be calculated later
                            beat_alignment=0.75,  # Onset patterns have good beat alignment
                            loop_type='onset_pattern'
                        ))
                        break  # Found a good match, move on
        
        return loops
    
    def _calculate_similarity_matrix(self, features: np.ndarray) -> np.ndarray:
        """Calculate self-similarity matrix from features"""
        # Normalize features
        features_norm = features / (np.linalg.norm(features, axis=0, keepdims=True) + 1e-8)
        
        # Calculate cosine similarity
        similarity = np.dot(features_norm.T, features_norm)
        
        # Clip to valid range
        similarity = np.clip(similarity, -1, 1)
        
        return similarity
    
    def _calculate_segment_similarity(self, similarity_matrix: np.ndarray, 
                                    start1: int, end1: int, start2: int, end2: int) -> float:
        """Calculate similarity between two segments"""
        length1 = end1 - start1
        length2 = end2 - start2
        
        if length1 != length2 or length1 == 0:
            return 0.0
        
        try:
            # Extract diagonal segments from similarity matrix
            segment1_values = []
            segment2_values = []
            
            for offset in range(length1):
                if start1 + offset < similarity_matrix.shape[0] and start1 + offset < similarity_matrix.shape[1]:
                    segment1_values.append(similarity_matrix[start1 + offset, start1 + offset])
                if start2 + offset < similarity_matrix.shape[0] and start2 + offset < similarity_matrix.shape[1]:
                    segment2_values.append(similarity_matrix[start2 + offset, start2 + offset])
            
            if len(segment1_values) == 0 or len(segment2_values) == 0:
                return 0.0
            
            # Calculate correlation between segments
            if len(segment1_values) == len(segment2_values):
                correlation = np.corrcoef(segment1_values, segment2_values)[0, 1]
                return max(0.0, correlation) if not np.isnan(correlation) else 0.0
            
        except Exception:
            pass
        
        return 0.0
    
    def _calculate_onset_similarity(self, pattern1: np.ndarray, pattern2: np.ndarray) -> float:
        """Calculate similarity between onset patterns using DTW"""
        if len(pattern1) == 0 or len(pattern2) == 0:
            return 0.0
        
        # Simple similarity based on timing differences
        if len(pattern1) != len(pattern2):
            # Align lengths by padding or truncating
            min_len = min(len(pattern1), len(pattern2))
            pattern1 = pattern1[:min_len]
            pattern2 = pattern2[:min_len]
        
        if len(pattern1) == 0:
            return 0.0
        
        # Calculate timing differences
        timing_diffs = np.abs(pattern1 - pattern2)
        
        # Convert to similarity (lower differences = higher similarity)
        max_diff = max(np.max(timing_diffs), 0.1)  # Avoid division by zero
        similarity = 1.0 - np.mean(timing_diffs) / max_diff
        
        return max(0.0, similarity)
    
    def _filter_and_rank_loops(self, loop_points: List[LoopPoint], 
                              audio: np.ndarray, sr: int, tempo: float) -> List[LoopPoint]:
        """Filter overlapping loops and rank by quality"""
        if not loop_points:
            return []
        
        # Calculate seamless scores for all loops
        for loop in loop_points:
            loop.seamless_score = self._calculate_seamless_score(
                audio, sr, loop.start_time, loop.end_time
            )
            if loop.tempo == 0.0:
                loop.tempo = tempo
        
        # Remove loops that are too short or too long
        filtered = [
            loop for loop in loop_points 
            if self.min_loop_duration <= (loop.end_time - loop.start_time) <= self.max_loop_duration
        ]
        
        # Remove overlapping loops (keep best)
        non_overlapping = []
        filtered.sort(key=lambda x: x.confidence * x.seamless_score, reverse=True)
        
        overlap_threshold = 0.5  # 50% overlap threshold
        
        for loop in filtered:
            is_overlapping = False
            for existing in non_overlapping:
                if self._loops_overlap(loop, existing, overlap_threshold):
                    is_overlapping = True
                    break
            
            if not is_overlapping:
                non_overlapping.append(loop)
                
                # Limit to top 10 loops for performance
                if len(non_overlapping) >= 10:
                    break
        
        # Final ranking based on composite score
        for loop in non_overlapping:
            # Composite score: confidence (40%), seamless (40%), beat alignment (20%)
            loop.confidence = (
                0.4 * loop.confidence +
                0.4 * loop.seamless_score +
                0.2 * loop.beat_alignment
            )
        
        # Sort by final confidence score
        result = sorted(non_overlapping, key=lambda x: x.confidence, reverse=True)
        
        logger.info(f"Filtered {len(loop_points)} candidates to {len(result)} final loops")
        return result
    
    def _calculate_seamless_score(self, audio: np.ndarray, sr: int, 
                                 start_time: float, end_time: float) -> float:
        """Calculate how seamlessly a loop transitions"""
        start_sample = int(start_time * sr)
        end_sample = int(end_time * sr)
        
        if start_sample >= len(audio) or end_sample >= len(audio) or start_sample < 0:
            return 0.0
        
        # Extract segments for comparison (0.2 second segments)
        segment_length = min(int(0.2 * sr), (end_sample - start_sample) // 4)
        
        if segment_length <= 0:
            return 0.0
        
        start_segment = audio[start_sample:start_sample + segment_length]
        end_segment = audio[end_sample - segment_length:end_sample]
        
        if len(start_segment) != len(end_segment) or len(start_segment) == 0:
            return 0.0
        
        # Calculate cross-correlation for time-domain similarity
        try:
            correlation = np.corrcoef(start_segment, end_segment)[0, 1]
            if np.isnan(correlation):
                correlation = 0.0
        except:
            correlation = 0.0
        
        seamless_score = max(0.0, correlation)
        
        # Calculate spectral similarity
        try:
            start_fft = np.abs(np.fft.fft(start_segment))
            end_fft = np.abs(np.fft.fft(end_segment))
            
            # Use only the first half of the FFT (remove negative frequencies)
            half_len = len(start_fft) // 2
            start_fft = start_fft[:half_len]
            end_fft = end_fft[:half_len]
            
            spectral_correlation = np.corrcoef(start_fft, end_fft)[0, 1]
            if np.isnan(spectral_correlation):
                spectral_correlation = 0.0
        except:
            spectral_correlation = 0.0
        
        spectral_score = max(0.0, spectral_correlation)
        
        # Combine scores (60% time domain, 40% frequency domain)
        final_score = 0.6 * seamless_score + 0.4 * spectral_score
        
        return min(1.0, max(0.0, final_score))
    
    def _calculate_beat_alignment_confidence(self, beat_times: np.ndarray, 
                                           start_beat: int, beat_length: int) -> float:
        """Calculate how well aligned the beat pattern is"""
        if start_beat + beat_length >= len(beat_times):
            return 0.0
        
        # Extract beat intervals within the loop
        loop_beats = beat_times[start_beat:start_beat + beat_length + 1]
        intervals = np.diff(loop_beats)
        
        if len(intervals) == 0:
            return 0.0
        
        # Calculate consistency of beat intervals
        mean_interval = np.mean(intervals)
        std_interval = np.std(intervals)
        
        # Higher consistency = higher confidence
        consistency = 1.0 - min(1.0, std_interval / (mean_interval + 1e-8))
        
        return max(0.0, consistency)
    
    def _loops_overlap(self, loop1: LoopPoint, loop2: LoopPoint, threshold: float = 0.5) -> bool:
        """Check if two loops overlap significantly"""
        overlap_start = max(loop1.start_time, loop2.start_time)
        overlap_end = min(loop1.end_time, loop2.end_time)
        
        if overlap_end <= overlap_start:
            return False
        
        overlap_duration = overlap_end - overlap_start
        loop1_duration = loop1.end_time - loop1.start_time
        loop2_duration = loop2.end_time - loop2.start_time
        
        # Check if overlap is significant relative to either loop
        overlap_ratio1 = overlap_duration / (loop1_duration + 1e-8)
        overlap_ratio2 = overlap_duration / (loop2_duration + 1e-8)
        
        return max(overlap_ratio1, overlap_ratio2) > threshold
    
    def _calculate_overall_confidence(self, loop_points: List[LoopPoint]) -> float:
        """Calculate overall confidence in loop detection"""
        if not loop_points:
            return 0.0
        
        # Weight by confidence and number of loops found
        confidences = [loop.confidence for loop in loop_points]
        avg_confidence = np.mean(confidences)
        
        # Bonus for finding multiple good loops
        count_factor = min(1.0, len(loop_points) / 5.0)  # Optimal around 5 loops
        
        # Bonus for high-confidence loops
        high_confidence_count = sum(1 for c in confidences if c > 0.8)
        quality_factor = min(1.0, high_confidence_count / 3.0)
        
        final_confidence = avg_confidence * (0.7 + 0.2 * count_factor + 0.1 * quality_factor)
        
        return min(1.0, final_confidence)
    
    def _loop_to_dict(self, loop: LoopPoint) -> Dict:
        """Convert LoopPoint to dictionary"""
        return {
            'start_time': loop.start_time,
            'end_time': loop.end_time,
            'duration': loop.end_time - loop.start_time,
            'confidence': loop.confidence,
            'tempo': loop.tempo,
            'seamless_score': loop.seamless_score,
            'beat_alignment': loop.beat_alignment,
            'loop_type': loop.loop_type
        }
    
    def _empty_result(self, duration: float, reason: str) -> Dict:
        """Return empty result with error message"""
        return {
            'success': False,
            'error': reason,
            'tempo': 0.0,
            'loop_points': [],
            'total_duration': duration,
            'confidence': 0.0,
            'recommended_loop': None,
            'processing_time': 0.0
        }
    
    def create_looped_audio(self, audio_path: str, loop_point: Dict, 
                           num_repetitions: int = 4, fade_duration: float = 0.1) -> str:
        """
        Create a looped version of the audio using the specified loop point
        
        Args:
            audio_path: Path to original audio
            loop_point: Loop point dictionary
            num_repetitions: Number of times to repeat the loop
            fade_duration: Crossfade duration in seconds
            
        Returns:
            Path to the looped audio file
        """
        try:
            # Load original audio
            y, sr = librosa.load(audio_path, sr=self.sample_rate)
            
            # Extract loop segment
            start_sample = int(loop_point['start_time'] * sr)
            end_sample = int(loop_point['end_time'] * sr)
            loop_segment = y[start_sample:end_sample]
            
            if len(loop_segment) == 0:
                raise ValueError("Invalid loop segment")
            
            # Create crossfade for seamless looping
            fade_samples = int(fade_duration * sr)
            fade_samples = min(fade_samples, len(loop_segment) // 4)  # Max 25% of loop length
            
            if fade_samples > 0:
                # Create fade curves
                fade_in = np.linspace(0, 1, fade_samples)
                fade_out = np.linspace(1, 0, fade_samples)
                
                # Apply crossfade to loop segment
                crossfaded_segment = loop_segment.copy()
                
                # Fade out end
                crossfaded_segment[-fade_samples:] *= fade_out
                
                # Add crossfaded beginning to end
                crossfaded_segment[-fade_samples:] += loop_segment[:fade_samples] * fade_out
                
                # Fade in beginning
                crossfaded_segment[:fade_samples] *= fade_in
                
                loop_segment = crossfaded_segment
            
            # Repeat the loop
            looped_audio = np.tile(loop_segment, num_repetitions)
            
            # Save to temporary file
            temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
            temp_file.close()
            
            # Use librosa to save (simpler than soundfile dependency)
            import soundfile as sf
            sf.write(temp_file.name, looped_audio, sr)
            
            logger.info(f"Created looped audio: {num_repetitions} repetitions, {len(looped_audio)/sr:.2f}s total")
            
            return temp_file.name
            
        except Exception as e:
            logger.error(f"Error creating looped audio: {e}")
            raise


# Integration class for connecting to main AI orchestrator
class LoopPointIntelligence:
    """Integration wrapper for Loop Point Detection system"""
    
    def __init__(self):
        self.detector = LoopPointDetector()
        self.name = "Loop Point Detection"
        self.version = "1.0.0"
        self.system_id = 41  # AI System #41 in the 52-system architecture
        
    def analyze(self, video_path: str, audio_path: Optional[str] = None) -> Dict:
        """
        Main analysis method for integration with AI orchestrator
        
        Args:
            video_path: Path to video file
            audio_path: Optional path to separate audio file
            
        Returns:
            Dict containing loop analysis results
        """
        try:
            # Extract audio from video if needed
            if audio_path is None:
                audio_path = self._extract_audio_from_video(video_path)
                extracted_audio = True
            else:
                extracted_audio = False
            
            # Perform loop detection
            results = self.detector.find_loop_points(audio_path)
            
            # Clean up extracted audio if we created it
            if extracted_audio and os.path.exists(audio_path):
                try:
                    os.unlink(audio_path)
                except:
                    pass
            
            # Add system metadata
            results.update({
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time(),
                'input_video': video_path,
                'input_audio': audio_path if not extracted_audio else 'extracted_from_video'
            })
            
            return results
            
        except Exception as e:
            logger.error(f"Loop point analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time()
            }
    
    def _extract_audio_from_video(self, video_path: str) -> str:
        """Extract audio from video file using ffmpeg"""
        # Create temporary audio file
        temp_audio = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        temp_audio.close()
        
        try:
            # Use ffmpeg to extract audio
            cmd = [
                'ffmpeg', '-i', video_path, 
                '-vn',  # No video
                '-acodec', 'pcm_s16le',  # PCM 16-bit
                '-ar', '44100',  # 44.1kHz
                '-ac', '2',  # Stereo
                temp_audio.name, 
                '-y'  # Overwrite
            ]
            
            result = subprocess.run(
                cmd, 
                check=True, 
                capture_output=True, 
                text=True
            )
            
            logger.info(f"Extracted audio from video: {video_path} -> {temp_audio.name}")
            return temp_audio.name
            
        except subprocess.CalledProcessError as e:
            # Cleanup on error
            if os.path.exists(temp_audio.name):
                os.unlink(temp_audio.name)
            raise Exception(f"Failed to extract audio from video: {e.stderr}")
        except Exception as e:
            # Cleanup on error
            if os.path.exists(temp_audio.name):
                os.unlink(temp_audio.name)
            raise Exception(f"Audio extraction error: {e}")


# Test and validation functions
def test_loop_detection(audio_path: str) -> Dict:
    """Test loop detection on a single audio file"""
    detector = LoopPointDetector()
    return detector.find_loop_points(audio_path)


def validate_system() -> bool:
    """Validate that the system has all required dependencies"""
    try:
        import librosa
        import numpy
        import scipy
        logger.info("Loop Point Detection system validation passed")
        return True
    except ImportError as e:
        logger.error(f"Loop Point Detection system validation failed: {e}")
        return False


if __name__ == "__main__":
    # Basic test if run directly
    import sys
    
    if len(sys.argv) > 1:
        audio_file = sys.argv[1]
        if os.path.exists(audio_file):
            print(f"Testing loop detection on: {audio_file}")
            
            # Test the intelligence wrapper
            intelligence = LoopPointIntelligence()
            results = intelligence.analyze(audio_file)
            
            print(f"Analysis complete: {results.get('success', False)}")
            if results.get('success'):
                loops = results.get('loop_points', [])
                print(f"Found {len(loops)} loop points")
                if loops:
                    best = loops[0]
                    print(f"Best loop: {best['start_time']:.2f}s - {best['end_time']:.2f}s "
                          f"(confidence: {best['confidence']:.3f})")
            else:
                print(f"Error: {results.get('error', 'Unknown error')}")
        else:
            print(f"File not found: {audio_file}")
    else:
        print("Loop Point Detection System - AI System #41")
        print("Usage: python loop_point_detector.py <audio_file>")
        print("Dependencies check:", validate_system())