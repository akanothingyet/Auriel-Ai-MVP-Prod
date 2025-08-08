"""
Original Audio Scorer - Audio Intelligence System

Evaluates and scores original audio content for quality, originality, viral potential,
and commercial viability. Provides comprehensive assessment and improvement recommendations.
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
from collections import defaultdict, Counter
import json
import hashlib
import math
from scipy import stats

logger = logging.getLogger(__name__)

class ScoreCategory(Enum):
    """Categories for audio scoring"""
    TECHNICAL_QUALITY = "technical_quality"
    ORIGINALITY = "originality"
    VIRAL_POTENTIAL = "viral_potential"
    COMMERCIAL_VIABILITY = "commercial_viability"
    ENGAGEMENT_FACTOR = "engagement_factor"
    PRODUCTION_VALUE = "production_value"
    PLATFORM_READINESS = "platform_readiness"

class QualityLevel(Enum):
    """Quality assessment levels"""
    POOR = "poor"
    BELOW_AVERAGE = "below_average"
    AVERAGE = "average"
    GOOD = "good"
    EXCELLENT = "excellent"
    PROFESSIONAL = "professional"

@dataclass
class TechnicalQualityMetrics:
    """Technical quality assessment metrics"""
    signal_to_noise_ratio: float
    dynamic_range: float
    frequency_balance: float
    stereo_imaging: float
    phase_coherence: float
    distortion_level: float
    loudness_consistency: float
    overall_score: float

@dataclass
class OriginalityMetrics:
    """Originality assessment metrics"""
    uniqueness_score: float
    genre_innovation: float
    pattern_novelty: float
    harmonic_creativity: float
    rhythmic_originality: float
    arrangement_innovation: float
    overall_score: float

@dataclass
class ViralPotentialMetrics:
    """Viral potential assessment metrics"""
    hook_strength: float
    memorability: float
    shareability: float
    platform_compatibility: float
    trend_alignment: float
    emotional_impact: float
    overall_score: float

@dataclass
class CommercialViabilityMetrics:
    """Commercial viability assessment metrics"""
    market_appeal: float
    genre_demand: float
    production_standard: float
    radio_friendliness: float
    playlist_suitability: float
    monetization_potential: float
    overall_score: float

@dataclass
class ScoreBreakdown:
    """Detailed score breakdown"""
    technical_quality: TechnicalQualityMetrics
    originality: OriginalityMetrics
    viral_potential: ViralPotentialMetrics
    commercial_viability: CommercialViabilityMetrics
    overall_score: float
    quality_level: QualityLevel
    strengths: List[str]
    weaknesses: List[str]
    improvement_recommendations: List[str]

@dataclass
class AudioScoringResult:
    """Complete audio scoring result"""
    audio_hash: str
    score_breakdown: ScoreBreakdown
    platform_scores: Dict[str, float]
    genre_fit_scores: Dict[str, float]
    comparative_analysis: Dict[str, float]  # vs similar content
    predicted_performance: Dict[str, float]
    confidence_level: float
    analysis_timestamp: datetime
    processing_time: float

class AudioQualityAssessmentModel(nn.Module):
    """Neural network for comprehensive audio quality assessment"""
    
    def __init__(self, input_size: int = 512, hidden_size: int = 256):
        super().__init__()
        
        # Feature encoders for different aspects
        self.technical_encoder = nn.Sequential(
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.creative_encoder = nn.Sequential(
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.commercial_encoder = nn.Sequential(
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        # Fusion layer
        self.fusion_layer = nn.Sequential(
            nn.Linear(384, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        # Scoring heads
        self.technical_quality_head = nn.Sequential(
            nn.Linear(hidden_size // 2, 64),
            nn.ReLU(),
            nn.Linear(64, 8),  # 8 technical metrics
            nn.Sigmoid()
        )
        
        self.originality_head = nn.Sequential(
            nn.Linear(hidden_size // 2, 64),
            nn.ReLU(),
            nn.Linear(64, 7),  # 7 originality metrics
            nn.Sigmoid()
        )
        
        self.viral_potential_head = nn.Sequential(
            nn.Linear(hidden_size // 2, 64),
            nn.ReLU(),
            nn.Linear(64, 7),  # 7 viral metrics
            nn.Sigmoid()
        )
        
        self.commercial_head = nn.Sequential(
            nn.Linear(hidden_size // 2, 64),
            nn.ReLU(),
            nn.Linear(64, 7),  # 7 commercial metrics
            nn.Sigmoid()
        )
        
        self.overall_score_head = nn.Sequential(
            nn.Linear(hidden_size // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, technical_features: torch.Tensor, 
                creative_features: torch.Tensor,
                commercial_features: torch.Tensor) -> Tuple[torch.Tensor, ...]:
        # Encode different feature types
        tech_encoded = self.technical_encoder(technical_features)
        creative_encoded = self.creative_encoder(creative_features)
        commercial_encoded = self.commercial_encoder(commercial_features)
        
        # Fuse features
        fused = torch.cat([tech_encoded, creative_encoded, commercial_encoded], dim=1)
        fused_features = self.fusion_layer(fused)
        
        # Generate scores
        technical_scores = self.technical_quality_head(fused_features)
        originality_scores = self.originality_head(fused_features)
        viral_scores = self.viral_potential_head(fused_features)
        commercial_scores = self.commercial_head(fused_features)
        overall_score = self.overall_score_head(fused_features)
        
        return technical_scores, originality_scores, viral_scores, commercial_scores, overall_score

class OriginalAudioScorer:
    """Comprehensive original audio scoring and evaluation system"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = AudioQualityAssessmentModel()
        self.scoring_history: List[Dict[str, Any]] = []
        self.genre_benchmarks: Dict[str, Dict[str, float]] = {}
        self.platform_standards: Dict[str, Dict[str, float]] = {}
        
        # Reference standards for comparison
        self.quality_standards = self._initialize_quality_standards()
        self.genre_characteristics = self._initialize_genre_characteristics()
        self.platform_requirements = self._initialize_platform_requirements()
        
        # Performance tracking
        self.performance_metrics = {
            'total_scores_generated': 0,
            'accuracy_rate': 0.0,
            'processing_speed': 0.0,
            'user_satisfaction': 0.0,
            'prediction_confidence': 0.0
        }
        
        # Initialize benchmarks
        self._initialize_benchmarks()
        
        if model_path:
            self.load_model(model_path)
    
    def _initialize_quality_standards(self) -> Dict[str, Dict[str, float]]:
        """Initialize quality standards for different levels"""
        return {
            'professional': {
                'snr_threshold': 80.0,
                'dynamic_range_min': 15.0,
                'frequency_balance_tolerance': 0.1,
                'distortion_max': 0.01,
                'stereo_imaging_min': 0.8
            },
            'good': {
                'snr_threshold': 60.0,
                'dynamic_range_min': 10.0,
                'frequency_balance_tolerance': 0.2,
                'distortion_max': 0.03,
                'stereo_imaging_min': 0.6
            },
            'average': {
                'snr_threshold': 40.0,
                'dynamic_range_min': 6.0,
                'frequency_balance_tolerance': 0.3,
                'distortion_max': 0.05,
                'stereo_imaging_min': 0.4
            }
        }
    
    def _initialize_genre_characteristics(self) -> Dict[str, Dict[str, Any]]:
        """Initialize genre-specific characteristics"""
        return {
            'electronic': {
                'typical_tempo_range': (120, 140),
                'frequency_emphasis': {'low': 0.8, 'mid': 0.6, 'high': 0.7},
                'dynamic_range_preference': 0.6,
                'common_patterns': ['four-on-floor', 'synth-leads', 'filtered-sweeps']
            },
            'hip-hop': {
                'typical_tempo_range': (70, 100),
                'frequency_emphasis': {'low': 0.9, 'mid': 0.8, 'high': 0.5},
                'dynamic_range_preference': 0.7,
                'common_patterns': ['boom-bap', 'trap-hats', 'vocal-samples']
            },
            'pop': {
                'typical_tempo_range': (100, 130),
                'frequency_emphasis': {'low': 0.6, 'mid': 0.9, 'high': 0.8},
                'dynamic_range_preference': 0.8,
                'common_patterns': ['verse-chorus', 'hook-based', 'radio-friendly']
            },
            'rock': {
                'typical_tempo_range': (100, 160),
                'frequency_emphasis': {'low': 0.7, 'mid': 0.8, 'high': 0.9},
                'dynamic_range_preference': 0.9,
                'common_patterns': ['guitar-driven', 'drum-emphasis', 'build-ups']
            }
        }
    
    def _initialize_platform_requirements(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific requirements"""
        return {
            'tiktok': {
                'optimal_duration': (10, 30),
                'hook_importance': 0.9,
                'energy_preference': 0.8,
                'loudness_target': -14.0,  # LUFS
                'frequency_balance': {'low': 0.7, 'mid': 0.8, 'high': 0.9}
            },
            'youtube': {
                'optimal_duration': (180, 240),
                'production_quality_importance': 0.9,
                'consistency_importance': 0.8,
                'loudness_target': -16.0,
                'frequency_balance': {'low': 0.6, 'mid': 0.9, 'high': 0.8}
            },
            'spotify': {
                'optimal_duration': (180, 300),
                'mastering_quality_importance': 1.0,
                'replay_value_importance': 0.9,
                'loudness_target': -14.0,
                'frequency_balance': {'low': 0.7, 'mid': 0.8, 'high': 0.8}
            },
            'instagram': {
                'optimal_duration': (15, 60),
                'aesthetic_importance': 0.9,
                'mood_consistency': 0.8,
                'loudness_target': -16.0,
                'frequency_balance': {'low': 0.6, 'mid': 0.8, 'high': 0.9}
            }
        }
    
    def _initialize_benchmarks(self):
        """Initialize scoring benchmarks from historical data"""
        # These would normally be loaded from a database of scored audio
        self.genre_benchmarks = {
            'electronic': {'technical': 0.75, 'originality': 0.70, 'viral': 0.65, 'commercial': 0.70},
            'hip-hop': {'technical': 0.70, 'originality': 0.80, 'viral': 0.85, 'commercial': 0.75},
            'pop': {'technical': 0.80, 'originality': 0.60, 'viral': 0.80, 'commercial': 0.85},
            'rock': {'technical': 0.85, 'originality': 0.70, 'viral': 0.60, 'commercial': 0.65}
        }
        
        self.platform_standards = {
            'tiktok': {'min_viral_score': 0.7, 'min_engagement': 0.8},
            'youtube': {'min_quality_score': 0.75, 'min_production': 0.8},
            'spotify': {'min_commercial_score': 0.8, 'min_technical': 0.85},
            'instagram': {'min_aesthetic_score': 0.75, 'min_mood_fit': 0.8}
        }
    
    def score_audio(self, audio_data: np.ndarray,
                   sample_rate: int = 22050,
                   genre: str = 'unknown',
                   target_platforms: List[str] = None,
                   reference_tracks: List[np.ndarray] = None) -> AudioScoringResult:
        """
        Comprehensive scoring of original audio content
        
        Args:
            audio_data: Input audio data
            sample_rate: Sample rate
            genre: Genre classification
            target_platforms: Target platforms for optimization
            reference_tracks: Reference tracks for comparison
            
        Returns:
            AudioScoringResult with comprehensive assessment
        """
        start_time = datetime.now()
        target_platforms = target_platforms or ['tiktok', 'youtube', 'spotify']
        
        try:
            # Generate audio hash for tracking
            audio_hash = hashlib.md5(audio_data.tobytes()).hexdigest()
            
            # Extract comprehensive features
            features = self._extract_comprehensive_features(audio_data, sample_rate)
            
            # Perform AI-based scoring
            ai_scores = self._perform_ai_scoring(features)
            
            # Calculate detailed metrics
            technical_quality = self._assess_technical_quality(features, audio_data, sample_rate)
            originality = self._assess_originality(features, genre)
            viral_potential = self._assess_viral_potential(features, target_platforms)
            commercial_viability = self._assess_commercial_viability(features, genre)
            
            # Calculate overall score
            overall_score = self._calculate_overall_score(
                technical_quality, originality, viral_potential, commercial_viability
            )
            
            # Determine quality level
            quality_level = self._determine_quality_level(overall_score, technical_quality)
            
            # Identify strengths and weaknesses
            strengths, weaknesses = self._analyze_strengths_weaknesses(
                technical_quality, originality, viral_potential, commercial_viability
            )
            
            # Generate improvement recommendations
            recommendations = self._generate_improvement_recommendations(
                weaknesses, features, genre, target_platforms
            )
            
            # Create score breakdown
            score_breakdown = ScoreBreakdown(
                technical_quality=technical_quality,
                originality=originality,
                viral_potential=viral_potential,
                commercial_viability=commercial_viability,
                overall_score=overall_score,
                quality_level=quality_level,
                strengths=strengths,
                weaknesses=weaknesses,
                improvement_recommendations=recommendations
            )
            
            # Calculate platform-specific scores
            platform_scores = self._calculate_platform_scores(
                score_breakdown, target_platforms
            )
            
            # Calculate genre fit scores
            genre_fit_scores = self._calculate_genre_fit_scores(features)
            
            # Perform comparative analysis
            comparative_analysis = self._perform_comparative_analysis(
                score_breakdown, genre, reference_tracks
            )
            
            # Predict performance
            predicted_performance = self._predict_performance(
                score_breakdown, platform_scores, genre
            )
            
            # Calculate confidence level
            confidence_level = self._calculate_confidence_level(
                features, ai_scores, score_breakdown
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Record scoring
            self._record_scoring(audio_hash, score_breakdown, processing_time)
            
            return AudioScoringResult(
                audio_hash=audio_hash,
                score_breakdown=score_breakdown,
                platform_scores=platform_scores,
                genre_fit_scores=genre_fit_scores,
                comparative_analysis=comparative_analysis,
                predicted_performance=predicted_performance,
                confidence_level=confidence_level,
                analysis_timestamp=datetime.now(),
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Error scoring audio: {e}")
            raise
    
    def _extract_comprehensive_features(self, audio_data: np.ndarray, 
                                      sample_rate: int) -> Dict[str, Any]:
        """Extract comprehensive features for scoring"""
        try:
            features = {}
            
            # Basic audio properties
            duration = len(audio_data) / sample_rate
            rms_energy = np.sqrt(np.mean(audio_data**2))
            peak_amplitude = np.max(np.abs(audio_data))
            dynamic_range = peak_amplitude - np.mean(np.abs(audio_data))
            
            features.update({
                'duration': duration,
                'rms_energy': float(rms_energy),
                'peak_amplitude': float(peak_amplitude),
                'dynamic_range': float(dynamic_range)
            })
            
            # Advanced spectral analysis
            stft = librosa.stft(audio_data, hop_length=512)
            magnitude = np.abs(stft)
            phase = np.angle(stft)
            
            # Spectral features
            spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate)
            spectral_contrast = librosa.feature.spectral_contrast(y=audio_data, sr=sample_rate)
            spectral_flatness = librosa.feature.spectral_flatness(y=audio_data)
            
            features.update({
                'spectral_centroid_mean': float(np.mean(spectral_centroid)),
                'spectral_centroid_var': float(np.var(spectral_centroid)),
                'spectral_rolloff_mean': float(np.mean(spectral_rolloff)),
                'spectral_bandwidth_mean': float(np.mean(spectral_bandwidth)),
                'spectral_contrast_mean': np.mean(spectral_contrast, axis=1).tolist(),
                'spectral_flatness_mean': float(np.mean(spectral_flatness))
            })
            
            # MFCC features
            mfccs = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=13)
            features.update({
                'mfcc_mean': np.mean(mfccs, axis=1).tolist(),
                'mfcc_var': np.var(mfccs, axis=1).tolist()
            })
            
            # Chroma features
            chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
            features.update({
                'chroma_mean': np.mean(chroma, axis=1).tolist(),
                'chroma_var': np.var(chroma, axis=1).tolist()
            })
            
            # Rhythmic features
            tempo, beats = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            onset_strength = librosa.onset.onset_strength(y=audio_data, sr=sample_rate)
            onsets = librosa.onset.onset_detect(y=audio_data, sr=sample_rate)
            
            # Beat analysis
            if len(beats) > 1:
                beat_intervals = np.diff(beats)
                beat_consistency = 1.0 - (np.std(beat_intervals) / np.mean(beat_intervals))
                beat_density = len(beats) / duration
            else:
                beat_consistency = 0.0
                beat_density = 0.0
            
            features.update({
                'tempo': float(tempo),
                'beat_consistency': float(beat_consistency),
                'beat_density': float(beat_density),
                'onset_density': len(onsets) / duration,
                'onset_strength_mean': float(np.mean(onset_strength)),
                'onset_strength_var': float(np.var(onset_strength))
            })
            
            # Harmonic analysis
            harmonic, percussive = librosa.effects.hpss(audio_data)
            harmonic_ratio = np.sum(harmonic**2) / np.sum(audio_data**2)
            
            features.update({
                'harmonic_ratio': float(harmonic_ratio),
                'percussive_ratio': 1.0 - float(harmonic_ratio)
            })
            
            # Frequency distribution analysis
            freqs = librosa.fft_frequencies(sr=sample_rate)
            freq_energy = np.mean(magnitude, axis=1)
            
            # Frequency bands
            low_freq_energy = np.mean(freq_energy[freqs < 250])
            mid_freq_energy = np.mean(freq_energy[(freqs >= 250) & (freqs < 2000)])
            high_freq_energy = np.mean(freq_energy[freqs >= 2000])
            
            total_energy = low_freq_energy + mid_freq_energy + high_freq_energy
            features.update({
                'frequency_distribution': {
                    'low': float(low_freq_energy / total_energy),
                    'mid': float(mid_freq_energy / total_energy),
                    'high': float(high_freq_energy / total_energy)
                }
            })
            
            # Zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(audio_data)
            features.update({
                'zero_crossing_rate_mean': float(np.mean(zcr)),
                'zero_crossing_rate_var': float(np.var(zcr))
            })
            
            # Energy and loudness analysis
            frame_energy = np.sum(magnitude**2, axis=0)
            energy_envelope = frame_energy / np.max(frame_energy)
            
            features.update({
                'energy_variance': float(np.var(energy_envelope)),
                'energy_skewness': float(stats.skew(energy_envelope)),
                'energy_kurtosis': float(stats.kurtosis(energy_envelope))
            })
            
            # Stereo analysis (if stereo)
            if len(audio_data.shape) > 1:
                left_channel = audio_data[:, 0]
                right_channel = audio_data[:, 1]
                
                # Stereo correlation
                correlation = np.corrcoef(left_channel, right_channel)[0, 1]
                
                # Stereo width estimation
                mid = (left_channel + right_channel) / 2
                side = (left_channel - right_channel) / 2
                stereo_width = np.mean(np.abs(side)) / (np.mean(np.abs(mid)) + 1e-8)
                
                features.update({
                    'stereo_correlation': float(correlation),
                    'stereo_width': float(stereo_width),
                    'is_stereo': True
                })
            else:
                features.update({
                    'stereo_correlation': 1.0,
                    'stereo_width': 0.0,
                    'is_stereo': False
                })
            
            # Phase coherence analysis
            phase_diff = np.diff(phase, axis=1)
            phase_coherence = 1.0 - np.mean(np.abs(phase_diff)) / np.pi
            features['phase_coherence'] = float(phase_coherence)
            
            # Distortion estimation (simplified)
            # This is a basic estimate - real distortion analysis would be more complex
            high_freq_content = np.sum(freq_energy[freqs > 8000])
            total_energy_freq = np.sum(freq_energy)
            distortion_estimate = high_freq_content / (total_energy_freq + 1e-8)
            features['distortion_estimate'] = float(distortion_estimate)
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting comprehensive features: {e}")
            return {}
    
    def _perform_ai_scoring(self, features: Dict[str, Any]) -> Dict[str, torch.Tensor]:
        """Perform AI-based scoring using the trained model"""
        try:
            # Prepare feature vectors for different aspects
            technical_features = self._prepare_technical_features(features)
            creative_features = self._prepare_creative_features(features)
            commercial_features = self._prepare_commercial_features(features)
            
            # Convert to tensors
            technical_tensor = torch.tensor(technical_features, dtype=torch.float32).unsqueeze(0)
            creative_tensor = torch.tensor(creative_features, dtype=torch.float32).unsqueeze(0)
            commercial_tensor = torch.tensor(commercial_features, dtype=torch.float32).unsqueeze(0)
            
            with torch.no_grad():
                technical_scores, originality_scores, viral_scores, commercial_scores, overall_score = self.model(
                    technical_tensor, creative_tensor, commercial_tensor
                )
                
                return {
                    'technical': technical_scores[0],
                    'originality': originality_scores[0],
                    'viral': viral_scores[0],
                    'commercial': commercial_scores[0],
                    'overall': overall_score[0]
                }
                
        except Exception as e:
            logger.error(f"Error in AI scoring: {e}")
            return {
                'technical': torch.zeros(8),
                'originality': torch.zeros(7),
                'viral': torch.zeros(7),
                'commercial': torch.zeros(7),
                'overall': torch.tensor([0.5])
            }
    
    def _prepare_technical_features(self, features: Dict[str, Any]) -> np.ndarray:
        """Prepare technical features for AI model"""
        tech_features = [
            features.get('rms_energy', 0),
            features.get('peak_amplitude', 0),
            features.get('dynamic_range', 0),
            features.get('spectral_centroid_mean', 0) / 4000.0,
            features.get('spectral_bandwidth_mean', 0) / 2000.0,
            features.get('spectral_flatness_mean', 0),
            features.get('zero_crossing_rate_mean', 0),
            features.get('phase_coherence', 0),
            features.get('distortion_estimate', 0),
            features.get('stereo_correlation', 0),
            features.get('stereo_width', 0)
        ]
        
        # Add frequency distribution
        freq_dist = features.get('frequency_distribution', {})
        tech_features.extend([
            freq_dist.get('low', 0),
            freq_dist.get('mid', 0),
            freq_dist.get('high', 0)
        ])
        
        # Pad or truncate to 128 features
        target_size = 128
        if len(tech_features) > target_size:
            tech_features = tech_features[:target_size]
        elif len(tech_features) < target_size:
            tech_features.extend([0.0] * (target_size - len(tech_features)))
        
        return np.array(tech_features, dtype=np.float32)
    
    def _prepare_creative_features(self, features: Dict[str, Any]) -> np.ndarray:
        """Prepare creative/originality features for AI model"""
        creative_features = [
            features.get('harmonic_ratio', 0),
            features.get('tempo', 120) / 200.0,
            features.get('beat_consistency', 0),
            features.get('onset_density', 0),
            features.get('energy_variance', 0),
            features.get('energy_skewness', 0),
            features.get('energy_kurtosis', 0)
        ]
        
        # Add MFCC features for timbral uniqueness
        mfcc_mean = features.get('mfcc_mean', [0] * 13)
        creative_features.extend(mfcc_mean[:13])
        
        # Add chroma features for harmonic uniqueness
        chroma_mean = features.get('chroma_mean', [0] * 12)
        creative_features.extend(chroma_mean[:12])
        
        # Add spectral contrast for dynamic uniqueness
        spectral_contrast = features.get('spectral_contrast_mean', [0] * 7)
        creative_features.extend(spectral_contrast[:7])
        
        # Pad or truncate to 128 features
        target_size = 128
        if len(creative_features) > target_size:
            creative_features = creative_features[:target_size]
        elif len(creative_features) < target_size:
            creative_features.extend([0.0] * (target_size - len(creative_features)))
        
        return np.array(creative_features, dtype=np.float32)
    
    def _prepare_commercial_features(self, features: Dict[str, Any]) -> np.ndarray:
        """Prepare commercial viability features for AI model"""
        commercial_features = [
            features.get('duration', 180) / 300.0,  # Normalize to 5 minutes
            features.get('tempo', 120) / 200.0,
            features.get('rms_energy', 0),
            features.get('beat_density', 0),
            features.get('harmonic_ratio', 0)
        ]
        
        # Add frequency balance for commercial appeal
        freq_dist = features.get('frequency_distribution', {})
        commercial_features.extend([
            freq_dist.get('low', 0),
            freq_dist.get('mid', 0),
            freq_dist.get('high', 0)
        ])
        
        # Add chroma features for key/mood analysis
        chroma_mean = features.get('chroma_mean', [0] * 12)
        commercial_features.extend(chroma_mean[:12])
        
        # Pad or truncate to 128 features
        target_size = 128
        if len(commercial_features) > target_size:
            commercial_features = commercial_features[:target_size]
        elif len(commercial_features) < target_size:
            commercial_features.extend([0.0] * (target_size - len(commercial_features)))
        
        return np.array(commercial_features, dtype=np.float32)
    
    def _assess_technical_quality(self, features: Dict[str, Any], 
                                audio_data: np.ndarray,
                                sample_rate: int) -> TechnicalQualityMetrics:
        """Assess technical quality metrics"""
        try:
            # Signal-to-noise ratio estimation
            signal_power = np.mean(audio_data**2)
            noise_estimate = np.var(np.diff(audio_data))  # High-frequency content as noise proxy
            snr = 10 * np.log10(signal_power / (noise_estimate + 1e-10))
            snr_score = min(1.0, max(0.0, (snr - 20) / 60))  # 20-80 dB range
            
            # Dynamic range
            dr = features.get('dynamic_range', 0)
            dr_score = min(1.0, dr / 0.8)  # Normalize to typical max
            
            # Frequency balance
            freq_dist = features.get('frequency_distribution', {})
            ideal_balance = {'low': 0.33, 'mid': 0.33, 'high': 0.34}
            balance_error = sum(abs(freq_dist.get(band, 0) - ideal_balance[band]) 
                              for band in ideal_balance)
            frequency_balance = max(0.0, 1.0 - balance_error)
            
            # Stereo imaging
            stereo_imaging = features.get('stereo_correlation', 1.0)
            if features.get('is_stereo', False):
                stereo_width = features.get('stereo_width', 0)
                stereo_imaging = min(1.0, stereo_width * 2)  # Reward good stereo width
            
            # Phase coherence
            phase_coherence = features.get('phase_coherence', 0.5)
            
            # Distortion level (inverted - lower distortion is better)
            distortion_level = 1.0 - min(1.0, features.get('distortion_estimate', 0) * 10)
            
            # Loudness consistency
            energy_variance = features.get('energy_variance', 0)
            loudness_consistency = max(0.0, 1.0 - energy_variance * 2)
            
            # Overall technical score
            scores = [snr_score, dr_score, frequency_balance, stereo_imaging, 
                     phase_coherence, distortion_level, loudness_consistency]
            overall_score = np.mean(scores)
            
            return TechnicalQualityMetrics(
                signal_to_noise_ratio=snr_score,
                dynamic_range=dr_score,
                frequency_balance=frequency_balance,
                stereo_imaging=stereo_imaging,
                phase_coherence=phase_coherence,
                distortion_level=distortion_level,
                loudness_consistency=loudness_consistency,
                overall_score=overall_score
            )
            
        except Exception as e:
            logger.error(f"Error assessing technical quality: {e}")
            return TechnicalQualityMetrics(
                signal_to_noise_ratio=0.5, dynamic_range=0.5, frequency_balance=0.5,
                stereo_imaging=0.5, phase_coherence=0.5, distortion_level=0.5,
                loudness_consistency=0.5, overall_score=0.5
            )
    
    def _assess_originality(self, features: Dict[str, Any], genre: str) -> OriginalityMetrics:
        """Assess originality and creativity metrics"""
        try:
            # Uniqueness score based on spectral characteristics
            spectral_flatness = features.get('spectral_flatness_mean', 0.5)
            uniqueness_score = min(1.0, spectral_flatness * 2)  # Flatter spectrum = more unique
            
            # Genre innovation
            genre_characteristics = self.genre_characteristics.get(genre, {})
            tempo = features.get('tempo', 120)
            tempo_range = genre_characteristics.get('typical_tempo_range', (80, 160))
            
            # Score higher for tempo outside typical range
            if tempo < tempo_range[0] or tempo > tempo_range[1]:
                genre_innovation = 0.8
            else:
                # Score based on how close to edge of range
                range_center = (tempo_range[0] + tempo_range[1]) / 2
                distance_from_center = abs(tempo - range_center) / (tempo_range[1] - tempo_range[0])
                genre_innovation = min(1.0, distance_from_center * 2)
            
            # Pattern novelty based on rhythmic complexity
            beat_consistency = features.get('beat_consistency', 1.0)
            onset_density = features.get('onset_density', 0.5)
            pattern_novelty = (1.0 - beat_consistency) * 0.5 + min(1.0, onset_density) * 0.5
            
            # Harmonic creativity
            chroma_var = np.mean(features.get('chroma_var', [0] * 12))
            harmonic_creativity = min(1.0, chroma_var * 10)  # Higher variance = more creative
            
            # Rhythmic originality
            energy_skewness = abs(features.get('energy_skewness', 0))
            energy_kurtosis = abs(features.get('energy_kurtosis', 0))
            rhythmic_originality = min(1.0, (energy_skewness + energy_kurtosis) / 4)
            
            # Arrangement innovation based on spectral contrast
            spectral_contrast = features.get('spectral_contrast_mean', [0] * 7)
            arrangement_innovation = min(1.0, np.mean(spectral_contrast) * 2)
            
            # Overall originality score
            scores = [uniqueness_score, genre_innovation, pattern_novelty, 
                     harmonic_creativity, rhythmic_originality, arrangement_innovation]
            overall_score = np.mean(scores)
            
            return OriginalityMetrics(
                uniqueness_score=uniqueness_score,
                genre_innovation=genre_innovation,
                pattern_novelty=pattern_novelty,
                harmonic_creativity=harmonic_creativity,
                rhythmic_originality=rhythmic_originality,
                arrangement_innovation=arrangement_innovation,
                overall_score=overall_score
            )
            
        except Exception as e:
            logger.error(f"Error assessing originality: {e}")
            return OriginalityMetrics(
                uniqueness_score=0.5, genre_innovation=0.5, pattern_novelty=0.5,
                harmonic_creativity=0.5, rhythmic_originality=0.5, 
                arrangement_innovation=0.5, overall_score=0.5
            )
    
    def _assess_viral_potential(self, features: Dict[str, Any], 
                              target_platforms: List[str]) -> ViralPotentialMetrics:
        """Assess viral potential metrics"""
        try:
            # Hook strength based on energy variance and onset density
            energy_variance = features.get('energy_variance', 0)
            onset_density = features.get('onset_density', 0)
            hook_strength = min(1.0, (energy_variance + onset_density) / 2)
            
            # Memorability based on repetitive patterns
            beat_consistency = features.get('beat_consistency', 0)
            tempo = features.get('tempo', 120)
            tempo_memorability = 1.0 if 100 <= tempo <= 140 else 0.7  # Sweet spot for memorability
            memorability = (beat_consistency + tempo_memorability) / 2
            
            # Shareability based on duration and energy
            duration = features.get('duration', 180)
            rms_energy = features.get('rms_energy', 0.5)
            
            # Optimal duration for sharing (platform dependent)
            duration_scores = []
            for platform in target_platforms:
                platform_req = self.platform_requirements.get(platform, {})
                optimal_range = platform_req.get('optimal_duration', (30, 240))
                if optimal_range[0] <= duration <= optimal_range[1]:
                    duration_scores.append(1.0)
                else:
                    # Score based on distance from optimal range
                    if duration < optimal_range[0]:
                        distance = optimal_range[0] - duration
                    else:
                        distance = duration - optimal_range[1]
                    duration_scores.append(max(0.0, 1.0 - distance / 120))  # 2-minute penalty range
            
            duration_shareability = np.mean(duration_scores) if duration_scores else 0.5
            energy_shareability = min(1.0, rms_energy * 2)
            shareability = (duration_shareability + energy_shareability) / 2
            
            # Platform compatibility
            platform_compatibility_scores = []
            for platform in target_platforms:
                platform_req = self.platform_requirements.get(platform, {})
                
                # Energy preference match
                energy_pref = platform_req.get('energy_preference', 0.5)
                energy_match = 1.0 - abs(rms_energy - energy_pref)
                
                # Hook importance consideration
                hook_importance = platform_req.get('hook_importance', 0.5)
                hook_score = hook_strength * hook_importance + (1 - hook_importance) * 0.5
                
                platform_score = (energy_match + hook_score) / 2
                platform_compatibility_scores.append(platform_score)
            
            platform_compatibility = np.mean(platform_compatibility_scores) if platform_compatibility_scores else 0.5
            
            # Trend alignment (simplified - would use trend database in real implementation)
            harmonic_ratio = features.get('harmonic_ratio', 0.5)
            freq_dist = features.get('frequency_distribution', {})
            
            # Current trends favor mid-frequency content and moderate harmonic content
            mid_freq_alignment = freq_dist.get('mid', 0.33) * 2  # Double weight for mid frequencies
            harmonic_alignment = 1.0 - abs(harmonic_ratio - 0.6)  # 0.6 is current trend sweet spot
            trend_alignment = (mid_freq_alignment + harmonic_alignment) / 2
            
            # Emotional impact based on dynamic range and spectral characteristics
            dynamic_range = features.get('dynamic_range', 0)
            spectral_centroid_var = features.get('spectral_centroid_var', 0)
            emotional_impact = min(1.0, (dynamic_range + spectral_centroid_var / 1000000) / 2)
            
            # Overall viral potential
            scores = [hook_strength, memorability, shareability, platform_compatibility, 
                     trend_alignment, emotional_impact]
            overall_score = np.mean(scores)
            
            return ViralPotentialMetrics(
                hook_strength=hook_strength,
                memorability=memorability,
                shareability=shareability,
                platform_compatibility=platform_compatibility,
                trend_alignment=trend_alignment,
                emotional_impact=emotional_impact,
                overall_score=overall_score
            )
            
        except Exception as e:
            logger.error(f"Error assessing viral potential: {e}")
            return ViralPotentialMetrics(
                hook_strength=0.5, memorability=0.5, shareability=0.5,
                platform_compatibility=0.5, trend_alignment=0.5, 
                emotional_impact=0.5, overall_score=0.5
            )
    
    def _assess_commercial_viability(self, features: Dict[str, Any], 
                                   genre: str) -> CommercialViabilityMetrics:
        """Assess commercial viability metrics"""
        try:
            # Market appeal based on genre benchmarks
            genre_benchmark = self.genre_benchmarks.get(genre, {})
            tempo = features.get('tempo', 120)
            genre_chars = self.genre_characteristics.get(genre, {})
            tempo_range = genre_chars.get('typical_tempo_range', (80, 160))
            
            # Score based on tempo fit to genre
            if tempo_range[0] <= tempo <= tempo_range[1]:
                market_appeal = 0.8
            else:
                tempo_center = (tempo_range[0] + tempo_range[1]) / 2
                tempo_distance = abs(tempo - tempo_center) / (tempo_range[1] - tempo_range[0])
                market_appeal = max(0.2, 0.8 - tempo_distance)
            
            # Genre demand (simplified - would use market data)
            genre_demand_map = {
                'pop': 0.9,
                'hip-hop': 0.85,
                'electronic': 0.8,
                'rock': 0.7,
                'country': 0.75,
                'r&b': 0.8
            }
            genre_demand = genre_demand_map.get(genre, 0.6)
            
            # Production standard based on technical quality
            rms_energy = features.get('rms_energy', 0.5)
            dynamic_range = features.get('dynamic_range', 0.5)
            frequency_balance = sum(features.get('frequency_distribution', {}).values()) / 3
            production_standard = (rms_energy + dynamic_range + frequency_balance) / 3
            
            # Radio friendliness
            duration = features.get('duration', 180)
            # Radio prefers 3-4 minute songs
            if 150 <= duration <= 240:
                radio_duration_score = 1.0
            else:
                radio_duration_score = max(0.3, 1.0 - abs(duration - 195) / 120)
            
            # Energy level for radio
            radio_energy_score = min(1.0, rms_energy * 1.5)  # Radio likes moderate energy
            radio_friendliness = (radio_duration_score + radio_energy_score) / 2
            
            # Playlist suitability
            beat_consistency = features.get('beat_consistency', 0)
            harmonic_ratio = features.get('harmonic_ratio', 0.5)
            
            # Playlists favor consistent, harmonically rich content
            playlist_suitability = (beat_consistency + harmonic_ratio) / 2
            
            # Monetization potential
            # Based on production quality and commercial appeal
            monetization_potential = (production_standard + market_appeal + genre_demand) / 3
            
            # Overall commercial viability
            scores = [market_appeal, genre_demand, production_standard, 
                     radio_friendliness, playlist_suitability, monetization_potential]
            overall_score = np.mean(scores)
            
            return CommercialViabilityMetrics(
                market_appeal=market_appeal,
                genre_demand=genre_demand,
                production_standard=production_standard,
                radio_friendliness=radio_friendliness,
                playlist_suitability=playlist_suitability,
                monetization_potential=monetization_potential,
                overall_score=overall_score
            )
            
        except Exception as e:
            logger.error(f"Error assessing commercial viability: {e}")
            return CommercialViabilityMetrics(
                market_appeal=0.5, genre_demand=0.5, production_standard=0.5,
                radio_friendliness=0.5, playlist_suitability=0.5, 
                monetization_potential=0.5, overall_score=0.5
            )
    
    def _calculate_overall_score(self, technical: TechnicalQualityMetrics,
                               originality: OriginalityMetrics,
                               viral: ViralPotentialMetrics,
                               commercial: CommercialViabilityMetrics) -> float:
        """Calculate weighted overall score"""
        # Weights can be adjusted based on use case
        weights = {
            'technical': 0.25,
            'originality': 0.25,
            'viral': 0.25,
            'commercial': 0.25
        }
        
        overall_score = (
            technical.overall_score * weights['technical'] +
            originality.overall_score * weights['originality'] +
            viral.overall_score * weights['viral'] +
            commercial.overall_score * weights['commercial']
        )
        
        return overall_score
    
    def _determine_quality_level(self, overall_score: float, 
                               technical: TechnicalQualityMetrics) -> QualityLevel:
        """Determine quality level based on scores"""
        # Technical quality is a gating factor
        if technical.overall_score >= 0.9 and overall_score >= 0.85:
            return QualityLevel.PROFESSIONAL
        elif technical.overall_score >= 0.8 and overall_score >= 0.75:
            return QualityLevel.EXCELLENT
        elif technical.overall_score >= 0.7 and overall_score >= 0.65:
            return QualityLevel.GOOD
        elif technical.overall_score >= 0.5 and overall_score >= 0.5:
            return QualityLevel.AVERAGE
        elif overall_score >= 0.3:
            return QualityLevel.BELOW_AVERAGE
        else:
            return QualityLevel.POOR
    
    def _analyze_strengths_weaknesses(self, technical: TechnicalQualityMetrics,
                                    originality: OriginalityMetrics,
                                    viral: ViralPotentialMetrics,
                                    commercial: CommercialViabilityMetrics) -> Tuple[List[str], List[str]]:
        """Analyze strengths and weaknesses"""
        strengths = []
        weaknesses = []
        
        # Technical analysis
        if technical.signal_to_noise_ratio > 0.8:
            strengths.append("Excellent signal-to-noise ratio")
        elif technical.signal_to_noise_ratio < 0.4:
            weaknesses.append("Poor signal-to-noise ratio")
        
        if technical.dynamic_range > 0.8:
            strengths.append("Good dynamic range")
        elif technical.dynamic_range < 0.4:
            weaknesses.append("Limited dynamic range")
        
        if technical.frequency_balance > 0.8:
            strengths.append("Well-balanced frequency spectrum")
        elif technical.frequency_balance < 0.5:
            weaknesses.append("Unbalanced frequency distribution")
        
        # Originality analysis
        if originality.uniqueness_score > 0.8:
            strengths.append("Highly unique sound signature")
        elif originality.uniqueness_score < 0.4:
            weaknesses.append("Generic sound characteristics")
        
        if originality.harmonic_creativity > 0.8:
            strengths.append("Creative harmonic content")
        elif originality.harmonic_creativity < 0.4:
            weaknesses.append("Conventional harmonic structure")
        
        # Viral potential analysis
        if viral.hook_strength > 0.8:
            strengths.append("Strong hook potential")
        elif viral.hook_strength < 0.4:
            weaknesses.append("Weak hook characteristics")
        
        if viral.memorability > 0.8:
            strengths.append("Highly memorable elements")
        elif viral.memorability < 0.4:
            weaknesses.append("Low memorability factors")
        
        # Commercial analysis
        if commercial.market_appeal > 0.8:
            strengths.append("Strong market appeal")
        elif commercial.market_appeal < 0.4:
            weaknesses.append("Limited market appeal")
        
        if commercial.production_standard > 0.8:
            strengths.append("Professional production quality")
        elif commercial.production_standard < 0.5:
            weaknesses.append("Below-standard production quality")
        
        return strengths, weaknesses
    
    def _generate_improvement_recommendations(self, weaknesses: List[str],
                                            features: Dict[str, Any],
                                            genre: str,
                                            target_platforms: List[str]) -> List[str]:
        """Generate specific improvement recommendations"""
        recommendations = []
        
        # Address technical weaknesses
        if "Poor signal-to-noise ratio" in weaknesses:
            recommendations.append("Apply noise reduction and improve recording environment")
        
        if "Limited dynamic range" in weaknesses:
            recommendations.append("Reduce over-compression and preserve dynamics")
        
        if "Unbalanced frequency distribution" in weaknesses:
            recommendations.append("Apply EQ to balance frequency spectrum")
        
        # Address creative weaknesses
        if "Generic sound characteristics" in weaknesses:
            recommendations.append("Experiment with unique sound design elements")
        
        if "Conventional harmonic structure" in weaknesses:
            recommendations.append("Try unconventional chord progressions or modulations")
        
        # Address viral potential weaknesses
        if "Weak hook characteristics" in weaknesses:
            recommendations.append("Strengthen the main hook with more distinctive elements")
        
        if "Low memorability factors" in weaknesses:
            recommendations.append("Add repetitive, catchy melodic or rhythmic elements")
        
        # Address commercial weaknesses
        if "Limited market appeal" in weaknesses:
            recommendations.append("Align more closely with current genre trends")
        
        if "Below-standard production quality" in weaknesses:
            recommendations.append("Improve mixing and mastering quality")
        
        # Platform-specific recommendations
        for platform in target_platforms:
            platform_req = self.platform_requirements.get(platform, {})
            duration = features.get('duration', 180)
            optimal_duration = platform_req.get('optimal_duration', (30, 240))
            
            if duration < optimal_duration[0]:
                recommendations.append(f"Extend duration for {platform} optimization")
            elif duration > optimal_duration[1]:
                recommendations.append(f"Shorten duration for {platform} optimization")
        
        return recommendations[:8]  # Limit to 8 recommendations
    
    def _calculate_platform_scores(self, score_breakdown: ScoreBreakdown,
                                 target_platforms: List[str]) -> Dict[str, float]:
        """Calculate platform-specific scores"""
        platform_scores = {}
        
        for platform in target_platforms:
            if platform == 'tiktok':
                # TikTok prioritizes viral potential and hook strength
                score = (
                    score_breakdown.viral_potential.overall_score * 0.4 +
                    score_breakdown.viral_potential.hook_strength * 0.3 +
                    score_breakdown.technical_quality.overall_score * 0.3
                )
            elif platform == 'youtube':
                # YouTube prioritizes production quality and engagement
                score = (
                    score_breakdown.technical_quality.overall_score * 0.4 +
                    score_breakdown.commercial_viability.overall_score * 0.3 +
                    score_breakdown.originality.overall_score * 0.3
                )
            elif platform == 'spotify':
                # Spotify prioritizes commercial viability and production
                score = (
                    score_breakdown.commercial_viability.overall_score * 0.4 +
                    score_breakdown.technical_quality.overall_score * 0.4 +
                    score_breakdown.viral_potential.overall_score * 0.2
                )
            elif platform == 'instagram':
                # Instagram prioritizes aesthetic and mood consistency
                score = (
                    score_breakdown.viral_potential.overall_score * 0.35 +
                    score_breakdown.technical_quality.overall_score * 0.35 +
                    score_breakdown.originality.overall_score * 0.3
                )
            else:
                # Default scoring
                score = score_breakdown.overall_score
            
            platform_scores[platform] = min(1.0, score)
        
        return platform_scores
    
    def _calculate_genre_fit_scores(self, features: Dict[str, Any]) -> Dict[str, float]:
        """Calculate how well the audio fits different genres"""
        genre_scores = {}
        
        tempo = features.get('tempo', 120)
        harmonic_ratio = features.get('harmonic_ratio', 0.5)
        freq_dist = features.get('frequency_distribution', {})
        
        for genre, characteristics in self.genre_characteristics.items():
            score = 0.5  # Base score
            
            # Tempo fit
            tempo_range = characteristics.get('typical_tempo_range', (80, 160))
            if tempo_range[0] <= tempo <= tempo_range[1]:
                score += 0.3
            else:
                tempo_center = (tempo_range[0] + tempo_range[1]) / 2
                tempo_distance = abs(tempo - tempo_center) / (tempo_range[1] - tempo_range[0])
                score += max(0, 0.3 - tempo_distance)
            
            # Frequency emphasis fit
            freq_emphasis = characteristics.get('frequency_emphasis', {})
            for band, emphasis in freq_emphasis.items():
                actual_energy = freq_dist.get(band, 0.33)
                fit = 1.0 - abs(actual_energy - emphasis)
                score += fit * 0.1
            
            # Harmonic ratio fit (for some genres)
            if genre in ['rock', 'pop']:
                if harmonic_ratio > 0.6:
                    score += 0.1
            elif genre == 'electronic':
                if harmonic_ratio < 0.7:
                    score += 0.1
            
            genre_scores[genre] = min(1.0, score)
        
        return genre_scores
    
    def _perform_comparative_analysis(self, score_breakdown: ScoreBreakdown,
                                    genre: str, 
                                    reference_tracks: Optional[List[np.ndarray]]) -> Dict[str, float]:
        """Perform comparative analysis against benchmarks"""
        comparative_analysis = {}
        
        # Compare against genre benchmarks
        genre_benchmark = self.genre_benchmarks.get(genre, {})
        if genre_benchmark:
            comparative_analysis['vs_genre_average'] = {
                'technical': score_breakdown.technical_quality.overall_score / genre_benchmark.get('technical', 0.7),
                'originality': score_breakdown.originality.overall_score / genre_benchmark.get('originality', 0.7),
                'viral': score_breakdown.viral_potential.overall_score / genre_benchmark.get('viral', 0.7),
                'commercial': score_breakdown.commercial_viability.overall_score / genre_benchmark.get('commercial', 0.7)
            }
        
        # Compare against reference tracks if provided
        if reference_tracks:
            # This would involve scoring reference tracks and comparing
            # Simplified here due to complexity
            comparative_analysis['vs_references'] = {
                'relative_quality': score_breakdown.overall_score / 0.7,  # Assume 0.7 average for references
                'differentiation': score_breakdown.originality.overall_score
            }
        
        # Overall percentile estimation
        comparative_analysis['estimated_percentile'] = min(99, score_breakdown.overall_score * 100)
        
        return comparative_analysis
    
    def _predict_performance(self, score_breakdown: ScoreBreakdown,
                           platform_scores: Dict[str, float],
                           genre: str) -> Dict[str, float]:
        """Predict performance metrics"""
        predicted_performance = {}
        
        # Engagement rate prediction
        viral_score = score_breakdown.viral_potential.overall_score
        predicted_performance['engagement_rate'] = min(0.15, viral_score * 0.15)  # Max 15%
        
        # Reach prediction (relative)
        reach_factors = [
            score_breakdown.viral_potential.shareability,
            score_breakdown.viral_potential.memorability,
            score_breakdown.technical_quality.overall_score
        ]
        predicted_performance['reach_multiplier'] = np.mean(reach_factors) * 2  # 0-2x multiplier
        
        # Commercial success probability
        commercial_factors = [
            score_breakdown.commercial_viability.overall_score,
            score_breakdown.technical_quality.overall_score,
            score_breakdown.viral_potential.overall_score
        ]
        predicted_performance['commercial_success_probability'] = np.mean(commercial_factors)
        
        # Platform-specific predictions
        for platform, score in platform_scores.items():
            predicted_performance[f'{platform}_performance'] = score
        
        return predicted_performance
    
    def _calculate_confidence_level(self, features: Dict[str, Any],
                                  ai_scores: Dict[str, torch.Tensor],
                                  score_breakdown: ScoreBreakdown) -> float:
        """Calculate confidence level in the analysis"""
        confidence_factors = []
        
        # Feature completeness
        expected_features = ['tempo', 'rms_energy', 'harmonic_ratio', 'frequency_distribution']
        feature_completeness = sum(1 for feat in expected_features if feat in features) / len(expected_features)
        confidence_factors.append(feature_completeness)
        
        # AI model confidence (based on score certainty)
        ai_certainty = []
        for scores in ai_scores.values():
            if len(scores.shape) > 0 and len(scores) > 1:
                # Higher variance in scores = lower confidence
                variance = torch.var(scores).item()
                certainty = max(0.0, 1.0 - variance)
                ai_certainty.append(certainty)
        
        if ai_certainty:
            confidence_factors.append(np.mean(ai_certainty))
        
        # Score consistency check
        all_scores = [
            score_breakdown.technical_quality.overall_score,
            score_breakdown.originality.overall_score,
            score_breakdown.viral_potential.overall_score,
            score_breakdown.commercial_viability.overall_score
        ]
        score_variance = np.var(all_scores)
        score_consistency = max(0.0, 1.0 - score_variance * 4)  # Lower variance = higher confidence
        confidence_factors.append(score_consistency)
        
        # Audio quality indicators
        duration = features.get('duration', 0)
        if duration > 10:  # At least 10 seconds for reliable analysis
            confidence_factors.append(0.8)
        else:
            confidence_factors.append(0.4)
        
        return np.mean(confidence_factors)
    
    def _record_scoring(self, audio_hash: str, score_breakdown: ScoreBreakdown, 
                       processing_time: float):
        """Record scoring for performance tracking"""
        scoring_record = {
            'audio_hash': audio_hash,
            'timestamp': datetime.now(),
            'overall_score': score_breakdown.overall_score,
            'quality_level': score_breakdown.quality_level.value,
            'processing_time': processing_time,
            'technical_score': score_breakdown.technical_quality.overall_score,
            'originality_score': score_breakdown.originality.overall_score,
            'viral_score': score_breakdown.viral_potential.overall_score,
            'commercial_score': score_breakdown.commercial_viability.overall_score
        }
        
        self.scoring_history.append(scoring_record)
        self._update_performance_metrics()
    
    def _update_performance_metrics(self):
        """Update performance metrics"""
        if not self.scoring_history:
            return
        
        recent_scores = self.scoring_history[-100:]  # Last 100 scores
        
        total_scores = len(recent_scores)
        avg_processing_time = np.mean([s['processing_time'] for s in recent_scores])
        avg_confidence = np.mean([s['overall_score'] for s in recent_scores])
        
        self.performance_metrics.update({
            'total_scores_generated': total_scores,
            'processing_speed': 1.0 / avg_processing_time if avg_processing_time > 0 else 0,
            'prediction_confidence': avg_confidence
        })
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics"""
        return self.performance_metrics.copy()
    
    def get_scoring_statistics(self, time_window: timedelta = timedelta(days=7)) -> Dict[str, Any]:
        """Get scoring statistics for time window"""
        cutoff_time = datetime.now() - time_window
        recent_scores = [
            s for s in self.scoring_history 
            if s['timestamp'] > cutoff_time
        ]
        
        if not recent_scores:
            return {'total_scores': 0}
        
        # Quality level distribution
        quality_distribution = Counter(s['quality_level'] for s in recent_scores)
        
        # Score distributions
        score_stats = {
            'overall': {
                'mean': np.mean([s['overall_score'] for s in recent_scores]),
                'std': np.std([s['overall_score'] for s in recent_scores]),
                'median': np.median([s['overall_score'] for s in recent_scores])
            },
            'technical': {
                'mean': np.mean([s['technical_score'] for s in recent_scores]),
                'std': np.std([s['technical_score'] for s in recent_scores])
            },
            'originality': {
                'mean': np.mean([s['originality_score'] for s in recent_scores]),
                'std': np.std([s['originality_score'] for s in recent_scores])
            },
            'viral': {
                'mean': np.mean([s['viral_score'] for s in recent_scores]),
                'std': np.std([s['viral_score'] for s in recent_scores])
            },
            'commercial': {
                'mean': np.mean([s['commercial_score'] for s in recent_scores]),
                'std': np.std([s['commercial_score'] for s in recent_scores])
            }
        }
        
        return {
            'total_scores': len(recent_scores),
            'quality_distribution': dict(quality_distribution),
            'score_statistics': score_stats,
            'average_processing_time': np.mean([s['processing_time'] for s in recent_scores])
        }
    
    def save_model(self, model_path: str) -> None:
        """Save the audio scoring model"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Original audio scorer model saved to {model_path}")
    
    def load_model(self, model_path: str) -> None:
        """Load the audio scoring model"""
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        logger.info(f"Original audio scorer model loaded from {model_path}")