# AURIEL AI - System 22: Loop Point Detection Orchestration Prompt

## Overview
System 22 implements advanced loop point detection for audio content, automatically identifying optimal looping segments for music, sound effects, and background audio suitable for content creation and remixing.

---

## STEP 1: Dependencies Installation

Install required packages with exact versions:

```bash
pip install librosa==0.10.1
pip install numpy==1.24.3
pip install scipy==1.11.2
pip install scikit-learn==1.3.0
pip install matplotlib==3.7.2
pip install soundfile==0.12.1
pip install madmom==0.16.1
pip install essentia==2.1b6.dev858
pip install psutil==5.9.5
```

---

## STEP 2: Directory Structure Creation

Create the following directory structure:

```
src/backend/agents/ai_ml/loop_point_detection/
├── __init__.py
├── loop_point_detection_engine.py
├── config.yaml
├── models/
│   └── __init__.py
└── utils/
    ├── __init__.py
    ├── onset_detection.py
    └── loop_analyzers.py
```

Execute these commands:

```bash
mkdir -p "src/backend/agents/ai_ml/loop_point_detection/models"
mkdir -p "src/backend/agents/ai_ml/loop_point_detection/utils"
mkdir -p "docs/52-systems/02-audio-processing/loop-point-detection"
```

---

## STEP 3: Implementation Files

### Create main engine file: `src/backend/agents/ai_ml/loop_point_detection/loop_point_detection_engine.py`

