"""
System 11: Synchronized Pattern Recognition
Analyzes audio-visual synchronization patterns for engagement scoring.
"""

import cv2
import numpy as np
import librosa
import soundfile as sf
import logging
from typing import List, Dict, Any, Tuple, Optional
import os
import tempfile
from scipy import signal
from sklearn.metrics import normalized_mutual_info_score
from pathlib import Path
import warnings
warnings.filterwarnings('ignore', category=UserWarning)

# Import base class
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
try:
    from agents.ai_ml.base_engine import BaseEngine
except ImportError:
    # Fallback to direct BaseEngine definition
    class BaseEngine:
        """Base engine class for AI systems."""
        def __init__(self):
            self.system_id = None
            self.system_name = None
            self.version = None
            self.requires_gpu = False
        
        def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
            raise NotImplementedError
        
        def health_check(self) -> Dict[str, Any]:
            raise NotImplementedError

class SynchronizedPatternEngine(BaseEngine):
    """Engine for analyzing audio-visual synchronization patterns."""
    
    def __init__(self):
        super().__init__()
        self.system_id = "11"
        self.system_name = "Synchronized Pattern Recognition"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Audio analysis parameters
        self.sample_rate = 22050
        self.hop_length = 512
        self.n_fft = 2048
        
        # Synchronization parameters
        self.sync_window_size = 1.0  # seconds
        self.sync_threshold = 0.3
        self.beat_threshold = 0.1
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Process video to analyze audio-visual synchronization patterns.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing synchronization analysis results
        """
        try:
            # Extract audio from video
            audio_data, sr = self._extract_audio(video_path)
            if audio_data is None or len(audio_data) == 0:
                self.logger.warning("No audio data found in video")
                return self._get_empty_result(video_path)
            
            # Extract visual motion data
            visual_data = self._extract_visual_motion(video_path)
            if not visual_data:
                self.logger.warning("No visual motion data extracted")
                return self._get_empty_result(video_path)
            
            # Analyze audio features
            audio_features = self._analyze_audio_features(audio_data, sr)
            
            # Detect beats and rhythm
            beat_analysis = self._detect_beats_and_rhythm(audio_data, sr)
            
            # Calculate audio-visual synchronization
            sync_analysis = self._calculate_audio_visual_sync(audio_features, visual_data)
            
            # Analyze pattern correlations
            pattern_correlations = self._analyze_pattern_correlations(audio_features, visual_data)
            
            # Calculate engagement score
            engagement_score = self._calculate_sync_engagement(sync_analysis, beat_analysis, pattern_correlations)
            
            result = {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'audio_features': {
                    'has_audio': True,
                    'duration': len(audio_data) / sr,
                    'sample_rate': sr,
                    'rms_mean': float(np.mean(audio_features.get('rms_energy', [0]))),
                    'spectral_centroid_mean': float(np.mean(audio_features.get('spectral_centroid', [0])))
                },
                'visual_motion_stats': {
                    'total_frames': len(visual_data),
                    'avg_motion': float(np.mean([f['motion_magnitude'] for f in visual_data]) if visual_data else 0),
                    'avg_energy': float(np.mean([f['visual_energy'] for f in visual_data]) if visual_data else 0)
                },
                'beat_analysis': beat_analysis,
                'synchronization_analysis': sync_analysis,
                'pattern_correlations': pattern_correlations,
                'engagement_score': engagement_score,
                'status': 'success'
            }
            
            self.logger.info(f"Analyzed audio-visual sync: score={sync_analysis.get('sync_score', 0):.2f}, tempo={beat_analysis.get('tempo', 0):.1f}")
            return result
            
        except Exception as e:
            self.logger.error(f"Processing failed: {e}")
            return self._get_error_result(video_path, str(e))
    
    def _extract_audio(self, video_path: str) -> Tuple[Optional[np.ndarray], int]:
        """Extract audio from video file using OpenCV and temporary file."""
        try:
            # Open video with OpenCV to check if it has audio
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return None, 0
            cap.release()
            
            # Try to load audio directly with librosa
            try:
                y, sr = librosa.load(video_path, sr=self.sample_rate, mono=True)
                if len(y) > 0:
                    return y, sr
            except Exception as e:
                self.logger.debug(f"Direct audio extraction failed: {e}")
            
            # Fallback: extract audio to temporary WAV file
            temp_audio = None
            try:
                import subprocess
                temp_audio = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
                temp_audio.close()
                
                # Use ffmpeg to extract audio
                cmd = [
                    'ffmpeg', '-i', video_path,
                    '-vn', '-acodec', 'pcm_s16le',
                    '-ar', str(self.sample_rate),
                    '-ac', '1',  # mono
                    '-y', temp_audio.name
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if os.path.exists(temp_audio.name) and os.path.getsize(temp_audio.name) > 0:
                    y, sr = librosa.load(temp_audio.name, sr=None)
                    return y, sr
                    
            except Exception as e:
                self.logger.debug(f"FFmpeg extraction failed: {e}")
            finally:
                if temp_audio and os.path.exists(temp_audio.name):
                    try:
                        os.unlink(temp_audio.name)
                    except:
                        pass
            
            # If all methods fail, return empty audio
            return np.array([]), self.sample_rate
            
        except Exception as e:
            self.logger.error(f"Audio extraction failed: {e}")
            return None, 0
    
    def _extract_visual_motion(self, video_path: str) -> List[Dict]:
        """Extract visual motion data from video."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return []
        
        motion_data = []
        frame_count = 0
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30.0  # Default FPS
        
        prev_frame = None
        sample_interval = max(1, int(fps / 15))  # Sample at ~15 FPS
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_count % sample_interval == 0:
                timestamp = frame_count / fps
                
                # Convert to grayscale
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                gray = cv2.resize(gray, (320, 240))  # Resize for faster processing
                
                if prev_frame is not None:
                    # Calculate motion magnitude
                    motion_magnitude = self._calculate_motion_magnitude(prev_frame, gray)
                    
                    # Calculate visual energy
                    visual_energy = self._calculate_visual_energy(prev_frame, gray)
                    
                    # Calculate edge density
                    edge_density = self._calculate_edge_density(gray)
                    
                    motion_data.append({
                        'timestamp': timestamp,
                        'motion_magnitude': motion_magnitude,
                        'visual_energy': visual_energy,
                        'edge_density': edge_density
                    })
                
                prev_frame = gray.copy()
            
            frame_count += 1
            
            # Limit processing for very long videos
            if len(motion_data) > 1000:
                break
        
        cap.release()
        return motion_data
    
    def _calculate_motion_magnitude(self, prev_frame: np.ndarray, curr_frame: np.ndarray) -> float:
        """Calculate motion magnitude between frames."""
        try:
            # Simple frame difference
            diff = cv2.absdiff(prev_frame, curr_frame)
            return float(np.mean(diff))
        except Exception:
            return 0.0
    
    def _calculate_visual_energy(self, prev_frame: np.ndarray, curr_frame: np.ndarray) -> float:
        """Calculate visual energy based on brightness changes."""
        try:
            diff = cv2.absdiff(prev_frame, curr_frame)
            return float(np.sum(diff) / (diff.shape[0] * diff.shape[1]))
        except Exception:
            return 0.0
    
    def _calculate_edge_density(self, frame: np.ndarray) -> float:
        """Calculate edge density using Canny edge detection."""
        try:
            edges = cv2.Canny(frame, 50, 150)
            return float(np.sum(edges > 0) / (edges.shape[0] * edges.shape[1]))
        except Exception:
            return 0.0
    
    def _analyze_audio_features(self, audio_data: np.ndarray, sr: int) -> Dict:
        """Analyze audio features for synchronization."""
        try:
            if len(audio_data) == 0:
                return self._get_empty_audio_features()
            
            # Calculate spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=audio_data, sr=sr, hop_length=self.hop_length)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sr, hop_length=self.hop_length)[0]
            
            # Calculate RMS energy
            rms = librosa.feature.rms(y=audio_data, hop_length=self.hop_length)[0]
            
            # Calculate zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(audio_data, hop_length=self.hop_length)[0]
            
            # Create time axis
            times = librosa.frames_to_time(np.arange(len(spectral_centroids)), sr=sr, hop_length=self.hop_length)
            
            return {
                'times': times.tolist()[:1000],  # Limit size
                'spectral_centroid': spectral_centroids.tolist()[:1000],
                'spectral_rolloff': spectral_rolloff.tolist()[:1000],
                'rms_energy': rms.tolist()[:1000],
                'zero_crossing_rate': zcr.tolist()[:1000]
            }
            
        except Exception as e:
            self.logger.error(f"Audio feature analysis failed: {e}")
            return self._get_empty_audio_features()
    
    def _detect_beats_and_rhythm(self, audio_data: np.ndarray, sr: int) -> Dict:
        """Detect beats and analyze rhythm patterns."""
        try:
            if len(audio_data) == 0:
                return self._get_empty_beat_analysis()
            
            # Detect beats
            tempo, beat_frames = librosa.beat.beat_track(y=audio_data, sr=sr, hop_length=self.hop_length)
            beat_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=self.hop_length)
            
            # Calculate beat intervals
            beat_intervals = np.diff(beat_times) if len(beat_times) > 1 else np.array([])
            
            # Detect onset events
            onset_frames = librosa.onset.onset_detect(y=audio_data, sr=sr, hop_length=self.hop_length)
            onset_times = librosa.frames_to_time(onset_frames, sr=sr, hop_length=self.hop_length)
            
            # Calculate rhythm consistency
            rhythm_consistency = 1.0 / (1.0 + np.std(beat_intervals)) if len(beat_intervals) > 0 else 0.0
            
            return {
                'tempo': float(tempo) if not np.isnan(tempo) else 0.0,
                'beat_times': beat_times.tolist()[:500],  # Limit size
                'beat_intervals': beat_intervals.tolist()[:500],
                'onset_times': onset_times.tolist()[:500],
                'rhythm_consistency': float(rhythm_consistency) if not np.isnan(rhythm_consistency) else 0.0,
                'beats_per_minute': float(tempo) if not np.isnan(tempo) else 0.0,
                'total_beats': len(beat_times)
            }
            
        except Exception as e:
            self.logger.error(f"Beat detection failed: {e}")
            return self._get_empty_beat_analysis()
    
    def _calculate_audio_visual_sync(self, audio_features: Dict, visual_data: List[Dict]) -> Dict:
        """Calculate audio-visual synchronization metrics."""
        try:
            if not visual_data or not audio_features.get('times'):
                return {'sync_score': 0.0, 'motion_correlation': 0.0, 'energy_correlation': 0.0, 'lag': 0.0}
            
            # Get visual timeline
            visual_times = np.array([frame['timestamp'] for frame in visual_data])
            visual_motion = np.array([frame['motion_magnitude'] for frame in visual_data])
            visual_energy = np.array([frame['visual_energy'] for frame in visual_data])
            
            # Get audio timeline
            audio_times = np.array(audio_features['times'])
            audio_rms = np.array(audio_features['rms_energy'])
            
            if len(audio_times) < 2 or len(visual_times) < 2:
                return {'sync_score': 0.0, 'motion_correlation': 0.0, 'energy_correlation': 0.0, 'lag': 0.0}
            
            # Interpolate audio to visual timeline
            common_times = np.linspace(
                max(audio_times[0], visual_times[0]),
                min(audio_times[-1], visual_times[-1]),
                min(len(visual_times), 500)
            )
            
            interp_audio = np.interp(common_times, audio_times, audio_rms)
            interp_visual_motion = np.interp(common_times, visual_times, visual_motion)
            interp_visual_energy = np.interp(common_times, visual_times, visual_energy)
            
            # Normalize signals
            if np.std(interp_audio) > 0:
                interp_audio = (interp_audio - np.mean(interp_audio)) / np.std(interp_audio)
            if np.std(interp_visual_motion) > 0:
                interp_visual_motion = (interp_visual_motion - np.mean(interp_visual_motion)) / np.std(interp_visual_motion)
            if np.std(interp_visual_energy) > 0:
                interp_visual_energy = (interp_visual_energy - np.mean(interp_visual_energy)) / np.std(interp_visual_energy)
            
            # Calculate correlations
            motion_correlation = np.corrcoef(interp_audio, interp_visual_motion)[0, 1]
            energy_correlation = np.corrcoef(interp_audio, interp_visual_energy)[0, 1]
            
            # Handle NaN values
            motion_correlation = 0.0 if np.isnan(motion_correlation) else float(motion_correlation)
            energy_correlation = 0.0 if np.isnan(energy_correlation) else float(energy_correlation)
            
            # Calculate cross-correlation for lag
            cross_corr = signal.correlate(interp_visual_motion, interp_audio, mode='valid')
            if len(cross_corr) > 0:
                lag_samples = np.argmax(np.abs(cross_corr))
                lag_time = lag_samples * (common_times[1] - common_times[0]) if len(common_times) > 1 else 0.0
            else:
                lag_time = 0.0
            
            # Overall sync score
            sync_score = (abs(motion_correlation) + abs(energy_correlation)) / 2.0
            
            return {
                'sync_score': float(sync_score),
                'motion_correlation': float(motion_correlation),
                'energy_correlation': float(energy_correlation),
                'lag': float(lag_time),
                'peak_correlation': float(np.max(np.abs(cross_corr))) if len(cross_corr) > 0 else 0.0
            }
            
        except Exception as e:
            self.logger.error(f"Sync calculation failed: {e}")
            return {'sync_score': 0.0, 'motion_correlation': 0.0, 'energy_correlation': 0.0, 'lag': 0.0}
    
    def _analyze_pattern_correlations(self, audio_features: Dict, visual_data: List[Dict]) -> Dict:
        """Analyze cross-modal pattern correlations."""
        correlations = {}
        
        try:
            if not visual_data or not audio_features.get('times'):
                return correlations
            
            visual_times = np.array([frame['timestamp'] for frame in visual_data])
            
            # Analyze different feature correlations
            feature_pairs = [
                ('spectral_centroid', 'edge_density'),
                ('rms_energy', 'motion_magnitude'),
                ('spectral_rolloff', 'visual_energy')
            ]
            
            for audio_feature, visual_feature in feature_pairs:
                if audio_feature in audio_features:
                    audio_values = np.array(audio_features[audio_feature])
                    visual_values = np.array([frame[visual_feature] for frame in visual_data])
                    
                    if len(audio_values) > 1 and len(visual_values) > 1:
                        # Interpolate to common timeline
                        audio_times = np.array(audio_features['times'])
                        common_len = min(len(audio_values), len(visual_values), 500)
                        
                        common_times = np.linspace(
                            max(audio_times[0], visual_times[0]),
                            min(audio_times[-1], visual_times[-1]),
                            common_len
                        )
                        
                        interp_audio = np.interp(common_times, audio_times[:len(audio_values)], audio_values)
                        interp_visual = np.interp(common_times, visual_times[:len(visual_values)], visual_values)
                        
                        if np.std(interp_audio) > 0 and np.std(interp_visual) > 0:
                            correlation = np.corrcoef(interp_audio, interp_visual)[0, 1]
                            correlations[f"{audio_feature}_{visual_feature}"] = float(correlation) if not np.isnan(correlation) else 0.0
            
            # Calculate mutual information for non-linear relationships
            if len(visual_data) > 10 and 'rms_energy' in audio_features:
                audio_rms = np.array(audio_features['rms_energy'])
                visual_motion = np.array([frame['motion_magnitude'] for frame in visual_data])
                
                if len(audio_rms) > 1 and len(visual_motion) > 1:
                    # Interpolate to common timeline
                    common_len = min(len(audio_rms), len(visual_motion), 100)
                    audio_times = np.array(audio_features['times'])
                    
                    common_times = np.linspace(
                        max(audio_times[0], visual_times[0]),
                        min(audio_times[-1], visual_times[-1]),
                        common_len
                    )
                    
                    interp_audio = np.interp(common_times, audio_times[:len(audio_rms)], audio_rms)
                    interp_visual = np.interp(common_times, visual_times[:len(visual_motion)], visual_motion)
                    
                    # Discretize for mutual information
                    if len(interp_audio) > 3:
                        audio_discrete = np.digitize(interp_audio, np.percentile(interp_audio, [25, 50, 75]))
                        visual_discrete = np.digitize(interp_visual, np.percentile(interp_visual, [25, 50, 75]))
                        
                        mutual_info = normalized_mutual_info_score(audio_discrete, visual_discrete)
                        correlations['mutual_information'] = float(mutual_info) if not np.isnan(mutual_info) else 0.0
            
        except Exception as e:
            self.logger.error(f"Pattern correlation failed: {e}")
        
        return correlations
    
    def _calculate_sync_engagement(self, sync_analysis: Dict, beat_analysis: Dict, 
                                  pattern_correlations: Dict) -> float:
        """Calculate engagement score based on synchronization analysis."""
        base_score = 0.5
        
        # Sync score contribution (up to 0.6 points)
        sync_score = sync_analysis.get('sync_score', 0.0)
        sync_contribution = min(abs(sync_score) * 0.6, 0.6)
        
        # Beat consistency contribution (up to 0.3 points)
        rhythm_consistency = beat_analysis.get('rhythm_consistency', 0.0)
        beat_contribution = rhythm_consistency * 0.3
        
        # Tempo contribution (optimal around 120-140 BPM)
        tempo = beat_analysis.get('tempo', 0.0)
        if 100 <= tempo <= 160:
            tempo_contribution = 0.2
        elif 80 <= tempo <= 180:
            tempo_contribution = 0.1
        else:
            tempo_contribution = 0.0
        
        # Pattern correlation contribution (up to 0.3 points)
        correlation_values = [abs(v) for v in pattern_correlations.values() if isinstance(v, (int, float)) and not np.isnan(v)]
        avg_correlation = np.mean(correlation_values) if correlation_values else 0.0
        correlation_contribution = avg_correlation * 0.3
        
        total_score = base_score + sync_contribution + beat_contribution + tempo_contribution + correlation_contribution
        return min(float(total_score), 2.0)  # Cap at 2.0
    
    def _get_empty_result(self, video_path: str) -> Dict[str, Any]:
        """Return empty result when no audio/visual data available."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'audio_features': {'has_audio': False},
            'visual_motion_stats': {'total_frames': 0},
            'beat_analysis': self._get_empty_beat_analysis(),
            'synchronization_analysis': {'sync_score': 0.0},
            'pattern_correlations': {},
            'engagement_score': 0.5,
            'status': 'no_data'
        }
    
    def _get_error_result(self, video_path: str, error: str) -> Dict[str, Any]:
        """Return error result."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'error': error,
            'status': 'error'
        }
    
    def _get_empty_audio_features(self) -> Dict:
        """Return empty audio features."""
        return {
            'times': [],
            'spectral_centroid': [],
            'spectral_rolloff': [],
            'rms_energy': [],
            'zero_crossing_rate': []
        }
    
    def _get_empty_beat_analysis(self) -> Dict:
        """Return empty beat analysis."""
        return {
            'tempo': 0.0,
            'beat_times': [],
            'beat_intervals': [],
            'onset_times': [],
            'rhythm_consistency': 0.0,
            'beats_per_minute': 0.0,
            'total_beats': 0
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for synchronized pattern system."""
        return {
            'status': 'ready',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'audio_sample_rate': self.sample_rate,
            'supported_features': ['beat_detection', 'audio_visual_sync', 'pattern_correlation']
        }