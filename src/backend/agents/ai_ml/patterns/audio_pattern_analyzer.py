"""
Audio Pattern Analyzer
=====================

Analyzes audio patterns in video content including music genres, voice styles,
sound effects, silence patterns, and audio rhythms.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import librosa
import librosa.display
from scipy.signal import find_peaks
from scipy.fft import fft
import torch
import torch.nn as nn
from collections import defaultdict

from .pattern_types import AudioPatternType, PatternMetadata, PatternCategory
from ..core.base_analyzer import BaseAnalyzer
import logging

logger = logging.getLogger(__name__)


class AudioPatternAnalyzer(BaseAnalyzer):
    """Analyzes audio patterns in video content."""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize audio pattern analyzer.
        
        Args:
            model_path: Path to pre-trained audio model
        """
        super().__init__()
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Audio processing parameters
        self.sample_rate = 22050
        self.hop_length = 512
        self.n_mfcc = 13
        self.n_fft = 2048
        
        # Pattern-specific analyzers
        self.music_analyzer = MusicPatternAnalyzer()
        self.voice_analyzer = VoicePatternAnalyzer()
        self.sound_effect_analyzer = SoundEffectAnalyzer()
        self.silence_analyzer = SilencePatternAnalyzer()
        
        # Initialize audio feature extractor
        self.feature_extractor = self._init_audio_model(model_path)
        
        # Pattern detection thresholds
        self.thresholds = {
            'music_confidence': 0.7,
            'voice_clarity': 0.6,
            'effect_prominence': 0.5,
            'silence_significance': 0.8
        }
    
    def _init_audio_model(self, model_path: Optional[str]) -> nn.Module:
        """Initialize audio feature extraction model."""
        # Simple audio classifier for demonstration
        class AudioFeatureExtractor(nn.Module):
            def __init__(self, input_size=128, hidden_size=256, output_size=128):
                super().__init__()
                self.lstm = nn.LSTM(input_size, hidden_size, 2, batch_first=True, bidirectional=True)
                self.fc = nn.Linear(hidden_size * 2, output_size)
                self.dropout = nn.Dropout(0.3)
                
            def forward(self, x):
                lstm_out, _ = self.lstm(x)
                # Take the last output
                last_output = lstm_out[:, -1, :]
                features = self.fc(self.dropout(last_output))
                return features
        
        model = AudioFeatureExtractor()
        model.to(self.device)
        model.eval()
        return model
    
    def analyze(self, audio_data: np.ndarray, sr: int = None) -> Dict[str, Any]:
        """
        Analyze audio patterns in audio data.
        
        Args:
            audio_data: Audio signal as numpy array
            sr: Sample rate (defaults to self.sample_rate)
            
        Returns:
            Dictionary of detected audio patterns
        """
        if sr is None:
            sr = self.sample_rate
        
        # Resample if necessary
        if sr != self.sample_rate:
            audio_data = librosa.resample(audio_data, orig_sr=sr, target_sr=self.sample_rate)
        
        patterns = {
            'music_patterns': [],
            'voice_patterns': [],
            'sound_effects': [],
            'silence_patterns': [],
            'audio_rhythms': [],
            'summary': {}
        }
        
        # Extract basic audio features
        features = self._extract_audio_features(audio_data)
        
        # Analyze music patterns
        music_patterns = self.music_analyzer.analyze(audio_data, self.sample_rate, features)
        patterns['music_patterns'] = music_patterns['patterns']
        
        # Analyze voice patterns
        voice_patterns = self.voice_analyzer.analyze(audio_data, self.sample_rate, features)
        patterns['voice_patterns'] = voice_patterns['patterns']
        
        # Analyze sound effects
        sound_effects = self.sound_effect_analyzer.analyze(audio_data, self.sample_rate, features)
        patterns['sound_effects'] = sound_effects['patterns']
        
        # Analyze silence patterns
        silence_patterns = self.silence_analyzer.analyze(audio_data, self.sample_rate)
        patterns['silence_patterns'] = silence_patterns['patterns']
        
        # Extract audio rhythm patterns
        patterns['audio_rhythms'] = self._analyze_audio_rhythm(audio_data, features)
        
        # Generate summary
        patterns['summary'] = self._generate_pattern_summary(patterns)
        
        return patterns
    
    def _extract_audio_features(self, audio: np.ndarray) -> Dict[str, np.ndarray]:
        """Extract comprehensive audio features."""
        features = {}
        
        # MFCC features
        features['mfcc'] = librosa.feature.mfcc(
            y=audio, sr=self.sample_rate, n_mfcc=self.n_mfcc,
            hop_length=self.hop_length
        )
        
        # Spectral features
        features['spectral_centroid'] = librosa.feature.spectral_centroid(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        features['spectral_rolloff'] = librosa.feature.spectral_rolloff(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        features['spectral_bandwidth'] = librosa.feature.spectral_bandwidth(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        
        # Rhythm features
        features['tempo'], features['beats'] = librosa.beat.beat_track(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        
        # Energy features
        features['rms'] = librosa.feature.rms(
            y=audio, hop_length=self.hop_length
        )
        features['zero_crossing_rate'] = librosa.feature.zero_crossing_rate(
            audio, hop_length=self.hop_length
        )
        
        # Pitch features
        pitches, magnitudes = librosa.piptrack(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        features['pitch'] = pitches
        features['pitch_magnitude'] = magnitudes
        
        return features
    
    def extract_features(self, audio_segments: List[np.ndarray]) -> np.ndarray:
        """Extract deep audio features from segments."""
        all_features = []
        
        with torch.no_grad():
            for segment in audio_segments:
                # Extract spectral features
                mfcc = librosa.feature.mfcc(
                    y=segment, sr=self.sample_rate, n_mfcc=self.n_mfcc
                )
                
                # Prepare for model
                mfcc_tensor = torch.from_numpy(mfcc.T).float().unsqueeze(0)
                mfcc_tensor = mfcc_tensor.to(self.device)
                
                # Extract features
                features = self.feature_extractor(mfcc_tensor)
                all_features.append(features.squeeze().cpu().numpy())
        
        return np.array(all_features)
    
    def _analyze_audio_rhythm(self, audio: np.ndarray, features: Dict[str, np.ndarray]) -> List[Dict[str, Any]]:
        """Analyze audio rhythm patterns."""
        rhythms = []
        
        # Beat pattern analysis
        tempo = features['tempo']
        beats = features['beats']
        
        # Onset detection
        onset_envelope = librosa.onset.onset_strength(
            y=audio, sr=self.sample_rate, hop_length=self.hop_length
        )
        onsets = librosa.onset.onset_detect(
            onset_envelope=onset_envelope, sr=self.sample_rate,
            hop_length=self.hop_length, units='time'
        )
        
        # Rhythm regularity
        if len(onsets) > 1:
            onset_intervals = np.diff(onsets)
            rhythm_regularity = 1.0 - (np.std(onset_intervals) / (np.mean(onset_intervals) + 1e-6))
            
            rhythms.append({
                'type': AudioPatternType.BEAT_PATTERN.value,
                'tempo': float(tempo),
                'beat_count': len(beats),
                'onset_count': len(onsets),
                'rhythm_regularity': float(rhythm_regularity),
                'average_interval': float(np.mean(onset_intervals)) if len(onset_intervals) > 0 else 0,
                'syncopation_score': self._calculate_syncopation(beats, onsets)
            })
        
        # Volume dynamics
        rms = features['rms'][0]
        dynamics = self._analyze_dynamics(rms)
        if dynamics:
            rhythms.append({
                'type': AudioPatternType.VOLUME_DYNAMICS.value,
                'dynamic_range': dynamics['range'],
                'average_level': dynamics['average'],
                'peak_count': dynamics['peaks'],
                'variation_score': dynamics['variation']
            })
        
        return rhythms
    
    def _calculate_syncopation(self, beats: np.ndarray, onsets: np.ndarray) -> float:
        """Calculate syncopation score."""
        if len(beats) == 0 or len(onsets) == 0:
            return 0.0
        
        # Convert beat indices to time
        beat_times = librosa.frames_to_time(
            beats, sr=self.sample_rate, hop_length=self.hop_length
        )
        
        # Find onsets that don't align with beats
        off_beat_count = 0
        for onset in onsets:
            min_distance = np.min(np.abs(beat_times - onset))
            if min_distance > 0.05:  # 50ms threshold
                off_beat_count += 1
        
        syncopation = off_beat_count / len(onsets) if len(onsets) > 0 else 0
        return float(syncopation)
    
    def _analyze_dynamics(self, rms: np.ndarray) -> Dict[str, float]:
        """Analyze volume dynamics."""
        if len(rms) == 0:
            return {}
        
        # Find peaks in RMS
        peaks, _ = find_peaks(rms, height=np.mean(rms) + np.std(rms))
        
        return {
            'range': float(np.max(rms) - np.min(rms)),
            'average': float(np.mean(rms)),
            'peaks': len(peaks),
            'variation': float(np.std(rms) / (np.mean(rms) + 1e-6))
        }
    
    def _generate_pattern_summary(self, patterns: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary of audio patterns."""
        summary = {
            'dominant_audio_type': 'mixed',
            'tempo': None,
            'mood': 'neutral',
            'energy_level': 'medium',
            'audio_complexity': 0.5
        }
        
        # Determine dominant audio type
        pattern_counts = {
            'music': len(patterns['music_patterns']),
            'voice': len(patterns['voice_patterns']),
            'effects': len(patterns['sound_effects']),
            'silence': len(patterns['silence_patterns'])
        }
        
        if pattern_counts:
            summary['dominant_audio_type'] = max(pattern_counts, key=pattern_counts.get)
        
        # Extract tempo if available
        for rhythm in patterns['audio_rhythms']:
            if rhythm['type'] == AudioPatternType.BEAT_PATTERN.value:
                summary['tempo'] = rhythm['tempo']
                break
        
        # Determine mood based on patterns
        if patterns['music_patterns']:
            moods = [p.get('mood', 'neutral') for p in patterns['music_patterns']]
            if moods:
                summary['mood'] = max(set(moods), key=moods.count)
        
        # Calculate energy level
        energy_scores = []
        for rhythm in patterns['audio_rhythms']:
            if 'average_level' in rhythm:
                energy_scores.append(rhythm['average_level'])
        
        if energy_scores:
            avg_energy = np.mean(energy_scores)
            if avg_energy > 0.7:
                summary['energy_level'] = 'high'
            elif avg_energy < 0.3:
                summary['energy_level'] = 'low'
        
        # Calculate complexity
        complexity_factors = [
            len(patterns['music_patterns']) / 5.0,
            len(patterns['voice_patterns']) / 5.0,
            len(patterns['sound_effects']) / 10.0,
            len(patterns['audio_rhythms']) / 5.0
        ]
        summary['audio_complexity'] = min(1.0, np.mean(complexity_factors))
        
        return summary
    
    def create_pattern_metadata(self,
                              pattern_data: Dict[str, Any],
                              pattern_id: str) -> PatternMetadata:
        """Create pattern metadata for storage."""
        # Calculate success metrics
        success_metrics = {
            'engagement_score': pattern_data.get('engagement_potential', 0.5),
            'viral_score': pattern_data.get('viral_potential', 0.5),
            'success_score': pattern_data.get('overall_score', 0.5)
        }
        
        # Extract pattern features
        feature_vector = self._extract_pattern_features(pattern_data)
        
        metadata = PatternMetadata(
            pattern_id=pattern_id,
            category=PatternCategory.AUDIO,
            subcategory=pattern_data['type'],
            name=pattern_data.get('name', f"Audio Pattern {pattern_id}"),
            description=pattern_data.get('description', ''),
            platforms=pattern_data.get('platforms', ['tiktok', 'instagram', 'youtube']),
            content_types=pattern_data.get('content_types', ['general']),
            success_metrics=success_metrics,
            feature_vector=feature_vector,
            tags=pattern_data.get('tags', []),
            confidence_score=pattern_data.get('confidence', 0.8)
        )
        
        return metadata
    
    def _extract_pattern_features(self, pattern_data: Dict[str, Any]) -> np.ndarray:
        """Extract feature vector from pattern data."""
        features = []
        
        # Add pattern type encoding
        pattern_type = pattern_data.get('type', 'unknown')
        type_encoding = self._encode_pattern_type(pattern_type)
        features.extend(type_encoding)
        
        # Add numerical features
        numerical_features = [
            pattern_data.get('tempo', 0.0) / 200.0,  # Normalize tempo
            pattern_data.get('energy', 0.0),
            pattern_data.get('valence', 0.0),
            pattern_data.get('complexity', 0.0),
            pattern_data.get('prominence', 0.0),
            pattern_data.get('duration', 0.0) / 300.0  # Normalize duration
        ]
        features.extend(numerical_features)
        
        # Pad to expected dimension (128 for audio patterns)
        target_dim = 128
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return np.array(features[:target_dim], dtype=np.float32)
    
    def _encode_pattern_type(self, pattern_type: str) -> List[float]:
        """One-hot encode pattern type."""
        all_types = [t.value for t in AudioPatternType]
        encoding = [0.0] * len(all_types)
        
        if pattern_type in all_types:
            idx = all_types.index(pattern_type)
            encoding[idx] = 1.0
        
        return encoding


class MusicPatternAnalyzer:
    """Analyzes music patterns in audio."""
    
    def analyze(self, audio: np.ndarray, sr: int, features: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """Analyze music patterns."""
        patterns = {'patterns': []}
        
        # Detect music segments
        music_segments = self._detect_music_segments(audio, sr, features)
        
        for segment in music_segments:
            # Analyze genre characteristics
            genre_features = self._analyze_genre_features(segment['audio'], sr)
            
            # Analyze musical mood
            mood = self._analyze_musical_mood(genre_features)
            
            # Detect key musical elements
            musical_elements = self._detect_musical_elements(segment['audio'], sr)
            
            patterns['patterns'].append({
                'type': AudioPatternType.MUSIC_GENRE.value,
                'start_time': segment['start'],
                'end_time': segment['end'],
                'genre_features': genre_features,
                'mood': mood,
                'musical_elements': musical_elements,
                'confidence': segment['confidence']
            })
        
        return patterns
    
    def _detect_music_segments(self, audio: np.ndarray, sr: int, features: Dict[str, np.ndarray]) -> List[Dict[str, Any]]:
        """Detect segments containing music."""
        segments = []
        
        # Use spectral features to detect music
        spectral_centroid = features['spectral_centroid'][0]
        spectral_rolloff = features['spectral_rolloff'][0]
        
        # Music typically has consistent spectral characteristics
        window_size = int(sr / features['tempo'] * 4) if features['tempo'] > 0 else sr
        
        # Simple music detection based on spectral features
        for i in range(0, len(audio) - window_size, window_size // 2):
            segment = audio[i:i + window_size]
            
            # Calculate segment features
            segment_centroid = np.mean(librosa.feature.spectral_centroid(y=segment, sr=sr))
            segment_rolloff = np.mean(librosa.feature.spectral_rolloff(y=segment, sr=sr))
            
            # Music detection heuristics
            if 1000 < segment_centroid < 4000 and segment_rolloff > 2000:
                segments.append({
                    'audio': segment,
                    'start': i / sr,
                    'end': (i + window_size) / sr,
                    'confidence': 0.8
                })
        
        return segments
    
    def _analyze_genre_features(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Extract genre-related features."""
        # Tempo
        tempo, _ = librosa.beat.beat_track(y=audio, sr=sr)
        
        # Spectral features
        spectral_contrast = librosa.feature.spectral_contrast(y=audio, sr=sr)
        
        # Harmonic and percussive components
        harmonic, percussive = librosa.effects.hpss(audio)
        
        harmonic_ratio = np.sum(np.abs(harmonic)) / (np.sum(np.abs(audio)) + 1e-6)
        percussive_ratio = np.sum(np.abs(percussive)) / (np.sum(np.abs(audio)) + 1e-6)
        
        return {
            'tempo': float(tempo),
            'spectral_contrast': float(np.mean(spectral_contrast)),
            'harmonic_ratio': float(harmonic_ratio),
            'percussive_ratio': float(percussive_ratio),
            'bass_presence': float(np.mean(spectral_contrast[0])),  # Low frequency contrast
            'treble_presence': float(np.mean(spectral_contrast[-1]))  # High frequency contrast
        }
    
    def _analyze_musical_mood(self, genre_features: Dict[str, float]) -> str:
        """Determine musical mood based on features."""
        tempo = genre_features['tempo']
        harmonic_ratio = genre_features['harmonic_ratio']
        
        # Simple mood classification
        if tempo > 140:
            if harmonic_ratio < 0.5:
                return 'energetic'
            else:
                return 'upbeat'
        elif tempo < 80:
            if harmonic_ratio > 0.7:
                return 'calm'
            else:
                return 'melancholic'
        else:
            if harmonic_ratio > 0.6:
                return 'positive'
            else:
                return 'neutral'
    
    def _detect_musical_elements(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Detect specific musical elements."""
        elements = {}
        
        # Detect drums/percussion
        _, percussive = librosa.effects.hpss(audio)
        percussion_energy = np.sum(np.abs(percussive)) / len(percussive)
        elements['has_drums'] = percussion_energy > 0.1
        
        # Detect bass
        stft = librosa.stft(audio)
        bass_bins = stft[:int(200 * len(stft) / (sr/2)), :]  # Below 200Hz
        bass_energy = np.sum(np.abs(bass_bins)) / bass_bins.size
        elements['has_bass'] = bass_energy > 0.05
        
        # Detect melody (simplified)
        pitches, magnitudes = librosa.piptrack(y=audio, sr=sr)
        melody_presence = np.sum(magnitudes > 0.1) / magnitudes.size
        elements['has_melody'] = melody_presence > 0.1
        
        return elements


class VoicePatternAnalyzer:
    """Analyzes voice patterns in audio."""
    
    def analyze(self, audio: np.ndarray, sr: int, features: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """Analyze voice patterns."""
        patterns = {'patterns': []}
        
        # Detect voice segments
        voice_segments = self._detect_voice_segments(audio, sr, features)
        
        for segment in voice_segments:
            # Analyze voice characteristics
            voice_features = self._analyze_voice_features(segment['audio'], sr)
            
            # Detect speech patterns
            speech_pattern = self._detect_speech_pattern(segment['audio'], sr)
            
            # Analyze emotional tone
            emotional_tone = self._analyze_emotional_tone(voice_features)
            
            patterns['patterns'].append({
                'type': AudioPatternType.VOICE_STYLE.value,
                'start_time': segment['start'],
                'end_time': segment['end'],
                'voice_features': voice_features,
                'speech_pattern': speech_pattern,
                'emotional_tone': emotional_tone,
                'confidence': segment['confidence']
            })
        
        return patterns
    
    def _detect_voice_segments(self, audio: np.ndarray, sr: int, features: Dict[str, np.ndarray]) -> List[Dict[str, Any]]:
        """Detect segments containing voice."""
        segments = []
        
        # Voice detection using zero crossing rate and spectral features
        zcr = features['zero_crossing_rate'][0]
        spectral_centroid = features['spectral_centroid'][0]
        
        # Voice typically has specific ZCR and spectral characteristics
        window_size = int(sr * 0.5)  # 500ms windows
        
        for i in range(0, len(audio) - window_size, window_size // 2):
            segment = audio[i:i + window_size]
            
            # Calculate segment features
            segment_zcr = np.mean(librosa.feature.zero_crossing_rate(segment))
            segment_centroid = np.mean(librosa.feature.spectral_centroid(y=segment, sr=sr))
            
            # Voice detection heuristics
            if 0.02 < segment_zcr < 0.1 and 500 < segment_centroid < 3000:
                segments.append({
                    'audio': segment,
                    'start': i / sr,
                    'end': (i + window_size) / sr,
                    'confidence': 0.7
                })
        
        return segments
    
    def _analyze_voice_features(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Extract voice-specific features."""
        # Fundamental frequency estimation
        f0, voiced_flag, voiced_probs = librosa.pyin(
            audio, fmin=librosa.note_to_hz('C2'), fmax=librosa.note_to_hz('C7')
        )
        
        # Remove NaN values
        valid_f0 = f0[~np.isnan(f0)]
        
        features = {
            'mean_pitch': float(np.mean(valid_f0)) if len(valid_f0) > 0 else 0,
            'pitch_range': float(np.ptp(valid_f0)) if len(valid_f0) > 0 else 0,
            'pitch_variance': float(np.var(valid_f0)) if len(valid_f0) > 0 else 0,
            'voiced_ratio': float(np.mean(voiced_flag)),
            'voice_confidence': float(np.mean(voiced_probs))
        }
        
        # Speaking rate (simplified)
        onset_env = librosa.onset.onset_strength(y=audio, sr=sr)
        onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr)
        features['speaking_rate'] = len(onsets) / (len(audio) / sr) if len(audio) > 0 else 0
        
        return features
    
    def _detect_speech_pattern(self, audio: np.ndarray, sr: int) -> str:
        """Detect speech pattern type."""
        # Analyze speech rhythm
        onset_env = librosa.onset.onset_strength(y=audio, sr=sr)
        tempo, _ = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr)
        
        # Analyze pauses
        rms = librosa.feature.rms(y=audio)[0]
        silence_threshold = np.mean(rms) * 0.1
        silent_frames = rms < silence_threshold
        
        # Count pause segments
        pause_count = 0
        in_pause = False
        for is_silent in silent_frames:
            if is_silent and not in_pause:
                pause_count += 1
                in_pause = True
            elif not is_silent:
                in_pause = False
        
        # Classify speech pattern
        pause_rate = pause_count / (len(audio) / sr) if len(audio) > 0 else 0
        
        if tempo > 180:
            return 'rapid'
        elif tempo < 100:
            if pause_rate > 2:
                return 'dramatic'
            else:
                return 'slow'
        else:
            if pause_rate > 3:
                return 'conversational'
            else:
                return 'narrative'
    
    def _analyze_emotional_tone(self, voice_features: Dict[str, float]) -> str:
        """Analyze emotional tone from voice features."""
        pitch_variance = voice_features['pitch_variance']
        mean_pitch = voice_features['mean_pitch']
        
        # Simple emotional classification
        if pitch_variance > 50:
            if mean_pitch > 200:
                return 'excited'
            else:
                return 'expressive'
        elif pitch_variance < 20:
            if mean_pitch < 150:
                return 'calm'
            else:
                return 'neutral'
        else:
            if mean_pitch > 180:
                return 'positive'
            else:
                return 'conversational'


class SoundEffectAnalyzer:
    """Analyzes sound effects in audio."""
    
    def analyze(self, audio: np.ndarray, sr: int, features: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """Analyze sound effects."""
        patterns = {'patterns': []}
        
        # Detect transient events (potential sound effects)
        transients = self._detect_transients(audio, sr)
        
        for transient in transients:
            # Classify sound effect type
            effect_type = self._classify_sound_effect(transient['audio'], sr)
            
            # Analyze effect characteristics
            characteristics = self._analyze_effect_characteristics(transient['audio'], sr)
            
            patterns['patterns'].append({
                'type': AudioPatternType.SOUND_EFFECT.value,
                'effect_type': effect_type,
                'start_time': transient['start'],
                'duration': transient['duration'],
                'characteristics': characteristics,
                'prominence': transient['prominence']
            })
        
        return patterns
    
    def _detect_transients(self, audio: np.ndarray, sr: int) -> List[Dict[str, Any]]:
        """Detect transient events that might be sound effects."""
        transients = []
        
        # Onset detection with backtracking
        onset_env = librosa.onset.onset_strength(y=audio, sr=sr)
        onset_frames = librosa.onset.onset_detect(
            onset_envelope=onset_env, sr=sr, backtrack=True
        )
        
        # Analyze each onset
        for i, onset_frame in enumerate(onset_frames):
            start_sample = onset_frame * 512  # hop_length
            
            # Find end of transient (next onset or energy drop)
            if i < len(onset_frames) - 1:
                end_sample = onset_frames[i + 1] * 512
            else:
                # Find where energy drops
                end_sample = min(start_sample + sr, len(audio))  # Max 1 second
            
            if end_sample > start_sample:
                transient_audio = audio[start_sample:end_sample]
                
                # Calculate prominence
                transient_energy = np.sum(np.abs(transient_audio))
                surrounding_start = max(0, start_sample - sr // 2)
                surrounding_end = min(len(audio), end_sample + sr // 2)
                surrounding_energy = np.sum(np.abs(audio[surrounding_start:surrounding_end]))
                
                prominence = transient_energy / (surrounding_energy + 1e-6)
                
                if prominence > 0.3:  # Significant transient
                    transients.append({
                        'audio': transient_audio,
                        'start': start_sample / sr,
                        'duration': (end_sample - start_sample) / sr,
                        'prominence': float(prominence)
                    })
        
        return transients
    
    def _classify_sound_effect(self, audio: np.ndarray, sr: int) -> str:
        """Classify the type of sound effect."""
        # Extract features for classification
        duration = len(audio) / sr
        
        # Spectral characteristics
        spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr))
        spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=audio, sr=sr))
        
        # Zero crossing rate
        zcr = np.mean(librosa.feature.zero_crossing_rate(audio))
        
        # Simple classification rules
        if duration < 0.1:
            if spectral_centroid > 5000:
                return 'click'
            elif zcr > 0.1:
                return 'pop'
            else:
                return 'thud'
        elif duration < 0.5:
            if spectral_bandwidth > 3000:
                return 'whoosh'
            elif spectral_centroid < 1000:
                return 'boom'
            else:
                return 'swish'
        else:
            if spectral_centroid > 3000:
                return 'ambient_high'
            else:
                return 'ambient_low'
    
    def _analyze_effect_characteristics(self, audio: np.ndarray, sr: int) -> Dict[str, float]:
        """Analyze characteristics of sound effect."""
        # Attack time (time to reach peak)
        envelope = np.abs(audio)
        peak_idx = np.argmax(envelope)
        attack_time = peak_idx / sr
        
        # Decay characteristics
        if peak_idx < len(envelope) - 1:
            decay_portion = envelope[peak_idx:]
            decay_time = np.argmax(decay_portion < 0.1 * envelope[peak_idx]) / sr
        else:
            decay_time = 0
        
        # Frequency characteristics
        fft = np.fft.fft(audio)
        freqs = np.fft.fftfreq(len(audio), 1/sr)
        
        # Find dominant frequency
        positive_freqs = freqs[:len(freqs)//2]
        magnitude = np.abs(fft[:len(fft)//2])
        dominant_freq = positive_freqs[np.argmax(magnitude)]
        
        return {
            'attack_time': float(attack_time),
            'decay_time': float(decay_time),
            'dominant_frequency': float(dominant_freq),
            'sharpness': float(attack_time / (decay_time + attack_time + 1e-6))
        }


class SilencePatternAnalyzer:
    """Analyzes silence patterns in audio."""
    
    def analyze(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze silence patterns."""
        patterns = {'patterns': []}
        
        # Detect silence segments
        silence_segments = self._detect_silence_segments(audio, sr)
        
        for segment in silence_segments:
            # Analyze silence context
            context = self._analyze_silence_context(audio, sr, segment)
            
            # Determine silence purpose
            purpose = self._determine_silence_purpose(segment, context)
            
            patterns['patterns'].append({
                'type': AudioPatternType.SILENCE_PATTERN.value,
                'start_time': segment['start'],
                'duration': segment['duration'],
                'purpose': purpose,
                'context': context,
                'effectiveness': segment['effectiveness']
            })
        
        return patterns
    
    def _detect_silence_segments(self, audio: np.ndarray, sr: int) -> List[Dict[str, Any]]:
        """Detect silence segments in audio."""
        segments = []
        
        # Calculate RMS energy
        hop_length = 512
        rms = librosa.feature.rms(y=audio, hop_length=hop_length)[0]
        
        # Dynamic threshold based on overall energy
        silence_threshold = np.percentile(rms, 20)
        
        # Find silence regions
        silent_frames = rms < silence_threshold
        
        # Group consecutive silent frames
        silence_start = None
        for i, is_silent in enumerate(silent_frames):
            if is_silent and silence_start is None:
                silence_start = i
            elif not is_silent and silence_start is not None:
                # End of silence segment
                start_time = silence_start * hop_length / sr
                end_time = i * hop_length / sr
                duration = end_time - start_time
                
                if duration > 0.1:  # Minimum 100ms to be significant
                    segments.append({
                        'start': start_time,
                        'duration': duration,
                        'start_frame': silence_start,
                        'end_frame': i,
                        'effectiveness': self._calculate_silence_effectiveness(duration)
                    })
                
                silence_start = None
        
        return segments
    
    def _analyze_silence_context(self, audio: np.ndarray, sr: int, segment: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the context around a silence segment."""
        context = {}
        
        # Get audio before and after silence
        hop_length = 512
        start_sample = segment['start_frame'] * hop_length
        end_sample = segment['end_frame'] * hop_length
        
        # Analyze pre-silence (1 second before)
        pre_start = max(0, start_sample - sr)
        if pre_start < start_sample:
            pre_audio = audio[pre_start:start_sample]
            pre_energy = np.mean(np.abs(pre_audio))
            context['pre_energy'] = float(pre_energy)
            
            # Check if pre-silence has speech
            pre_zcr = np.mean(librosa.feature.zero_crossing_rate(pre_audio))
            context['pre_has_speech'] = 0.02 < pre_zcr < 0.1
        
        # Analyze post-silence (1 second after)
        post_end = min(len(audio), end_sample + sr)
        if end_sample < post_end:
            post_audio = audio[end_sample:post_end]
            post_energy = np.mean(np.abs(post_audio))
            context['post_energy'] = float(post_energy)
            
            # Check if post-silence has speech
            post_zcr = np.mean(librosa.feature.zero_crossing_rate(post_audio))
            context['post_has_speech'] = 0.02 < post_zcr < 0.1
        
        # Energy change
        if 'pre_energy' in context and 'post_energy' in context:
            context['energy_change'] = context['post_energy'] - context['pre_energy']
        
        return context
    
    def _determine_silence_purpose(self, segment: Dict[str, Any], context: Dict[str, Any]) -> str:
        """Determine the purpose of a silence segment."""
        duration = segment['duration']
        
        # Dramatic pause (longer silence with speech context)
        if duration > 1.0:
            if context.get('pre_has_speech') or context.get('post_has_speech'):
                return 'dramatic_pause'
            else:
                return 'section_break'
        
        # Breath pause (short silence in speech)
        elif duration < 0.3:
            if context.get('pre_has_speech') and context.get('post_has_speech'):
                return 'breath_pause'
        
        # Emphasis pause (medium silence before energy increase)
        elif 0.3 <= duration <= 1.0:
            energy_change = context.get('energy_change', 0)
            if energy_change > 0.2:
                return 'emphasis_pause'
            elif energy_change < -0.2:
                return 'trailing_silence'
        
        return 'general_pause'
    
    def _calculate_silence_effectiveness(self, duration: float) -> float:
        """Calculate how effective a silence duration is."""
        # Optimal silence durations for different purposes
        if 0.2 <= duration <= 0.4:  # Natural pause
            return 0.9
        elif 0.8 <= duration <= 1.5:  # Dramatic pause
            return 0.85
        elif duration > 3.0:  # Too long
            return 0.3
        else:
            # Linear interpolation for other durations
            return 0.5 + 0.3 * np.exp(-abs(duration - 0.7))