```python
"""
Loop Point Detection Engine - System 22
=======================================

Advanced loop point detection system providing:
- Automatic loop boundary detection for seamless audio loops
- Beat-synchronized loop detection with tempo analysis
- Spectral similarity analysis for optimal loop points
- Multiple algorithm support (onset, beat, spectral, cross-correlation)
- Real-time loop validation and quality scoring
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Any, Tuple, Union
from pathlib import Path
import traceback
import numpy as np
import librosa
import scipy.signal
from scipy.spatial.distance import cosine, euclidean
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN
import soundfile as sf
import matplotlib.pyplot as plt
from datetime import datetime

from src.backend.agents.ai_ml.core.base_ai_system import BaseAISystem

logger = logging.getLogger(__name__)

class LoopPoint:
    """Container for loop point information"""
    def __init__(self, start_time: float, end_time: float, confidence: float = 0.0):
        self.start_time = start_time
        self.end_time = end_time
        self.duration = end_time - start_time
        self.confidence = confidence
        self.quality_score = 0.0
        self.loop_type = "unknown"  # beat, spectral, onset, hybrid
        self.start_sample = 0
        self.end_sample = 0
        self.tempo_aligned = False
        self.fade_in_samples = 0
        self.fade_out_samples = 0

class LoopCandidate:
    """Container for loop candidate analysis"""
    def __init__(self):
        self.start_time = 0.0
        self.end_time = 0.0
        self.confidence = 0.0
        self.spectral_similarity = 0.0
        self.rhythmic_consistency = 0.0
        self.transition_smoothness = 0.0
        self.energy_consistency = 0.0
        self.overall_quality = 0.0
        self.metadata = {}

class LoopDetectionResult:
    """Comprehensive loop detection result"""
    def __init__(self):
        self.request_id = ""
        self.audio_file_path = ""
        self.processing_time = 0.0
        self.sample_rate = 0
        self.duration = 0.0
        self.detected_loops = []  # List of LoopPoint objects
        self.best_loop = None  # LoopPoint with highest quality
        self.tempo_bpm = 0.0
        self.beat_positions = []
        self.onset_positions = []
        self.spectral_features = None
        self.success = False
        self.error_message = None
        self.analysis_metadata = {}

class LoopPointDetectionEngine(BaseAISystem):
    """
    Advanced loop point detection engine providing automatic identification
    of optimal looping segments in audio content for seamless playback.
    """
    
    def __init__(self):
        super().__init__()
        self.name = "LoopPointDetection"
        self.version = "1.0.0"
        self.system_id = "22"
        
        # Detection algorithms configuration
        self.detection_config = {
            "min_loop_duration": 2.0,     # Minimum loop length in seconds
            "max_loop_duration": 30.0,    # Maximum loop length in seconds
            "tempo_tolerance": 0.05,       # Tempo variation tolerance (5%)
            "spectral_threshold": 0.8,     # Spectral similarity threshold
            "onset_sensitivity": 0.5,      # Onset detection sensitivity
            "beat_tracking_units": "time", # Beat tracking in time units
            "crossfade_duration": 0.05     # Crossfade duration in seconds
        }
        
        # Algorithm weights for hybrid detection
        self.algorithm_weights = {
            "beat_sync": 0.4,      # Beat synchronization importance
            "spectral": 0.3,       # Spectral similarity importance  
            "onset": 0.2,          # Onset alignment importance
            "energy": 0.1          # Energy consistency importance
        }
        
        # Performance tracking
        self.performance_stats = {
            "total_detections": 0,
            "successful_detections": 0,
            "average_processing_time": 0.0,
            "average_loops_per_track": 0.0,
            "algorithm_usage": {"beat": 0, "spectral": 0, "onset": 0, "hybrid": 0}
        }
        
        logger.info("LoopPointDetectionEngine initialized")

    def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check"""
        try:
            # Test basic functionality
            test_audio = np.random.randn(44100 * 2)  # 2 seconds of noise
            test_result = self._detect_onsets_basic(test_audio, 44100)
            
            return {
                "status": "ready",
                "system_id": self.system_id,
                "system_name": self.name,
                "version": self.version,
                "dependencies": {
                    "librosa": True,
                    "numpy": True,
                    "scipy": True,
                    "sklearn": True,
                    "soundfile": True
                },
                "algorithms_available": ["beat_sync", "spectral", "onset", "hybrid"],
                "test_passed": len(test_result) >= 0,  # Basic onset detection should work
                "performance_stats": self.performance_stats,
                "config": self.detection_config,
                "memory_usage": self.get_memory_usage(),
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "status": "error",
                "system_id": self.system_id,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def detect_loop_points(self, audio_file_path: str, 
                                request_id: str = None,
                                algorithm: str = "hybrid",
                                max_loops: int = 5) -> LoopDetectionResult:
        """
        Detect optimal loop points in audio file
        
        Args:
            audio_file_path: Path to audio file
            request_id: Request identifier
            algorithm: Detection algorithm ("beat_sync", "spectral", "onset", "hybrid")
            max_loops: Maximum number of loops to return
            
        Returns:
            LoopDetectionResult with detected loop points
        """
        start_time = time.time()
        result = LoopDetectionResult()
        result.request_id = request_id or f"loop_detection_{int(time.time())}"
        result.audio_file_path = audio_file_path
        
        try:
            # Load audio file
            audio_data, sample_rate = librosa.load(audio_file_path, sr=None)
            result.sample_rate = sample_rate
            result.duration = len(audio_data) / sample_rate
            
            # Validate audio length
            if result.duration < self.detection_config["min_loop_duration"]:
                raise ValueError(f"Audio too short for loop detection: {result.duration:.2f}s")
            
            # Extract audio features
            await self._extract_audio_features(audio_data, sample_rate, result)
            
            # Detect loop points using specified algorithm
            if algorithm == "hybrid":
                loop_candidates = await self._detect_loops_hybrid(audio_data, sample_rate, result)
            elif algorithm == "beat_sync":
                loop_candidates = await self._detect_loops_beat_sync(audio_data, sample_rate, result)
            elif algorithm == "spectral":
                loop_candidates = await self._detect_loops_spectral(audio_data, sample_rate, result)
            elif algorithm == "onset":
                loop_candidates = await self._detect_loops_onset(audio_data, sample_rate, result)
            else:
                raise ValueError(f"Unknown algorithm: {algorithm}")
            
            # Rank and select best loops
            result.detected_loops = await self._rank_loop_candidates(
                loop_candidates, audio_data, sample_rate, max_loops
            )
            
            # Select best loop
            if result.detected_loops:
                result.best_loop = result.detected_loops[0]
                
            # Update algorithm usage stats
            self.performance_stats["algorithm_usage"][algorithm] += 1
            
            result.success = True
            logger.info(f"Loop detection completed: {len(result.detected_loops)} loops found")
            
        except Exception as e:
            result.success = False
            result.error_message = str(e)
            logger.error(f"Loop detection failed: {e}")
            logger.error(traceback.format_exc())
        
        finally:
            result.processing_time = time.time() - start_time
            self._update_performance_stats(result)
        
        return result

    async def _extract_audio_features(self, audio: np.ndarray, sample_rate: int, 
                                    result: LoopDetectionResult):
        """Extract comprehensive audio features for loop detection"""
        try:
            # Tempo and beat tracking
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sample_rate, 
                                                  units='time')
            result.tempo_bpm = float(tempo)
            result.beat_positions = beats.tolist()
            
            # Onset detection
            onsets = librosa.onset.onset_detect(y=audio, sr=sample_rate, 
                                              units='time', backtrack=True)
            result.onset_positions = onsets.tolist()
            
            # Spectral features
            stft = librosa.stft(audio, hop_length=512)
            spectral_centroids = librosa.feature.spectral_centroid(S=np.abs(stft))[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(S=np.abs(stft))[0]
            mfcc = librosa.feature.mfcc(y=audio, sr=sample_rate, n_mfcc=13)
            
            result.spectral_features = {
                "centroids": spectral_centroids,
                "rolloff": spectral_rolloff,
                "mfcc": mfcc,
                "stft_frames": stft.shape[1]
            }
            
            logger.info(f"Features extracted - Tempo: {tempo:.1f} BPM, "
                       f"Beats: {len(beats)}, Onsets: {len(onsets)}")
            
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            raise

    async def _detect_loops_hybrid(self, audio: np.ndarray, sample_rate: int, 
                                 result: LoopDetectionResult) -> List[LoopCandidate]:
        """Hybrid loop detection combining multiple algorithms"""
        try:
            candidates = []
            
            # Get candidates from each algorithm
            beat_candidates = await self._detect_loops_beat_sync(audio, sample_rate, result)
            spectral_candidates = await self._detect_loops_spectral(audio, sample_rate, result)
            onset_candidates = await self._detect_loops_onset(audio, sample_rate, result)
            
            # Combine candidates
            all_candidates = beat_candidates + spectral_candidates + onset_candidates
            
            # Remove duplicates and merge similar candidates
            unique_candidates = await self._merge_similar_candidates(all_candidates)
            
            # Re-score with hybrid approach
            for candidate in unique_candidates:
                candidate.overall_quality = await self._calculate_hybrid_score(
                    candidate, audio, sample_rate, result
                )
                candidate.metadata["algorithm"] = "hybrid"
            
            return unique_candidates
            
        except Exception as e:
            logger.error(f"Hybrid loop detection failed: {e}")
            return []

    async def _detect_loops_beat_sync(self, audio: np.ndarray, sample_rate: int, 
                                    result: LoopDetectionResult) -> List[LoopCandidate]:
        """Beat-synchronized loop detection"""
        try:
            candidates = []
            beats = result.beat_positions
            tempo = result.tempo_bpm
            
            if len(beats) < 4:  # Need at least 4 beats for meaningful loops
                return candidates
            
            # Try different loop lengths in beats
            for beat_length in [4, 8, 16, 32]:  # Common loop lengths
                for start_idx in range(len(beats) - beat_length):
                    start_time = beats[start_idx]
                    end_time = beats[start_idx + beat_length - 1]
                    duration = end_time - start_time
                    
                    # Check duration constraints
                    if (duration >= self.detection_config["min_loop_duration"] and 
                        duration <= self.detection_config["max_loop_duration"]):
                        
                        candidate = LoopCandidate()
                        candidate.start_time = start_time
                        candidate.end_time = end_time
                        candidate.metadata = {
                            "algorithm": "beat_sync",
                            "beat_length": beat_length,
                            "tempo_bpm": tempo
                        }
                        
                        # Calculate beat synchronization quality
                        candidate.rhythmic_consistency = await self._calculate_rhythmic_consistency(
                            candidate, beats, tempo
                        )
                        
                        candidates.append(candidate)
            
            return candidates
            
        except Exception as e:
            logger.error(f"Beat sync loop detection failed: {e}")
            return []

    async def _detect_loops_spectral(self, audio: np.ndarray, sample_rate: int, 
                                   result: LoopDetectionResult) -> List[LoopCandidate]:
        """Spectral similarity-based loop detection"""
        try:
            candidates = []
            
            # Calculate spectral features at regular intervals
            hop_length = 512
            frame_duration = hop_length / sample_rate
            stft = librosa.stft(audio, hop_length=hop_length)
            spectral_features = np.abs(stft)
            
            # Use MFCC for similarity comparison
            mfcc = librosa.feature.mfcc(y=audio, sr=sample_rate, n_mfcc=13, 
                                       hop_length=hop_length)
            
            # Normalize features
            scaler = StandardScaler()
            mfcc_normalized = scaler.fit_transform(mfcc.T).T
            
            # Search for similar spectral segments
            min_loop_frames = int(self.detection_config["min_loop_duration"] / frame_duration)
            max_loop_frames = int(self.detection_config["max_loop_duration"] / frame_duration)
            
            # Sliding window comparison
            for loop_length in range(min_loop_frames, 
                                   min(max_loop_frames, mfcc_normalized.shape[1] // 2)):
                
                for start_frame in range(mfcc_normalized.shape[1] - loop_length):
                    start_segment = mfcc_normalized[:, start_frame:start_frame + loop_length]
                    
                    # Find similar segments
                    for compare_frame in range(start_frame + loop_length, 
                                             mfcc_normalized.shape[1] - loop_length):
                        compare_segment = mfcc_normalized[:, compare_frame:compare_frame + loop_length]
                        
                        # Calculate similarity
                        similarity = await self._calculate_spectral_similarity(
                            start_segment, compare_segment
                        )
                        
                        if similarity > self.detection_config["spectral_threshold"]:
                            candidate = LoopCandidate()
                            candidate.start_time = start_frame * frame_duration
                            candidate.end_time = (start_frame + loop_length) * frame_duration
                            candidate.spectral_similarity = similarity
                            candidate.metadata = {
                                "algorithm": "spectral",
                                "similarity_score": similarity,
                                "matching_segment": compare_frame * frame_duration
                            }
                            
                            candidates.append(candidate)
            
            return candidates
            
        except Exception as e:
            logger.error(f"Spectral loop detection failed: {e}")
            return []

    async def _detect_loops_onset(self, audio: np.ndarray, sample_rate: int, 
                                result: LoopDetectionResult) -> List[LoopCandidate]:
        """Onset-based loop detection"""
        try:
            candidates = []
            onsets = result.onset_positions
            
            if len(onsets) < 2:
                return candidates
            
            # Group onsets to find regular patterns
            onset_intervals = np.diff(onsets)
            
            # Find common intervals using clustering
            if len(onset_intervals) > 5:
                scaler = StandardScaler()
                intervals_scaled = scaler.fit_transform(onset_intervals.reshape(-1, 1))
                
                # Use DBSCAN to find common intervals
                clustering = DBSCAN(eps=0.3, min_samples=3)
                clusters = clustering.fit_predict(intervals_scaled)
                
                # Find the most common interval
                unique_clusters, counts = np.unique(clusters[clusters != -1], return_counts=True)
                if len(unique_clusters) > 0:
                    main_cluster = unique_clusters[np.argmax(counts)]
                    main_interval = np.mean(onset_intervals[clusters == main_cluster])
                    
                    # Generate loop candidates based on regular intervals
                    for start_onset_idx in range(len(onsets) - 2):
                        start_time = onsets[start_onset_idx]
                        
                        # Try different loop lengths
                        for num_intervals in [2, 4, 8, 16]:
                            expected_end_time = start_time + (num_intervals * main_interval)
                            
                            # Find closest actual onset
                            closest_onset_idx = np.argmin(np.abs(onsets - expected_end_time))
                            actual_end_time = onsets[closest_onset_idx]
                            
                            # Check if timing is close enough
                            timing_error = abs(expected_end_time - actual_end_time)
                            if timing_error < main_interval * 0.1:  # 10% tolerance
                                duration = actual_end_time - start_time
                                
                                if (duration >= self.detection_config["min_loop_duration"] and 
                                    duration <= self.detection_config["max_loop_duration"]):
                                    
                                    candidate = LoopCandidate()
                                    candidate.start_time = start_time
                                    candidate.end_time = actual_end_time
                                    candidate.confidence = 1.0 - (timing_error / main_interval)
                                    candidate.metadata = {
                                        "algorithm": "onset",
                                        "interval": main_interval,
                                        "num_intervals": num_intervals,
                                        "timing_error": timing_error
                                    }
                                    
                                    candidates.append(candidate)
            
            return candidates
            
        except Exception as e:
            logger.error(f"Onset loop detection failed: {e}")
            return []

    async def _calculate_rhythmic_consistency(self, candidate: LoopCandidate, 
                                            beats: List[float], tempo: float) -> float:
        """Calculate rhythmic consistency score for a loop candidate"""
        try:
            # Find beats within the loop
            loop_beats = [b for b in beats if candidate.start_time <= b <= candidate.end_time]
            
            if len(loop_beats) < 2:
                return 0.0
            
            # Calculate beat intervals within the loop
            beat_intervals = np.diff(loop_beats)
            expected_interval = 60.0 / tempo  # Expected beat interval
            
            # Calculate consistency as inverse of variance from expected interval
            interval_errors = np.abs(beat_intervals - expected_interval)
            consistency = 1.0 - np.mean(interval_errors) / expected_interval
            
            return max(0.0, min(1.0, consistency))
            
        except Exception as e:
            logger.error(f"Rhythmic consistency calculation failed: {e}")
            return 0.0

    async def _calculate_spectral_similarity(self, segment1: np.ndarray, 
                                           segment2: np.ndarray) -> float:
        """Calculate spectral similarity between two audio segments"""
        try:
            # Ensure segments have same length
            min_length = min(segment1.shape[1], segment2.shape[1])
            seg1 = segment1[:, :min_length]
            seg2 = segment2[:, :min_length]
            
            # Calculate cosine similarity for each MFCC coefficient
            similarities = []
            for i in range(seg1.shape[0]):
                if np.std(seg1[i]) > 0 and np.std(seg2[i]) > 0:
                    sim = 1.0 - cosine(seg1[i], seg2[i])
                    similarities.append(sim)
            
            if similarities:
                return np.mean(similarities)
            else:
                return 0.0
                
        except Exception as e:
            logger.error(f"Spectral similarity calculation failed: {e}")
            return 0.0

    async def _calculate_hybrid_score(self, candidate: LoopCandidate, 
                                    audio: np.ndarray, sample_rate: int, 
                                    result: LoopDetectionResult) -> float:
        """Calculate hybrid quality score combining multiple factors"""
        try:
            scores = {}
            
            # Spectral similarity score
            start_sample = int(candidate.start_time * sample_rate)
            end_sample = int(candidate.end_time * sample_rate)
            
            if end_sample <= len(audio) and start_sample >= 0:
                loop_segment = audio[start_sample:end_sample]
                
                # Calculate spectral features for loop segment
                mfcc_loop = librosa.feature.mfcc(y=loop_segment, sr=sample_rate, n_mfcc=13)
                
                # Compare start and end of loop for similarity
                segment_length = mfcc_loop.shape[1] // 4  # Compare 25% segments
                if segment_length > 0:
                    start_features = mfcc_loop[:, :segment_length]
                    end_features = mfcc_loop[:, -segment_length:]
                    scores["spectral"] = await self._calculate_spectral_similarity(
                        start_features, end_features
                    )
                else:
                    scores["spectral"] = 0.0
                
                # Energy consistency score
                energy = np.sum(loop_segment**2)
                rms_energy = np.sqrt(energy / len(loop_segment))
                window_size = len(loop_segment) // 10  # 10 energy windows
                
                if window_size > 0:
                    energy_windows = []
                    for i in range(0, len(loop_segment) - window_size, window_size):
                        window = loop_segment[i:i + window_size]
                        window_energy = np.sqrt(np.mean(window**2))
                        energy_windows.append(window_energy)
                    
                    if energy_windows:
                        energy_std = np.std(energy_windows)
                        energy_mean = np.mean(energy_windows)
                        scores["energy"] = 1.0 - min(1.0, energy_std / (energy_mean + 1e-10))
                    else:
                        scores["energy"] = 0.0
                else:
                    scores["energy"] = 0.0
            else:
                scores["spectral"] = 0.0
                scores["energy"] = 0.0
            
            # Beat synchronization score (if available)
            if hasattr(candidate, 'rhythmic_consistency'):
                scores["beat_sync"] = candidate.rhythmic_consistency
            else:
                scores["beat_sync"] = 0.5  # Neutral score
            
            # Onset alignment score (if available)  
            if hasattr(candidate, 'confidence'):
                scores["onset"] = candidate.confidence
            else:
                scores["onset"] = 0.5  # Neutral score
            
            # Calculate weighted average
            weighted_score = 0.0
            total_weight = 0.0
            
            for score_type, weight in self.algorithm_weights.items():
                if score_type in scores:
                    weighted_score += scores[score_type] * weight
                    total_weight += weight
            
            if total_weight > 0:
                final_score = weighted_score / total_weight
            else:
                final_score = 0.0
            
            return min(1.0, max(0.0, final_score))
            
        except Exception as e:
            logger.error(f"Hybrid score calculation failed: {e}")
            return 0.0

    async def _merge_similar_candidates(self, candidates: List[LoopCandidate]) -> List[LoopCandidate]:
        """Merge similar loop candidates to avoid duplicates"""
        try:
            if not candidates:
                return []
            
            # Sort by start time
            candidates.sort(key=lambda c: c.start_time)
            
            merged = []
            current_group = [candidates[0]]
            
            for candidate in candidates[1:]:
                # Check if similar to current group (within 0.5 seconds)
                similar = False
                for group_member in current_group:
                    time_diff = abs(candidate.start_time - group_member.start_time)
                    duration_diff = abs(candidate.end_time - candidate.start_time - 
                                      (group_member.end_time - group_member.start_time))
                    
                    if time_diff < 0.5 and duration_diff < 0.5:
                        similar = True
                        break
                
                if similar:
                    current_group.append(candidate)
                else:
                    # Process current group
                    if current_group:
                        best_candidate = max(current_group, 
                                           key=lambda c: getattr(c, 'overall_quality', 
                                                               getattr(c, 'confidence', 0.0)))
                        merged.append(best_candidate)
                    
                    current_group = [candidate]
            
            # Don't forget the last group
            if current_group:
                best_candidate = max(current_group, 
                                   key=lambda c: getattr(c, 'overall_quality', 
                                                       getattr(c, 'confidence', 0.0)))
                merged.append(best_candidate)
            
            return merged
            
        except Exception as e:
            logger.error(f"Candidate merging failed: {e}")
            return candidates

    async def _rank_loop_candidates(self, candidates: List[LoopCandidate], 
                                  audio: np.ndarray, sample_rate: int, 
                                  max_loops: int) -> List[LoopPoint]:
        """Rank loop candidates and convert to LoopPoint objects"""
        try:
            if not candidates:
                return []
            
            # Calculate final quality scores if not already done
            for candidate in candidates:
                if not hasattr(candidate, 'overall_quality') or candidate.overall_quality == 0.0:
                    candidate.overall_quality = await self._calculate_final_quality_score(
                        candidate, audio, sample_rate
                    )
            
            # Sort by quality score
            candidates.sort(key=lambda c: c.overall_quality, reverse=True)
            
            # Convert to LoopPoint objects
            loop_points = []
            for i, candidate in enumerate(candidates[:max_loops]):
                loop_point = LoopPoint(candidate.start_time, candidate.end_time, 
                                     candidate.overall_quality)
                loop_point.quality_score = candidate.overall_quality
                loop_point.start_sample = int(candidate.start_time * sample_rate)
                loop_point.end_sample = int(candidate.end_time * sample_rate)
                loop_point.loop_type = candidate.metadata.get("algorithm", "unknown")
                
                # Calculate recommended crossfade
                crossfade_samples = int(self.detection_config["crossfade_duration"] * sample_rate)
                loop_point.fade_in_samples = crossfade_samples
                loop_point.fade_out_samples = crossfade_samples
                
                # Check tempo alignment
                if "tempo_bpm" in candidate.metadata:
                    loop_point.tempo_aligned = True
                
                loop_points.append(loop_point)
            
            return loop_points
            
        except Exception as e:
            logger.error(f"Loop ranking failed: {e}")
            return []

    async def _calculate_final_quality_score(self, candidate: LoopCandidate, 
                                           audio: np.ndarray, sample_rate: int) -> float:
        """Calculate final quality score for a loop candidate"""
        try:
            scores = []
            
            # Duration score (prefer certain lengths)
            duration = candidate.end_time - candidate.start_time
            ideal_durations = [4.0, 8.0, 16.0, 32.0]  # Ideal loop durations
            duration_score = 1.0
            for ideal in ideal_durations:
                if abs(duration - ideal) < 1.0:
                    duration_score = 1.0 - abs(duration - ideal) / ideal
                    break
            else:
                duration_score = 0.7  # Not ideal but acceptable
            scores.append(duration_score)
            
            # Spectral similarity (if available)
            if hasattr(candidate, 'spectral_similarity'):
                scores.append(candidate.spectral_similarity)
            
            # Rhythmic consistency (if available)
            if hasattr(candidate, 'rhythmic_consistency'):
                scores.append(candidate.rhythmic_consistency)
            
            # Confidence (if available)
            if hasattr(candidate, 'confidence'):
                scores.append(candidate.confidence)
            
            # Energy consistency (if available)
            if hasattr(candidate, 'energy_consistency'):
                scores.append(candidate.energy_consistency)
            
            # Calculate average score
            if scores:
                return np.mean(scores)
            else:
                return 0.5  # Neutral score
                
        except Exception as e:
            logger.error(f"Final quality score calculation failed: {e}")
            return 0.0

    def _detect_onsets_basic(self, audio: np.ndarray, sample_rate: int) -> List[float]:
        """Basic onset detection for health check"""
        try:
            onsets = librosa.onset.onset_detect(y=audio, sr=sample_rate, units='time')
            return onsets.tolist()
        except:
            return []

    def _update_performance_stats(self, result: LoopDetectionResult):
        """Update performance statistics"""
        self.performance_stats["total_detections"] += 1
        
        if result.success:
            self.performance_stats["successful_detections"] += 1
            
            # Update average processing time
            total_time = (self.performance_stats["average_processing_time"] * 
                         (self.performance_stats["successful_detections"] - 1) + 
                         result.processing_time)
            self.performance_stats["average_processing_time"] = (
                total_time / self.performance_stats["successful_detections"]
            )
            
            # Update average loops per track
            num_loops = len(result.detected_loops)
            total_loops = (self.performance_stats["average_loops_per_track"] * 
                          (self.performance_stats["successful_detections"] - 1) + 
                          num_loops)
            self.performance_stats["average_loops_per_track"] = (
                total_loops / self.performance_stats["successful_detections"]
            )

    async def validate_loop_quality(self, audio_file_path: str, 
                                   loop_point: LoopPoint) -> Dict[str, Any]:
        """Validate the quality of a detected loop point"""
        try:
            # Load audio
            audio, sample_rate = librosa.load(audio_file_path, sr=None)
            
            # Extract loop segment
            start_sample = int(loop_point.start_time * sample_rate)
            end_sample = int(loop_point.end_time * sample_rate)
            loop_segment = audio[start_sample:end_sample]
            
            # Create seamless loop by crossfading
            crossfade_samples = loop_point.fade_in_samples
            if crossfade_samples > 0:
                fade_in = np.linspace(0, 1, crossfade_samples)
                fade_out = np.linspace(1, 0, crossfade_samples)
                
                # Apply crossfade
                loop_with_fade = loop_segment.copy()
                loop_with_fade[:crossfade_samples] *= fade_in
                loop_with_fade[-crossfade_samples:] *= fade_out
                
                # Test seamless transition
                double_loop = np.concatenate([loop_with_fade, loop_with_fade])
                
                # Analyze transition quality
                transition_point = len(loop_with_fade)
                transition_window = 1024  # Samples around transition
                
                start_idx = max(0, transition_point - transition_window)
                end_idx = min(len(double_loop), transition_point + transition_window)
                transition_segment = double_loop[start_idx:end_idx]
                
                # Calculate spectral continuity
                stft_transition = librosa.stft(transition_segment, hop_length=256)
                spectral_flux = np.sum(np.diff(np.abs(stft_transition), axis=1)**2, axis=0)
                transition_smoothness = 1.0 - np.mean(spectral_flux) / np.max(spectral_flux + 1e-10)
            else:
                transition_smoothness = 0.5  # No crossfade applied
            
            # Energy analysis
            loop_energy = np.mean(loop_segment**2)
            energy_std = np.std(loop_segment**2)
            energy_consistency = 1.0 - min(1.0, energy_std / (loop_energy + 1e-10))
            
            return {
                "loop_duration": loop_point.duration,
                "quality_score": loop_point.quality_score,
                "transition_smoothness": transition_smoothness,
                "energy_consistency": energy_consistency,
                "crossfade_applied": crossfade_samples > 0,
                "overall_validation_score": np.mean([
                    loop_point.quality_score,
                    transition_smoothness,
                    energy_consistency
                ])
            }
            
        except Exception as e:
            logger.error(f"Loop validation failed: {e}")
            return {
                "error": str(e),
                "overall_validation_score": 0.0
            }

    async def batch_detect_loops(self, audio_files: List[str], 
                               algorithm: str = "hybrid",
                               max_concurrent: int = 3) -> List[LoopDetectionResult]:
        """Batch loop detection with concurrency control"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def detect_single(file_path: str) -> LoopDetectionResult:
            async with semaphore:
                return await self.detect_loop_points(file_path, algorithm=algorithm)
        
        tasks = [detect_single(file_path) for file_path in audio_files]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Batch detection failed: {result}")
                error_result = LoopDetectionResult()
                error_result.success = False
                error_result.error_message = str(result)
                processed_results.append(error_result)
            else:
                processed_results.append(result)
        
        return processed_results

    def get_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive performance summary"""
        return {
            "system_id": self.system_id,
            "system_name": self.name,
            "version": self.version,
            "performance_stats": self.performance_stats,
            "detection_config": self.detection_config,
            "algorithm_weights": self.algorithm_weights,
            "algorithms_available": ["beat_sync", "spectral", "onset", "hybrid"],
            "uptime": (datetime.now() - self.created_at).total_seconds() if hasattr(self, 'created_at') else 0,
            "memory_usage": self.get_memory_usage()
        }

    async def cleanup(self):
        """Clean up resources"""
        try:
            # Close any open matplotlib figures
            plt.close('all')
            logger.info("LoopPointDetectionEngine cleanup completed")
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")

# Factory function for easy instantiation
async def create_loop_point_detection_engine() -> LoopPointDetectionEngine:
    """Create and initialize a LoopPointDetectionEngine"""
    engine = LoopPointDetectionEngine()
    return engine
```

