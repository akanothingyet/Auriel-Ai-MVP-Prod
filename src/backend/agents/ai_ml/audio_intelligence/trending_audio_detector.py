"""
Trending Audio Detector - Audio Intelligence System

Real-time detection and analysis of trending audio patterns across platforms.
Identifies viral audio characteristics, emerging trends, and pattern evolution.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any, Set
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import logging
from collections import defaultdict, deque
import hashlib
import threading
import time
import json

logger = logging.getLogger(__name__)

class TrendStatus(Enum):
    """Trend status levels"""
    EMERGING = "emerging"
    RISING = "rising"
    VIRAL = "viral"
    DECLINING = "declining"
    FADING = "fading"

class TrendCategory(Enum):
    """Categories of audio trends"""
    BEAT_PATTERN = "beat_pattern"
    VOCAL_STYLE = "vocal_style"
    INSTRUMENTAL = "instrumental"
    SOUND_EFFECT = "sound_effect"
    REMIX_STYLE = "remix_style"
    GENRE_FUSION = "genre_fusion"
    TEMPO_SHIFT = "tempo_shift"
    FREQUENCY_SIGNATURE = "frequency_signature"

@dataclass
class AudioFingerprint:
    """Unique audio fingerprint for trend matching"""
    fingerprint_hash: str
    spectral_features: np.ndarray
    rhythmic_features: np.ndarray
    harmonic_features: np.ndarray
    temporal_features: np.ndarray
    confidence_score: float
    extraction_timestamp: datetime

@dataclass
class TrendSignature:
    """Signature of a trending audio pattern"""
    trend_id: str
    category: TrendCategory
    fingerprint: AudioFingerprint
    platform_distribution: Dict[str, float]  # Platform occurrence percentages
    viral_score: float
    growth_rate: float  # Trend growth velocity
    discovery_timestamp: datetime
    last_updated: datetime
    usage_count: int
    geographic_distribution: Dict[str, float]
    demographic_profile: Dict[str, float]
    related_trends: List[str]

@dataclass
class TrendDetectionResult:
    """Result of trend detection analysis"""
    detected_trends: List[TrendSignature]
    trend_matches: Dict[str, float]  # trend_id -> similarity score
    emergence_probability: float
    viral_potential: float
    trend_categories: List[TrendCategory]
    novelty_score: float
    recommendation_strength: float
    processing_time: float

class TrendRecognitionModel(nn.Module):
    """Neural network for trend pattern recognition"""
    
    def __init__(self, input_size: int = 256, hidden_size: int = 512):
        super().__init__()
        
        # Multi-scale feature extraction
        self.spectral_encoder = nn.Sequential(
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU()
        )
        
        self.rhythmic_encoder = nn.Sequential(
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU()
        )
        
        self.harmonic_encoder = nn.Sequential(
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU()
        )
        
        # Fusion and classification
        self.fusion_layer = nn.Sequential(
            nn.Linear(256, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        # Trend prediction heads
        self.trend_classifier = nn.Sequential(
            nn.Linear(hidden_size // 2, 128),
            nn.ReLU(),
            nn.Linear(128, len(TrendCategory)),
            nn.Sigmoid()
        )
        
        self.viral_predictor = nn.Sequential(
            nn.Linear(hidden_size // 2, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        self.novelty_detector = nn.Sequential(
            nn.Linear(hidden_size // 2, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, spectral: torch.Tensor, rhythmic: torch.Tensor, 
                harmonic: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        # Encode different feature types
        spec_encoded = self.spectral_encoder(spectral)
        rhythm_encoded = self.rhythmic_encoder(rhythmic)
        harm_encoded = self.harmonic_encoder(harmonic)
        
        # Fuse features
        fused = torch.cat([spec_encoded, rhythm_encoded, harm_encoded], dim=1)
        fused_features = self.fusion_layer(fused)
        
        # Predictions
        trend_probs = self.trend_classifier(fused_features)
        viral_score = self.viral_predictor(fused_features)
        novelty_score = self.novelty_detector(fused_features)
        
        return trend_probs, viral_score, novelty_score

class TrendingAudioDetector:
    """Real-time trending audio detection system"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = TrendRecognitionModel()
        self.trend_database: Dict[str, TrendSignature] = {}
        self.fingerprint_cache: Dict[str, AudioFingerprint] = {}
        self.trend_history: deque = deque(maxlen=10000)
        
        # Real-time monitoring
        self._monitoring_active = False
        self._monitor_thread = None
        self._trend_queue: deque = deque(maxlen=1000)
        
        # Platform trend tracking
        self.platform_trends = {
            'tiktok': defaultdict(list),
            'youtube': defaultdict(list),
            'instagram': defaultdict(list),
            'spotify': defaultdict(list)
        }
        
        # Trend detection parameters
        self.similarity_threshold = 0.75
        self.viral_threshold = 0.8
        self.emergence_threshold = 0.6
        self.novelty_threshold = 0.7
        
        # Performance metrics
        self.detection_metrics = {
            'trends_detected': 0,
            'false_positives': 0,
            'detection_accuracy': 0.0,
            'processing_speed': 0.0,
            'trend_lifecycle_accuracy': 0.0
        }
        
        if model_path:
            self.load_model(model_path)
    
    def detect_trends(self, audio_data: np.ndarray,
                     sample_rate: int = 22050,
                     platform: str = 'tiktok',
                     metadata: Optional[Dict[str, Any]] = None) -> TrendDetectionResult:
        """
        Detect trending patterns in audio data
        
        Args:
            audio_data: Input audio data
            sample_rate: Sample rate
            platform: Source platform
            metadata: Additional metadata
            
        Returns:
            TrendDetectionResult with detected trends and analysis
        """
        start_time = datetime.now()
        
        try:
            # Extract audio fingerprint
            fingerprint = self._extract_audio_fingerprint(audio_data, sample_rate)
            
            # Match against existing trends
            trend_matches = self._match_against_trends(fingerprint)
            
            # Detect potential new trends
            emergence_probability = self._calculate_emergence_probability(
                fingerprint, trend_matches
            )
            
            # Predict viral potential
            viral_potential = self._predict_viral_potential(
                fingerprint, platform, metadata
            )
            
            # Categorize trends
            trend_categories = self._categorize_trends(fingerprint)
            
            # Calculate novelty score
            novelty_score = self._calculate_novelty_score(fingerprint)
            
            # Get detected trend signatures
            detected_trends = self._get_detected_trends(trend_matches)
            
            # Calculate recommendation strength
            recommendation_strength = self._calculate_recommendation_strength(
                viral_potential, emergence_probability, novelty_score
            )
            
            # Update trend database if significant
            if emergence_probability > self.emergence_threshold:
                self._update_trend_database(fingerprint, platform, metadata)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Record detection
            self._record_detection(fingerprint, trend_matches, processing_time)
            
            return TrendDetectionResult(
                detected_trends=detected_trends,
                trend_matches=trend_matches,
                emergence_probability=emergence_probability,
                viral_potential=viral_potential,
                trend_categories=trend_categories,
                novelty_score=novelty_score,
                recommendation_strength=recommendation_strength,
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Error in trend detection: {e}")
            raise
    
    def _extract_audio_fingerprint(self, audio_data: np.ndarray, 
                                  sample_rate: int) -> AudioFingerprint:
        """Extract unique audio fingerprint for trend matching"""
        try:
            # Spectral features
            stft = librosa.stft(audio_data)
            magnitude = np.abs(stft)
            
            # Mel-frequency cepstral coefficients
            mfccs = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=13)
            mfcc_mean = np.mean(mfccs, axis=1)
            mfcc_var = np.var(mfccs, axis=1)
            
            # Spectral features
            spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate)
            zero_crossing_rate = librosa.feature.zero_crossing_rate(audio_data)
            
            spectral_features = np.concatenate([
                mfcc_mean, mfcc_var,
                [np.mean(spectral_centroid), np.var(spectral_centroid)],
                [np.mean(spectral_rolloff), np.var(spectral_rolloff)],
                [np.mean(spectral_bandwidth), np.var(spectral_bandwidth)],
                [np.mean(zero_crossing_rate), np.var(zero_crossing_rate)]
            ])
            
            # Rhythmic features
            tempo, beats = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            onset_strength = librosa.onset.onset_strength(y=audio_data, sr=sample_rate)
            
            # Beat consistency and patterns
            if len(beats) > 1:
                beat_intervals = np.diff(beats)
                beat_consistency = 1.0 - (np.std(beat_intervals) / np.mean(beat_intervals))
                beat_pattern = self._extract_beat_pattern(beats, len(audio_data))
            else:
                beat_consistency = 0.0
                beat_pattern = np.zeros(16)
            
            rhythmic_features = np.concatenate([
                [tempo, beat_consistency],
                [np.mean(onset_strength), np.var(onset_strength)],
                beat_pattern[:16]  # First 16 elements of beat pattern
            ])
            
            # Harmonic features
            harmonic, percussive = librosa.effects.hpss(audio_data)
            harmonic_ratio = np.sum(harmonic**2) / np.sum(audio_data**2)
            
            # Chroma features (harmonic content)
            chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
            chroma_mean = np.mean(chroma, axis=1)
            chroma_var = np.var(chroma, axis=1)
            
            harmonic_features = np.concatenate([
                [harmonic_ratio],
                chroma_mean,
                chroma_var[:12]  # First 12 chroma variance values
            ])
            
            # Temporal features
            # Energy distribution over time
            hop_length = 512
            frame_energy = np.sum(magnitude**2, axis=0)
            energy_envelope = frame_energy / np.max(frame_energy)
            
            # Temporal patterns
            temporal_moments = [
                np.mean(energy_envelope),
                np.var(energy_envelope),
                self._calculate_energy_skewness(energy_envelope),
                self._calculate_energy_kurtosis(energy_envelope)
            ]
            
            # Dynamic range analysis
            dynamic_range = np.max(np.abs(audio_data)) - np.mean(np.abs(audio_data))
            temporal_features = np.array(temporal_moments + [dynamic_range])
            
            # Create hash for quick lookup
            feature_string = f"{spectral_features.tobytes()}{rhythmic_features.tobytes()}{harmonic_features.tobytes()}"
            fingerprint_hash = hashlib.md5(feature_string).hexdigest()
            
            # Calculate confidence based on feature consistency
            confidence_score = self._calculate_fingerprint_confidence(
                spectral_features, rhythmic_features, harmonic_features, temporal_features
            )
            
            return AudioFingerprint(
                fingerprint_hash=fingerprint_hash,
                spectral_features=spectral_features,
                rhythmic_features=rhythmic_features,
                harmonic_features=harmonic_features,
                temporal_features=temporal_features,
                confidence_score=confidence_score,
                extraction_timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error extracting audio fingerprint: {e}")
            # Return empty fingerprint on error
            return AudioFingerprint(
                fingerprint_hash="error",
                spectral_features=np.zeros(32),
                rhythmic_features=np.zeros(20),
                harmonic_features=np.zeros(25),
                temporal_features=np.zeros(5),
                confidence_score=0.0,
                extraction_timestamp=datetime.now()
            )
    
    def _extract_beat_pattern(self, beats: np.ndarray, audio_length: int) -> np.ndarray:
        """Extract beat pattern signature"""
        try:
            if len(beats) < 4:
                return np.zeros(32)
            
            # Quantize beat positions to pattern grid
            pattern_length = 32
            beat_pattern = np.zeros(pattern_length)
            
            # Normalize beat positions to pattern length
            normalized_beats = (beats / audio_length) * pattern_length
            
            for beat_pos in normalized_beats:
                if 0 <= beat_pos < pattern_length:
                    beat_pattern[int(beat_pos)] = 1.0
            
            return beat_pattern
            
        except Exception as e:
            logger.error(f"Error extracting beat pattern: {e}")
            return np.zeros(32)
    
    def _calculate_energy_skewness(self, energy_envelope: np.ndarray) -> float:
        """Calculate skewness of energy distribution"""
        try:
            mean_energy = np.mean(energy_envelope)
            std_energy = np.std(energy_envelope)
            if std_energy == 0:
                return 0.0
            
            skewness = np.mean(((energy_envelope - mean_energy) / std_energy)**3)
            return float(skewness)
            
        except Exception as e:
            logger.error(f"Error calculating energy skewness: {e}")
            return 0.0
    
    def _calculate_energy_kurtosis(self, energy_envelope: np.ndarray) -> float:
        """Calculate kurtosis of energy distribution"""
        try:
            mean_energy = np.mean(energy_envelope)
            std_energy = np.std(energy_envelope)
            if std_energy == 0:
                return 0.0
            
            kurtosis = np.mean(((energy_envelope - mean_energy) / std_energy)**4) - 3
            return float(kurtosis)
            
        except Exception as e:
            logger.error(f"Error calculating energy kurtosis: {e}")
            return 0.0
    
    def _calculate_fingerprint_confidence(self, spectral: np.ndarray, rhythmic: np.ndarray,
                                        harmonic: np.ndarray, temporal: np.ndarray) -> float:
        """Calculate confidence score for fingerprint quality"""
        try:
            # Check for valid feature ranges
            spectral_valid = np.all(np.isfinite(spectral)) and np.any(spectral != 0)
            rhythmic_valid = np.all(np.isfinite(rhythmic)) and np.any(rhythmic != 0)
            harmonic_valid = np.all(np.isfinite(harmonic)) and np.any(harmonic != 0)
            temporal_valid = np.all(np.isfinite(temporal)) and np.any(temporal != 0)
            
            # Base confidence on feature validity
            validity_score = sum([spectral_valid, rhythmic_valid, harmonic_valid, temporal_valid]) / 4.0
            
            # Penalize extreme values or very low variance
            feature_stability = 1.0
            for features in [spectral, rhythmic, harmonic, temporal]:
                if np.var(features) < 1e-6:  # Very low variance
                    feature_stability *= 0.8
                if np.any(np.abs(features) > 1e6):  # Extreme values
                    feature_stability *= 0.7
            
            confidence = validity_score * feature_stability
            return min(1.0, max(0.0, confidence))
            
        except Exception as e:
            logger.error(f"Error calculating fingerprint confidence: {e}")
            return 0.0
    
    def _match_against_trends(self, fingerprint: AudioFingerprint) -> Dict[str, float]:
        """Match fingerprint against existing trends"""
        matches = {}
        
        try:
            for trend_id, trend in self.trend_database.items():
                similarity = self._calculate_fingerprint_similarity(
                    fingerprint, trend.fingerprint
                )
                
                if similarity > self.similarity_threshold:
                    matches[trend_id] = similarity
            
            # Sort by similarity score
            matches = dict(sorted(matches.items(), key=lambda x: x[1], reverse=True))
            
            return matches
            
        except Exception as e:
            logger.error(f"Error matching against trends: {e}")
            return {}
    
    def _calculate_fingerprint_similarity(self, fp1: AudioFingerprint, 
                                        fp2: AudioFingerprint) -> float:
        """Calculate similarity between two audio fingerprints"""
        try:
            # Cosine similarity for each feature type
            spectral_sim = self._cosine_similarity(fp1.spectral_features, fp2.spectral_features)
            rhythmic_sim = self._cosine_similarity(fp1.rhythmic_features, fp2.rhythmic_features)
            harmonic_sim = self._cosine_similarity(fp1.harmonic_features, fp2.harmonic_features)
            temporal_sim = self._cosine_similarity(fp1.temporal_features, fp2.temporal_features)
            
            # Weighted combination
            weights = [0.3, 0.3, 0.25, 0.15]  # Spectral, rhythmic, harmonic, temporal
            similarities = [spectral_sim, rhythmic_sim, harmonic_sim, temporal_sim]
            
            overall_similarity = sum(w * s for w, s in zip(weights, similarities))
            
            # Boost similarity if confidence scores are high
            confidence_boost = (fp1.confidence_score * fp2.confidence_score) * 0.1
            
            return min(1.0, overall_similarity + confidence_boost)
            
        except Exception as e:
            logger.error(f"Error calculating fingerprint similarity: {e}")
            return 0.0
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            # Handle zero vectors
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = np.dot(vec1, vec2) / (norm1 * norm2)
            return max(0.0, float(similarity))  # Ensure non-negative
            
        except Exception as e:
            logger.error(f"Error calculating cosine similarity: {e}")
            return 0.0
    
    def _calculate_emergence_probability(self, fingerprint: AudioFingerprint,
                                       trend_matches: Dict[str, float]) -> float:
        """Calculate probability of this being an emerging trend"""
        try:
            # Base emergence on uniqueness (low similarity to existing trends)
            max_similarity = max(trend_matches.values()) if trend_matches else 0.0
            uniqueness_score = 1.0 - max_similarity
            
            # Factor in fingerprint confidence
            confidence_factor = fingerprint.confidence_score
            
            # Check for novel patterns using AI model
            novelty_score = self._predict_novelty_with_ai(fingerprint)
            
            # Combine factors
            emergence_probability = (
                uniqueness_score * 0.4 +
                confidence_factor * 0.3 +
                novelty_score * 0.3
            )
            
            return min(1.0, emergence_probability)
            
        except Exception as e:
            logger.error(f"Error calculating emergence probability: {e}")
            return 0.0
    
    def _predict_viral_potential(self, fingerprint: AudioFingerprint,
                               platform: str, metadata: Optional[Dict[str, Any]]) -> float:
        """Predict viral potential using AI model"""
        try:
            # Prepare features for AI model
            spectral_tensor = torch.tensor(fingerprint.spectral_features, dtype=torch.float32).unsqueeze(0)
            rhythmic_tensor = torch.tensor(fingerprint.rhythmic_features, dtype=torch.float32).unsqueeze(0)
            harmonic_tensor = torch.tensor(fingerprint.harmonic_features, dtype=torch.float32).unsqueeze(0)
            
            # Pad tensors to expected sizes
            spectral_tensor = self._pad_tensor(spectral_tensor, 128)
            rhythmic_tensor = self._pad_tensor(rhythmic_tensor, 64)
            harmonic_tensor = self._pad_tensor(harmonic_tensor, 64)
            
            with torch.no_grad():
                _, viral_score, _ = self.model(spectral_tensor, rhythmic_tensor, harmonic_tensor)
                
                base_viral_potential = float(viral_score[0])
                
                # Platform-specific adjustments
                platform_factors = {
                    'tiktok': 1.2,     # Higher viral potential on TikTok
                    'youtube': 0.9,    # Lower viral potential on YouTube
                    'instagram': 1.1,  # Moderate boost on Instagram
                    'spotify': 0.8     # Lower viral potential on Spotify
                }
                
                platform_factor = platform_factors.get(platform, 1.0)
                adjusted_viral_potential = base_viral_potential * platform_factor
                
                return min(1.0, adjusted_viral_potential)
                
        except Exception as e:
            logger.error(f"Error predicting viral potential: {e}")
            return 0.5
    
    def _categorize_trends(self, fingerprint: AudioFingerprint) -> List[TrendCategory]:
        """Categorize the type of trends detected"""
        try:
            categories = []
            
            # Use AI model to predict trend categories
            spectral_tensor = torch.tensor(fingerprint.spectral_features, dtype=torch.float32).unsqueeze(0)
            rhythmic_tensor = torch.tensor(fingerprint.rhythmic_features, dtype=torch.float32).unsqueeze(0)
            harmonic_tensor = torch.tensor(fingerprint.harmonic_features, dtype=torch.float32).unsqueeze(0)
            
            # Pad tensors
            spectral_tensor = self._pad_tensor(spectral_tensor, 128)
            rhythmic_tensor = self._pad_tensor(rhythmic_tensor, 64)
            harmonic_tensor = self._pad_tensor(harmonic_tensor, 64)
            
            with torch.no_grad():
                trend_probs, _, _ = self.model(spectral_tensor, rhythmic_tensor, harmonic_tensor)
                
                # Get categories with probability > 0.5
                category_list = list(TrendCategory)
                for i, prob in enumerate(trend_probs[0]):
                    if prob > 0.5 and i < len(category_list):
                        categories.append(category_list[i])
                
                # If no categories detected, use feature-based heuristics
                if not categories:
                    categories = self._heuristic_categorization(fingerprint)
                
                return categories
                
        except Exception as e:
            logger.error(f"Error categorizing trends: {e}")
            return [TrendCategory.INSTRUMENTAL]  # Default category
    
    def _heuristic_categorization(self, fingerprint: AudioFingerprint) -> List[TrendCategory]:
        """Heuristic-based trend categorization"""
        categories = []
        
        try:
            # Analyze rhythmic features
            if fingerprint.rhythmic_features[0] > 140:  # High tempo
                categories.append(TrendCategory.TEMPO_SHIFT)
            
            # Analyze harmonic content
            if fingerprint.harmonic_features[0] > 0.7:  # High harmonic ratio
                categories.append(TrendCategory.VOCAL_STYLE)
            else:
                categories.append(TrendCategory.INSTRUMENTAL)
            
            # Analyze spectral features for unique patterns
            if np.var(fingerprint.spectral_features) > 10:  # High spectral variance
                categories.append(TrendCategory.FREQUENCY_SIGNATURE)
            
            # Default category if none detected
            if not categories:
                categories.append(TrendCategory.BEAT_PATTERN)
            
            return categories
            
        except Exception as e:
            logger.error(f"Error in heuristic categorization: {e}")
            return [TrendCategory.INSTRUMENTAL]
    
    def _calculate_novelty_score(self, fingerprint: AudioFingerprint) -> float:
        """Calculate how novel/unique this audio pattern is"""
        try:
            # Use AI model novelty detector
            spectral_tensor = torch.tensor(fingerprint.spectral_features, dtype=torch.float32).unsqueeze(0)
            rhythmic_tensor = torch.tensor(fingerprint.rhythmic_features, dtype=torch.float32).unsqueeze(0)
            harmonic_tensor = torch.tensor(fingerprint.harmonic_features, dtype=torch.float32).unsqueeze(0)
            
            # Pad tensors
            spectral_tensor = self._pad_tensor(spectral_tensor, 128)
            rhythmic_tensor = self._pad_tensor(rhythmic_tensor, 64)
            harmonic_tensor = self._pad_tensor(harmonic_tensor, 64)
            
            with torch.no_grad():
                _, _, novelty_score = self.model(spectral_tensor, rhythmic_tensor, harmonic_tensor)
                return float(novelty_score[0])
                
        except Exception as e:
            logger.error(f"Error calculating novelty score: {e}")
            return 0.5
    
    def _predict_novelty_with_ai(self, fingerprint: AudioFingerprint) -> float:
        """Predict novelty using AI model"""
        return self._calculate_novelty_score(fingerprint)
    
    def _pad_tensor(self, tensor: torch.Tensor, target_size: int) -> torch.Tensor:
        """Pad tensor to target size"""
        current_size = tensor.shape[1]
        if current_size > target_size:
            return tensor[:, :target_size]
        elif current_size < target_size:
            padding = torch.zeros(tensor.shape[0], target_size - current_size)
            return torch.cat([tensor, padding], dim=1)
        else:
            return tensor
    
    def _get_detected_trends(self, trend_matches: Dict[str, float]) -> List[TrendSignature]:
        """Get trend signatures for detected trends"""
        detected_trends = []
        
        for trend_id, similarity in trend_matches.items():
            if trend_id in self.trend_database:
                trend = self.trend_database[trend_id]
                # Update trend metrics
                trend.usage_count += 1
                trend.last_updated = datetime.now()
                detected_trends.append(trend)
        
        return detected_trends
    
    def _calculate_recommendation_strength(self, viral_potential: float,
                                         emergence_probability: float,
                                         novelty_score: float) -> float:
        """Calculate overall recommendation strength"""
        # Weighted combination of factors
        weights = [0.4, 0.35, 0.25]  # Viral, emergence, novelty
        scores = [viral_potential, emergence_probability, novelty_score]
        
        recommendation_strength = sum(w * s for w, s in zip(weights, scores))
        return min(1.0, recommendation_strength)
    
    def _update_trend_database(self, fingerprint: AudioFingerprint,
                             platform: str, metadata: Optional[Dict[str, Any]]):
        """Update trend database with new trend"""
        try:
            # Create new trend signature
            trend_id = f"trend_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{fingerprint.fingerprint_hash[:8]}"
            
            # Determine trend category
            categories = self._categorize_trends(fingerprint)
            primary_category = categories[0] if categories else TrendCategory.INSTRUMENTAL
            
            # Calculate initial viral score
            viral_score = self._predict_viral_potential(fingerprint, platform, metadata)
            
            trend_signature = TrendSignature(
                trend_id=trend_id,
                category=primary_category,
                fingerprint=fingerprint,
                platform_distribution={platform: 1.0},
                viral_score=viral_score,
                growth_rate=0.0,  # Will be calculated over time
                discovery_timestamp=datetime.now(),
                last_updated=datetime.now(),
                usage_count=1,
                geographic_distribution={'unknown': 1.0},
                demographic_profile={'unknown': 1.0},
                related_trends=[]
            )
            
            self.trend_database[trend_id] = trend_signature
            self.platform_trends[platform][primary_category.value].append(trend_id)
            
            logger.info(f"New trend detected: {trend_id} on {platform}")
            
        except Exception as e:
            logger.error(f"Error updating trend database: {e}")
    
    def _record_detection(self, fingerprint: AudioFingerprint,
                         trend_matches: Dict[str, float], processing_time: float):
        """Record detection for performance tracking"""
        detection_record = {
            'timestamp': datetime.now(),
            'fingerprint_hash': fingerprint.fingerprint_hash,
            'confidence': fingerprint.confidence_score,
            'matches_found': len(trend_matches),
            'processing_time': processing_time,
            'trend_matches': trend_matches
        }
        
        self.trend_history.append(detection_record)
        self._update_detection_metrics()
    
    def _update_detection_metrics(self):
        """Update detection performance metrics"""
        if not self.trend_history:
            return
        
        recent_detections = list(self.trend_history)[-100:]  # Last 100 detections
        
        # Calculate metrics
        total_processing_time = sum(d['processing_time'] for d in recent_detections)
        avg_processing_time = total_processing_time / len(recent_detections)
        
        trends_detected = sum(1 for d in recent_detections if d['matches_found'] > 0)
        detection_rate = trends_detected / len(recent_detections)
        
        self.detection_metrics.update({
            'trends_detected': trends_detected,
            'processing_speed': 1.0 / avg_processing_time if avg_processing_time > 0 else 0,
            'detection_accuracy': detection_rate
        })
    
    def get_trending_summary(self, platform: str = None, 
                           time_window: timedelta = timedelta(hours=24)) -> Dict[str, Any]:
        """Get summary of current trending patterns"""
        cutoff_time = datetime.now() - time_window
        
        # Filter trends by time window
        recent_trends = {
            trend_id: trend for trend_id, trend in self.trend_database.items()
            if trend.last_updated > cutoff_time
        }
        
        # Platform filtering
        if platform:
            recent_trends = {
                trend_id: trend for trend_id, trend in recent_trends.items()
                if platform in trend.platform_distribution
            }
        
        # Sort by viral score and activity
        sorted_trends = sorted(
            recent_trends.values(),
            key=lambda t: (t.viral_score * t.usage_count, t.last_updated),
            reverse=True
        )
        
        # Category distribution
        category_counts = defaultdict(int)
        for trend in recent_trends.values():
            category_counts[trend.category.value] += 1
        
        return {
            'total_trends': len(recent_trends),
            'top_trends': [
                {
                    'trend_id': trend.trend_id,
                    'category': trend.category.value,
                    'viral_score': trend.viral_score,
                    'usage_count': trend.usage_count,
                    'platforms': list(trend.platform_distribution.keys()),
                    'growth_rate': trend.growth_rate,
                    'age_hours': (datetime.now() - trend.discovery_timestamp).total_seconds() / 3600
                } for trend in sorted_trends[:10]
            ],
            'category_distribution': dict(category_counts),
            'platform_distribution': self._get_platform_distribution(recent_trends),
            'detection_metrics': self.detection_metrics.copy()
        }
    
    def _get_platform_distribution(self, trends: Dict[str, TrendSignature]) -> Dict[str, int]:
        """Get distribution of trends across platforms"""
        platform_counts = defaultdict(int)
        
        for trend in trends.values():
            for platform in trend.platform_distribution.keys():
                platform_counts[platform] += 1
        
        return dict(platform_counts)
    
    def get_trend_recommendations(self, target_platform: str,
                                content_type: str = 'music') -> List[Dict[str, Any]]:
        """Get trend recommendations for content creation"""
        try:
            # Get relevant trends for platform
            platform_trends = [
                trend for trend in self.trend_database.values()
                if target_platform in trend.platform_distribution
                and trend.viral_score > self.viral_threshold
            ]
            
            # Sort by recommendation strength
            scored_trends = []
            for trend in platform_trends:
                # Calculate recommendation score
                recency_score = self._calculate_recency_score(trend)
                growth_score = min(1.0, trend.growth_rate)
                viral_score = trend.viral_score
                
                recommendation_score = (
                    viral_score * 0.4 +
                    recency_score * 0.3 +
                    growth_score * 0.3
                )
                
                scored_trends.append({
                    'trend_id': trend.trend_id,
                    'category': trend.category.value,
                    'recommendation_score': recommendation_score,
                    'viral_score': viral_score,
                    'growth_rate': trend.growth_rate,
                    'usage_count': trend.usage_count,
                    'platforms': list(trend.platform_distribution.keys()),
                    'description': self._generate_trend_description(trend),
                    'implementation_tips': self._generate_implementation_tips(trend, target_platform)
                })
            
            # Sort by recommendation score
            scored_trends.sort(key=lambda x: x['recommendation_score'], reverse=True)
            
            return scored_trends[:5]  # Top 5 recommendations
            
        except Exception as e:
            logger.error(f"Error getting trend recommendations: {e}")
            return []
    
    def _calculate_recency_score(self, trend: TrendSignature) -> float:
        """Calculate recency score (more recent = higher score)"""
        age_hours = (datetime.now() - trend.discovery_timestamp).total_seconds() / 3600
        # Trends are most valuable in first 24 hours, decay after that
        if age_hours <= 24:
            return 1.0
        elif age_hours <= 168:  # 1 week
            return 1.0 - (age_hours - 24) / 144  # Linear decay
        else:
            return 0.1  # Minimum score for old trends
    
    def _generate_trend_description(self, trend: TrendSignature) -> str:
        """Generate human-readable trend description"""
        category_descriptions = {
            TrendCategory.BEAT_PATTERN: "Rhythmic beat pattern",
            TrendCategory.VOCAL_STYLE: "Vocal performance style",
            TrendCategory.INSTRUMENTAL: "Instrumental arrangement",
            TrendCategory.SOUND_EFFECT: "Sound effect usage",
            TrendCategory.REMIX_STYLE: "Remix technique",
            TrendCategory.GENRE_FUSION: "Genre blending approach",
            TrendCategory.TEMPO_SHIFT: "Tempo variation pattern",
            TrendCategory.FREQUENCY_SIGNATURE: "Unique frequency characteristics"
        }
        
        base_description = category_descriptions.get(trend.category, "Audio pattern")
        viral_level = "highly viral" if trend.viral_score > 0.8 else "trending"
        
        return f"{base_description} with {viral_level} potential"
    
    def _generate_implementation_tips(self, trend: TrendSignature, platform: str) -> List[str]:
        """Generate implementation tips for using the trend"""
        tips = []
        
        # Platform-specific tips
        platform_tips = {
            'tiktok': [
                "Use in first 3 seconds for maximum impact",
                "Pair with popular hashtags",
                "Create variations for multiple posts"
            ],
            'youtube': [
                "Integrate into intro/outro sequences",
                "Use as background for talking segments",
                "Create full-length versions"
            ],
            'instagram': [
                "Perfect for Reels and Stories",
                "Sync with visual transitions",
                "Use trending audio tags"
            ]
        }
        
        tips.extend(platform_tips.get(platform, ["Adapt to your content style"]))
        
        # Category-specific tips
        if trend.category == TrendCategory.BEAT_PATTERN:
            tips.append("Emphasize the rhythm in your video editing")
        elif trend.category == TrendCategory.VOCAL_STYLE:
            tips.append("Consider lip-syncing or vocal performance")
        elif trend.category == TrendCategory.TEMPO_SHIFT:
            tips.append("Use tempo changes for dramatic effect")
        
        return tips
    
    def save_model(self, model_path: str) -> None:
        """Save the trend recognition model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Trending audio detector model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the trend recognition model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Trending audio detector model loaded from {model_path}")
    
    def export_trend_database(self, export_path: str) -> None:
        """Export trend database to JSON file"""
        try:
            exportable_data = {}
            for trend_id, trend in self.trend_database.items():
                exportable_data[trend_id] = {
                    'trend_id': trend.trend_id,
                    'category': trend.category.value,
                    'platform_distribution': trend.platform_distribution,
                    'viral_score': trend.viral_score,
                    'growth_rate': trend.growth_rate,
                    'discovery_timestamp': trend.discovery_timestamp.isoformat(),
                    'last_updated': trend.last_updated.isoformat(),
                    'usage_count': trend.usage_count,
                    'geographic_distribution': trend.geographic_distribution,
                    'demographic_profile': trend.demographic_profile,
                    'related_trends': trend.related_trends
                }
            
            with open(export_path, 'w') as f:
                json.dump(exportable_data, f, indent=2)
            
            logger.info(f"Trend database exported to {export_path}")
            
        except Exception as e:
            logger.error(f"Error exporting trend database: {e}")
    
    def import_trend_database(self, import_path: str) -> None:
        """Import trend database from JSON file"""
        try:
            with open(import_path, 'r') as f:
                imported_data = json.load(f)
            
            for trend_id, trend_data in imported_data.items():
                # Note: This is a simplified import that doesn't restore full fingerprints
                # In a full implementation, fingerprints would need to be stored and restored
                logger.warning(f"Imported trend {trend_id} without full fingerprint data")
            
            logger.info(f"Trend database imported from {import_path}")
            
        except Exception as e:
            logger.error(f"Error importing trend database: {e}")