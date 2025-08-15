# Audio Processing Systems 21-24 Orchestration Prompts

## System 21: Audio Quality Assessment Engine
```
/orchestrate

Implement System 21: Audio Quality Assessment Engine for Auriel AI.

Reference these documents:
- AURIEL_AI_48_SYSTEMS_INTEGRATION_MASTER_PLAN.md
- AURIEL_AI_48_SYSTEMS_DETAILED_IMPLEMENTATION.md

STEP 1: Install Dependencies
```bash
pip install librosa==0.10.1
pip install scipy==1.11.2
pip install numpy==1.24.3
pip install PyYAML==6.0
pip install soundfile==0.12.1
pip install scikit-learn==1.3.0
```

STEP 2: Create Directory Structure
```bash
mkdir -p src/backend/agents/ai_ml/audio_processing/audio_quality/models
mkdir -p src/backend/agents/ai_ml/audio_processing/audio_quality/utils
mkdir -p docs/52-systems/02-audio-processing/21-audio-quality
```

STEP 3: Create audio_quality_engine.py
File: src/backend/agents/ai_ml/audio_processing/audio_quality/audio_quality_engine.py
```python
import librosa
import numpy as np
import logging
from typing import List, Dict, Any
import yaml
import os
from scipy import signal
from sklearn.preprocessing import StandardScaler
from src.backend.core.base_ai_system import BaseAISystem