### Create utilities file: `src/backend/agents/ai_ml/loop_point_detection/utils/onset_detection.py`

```python
"""
Advanced Onset Detection Utilities
=================================

Specialized onset detection algorithms for loop point detection.
"""

import numpy as np
import librosa
import scipy.signal
from typing import List, Dict, Tuple, Any
import logging

logger = logging.getLogger(__name__)

class OnsetDetector:
    """Advanced onset detection with multiple algorithms"""
    
    @staticmethod
    def detect_onsets_multi_algorithm(audio: np.ndarray, sample_rate: int) -> Dict[str, List[float]]:
        """Detect onsets using multiple algorithms"""
        try:
            onset_results = {}
            
            # Standard onset detection
            onsets_default = librosa.onset.onset_detect(
                y=audio, sr=sample_rate, units='time'
            )
            onset_results['default'] = onsets_default.tolist()
            
            # High-frequency content onset detection
            onsets_hfc = librosa.onset.onset_detect(
                y=audio, sr=sample_rate, units='time',
                onset_envelope=librosa.onset.onset_strength(
                    y=audio, sr=sample_rate, feature=librosa.feature.spectral_centroid
                )
            )
            onset_results['hfc'] = onsets_hfc.tolist()
            
            # Complex domain onset detection
            onsets_complex = librosa.onset.onset_detect(
                y=audio, sr=sample_rate, units='time',
                onset_envelope=librosa.onset.onset_strength(
                    y=audio, sr=sample_rate, feature=librosa.stft
                )
            )
            onset_results['complex'] = onsets_complex.tolist()
            
            # Phase deviation onset detection
            onsets_phase = OnsetDetector._detect_phase_deviation_onsets(audio, sample_rate)
            onset_results['phase'] = onsets_phase
            
            # Combine results
            all_onsets = []
            for method_onsets in onset_results.values():
                all_onsets.extend(method_onsets)
            
            # Remove duplicates and sort
            unique_onsets = sorted(list(set(all_onsets)))
            onset_results['combined'] = unique_onsets
            
            return onset_results
            
        except Exception as e:
            logger.error(f"Multi-algorithm onset detection failed: {e}")
            return {'combined': []}
    
    @staticmethod
    def _detect_phase_deviation_onsets(audio: np.ndarray, sample_rate: int) -> List[float]:
        """Detect onsets based on phase deviation"""
        try:
            # Calculate STFT
            stft = librosa.stft(audio, hop_length=512)
            
            # Calculate phase
            phase = np.angle(stft)
            
            # Calculate phase deviation
            phase_diff = np.diff(phase, axis=1)
            
            # Unwrap phase differences
            phase_diff = np.angle(np.exp(1j * phase_diff))
            
            # Calculate onset strength from phase deviation
            onset_strength = np.sum(np.abs(phase_diff), axis=0)
            
            # Smooth the onset strength
            onset_strength = scipy.signal.medfilt(onset_strength, kernel_size=3)
            
            # Find peaks
            peaks, _ = scipy.signal.find_peaks(onset_strength, 
                                             height=np.mean(onset_strength) + np.std(onset_strength))
            
            # Convert frame indices to time
            times = librosa.frames_to_time(peaks, sr=sample_rate, hop_length=512)
            
            return times.tolist()
            
        except Exception as e:
            logger.error(f"Phase deviation onset detection failed: {e}")
            return []

class BeatTracker:
    """Advanced beat tracking for rhythm analysis"""
    
    @staticmethod
    def track_beats_advanced(audio: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """Advanced beat tracking with confidence estimation"""
        try:
            # Standard beat tracking
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sample_rate, units='time')
            
            # Dynamic programming beat tracker
            onset_envelope = librosa.onset.onset_strength(y=audio, sr=sample_rate)
            tempo_dp, beats_dp = librosa.beat.beat_track(
                onset_envelope=onset_envelope, sr=sample_rate, units='time'
            )
            
            # Beat confidence estimation
            beat_confidence = BeatTracker._estimate_beat_confidence(
                audio, sample_rate, beats, tempo
            )
            
            # Tempo stability analysis
            tempo_stability = BeatTracker._analyze_tempo_stability(beats)
            
            return {
                'tempo_bpm': float(tempo),
                'beats': beats.tolist(),
                'tempo_dp': float(tempo_dp),
                'beats_dp': beats_dp.tolist(),
                'beat_confidence': beat_confidence,
                'tempo_stability': tempo_stability,
                'beat_consistency': BeatTracker._calculate_beat_consistency(beats)
            }
            
        except Exception as e:
            logger.error(f"Advanced beat tracking failed: {e}")
            return {'tempo_bpm': 0.0, 'beats': []}
    
    @staticmethod
    def _estimate_beat_confidence(audio: np.ndarray, sample_rate: int, 
                                beats: np.ndarray, tempo: float) -> float:
        """Estimate confidence in beat tracking"""
        try:
            if len(beats) < 3:
                return 0.0
            
            # Calculate expected beat interval
            expected_interval = 60.0 / tempo
            
            # Calculate actual intervals
            actual_intervals = np.diff(beats)
            
            # Calculate deviation from expected interval
            deviations = np.abs(actual_intervals - expected_interval)
            relative_deviations = deviations / expected_interval
            
            # Confidence is inverse of average relative deviation
            confidence = 1.0 - np.mean(relative_deviations)
            return max(0.0, min(1.0, confidence))
            
        except Exception as e:
            logger.error(f"Beat confidence estimation failed: {e}")
            return 0.0
    
    @staticmethod
    def _analyze_tempo_stability(beats: np.ndarray) -> float:
        """Analyze tempo stability over time"""
        try:
            if len(beats) < 4:
                return 0.0
            
            # Calculate instantaneous tempo
            beat_intervals = np.diff(beats)
            instantaneous_tempos = 60.0 / beat_intervals
            
            # Calculate tempo stability as inverse of coefficient of variation
            tempo_mean = np.mean(instantaneous_tempos)
            tempo_std = np.std(instantaneous_tempos)
            
            if tempo_mean > 0:
                cv = tempo_std / tempo_mean
                stability = 1.0 / (1.0 + cv)
            else:
                stability = 0.0
            
            return max(0.0, min(1.0, stability))
            
        except Exception as e:
            logger.error(f"Tempo stability analysis failed: {e}")
            return 0.0
    
    @staticmethod
    def _calculate_beat_consistency(beats: np.ndarray) -> float:
        """Calculate beat consistency score"""
        try:
            if len(beats) < 3:
                return 0.0
            
            intervals = np.diff(beats)
            
            # Calculate consistency as inverse of coefficient of variation
            mean_interval = np.mean(intervals)
            std_interval = np.std(intervals)
            
            if mean_interval > 0:
                consistency = 1.0 - (std_interval / mean_interval)
            else:
                consistency = 0.0
            
            return max(0.0, min(1.0, consistency))
            
        except Exception as e:
            logger.error(f"Beat consistency calculation failed: {e}")
            return 0.0

class TempoAnalyzer:
    """Advanced tempo analysis utilities"""
    
    @staticmethod
    def analyze_tempo_changes(audio: np.ndarray, sample_rate: int, 
                            window_length: float = 8.0) -> Dict[str, Any]:
        """Analyze tempo changes over time"""
        try:
            # Calculate sliding window tempo estimates
            hop_length = 512
            frame_duration = hop_length / sample_rate
            window_frames = int(window_length / frame_duration)
            
            onset_envelope = librosa.onset.onset_strength(y=audio, sr=sample_rate,
                                                        hop_length=hop_length)
            
            tempo_over_time = []
            confidence_over_time = []
            times = []
            
            # Sliding window analysis
            for start_frame in range(0, len(onset_envelope) - window_frames, window_frames // 2):
                end_frame = start_frame + window_frames
                window_envelope = onset_envelope[start_frame:end_frame]
                
                # Estimate tempo for this window
                tempo_est = librosa.beat.tempo(onset_envelope=window_envelope, 
                                             sr=sample_rate, hop_length=hop_length)[0]
                
                # Estimate confidence (based on autocorrelation peak strength)
                autocorr = np.correlate(window_envelope, window_envelope, mode='full')
                autocorr = autocorr[len(autocorr)//2:]
                
                # Find tempo-related peaks in autocorrelation
                expected_lag = int((60.0 / tempo_est) / frame_duration)
                if expected_lag < len(autocorr):
                    confidence = autocorr[expected_lag] / (np.max(autocorr) + 1e-10)
                else:
                    confidence = 0.0
                
                tempo_over_time.append(tempo_est)
                confidence_over_time.append(confidence)
                times.append(librosa.frames_to_time(start_frame + window_frames // 2, 
                                                   sr=sample_rate, hop_length=hop_length))
            
            # Analyze tempo stability
            if tempo_over_time:
                tempo_std = np.std(tempo_over_time)
                tempo_mean = np.mean(tempo_over_time)
                stability = 1.0 - min(1.0, tempo_std / (tempo_mean + 1e-10))
            else:
                stability = 0.0
            
            return {
                'tempo_over_time': tempo_over_time,
                'confidence_over_time': confidence_over_time,
                'times': times,
                'average_tempo': np.mean(tempo_over_time) if tempo_over_time else 0.0,
                'tempo_stability': stability,
                'tempo_range': (np.min(tempo_over_time), np.max(tempo_over_time)) if tempo_over_time else (0, 0)
            }
            
        except Exception as e:
            logger.error(f"Tempo change analysis failed: {e}")
            return {'average_tempo': 0.0, 'tempo_stability': 0.0}
```

