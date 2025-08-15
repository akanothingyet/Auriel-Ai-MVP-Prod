"""
System 22: Loop Point Detection Engine
Detects potential loop points in video audio for seamless looping
"""

import librosa
import numpy as np
import logging
from typing import List, Dict, Any, Tuple, Optional
import yaml
import os
from scipy import signal
from sklearn.metrics.pairwise import cosine_similarity
import time
from pathlib import Path
import sys
import asyncio

# Add parent directories to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

logger = logging.getLogger(__name__)

class LoopPointDetectionEngine(BaseAIEngine):
    def __init__(self):
        super().__init__(engine_name="Loop Point Detection Engine")
        self.system_id = "22"
        self.system_name = "Loop Point Detection Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # Loop detection parameters
        self.sample_rate = self.config['processing']['sample_rate']
        self.hop_length = self.config['processing']['hop_length']
        self.min_loop_duration = self.config['detection']['min_loop_duration']
        self.max_loop_duration = self.config['detection']['max_loop_duration']
        self.similarity_threshold = self.config['detection']['similarity_threshold']
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
        
        # Initialize processing time tracking
        self._start_time = None
        
        # Mark as initialized
        self.is_initialized = False
    
    async def _load_model(self) -> bool:
        """
        Load the AI model(s) for this engine.
        For loop detection, we primarily use librosa which doesn't require model loading.
        """
        try:
            # Verify dependencies are available
            import librosa
            import scipy
            import sklearn
            
            self.logger.info("All required dependencies loaded successfully")
            self.is_initialized = True
            return True
        except ImportError as e:
            self.logger.error(f"Failed to load dependencies: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input data through the AI system.
        
        Args:
            input_data: Video path or data to process
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult with detected loop points
        """
        start_time = time.time()
        
        try:
            # Extract video path and metadata
            if isinstance(input_data, str):
                video_path = input_data
                metadata = kwargs.get('metadata', {})
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path'))
                metadata = input_data.get('metadata', {})
            else:
                raise ValueError(f"Unsupported input type: {type(input_data)}")
            
            # Process video for loop points
            result = await self._process_video_async(video_path, metadata)
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time,
                metadata={
                    'system_id': self.system_id,
                    'system_name': self.system_name,
                    'version': self.version
                }
            )
            
        except Exception as e:
            self.logger.error(f"Processing failed: {e}")
            processing_time = time.time() - start_time
            
            # Try fallback processing
            try:
                fallback_result = await self._fallback_process_async(input_data)
                return ProcessingResult(
                    success=True,
                    data=fallback_result,
                    processing_time=processing_time,
                    metadata={'fallback_mode': True}
                )
            except Exception as fallback_error:
                return ProcessingResult(
                    success=False,
                    error=str(e),
                    processing_time=processing_time
                )
    
    async def _process_video_async(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Async wrapper for video processing."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._process_video_sync, video_path, metadata)
    
    def _process_video_sync(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Synchronous video processing implementation."""
        self._start_time = time.time()
        
        # Extract audio from video
        audio, sr = librosa.load(video_path, sr=self.sample_rate)
        duration = len(audio) / sr
        
        # Detect loop points
        loop_points = self._detect_loop_points(audio, sr)
        
        # Analyze loop quality
        loop_analysis = self._analyze_loop_quality(audio, sr, loop_points)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'duration': duration,
            'loop_points': loop_points,
            'loop_analysis': loop_analysis,
            'best_loops': self._rank_loop_points(loop_points, loop_analysis),
            'processing_time': self._get_processing_time(),
            'status': 'success'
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
        
        # Limit comparisons for performance
        max_comparisons = 100
        comparisons = 0
        
        for window_size in range(window_frames, min(max_window_frames, combined_features.shape[0] // 2)):
            if comparisons >= max_comparisons:
                break
                
            for start_idx in range(0, combined_features.shape[0] - 2 * window_size, window_size // 2):
                if comparisons >= max_comparisons:
                    break
                    
                segment1 = combined_features[start_idx:start_idx + window_size]
                
                # Look for similar segments later in the audio
                for end_search_start in range(start_idx + window_size, 
                                            combined_features.shape[0] - window_size, window_size // 2):
                    if comparisons >= max_comparisons:
                        break
                        
                    segment2 = combined_features[end_search_start:end_search_start + window_size]
                    
                    # Calculate similarity
                    similarity = self._calculate_segment_similarity(segment1, segment2)
                    comparisons += 1
                    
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
    
    async def _fallback_process_async(self, input_data: Any) -> Dict[str, Any]:
        """Async wrapper for fallback processing."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._fallback_process_sync, input_data)
    
    def _fallback_process_sync(self, input_data: Any) -> Dict[str, Any]:
        """Fallback processing with basic loop detection."""
        try:
            # Extract video path
            if isinstance(input_data, str):
                video_path = input_data
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path'))
            else:
                video_path = str(input_data)
            
            audio, sr = librosa.load(video_path, sr=22050)
            duration = len(audio) / sr
            
            # Simple beat-based loop detection
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
            beat_times = librosa.frames_to_time(beats, sr=sr)
            
            # Create loop candidates based on beat multiples
            basic_loops = []
            if len(beat_times) > 8:  # Need at least 8 beats
                for i in range(min(5, len(beat_times) - 4)):  # Limit to 5 starting points
                    for length in [4, 8]:  # Just 4 or 8 beat loops for simplicity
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
                'system_name': self.system_name,
                'video_path': video_path,
                'duration': duration,
                'loop_points': basic_loops[:5],  # Limit results
                'fallback_mode': True,
                'status': 'success',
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
                'system_name': self.system_name,
                'error': str(e),
                'loop_points': [],
                'status': 'error'
            }
    
    def _get_processing_time(self) -> float:
        """Get processing time in seconds."""
        if self._start_time:
            return time.time() - self._start_time
        return 0.0
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration if config file is missing."""
        return {
            'system': {
                'id': '22',
                'name': 'Loop Point Detection Engine',
                'version': '1.0.0',
                'requires_gpu': False
            },
            'processing': {
                'sample_rate': 44100,
                'hop_length': 512,
                'batch_size': 1,
                'timeout': 300,
                'max_retries': 3
            },
            'detection': {
                'min_loop_duration': 0.5,
                'max_loop_duration': 120.0,
                'similarity_threshold': 0.7,
                'max_candidates': 20,
                'max_results': 10,
                'crossfade_duration': 0.1
            },
            'analysis': {
                'feature_weights': {
                    'chroma': 0.3,
                    'mfcc': 0.3,
                    'spectral_centroid': 0.2,
                    'rms': 0.2
                }
            },
            'quality_thresholds': {
                'excellent': 0.8,
                'good': 0.6,
                'fair': 0.4
            }
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for loop point detection system."""
        return {
            'status': 'ready' if self.is_initialized else 'initializing',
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