class AudioQualityAssessmentEngine(BaseAISystem):
    def __init__(self):
        super().__init__()
        self.system_id = "21"
        self.system_name = "Audio Quality Assessment Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Quality assessment parameters
        self.sample_rate = self.config['processing']['sample_rate']
        self.window_size = self.config['processing']['window_size']
        self.quality_thresholds = self.config['thresholds']
        self.scaler = StandardScaler()
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Assess audio quality of video content.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing audio quality assessment results
        """
        try:
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary audio quality assessment using comprehensive metrics."""
        # Extract audio from video
        audio, sr = librosa.load(video_path, sr=self.sample_rate)
        duration = len(audio) / sr
        
        # Assess audio quality
        quality_metrics = self._assess_audio_quality(audio, sr)
        quality_score = self._calculate_overall_score(quality_metrics)
        
        result = {
            'system_id': self.system_id,
            'video_path': video_path,
            'duration': duration,
            'quality_score': quality_score,
            'quality_grade': self._get_quality_grade(quality_score),
            'metrics': quality_metrics,
            'recommendations': self._generate_recommendations(quality_metrics),
            'processing_time': self._get_processing_time()
        }
        
        return result
    
    def _assess_audio_quality(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Comprehensive audio quality assessment."""
        metrics = {}
        
        # Signal-to-Noise Ratio
        metrics['snr'] = self._calculate_snr(audio)
        
        # Dynamic Range
        metrics['dynamic_range'] = self._calculate_dynamic_range(audio)
        
        # Spectral Quality
        metrics['spectral_quality'] = self._assess_spectral_quality(audio, sr)
        
        # Clipping Detection
        metrics['clipping_score'] = self._detect_clipping(audio)
        
        # Frequency Balance
        metrics['frequency_balance'] = self._assess_frequency_balance(audio, sr)
        
        # Loudness Analysis
        metrics['loudness'] = self._analyze_loudness(audio, sr)
        
        # Distortion Assessment
        metrics['distortion'] = self._assess_distortion(audio, sr)
        
        return metrics
    
    def _calculate_snr(self, audio: np.ndarray) -> float:
        """Calculate Signal-to-Noise Ratio."""
        # Estimate noise from quieter segments
        energy = np.square(audio)
        noise_threshold = np.percentile(energy, 10)
        
        signal_energy = np.mean(energy[energy > noise_threshold])
        noise_energy = np.mean(energy[energy <= noise_threshold])
        
        if noise_energy == 0:
            return 100.0  # Perfect signal
        
        snr_db = 10 * np.log10(signal_energy / noise_energy)
        return float(snr_db)
    
    def _calculate_dynamic_range(self, audio: np.ndarray) -> float:
        """Calculate dynamic range in dB."""
        rms = np.sqrt(np.mean(np.square(audio)))
        peak = np.max(np.abs(audio))
        
        if rms == 0:
            return 0.0
        
        dynamic_range = 20 * np.log10(peak / rms)
        return float(dynamic_range)
    
    def _assess_spectral_quality(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Assess spectral characteristics."""
        # Compute spectrogram
        f, t, Sxx = signal.spectrogram(audio, sr, nperseg=2048)
        
        # Spectral centroid variation
        centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
        centroid_stability = 1.0 - (np.std(centroids) / np.mean(centroids))
        
        # High-frequency content
        high_freq_energy = np.sum(Sxx[f > sr/4]) / np.sum(Sxx)
        
        return {
            'centroid_stability': float(centroid_stability),
            'high_freq_content': float(high_freq_energy),
            'spectral_rolloff': float(np.mean(librosa.feature.spectral_rolloff(y=audio, sr=sr)))
        }
    
    def _detect_clipping(self, audio: np.ndarray) -> float:
        """Detect audio clipping artifacts."""
        # Find samples near maximum amplitude
        clipped_samples = np.sum(np.abs(audio) > 0.95)
        clipping_ratio = clipped_samples / len(audio)
        
        # Convert to quality score (0-1, higher is better)
        clipping_score = max(0.0, 1.0 - clipping_ratio * 100)
        return float(clipping_score)
    
    def _assess_frequency_balance(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Assess frequency balance across different bands."""
        # Define frequency bands
        bands = {
            'low': (20, 250),
            'mid': (250, 4000),
            'high': (4000, sr//2)
        }
        
        # Compute power spectrum
        freqs, psd = signal.welch(audio, sr, nperseg=2048)
        
        band_powers = {}
        for band_name, (low, high) in bands.items():
            band_mask = (freqs >= low) & (freqs <= high)
            band_power = np.sum(psd[band_mask])
            band_powers[band_name] = float(band_power)
        
        # Calculate balance metrics
        total_power = sum(band_powers.values())
        if total_power > 0:
            balance = {f'{band}_ratio': power/total_power for band, power in band_powers.items()}
        else:
            balance = {'low_ratio': 0.0, 'mid_ratio': 0.0, 'high_ratio': 0.0}
        
        return balance
    
    def _analyze_loudness(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Analyze loudness characteristics."""
        # RMS loudness
        rms = np.sqrt(np.mean(np.square(audio)))
        
        # Peak loudness
        peak = np.max(np.abs(audio))
        
        # Loudness range (difference between loud and quiet parts)
        frame_size = sr // 10  # 100ms frames
        frame_rms = []
        for i in range(0, len(audio) - frame_size, frame_size):
            frame = audio[i:i+frame_size]
            frame_rms.append(np.sqrt(np.mean(np.square(frame))))
        
        loudness_range = np.percentile(frame_rms, 95) - np.percentile(frame_rms, 5)
        
        return {
            'rms_level': float(20 * np.log10(rms + 1e-10)),
            'peak_level': float(20 * np.log10(peak + 1e-10)),
            'loudness_range': float(20 * np.log10(loudness_range + 1e-10))
        }
    
    def _assess_distortion(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Assess harmonic distortion."""
        # Simple THD estimation using spectral analysis
        freqs, psd = signal.welch(audio, sr, nperseg=4096)
        
        # Find peaks in spectrum
        peaks, _ = signal.find_peaks(psd, height=np.max(psd) * 0.1)
        
        if len(peaks) > 1:
            # Estimate THD based on harmonic content
            fundamental_power = psd[peaks[0]]
            harmonic_power = np.sum(psd[peaks[1:min(5, len(peaks))]])
            
            if fundamental_power > 0:
                thd = harmonic_power / fundamental_power
            else:
                thd = 0.0
        else:
            thd = 0.0
        
        # Convert to quality score
        distortion_score = max(0.0, 1.0 - thd)
        
        return {
            'thd_estimate': float(thd),
            'distortion_score': float(distortion_score)
        }
    
    def _calculate_overall_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate overall quality score (0-100)."""
        weights = self.config['scoring']['weights']
        
        # Normalize individual metrics to 0-1 scale
        normalized_scores = {}
        
        # SNR score (normalize 0-60 dB to 0-1)
        normalized_scores['snr'] = min(1.0, max(0.0, metrics['snr'] / 60.0))
        
        # Dynamic range score (normalize 0-40 dB to 0-1)
        normalized_scores['dynamic_range'] = min(1.0, max(0.0, metrics['dynamic_range'] / 40.0))
        
        # Spectral quality (already 0-1)
        normalized_scores['spectral'] = metrics['spectral_quality']['centroid_stability']
        
        # Clipping score (already 0-1)
        normalized_scores['clipping'] = metrics['clipping_score']
        
        # Distortion score (already 0-1)
        normalized_scores['distortion'] = metrics['distortion']['distortion_score']
        
        # Weighted average
        overall_score = sum(score * weights.get(metric, 0.2) 
                          for metric, score in normalized_scores.items())
        
        return float(overall_score * 100)  # Convert to 0-100 scale
    
    def _get_quality_grade(self, score: float) -> str:
        """Convert quality score to letter grade."""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"
    
    def _generate_recommendations(self, metrics: Dict[str, Any]) -> List[str]:
        """Generate quality improvement recommendations."""
        recommendations = []
        
        if metrics['snr'] < 20:
            recommendations.append("Consider noise reduction - low signal-to-noise ratio detected")
        
        if metrics['clipping_score'] < 0.9:
            recommendations.append("Audio clipping detected - reduce input levels")
        
        if metrics['dynamic_range'] < 10:
            recommendations.append("Low dynamic range - avoid over-compression")
        
        balance = metrics['frequency_balance']
        if balance['low_ratio'] > 0.6:
            recommendations.append("Excessive low-frequency content - consider high-pass filtering")
        if balance['high_ratio'] < 0.1:
            recommendations.append("Limited high-frequency content - check for filtering issues")
        
        if metrics['distortion']['thd_estimate'] > 0.1:
            recommendations.append("High harmonic distortion detected - check signal chain")
        
        if not recommendations:
            recommendations.append("Audio quality is excellent - no improvements needed")
        
        return recommendations
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback processing with basic quality assessment."""
        try:
            audio, sr = librosa.load(video_path, sr=22050)
            
            # Basic quality metrics
            rms = np.sqrt(np.mean(np.square(audio)))
            peak = np.max(np.abs(audio))
            
            basic_score = 50.0  # Default score
            if peak > 0.95:
                basic_score -= 20  # Penalty for clipping
            if rms > 0.5:
                basic_score += 20  # Bonus for good signal level
            
            return {
                'system_id': self.system_id,
                'video_path': video_path,
                'quality_score': max(0, min(100, basic_score)),
                'quality_grade': self._get_quality_grade(basic_score),
                'fallback_mode': True,
                'basic_metrics': {
                    'rms_level': float(rms),
                    'peak_level': float(peak)
                }
            }
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'error': str(e),
                'quality_score': 0,
                'quality_grade': 'F'
            }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for audio quality assessment system."""
        return {
            'status': 'ready',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'config_loaded': hasattr(self, 'config')
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        try:
            import scipy
            dependencies['scipy'] = True
        except ImportError:
            dependencies['scipy'] = False
        
        try:
            import sklearn
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        return dependencies
```

STEP 4: Create config.yaml
File: src/backend/agents/ai_ml/audio_processing/audio_quality/config.yaml
```yaml
system:
  id: "21"
  name: "Audio Quality Assessment Engine"
  version: "1.0.0"
  requires_gpu: false
  
processing:
  sample_rate: 44100
  window_size: 2048
  hop_length: 512
  batch_size: 1
  timeout: 300
  max_retries: 3

thresholds:
  excellent_score: 90
  good_score: 80
  fair_score: 70
  poor_score: 60

scoring:
  weights:
    snr: 0.25
    dynamic_range: 0.20
    spectral: 0.20
    clipping: 0.20
    distortion: 0.15

quality_bands:
  low_freq: [20, 250]
  mid_freq: [250, 4000]
  high_freq: [4000, 22050]
```

STEP 6: Documentation Requirements
Create comprehensive documentation in:
docs/52-systems/02-audio-processing/21-audio-quality/README.md

Include:
- [ ] System Overview (audio quality assessment metrics)
- [ ] Technical Architecture (SNR, dynamic range, spectral analysis)
- [ ] Implementation Details (quality scoring, recommendations)
- [ ] API Specifications (quality assessment endpoints)
- [ ] Integration Requirements (video processing pipeline)
- [ ] Performance Metrics (assessment speed, accuracy)
- [ ] Testing Procedures (quality benchmarks)
- [ ] Deployment Guide (dependency installation)
- [ ] Monitoring Setup (quality metrics tracking)
- [ ] Troubleshooting Guide (audio format issues)

STEP 7: Testing Instructions
Run the system: python src/backend/agents/ai_ml/audio_processing/audio_quality/audio_quality_engine.py
Test endpoint: curl -X POST http://localhost:7777/api/v1/ai/systems/21/process -d '{"video_id": "test_video"}'

STEP 8: What to look for
- System should initialize without errors
- Health check endpoint should return "ready" status
- Processing should complete within expected time limits
- Output should show comprehensive quality metrics and scores
- Recommendations should be relevant and actionable

STEP 9: Integration verification
- Upload a test video through the UI
- Check if this system processes the video
- Verify quality scores appear in the editing timeline
- Confirm quality recommendations are displayed to users

Make this production-ready.
```

## System 22: Loop Point Detection Engine
```
/orchestrate

Implement System 22: Loop Point Detection Engine for Auriel AI.

Reference these documents:
- AURIEL_AI_48_SYSTEMS_INTEGRATION_MASTER_PLAN.md
- AURIEL_AI_48_SYSTEMS_DETAILED_IMPLEMENTATION.md

STEP 1: Install Dependencies
```bash
pip install librosa==0.10.1
pip install numpy==1.24.3
pip install scipy==1.11.2
pip install PyYAML==6.0
pip install soundfile==0.12.1
pip install scikit-learn==1.3.0
```

STEP 2: Create Directory Structure
```bash
mkdir -p src/backend/agents/ai_ml/audio_processing/loop_detection/models
mkdir -p src/backend/agents/ai_ml/audio_processing/loop_detection/utils
mkdir -p docs/52-systems/02-audio-processing/22-loop-detection
```

STEP 3: Create loop_detection_engine.py
File: src/backend/agents/ai_ml/audio_processing/loop_detection/loop_detection_engine.py
```python
import librosa
import numpy as np
import logging
from typing import List, Dict, Any, Tuple
import yaml
import os
from scipy import signal
from sklearn.metrics.pairwise import cosine_similarity
from src.backend.core.base_ai_system import BaseAISystem

class LoopPointDetectionEngine(BaseAISystem):
    def __init__(self):
        super().__init__()
        self.system_id = "22"
        self.system_name = "Loop Point Detection Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Loop detection parameters
        self.sample_rate = self.config['processing']['sample_rate']
        self.hop_length = self.config['processing']['hop_length']
        self.min_loop_duration = self.config['detection']['min_loop_duration']
        self.max_loop_duration = self.config['detection']['max_loop_duration']
        self.similarity_threshold = self.config['detection']['similarity_threshold']
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Detect potential loop points in video audio for seamless looping.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing detected loop points and analysis
        """
        try:
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary loop point detection using advanced audio analysis."""
        # Extract audio from video
        audio, sr = librosa.load(video_path, sr=self.sample_rate)
        duration = len(audio) / sr
        
        # Detect loop points
        loop_points = self._detect_loop_points(audio, sr)
        
        # Analyze loop quality
        loop_analysis = self._analyze_loop_quality(audio, sr, loop_points)
        
        result = {
            'system_id': self.system_id,
            'video_path': video_path,
            'duration': duration,
            'loop_points': loop_points,
            'loop_analysis': loop_analysis,
            'best_loops': self._rank_loop_points(loop_points, loop_analysis),
            'processing_time': self._get_processing_time()
        }
        
        return result
    
    def _detect_loop_points(self, audio: np.ndarray, sr: int) -> List[Dict[str, Any]]:
        """Detect potential loop points in audio."""
        # Extract features for comparison
        features = self._extract_loop_features(audio, sr)
        
        # Find similar segments
        loop_candidates = self._find_similar_segments(features, sr)
        
        # Refine loop points
        refined_loops = self._refine_loop_points(audio, sr, loop_candidates)
        
        return refined_loops
    
    def _extract_loop_features(self, audio: np.ndarray, sr: int) -> Dict[str, np.ndarray]:
        """Extract features for loop point detection."""
        features = {}
        
        # Chroma features for harmonic content
        features['chroma'] = librosa.feature.chroma_stft(y=audio, sr=sr, hop_length=self.hop_length)
        
        # MFCC features for timbral content
        features['mfcc'] = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13, hop_length=self.hop_length)
        
        # Spectral centroid for brightness
        features['spectral_centroid'] = librosa.feature.spectral_centroid(y=audio, sr=sr, hop_length=self.hop_length)
        
        # Tempo and beat tracking
        tempo, beats = librosa.beat.beat_track(y=audio, sr=sr, hop_length=self.hop_length)
        features['tempo'] = tempo
        features['beats'] = beats
        
        # RMS energy
        features['rms'] = librosa.feature.rms(y=audio, hop_length=self.hop_length)
        
        return features
    
    def _find_similar_segments(self, features: Dict[str, np.ndarray], sr: int) -> List[Dict[str, Any]]:
        """Find segments with similar audio characteristics."""
        candidates = []
        
        # Combine features into a single matrix
        combined_features = np.vstack([
            features['chroma'],
            features['mfcc'],
            features['spectral_centroid'],
            features['rms']
        ]).T
        
        # Sliding window comparison
        window_frames = int(self.min_loop_duration * sr / self.hop_length)
        max_window_frames = int(self.max_loop_duration * sr / self.hop_length)
        
        for window_size in range(window_frames, min(max_window_frames, combined_features.shape[0] // 2)):
            for start_idx in range(combined_features.shape[0] - 2 * window_size):
                segment1 = combined_features[start_idx:start_idx + window_size]
                
                # Look for similar segments later in the audio
                for end_search_start in range(start_idx + window_size, 
                                            combined_features.shape[0] - window_size):
                    segment2 = combined_features[end_search_start:end_search_start + window_size]
                    
                    # Calculate similarity
                    similarity = self._calculate_segment_similarity(segment1, segment2)
                    
                    if similarity > self.similarity_threshold:
                        start_time = librosa.frames_to_time(start_idx, sr=sr, hop_length=self.hop_length)
                        end_time = librosa.frames_to_time(end_search_start, sr=sr, hop_length=self.hop_length)
                        loop_duration = end_time - start_time
                        
                        candidates.append({
                            'start_time': float(start_time),
                            'end_time': float(end_time),
                            'loop_duration': float(loop_duration),
                            'similarity_score': float(similarity),
                            'segment_length': float(window_size * self.hop_length / sr)
                        })
        
        # Remove overlapping candidates and keep best ones
        return self._filter_overlapping_candidates(candidates)
    
    def _calculate_segment_similarity(self, segment1: np.ndarray, segment2: np.ndarray) -> float:
        """Calculate similarity between two audio segments."""
        # Normalize segments
        if segment1.std() > 0:
            segment1 = (segment1 - segment1.mean()) / segment1.std()
        if segment2.std() > 0:
            segment2 = (segment2 - segment2.mean()) / segment2.std()
        
        # Calculate cosine similarity
        similarity_matrix = cosine_similarity(segment1, segment2)
        
        # Use diagonal correlation as similarity measure
        diagonal_corr = np.mean(np.diag(similarity_matrix))
        
        return max(0.0, diagonal_corr)
    
    def _filter_overlapping_candidates(self, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter overlapping loop candidates and keep the best ones."""
        if not candidates:
            return []
        
        # Sort by similarity score
        sorted_candidates = sorted(candidates, key=lambda x: x['similarity_score'], reverse=True)
        
        filtered = []
        for candidate in sorted_candidates:
            # Check if this candidate overlaps with any already selected
            overlaps = False
            for selected in filtered:
                if (abs(candidate['start_time'] - selected['start_time']) < 1.0 or
                    abs(candidate['end_time'] - selected['end_time']) < 1.0):
                    overlaps = True
                    break
            
            if not overlaps:
                filtered.append(candidate)
            
            # Limit number of candidates
            if len(filtered) >= self.config['detection']['max_candidates']:
                break
        
        return filtered
    
    def _refine_loop_points(self, audio: np.ndarray, sr: int, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Refine loop points for smoother transitions."""
        refined = []
        
        for candidate in candidates:
            start_idx = int(candidate['start_time'] * sr)
            end_idx = int(candidate['end_time'] * sr)
            
            # Find zero crossings near the proposed points for smoother transitions
            refined_start = self._find_nearest_zero_crossing(audio, start_idx, sr)
            refined_end = self._find_nearest_zero_crossing(audio, end_idx, sr)
            
            # Calculate crossfade parameters
            crossfade_length = min(int(0.1 * sr), (refined_end - refined_start) // 10)  # 100ms or 10% of loop
            
            refined_candidate = candidate.copy()
            refined_candidate.update({
                'refined_start_time': float(refined_start / sr),
                'refined_end_time': float(refined_end / sr),
                'crossfade_length': float(crossfade_length / sr),
                'transition_quality': self._assess_transition_quality(audio, refined_start, refined_end, crossfade_length)
            })
            
            refined.append(refined_candidate)
        
        return refined
    
    def _find_nearest_zero_crossing(self, audio: np.ndarray, target_idx: int, sr: int, 
                                  search_window: float = 0.05) -> int:
        """Find nearest zero crossing for smooth loop transition."""
        search_samples = int(search_window * sr)
        start_search = max(0, target_idx - search_samples)
        end_search = min(len(audio), target_idx + search_samples)
        
        # Find zero crossings in the search window
        zero_crossings = []
        for i in range(start_search, end_search - 1):
            if audio[i] * audio[i + 1] <= 0:  # Sign change indicates zero crossing
                zero_crossings.append(i)
        
        if zero_crossings:
            # Return closest zero crossing to target
            closest = min(zero_crossings, key=lambda x: abs(x - target_idx))
            return closest
        else:
            # No zero crossing found, return original target
            return target_idx
    
    def _assess_transition_quality(self, audio: np.ndarray, start_idx: int, end_idx: int, 
                                 crossfade_length: int) -> float:
        """Assess the quality of loop transition."""
        if end_idx >= len(audio) or start_idx < 0:
            return 0.0
        
        # Compare audio segments at start and end points
        comparison_length = min(crossfade_length * 2, (end_idx - start_idx) // 4)
        
        if start_idx + comparison_length >= len(audio) or end_idx - comparison_length < 0:
            return 0.5  # Default quality if not enough audio
        
        start_segment = audio[start_idx:start_idx + comparison_length]
        end_segment = audio[end_idx - comparison_length:end_idx]
        
        # Calculate correlation
        if len(start_segment) == len(end_segment) and len(start_segment) > 0:
            correlation = np.corrcoef(start_segment, end_segment)[0, 1]
            if np.isnan(correlation):
                correlation = 0.0
        else:
            correlation = 0.0
        
        # Also check amplitude matching
        start_rms = np.sqrt(np.mean(start_segment ** 2))
        end_rms = np.sqrt(np.mean(end_segment ** 2))
        
        if start_rms > 0 and end_rms > 0:
            amplitude_match = min(start_rms, end_rms) / max(start_rms, end_rms)
        else:
            amplitude_match = 0.0
        
        # Combine correlation and amplitude matching
        quality_score = (abs(correlation) * 0.7 + amplitude_match * 0.3)
        return float(max(0.0, min(1.0, quality_score)))
    
    def _analyze_loop_quality(self, audio: np.ndarray, sr: int, loop_points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze overall quality of detected loop points."""
        if not loop_points:
            return {
                'total_loops_found': 0,
                'average_similarity': 0.0,
                'average_transition_quality': 0.0,
                'loop_duration_distribution': []
            }
        
        similarities = [lp['similarity_score'] for lp in loop_points]
        transition_qualities = [lp.get('transition_quality', 0.0) for lp in loop_points]
        durations = [lp['loop_duration'] for lp in loop_points]
        
        return {
            'total_loops_found': len(loop_points),
            'average_similarity': float(np.mean(similarities)),
            'max_similarity': float(np.max(similarities)),
            'average_transition_quality': float(np.mean(transition_qualities)),
            'loop_duration_distribution': {
                'min': float(np.min(durations)),
                'max': float(np.max(durations)),
                'mean': float(np.mean(durations)),
                'std': float(np.std(durations))
            },
            'quality_categories': self._categorize_loop_quality(loop_points)
        }
    
    def _categorize_loop_quality(self, loop_points: List[Dict[str, Any]]) -> Dict[str, int]:
        """Categorize loops by quality."""
        categories = {'excellent': 0, 'good': 0, 'fair': 0, 'poor': 0}
        
        for loop in loop_points:
            overall_quality = (loop['similarity_score'] * 0.6 + 
                             loop.get('transition_quality', 0.0) * 0.4)
            
            if overall_quality >= 0.8:
                categories['excellent'] += 1
            elif overall_quality >= 0.6:
                categories['good'] += 1
            elif overall_quality >= 0.4:
                categories['fair'] += 1
            else:
                categories['poor'] += 1
        
        return categories
    
    def _rank_loop_points(self, loop_points: List[Dict[str, Any]], 
                         analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Rank loop points by overall quality."""
        if not loop_points:
            return []
        
        # Calculate composite score for each loop
        for loop in loop_points:
            similarity_score = loop['similarity_score']
            transition_quality = loop.get('transition_quality', 0.0)
            duration_score = self._score_duration(loop['loop_duration'])
            
            # Composite scoring
            composite_score = (similarity_score * 0.4 + 
                             transition_quality * 0.4 + 
                             duration_score * 0.2)
            
            loop['composite_score'] = float(composite_score)
            loop['rank_category'] = self._get_rank_category(composite_score)
        
        # Sort by composite score
        ranked_loops = sorted(loop_points, key=lambda x: x['composite_score'], reverse=True)
        
        return ranked_loops[:self.config['detection']['max_results']]
    
    def _score_duration(self, duration: float) -> float:
        """Score loop duration (prefer certain durations)."""
        # Prefer loops between 2-30 seconds
        if 2.0 <= duration <= 30.0:
            return 1.0
        elif 1.0 <= duration < 2.0 or 30.0 < duration <= 60.0:
            return 0.7
        elif 0.5 <= duration < 1.0 or 60.0 < duration <= 120.0:
            return 0.4
        else:
            return 0.1
    
    def _get_rank_category(self, score: float) -> str:
        """Convert composite score to rank category."""
        if score >= 0.8:
            return "excellent"
        elif score >= 0.6:
            return "good"
        elif score >= 0.4:
            return "fair"
        else:
            return "poor"
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback processing with basic loop detection."""
        try:
            audio, sr = librosa.load(video_path, sr=22050)
            duration = len(audio) / sr
            
            # Simple beat-based loop detection
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
            beat_times = librosa.frames_to_time(beats, sr=sr)
            
            # Create loop candidates based on beat multiples
            basic_loops = []
            if len(beat_times) > 8:  # Need at least 8 beats
                for i in range(len(beat_times) - 4):
                    for length in [4, 8, 16]:  # 4, 8, or 16 beat loops
                        if i + length < len(beat_times):
                            start_time = beat_times[i]
                            end_time = beat_times[i + length]
                            
                            basic_loops.append({
                                'start_time': float(start_time),
                                'end_time': float(end_time),
                                'loop_duration': float(end_time - start_time),
                                'similarity_score': 0.5,  # Default score
                                'transition_quality': 0.5,
                                'composite_score': 0.5,
                                'rank_category': 'fair',
                                'fallback_mode': True
                            })
            
            return {
                'system_id': self.system_id,
                'video_path': video_path,
                'duration': duration,
                'loop_points': basic_loops[:5],  # Limit results
                'fallback_mode': True,
                'loop_analysis': {
                    'total_loops_found': len(basic_loops[:5]),
                    'average_similarity': 0.5,
                    'average_transition_quality': 0.5
                }
            }
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'error': str(e),
                'loop_points': []
            }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for loop point detection system."""
        return {
            'status': 'ready',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'config_loaded': hasattr(self, 'config')
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        try:
            import scipy
            dependencies['scipy'] = True
        except ImportError:
            dependencies['scipy'] = False
        
        try:
            import sklearn
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        return dependencies
```

STEP 4: Create config.yaml
File: src/backend/agents/ai_ml/audio_processing/loop_detection/config.yaml
```yaml
system:
  id: "22"
  name: "Loop Point Detection Engine"
  version: "1.0.0"
  requires_gpu: false
  
processing:
  sample_rate: 44100
  hop_length: 512
  batch_size: 1
  timeout: 300
  max_retries: 3

detection:
  min_loop_duration: 0.5  # seconds
  max_loop_duration: 120.0  # seconds
  similarity_threshold: 0.7
  max_candidates: 20
  max_results: 10
  crossfade_duration: 0.1  # seconds

analysis:
  feature_weights:
    chroma: 0.3
    mfcc: 0.3
    spectral_centroid: 0.2
    rms: 0.2
  
quality_thresholds:
  excellent: 0.8
  good: 0.6
  fair: 0.4
```

STEP 6: Documentation Requirements
Create comprehensive documentation in:
docs/52-systems/02-audio-processing/22-loop-detection/README.md

Include:
- [ ] System Overview (loop point detection for seamless loops)
- [ ] Technical Architecture (similarity analysis, feature extraction)
- [ ] Implementation Details (segment comparison, transition quality)
- [ ] API Specifications (loop detection endpoints)
- [ ] Integration Requirements (video editing pipeline)
- [ ] Performance Metrics (detection accuracy, processing speed)
- [ ] Testing Procedures (loop quality benchmarks)
- [ ] Deployment Guide (dependency installation)
- [ ] Monitoring Setup (loop detection metrics)
- [ ] Troubleshooting Guide (audio analysis issues)

STEP 7: Testing Instructions
Run the system: python src/backend/agents/ai_ml/audio_processing/loop_detection/loop_detection_engine.py
Test endpoint: curl -X POST http://localhost:7777/api/v1/ai/systems/22/process -d '{"video_id": "test_video"}'

STEP 8: What to look for
- System should initialize without errors
- Health check endpoint should return "ready" status
- Processing should complete within expected time limits
- Output should show detected loop points with quality scores
- Loop transitions should be smooth and seamless

STEP 9: Integration verification
- Upload a test video through the UI
- Check if this system processes the video
- Verify loop points appear in the editing timeline
- Confirm users can create seamless loops from suggestions

Make this production-ready.
```

## System 23: Viral Prediction Engine
```
/orchestrate

Implement System 23: Viral Prediction Engine for Auriel AI.

Reference these documents:
- AURIEL_AI_48_SYSTEMS_INTEGRATION_MASTER_PLAN.md
- AURIEL_AI_48_SYSTEMS_DETAILED_IMPLEMENTATION.md

STEP 1: Install Dependencies
```bash
pip install scikit-learn==1.3.0
pip install xgboost==1.7.6
pip install pandas==2.1.0
pip install numpy==1.24.3
pip install PyYAML==6.0
pip install librosa==0.10.1
pip install joblib==1.3.2
```

STEP 2: Create Directory Structure
```bash
mkdir -p src/backend/agents/ai_ml/audio_processing/viral_prediction/models
mkdir -p src/backend/agents/ai_ml/audio_processing/viral_prediction/utils
mkdir -p docs/52-systems/02-audio-processing/23-viral-prediction
```

STEP 3: Create viral_prediction_engine.py
File: src/backend/agents/ai_ml/audio_processing/viral_prediction/viral_prediction_engine.py
```python
import numpy as np
import pandas as pd
import logging
from typing import List, Dict, Any, Optional
import yaml
import os
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import xgboost as xgb
import librosa
from src.backend.core.base_ai_system import BaseAISystem

class ViralPredictionEngine(BaseAISystem):
    def __init__(self):
        super().__init__()
        self.system_id = "23"
        self.system_name = "Viral Prediction Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Viral prediction parameters
        self.feature_weights = self.config['prediction']['feature_weights']
        self.viral_threshold = self.config['prediction']['viral_threshold']
        self.sample_rate = self.config['audio']['sample_rate']
        
        # Initialize models
        self.scaler = StandardScaler()
        self.rf_model = RandomForestRegressor(
            n_estimators=self.config['models']['random_forest']['n_estimators'],
            random_state=42
        )
        self.xgb_model = xgb.XGBRegressor(
            n_estimators=self.config['models']['xgboost']['n_estimators'],
            learning_rate=self.config['models']['xgboost']['learning_rate'],
            random_state=42
        )
        
        self.models_trained = False
        self._load_pretrained_models()
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Predict viral potential of video content based on audio and metadata features.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing viral prediction results
        """
        try:
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary viral prediction using machine learning models."""
        # Extract features from audio
        audio_features = self._extract_audio_features(video_path)
        
        # Extract metadata features
        metadata_features = self._extract_metadata_features(metadata or {})
        
        # Combine all features
        combined_features = {**audio_features, **metadata_features}
        
        # Make prediction
        prediction_results = self._predict_viral_potential(combined_features)
        
        result = {
            'system_id': self.system_id,
            'video_path': video_path,
            'viral_score': prediction_results['viral_score'],
            'viral_probability': prediction_results['viral_probability'],
            'prediction_confidence': prediction_results['confidence'],
            'viral_category': prediction_results['category'],
            'key_factors': prediction_results['key_factors'],
            'recommendations': prediction_results['recommendations'],
            'feature_importance': prediction_results['feature_importance'],
            'processing_time': self._get_processing_time()
        }
        
        return result
    
    def _extract_audio_features(self, video_path: str) -> Dict[str, float]:
        """Extract audio features relevant to viral potential."""
        try:
            # Load audio
            audio, sr = librosa.load(video_path, sr=self.sample_rate)
            duration = len(audio) / sr
            
            features = {}
            
            # Energy and dynamics
            rms = librosa.feature.rms(y=audio)[0]
            features['energy_mean'] = float(np.mean(rms))
            features['energy_std'] = float(np.std(rms))
            features['energy_max'] = float(np.max(rms))
            
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
            features['spectral_centroid_mean'] = float(np.mean(spectral_centroids))
            features['spectral_centroid_std'] = float(np.std(spectral_centroids))
            
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
            features['spectral_rolloff_mean'] = float(np.mean(spectral_rolloff))
            
            zero_crossing_rate = librosa.feature.zero_crossing_rate(audio)[0]
            features['zero_crossing_rate_mean'] = float(np.mean(zero_crossing_rate))
            
            # MFCCs for timbral characteristics
            mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)
            for i in range(13):
                features[f'mfcc_{i}_mean'] = float(np.mean(mfccs[i]))
                features[f'mfcc_{i}_std'] = float(np.std(mfccs[i]))
            
            # Tempo and rhythm
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
            features['tempo'] = float(tempo)
            features['beat_strength'] = float(np.mean(librosa.util.sync(rms, beats)))
            
            # Chroma features (harmonic content)
            chroma = librosa.feature.chroma_stft(y=audio, sr=sr)
            features['chroma_deviation'] = float(np.std(np.mean(chroma, axis=1)))
            features['chroma_energy'] = float(np.sum(chroma))
            
            # Spectral contrast
            contrast = librosa.feature.spectral_contrast(y=audio, sr=sr)
            features['spectral_contrast_mean'] = float(np.mean(contrast))
            
            # Audio quality indicators
            features['duration'] = duration
            features['dynamic_range'] = float(20 * np.log10(np.max(np.abs(audio)) / (np.mean(rms) + 1e-10)))
            
            return features
            
        except Exception as e:
            self.logger.error(f"Audio feature extraction failed: {e}")
            return self._get_default_audio_features()
    
    def _extract_metadata_features(self, metadata: Dict[str, Any]) -> Dict[str, float]:
        """Extract features from video metadata."""
        features = {}
        
        # Video properties
        features['video_duration'] = float(metadata.get('duration', 0))
        features['video_width'] = float(metadata.get('width', 1920))
        features['video_height'] = float(metadata.get('height', 1080))
        features['aspect_ratio'] = features['video_width'] / max(features['video_height'], 1)
        
        # Content indicators
        features['has_music'] = float(metadata.get('has_music', False))
        features['has_speech'] = float(metadata.get('has_speech', False))
        features['has_effects'] = float(metadata.get('has_effects', False))
        
        # Timing features
        features['upload_hour'] = float(metadata.get('upload_time', {}).get('hour', 12))
        features['upload_day_of_week'] = float(metadata.get('upload_time', {}).get('day_of_week', 1))
        
        # Platform-specific features
        features['platform_tiktok'] = float(metadata.get('platform', '') == 'tiktok')
        features['platform_instagram'] = float(metadata.get('platform', '') == 'instagram')
        features['platform_youtube'] = float(metadata.get('platform', '') == 'youtube')
        
        # Content category (encoded)
        category_encoding = {
            'music': 1.0, 'dance': 2.0, 'comedy': 3.0, 'education': 4.0,
            'lifestyle': 5.0, 'food': 6.0, 'travel': 7.0, 'gaming': 8.0,
            'sports': 9.0, 'other': 0.0
        }
        features['content_category'] = category_encoding.get(metadata.get('category', 'other'), 0.0)
        
        # Engagement predictors
        features['hashtag_count'] = float(len(metadata.get('hashtags', [])))
        features['description_length'] = float(len(metadata.get('description', '')))
        features['has_trending_sounds'] = float(metadata.get('has_trending_sounds', False))
        
        return features
    
    def _predict_viral_potential(self, features: Dict[str, float]) -> Dict[str, Any]:
        """Predict viral potential using trained models."""
        # Convert features to array
        feature_array = self._features_to_array(features)
        
        if self.models_trained:
            # Use trained models
            rf_prediction = self.rf_model.predict([feature_array])[0]
            xgb_prediction = self.xgb_model.predict([feature_array])[0]
            
            # Ensemble prediction (weighted average)
            viral_score = (rf_prediction * 0.6 + xgb_prediction * 0.4)
            
            # Get feature importance
            feature_importance = self._get_feature_importance(features)
            
        else:
            # Use rule-based prediction as fallback
            viral_score = self._rule_based_prediction(features)
            feature_importance = self._get_rule_based_importance(features)
        
        # Normalize score to 0-100 range
        viral_score = max(0, min(100, viral_score))
        
        # Calculate probability and confidence
        viral_probability = viral_score / 100.0
        confidence = self._calculate_confidence(features, viral_score)
        
        # Categorize prediction
        category = self._categorize_prediction(viral_score)
        
        # Identify key factors
        key_factors = self._identify_key_factors(feature_importance, features)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(features, viral_score)
        
        return {
            'viral_score': float(viral_score),
            'viral_probability': float(viral_probability),
            'confidence': float(confidence),
            'category': category,
            'key_factors': key_factors,
            'recommendations': recommendations,
            'feature_importance': feature_importance
        }
    
    def _features_to_array(self, features: Dict[str, float]) -> np.ndarray:
        """Convert feature dict to numpy array."""
        # Define expected feature order
        expected_features = [
            'energy_mean', 'energy_std', 'spectral_centroid_mean', 'tempo',
            'duration', 'video_duration', 'aspect_ratio', 'has_music',
            'has_speech', 'platform_tiktok', 'hashtag_count', 'content_category'
        ]
        
        # Add MFCC features
        for i in range(13):
            expected_features.extend([f'mfcc_{i}_mean', f'mfcc_{i}_std'])
        
        # Create array with default values
        feature_array = []
        for feature_name in expected_features:
            feature_array.append(features.get(feature_name, 0.0))
        
        return np.array(feature_array)
    
    def _rule_based_prediction(self, features: Dict[str, float]) -> float:
        """Rule-based viral prediction as fallback."""
        score = 50.0  # Base score
        
        # Audio quality factors
        if features.get('energy_mean', 0) > 0.3:
            score += 15
        if features.get('tempo', 0) > 120:
            score += 10
        if 80 < features.get('tempo', 0) < 140:  # Good dance tempo
            score += 5
        
        # Duration factors
        duration = features.get('video_duration', features.get('duration', 0))
        if 15 <= duration <= 60:  # Optimal duration
            score += 20
        elif duration < 15:
            score -= 10
        elif duration > 180:
            score -= 15
        
        # Content factors
        if features.get('has_music', 0):
            score += 15
        if features.get('platform_tiktok', 0):
            score += 10
        if features.get('hashtag_count', 0) > 5:
            score += 5
        
        # Category bonuses
        if features.get('content_category', 0) in [1.0, 2.0, 3.0]:  # Music, dance, comedy
            score += 10
        
        return score
    
    def _get_feature_importance(self, features: Dict[str, float]) -> Dict[str, float]:
        """Get feature importance from trained models."""
        if hasattr(self.rf_model, 'feature_importances_'):
            # Get feature names and importance
            feature_names = list(features.keys())[:len(self.rf_model.feature_importances_)]
            importances = self.rf_model.feature_importances_
            
            # Create importance dict
            importance_dict = {}
            for name, importance in zip(feature_names, importances):
                importance_dict[name] = float(importance)
            
            return importance_dict
        else:
            return self._get_rule_based_importance(features)
    
    def _get_rule_based_importance(self, features: Dict[str, float]) -> Dict[str, float]:
        """Get rule-based feature importance."""
        return {
            'tempo': 0.15,
            'energy_mean': 0.12,
            'video_duration': 0.10,
            'has_music': 0.10,
            'platform_tiktok': 0.08,
            'content_category': 0.08,
            'hashtag_count': 0.06,
            'spectral_centroid_mean': 0.05,
            'has_speech': 0.04,
            'aspect_ratio': 0.03
        }
    
    def _calculate_confidence(self, features: Dict[str, float], viral_score: float) -> float:
        """Calculate prediction confidence."""
        confidence = 0.7  # Base confidence
        
        # Increase confidence if we have key features
        if features.get('has_music', 0):
            confidence += 0.1
        if features.get('tempo', 0) > 0:
            confidence += 0.1
        if features.get('video_duration', 0) > 0:
            confidence += 0.1
        
        # Adjust based on score extremes (more confident about clear cases)
        if viral_score > 80 or viral_score < 20:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _categorize_prediction(self, score: float) -> str:
        """Categorize viral prediction."""
        if score >= 80:
            return "High Viral Potential"
        elif score >= 60:
            return "Medium Viral Potential"
        elif score >= 40:
            return "Low-Medium Viral Potential"
        elif score >= 20:
            return "Low Viral Potential"
        else:
            return "Very Low Viral Potential"
    
    def _identify_key_factors(self, feature_importance: Dict[str, float], 
                            features: Dict[str, float]) -> List[Dict[str, Any]]:
        """Identify key factors contributing to viral potential."""
        # Sort features by importance
        sorted_features = sorted(feature_importance.items(), 
                               key=lambda x: x[1], reverse=True)[:5]
        
        key_factors = []
        for feature_name, importance in sorted_features:
            feature_value = features.get(feature_name, 0)
            
            key_factors.append({
                'factor': feature_name,
                'importance': float(importance),
                'value': float(feature_value),
                'impact': self._describe_factor_impact(feature_name, feature_value)
            })
        
        return key_factors
    
    def _describe_factor_impact(self, factor_name: str, value: float) -> str:
        """Describe the impact of a specific factor."""
        descriptions = {
            'tempo': f"Tempo of {value:.0f} BPM - {'Good for dancing' if 100 < value < 140 else 'May limit engagement'}",
            'energy_mean': f"Energy level {value:.2f} - {'High energy content' if value > 0.3 else 'Low energy may reduce engagement'}",
            'video_duration': f"Duration {value:.0f}s - {'Optimal length' if 15 <= value <= 60 else 'May be too long/short'}",
            'has_music': f"{'Contains music' if value else 'No music detected'} - Music increases viral potential",
            'platform_tiktok': f"{'TikTok platform' if value else 'Other platform'} - TikTok favors viral content",
            'hashtag_count': f"{value:.0f} hashtags - {'Good discoverability' if value >= 5 else 'Could use more hashtags'}"
        }
        
        return descriptions.get(factor_name, f"{factor_name}: {value:.2f}")
    
    def _generate_recommendations(self, features: Dict[str, float], 
                                viral_score: float) -> List[str]:
        """Generate recommendations to improve viral potential."""
        recommendations = []
        
        # Duration recommendations
        duration = features.get('video_duration', features.get('duration', 0))
        if duration > 60:
            recommendations.append("Consider shortening video to 15-60 seconds for better engagement")
        elif duration < 15:
            recommendations.append("Video might benefit from being slightly longer (15-30s)")
        
        # Audio recommendations
        if not features.get('has_music', 0):
            recommendations.append("Add background music to increase viral potential")
        
        tempo = features.get('tempo', 0)
        if tempo > 0 and (tempo < 100 or tempo > 140):
            recommendations.append("Consider music with 100-140 BPM for better danceability")
        
        # Energy recommendations
        if features.get('energy_mean', 0) < 0.2:
            recommendations.append("Increase audio energy/volume for more engaging content")
        
        # Platform recommendations
        if not features.get('platform_tiktok', 0) and viral_score < 60:
            recommendations.append("Consider posting on TikTok for higher viral potential")
        
        # Hashtag recommendations
        if features.get('hashtag_count', 0) < 5:
            recommendations.append("Use more relevant hashtags (aim for 5-10) to improve discoverability")
        
        # Content category recommendations
        category = features.get('content_category', 0)
        if category == 0:
            recommendations.append("Consider music, dance, or comedy content for higher viral potential")
        
        if viral_score > 70:
            recommendations.append("Great viral potential! Consider posting during peak hours for maximum reach")
        
        return recommendations
    
    def _get_default_audio_features(self) -> Dict[str, float]:
        """Return default audio features when extraction fails."""
        features = {
            'energy_mean': 0.1, 'energy_std': 0.05, 'energy_max': 0.2,
            'spectral_centroid_mean': 1000.0, 'spectral_centroid_std': 500.0,
            'spectral_rolloff_mean': 2000.0, 'zero_crossing_rate_mean': 0.1,
            'tempo': 120.0, 'beat_strength': 0.1, 'chroma_deviation': 0.5,
            'chroma_energy': 10.0, 'spectral_contrast_mean': 20.0,
            'duration': 30.0, 'dynamic_range': 20.0
        }
        
        # Add MFCC defaults
        for i in range(13):
            features[f'mfcc_{i}_mean'] = 0.0
            features[f'mfcc_{i}_std'] = 1.0
        
        return features
    
    def _load_pretrained_models(self):
        """Load pre-trained models if available."""
        models_dir = os.path.join(os.path.dirname(__file__), 'models')
        rf_path = os.path.join(models_dir, 'viral_rf_model.pkl')
        xgb_path = os.path.join(models_dir, 'viral_xgb_model.pkl')
        scaler_path = os.path.join(models_dir, 'viral_scaler.pkl')
        
        try:
            if os.path.exists(rf_path):
                self.rf_model = joblib.load(rf_path)
            if os.path.exists(xgb_path):
                self.xgb_model = joblib.load(xgb_path)
            if os.path.exists(scaler_path):
                self.scaler = joblib.load(scaler_path)
                
            self.models_trained = True
            self.logger.info("Pre-trained models loaded successfully")
        except Exception as e:
            self.logger.warning(f"Could not load pre-trained models: {e}")
            self.models_trained = False
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback processing with simplified viral prediction."""
        try:
            # Simple rule-based prediction
            features = self._get_default_audio_features()
            metadata_features = self._extract_metadata_features(metadata or {})
            combined_features = {**features, **metadata_features}
            
            viral_score = self._rule_based_prediction(combined_features)
            
            return {
                'system_id': self.system_id,
                'video_path': video_path,
                'viral_score': viral_score,
                'viral_probability': viral_score / 100.0,
                'prediction_confidence': 0.5,
                'viral_category': self._categorize_prediction(viral_score),
                'fallback_mode': True,
                'recommendations': ["Upload during peak hours", "Use trending hashtags", "Keep content engaging"]
            }
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'error': str(e),
                'viral_score': 50.0,
                'viral_probability': 0.5
            }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for viral prediction system."""
        return {
            'status': 'ready',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'models_trained': self.models_trained,
            'dependencies': self._check_dependencies(),
            'config_loaded': hasattr(self, 'config')
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import sklearn
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        try:
            import xgboost
            dependencies['xgboost'] = True
        except ImportError:
            dependencies['xgboost'] = False
        
        try:
            import pandas
            dependencies['pandas'] = True
        except ImportError:
            dependencies['pandas'] = False
        
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        return dependencies
```

STEP 4: Create config.yaml
File: src/backend/agents/ai_ml/audio_processing/viral_prediction/config.yaml
```yaml
system:
  id: "23"
  name: "Viral Prediction Engine"
  version: "1.0.0"
  requires_gpu: false
  
audio:
  sample_rate: 22050
  
processing:
  batch_size: 1
  timeout: 300
  max_retries: 3

prediction:
  viral_threshold: 70.0
  feature_weights:
    audio_features: 0.4
    content_features: 0.3
    metadata_features: 0.2
    platform_features: 0.1

models:
  random_forest:
    n_estimators: 100
    max_depth: 10
    random_state: 42
  
  xgboost:
    n_estimators: 100
    learning_rate: 0.1
    max_depth: 6
    random_state: 42

categories:
  high_viral: 80
  medium_viral: 60
  low_medium_viral: 40
  low_viral: 20

content_categories:
  music: 1
  dance: 2
  comedy: 3
  education: 4
  lifestyle: 5
  food: 6
  travel: 7
  gaming: 8
  sports: 9
  other: 0
```

STEP 6: Documentation Requirements
Create comprehensive documentation in:
docs/52-systems/02-audio-processing/23-viral-prediction/README.md

Include:
- [ ] System Overview (viral potential prediction using ML)
- [ ] Technical Architecture (random forest, XGBoost, feature engineering)
- [ ] Implementation Details (audio features, metadata analysis)
- [ ] API Specifications (viral prediction endpoints)
- [ ] Integration Requirements (content optimization pipeline)
- [ ] Performance Metrics (prediction accuracy, model performance)
- [ ] Testing Procedures (viral prediction benchmarks)
- [ ] Deployment Guide (model training, dependency installation)
- [ ] Monitoring Setup (prediction metrics, model drift)
- [ ] Troubleshooting Guide (model loading, feature extraction issues)

STEP 7: Testing Instructions
Run the system: python src/backend/agents/ai_ml/audio_processing/viral_prediction/viral_prediction_engine.py
Test endpoint: curl -X POST http://localhost:7777/api/v1/ai/systems/23/process -d '{"video_id": "test_video"}'

STEP 8: What to look for
- System should initialize without errors
- Health check endpoint should return "ready" status
- Processing should complete within expected time limits
- Output should show viral scores with confidence levels
- Recommendations should be actionable and relevant

STEP 9: Integration verification
- Upload a test video through the UI
- Check if this system processes the video
- Verify viral scores appear in content analytics
- Confirm recommendations are displayed to content creators

Make this production-ready.
```

## System 24: Trend Analysis System
```
/orchestrate

Implement System 24: Trend Analysis System for Auriel AI.

Reference these documents:
- AURIEL_AI_48_SYSTEMS_INTEGRATION_MASTER_PLAN.md
- AURIEL_AI_48_SYSTEMS_DETAILED_IMPLEMENTATION.md

STEP 1: Install Dependencies
```bash
pip install pandas==2.1.0
pip install scikit-learn==1.3.0
pip install numpy==1.24.3
pip install PyYAML==6.0
pip install librosa==0.10.1
pip install matplotlib==3.7.2
pip install seaborn==0.12.2
pip install statsmodels==0.14.0
```

STEP 2: Create Directory Structure
```bash
mkdir -p src/backend/agents/ai_ml/audio_processing/trend_analysis/models
mkdir -p src/backend/agents/ai_ml/audio_processing/trend_analysis/utils
mkdir -p docs/52-systems/02-audio-processing/24-trend-analysis
```

STEP 3: Create trend_analysis_engine.py
File: src/backend/agents/ai_ml/audio_processing/trend_analysis/trend_analysis_engine.py
```python
import pandas as pd
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
import yaml
import os
from datetime import datetime, timedelta
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import librosa
from collections import defaultdict, Counter
from src.backend.core.base_ai_system import BaseAISystem

class TrendAnalysisSystem(BaseAISystem):
    def __init__(self):
        super().__init__()
        self.system_id = "24"
        self.system_name = "Trend Analysis System"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Trend analysis parameters
        self.sample_rate = self.config['audio']['sample_rate']
        self.trend_window_days = self.config['analysis']['trend_window_days']
        self.min_samples_for_trend = self.config['analysis']['min_samples_for_trend']
        self.clustering_n_clusters = self.config['clustering']['n_clusters']
        
        # Initialize components
        self.scaler = StandardScaler()
        self.pca = PCA(n_components=self.config['clustering']['pca_components'])
        self.kmeans = KMeans(n_clusters=self.clustering_n_clusters, random_state=42)
        
        # Trend storage
        self.trend_data = defaultdict(list)
        self.audio_fingerprints = []
        self.content_metadata = []
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Analyze video for trending patterns and update trend database.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing trend analysis results
        """
        try:
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary trend analysis using comprehensive audio and metadata analysis."""
        # Extract audio fingerprint
        audio_fingerprint = self._extract_audio_fingerprint(video_path)
        
        # Extract content features
        content_features = self._extract_content_features(metadata or {})
        
        # Analyze current trends
        trend_analysis = self._analyze_current_trends(audio_fingerprint, content_features)
        
        # Update trend database
        self._update_trend_database(audio_fingerprint, content_features, metadata)
        
        # Generate trend insights
        trend_insights = self._generate_trend_insights(trend_analysis)
        
        result = {
            'system_id': self.system_id,
            'video_path': video_path,
            'trending_score': trend_analysis['trending_score'],
            'trend_category': trend_analysis['trend_category'],
            'similar_trends': trend_analysis['similar_trends'],
            'emerging_patterns': trend_analysis['emerging_patterns'],
            'trend_insights': trend_insights,
            'recommendations': self._generate_trend_recommendations(trend_analysis),
            'processing_time': self._get_processing_time()
        }
        
        return result
    
    def _extract_audio_fingerprint(self, video_path: str) -> Dict[str, Any]:
        """Extract distinctive audio fingerprint for trend matching."""
        try:
            # Load audio
            audio, sr = librosa.load(video_path, sr=self.sample_rate)
            duration = len(audio) / sr
            
            fingerprint = {}
            
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
            fingerprint['spectral_centroid_mean'] = float(np.mean(spectral_centroids))
            fingerprint['spectral_centroid_std'] = float(np.std(spectral_centroids))
            
            # MFCCs (reduced set for efficiency)
            mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=8)
            for i in range(8):
                fingerprint[f'mfcc_{i}'] = float(np.mean(mfccs[i]))
            
            # Tempo and rhythm
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
            fingerprint['tempo'] = float(tempo)
            fingerprint['beat_consistency'] = self._calculate_beat_consistency(beats, sr)
            
            # Chroma (key/harmony)
            chroma = librosa.feature.chroma_stft(y=audio, sr=sr)
            chroma_mean = np.mean(chroma, axis=1)
            dominant_chroma = np.argmax(chroma_mean)
            fingerprint['dominant_key'] = int(dominant_chroma)
            fingerprint['key_strength'] = float(chroma_mean[dominant_chroma])
            
            # Energy distribution
            rms = librosa.feature.rms(y=audio)[0]
            fingerprint['energy_mean'] = float(np.mean(rms))
            fingerprint['energy_variation'] = float(np.std(rms) / (np.mean(rms) + 1e-10))
            
            # Spectral rolloff and bandwidth
            rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
            bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sr)[0]
            fingerprint['spectral_rolloff'] = float(np.mean(rolloff))
            fingerprint['spectral_bandwidth'] = float(np.mean(bandwidth))
            
            # Duration and structure
            fingerprint['duration'] = duration
            fingerprint['structure_complexity'] = self._analyze_structure_complexity(audio, sr)
            
            return fingerprint
            
        except Exception as e:
            self.logger.error(f"Audio fingerprint extraction failed: {e}")
            return self._get_default_fingerprint()
    
    def _calculate_beat_consistency(self, beats: np.ndarray, sr: int) -> float:
        """Calculate consistency of beat timing."""
        if len(beats) < 3:
            return 0.0
        
        beat_times = librosa.frames_to_time(beats, sr=sr)
        beat_intervals = np.diff(beat_times)
        
        if len(beat_intervals) == 0:
            return 0.0
        
        # Consistency is inverse of coefficient of variation
        mean_interval = np.mean(beat_intervals)
        std_interval = np.std(beat_intervals)
        
        if mean_interval == 0:
            return 0.0
        
        consistency = 1.0 - min(1.0, std_interval / mean_interval)
        return float(consistency)
    
    def _analyze_structure_complexity(self, audio: np.ndarray, sr: int) -> float:
        """Analyze structural complexity of audio."""
        # Simple structure analysis based on spectral variation
        hop_length = 512
        stft = librosa.stft(audio, hop_length=hop_length)
        spectral_magnitude = np.abs(stft)
        
        # Calculate spectral variation over time
        spectral_variation = np.std(spectral_magnitude, axis=0)
        structure_complexity = np.std(spectral_variation)
        
        # Normalize to 0-1 range
        return float(min(1.0, structure_complexity / 100.0))
    
    def _extract_content_features(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract content features from metadata."""
        features = {}
        
        # Content type and category
        features['content_category'] = metadata.get('category', 'other')
        features['platform'] = metadata.get('platform', 'unknown')
        
        # Timing features
        upload_time = metadata.get('upload_time', {})
        features['upload_hour'] = upload_time.get('hour', 12)
        features['upload_day'] = upload_time.get('day_of_week', 1)
        features['upload_month'] = upload_time.get('month', 1)
        
        # Engagement indicators
        features['hashtags'] = metadata.get('hashtags', [])
        features['hashtag_count'] = len(features['hashtags'])
        features['description_length'] = len(metadata.get('description', ''))
        
        # Technical features
        features['video_duration'] = metadata.get('duration', 0)
        features['resolution'] = f"{metadata.get('width', 1920)}x{metadata.get('height', 1080)}"
        
        # Engagement metrics (if available)
        features['initial_views'] = metadata.get('views', 0)
        features['initial_likes'] = metadata.get('likes', 0)
        features['initial_shares'] = metadata.get('shares', 0)
        
        return features
    
    def _analyze_current_trends(self, audio_fingerprint: Dict[str, Any], 
                              content_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze current trends against historical data."""
        # Find similar audio patterns
        similar_audio = self._find_similar_audio_patterns(audio_fingerprint)
        
        # Find similar content patterns
        similar_content = self._find_similar_content_patterns(content_features)
        
        # Calculate trending score
        trending_score = self._calculate_trending_score(similar_audio, similar_content)
        
        # Identify emerging patterns
        emerging_patterns = self._identify_emerging_patterns(audio_fingerprint, content_features)
        
        return {
            'trending_score': trending_score,
            'trend_category': self._categorize_trend(trending_score),
            'similar_trends': {
                'audio_similarity': similar_audio,
                'content_similarity': similar_content
            },
            'emerging_patterns': emerging_patterns
        }
    
    def _find_similar_audio_patterns(self, fingerprint: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find similar audio patterns in trend database."""
        if not self.audio_fingerprints:
            return []
        
        similarities = []
        current_features = np.array([fingerprint.get(key, 0.0) for key in fingerprint.keys()])
        
        for i, stored_fingerprint in enumerate(self.audio_fingerprints):
            stored_features = np.array([stored_fingerprint.get(key, 0.0) for key in fingerprint.keys()])
            
            # Calculate cosine similarity
            similarity = np.dot(current_features, stored_features) / (
                np.linalg.norm(current_features) * np.linalg.norm(stored_features) + 1e-10
            )
            
            if similarity > self.config['similarity']['audio_threshold']:
                similarities.append({
                    'index': i,
                    'similarity': float(similarity),
                    'fingerprint': stored_fingerprint
                })
        
        # Sort by similarity and return top matches
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        return similarities[:self.config['analysis']['max_similar_results']]
    
    def _find_similar_content_patterns(self, content_features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find similar content patterns in trend database."""
        if not self.content_metadata:
            return []
        
        similarities = []
        
        for i, stored_content in enumerate(self.content_metadata):
            similarity_score = self._calculate_content_similarity(content_features, stored_content)
            
            if similarity_score > self.config['similarity']['content_threshold']:
                similarities.append({
                    'index': i,
                    'similarity': float(similarity_score),
                    'content': stored_content
                })
        
        # Sort by similarity and return top matches
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        return similarities[:self.config['analysis']['max_similar_results']]
    
    def _calculate_content_similarity(self, content1: Dict[str, Any], 
                                    content2: Dict[str, Any]) -> float:
        """Calculate similarity between content features."""
        similarity = 0.0
        
        # Category similarity
        if content1.get('content_category') == content2.get('content_category'):
            similarity += 0.3
        
        # Platform similarity
        if content1.get('platform') == content2.get('platform'):
            similarity += 0.2
        
        # Hashtag overlap
        hashtags1 = set(content1.get('hashtags', []))
        hashtags2 = set(content2.get('hashtags', []))
        if hashtags1 and hashtags2:
            overlap = len(hashtags1.intersection(hashtags2)) / len(hashtags1.union(hashtags2))
            similarity += 0.3 * overlap
        
        # Duration similarity
        duration1 = content1.get('video_duration', 0)
        duration2 = content2.get('video_duration', 0)
        if duration1 > 0 and duration2 > 0:
            duration_similarity = 1.0 - abs(duration1 - duration2) / max(duration1, duration2)
            similarity += 0.2 * duration_similarity
        
        return similarity
    
    def _calculate_trending_score(self, similar_audio: List[Dict], 
                                similar_content: List[Dict]) -> float:
        """Calculate overall trending score."""
        base_score = 50.0
        
        # Audio trend contribution
        if similar_audio:
            avg_audio_similarity = np.mean([item['similarity'] for item in similar_audio])
            audio_trend_boost = min(30.0, avg_audio_similarity * 50.0)
            base_score += audio_trend_boost
        
        # Content trend contribution
        if similar_content:
            avg_content_similarity = np.mean([item['similarity'] for item in similar_content])
            content_trend_boost = min(20.0, avg_content_similarity * 40.0)
            base_score += content_trend_boost
        
        # Recency bonus (more recent similar content gets higher score)
        recency_bonus = self._calculate_recency_bonus(similar_audio, similar_content)
        base_score += recency_bonus
        
        return min(100.0, base_score)
    
    def _calculate_recency_bonus(self, similar_audio: List[Dict], 
                               similar_content: List[Dict]) -> float:
        """Calculate bonus score for recent similar content."""
        # This would typically check timestamps of similar content
        # For now, return a small bonus
        if similar_audio or similar_content:
            return 5.0
        return 0.0
    
    def _identify_emerging_patterns(self, fingerprint: Dict[str, Any], 
                                  content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify emerging trend patterns."""
        patterns = []
        
        # Tempo-based patterns
        tempo = fingerprint.get('tempo', 0)
        if 120 <= tempo <= 140:
            patterns.append({
                'pattern_type': 'tempo',
                'description': 'High-energy dance tempo',
                'trend_strength': 0.8,
                'category': 'audio'
            })
        
        # Key-based patterns
        dominant_key = fingerprint.get('dominant_key', 0)
        if dominant_key in [0, 4, 7]:  # C, E, G major patterns
            patterns.append({
                'pattern_type': 'harmony',
                'description': 'Popular key signature detected',
                'trend_strength': 0.6,
                'category': 'audio'
            })
        
        # Duration patterns
        duration = content.get('video_duration', 0)
        if 15 <= duration <= 30:
            patterns.append({
                'pattern_type': 'duration',
                'description': 'Optimal short-form content length',
                'trend_strength': 0.7,
                'category': 'content'
            })
        
        # Platform-specific patterns
        platform = content.get('platform', '')
        if platform == 'tiktok':
            patterns.append({
                'pattern_type': 'platform',
                'description': 'TikTok-optimized content',
                'trend_strength': 0.9,
                'category': 'platform'
            })
        
        return patterns
    
    def _categorize_trend(self, trending_score: float) -> str:
        """Categorize trend based on score."""
        if trending_score >= 80:
            return "Hot Trend"
        elif trending_score >= 60:
            return "Rising Trend"
        elif trending_score >= 40:
            return "Moderate Trend"
        else:
            return "Emerging Trend"
    
    def _update_trend_database(self, fingerprint: Dict[str, Any], 
                             content: Dict[str, Any], metadata: Dict = None):
        """Update trend database with new data."""
        # Add to storage (in production, this would be a database)
        self.audio_fingerprints.append(fingerprint)
        self.content_metadata.append(content)
        
        # Limit storage size to prevent memory issues
        max_storage = self.config['storage']['max_entries']
        if len(self.audio_fingerprints) > max_storage:
            self.audio_fingerprints = self.audio_fingerprints[-max_storage:]
            self.content_metadata = self.content_metadata[-max_storage:]
        
        self.logger.debug(f"Updated trend database. Total entries: {len(self.audio_fingerprints)}")
    
    def _generate_trend_insights(self, trend_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate actionable insights from trend analysis."""
        insights = {}
        
        # Overall trend assessment
        trending_score = trend_analysis['trending_score']
        insights['trend_assessment'] = {
            'score': trending_score,
            'category': trend_analysis['trend_category'],
            'confidence': self._calculate_insight_confidence(trend_analysis)
        }
        
        # Pattern analysis
        patterns = trend_analysis.get('emerging_patterns', [])
        insights['pattern_insights'] = self._analyze_pattern_significance(patterns)
        
        # Timing insights
        insights['timing_insights'] = self._generate_timing_insights()
        
        # Competitive analysis
        insights['competitive_analysis'] = self._analyze_competition_level(trending_score)
        
        return insights
    
    def _calculate_insight_confidence(self, trend_analysis: Dict[str, Any]) -> float:
        """Calculate confidence level of trend insights."""
        confidence = 0.5  # Base confidence
        
        # Increase confidence based on similar trends found
        similar_audio = trend_analysis.get('similar_trends', {}).get('audio_similarity', [])
        similar_content = trend_analysis.get('similar_trends', {}).get('content_similarity', [])
        
        if len(similar_audio) >= 3:
            confidence += 0.2
        if len(similar_content) >= 3:
            confidence += 0.2
        
        # Adjust based on database size
        if len(self.audio_fingerprints) >= self.min_samples_for_trend:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _analyze_pattern_significance(self, patterns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze significance of detected patterns."""
        if not patterns:
            return {'significant_patterns': [], 'pattern_count': 0}
        
        significant_patterns = [p for p in patterns if p.get('trend_strength', 0) >= 0.6]
        
        return {
            'significant_patterns': significant_patterns,
            'pattern_count': len(significant_patterns),
            'strongest_pattern': max(patterns, key=lambda x: x.get('trend_strength', 0)),
            'pattern_diversity': len(set(p.get('category') for p in patterns))
        }
    
    def _generate_timing_insights(self) -> Dict[str, Any]:
        """Generate insights about optimal timing."""
        current_time = datetime.now()
        
        return {
            'optimal_posting_times': ['18:00-20:00', '12:00-14:00'],  # General recommendations
            'current_time_score': self._score_current_time(current_time),
            'day_of_week_recommendation': self._get_optimal_day_recommendation(),
            'seasonal_factor': self._calculate_seasonal_factor(current_time.month)
        }
    
    def _score_current_time(self, current_time: datetime) -> float:
        """Score the current time for posting."""
        hour = current_time.hour
        
        # Peak engagement hours (simplified)
        if 18 <= hour <= 20 or 12 <= hour <= 14:
            return 0.9
        elif 8 <= hour <= 10 or 20 <= hour <= 22:
            return 0.7
        elif 10 <= hour <= 12 or 14 <= hour <= 18:
            return 0.5
        else:
            return 0.3
    
    def _get_optimal_day_recommendation(self) -> str:
        """Get optimal day of week recommendation."""
        # Simplified recommendation based on general social media patterns
        current_day = datetime.now().weekday()  # 0 = Monday
        
        optimal_days = {
            0: "Tuesday", 1: "Wednesday", 2: "Thursday",
            3: "Friday", 4: "Saturday", 5: "Sunday", 6: "Monday"
        }
        
        return optimal_days.get(current_day, "Tuesday")
    
    def _calculate_seasonal_factor(self, month: int) -> float:
        """Calculate seasonal factor for content performance."""
        # Seasonal engagement patterns (simplified)
        seasonal_scores = {
            1: 0.7, 2: 0.6, 3: 0.8, 4: 0.9, 5: 0.9, 6: 0.8,
            7: 0.9, 8: 0.9, 9: 0.8, 10: 0.9, 11: 0.8, 12: 0.9
        }
        
        return seasonal_scores.get(month, 0.7)
    
    def _analyze_competition_level(self, trending_score: float) -> Dict[str, Any]:
        """Analyze competition level for this trend."""
        if trending_score >= 80:
            competition = "High"
            recommendation = "Act quickly - trend is saturated"
        elif trending_score >= 60:
            competition = "Medium"
            recommendation = "Good opportunity with manageable competition"
        elif trending_score >= 40:
            competition = "Low"
            recommendation = "Early opportunity - consider investing"
        else:
            competition = "Very Low"
            recommendation = "Potential early trend - monitor closely"
        
        return {
            'level': competition,
            'recommendation': recommendation,
            'saturation_risk': trending_score / 100.0
        }
    
    def _generate_trend_recommendations(self, trend_analysis: Dict[str, Any]) -> List[str]:
        """Generate actionable trend-based recommendations."""
        recommendations = []
        trending_score = trend_analysis['trending_score']
        
        if trending_score >= 70:
            recommendations.append("This content aligns with hot trends - post immediately for maximum impact")
            recommendations.append("Consider slight variations to stand out in saturated trend")
        elif trending_score >= 50:
            recommendations.append("Good trend alignment - optimize posting time for better reach")
            recommendations.append("Monitor trend development over next 24-48 hours")
        else:
            recommendations.append("Low trend alignment - consider incorporating trending elements")
            recommendations.append("Focus on unique value proposition rather than trend-following")
        
        # Pattern-based recommendations
        patterns = trend_analysis.get('emerging_patterns', [])
        for pattern in patterns[:2]:  # Top 2 patterns
            if pattern['trend_strength'] >= 0.7:
                recommendations.append(f"Strong {pattern['pattern_type']} pattern detected - leverage this element")
        
        return recommendations
    
    def _get_default_fingerprint(self) -> Dict[str, Any]:
        """Return default fingerprint when extraction fails."""
        return {
            'spectral_centroid_mean': 1000.0,
            'spectral_centroid_std': 500.0,
            'tempo': 120.0,
            'beat_consistency': 0.5,
            'dominant_key': 0,
            'key_strength': 0.5,
            'energy_mean': 0.1,
            'energy_variation': 0.5,
            'spectral_rolloff': 2000.0,
            'spectral_bandwidth': 1000.0,
            'duration': 30.0,
            'structure_complexity': 0.5
        }
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback processing with basic trend analysis."""
        try:
            # Simple trend assessment based on metadata
            content_features = self._extract_content_features(metadata or {})
            
            # Basic trending score calculation
            trending_score = 50.0  # Base score
            
            # Platform bonus
            if content_features.get('platform') == 'tiktok':
                trending_score += 20
            
            # Duration bonus
            duration = content_features.get('video_duration', 0)
            if 15 <= duration <= 60:
                trending_score += 15
            
            # Hashtag bonus
            if content_features.get('hashtag_count', 0) >= 5:
                trending_score += 10
            
            return {
                'system_id': self.system_id,
                'video_path': video_path,
                'trending_score': min(100.0, trending_score),
                'trend_category': self._categorize_trend(trending_score),
                'fallback_mode': True,
                'recommendations': [
                    "Use trending hashtags for better discoverability",
                    "Post during peak engagement hours (6-8 PM)",
                    "Keep content length between 15-60 seconds"
                ]
            }
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'error': str(e),
                'trending_score': 50.0,
                'trend_category': 'Unknown'
            }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for trend analysis system."""
        return {
            'status': 'ready',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'trend_database_size': len(self.audio_fingerprints),
            'dependencies': self._check_dependencies(),
            'config_loaded': hasattr(self, 'config')
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import pandas
            dependencies['pandas'] = True
        except ImportError:
            dependencies['pandas'] = False
        
        try:
            import sklearn
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        try:
            import matplotlib
            dependencies['matplotlib'] = True
        except ImportError:
            dependencies['matplotlib'] = False
        
        return dependencies
```

STEP 4: Create config.yaml
File: src/backend/agents/ai_ml/audio_processing/trend_analysis/config.yaml
```yaml
system:
  id: "24"
  name: "Trend Analysis System"
  version: "1.0.0"
  requires_gpu: false
  
audio:
  sample_rate: 22050
  
processing:
  batch_size: 1
  timeout: 300
  max_retries: 3

analysis:
  trend_window_days: 7
  min_samples_for_trend: 10
  max_similar_results: 10
  trend_categories:
    hot: 80
    rising: 60
    moderate: 40
    emerging: 0

similarity:
  audio_threshold: 0.7
  content_threshold: 0.6

clustering:
  n_clusters: 10
  pca_components: 5

storage:
  max_entries: 1000
  retention_days: 30

patterns:
  tempo_ranges:
    dance: [120, 140]
    chill: [60, 90]
    upbeat: [140, 180]
  
  duration_categories:
    short: [5, 15]
    optimal: [15, 30]
    medium: [30, 60]
    long: [60, 300]

engagement_factors:
  platform_weights:
    tiktok: 1.0
    instagram: 0.8
    youtube: 0.6
    other: 0.4
  
  timing_weights:
    peak_hours: 1.0
    good_hours: 0.8
    moderate_hours: 0.6
    off_hours: 0.4
```

STEP 6: Documentation Requirements
Create comprehensive documentation in:
docs/52-systems/02-audio-processing/24-trend-analysis/README.md

Include:
- [ ] System Overview (trend analysis and pattern detection)
- [ ] Technical Architecture (clustering, similarity analysis, pattern recognition)
- [ ] Implementation Details (audio fingerprinting, content analysis)
- [ ] API Specifications (trend analysis endpoints)
- [ ] Integration Requirements (content optimization pipeline)
- [ ] Performance Metrics (trend detection accuracy, prediction performance)
- [ ] Testing Procedures (trend analysis benchmarks)
- [ ] Deployment Guide (database setup, dependency installation)
- [ ] Monitoring Setup (trend metrics, database performance)
- [ ] Troubleshooting Guide (pattern detection issues, similarity calculation)

STEP 7: Testing Instructions
Run the system: python src/backend/agents/ai_ml/audio_processing/trend_analysis/trend_analysis_engine.py
Test endpoint: curl -X POST http://localhost:7777/api/v1/ai/systems/24/process -d '{"video_id": "test_video"}'

STEP 8: What to look for
- System should initialize without errors
- Health check endpoint should return "ready" status
- Processing should complete within expected time limits
- Output should show trend scores with pattern analysis
- Similar trend detection should work accurately

STEP 9: Integration verification
- Upload a test video through the UI
- Check if this system processes the video
- Verify trend analysis appears in content insights
- Confirm trend recommendations are actionable and relevant

Make this production-ready.
```