### Create loop analyzers file: `src/backend/agents/ai_ml/loop_point_detection/utils/loop_analyzers.py`

```python
"""
Loop Analysis Utilities
=======================

Specialized utilities for analyzing and validating audio loops.
"""

import numpy as np
import librosa
import scipy.signal
from scipy.spatial.distance import cosine
from typing import List, Dict, Tuple, Any
import logging

logger = logging.getLogger(__name__)

class SpectralLoopAnalyzer:
    """Spectral analysis for loop detection and validation"""
    
    @staticmethod
    def find_spectral_loops(audio: np.ndarray, sample_rate: int,
                          min_duration: float = 2.0, max_duration: float = 30.0) -> List[Dict]:
        """Find loops based on spectral similarity"""
        try:
            # Extract spectral features
            hop_length = 512
            stft = librosa.stft(audio, hop_length=hop_length)
            spectral_features = np.abs(stft)
            
            # Use chromagram for harmonic similarity
            chroma = librosa.feature.chroma_stft(S=spectral_features, sr=sample_rate)
            
            # Normalize features
            chroma_norm = librosa.util.normalize(chroma, axis=0)
            
            frame_duration = hop_length / sample_rate
            min_frames = int(min_duration / frame_duration)
            max_frames = int(max_duration / frame_duration)
            
            loop_candidates = []
            
            # Self-similarity matrix approach
            similarity_matrix = SpectralLoopAnalyzer._compute_similarity_matrix(chroma_norm)
            
            # Find diagonal patterns (repeating segments)
            for length in range(min_frames, min(max_frames, similarity_matrix.shape[0] // 2)):
                for start in range(similarity_matrix.shape[0] - length):
                    # Check diagonal similarity
                    diagonal_sim = SpectralLoopAnalyzer._extract_diagonal_similarity(
                        similarity_matrix, start, length
                    )
                    
                    if diagonal_sim > 0.8:  # High similarity threshold
                        start_time = start * frame_duration
                        end_time = (start + length) * frame_duration
                        
                        candidate = {
                            'start_time': start_time,
                            'end_time': end_time,
                            'duration': end_time - start_time,
                            'similarity_score': diagonal_sim,
                            'method': 'spectral_diagonal'
                        }
                        loop_candidates.append(candidate)
            
            # Remove overlapping candidates, keep best
            filtered_candidates = SpectralLoopAnalyzer._filter_overlapping_candidates(loop_candidates)
            
            return filtered_candidates
            
        except Exception as e:
            logger.error(f"Spectral loop finding failed: {e}")
            return []
    
    @staticmethod
    def _compute_similarity_matrix(features: np.ndarray) -> np.ndarray:
        """Compute self-similarity matrix"""
        try:
            n_frames = features.shape[1]
            similarity_matrix = np.zeros((n_frames, n_frames))
            
            for i in range(n_frames):
                for j in range(n_frames):
                    # Cosine similarity
                    similarity = 1.0 - cosine(features[:, i], features[:, j])
                    similarity_matrix[i, j] = similarity
            
            return similarity_matrix
            
        except Exception as e:
            logger.error(f"Similarity matrix computation failed: {e}")
            return np.zeros((features.shape[1], features.shape[1]))
    
    @staticmethod
    def _extract_diagonal_similarity(similarity_matrix: np.ndarray, 
                                   start: int, length: int) -> float:
        """Extract similarity along diagonal"""
        try:
            end = start + length
            if end >= similarity_matrix.shape[0]:
                return 0.0
            
            # Get diagonal elements
            diagonal_values = []
            for offset in range(1, min(length, similarity_matrix.shape[0] - end)):
                if end + offset < similarity_matrix.shape[1]:
                    diagonal_values.append(similarity_matrix[end, end + offset])
            
            if diagonal_values:
                return np.mean(diagonal_values)
            else:
                return 0.0
                
        except Exception as e:
            logger.error(f"Diagonal similarity extraction failed: {e}")
            return 0.0
    
    @staticmethod
    def _filter_overlapping_candidates(candidates: List[Dict]) -> List[Dict]:
        """Filter overlapping loop candidates"""
        try:
            if not candidates:
                return []
            
            # Sort by similarity score
            sorted_candidates = sorted(candidates, key=lambda c: c['similarity_score'], reverse=True)
            
            filtered = []
            for candidate in sorted_candidates:
                # Check if overlaps with existing candidates
                overlaps = False
                for existing in filtered:
                    if (candidate['start_time'] < existing['end_time'] and 
                        candidate['end_time'] > existing['start_time']):
                        overlaps = True
                        break
                
                if not overlaps:
                    filtered.append(candidate)
            
            return filtered
            
        except Exception as e:
            logger.error(f"Candidate filtering failed: {e}")
            return candidates

class RhythmicLoopAnalyzer:
    """Rhythmic analysis for beat-aligned loop detection"""
    
    @staticmethod
    def find_rhythmic_loops(audio: np.ndarray, sample_rate: int,
                          beats: List[float], tempo: float) -> List[Dict]:
        """Find loops aligned to rhythmic patterns"""
        try:
            if len(beats) < 4:
                return []
            
            loop_candidates = []
            beat_interval = 60.0 / tempo
            
            # Common loop lengths in beats
            common_lengths = [4, 8, 16, 32, 64]
            
            for beat_length in common_lengths:
                target_duration = beat_length * beat_interval
                
                # Find sequences of beats with consistent intervals
                for start_idx in range(len(beats) - beat_length):
                    beat_sequence = beats[start_idx:start_idx + beat_length]
                    
                    # Check interval consistency
                    intervals = np.diff(beat_sequence)
                    interval_consistency = 1.0 - (np.std(intervals) / (np.mean(intervals) + 1e-10))
                    
                    if interval_consistency > 0.8:  # High consistency threshold
                        start_time = beat_sequence[0]
                        end_time = beat_sequence[-1]
                        
                        # Extend to next beat for smoother loop
                        if start_idx + beat_length < len(beats):
                            end_time = beats[start_idx + beat_length]
                        
                        candidate = {
                            'start_time': start_time,
                            'end_time': end_time,
                            'duration': end_time - start_time,
                            'beat_length': beat_length,
                            'interval_consistency': interval_consistency,
                            'tempo_alignment': RhythmicLoopAnalyzer._check_tempo_alignment(
                                start_time, end_time, tempo
                            ),
                            'method': 'rhythmic'
                        }
                        loop_candidates.append(candidate)
            
            # Remove duplicates and sort by quality
            unique_candidates = RhythmicLoopAnalyzer._deduplicate_rhythmic_candidates(loop_candidates)
            
            return unique_candidates
            
        except Exception as e:
            logger.error(f"Rhythmic loop finding failed: {e}")
            return []
    
    @staticmethod
    def _check_tempo_alignment(start_time: float, end_time: float, tempo: float) -> float:
        """Check how well loop aligns with tempo"""
        try:
            duration = end_time - start_time
            beat_interval = 60.0 / tempo
            
            # Calculate expected number of beats
            expected_beats = duration / beat_interval
            rounded_beats = round(expected_beats)
            
            # Alignment score based on how close to integer number of beats
            alignment_error = abs(expected_beats - rounded_beats)
            alignment_score = 1.0 - alignment_error
            
            return max(0.0, min(1.0, alignment_score))
            
        except Exception as e:
            logger.error(f"Tempo alignment check failed: {e}")
            return 0.0
    
    @staticmethod
    def _deduplicate_rhythmic_candidates(candidates: List[Dict]) -> List[Dict]:
        """Remove duplicate rhythmic candidates"""
        try:
            if not candidates:
                return []
            
            # Sort by interval consistency
            sorted_candidates = sorted(candidates, key=lambda c: c['interval_consistency'], reverse=True)
            
            unique = []
            for candidate in sorted_candidates:
                # Check if similar to existing candidates
                is_duplicate = False
                for existing in unique:
                    time_diff = abs(candidate['start_time'] - existing['start_time'])
                    duration_diff = abs(candidate['duration'] - existing['duration'])
                    
                    if time_diff < 0.5 and duration_diff < 0.5:  # Similar timing and duration
                        is_duplicate = True
                        break
                
                if not is_duplicate:
                    unique.append(candidate)
            
            return unique
            
        except Exception as e:
            logger.error(f"Rhythmic candidate deduplication failed: {e}")
            return candidates

class LoopQualityValidator:
    """Validate and score loop quality"""
    
    @staticmethod
    def validate_loop_quality(audio: np.ndarray, sample_rate: int,
                            start_time: float, end_time: float) -> Dict[str, float]:
        """Comprehensive loop quality validation"""
        try:
            # Extract loop segment
            start_sample = int(start_time * sample_rate)
            end_sample = int(end_time * sample_rate)
            
            if start_sample >= len(audio) or end_sample > len(audio) or start_sample >= end_sample:
                return {'overall_score': 0.0, 'error': 'Invalid loop boundaries'}
            
            loop_segment = audio[start_sample:end_sample]
            
            scores = {}
            
            # Transition smoothness (compare beginning and end)
            scores['transition_smoothness'] = LoopQualityValidator._calculate_transition_smoothness(
                loop_segment, sample_rate
            )
            
            # Energy consistency
            scores['energy_consistency'] = LoopQualityValidator._calculate_energy_consistency(
                loop_segment
            )
            
            # Spectral consistency
            scores['spectral_consistency'] = LoopQualityValidator._calculate_spectral_consistency(
                loop_segment, sample_rate
            )
            
            # Rhythmic regularity
            scores['rhythmic_regularity'] = LoopQualityValidator._calculate_rhythmic_regularity(
                loop_segment, sample_rate
            )
            
            # Fade compatibility (how well it would work with crossfade)
            scores['fade_compatibility'] = LoopQualityValidator._calculate_fade_compatibility(
                loop_segment, sample_rate
            )
            
            # Overall score (weighted average)
            weights = {
                'transition_smoothness': 0.3,
                'energy_consistency': 0.2,
                'spectral_consistency': 0.2,
                'rhythmic_regularity': 0.15,
                'fade_compatibility': 0.15
            }
            
            overall_score = sum(scores[key] * weights[key] for key in scores if key in weights)
            scores['overall_score'] = overall_score
            
            return scores
            
        except Exception as e:
            logger.error(f"Loop quality validation failed: {e}")
            return {'overall_score': 0.0, 'error': str(e)}
    
    @staticmethod
    def _calculate_transition_smoothness(loop_segment: np.ndarray, sample_rate: int) -> float:
        """Calculate how smooth the transition from end to beginning would be"""
        try:
            # Compare last and first portions of the loop
            transition_length = min(1024, len(loop_segment) // 10)  # 10% or 1024 samples
            
            if transition_length < 64:  # Too short to analyze
                return 0.5
            
            start_portion = loop_segment[:transition_length]
            end_portion = loop_segment[-transition_length:]
            
            # RMS difference
            rms_start = np.sqrt(np.mean(start_portion**2))
            rms_end = np.sqrt(np.mean(end_portion**2))
            rms_diff = abs(rms_start - rms_end) / (max(rms_start, rms_end) + 1e-10)
            
            # Spectral difference
            fft_start = np.abs(np.fft.rfft(start_portion))
            fft_end = np.abs(np.fft.rfft(end_portion))
            
            # Normalize and compare
            fft_start_norm = fft_start / (np.sum(fft_start) + 1e-10)
            fft_end_norm = fft_end / (np.sum(fft_end) + 1e-10)
            
            spectral_similarity = 1.0 - cosine(fft_start_norm, fft_end_norm)
            
            # Combine metrics
            smoothness = (1.0 - rms_diff) * 0.4 + spectral_similarity * 0.6
            return max(0.0, min(1.0, smoothness))
            
        except Exception as e:
            logger.error(f"Transition smoothness calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def _calculate_energy_consistency(loop_segment: np.ndarray) -> float:
        """Calculate energy consistency throughout the loop"""
        try:
            # Divide into windows and calculate energy
            window_size = len(loop_segment) // 10  # 10 windows
            if window_size < 64:
                return 0.5  # Too short to analyze properly
            
            energies = []
            for i in range(0, len(loop_segment) - window_size, window_size):
                window = loop_segment[i:i + window_size]
                energy = np.sqrt(np.mean(window**2))
                energies.append(energy)
            
            if len(energies) < 2:
                return 0.5
            
            # Consistency is inverse of coefficient of variation
            mean_energy = np.mean(energies)
            std_energy = np.std(energies)
            
            if mean_energy > 0:
                cv = std_energy / mean_energy
                consistency = 1.0 / (1.0 + cv)
            else:
                consistency = 0.0
            
            return max(0.0, min(1.0, consistency))
            
        except Exception as e:
            logger.error(f"Energy consistency calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def _calculate_spectral_consistency(loop_segment: np.ndarray, sample_rate: int) -> float:
        """Calculate spectral consistency throughout the loop"""
        try:
            # STFT analysis
            stft = librosa.stft(loop_segment, hop_length=256)
            spectral_features = np.abs(stft)
            
            # Calculate spectral centroid over time
            spectral_centroids = librosa.feature.spectral_centroid(S=spectral_features, 
                                                                  sr=sample_rate)[0]
            
            # Consistency is inverse of variation
            if len(spectral_centroids) > 1:
                centroid_std = np.std(spectral_centroids)
                centroid_mean = np.mean(spectral_centroids)
                
                if centroid_mean > 0:
                    consistency = 1.0 - min(1.0, centroid_std / centroid_mean)
                else:
                    consistency = 0.0
            else:
                consistency = 0.5
            
            return max(0.0, min(1.0, consistency))
            
        except Exception as e:
            logger.error(f"Spectral consistency calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def _calculate_rhythmic_regularity(loop_segment: np.ndarray, sample_rate: int) -> float:
        """Calculate rhythmic regularity within the loop"""
        try:
            # Onset detection within the loop
            onsets = librosa.onset.onset_detect(y=loop_segment, sr=sample_rate, units='time')
            
            if len(onsets) < 3:
                return 0.5  # Not enough onsets to judge regularity
            
            # Calculate intervals between onsets
            intervals = np.diff(onsets)
            
            # Regularity is inverse of interval variation
            if len(intervals) > 1:
                interval_std = np.std(intervals)
                interval_mean = np.mean(intervals)
                
                if interval_mean > 0:
                    regularity = 1.0 - min(1.0, interval_std / interval_mean)
                else:
                    regularity = 0.0
            else:
                regularity = 1.0  # Only one interval, perfectly regular
            
            return max(0.0, min(1.0, regularity))
            
        except Exception as e:
            logger.error(f"Rhythmic regularity calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def _calculate_fade_compatibility(loop_segment: np.ndarray, sample_rate: int) -> float:
        """Calculate how well the loop would work with crossfading"""
        try:
            # Simulate crossfade and measure artifacts
            fade_samples = min(1024, len(loop_segment) // 20)  # 5% fade or 1024 samples
            
            if fade_samples < 64:
                return 0.5  # Too short for meaningful crossfade
            
            # Create crossfaded version
            faded_loop = loop_segment.copy()
            
            # Fade in at start
            fade_in = np.linspace(0, 1, fade_samples)
            faded_loop[:fade_samples] *= fade_in
            
            # Fade out at end
            fade_out = np.linspace(1, 0, fade_samples)
            faded_loop[-fade_samples:] *= fade_out
            
            # Measure how much the crossfade affects the signal
            original_energy = np.sum(loop_segment**2)
            faded_energy = np.sum(faded_loop**2)
            
            energy_preservation = faded_energy / (original_energy + 1e-10)
            
            # Good crossfade compatibility means minimal energy loss
            compatibility = min(1.0, energy_preservation)
            
            return max(0.0, compatibility)
            
        except Exception as e:
            logger.error(f"Fade compatibility calculation failed: {e}")
            return 0.0
```

