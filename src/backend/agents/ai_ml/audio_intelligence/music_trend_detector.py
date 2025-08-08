"""
Music Trend Detector - Audio Intelligence System

Detects trending music patterns and viral audio clips using machine learning.
Analyzes audio features to identify patterns that lead to higher engagement.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

@dataclass
class MusicTrendPattern:
    """Represents a detected music trend pattern"""
    trend_id: str
    pattern_type: str  # 'beat', 'melody', 'harmony', 'rhythm', 'energy'
    confidence: float
    virality_score: float
    platform_preferences: Dict[str, float]
    temporal_features: Dict[str, Any]
    spectral_features: Dict[str, Any]
    detected_at: datetime
    success_examples: List[str]
    trend_lifecycle: str  # 'emerging', 'peak', 'declining', 'stable'

@dataclass
class AudioFeatures:
    """Audio features for trend analysis"""
    tempo: float
    energy: float
    valence: float
    spectral_centroid: float
    spectral_rolloff: float
    mfcc: np.ndarray
    chroma: np.ndarray
    spectral_contrast: np.ndarray
    zero_crossing_rate: float
    onset_strength: np.ndarray

class TrendDetectionModel(nn.Module):
    """Neural network for detecting music trends"""
    
    def __init__(self, input_size: int = 128, hidden_size: int = 256):
        super().__init__()
        self.feature_extractor = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.3)
        )
        
        self.trend_classifier = nn.Sequential(
            nn.Linear(hidden_size // 2, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        self.virality_scorer = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        features = self.feature_extractor(x)
        trend_score = self.trend_classifier(features)
        virality_score = self.virality_scorer(features)
        return trend_score, virality_score

class MusicTrendDetector:
    """Detects trending music patterns for viral content creation"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = TrendDetectionModel()
        self.trend_patterns: Dict[str, MusicTrendPattern] = {}
        self.platform_weights = {
            'tiktok': {'tempo': 0.3, 'energy': 0.4, 'rhythm': 0.3},
            'youtube': {'tempo': 0.2, 'energy': 0.3, 'melody': 0.5},
            'instagram': {'tempo': 0.25, 'energy': 0.35, 'harmony': 0.4}
        }
        
        if model_path:
            self.load_model(model_path)
    
    def extract_audio_features(self, audio_data: np.ndarray, sample_rate: int = 22050) -> AudioFeatures:
        """Extract comprehensive audio features for trend analysis"""
        try:
            # Tempo and beat tracking
            tempo, _ = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            
            # Energy and spectral features
            spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)[0]
            
            # MFCC features
            mfcc = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=13)
            
            # Chroma features
            chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
            
            # Spectral contrast
            spectral_contrast = librosa.feature.spectral_contrast(y=audio_data, sr=sample_rate)
            
            # Zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(audio_data)[0]
            
            # Onset strength
            onset_strength = librosa.onset.onset_strength(y=audio_data, sr=sample_rate)
            
            # Derived features
            energy = np.mean(librosa.feature.rms(y=audio_data)[0])
            valence = np.mean(spectral_centroid) / np.max(spectral_centroid)
            
            return AudioFeatures(
                tempo=float(tempo),
                energy=float(energy),
                valence=float(valence),
                spectral_centroid=float(np.mean(spectral_centroid)),
                spectral_rolloff=float(np.mean(spectral_rolloff)),
                mfcc=mfcc,
                chroma=chroma,
                spectral_contrast=spectral_contrast,
                zero_crossing_rate=float(np.mean(zcr)),
                onset_strength=onset_strength
            )
            
        except Exception as e:
            logger.error(f"Error extracting audio features: {e}")
            raise
    
    def detect_trend_patterns(self, audio_features: AudioFeatures, 
                            platform: str = 'tiktok') -> List[MusicTrendPattern]:
        """Detect trending patterns in audio features"""
        patterns = []
        
        try:
            # Prepare feature vector for ML model
            feature_vector = self._prepare_feature_vector(audio_features)
            
            with torch.no_grad():
                trend_score, virality_score = self.model(feature_vector)
                
                # Beat pattern analysis
                beat_pattern = self._analyze_beat_pattern(audio_features, platform)
                if beat_pattern:
                    patterns.append(beat_pattern)
                
                # Melody pattern analysis
                melody_pattern = self._analyze_melody_pattern(audio_features, platform)
                if melody_pattern:
                    patterns.append(melody_pattern)
                
                # Energy pattern analysis
                energy_pattern = self._analyze_energy_pattern(audio_features, platform)
                if energy_pattern:
                    patterns.append(energy_pattern)
                
                # Rhythm pattern analysis
                rhythm_pattern = self._analyze_rhythm_pattern(audio_features, platform)
                if rhythm_pattern:
                    patterns.append(rhythm_pattern)
            
            return patterns
            
        except Exception as e:
            logger.error(f"Error detecting trend patterns: {e}")
            return []
    
    def _prepare_feature_vector(self, audio_features: AudioFeatures) -> torch.Tensor:
        """Prepare feature vector for ML model"""
        # Combine all features into a single vector
        features = [
            audio_features.tempo / 200.0,  # Normalize tempo
            audio_features.energy,
            audio_features.valence,
            audio_features.spectral_centroid / 8000.0,  # Normalize frequency
            audio_features.spectral_rolloff / 8000.0,
            audio_features.zero_crossing_rate
        ]
        
        # Add MFCC features (take mean across time)
        mfcc_means = np.mean(audio_features.mfcc, axis=1)
        features.extend(mfcc_means.tolist())
        
        # Add chroma features (take mean across time)
        chroma_means = np.mean(audio_features.chroma, axis=1)
        features.extend(chroma_means.tolist())
        
        # Add spectral contrast features (take mean across time)
        contrast_means = np.mean(audio_features.spectral_contrast, axis=1)
        features.extend(contrast_means.tolist())
        
        # Pad or truncate to expected input size
        target_size = 128
        if len(features) > target_size:
            features = features[:target_size]
        elif len(features) < target_size:
            features.extend([0.0] * (target_size - len(features)))
        
        return torch.tensor(features, dtype=torch.float32).unsqueeze(0)
    
    def _analyze_beat_pattern(self, audio_features: AudioFeatures, 
                            platform: str) -> Optional[MusicTrendPattern]:
        """Analyze beat patterns for trends"""
        tempo = audio_features.tempo
        
        # Platform-specific tempo preferences
        platform_tempo_ranges = {
            'tiktok': (120, 140),
            'youtube': (80, 120),
            'instagram': (100, 130)
        }
        
        optimal_range = platform_tempo_ranges.get(platform, (100, 130))
        
        if optimal_range[0] <= tempo <= optimal_range[1]:
            confidence = 0.8
            virality_score = 0.7
            
            return MusicTrendPattern(
                trend_id=f"beat_{platform}_{int(tempo)}",
                pattern_type='beat',
                confidence=confidence,
                virality_score=virality_score,
                platform_preferences={platform: 0.9},
                temporal_features={'tempo': tempo},
                spectral_features={},
                detected_at=datetime.now(),
                success_examples=[],
                trend_lifecycle='peak'
            )
        
        return None
    
    def _analyze_melody_pattern(self, audio_features: AudioFeatures, 
                              platform: str) -> Optional[MusicTrendPattern]:
        """Analyze melody patterns for trends"""
        # Analyze chroma features for melody patterns
        chroma_variation = np.std(audio_features.chroma)
        chroma_mean = np.mean(audio_features.chroma)
        
        # High variation indicates interesting melody
        if chroma_variation > 0.1 and chroma_mean > 0.2:
            confidence = min(0.9, chroma_variation * 5)
            virality_score = min(0.8, chroma_mean * 3)
            
            return MusicTrendPattern(
                trend_id=f"melody_{platform}_{int(chroma_variation*1000)}",
                pattern_type='melody',
                confidence=confidence,
                virality_score=virality_score,
                platform_preferences={platform: 0.8},
                temporal_features={},
                spectral_features={'chroma_variation': chroma_variation},
                detected_at=datetime.now(),
                success_examples=[],
                trend_lifecycle='emerging'
            )
        
        return None
    
    def _analyze_energy_pattern(self, audio_features: AudioFeatures, 
                              platform: str) -> Optional[MusicTrendPattern]:
        """Analyze energy patterns for trends"""
        energy = audio_features.energy
        
        # Platform-specific energy preferences
        platform_energy_ranges = {
            'tiktok': (0.3, 0.8),
            'youtube': (0.2, 0.6),
            'instagram': (0.25, 0.7)
        }
        
        optimal_range = platform_energy_ranges.get(platform, (0.2, 0.7))
        
        if optimal_range[0] <= energy <= optimal_range[1]:
            confidence = 0.75
            virality_score = 0.65
            
            return MusicTrendPattern(
                trend_id=f"energy_{platform}_{int(energy*1000)}",
                pattern_type='energy',
                confidence=confidence,
                virality_score=virality_score,
                platform_preferences={platform: 0.85},
                temporal_features={'energy': energy},
                spectral_features={},
                detected_at=datetime.now(),
                success_examples=[],
                trend_lifecycle='stable'
            )
        
        return None
    
    def _analyze_rhythm_pattern(self, audio_features: AudioFeatures, 
                              platform: str) -> Optional[MusicTrendPattern]:
        """Analyze rhythm patterns for trends"""
        # Analyze onset strength for rhythm patterns
        onset_variation = np.std(audio_features.onset_strength)
        onset_mean = np.mean(audio_features.onset_strength)
        
        # Strong rhythmic patterns have high onset variation
        if onset_variation > 0.1:
            confidence = min(0.85, onset_variation * 4)
            virality_score = min(0.75, onset_mean * 2)
            
            return MusicTrendPattern(
                trend_id=f"rhythm_{platform}_{int(onset_variation*1000)}",
                pattern_type='rhythm',
                confidence=confidence,
                virality_score=virality_score,
                platform_preferences={platform: 0.8},
                temporal_features={'onset_variation': onset_variation},
                spectral_features={},
                detected_at=datetime.now(),
                success_examples=[],
                trend_lifecycle='peak'
            )
        
        return None
    
    def update_trend_patterns(self, pattern: MusicTrendPattern, 
                            performance_data: Dict[str, Any]) -> None:
        """Update trend patterns based on performance feedback"""
        pattern_id = pattern.trend_id
        
        if pattern_id in self.trend_patterns:
            # Update existing pattern
            existing = self.trend_patterns[pattern_id]
            
            # Update virality score based on performance
            engagement_score = performance_data.get('engagement_rate', 0)
            new_virality = (existing.virality_score * 0.7 + engagement_score * 0.3)
            existing.virality_score = new_virality
            
            # Update platform preferences
            platform = performance_data.get('platform', 'tiktok')
            if platform in existing.platform_preferences:
                current_pref = existing.platform_preferences[platform]
                new_pref = (current_pref * 0.8 + engagement_score * 0.2)
                existing.platform_preferences[platform] = new_pref
        else:
            # Add new pattern
            self.trend_patterns[pattern_id] = pattern
    
    def get_trending_patterns(self, platform: str = 'tiktok', 
                            limit: int = 10) -> List[MusicTrendPattern]:
        """Get current trending patterns for a platform"""
        patterns = list(self.trend_patterns.values())
        
        # Filter by platform preference
        platform_patterns = [
            p for p in patterns 
            if platform in p.platform_preferences and p.platform_preferences[platform] > 0.5
        ]
        
        # Sort by virality score and recency
        platform_patterns.sort(
            key=lambda p: (p.virality_score, p.detected_at), 
            reverse=True
        )
        
        return platform_patterns[:limit]
    
    def predict_trend_success(self, audio_features: AudioFeatures, 
                            platform: str = 'tiktok') -> Dict[str, Any]:
        """Predict the success potential of audio based on current trends"""
        patterns = self.detect_trend_patterns(audio_features, platform)
        
        if not patterns:
            return {
                'success_score': 0.3,
                'confidence': 0.2,
                'recommendations': ['Consider adjusting tempo or energy levels'],
                'trend_alignment': 'low'
            }
        
        # Calculate overall success score
        success_scores = [p.virality_score * p.confidence for p in patterns]
        overall_score = np.mean(success_scores) if success_scores else 0.3
        
        # Determine trend alignment
        if overall_score > 0.7:
            alignment = 'high'
        elif overall_score > 0.5:
            alignment = 'medium'
        else:
            alignment = 'low'
        
        # Generate recommendations
        recommendations = []
        for pattern in patterns:
            if pattern.confidence > 0.7:
                recommendations.append(f"Strong {pattern.pattern_type} pattern detected")
            elif pattern.confidence > 0.5:
                recommendations.append(f"Moderate {pattern.pattern_type} pattern - consider enhancement")
        
        return {
            'success_score': overall_score,
            'confidence': np.mean([p.confidence for p in patterns]),
            'recommendations': recommendations,
            'trend_alignment': alignment,
            'detected_patterns': [p.pattern_type for p in patterns]
        }
    
    def save_model(self, model_path: str) -> None:
        """Save the trend detection model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the trend detection model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Model loaded from {model_path}")