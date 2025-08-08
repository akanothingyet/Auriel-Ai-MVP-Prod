"""
Music Genre Classification Engine
================================

Advanced music genre classification system using audio feature analysis and 
machine learning for accurate genre detection, mood analysis, and music 
recommendation for video content optimization.

Features:
- Multi-genre classification with confidence scores
- Audio feature extraction (MFCC, spectral, rhythmic)
- Tempo and key detection
- Mood and energy analysis
- Viral music trend identification
- Platform-specific music recommendations
"""

import numpy as np
import librosa
import torch
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from datetime import datetime
import logging
from pathlib import Path
from collections import Counter
import json

from ..core.base_ai_system import BaseAISystem

logger = logging.getLogger(__name__)

@dataclass
class AudioFeatures:
    """Comprehensive audio features for classification"""
    # Spectral features
    mfccs: np.ndarray
    spectral_centroid: np.ndarray  
    spectral_rolloff: np.ndarray
    spectral_contrast: np.ndarray
    zero_crossing_rate: np.ndarray
    
    # Rhythmic features
    tempo: float
    beat_track: np.ndarray
    onset_strength: np.ndarray
    
    # Harmonic features
    chroma: np.ndarray
    tonnetz: np.ndarray
    
    # Energy features
    rms_energy: np.ndarray
    
    # Derived metrics
    duration: float
    sample_rate: int

@dataclass
class GenreClassification:
    """Genre classification result"""
    primary_genre: str
    confidence: float
    genre_probabilities: Dict[str, float]
    secondary_genres: List[Tuple[str, float]]
    classification_method: str

@dataclass  
class MusicMoodAnalysis:
    """Music mood and energy analysis"""
    energy_level: float  # 0-1 scale
    valence: float      # 0-1 scale (negative to positive)
    danceability: float # 0-1 scale
    mood_labels: List[str]
    emotional_intensity: float
    
@dataclass
class MusicAnalysisResult:
    """Complete music analysis result"""
    audio_id: str
    genre_classification: GenreClassification
    mood_analysis: MusicMoodAnalysis
    audio_features: AudioFeatures
    tempo_analysis: Dict[str, Any]
    key_analysis: Dict[str, Any]
    viral_potential: float
    platform_suitability: Dict[str, float]
    recommendations: List[str]
    processing_time: float