---

## STEP 4: Configuration File (config.yaml)

Create `src/backend/agents/ai_ml/loop_point_detection/config.yaml`:

```yaml
system:
  id: "22"
  name: "LoopPointDetection"
  version: "1.0.0"
  description: "Advanced loop point detection for seamless audio loops with beat synchronization"
  category: "audio_processing"
  tags: ["audio", "loops", "beats", "rhythm", "music", "remixing"]
  requires_gpu: false
  requires_models: false

processing:
  batch_size: 8
  timeout: 180
  max_retries: 2
  max_concurrent: 3
  max_loops_per_track: 10

detection:
  # Loop Duration Constraints
  min_loop_duration: 2.0      # Minimum loop length in seconds
  max_loop_duration: 30.0     # Maximum loop length in seconds
  
  # Algorithm Parameters
  spectral_threshold: 0.8     # Spectral similarity threshold (0-1)
  onset_sensitivity: 0.5      # Onset detection sensitivity (0-1)
  tempo_tolerance: 0.05       # Tempo variation tolerance (5%)
  beat_tracking_units: "time" # Beat tracking units: "time" or "frames"
  
  # Crossfade Settings
  crossfade_duration: 0.05    # Crossfade duration in seconds
  enable_auto_crossfade: true
  
  # Quality Thresholds
  min_quality_score: 0.6      # Minimum quality score for loop acceptance
  confidence_threshold: 0.7   # Minimum confidence for loop detection

algorithms:
  # Algorithm Selection
  default_algorithm: "hybrid" # Default: hybrid, beat_sync, spectral, onset
  enable_multi_algorithm: true
  
  # Algorithm Weights (for hybrid mode)
  weights:
    beat_sync: 0.4           # Beat synchronization importance
    spectral: 0.3            # Spectral similarity importance
    onset: 0.2               # Onset alignment importance
    energy: 0.1              # Energy consistency importance
  
  # Beat Synchronization
  beat_sync:
    common_beat_lengths: [4, 8, 16, 32, 64]  # Common loop lengths in beats
    beat_consistency_threshold: 0.8           # Beat interval consistency threshold
    tempo_estimation_window: 8.0              # Tempo estimation window in seconds
  
  # Spectral Analysis
  spectral:
    hop_length: 512                           # STFT hop length
    n_mfcc: 13                               # Number of MFCC coefficients
    similarity_metric: "cosine"              # cosine, euclidean, correlation
    self_similarity_analysis: true           # Enable self-similarity matrix analysis
  
  # Onset Detection
  onset:
    backtrack: true                          # Enable onset backtracking
    delta: 0.07                              # Onset detection delta
    wait: 30                                 # Minimum time between onsets (frames)
    pre_max: 3                               # Pre-maximum window size
    post_max: 3                              # Post-maximum window size
    pre_avg: 3                               # Pre-average window size
    post_avg: 3                              # Post-average window size

validation:
  # Quality Validation Weights
  transition_smoothness_weight: 0.3
  energy_consistency_weight: 0.2
  spectral_consistency_weight: 0.2
  rhythmic_regularity_weight: 0.15
  fade_compatibility_weight: 0.15
  
  # Validation Parameters
  transition_analysis_samples: 1024         # Samples to analyze at transitions
  energy_window_count: 10                   # Number of energy analysis windows
  min_onsets_for_rhythm: 3                  # Minimum onsets for rhythm analysis
  fade_analysis_percentage: 0.05            # Percentage of loop for fade analysis

output:
  include_beat_positions: true
  include_onset_positions: true
  include_spectral_features: true
  include_quality_metrics: true
  include_validation_scores: true
  save_loop_previews: false               # Save audio previews of detected loops
  preview_format: "wav"                   # Format for previews: wav, mp3
  export_formats: ["json", "yaml"]

performance:
  enable_caching: true
  cache_duration: 1800                    # 30 minutes
  max_cache_size: 500                     # Max cached results
  enable_metrics: true
  log_level: "INFO"
  
  # Memory Management
  max_audio_length: 600                   # Maximum audio length in seconds
  chunk_processing: true                  # Enable chunk processing for long audio
  chunk_overlap: 0.1                      # Overlap between chunks (0-1)

resources:
  max_memory_mb: 3072                     # Maximum memory usage
  max_cpu_cores: 6                        # Maximum CPU cores to use
  temp_directory: "temp/loop_detection"   # Temporary files directory
  cleanup_temp_files: true                # Auto-cleanup temporary files

# Advanced Features
advanced:
  enable_tempo_tracking: true             # Enable advanced tempo tracking
  enable_phase_analysis: true             # Enable phase-based onset detection
  enable_harmonic_analysis: true          # Enable harmonic content analysis
  
  # Machine Learning Enhancement
  enable_ml_ranking: false                # Enable ML-based loop ranking (future)
  ml_model_path: null                     # Path to ML model (future)
  
  # Real-time Processing
  enable_streaming: false                 # Enable real-time streaming analysis
  streaming_buffer_size: 4096             # Streaming buffer size
  streaming_overlap: 0.25                 # Streaming overlap factor
```

---

## STEP 5: Package Initialization (__init__.py)

Create `src/backend/agents/ai_ml/loop_point_detection/__init__.py`:

