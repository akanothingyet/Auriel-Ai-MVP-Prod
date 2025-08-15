"""
System 14: Music Recognition Engine
Auriel AI - Audio fingerprinting and music identification system
"""

import librosa
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
import os
import json
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Import base class from new architecture
try:
    from ....core.base_engine import BaseEngine
except:
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))
    try:
        from core.base_engine import BaseEngine
    except:
        # Fallback base class if base_engine not available
        class BaseEngine:
            def __init__(self):
                pass
            
            async def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
                raise NotImplementedError
            
            def health_check(self) -> Dict[str, Any]:
                return {'status': 'healthy'}

class MusicRecognitionEngine(BaseEngine):
    """
    Music Recognition System using audio fingerprinting and spectral analysis.
    Identifies songs, analyzes musical elements, and detects genre/mood.
    """
    
    def __init__(self):
        super().__init__()
        self.system_id = "14"
        self.system_name = "Music Recognition System"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Music recognition parameters
        self.sample_rate = 22050
        self.chunk_duration = 10.0  # seconds
        self.hop_length = 512
        self.n_chroma = 12
        
        # Initialize fingerprint database (simplified for MVP)
        self.fingerprint_db = {}
        self.genre_models = self._initialize_genre_models()
        
        # Threading for parallel processing
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    async def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Process video to recognize music content using audio fingerprinting.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing music recognition results
        """
        try:
            # Extract audio from video
            audio, sr = await self._extract_audio(video_path)
            
            if audio is None:
                return self._create_empty_result(video_path, "No audio found")
            
            # Process in parallel
            tasks = [
                self._generate_fingerprint_async(audio, sr),
                self._analyze_musical_elements_async(audio, sr),
                self._detect_beats_and_tempo_async(audio, sr)
            ]
            
            results = await asyncio.gather(*tasks)
            fingerprint, musical_analysis, rhythm_analysis = results
            
            # Match against database
            matches = self._match_fingerprint(fingerprint)
            
            # Predict genre and mood
            genre_prediction = self._predict_genre(musical_analysis)
            mood_prediction = self._predict_mood(musical_analysis, rhythm_analysis)
            
            # Identify key moments for viral clips
            viral_moments = self._identify_viral_moments(audio, sr, rhythm_analysis)
            
            result = {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'duration': len(audio) / sr,
                'matches': matches,
                'musical_analysis': musical_analysis,
                'rhythm_analysis': rhythm_analysis,
                'genre': genre_prediction,
                'mood': mood_prediction,
                'viral_moments': viral_moments,
                'fingerprint_quality': self._assess_fingerprint_quality(fingerprint),
                'processing_status': 'success'
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error processing video: {e}")
            return self._create_error_result(video_path, str(e))
    
    async def _extract_audio(self, video_path: str) -> Tuple[Optional[np.ndarray], Optional[int]]:
        """Extract audio from video file."""
        try:
            # Use librosa to load audio (works with video files too)
            audio, sr = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                lambda: librosa.load(video_path, sr=self.sample_rate)
            )
            return audio, sr
        except Exception as e:
            self.logger.error(f"Failed to extract audio: {e}")
            return None, None
    
    async def _generate_fingerprint_async(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Generate audio fingerprint asynchronously."""
        return await asyncio.get_event_loop().run_in_executor(
            self.executor,
            self._generate_fingerprint,
            audio,
            sr
        )
    
    def _generate_fingerprint(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Generate audio fingerprint using chroma features and spectral analysis."""
        fingerprint = {}
        
        # Chroma features (pitch class profiles)
        chroma = librosa.feature.chroma_stft(y=audio, sr=sr, hop_length=self.hop_length)
        fingerprint['chroma'] = {
            'mean': np.mean(chroma, axis=1).tolist(),
            'std': np.std(chroma, axis=1).tolist(),
            'sequence': chroma[:, ::10].tolist()[:100]  # Downsample and limit for matching
        }
        
        # Spectral features
        spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
        spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
        spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sr)[0]
        
        fingerprint['spectral'] = {
            'centroid_mean': float(np.mean(spectral_centroid)),
            'centroid_std': float(np.std(spectral_centroid)),
            'rolloff_mean': float(np.mean(spectral_rolloff)),
            'rolloff_std': float(np.std(spectral_rolloff)),
            'bandwidth_mean': float(np.mean(spectral_bandwidth)),
            'bandwidth_std': float(np.std(spectral_bandwidth))
        }
        
        # Tempo and rhythm
        tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
        onset_strength = librosa.onset.onset_strength(y=audio, sr=sr)
        
        fingerprint['rhythm'] = {
            'tempo': float(tempo),
            'beat_strength': float(np.mean(onset_strength)),
            'beat_regularity': float(np.std(np.diff(beats))) if len(beats) > 1 else 0.0
        }
        
        # MFCC for timbre
        mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)
        fingerprint['timbre'] = {
            'mfcc_mean': np.mean(mfcc, axis=1).tolist(),
            'mfcc_std': np.std(mfcc, axis=1).tolist()
        }
        
        return fingerprint
    
    async def _analyze_musical_elements_async(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze musical elements asynchronously."""
        return await asyncio.get_event_loop().run_in_executor(
            self.executor,
            self._analyze_musical_elements,
            audio,
            sr
        )
    
    def _analyze_musical_elements(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze musical elements for genre and mood prediction."""
        analysis = {}
        
        # Harmonic and percussive separation
        harmonic, percussive = librosa.effects.hpss(audio)
        
        # Key and tonality analysis
        chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sr)
        key = self._estimate_key(chroma)
        
        # Energy and dynamics
        rms = librosa.feature.rms(y=audio)[0]
        zcr = librosa.feature.zero_crossing_rate(audio)[0]
        
        # Spectral features for timbre
        mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)
        spectral_contrast = librosa.feature.spectral_contrast(y=audio, sr=sr)
        
        analysis = {
            'key': key,
            'energy_mean': float(np.mean(rms)),
            'energy_std': float(np.std(rms)),
            'energy_max': float(np.max(rms)),
            'zcr_mean': float(np.mean(zcr)),
            'mfcc_features': {
                'mean': np.mean(mfcc, axis=1).tolist(),
                'std': np.std(mfcc, axis=1).tolist()
            },
            'spectral_contrast': {
                'mean': np.mean(spectral_contrast, axis=1).tolist(),
                'std': np.std(spectral_contrast, axis=1).tolist()
            },
            'harmonic_ratio': float(np.mean(np.abs(harmonic)) / (np.mean(np.abs(audio)) + 1e-8)),
            'percussive_ratio': float(np.mean(np.abs(percussive)) / (np.mean(np.abs(audio)) + 1e-8))
        }
        
        return analysis
    
    async def _detect_beats_and_tempo_async(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Detect beats and tempo asynchronously."""
        return await asyncio.get_event_loop().run_in_executor(
            self.executor,
            self._detect_beats_and_tempo,
            audio,
            sr
        )
    
    def _detect_beats_and_tempo(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Detect beats, tempo, and rhythm patterns."""
        # Beat tracking
        tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
        
        # Onset detection
        onset_envelope = librosa.onset.onset_strength(y=audio, sr=sr)
        onsets = librosa.onset.onset_detect(onset_envelope=onset_envelope, sr=sr)
        
        # Tempo stability
        if len(beats) > 10:
            beat_intervals = np.diff(librosa.frames_to_time(beats, sr=sr))
            tempo_stability = 1.0 - (np.std(beat_intervals) / (np.mean(beat_intervals) + 1e-8))
        else:
            tempo_stability = 0.0
        
        # Rhythm complexity
        rhythm_complexity = len(onsets) / (len(audio) / sr)  # Onsets per second
        
        return {
            'tempo': float(tempo),
            'num_beats': len(beats),
            'beat_times': librosa.frames_to_time(beats, sr=sr).tolist()[:100],  # Limit for response size
            'tempo_stability': float(tempo_stability),
            'rhythm_complexity': float(rhythm_complexity),
            'onset_density': float(len(onsets) / (len(audio) / sr))
        }
    
    def _match_fingerprint(self, fingerprint: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Match fingerprint against database (simplified for MVP)."""
        matches = []
        
        # In production, this would query a real fingerprint database
        # For now, return example matches for demonstration
        if fingerprint['rhythm']['tempo'] > 120:
            matches.append({
                'track_id': 'demo_001',
                'title': 'High Energy Track',
                'artist': 'Demo Artist',
                'similarity': 0.85,
                'confidence': 'high',
                'match_type': 'tempo_based'
            })
        
        if fingerprint['spectral']['centroid_mean'] > 2000:
            matches.append({
                'track_id': 'demo_002',
                'title': 'Bright Sound Track',
                'artist': 'Demo Artist 2',
                'similarity': 0.72,
                'confidence': 'medium',
                'match_type': 'spectral_based'
            })
        
        return matches
    
    def _predict_genre(self, musical_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Predict genre based on musical analysis."""
        features = musical_analysis
        
        # Rule-based genre classification
        genre_scores = {
            'electronic': 0.0,
            'rock': 0.0,
            'pop': 0.0,
            'classical': 0.0,
            'jazz': 0.0,
            'hip_hop': 0.0,
            'ambient': 0.0
        }
        
        # Electronic music indicators
        if features['energy_mean'] > 0.1 and features['zcr_mean'] < 0.1:
            genre_scores['electronic'] += 0.4
        
        # Rock music indicators
        if features['energy_mean'] > 0.15 and features['percussive_ratio'] > 0.3:
            genre_scores['rock'] += 0.5
        
        # Classical music indicators
        if features['harmonic_ratio'] > 0.7 and features['energy_std'] < 0.05:
            genre_scores['classical'] += 0.6
        
        # Pop music indicators
        if 0.05 < features['energy_mean'] < 0.15 and features['harmonic_ratio'] > 0.5:
            genre_scores['pop'] += 0.5
        
        # Hip hop indicators
        if features['percussive_ratio'] > 0.4 and features['energy_mean'] > 0.1:
            genre_scores['hip_hop'] += 0.4
        
        # Jazz indicators
        if features['harmonic_ratio'] > 0.6 and features['energy_std'] > 0.1:
            genre_scores['jazz'] += 0.4
        
        # Ambient indicators
        if features['energy_mean'] < 0.05 and features['harmonic_ratio'] > 0.8:
            genre_scores['ambient'] += 0.5
        
        # Normalize scores
        total_score = sum(genre_scores.values())
        if total_score > 0:
            genre_scores = {k: v/total_score for k, v in genre_scores.items()}
        
        # Find top genres
        sorted_genres = sorted(genre_scores.items(), key=lambda x: x[1], reverse=True)
        
        return {
            'primary_genre': sorted_genres[0][0] if sorted_genres else 'unknown',
            'confidence': sorted_genres[0][1] if sorted_genres else 0.0,
            'secondary_genre': sorted_genres[1][0] if len(sorted_genres) > 1 else None,
            'all_scores': genre_scores
        }
    
    def _predict_mood(self, musical_analysis: Dict[str, Any], rhythm_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Predict mood based on musical and rhythm analysis."""
        features = musical_analysis
        rhythm = rhythm_analysis
        
        mood_scores = {
            'happy': 0.0,
            'sad': 0.0,
            'energetic': 0.0,
            'calm': 0.0,
            'dramatic': 0.0,
            'aggressive': 0.0,
            'melancholic': 0.0,
            'uplifting': 0.0
        }
        
        # Energy-based mood
        if features['energy_mean'] > 0.2:
            mood_scores['energetic'] += 0.5
            mood_scores['aggressive'] += 0.3
        elif features['energy_mean'] < 0.05:
            mood_scores['calm'] += 0.5
            mood_scores['melancholic'] += 0.3
        
        # Tempo-based mood
        if rhythm['tempo'] > 120:
            mood_scores['energetic'] += 0.3
            mood_scores['happy'] += 0.3
        elif rhythm['tempo'] < 70:
            mood_scores['calm'] += 0.3
            mood_scores['sad'] += 0.2
        
        # Key-based mood (simplified)
        if features['key'] in ['C', 'D', 'E', 'F', 'G', 'A', 'B']:  # Major keys
            mood_scores['happy'] += 0.3
            mood_scores['uplifting'] += 0.3
        else:  # Minor keys
            mood_scores['sad'] += 0.3
            mood_scores['dramatic'] += 0.2
            mood_scores['melancholic'] += 0.2
        
        # Harmonic content
        if features['harmonic_ratio'] > 0.7:
            mood_scores['calm'] += 0.2
            mood_scores['melancholic'] += 0.1
        
        # Percussive content
        if features['percussive_ratio'] > 0.4:
            mood_scores['aggressive'] += 0.3
            mood_scores['energetic'] += 0.2
        
        # Normalize scores
        total_score = sum(mood_scores.values())
        if total_score > 0:
            mood_scores = {k: v/total_score for k, v in mood_scores.items()}
        
        # Find top moods
        sorted_moods = sorted(mood_scores.items(), key=lambda x: x[1], reverse=True)
        
        return {
            'primary_mood': sorted_moods[0][0] if sorted_moods else 'unknown',
            'confidence': sorted_moods[0][1] if sorted_moods else 0.0,
            'secondary_mood': sorted_moods[1][0] if len(sorted_moods) > 1 else None,
            'all_scores': mood_scores
        }
    
    def _identify_viral_moments(self, audio: np.ndarray, sr: int, rhythm_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify moments in the music that are good for viral clips."""
        viral_moments = []
        
        # Calculate energy envelope
        hop_length = 512
        frame_length = 2048
        energy = librosa.feature.rms(y=audio, frame_length=frame_length, hop_length=hop_length)[0]
        
        # Find energy peaks (potential drop moments)
        energy_peaks = []
        for i in range(1, len(energy) - 1):
            if energy[i] > energy[i-1] and energy[i] > energy[i+1]:
                if energy[i] > np.mean(energy) + np.std(energy):
                    time = librosa.frames_to_time(i, sr=sr, hop_length=hop_length)
                    energy_peaks.append({
                        'time': float(time),
                        'intensity': float(energy[i])
                    })
        
        # Identify beat drops (sudden energy increases)
        for i in range(10, len(energy)):
            window_before = energy[i-10:i]
            window_after = energy[i:min(i+10, len(energy))]
            
            if len(window_after) > 0:
                mean_before = np.mean(window_before)
                mean_after = np.mean(window_after)
                
                if mean_after > mean_before * 1.5:  # 50% increase
                    time = librosa.frames_to_time(i, sr=sr, hop_length=hop_length)
                    viral_moments.append({
                        'type': 'beat_drop',
                        'time': float(time),
                        'confidence': min(mean_after / (mean_before + 1e-8), 1.0),
                        'description': 'Significant energy increase - potential drop'
                    })
        
        # Identify chorus sections (high energy sustained periods)
        threshold = np.mean(energy) + 0.5 * np.std(energy)
        high_energy_frames = energy > threshold
        
        # Group consecutive high energy frames
        in_high_energy = False
        start_frame = 0
        
        for i, is_high in enumerate(high_energy_frames):
            if is_high and not in_high_energy:
                in_high_energy = True
                start_frame = i
            elif not is_high and in_high_energy:
                in_high_energy = False
                duration = (i - start_frame) * hop_length / sr
                if duration > 5.0:  # At least 5 seconds
                    start_time = librosa.frames_to_time(start_frame, sr=sr, hop_length=hop_length)
                    end_time = librosa.frames_to_time(i, sr=sr, hop_length=hop_length)
                    viral_moments.append({
                        'type': 'chorus',
                        'start_time': float(start_time),
                        'end_time': float(end_time),
                        'duration': float(duration),
                        'confidence': 0.8,
                        'description': 'High energy section - likely chorus'
                    })
        
        # Add intro if interesting (first 10 seconds)
        intro_energy = np.mean(energy[:int(10 * sr / hop_length)])
        if intro_energy > np.mean(energy) * 0.8:
            viral_moments.append({
                'type': 'intro',
                'start_time': 0.0,
                'end_time': 10.0,
                'confidence': 0.7,
                'description': 'Strong intro - good for hooks'
            })
        
        # Sort by time
        viral_moments.sort(key=lambda x: x.get('time', x.get('start_time', 0)))
        
        return viral_moments[:10]  # Limit to top 10 moments
    
    def _initialize_genre_models(self) -> Dict[str, Any]:
        """Initialize genre classification models (placeholder for future ML models)."""
        return {
            'electronic': {'weights': None, 'threshold': 0.5},
            'rock': {'weights': None, 'threshold': 0.5},
            'pop': {'weights': None, 'threshold': 0.5},
            'classical': {'weights': None, 'threshold': 0.5},
            'jazz': {'weights': None, 'threshold': 0.5},
            'hip_hop': {'weights': None, 'threshold': 0.5}
        }
    
    def _estimate_key(self, chroma: np.ndarray) -> str:
        """Estimate musical key from chroma features."""
        # Krumhansl-Schmuckler key profiles
        major_profile = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
        minor_profile = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
        
        keys = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        
        chroma_mean = np.mean(chroma, axis=1)
        
        best_key = 'C'
        best_score = -1
        
        for i in range(12):
            # Rotate profiles
            major_rotated = np.roll(major_profile, i)
            minor_rotated = np.roll(minor_profile, i)
            
            # Calculate correlation
            major_corr = np.corrcoef(chroma_mean, major_rotated)[0, 1]
            minor_corr = np.corrcoef(chroma_mean, minor_rotated)[0, 1]
            
            if major_corr > best_score:
                best_score = major_corr
                best_key = keys[i]
            
            if minor_corr > best_score:
                best_score = minor_corr
                best_key = keys[i] + 'm'
        
        return best_key
    
    def _assess_fingerprint_quality(self, fingerprint: Dict[str, Any]) -> str:
        """Assess the quality of the generated fingerprint."""
        quality_score = 0
        
        # Check chroma variance
        if 'chroma' in fingerprint:
            chroma_variance = np.var(fingerprint['chroma']['mean'])
            if chroma_variance > 0.01:
                quality_score += 1
        
        # Check spectral features
        if 'spectral' in fingerprint:
            if fingerprint['spectral']['centroid_std'] > 100:
                quality_score += 1
        
        # Check rhythm detection
        if 'rhythm' in fingerprint:
            if fingerprint['rhythm']['tempo'] > 0 and fingerprint['rhythm']['beat_regularity'] < 10:
                quality_score += 1
        
        if quality_score >= 3:
            return 'high'
        elif quality_score >= 2:
            return 'medium'
        else:
            return 'low'
    
    def _create_empty_result(self, video_path: str, reason: str) -> Dict[str, Any]:
        """Create an empty result when processing fails."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'processing_status': 'no_audio',
            'reason': reason,
            'matches': [],
            'genre': {'primary_genre': 'unknown', 'confidence': 0.0},
            'mood': {'primary_mood': 'unknown', 'confidence': 0.0},
            'viral_moments': []
        }
    
    def _create_error_result(self, video_path: str, error: str) -> Dict[str, Any]:
        """Create an error result."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'processing_status': 'error',
            'error': error,
            'matches': [],
            'genre': {'primary_genre': 'unknown', 'confidence': 0.0},
            'mood': {'primary_mood': 'unknown', 'confidence': 0.0},
            'viral_moments': []
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for music recognition system."""
        return {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'requires_gpu': self.requires_gpu,
            'dependencies': self._check_dependencies(),
            'database_loaded': len(self.fingerprint_db) > 0,
            'database_size': len(self.fingerprint_db)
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
            from sklearn.metrics.pairwise import cosine_similarity
            dependencies['scikit_learn'] = True
        except ImportError:
            dependencies['scikit_learn'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        return dependencies

# Make the engine discoverable
AISystem = MusicRecognitionEngine