class MusicGenreClassifier(BaseAISystem):
    """Advanced music genre classification system"""
    
    # Supported genres with characteristic features
    GENRE_DEFINITIONS = {
        'pop': {
            'tempo_range': (100, 130),
            'energy_range': (0.5, 0.9),
            'valence_range': (0.4, 0.8),
            'spectral_centroid_range': (1000, 3000),
            'keywords': ['catchy', 'mainstream', 'radio-friendly']
        },
        'rock': {
            'tempo_range': (110, 160),
            'energy_range': (0.6, 1.0),
            'valence_range': (0.3, 0.7),
            'spectral_centroid_range': (1500, 4000),
            'keywords': ['guitar', 'drums', 'powerful']
        },
        'hip-hop': {
            'tempo_range': (70, 140),
            'energy_range': (0.4, 0.9),
            'valence_range': (0.2, 0.8),
            'spectral_centroid_range': (800, 2500),
            'keywords': ['beats', 'rap', 'urban']
        },
        'electronic': {
            'tempo_range': (100, 180),
            'energy_range': (0.6, 1.0),
            'valence_range': (0.3, 0.9),
            'spectral_centroid_range': (1200, 5000),
            'keywords': ['synthetic', 'digital', 'dance']
        },
        'jazz': {
            'tempo_range': (60, 200),
            'energy_range': (0.2, 0.8),
            'valence_range': (0.3, 0.7),
            'spectral_centroid_range': (800, 3000),
            'keywords': ['improvisation', 'complex', 'sophisticated']
        },
        'classical': {
            'tempo_range': (40, 180),
            'energy_range': (0.1, 0.9),
            'valence_range': (0.2, 0.8),
            'spectral_centroid_range': (600, 4000),
            'keywords': ['orchestral', 'sophisticated', 'traditional']
        },
        'country': {
            'tempo_range': (80, 140),
            'energy_range': (0.3, 0.8),
            'valence_range': (0.3, 0.8),
            'spectral_centroid_range': (1000, 3000),
            'keywords': ['acoustic', 'storytelling', 'americana']
        },
        'reggae': {
            'tempo_range': (60, 120),
            'energy_range': (0.3, 0.7),
            'valence_range': (0.4, 0.8),
            'spectral_centroid_range': (800, 2500),
            'keywords': ['offbeat', 'relaxed', 'caribbean']
        },
        'folk': {
            'tempo_range': (60, 120),
            'energy_range': (0.2, 0.6),
            'valence_range': (0.3, 0.7),
            'spectral_centroid_range': (600, 2500),
            'keywords': ['acoustic', 'traditional', 'storytelling']
        },
        'metal': {
            'tempo_range': (120, 200),
            'energy_range': (0.7, 1.0),
            'valence_range': (0.1, 0.5),
            'spectral_centroid_range': (2000, 6000),
            'keywords': ['heavy', 'intense', 'aggressive']
        }
    }
    
    # Platform preferences for music
    PLATFORM_PREFERENCES = {
        'tiktok': {
            'preferred_genres': ['pop', 'hip-hop', 'electronic'],
            'tempo_range': (120, 140),
            'energy_min': 0.6,
            'duration_preference': (15, 30)
        },
        'instagram': {
            'preferred_genres': ['pop', 'hip-hop', 'electronic', 'indie'],
            'tempo_range': (100, 130),
            'energy_min': 0.4,
            'duration_preference': (15, 60)
        },
        'youtube': {
            'preferred_genres': ['all'],
            'tempo_range': (60, 180),
            'energy_min': 0.1,
            'duration_preference': (60, 600)
        }
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.config = config or {}
        
        # Classification parameters
        self.confidence_threshold = self.config.get('confidence_threshold', 0.3)
        self.max_secondary_genres = self.config.get('max_secondary_genres', 3)
        
        # Feature extraction parameters
        self.n_mfcc = self.config.get('n_mfcc', 13)
        self.hop_length = self.config.get('hop_length', 512)
        self.n_fft = self.config.get('n_fft', 2048)
        
    def analyze_music(self, audio_path: str, start_time: float = 0, duration: Optional[float] = None) -> MusicAnalysisResult:
        """
        Comprehensive music analysis
        
        Args:
            audio_path: Path to audio file or audio data
            start_time: Start time in seconds
            duration: Duration to analyze in seconds
            
        Returns:
            Complete music analysis result
        """
        start_processing = datetime.now()
        audio_id = Path(audio_path).stem if isinstance(audio_path, str) else "audio_data"
        
        try:
            # Load audio
            if isinstance(audio_path, str):
                y, sr = librosa.load(audio_path, offset=start_time, duration=duration)
            else:
                y, sr = audio_path, 22050  # Assume audio_path is actually audio data
                
            logger.info(f"Analyzing music: {audio_id} - {len(y)/sr:.2f}s at {sr}Hz")
            
            # Extract comprehensive audio features
            audio_features = self._extract_audio_features(y, sr)
            
            # Classify genre
            genre_classification = self._classify_genre(audio_features)
            
            # Analyze mood and energy
            mood_analysis = self._analyze_mood_energy(audio_features)
            
            # Tempo analysis
            tempo_analysis = self._analyze_tempo(audio_features)
            
            # Key analysis
            key_analysis = self._analyze_key(audio_features)
            
            # Calculate viral potential
            viral_potential = self._calculate_viral_potential(
                genre_classification, mood_analysis, tempo_analysis
            )
            
            # Platform suitability
            platform_suitability = self._analyze_platform_suitability(
                genre_classification, mood_analysis, tempo_analysis
            )
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                genre_classification, mood_analysis, platform_suitability
            )
            
            processing_time = (datetime.now() - start_processing).total_seconds()
            
            result = MusicAnalysisResult(
                audio_id=audio_id,
                genre_classification=genre_classification,
                mood_analysis=mood_analysis,
                audio_features=audio_features,
                tempo_analysis=tempo_analysis,
                key_analysis=key_analysis,
                viral_potential=viral_potential,
                platform_suitability=platform_suitability,
                recommendations=recommendations,
                processing_time=processing_time
            )
            
            logger.info(f"Music analysis complete: {genre_classification.primary_genre} genre, {viral_potential:.2f} viral potential")
            return result
            
        except Exception as e:
            logger.error(f"Error in music analysis: {e}")
            return self._create_empty_result(audio_id, (datetime.now() - start_processing).total_seconds())
    
    def _extract_audio_features(self, y: np.ndarray, sr: int) -> AudioFeatures:
        """Extract comprehensive audio features"""
        try:
            # Spectral features
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=self.n_mfcc, 
                                       hop_length=self.hop_length, n_fft=self.n_fft)
            spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr, hop_length=self.hop_length)
            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr, hop_length=self.hop_length)
            spectral_contrast = librosa.feature.spectral_contrast(y=y, sr=sr, hop_length=self.hop_length)
            zero_crossing_rate = librosa.feature.zero_crossing_rate(y, hop_length=self.hop_length)
            
            # Rhythmic features
            tempo, beat_track = librosa.beat.beat_track(y=y, sr=sr, hop_length=self.hop_length)
            onset_strength = librosa.onset.onset_strength(y=y, sr=sr, hop_length=self.hop_length)
            
            # Harmonic features
            chroma = librosa.feature.chroma_stft(y=y, sr=sr, hop_length=self.hop_length)
            tonnetz = librosa.feature.tonnetz(y=y, sr=sr)
            
            # Energy features
            rms_energy = librosa.feature.rms(y=y, hop_length=self.hop_length)
            
            return AudioFeatures(
                mfccs=mfccs,
                spectral_centroid=spectral_centroid,
                spectral_rolloff=spectral_rolloff,
                spectral_contrast=spectral_contrast,
                zero_crossing_rate=zero_crossing_rate,
                tempo=float(tempo),
                beat_track=beat_track,
                onset_strength=onset_strength,
                chroma=chroma,
                tonnetz=tonnetz,
                rms_energy=rms_energy,
                duration=len(y) / sr,
                sample_rate=sr
            )
            
        except Exception as e:
            logger.error(f"Error extracting audio features: {e}")
            # Return minimal features
            return AudioFeatures(
                mfccs=np.zeros((self.n_mfcc, 1)),
                spectral_centroid=np.zeros((1, 1)),
                spectral_rolloff=np.zeros((1, 1)),
                spectral_contrast=np.zeros((7, 1)),
                zero_crossing_rate=np.zeros((1, 1)),
                tempo=120.0,
                beat_track=np.array([0]),
                onset_strength=np.zeros(1),
                chroma=np.zeros((12, 1)),
                tonnetz=np.zeros((6, 1)),
                rms_energy=np.zeros((1, 1)),
                duration=len(y) / sr if len(y) > 0 else 0,
                sample_rate=sr
            )
    
    def _classify_genre(self, features: AudioFeatures) -> GenreClassification:
        """Classify music genre using feature analysis"""
        genre_scores = {}
        
        # Calculate features for classification
        tempo = features.tempo
        spectral_centroid_mean = np.mean(features.spectral_centroid)
        energy_mean = np.mean(features.rms_energy)
        spectral_contrast_mean = np.mean(features.spectral_contrast)
        
        # Score each genre based on feature matching
        for genre, definition in self.GENRE_DEFINITIONS.items():
            score = 0.0
            
            # Tempo matching
            tempo_range = definition['tempo_range']
            if tempo_range[0] <= tempo <= tempo_range[1]:
                score += 0.3
            else:
                # Penalty for being outside range
                distance = min(abs(tempo - tempo_range[0]), abs(tempo - tempo_range[1]))
                score += max(0, 0.3 - distance / 100.0)
            
            # Spectral centroid matching
            centroid_range = definition['spectral_centroid_range']
            if centroid_range[0] <= spectral_centroid_mean <= centroid_range[1]:
                score += 0.25
            else:
                distance = min(abs(spectral_centroid_mean - centroid_range[0]), 
                             abs(spectral_centroid_mean - centroid_range[1]))
                score += max(0, 0.25 - distance / 2000.0)
            
            # Energy matching (estimated from RMS)
            energy_estimate = min(1.0, energy_mean * 10)  # Normalize
            energy_range = definition['energy_range']
            if energy_range[0] <= energy_estimate <= energy_range[1]:
                score += 0.2
            else:
                distance = min(abs(energy_estimate - energy_range[0]), 
                             abs(energy_estimate - energy_range[1]))
                score += max(0, 0.2 - distance)
            
            # Additional spectral characteristics
            if spectral_contrast_mean > 20:  # High contrast suggests more complex music
                if genre in ['rock', 'metal', 'jazz', 'classical']:
                    score += 0.15
            else:  # Low contrast suggests simpler music
                if genre in ['pop', 'folk', 'reggae']:
                    score += 0.15
            
            # MFCC-based texture analysis (simplified)
            mfcc_variance = np.var(features.mfccs)
            if mfcc_variance > 100:  # High variance suggests complex texture
                if genre in ['jazz', 'classical', 'metal']:
                    score += 0.1
            else:  # Low variance suggests simpler texture
                if genre in ['folk', 'reggae', 'pop']:
                    score += 0.1
            
            genre_scores[genre] = max(0.0, min(1.0, score))
        
        # Normalize scores
        total_score = sum(genre_scores.values())
        if total_score > 0:
            genre_probabilities = {g: s / total_score for g, s in genre_scores.items()}
        else:
            genre_probabilities = {g: 1.0 / len(self.GENRE_DEFINITIONS) for g in self.GENRE_DEFINITIONS}
        
        # Primary genre
        primary_genre = max(genre_probabilities.items(), key=lambda x: x[1])
        
        # Secondary genres
        sorted_genres = sorted(genre_probabilities.items(), key=lambda x: x[1], reverse=True)
        secondary_genres = sorted_genres[1:self.max_secondary_genres + 1]
        
        return GenreClassification(
            primary_genre=primary_genre[0],
            confidence=primary_genre[1],
            genre_probabilities=genre_probabilities,
            secondary_genres=secondary_genres,
            classification_method='feature_matching'
        )
    
    def _analyze_mood_energy(self, features: AudioFeatures) -> MusicMoodAnalysis:
        """Analyze mood and energy of music"""
        # Energy calculation
        energy_level = min(1.0, np.mean(features.rms_energy) * 5)
        
        # Valence calculation (simplified heuristic)
        # Higher spectral centroid and faster tempo generally indicate more positive valence
        tempo_factor = min(1.0, features.tempo / 140.0)
        spectral_factor = min(1.0, np.mean(features.spectral_centroid) / 2000.0)
        chroma_stability = 1.0 - np.std(np.mean(features.chroma, axis=1))
        
        valence = (tempo_factor * 0.4 + spectral_factor * 0.3 + chroma_stability * 0.3)
        valence = max(0.0, min(1.0, valence))
        
        # Danceability (based on tempo and rhythmic regularity)
        beat_strength = np.std(features.onset_strength) if len(features.onset_strength) > 1 else 0
        tempo_dance_factor = 1.0 if 100 <= features.tempo <= 140 else 0.5
        danceability = min(1.0, (beat_strength / 10.0) * tempo_dance_factor + 0.2)
        
        # Emotional intensity
        contrast_intensity = np.mean(features.spectral_contrast) / 30.0
        dynamic_intensity = np.std(features.rms_energy) * 10
        emotional_intensity = min(1.0, (contrast_intensity + dynamic_intensity) / 2)
        
        # Mood labels based on energy and valence
        mood_labels = []
        if energy_level > 0.7 and valence > 0.6:
            mood_labels.extend(['energetic', 'upbeat', 'happy'])
        elif energy_level > 0.7 and valence < 0.4:
            mood_labels.extend(['aggressive', 'intense', 'angry'])
        elif energy_level < 0.3 and valence > 0.6:
            mood_labels.extend(['peaceful', 'relaxed', 'content'])
        elif energy_level < 0.3 and valence < 0.4:
            mood_labels.extend(['sad', 'melancholic', 'somber'])
        else:
            mood_labels.extend(['neutral', 'moderate'])
        
        if danceability > 0.7:
            mood_labels.append('danceable')
        if emotional_intensity > 0.8:
            mood_labels.append('dramatic')
        
        return MusicMoodAnalysis(
            energy_level=energy_level,
            valence=valence,
            danceability=danceability,
            mood_labels=mood_labels,
            emotional_intensity=emotional_intensity
        )
    
    def _analyze_tempo(self, features: AudioFeatures) -> Dict[str, Any]:
        """Analyze tempo characteristics"""
        tempo = features.tempo
        
        # Tempo category
        if tempo < 60:
            tempo_category = 'very_slow'
        elif tempo < 80:
            tempo_category = 'slow'
        elif tempo < 120:
            tempo_category = 'moderate'
        elif tempo < 140:
            tempo_category = 'fast'
        elif tempo < 180:
            tempo_category = 'very_fast'
        else:
            tempo_category = 'extremely_fast'
        
        # Beat consistency (simplified)
        beat_consistency = 1.0 - (np.std(features.onset_strength) / np.mean(features.onset_strength) 
                                 if np.mean(features.onset_strength) > 0 else 0)
        beat_consistency = max(0.0, min(1.0, beat_consistency))
        
        return {
            'tempo_bpm': float(tempo),
            'tempo_category': tempo_category,
            'beat_consistency': beat_consistency,
            'rhythmic_complexity': min(1.0, np.std(features.onset_strength))
        }
    
    def _analyze_key(self, features: AudioFeatures) -> Dict[str, Any]:
        """Analyze key and tonal characteristics"""
        # Chroma-based key estimation (simplified)
        chroma_mean = np.mean(features.chroma, axis=1)
        dominant_pitch_class = np.argmax(chroma_mean)
        
        # Pitch class names
        pitch_classes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        estimated_key = pitch_classes[dominant_pitch_class]
        
        # Key confidence (how much stronger is dominant pitch class)
        key_confidence = chroma_mean[dominant_pitch_class] / np.sum(chroma_mean) if np.sum(chroma_mean) > 0 else 0
        
        # Major/minor estimation (simplified)
        # Look at intervals to determine major vs minor tendency
        major_intervals = [0, 2, 4, 5, 7, 9, 11]  # Major scale intervals
        minor_intervals = [0, 2, 3, 5, 7, 8, 10]  # Natural minor scale intervals
        
        major_strength = np.sum([chroma_mean[(dominant_pitch_class + interval) % 12] for interval in major_intervals])
        minor_strength = np.sum([chroma_mean[(dominant_pitch_class + interval) % 12] for interval in minor_intervals])
        
        mode = 'major' if major_strength > minor_strength else 'minor'
        mode_confidence = abs(major_strength - minor_strength) / (major_strength + minor_strength) if (major_strength + minor_strength) > 0 else 0
        
        return {
            'estimated_key': estimated_key,
            'key_confidence': float(key_confidence),
            'mode': mode,
            'mode_confidence': float(mode_confidence),
            'tonal_stability': float(1.0 - np.std(chroma_mean))
        }
    
    def _calculate_viral_potential(self, genre: GenreClassification, mood: MusicMoodAnalysis, tempo: Dict[str, Any]) -> float:
        """Calculate viral potential based on music characteristics"""
        viral_score = 0.0
        
        # Genre bonuses for viral potential
        viral_genres = ['pop', 'hip-hop', 'electronic']
        if genre.primary_genre in viral_genres:
            viral_score += 0.3
        
        # Energy and mood factors
        if mood.energy_level > 0.6:
            viral_score += 0.2
        if mood.danceability > 0.7:
            viral_score += 0.2
        if 'upbeat' in mood.mood_labels or 'energetic' in mood.mood_labels:
            viral_score += 0.15
        
        # Tempo factors
        tempo_bpm = tempo['tempo_bpm']
        if 120 <= tempo_bpm <= 140:  # Optimal for social media
            viral_score += 0.15
        
        # Beat consistency (predictable rhythm helps memorability)
        if tempo['beat_consistency'] > 0.7:
            viral_score += 0.1
        
        # Emotional intensity (but not too much)
        if 0.5 <= mood.emotional_intensity <= 0.8:
            viral_score += 0.1
        
        return min(1.0, viral_score)
    
    def _analyze_platform_suitability(self, genre: GenreClassification, mood: MusicMoodAnalysis, tempo: Dict[str, Any]) -> Dict[str, float]:
        """Analyze suitability for different platforms"""
        suitability = {}
        
        for platform, prefs in self.PLATFORM_PREFERENCES.items():
            score = 0.0
            
            # Genre preference
            if genre.primary_genre in prefs['preferred_genres'] or 'all' in prefs['preferred_genres']:
                score += 0.4
            
            # Tempo preference
            tempo_bpm = tempo['tempo_bpm']
            tempo_range = prefs['tempo_range']
            if tempo_range[0] <= tempo_bpm <= tempo_range[1]:
                score += 0.3
            else:
                # Penalty for being outside preferred range
                distance = min(abs(tempo_bpm - tempo_range[0]), abs(tempo_bpm - tempo_range[1]))
                score += max(0, 0.3 - distance / 100.0)
            
            # Energy requirement
            if mood.energy_level >= prefs['energy_min']:
                score += 0.2
            else:
                score += mood.energy_level / prefs['energy_min'] * 0.2
            
            # Platform-specific bonuses
            if platform == 'tiktok' and mood.danceability > 0.7:
                score += 0.1
            elif platform == 'instagram' and 'upbeat' in mood.mood_labels:
                score += 0.1
            
            suitability[platform] = min(1.0, score)
        
        return suitability
    
    def _generate_recommendations(self, genre: GenreClassification, mood: MusicMoodAnalysis, 
                                platform_suitability: Dict[str, float]) -> List[str]:
        """Generate music optimization recommendations"""
        recommendations = []
        
        # Genre-based recommendations
        if genre.confidence < 0.5:
            recommendations.append("Consider adding more distinctive genre characteristics for clearer classification")
        
        # Energy recommendations
        if mood.energy_level < 0.4:
            recommendations.append("Increase energy level for better engagement on social media")
        elif mood.energy_level > 0.9:
            recommendations.append("Consider moderating energy level to avoid overwhelming listeners")
        
        # Danceability recommendations
        if mood.danceability > 0.8:
            recommendations.append("High danceability detected - excellent for TikTok and Instagram Reels")
        elif mood.danceability < 0.3:
            recommendations.append("Consider adding more rhythmic elements for social media appeal")
        
        # Platform-specific recommendations
        best_platform = max(platform_suitability.items(), key=lambda x: x[1])
        if best_platform[1] > 0.7:
            recommendations.append(f"Music is well-suited for {best_platform[0]} (score: {best_platform[1]:.2f})")
        
        worst_platform = min(platform_suitability.items(), key=lambda x: x[1])
        if worst_platform[1] < 0.4:
            recommendations.append(f"Consider optimization for {worst_platform[0]} platform")
        
        # Viral potential recommendations
        if mood.danceability > 0.7 and mood.energy_level > 0.6:
            recommendations.append("High viral potential - music has energetic and danceable qualities")
        
        return recommendations
    
    def _create_empty_result(self, audio_id: str, processing_time: float) -> MusicAnalysisResult:
        """Create empty result for error cases"""
        return MusicAnalysisResult(
            audio_id=audio_id,
            genre_classification=GenreClassification(
                primary_genre='unknown',
                confidence=0.0,
                genre_probabilities={},
                secondary_genres=[],
                classification_method='error'
            ),
            mood_analysis=MusicMoodAnalysis(
                energy_level=0.0,
                valence=0.0,
                danceability=0.0,
                mood_labels=['unknown'],
                emotional_intensity=0.0
            ),
            audio_features=AudioFeatures(
                mfccs=np.zeros((13, 1)),
                spectral_centroid=np.zeros((1, 1)),
                spectral_rolloff=np.zeros((1, 1)),
                spectral_contrast=np.zeros((7, 1)),
                zero_crossing_rate=np.zeros((1, 1)),
                tempo=0.0,
                beat_track=np.array([0]),
                onset_strength=np.zeros(1),
                chroma=np.zeros((12, 1)),
                tonnetz=np.zeros((6, 1)),
                rms_energy=np.zeros((1, 1)),
                duration=0.0,
                sample_rate=22050
            ),
            tempo_analysis={},
            key_analysis={},
            viral_potential=0.0,
            platform_suitability={},
            recommendations=[],
            processing_time=processing_time
        )
    
    def _process_request(self, request_data: Any) -> Any:
        """Process music analysis request"""
        if isinstance(request_data, dict):
            audio_path = request_data.get('audio_path')
            start_time = request_data.get('start_time', 0)
            duration = request_data.get('duration')
            
            if audio_path:
                result = self.analyze_music(audio_path, start_time, duration)
                return {
                    'success': True,
                    'analysis': result,
                    'primary_genre': result.genre_classification.primary_genre,
                    'viral_potential': result.viral_potential,
                    'processing_time': result.processing_time
                }
        
        return {'success': False, 'error': 'Invalid request data'}

# Export for system registry
MusicGenreClassificationSystem = MusicGenreClassifier