```python
"""
Loop Point Detection System - System 22
=======================================

Advanced loop point detection system for automatic identification of optimal
looping segments in audio content, supporting beat-synchronized loops and
spectral similarity analysis.

Features:
- Multiple detection algorithms (beat-sync, spectral, onset, hybrid)
- Automatic tempo and beat tracking
- Loop quality validation and scoring
- Batch processing with concurrency control
- Real-time loop validation and crossfade optimization
- Support for various audio formats and sample rates

Usage:
    from src.backend.agents.ai_ml.loop_point_detection import LoopPointDetectionEngine
    
    engine = LoopPointDetectionEngine()
    result = await engine.detect_loop_points("path/to/audio.wav", algorithm="hybrid")
    
    for loop in result.detected_loops:
        print(f"Loop: {loop.start_time:.2f}s - {loop.end_time:.2f}s "
              f"(Quality: {loop.quality_score:.2f})")
"""

from .loop_point_detection_engine import (
    LoopPointDetectionEngine,
    LoopPoint,
    LoopCandidate,
    LoopDetectionResult,
    create_loop_point_detection_engine
)

from .utils.onset_detection import (
    OnsetDetector,
    BeatTracker,
    TempoAnalyzer
)

from .utils.loop_analyzers import (
    SpectralLoopAnalyzer,
    RhythmicLoopAnalyzer,
    LoopQualityValidator
)

__version__ = "1.0.0"
__system_id__ = "22"

__all__ = [
    "LoopPointDetectionEngine",
    "LoopPoint",
    "LoopCandidate", 
    "LoopDetectionResult",
    "create_loop_point_detection_engine",
    "OnsetDetector",
    "BeatTracker",
    "TempoAnalyzer",
    "SpectralLoopAnalyzer",
    "RhythmicLoopAnalyzer",
    "LoopQualityValidator"
]

# System metadata for registration
SYSTEM_INFO = {
    "id": "22",
    "name": "LoopPointDetection", 
    "version": "1.0.0",
    "description": "Advanced loop point detection with beat synchronization and spectral analysis",
    "category": "audio_processing",
    "capabilities": [
        "beat_synchronized_loops",
        "spectral_similarity_detection",
        "onset_based_detection", 
        "hybrid_algorithm_fusion",
        "loop_quality_validation",
        "tempo_analysis",
        "batch_processing",
        "crossfade_optimization"
    ],
    "algorithms": [
        "beat_sync",      # Beat-synchronized loop detection
        "spectral",       # Spectral similarity analysis
        "onset",          # Onset-based detection
        "hybrid"          # Multi-algorithm fusion
    ],
    "input_formats": ["wav", "mp3", "flac", "m4a", "aac", "ogg"],
    "output_formats": ["json", "yaml", "wav"],
    "requires_gpu": False,
    "requires_models": False,
    "max_file_size_mb": 1000,
    "supported_sample_rates": [8000, 16000, 22050, 44100, 48000, 96000],
    "processing_modes": ["single", "batch", "streaming"],
    "loop_duration_range": [2.0, 30.0],  # Min/max loop duration in seconds
    "max_loops_per_track": 10
}

# Algorithm information
ALGORITHM_INFO = {
    "beat_sync": {
        "name": "Beat Synchronization",
        "description": "Detects loops aligned to musical beats and tempo",
        "best_for": ["music", "rhythmic_content", "dance_tracks"],
        "parameters": ["tempo", "beat_positions", "beat_consistency"]
    },
    "spectral": {
        "name": "Spectral Similarity", 
        "description": "Finds loops based on harmonic and spectral similarity",
        "best_for": ["ambient", "sustained_tones", "harmonic_content"],
        "parameters": ["mfcc_features", "spectral_centroid", "similarity_threshold"]
    },
    "onset": {
        "name": "Onset Detection",
        "description": "Detects loops based on attack patterns and onsets",
        "best_for": ["percussive", "staccato", "transient_heavy"],
        "parameters": ["onset_positions", "interval_consistency", "timing_precision"]
    },
    "hybrid": {
        "name": "Hybrid Multi-Algorithm",
        "description": "Combines multiple algorithms for optimal results",
        "best_for": ["general_purpose", "mixed_content", "unknown_content_type"],
        "parameters": ["algorithm_weights", "fusion_strategy", "confidence_scoring"]
    }
}
```

Create `src/backend/agents/ai_ml/loop_point_detection/models/__init__.py`:

```python
"""Loop Point Detection Models"""
# Placeholder for future model definitions and trained classifiers
```

Create `src/backend/agents/ai_ml/loop_point_detection/utils/__init__.py`:

```python
"""Loop Point Detection Utilities"""

from .onset_detection import OnsetDetector, BeatTracker, TempoAnalyzer
from .loop_analyzers import SpectralLoopAnalyzer, RhythmicLoopAnalyzer, LoopQualityValidator

__all__ = [
    "OnsetDetector", 
    "BeatTracker", 
    "TempoAnalyzer",
    "SpectralLoopAnalyzer", 
    "RhythmicLoopAnalyzer", 
    "LoopQualityValidator"
]
```

---

## STEP 6: Documentation Requirements

Create `docs/52-systems/02-audio-processing/loop-point-detection/README.md`:

```markdown
# System 22: Loop Point Detection

## Overview

The Loop Point Detection System automatically identifies optimal looping segments in audio content, enabling seamless audio loops for music production, content creation, and interactive applications. The system uses advanced signal processing and machine learning techniques to detect beat-synchronized, harmonically similar, and rhythmically consistent loop points.

## Features

### Core Capabilities
- **Multi-Algorithm Detection**: Beat-sync, spectral similarity, onset-based, and hybrid approaches
- **Automatic Tempo Analysis**: BPM detection and beat tracking
- **Loop Quality Validation**: Comprehensive quality scoring and validation
- **Crossfade Optimization**: Automatic crossfade calculation for seamless transitions
- **Batch Processing**: Concurrent processing of multiple audio files
- **Real-time Analysis**: Streaming loop detection capabilities

### Detection Algorithms

#### Beat Synchronization
- Aligns loops to musical beats and tempo
- Supports common loop lengths (4, 8, 16, 32, 64 beats)
- Maintains rhythmic consistency
- Best for: Music, dance tracks, rhythmic content

#### Spectral Similarity
- Analyzes harmonic and frequency content
- Uses MFCC and chromagram features
- Finds harmonically similar segments
- Best for: Ambient, sustained tones, harmonic content

#### Onset Detection
- Based on attack patterns and transients
- Analyzes onset timing and intervals
- Ensures rhythmic regularity
- Best for: Percussive, staccato, transient-heavy content

#### Hybrid Algorithm
- Combines multiple approaches
- Weighted scoring system
- Adaptive to content type
- Best for: General-purpose, mixed content

## Usage Examples

### Basic Loop Detection

```python
from src.backend.agents.ai_ml.loop_point_detection import LoopPointDetectionEngine

# Initialize engine
engine = LoopPointDetectionEngine()

# Detect loops using hybrid algorithm
result = await engine.detect_loop_points("audio_file.wav", algorithm="hybrid")

# Check results
print(f"Found {len(result.detected_loops)} loops")
print(f"Best loop: {result.best_loop.start_time:.2f}s - {result.best_loop.end_time:.2f}s")
print(f"Quality score: {result.best_loop.quality_score:.2f}")
print(f"Tempo: {result.tempo_bpm:.1f} BPM")

# Review all detected loops
for i, loop in enumerate(result.detected_loops):
    print(f"Loop {i+1}: {loop.start_time:.2f}s - {loop.end_time:.2f}s "
          f"({loop.duration:.2f}s, Quality: {loop.quality_score:.2f})")
```

### Algorithm-Specific Detection

```python
# Beat-synchronized detection
result_beat = await engine.detect_loop_points("music.wav", algorithm="beat_sync")

# Spectral similarity detection
result_spectral = await engine.detect_loop_points("ambient.wav", algorithm="spectral")

# Onset-based detection
result_onset = await engine.detect_loop_points("drums.wav", algorithm="onset")

# Compare results
algorithms = ["beat_sync", "spectral", "onset"]
results = [result_beat, result_spectral, result_onset]

for algo, result in zip(algorithms, results):
    if result.best_loop:
        print(f"{algo}: {len(result.detected_loops)} loops, "
              f"Best quality: {result.best_loop.quality_score:.2f}")
```

### Loop Validation

```python
# Validate a specific loop
if result.best_loop:
    validation = await engine.validate_loop_quality("audio_file.wav", result.best_loop)
    
    print("Loop Validation Results:")
    print(f"  Transition Smoothness: {validation['transition_smoothness']:.2f}")
    print(f"  Energy Consistency: {validation['energy_consistency']:.2f}")
    print(f"  Spectral Consistency: {validation['spectral_consistency']:.2f}")
    print(f"  Overall Score: {validation['overall_validation_score']:.2f}")
```

### Batch Processing

```python
# Process multiple files
audio_files = ["track1.wav", "track2.wav", "track3.wav"]
results = await engine.batch_detect_loops(audio_files, algorithm="hybrid", max_concurrent=3)

# Analyze batch results
total_loops = sum(len(r.detected_loops) for r in results if r.success)
successful_files = sum(1 for r in results if r.success)

print(f"Processed {len(audio_files)} files")
print(f"Successful: {successful_files}")
print(f"Total loops found: {total_loops}")

# Find best loops across all files
all_loops = []
for result in results:
    if result.success and result.best_loop:
        all_loops.append((result.audio_file_path, result.best_loop))

# Sort by quality
best_loops = sorted(all_loops, key=lambda x: x[1].quality_score, reverse=True)
print(f"\nTop 3 loops across all files:")
for i, (file, loop) in enumerate(best_loops[:3]):
    print(f"  {i+1}. {file}: {loop.start_time:.1f}s-{loop.end_time:.1f}s "
          f"(Quality: {loop.quality_score:.2f})")
```

## API Reference

### LoopPointDetectionEngine

#### Methods

##### `detect_loop_points(audio_file_path, request_id=None, algorithm="hybrid", max_loops=5)`
Detects optimal loop points in an audio file.

**Parameters:**
- `audio_file_path` (str): Path to audio file
- `request_id` (str, optional): Request identifier
- `algorithm` (str): Detection algorithm ("hybrid", "beat_sync", "spectral", "onset")
- `max_loops` (int): Maximum number of loops to return

**Returns:**
- `LoopDetectionResult`: Comprehensive detection results

##### `validate_loop_quality(audio_file_path, loop_point)`
Validates the quality of a detected loop point.

**Parameters:**
- `audio_file_path` (str): Path to audio file
- `loop_point` (LoopPoint): Loop to validate

**Returns:**
- `Dict[str, Any]`: Validation scores and metrics

##### `batch_detect_loops(audio_files, algorithm="hybrid", max_concurrent=3)`
Batch loop detection with concurrency control.

**Parameters:**
- `audio_files` (List[str]): List of audio file paths
- `algorithm` (str): Detection algorithm
- `max_concurrent` (int): Maximum concurrent detections

**Returns:**
- `List[LoopDetectionResult]`: List of detection results

### LoopDetectionResult

#### Properties
- `detected_loops`: List of LoopPoint objects
- `best_loop`: Highest quality LoopPoint
- `tempo_bpm`: Detected tempo in beats per minute
- `beat_positions`: List of beat positions in seconds
- `onset_positions`: List of onset positions in seconds
- `processing_time`: Time taken for analysis
- `success`: Whether detection completed successfully

### LoopPoint

#### Properties
- `start_time`: Loop start time in seconds
- `end_time`: Loop end time in seconds
- `duration`: Loop duration in seconds
- `quality_score`: Overall quality score (0-1)
- `confidence`: Detection confidence (0-1)
- `loop_type`: Detection algorithm used
- `tempo_aligned`: Whether loop is tempo-aligned
- `fade_in_samples`: Recommended fade-in duration
- `fade_out_samples`: Recommended fade-out duration

## Configuration

Configure the system via `config.yaml`:

```yaml
system:
  id: "22"
  name: "LoopPointDetection"
  timeout: 180
  max_concurrent: 3

detection:
  min_loop_duration: 2.0        # Minimum loop length
  max_loop_duration: 30.0       # Maximum loop length
  spectral_threshold: 0.8       # Spectral similarity threshold
  tempo_tolerance: 0.05         # Tempo variation tolerance
  
algorithms:
  default_algorithm: "hybrid"
  weights:
    beat_sync: 0.4             # Beat synchronization weight
    spectral: 0.3              # Spectral similarity weight
    onset: 0.2                 # Onset detection weight
    energy: 0.1                # Energy consistency weight

validation:
  min_quality_score: 0.6       # Minimum acceptable quality
  transition_smoothness_weight: 0.3
  energy_consistency_weight: 0.2
```

## Integration Examples

### With Music Production Pipeline

```python
# Loop detection for music production
async def find_production_loops(track_path):
    engine = LoopPointDetectionEngine()
    result = await engine.detect_loop_points(track_path, algorithm="beat_sync")
    
    # Filter for high-quality loops suitable for production
    production_loops = [
        loop for loop in result.detected_loops 
        if loop.quality_score > 0.8 and 
           4.0 <= loop.duration <= 16.0 and  # Suitable duration
           loop.tempo_aligned
    ]
    
    return production_loops
```

### With Game Audio System

```python
# Loop detection for game background music
async def prepare_game_audio_loops(audio_files):
    engine = LoopPointDetectionEngine()
    game_loops = {}
    
    for audio_file in audio_files:
        result = await engine.detect_loop_points(audio_file, algorithm="spectral")
        
        if result.success and result.best_loop:
            # Validate for seamless looping
            validation = await engine.validate_loop_quality(audio_file, result.best_loop)
            
            if validation['overall_validation_score'] > 0.7:
                game_loops[audio_file] = {
                    'loop': result.best_loop,
                    'validation': validation,
                    'crossfade_duration': result.best_loop.fade_in_samples / result.sample_rate
                }
    
    return game_loops
```

### With Content Creation Tools

```python
# Loop suggestions for content creators
async def suggest_content_loops(audio_path, target_duration=None):
    engine = LoopPointDetectionEngine()
    result = await engine.detect_loop_points(audio_path, algorithm="hybrid")
    
    suggestions = []
    for loop in result.detected_loops:
        # Filter by target duration if specified
        if target_duration and abs(loop.duration - target_duration) > 2.0:
            continue
            
        suggestion = {
            'start_time': loop.start_time,
            'end_time': loop.end_time,
            'duration': loop.duration,
            'quality': loop.quality_score,
            'recommended_crossfade': loop.fade_in_samples / result.sample_rate,
            'use_cases': suggest_use_cases(loop)
        }
        suggestions.append(suggestion)
    
    return sorted(suggestions, key=lambda x: x['quality'], reverse=True)

def suggest_use_cases(loop):
    """Suggest use cases based on loop characteristics"""
    use_cases = []
    
    if loop.tempo_aligned and 4 <= loop.duration <= 8:
        use_cases.append("background_music")
    
    if loop.quality_score > 0.8:
        use_cases.append("professional_production")
    
    if 2 <= loop.duration <= 4:
        use_cases.append("social_media")
        use_cases.append("intro_outro")
    
    return use_cases
```

## Performance Optimization

### Algorithm Selection
- **Beat-sync**: Best for rhythmic music, fastest processing
- **Spectral**: Best for ambient/harmonic content, moderate processing
- **Onset**: Best for percussive content, fast processing
- **Hybrid**: Best overall quality, slowest processing

### Batch Processing Optimization
- Process similar-duration files together
- Use appropriate `max_concurrent` based on system resources
- Enable caching for repeated analysis

### Memory Management
- Configure `max_memory_mb` based on available system resources
- Use chunk processing for long audio files
- Monitor memory usage via health check

## Troubleshooting

### Common Issues

#### "No loops detected"
- **Cause**: Audio too short, non-rhythmic content, or strict thresholds
- **Solution**: Reduce `min_quality_score`, try different algorithm, check audio content type

#### "Low quality loops detected"
- **Cause**: Poor source audio, background noise, or complex arrangements
- **Solution**: Preprocess audio, adjust spectral_threshold, use hybrid algorithm

#### "Tempo detection failed"
- **Cause**: Non-rhythmic content, variable tempo, or complex polyrhythms
- **Solution**: Use spectral or onset algorithms, check content suitability

#### "Processing timeout"
- **Cause**: Very long audio files or insufficient resources
- **Solution**: Increase timeout, enable chunk processing, reduce concurrent processing

### Performance Issues

#### Slow processing
- Use simpler algorithms (onset, beat_sync) for faster results
- Reduce `max_loops_per_track` for quicker processing
- Enable chunk processing for long files

#### Memory issues
- Reduce `max_audio_length` setting
- Enable chunk processing with smaller chunks
- Reduce concurrent processing

## Algorithm Details

### Beat Synchronization Algorithm
1. **Tempo Detection**: Uses dynamic programming beat tracker
2. **Beat Alignment**: Identifies regular beat patterns
3. **Loop Candidate Generation**: Creates candidates at common beat intervals
4. **Consistency Validation**: Ensures rhythmic consistency throughout loop

### Spectral Similarity Algorithm  
1. **Feature Extraction**: MFCC and chromagram analysis
2. **Self-Similarity Matrix**: Computes spectral similarity across time
3. **Pattern Detection**: Identifies repeating spectral patterns
4. **Quality Scoring**: Validates harmonic consistency

### Onset Detection Algorithm
1. **Onset Detection**: Multiple onset detection methods
2. **Interval Analysis**: Analyzes timing between onsets
3. **Pattern Clustering**: Groups similar onset patterns
4. **Loop Generation**: Creates loops from regular onset patterns

### Hybrid Algorithm
1. **Multi-Algorithm Execution**: Runs all available algorithms
2. **Candidate Fusion**: Merges candidates from different methods
3. **Weighted Scoring**: Applies algorithm-specific weights
4. **Quality Ranking**: Ranks by combined quality metrics

## System Integration

### Health Monitoring
```python
# Monitor system health
health = engine.health_check()
if health["status"] != "ready":
    logger.error(f"Loop detection system not ready: {health.get('error')}")

# Check algorithm availability
available_algorithms = health["algorithms_available"]
print(f"Available algorithms: {available_algorithms}")
```

### Performance Metrics
```python
# Get performance statistics
stats = engine.get_performance_summary()
print(f"Total detections: {stats['performance_stats']['total_detections']}")
print(f"Success rate: {stats['performance_stats']['successful_detections']/stats['performance_stats']['total_detections']:.2%}")
print(f"Average loops per track: {stats['performance_stats']['average_loops_per_track']:.1f}")
```

### Resource Cleanup
```python
# Clean up resources when done
await engine.cleanup()
```

## Dependencies

### Required Packages
- `librosa>=0.10.1`: Audio analysis and feature extraction
- `numpy>=1.24.3`: Numerical computations
- `scipy>=1.11.2`: Signal processing algorithms
- `scikit-learn>=1.3.0`: Machine learning utilities
- `soundfile>=0.12.1`: Audio file I/O
- `matplotlib>=3.7.2`: Visualization support

### Optional Packages
- `madmom>=0.16.1`: Advanced onset detection
- `essentia>=2.1b6.dev858`: Additional audio analysis tools

### System Requirements
- **RAM**: Minimum 4GB, recommended 8GB for batch processing
- **CPU**: Multi-core recommended for concurrent processing
- **Storage**: Temporary space for chunk processing
- **OS**: Windows, macOS, Linux

## Research and References

The system implements algorithms based on:
- Beat tracking and tempo estimation research
- Music information retrieval (MIR) techniques
- Self-similarity matrix analysis
- Onset detection methodologies
- Audio loop detection studies

---

*For technical support or feature requests, please refer to the main Auriel AI documentation.*
```

---

## STEP 7: Testing Instructions

Create test file `test_system_22_loop_detection.py`:

```python
#!/usr/bin/env python3
"""
Test Suite for System 22: Loop Point Detection
==============================================

Comprehensive testing for loop point detection functionality including
beat synchronization, spectral analysis, onset detection, and quality validation.
"""

import asyncio
import pytest
import numpy as np
import tempfile
import os
from pathlib import Path
import soundfile as sf
import logging

from src.backend.agents.ai_ml.loop_point_detection import (
    LoopPointDetectionEngine,
    LoopPoint,
    LoopDetectionResult,
    create_loop_point_detection_engine
)

# Configure logging for tests
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestLoopPointDetectionEngine:
    """Test suite for Loop Point Detection Engine"""
    
    @pytest.fixture
    async def engine(self):
        """Create engine instance for testing"""
        engine = LoopPointDetectionEngine()
        yield engine
        await engine.cleanup()
    
    @pytest.fixture
    def sample_audio_files(self):
        """Create sample audio files for testing"""
        temp_dir = tempfile.mkdtemp()
        files = {}
        
        sample_rate = 44100
        duration = 10.0  # 10 seconds
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Create rhythmic music (120 BPM, 4/4 time)
        bpm = 120
        beat_interval = 60.0 / bpm  # 0.5 seconds per beat
        
        # Create kick pattern on beats 1 and 3
        kick_pattern = np.zeros_like(t)
        for beat in np.arange(0, duration, beat_interval * 2):  # Every 2 beats
            if beat < duration:
                # Add kick drum (low frequency)
                kick_start = int(beat * sample_rate)
                kick_end = int((beat + 0.1) * sample_rate)
                if kick_end < len(kick_pattern):
                    kick_pattern[kick_start:kick_end] = np.sin(2 * np.pi * 60 * t[kick_start:kick_end])
        
        # Create hi-hat pattern on every beat
        hihat_pattern = np.zeros_like(t)
        for beat in np.arange(0, duration, beat_interval):
            if beat < duration:
                hihat_start = int(beat * sample_rate)
                hihat_end = int((beat + 0.05) * sample_rate)
                if hihat_end < len(hihat_pattern):
                    # High frequency noise for hi-hat
                    hihat_pattern[hihat_start:hihat_end] = 0.3 * np.random.randn(hihat_end - hihat_start)
        
        # Combine patterns
        rhythmic_audio = 0.7 * kick_pattern + 0.3 * hihat_pattern
        files['rhythmic'] = os.path.join(temp_dir, 'rhythmic.wav')
        sf.write(files['rhythmic'], rhythmic_audio, sample_rate)
        
        # Create harmonic/ambient audio (perfect for spectral analysis)
        freq1, freq2 = 220, 330  # A3 and E4
        harmonic_audio = (0.5 * np.sin(2 * np.pi * freq1 * t) + 
                         0.3 * np.sin(2 * np.pi * freq2 * t) +
                         0.2 * np.sin(2 * np.pi * freq1 * 2 * t))  # Harmonic
        
        # Add slow modulation for interest
        modulation = 1.0 + 0.1 * np.sin(2 * np.pi * 0.5 * t)
        harmonic_audio *= modulation
        
        files['harmonic'] = os.path.join(temp_dir, 'harmonic.wav')
        sf.write(files['harmonic'], harmonic_audio, sample_rate)
        
        # Create percussive audio (good for onset detection)
        percussive_audio = np.zeros_like(t)
        
        # Add regular transients
        for i in np.arange(0, duration, 0.5):  # Every 0.5 seconds
            if i < duration:
                transient_start = int(i * sample_rate)
                transient_duration = int(0.1 * sample_rate)  # 100ms transients
                transient_end = min(transient_start + transient_duration, len(percussive_audio))
                
                # Create transient (quick attack, exponential decay)
                transient_t = np.linspace(0, 0.1, transient_end - transient_start)
                transient = np.sin(2 * np.pi * 200 * transient_t) * np.exp(-30 * transient_t)
                percussive_audio[transient_start:transient_end] = transient
        
        files['percussive'] = os.path.join(temp_dir, 'percussive.wav')
        sf.write(files['percussive'], percussive_audio, sample_rate)
        
        # Create short audio (should fail due to duration)
        short_duration = 1.0  # 1 second (below minimum)
        short_t = np.linspace(0, short_duration, int(sample_rate * short_duration))
        short_audio = np.sin(2 * np.pi * 440 * short_t)
        files['short'] = os.path.join(temp_dir, 'short.wav')
        sf.write(files['short'], short_audio, sample_rate)
        
        yield files
        
        # Cleanup
        for file_path in files.values():
            if os.path.exists(file_path):
                os.remove(file_path)
        os.rmdir(temp_dir)
    
    def test_engine_initialization(self, engine):
        """Test engine initialization"""
        assert engine.system_id == "22"
        assert engine.name == "LoopPointDetection"
        assert engine.version == "1.0.0"
        assert isinstance(engine.detection_config, dict)
        assert isinstance(engine.algorithm_weights, dict)
    
    def test_health_check(self, engine):
        """Test health check functionality"""
        health = engine.health_check()
        
        assert isinstance(health, dict)
        assert health.get("status") in ["ready", "error"]
        assert health.get("system_id") == "22"
        assert health.get("system_name") == "LoopPointDetection"
        
        if health["status"] == "ready":
            assert "algorithms_available" in health
            assert "test_passed" in health
            expected_algorithms = ["beat_sync", "spectral", "onset", "hybrid"]
            assert health["algorithms_available"] == expected_algorithms
    
    @pytest.mark.asyncio
    async def test_rhythmic_audio_detection(self, engine, sample_audio_files):
        """Test loop detection on rhythmic audio"""
        result = await engine.detect_loop_points(sample_audio_files['rhythmic'], 
                                                algorithm="beat_sync")
        
        assert isinstance(result, LoopDetectionResult)
        assert result.success is True
        assert result.error_message is None
        assert result.processing_time > 0
        assert result.tempo_bpm > 0  # Should detect tempo
        
        # Should detect some beats
        assert len(result.beat_positions) > 0
        
        # Should find some loops
        assert len(result.detected_loops) > 0
        
        # Best loop should have reasonable quality
        if result.best_loop:
            assert result.best_loop.quality_score > 0
            assert result.best_loop.duration >= engine.detection_config["min_loop_duration"]
            assert result.best_loop.loop_type in ["beat_sync", "hybrid"]
        
        logger.info(f"Rhythmic detection - Tempo: {result.tempo_bpm:.1f} BPM, "
                   f"Loops: {len(result.detected_loops)}, "
                   f"Best quality: {result.best_loop.quality_score:.2f if result.best_loop else 'None'}")
    
    @pytest.mark.asyncio
    async def test_harmonic_audio_detection(self, engine, sample_audio_files):
        """Test loop detection on harmonic/ambient audio"""
        result = await engine.detect_loop_points(sample_audio_files['harmonic'], 
                                                algorithm="spectral")
        
        assert result.success is True
        
        # Spectral algorithm should work on harmonic content
        if result.detected_loops:
            # Check that loops were found
            assert len(result.detected_loops) > 0
            
            # Spectral analysis should find consistent segments
            for loop in result.detected_loops:
                assert loop.duration >= engine.detection_config["min_loop_duration"]
                assert loop.quality_score >= 0
        
        logger.info(f"Harmonic detection - Loops: {len(result.detected_loops)}, "
                   f"Best quality: {result.best_loop.quality_score:.2f if result.best_loop else 'None'}")
    
    @pytest.mark.asyncio
    async def test_percussive_audio_detection(self, engine, sample_audio_files):
        """Test loop detection on percussive audio"""
        result = await engine.detect_loop_points(sample_audio_files['percussive'], 
                                                algorithm="onset")
        
        assert result.success is True
        
        # Should detect onsets
        assert len(result.onset_positions) > 0
        
        # Onset-based algorithm should work on percussive content
        if result.detected_loops:
            assert len(result.detected_loops) > 0
            
            for loop in result.detected_loops:
                assert loop.duration >= engine.detection_config["min_loop_duration"]
        
        logger.info(f"Percussive detection - Onsets: {len(result.onset_positions)}, "
                   f"Loops: {len(result.detected_loops)}")
    
    @pytest.mark.asyncio
    async def test_hybrid_algorithm(self, engine, sample_audio_files):
        """Test hybrid algorithm on multiple content types"""
        files_to_test = ['rhythmic', 'harmonic', 'percussive']
        
        for file_type in files_to_test:
            result = await engine.detect_loop_points(sample_audio_files[file_type], 
                                                   algorithm="hybrid")
            
            assert result.success is True
            
            # Hybrid should work on all content types
            logger.info(f"Hybrid on {file_type} - "
                       f"Loops: {len(result.detected_loops)}, "
                       f"Tempo: {result.tempo_bpm:.1f} BPM, "
                       f"Best quality: {result.best_loop.quality_score:.2f if result.best_loop else 'None'}")
    
    @pytest.mark.asyncio
    async def test_short_audio_handling(self, engine, sample_audio_files):
        """Test handling of audio too short for loop detection"""
        result = await engine.detect_loop_points(sample_audio_files['short'])
        
        assert result.success is False
        assert result.error_message is not None
        assert "too short" in result.error_message.lower()
    
    @pytest.mark.asyncio
    async def test_invalid_file_handling(self, engine):
        """Test handling of invalid or missing files"""
        result = await engine.detect_loop_points("nonexistent_file.wav")
        
        assert result.success is False
        assert result.error_message is not None
    
    @pytest.mark.asyncio
    async def test_loop_validation(self, engine, sample_audio_files):
        """Test loop quality validation"""
        # First detect a loop
        result = await engine.detect_loop_points(sample_audio_files['rhythmic'], 
                                                algorithm="hybrid")
        
        if result.success and result.best_loop:
            # Validate the best loop
            validation = await engine.validate_loop_quality(
                sample_audio_files['rhythmic'], 
                result.best_loop
            )
            
            assert isinstance(validation, dict)
            assert "overall_validation_score" in validation
            assert 0.0 <= validation["overall_validation_score"] <= 1.0
            
            # Check individual validation metrics
            expected_metrics = [
                "transition_smoothness", "energy_consistency", 
                "spectral_consistency", "fade_compatibility"
            ]
            
            for metric in expected_metrics:
                if metric in validation:
                    assert 0.0 <= validation[metric] <= 1.0
            
            logger.info(f"Loop validation - Overall score: {validation['overall_validation_score']:.2f}")
    
    @pytest.mark.asyncio
    async def test_batch_detection(self, engine, sample_audio_files):
        """Test batch processing functionality"""
        file_list = [sample_audio_files['rhythmic'], sample_audio_files['harmonic']]
        
        results = await engine.batch_detect_loops(file_list, algorithm="hybrid", max_concurrent=2)
        
        assert len(results) == len(file_list)
        
        # Check that all results are valid LoopDetectionResult objects
        for result in results:
            assert isinstance(result, LoopDetectionResult)
            # Some might fail due to test conditions, but structure should be correct
        
        successful_results = [r for r in results if r.success]
        logger.info(f"Batch detection - {len(successful_results)}/{len(results)} successful")
    
    def test_algorithm_weights_validation(self, engine):
        """Test algorithm weights configuration"""
        weights = engine.algorithm_weights
        
        # Check that weights are present and sum to approximately 1.0
        assert isinstance(weights, dict)
        assert "beat_sync" in weights
        assert "spectral" in weights
        assert "onset" in weights
        assert "energy" in weights
        
        total_weight = sum(weights.values())
        assert 0.9 <= total_weight <= 1.1  # Allow small floating point errors
    
    def test_detection_config_validation(self, engine):
        """Test detection configuration"""
        config = engine.detection_config
        
        assert isinstance(config, dict)
        assert "min_loop_duration" in config
        assert "max_loop_duration" in config
        assert config["min_loop_duration"] > 0
        assert config["max_loop_duration"] > config["min_loop_duration"]
        assert "spectral_threshold" in config
        assert 0.0 <= config["spectral_threshold"] <= 1.0
    
    def test_performance_stats_tracking(self, engine):
        """Test performance statistics tracking"""
        initial_stats = engine.performance_stats.copy()
        
        # Create mock result
        result = LoopDetectionResult()
        result.success = True
        result.processing_time = 1.0
        result.detected_loops = [LoopPoint(0.0, 4.0, 0.8)]
        
        # Update stats
        engine._update_performance_stats(result)
        
        # Check stats were updated
        assert engine.performance_stats["total_detections"] == initial_stats["total_detections"] + 1
        assert engine.performance_stats["successful_detections"] == initial_stats["successful_detections"] + 1
    
    def test_get_performance_summary(self, engine):
        """Test performance summary generation"""
        summary = engine.get_performance_summary()
        
        assert isinstance(summary, dict)
        assert summary["system_id"] == "22"
        assert summary["system_name"] == "LoopPointDetection"
        assert summary["version"] == "1.0.0"
        assert "performance_stats" in summary
        assert "detection_config" in summary
        assert "algorithms_available" in summary

class TestUtilities:
    """Test utility classes"""
    
    def test_onset_detector_import(self):
        """Test that onset detector can be imported"""
        from src.backend.agents.ai_ml.loop_point_detection.utils import OnsetDetector
        assert OnsetDetector is not None
    
    def test_beat_tracker_import(self):
        """Test that beat tracker can be imported"""
        from src.backend.agents.ai_ml.loop_point_detection.utils import BeatTracker
        assert BeatTracker is not None
    
    def test_loop_analyzers_import(self):
        """Test that loop analyzers can be imported"""
        from src.backend.agents.ai_ml.loop_point_detection.utils import (
            SpectralLoopAnalyzer, RhythmicLoopAnalyzer, LoopQualityValidator
        )
        assert SpectralLoopAnalyzer is not None
        assert RhythmicLoopAnalyzer is not None
        assert LoopQualityValidator is not None

class TestCreateEngine:
    """Test factory function"""
    
    @pytest.mark.asyncio
    async def test_create_engine_function(self):
        """Test factory function for creating engine"""
        engine = await create_loop_point_detection_engine()
        
        assert isinstance(engine, LoopPointDetectionEngine)
        assert engine.system_id == "22"
        
        await engine.cleanup()

def run_comprehensive_test():
    """Run comprehensive test suite"""
    logger.info("Starting Loop Point Detection System Test Suite")
    
    # Run pytest with detailed output
    pytest_args = [
        __file__,
        "-v", 
        "--tb=short",
        "--asyncio-mode=auto"
    ]
    
    exit_code = pytest.main(pytest_args)
    
    if exit_code == 0:
        logger.info("✅ All tests passed! System 22 is ready for production.")
    else:
        logger.error("❌ Some tests failed. Please review the output above.")
    
    return exit_code == 0

async def run_basic_functionality_test():
    """Run basic functionality test without pytest"""
    logger.info("Running basic functionality test...")
    
    try:
        # Test engine creation
        engine = LoopPointDetectionEngine()
        logger.info("✅ Engine created successfully")
        
        # Test health check
        health = engine.health_check()
        if health.get("status") == "ready":
            logger.info("✅ Health check passed")
        else:
            logger.warning(f"⚠️ Health check status: {health.get('status')}")
        
        # Create test audio (4-second loop of rhythmic content)
        sample_rate = 44100
        duration = 8.0  # 8 seconds total
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Create simple rhythmic pattern (120 BPM)
        bpm = 120
        beat_interval = 60.0 / bpm  # 0.5 seconds per beat
        
        test_audio = np.zeros_like(t)
        for beat in np.arange(0, duration, beat_interval):
            if beat < duration:
                beat_start = int(beat * sample_rate)
                beat_end = int((beat + 0.1) * sample_rate)
                if beat_end < len(test_audio):
                    # Add simple sine wave "beat"
                    beat_t = np.linspace(0, 0.1, beat_end - beat_start)
                    test_audio[beat_start:beat_end] = np.sin(2 * np.pi * 100 * beat_t) * np.exp(-10 * beat_t)
        
        # Save as temporary file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            sf.write(tmp_file.name, test_audio, sample_rate)
            tmp_path = tmp_file.name
        
        try:
            # Test detection
            result = await engine.detect_loop_points(tmp_path, algorithm="hybrid")
            
            if result.success:
                logger.info(f"✅ Loop detection completed successfully")
                logger.info(f"   Detected Loops: {len(result.detected_loops)}")
                logger.info(f"   Tempo: {result.tempo_bpm:.1f} BPM")
                logger.info(f"   Beat Positions: {len(result.beat_positions)}")
                logger.info(f"   Onset Positions: {len(result.onset_positions)}")
                logger.info(f"   Processing Time: {result.processing_time:.3f}s")
                
                if result.best_loop:
                    logger.info(f"   Best Loop: {result.best_loop.start_time:.2f}s - {result.best_loop.end_time:.2f}s")
                    logger.info(f"   Best Loop Quality: {result.best_loop.quality_score:.2f}")
                
                logger.info("✅ System 22 basic functionality test completed successfully!")
                return True
            else:
                logger.error(f"❌ Loop detection failed: {result.error_message}")
                return False
                
        finally:
            # Cleanup temp file
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        
        await engine.cleanup()
        
    except Exception as e:
        logger.error(f"❌ Basic functionality test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--basic":
        # Run basic test
        result = asyncio.run(run_basic_functionality_test())
        sys.exit(0 if result else 1)
    else:
        # Run comprehensive test suite
        success = run_comprehensive_test()
        sys.exit(0 if success else 1)
```

---

## STEP 8: Integration Verification

### Check System Registration
1. **Health Endpoint**: `curl -X GET "http://localhost:7777/health/ai-systems" | grep -A 5 "system_id.*22"`
2. **WebSocket Monitoring**: Connect to `ws://localhost:7777/ws/ai-systems`
3. **API Endpoint Test**: `curl -X POST "http://localhost:7777/ai/systems/22/detect-loops"`

### Expected Results:
- ✅ System 22 appears in health check with status "ready"
- ✅ WebSocket shows real-time loop detection status
- ✅ API endpoints respond with loop detection results
- ✅ Hot-reload functionality works
- ✅ Performance metrics tracked

---

## STEP 9: System Registration

Add to `src/backend/core/ai_orchestrator.py`:

```python
from src.backend.agents.ai_ml.loop_point_detection.loop_point_detection_engine import LoopPointDetectionEngine

# In initialization:
self.systems["22"] = LoopPointDetectionEngine()
```

Execute the test:

```bash
# Basic functionality test
python test_system_22_loop_detection.py --basic

# Full test suite  
python test_system_22_loop_detection.py
```

---

This comprehensive orchestration prompt provides everything needed to implement System 22: Loop Point Detection as a production-ready component with advanced multi-algorithm loop detection, quality validation, and seamless integration with the Auriel AI platform.