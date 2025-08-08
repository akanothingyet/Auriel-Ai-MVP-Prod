"""
Cross-Content Audio Learner - Audio Intelligence System

Advanced system for learning patterns across different content types, platforms,
and genres. Enables transfer learning and cross-domain pattern recognition.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import librosa
from typing import Dict, List, Tuple, Optional, Any, Set, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import logging
from collections import defaultdict, deque
import json
import pickle
import threading
import time
import math
from sklearn.cluster import KMeans
from sklearn.manifold import TSNE
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

class ContentType(Enum):
    """Types of content for learning"""
    MUSIC = "music"
    PODCAST = "podcast"
    SPEECH = "speech"
    SOUND_EFFECT = "sound_effect"
    AMBIENT = "ambient"
    VOICEOVER = "voiceover"
    JINGLE = "jingle"
    TRANSITION = "transition"

class LearningMode(Enum):
    """Learning modes for the system"""
    SUPERVISED = "supervised"
    UNSUPERVISED = "unsupervised"
    SEMI_SUPERVISED = "semi_supervised"
    REINFORCEMENT = "reinforcement"
    TRANSFER = "transfer"

class PatternCategory(Enum):
    """Categories of learned patterns"""
    TEMPORAL = "temporal"
    SPECTRAL = "spectral"
    RHYTHMIC = "rhythmic"
    HARMONIC = "harmonic"
    TEXTURAL = "textural"
    STRUCTURAL = "structural"
    EMOTIONAL = "emotional"
    ENGAGEMENT = "engagement"

@dataclass
class ContentMetadata:
    """Metadata for content samples"""
    content_id: str
    content_type: ContentType
    platform: str
    genre: str
    mood: str
    language: str
    duration: float
    engagement_metrics: Dict[str, float]
    performance_metrics: Dict[str, float]
    timestamp: datetime
    creator_id: str = "unknown"
    tags: List[str] = field(default_factory=list)

@dataclass
class LearningPattern:
    """Learned pattern representation"""
    pattern_id: str
    pattern_category: PatternCategory
    feature_vector: np.ndarray
    confidence_score: float
    content_types: Set[ContentType]
    platforms: Set[str]
    performance_correlation: float
    discovery_timestamp: datetime
    usage_count: int
    effectiveness_score: float
    related_patterns: List[str] = field(default_factory=list)

@dataclass
class CrossDomainInsight:
    """Insights discovered across different domains"""
    insight_id: str
    source_domains: List[str]
    target_domains: List[str]
    pattern_transfer_success: float
    adaptation_requirements: List[str]
    performance_impact: float
    confidence_level: float
    discovered_at: datetime

@dataclass
class LearningResult:
    """Result of learning process"""
    patterns_discovered: int
    patterns_refined: int
    cross_domain_insights: List[CrossDomainInsight]
    learning_accuracy: float
    convergence_time: float
    model_improvements: Dict[str, float]
    next_learning_targets: List[str]

class MultiDomainEncoder(nn.Module):
    """Neural network for encoding audio across multiple domains"""
    
    def __init__(self, input_size: int = 512, embedding_size: int = 256):
        super().__init__()
        
        # Domain-specific encoders
        self.music_encoder = nn.Sequential(
            nn.Linear(input_size, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU()
        )
        
        self.speech_encoder = nn.Sequential(
            nn.Linear(input_size, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU()
        )
        
        self.general_encoder = nn.Sequential(
            nn.Linear(input_size, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU()
        )
        
        # Fusion layer
        self.fusion_layer = nn.Sequential(
            nn.Linear(384, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, embedding_size),
            nn.Tanh()
        )
        
        # Pattern classification head
        self.pattern_classifier = nn.Sequential(
            nn.Linear(embedding_size, 128),
            nn.ReLU(),
            nn.Linear(128, len(PatternCategory)),
            nn.Sigmoid()
        )
        
        # Cross-domain compatibility predictor
        self.compatibility_predictor = nn.Sequential(
            nn.Linear(embedding_size * 2, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
    
    def forward(self, features: torch.Tensor, content_type: torch.Tensor) -> torch.Tensor:
        # Encode with different domain encoders
        music_encoding = self.music_encoder(features)
        speech_encoding = self.speech_encoder(features)
        general_encoding = self.general_encoder(features)
        
        # Fuse encodings
        fused = torch.cat([music_encoding, speech_encoding, general_encoding], dim=1)
        embedding = self.fusion_layer(fused)
        
        return embedding
    
    def classify_patterns(self, embedding: torch.Tensor) -> torch.Tensor:
        return self.pattern_classifier(embedding)
    
    def predict_compatibility(self, emb1: torch.Tensor, emb2: torch.Tensor) -> torch.Tensor:
        combined = torch.cat([emb1, emb2], dim=1)
        return self.compatibility_predictor(combined)

class PatternDiscoveryEngine(nn.Module):
    """Engine for discovering new patterns in audio content"""
    
    def __init__(self, embedding_size: int = 256, hidden_size: int = 512):
        super().__init__()
        
        # Variational autoencoder for pattern discovery
        self.encoder = nn.Sequential(
            nn.Linear(embedding_size, hidden_size),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU()
        )
        
        # Mean and variance for VAE
        self.mu_layer = nn.Linear(hidden_size // 2, 64)
        self.logvar_layer = nn.Linear(hidden_size // 2, 64)
        
        # Decoder
        self.decoder = nn.Sequential(
            nn.Linear(64, hidden_size // 2),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_size // 2, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, embedding_size)
        )
        
        # Novelty detector
        self.novelty_detector = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def encode(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        h = self.encoder(x)
        mu = self.mu_layer(h)
        logvar = self.logvar_layer(h)
        return mu, logvar
    
    def reparameterize(self, mu: torch.Tensor, logvar: torch.Tensor) -> torch.Tensor:
        std = torch.exp(0.5 * logvar)
        eps = torch.randn_like(std)
        return mu + eps * std
    
    def decode(self, z: torch.Tensor) -> torch.Tensor:
        return self.decoder(z)
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        mu, logvar = self.encode(x)
        z = self.reparameterize(mu, logvar)
        reconstruction = self.decode(z)
        novelty_score = self.novelty_detector(z)
        return reconstruction, mu, logvar, novelty_score

class CrossContentAudioLearner:
    """Advanced cross-content audio learning system"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.encoder = MultiDomainEncoder()
        self.pattern_engine = PatternDiscoveryEngine()
        self.optimizer_encoder = optim.Adam(self.encoder.parameters(), lr=1e-4)
        self.optimizer_pattern = optim.Adam(self.pattern_engine.parameters(), lr=1e-4)
        
        # Learning state
        self.learned_patterns: Dict[str, LearningPattern] = {}
        self.content_embeddings: Dict[str, np.ndarray] = {}
        self.cross_domain_insights: List[CrossDomainInsight] = []
        self.learning_history: deque = deque(maxlen=10000)
        
        # Pattern clusters
        self.pattern_clusters: Dict[PatternCategory, KMeans] = {}
        self.cluster_centers: Dict[PatternCategory, np.ndarray] = {}
        
        # Performance tracking
        self.performance_metrics = {
            'total_patterns_learned': 0,
            'cross_domain_transfers': 0,
            'learning_accuracy': 0.0,
            'pattern_effectiveness': 0.0,
            'convergence_rate': 0.0
        }
        
        # Content type mappings
        self.content_type_mappings = {
            ContentType.MUSIC: 0,
            ContentType.PODCAST: 1,
            ContentType.SPEECH: 2,
            ContentType.SOUND_EFFECT: 3,
            ContentType.AMBIENT: 4,
            ContentType.VOICEOVER: 5,
            ContentType.JINGLE: 6,
            ContentType.TRANSITION: 7
        }
        
        # Learning parameters
        self.learning_rate = 1e-4
        self.batch_size = 32
        self.pattern_similarity_threshold = 0.85
        self.novelty_threshold = 0.7
        self.min_pattern_confidence = 0.6
        
        # Initialize clustering models
        self._initialize_clustering()
        
        if model_path:
            self.load_models(model_path)
    
    def _initialize_clustering(self):
        """Initialize clustering models for different pattern categories"""
        for category in PatternCategory:
            self.pattern_clusters[category] = KMeans(
                n_clusters=10,  # Start with 10 clusters per category
                random_state=42,
                n_init=10
            )
    
    def learn_from_content(self, audio_data: np.ndarray,
                          sample_rate: int,
                          metadata: ContentMetadata,
                          learning_mode: LearningMode = LearningMode.UNSUPERVISED) -> LearningResult:
        """
        Learn patterns from new content
        
        Args:
            audio_data: Input audio data
            sample_rate: Sample rate
            metadata: Content metadata
            learning_mode: Learning mode to use
            
        Returns:
            LearningResult with learning outcomes
        """
        start_time = datetime.now()
        
        try:
            # Extract features
            features = self._extract_learning_features(audio_data, sample_rate)
            
            # Generate embeddings
            embedding = self._generate_content_embedding(features, metadata)
            
            # Store embedding
            self.content_embeddings[metadata.content_id] = embedding
            
            # Discover new patterns
            discovered_patterns = self._discover_patterns(embedding, metadata, learning_mode)
            
            # Refine existing patterns
            refined_patterns = self._refine_existing_patterns(embedding, metadata)
            
            # Identify cross-domain insights
            cross_insights = self._identify_cross_domain_insights(embedding, metadata)
            
            # Update models
            model_improvements = self._update_models(features, embedding, metadata, learning_mode)
            
            # Calculate learning accuracy
            learning_accuracy = self._calculate_learning_accuracy(discovered_patterns, refined_patterns)
            
            # Identify next learning targets
            next_targets = self._identify_learning_targets()
            
            convergence_time = (datetime.now() - start_time).total_seconds()
            
            # Record learning session
            self._record_learning_session(metadata, discovered_patterns, convergence_time)
            
            return LearningResult(
                patterns_discovered=len(discovered_patterns),
                patterns_refined=len(refined_patterns),
                cross_domain_insights=cross_insights,
                learning_accuracy=learning_accuracy,
                convergence_time=convergence_time,
                model_improvements=model_improvements,
                next_learning_targets=next_targets
            )
            
        except Exception as e:
            logger.error(f"Error in cross-content learning: {e}")
            raise
    
    def _extract_learning_features(self, audio_data: np.ndarray, 
                                 sample_rate: int) -> Dict[str, Any]:
        """Extract comprehensive features for learning"""
        try:
            features = {}
            
            # Basic audio properties
            duration = len(audio_data) / sample_rate
            rms_energy = np.sqrt(np.mean(audio_data**2))
            peak_amplitude = np.max(np.abs(audio_data))
            
            features.update({
                'duration': duration,
                'rms_energy': float(rms_energy),
                'peak_amplitude': float(peak_amplitude)
            })
            
            # Advanced spectral analysis
            stft = librosa.stft(audio_data, hop_length=512)
            magnitude = np.abs(stft)
            
            # Multi-scale spectral features
            mfccs = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=20)
            chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
            spectral_contrast = librosa.feature.spectral_contrast(y=audio_data, sr=sample_rate)
            tonnetz = librosa.feature.tonnetz(y=audio_data, sr=sample_rate)
            
            features.update({
                'mfcc_mean': np.mean(mfccs, axis=1),
                'mfcc_var': np.var(mfccs, axis=1),
                'chroma_mean': np.mean(chroma, axis=1),
                'chroma_var': np.var(chroma, axis=1),
                'spectral_contrast_mean': np.mean(spectral_contrast, axis=1),
                'tonnetz_mean': np.mean(tonnetz, axis=1)
            })
            
            # Temporal dynamics
            onset_strength = librosa.onset.onset_strength(y=audio_data, sr=sample_rate)
            tempo, beats = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            
            features.update({
                'tempo': float(tempo),
                'onset_strength_mean': float(np.mean(onset_strength)),
                'onset_strength_var': float(np.var(onset_strength)),
                'beat_count': len(beats)
            })
            
            # Harmonic content
            harmonic, percussive = librosa.effects.hpss(audio_data)
            harmonic_ratio = np.sum(harmonic**2) / np.sum(audio_data**2)
            
            features.update({
                'harmonic_ratio': float(harmonic_ratio),
                'percussive_ratio': 1.0 - float(harmonic_ratio)
            })
            
            # Spectral features
            spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate)
            zero_crossing_rate = librosa.feature.zero_crossing_rate(audio_data)
            
            features.update({
                'spectral_centroid_mean': float(np.mean(spectral_centroid)),
                'spectral_centroid_var': float(np.var(spectral_centroid)),
                'spectral_rolloff_mean': float(np.mean(spectral_rolloff)),
                'spectral_bandwidth_mean': float(np.mean(spectral_bandwidth)),
                'zero_crossing_rate_mean': float(np.mean(zero_crossing_rate))
            })
            
            # Rhythmic patterns
            tempogram = librosa.feature.tempogram(y=audio_data, sr=sample_rate)
            features['tempogram_mean'] = np.mean(tempogram, axis=1)
            
            # Energy distribution
            frame_energy = np.sum(magnitude**2, axis=0)
            energy_entropy = self._calculate_entropy(frame_energy)
            features['energy_entropy'] = float(energy_entropy)
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting learning features: {e}")
            return {}
    
    def _calculate_entropy(self, signal: np.ndarray) -> float:
        """Calculate entropy of signal"""
        try:
            # Normalize signal
            signal = signal / (np.sum(signal) + 1e-10)
            # Calculate entropy
            entropy = -np.sum(signal * np.log(signal + 1e-10))
            return float(entropy)
        except:
            return 0.0
    
    def _generate_content_embedding(self, features: Dict[str, Any], 
                                  metadata: ContentMetadata) -> np.ndarray:
        """Generate embedding for content using multi-domain encoder"""
        try:
            # Prepare feature vector
            feature_vector = self._prepare_feature_vector(features)
            
            # Prepare content type encoding
            content_type_idx = self.content_type_mappings[metadata.content_type]
            content_type_tensor = torch.zeros(len(ContentType))
            content_type_tensor[content_type_idx] = 1.0
            
            # Generate embedding
            feature_tensor = torch.tensor(feature_vector, dtype=torch.float32).unsqueeze(0)
            content_type_tensor = content_type_tensor.unsqueeze(0)
            
            with torch.no_grad():
                embedding = self.encoder(feature_tensor, content_type_tensor)
                return embedding.cpu().numpy().flatten()
                
        except Exception as e:
            logger.error(f"Error generating content embedding: {e}")
            return np.random.normal(0, 0.1, 256)  # Fallback random embedding
    
    def _prepare_feature_vector(self, features: Dict[str, Any]) -> np.ndarray:
        """Prepare feature vector for neural network"""
        try:
            feature_list = []
            
            # Basic features
            feature_list.extend([
                features.get('duration', 0) / 300.0,  # Normalize to 5 minutes
                features.get('rms_energy', 0),
                features.get('peak_amplitude', 0),
                features.get('harmonic_ratio', 0),
                features.get('tempo', 120) / 200.0,  # Normalize tempo
                features.get('energy_entropy', 0)
            ])
            
            # MFCC features
            mfcc_mean = features.get('mfcc_mean', np.zeros(20))
            mfcc_var = features.get('mfcc_var', np.zeros(20))
            feature_list.extend(mfcc_mean.tolist())
            feature_list.extend(mfcc_var.tolist())
            
            # Chroma features
            chroma_mean = features.get('chroma_mean', np.zeros(12))
            feature_list.extend(chroma_mean.tolist())
            
            # Spectral contrast
            spectral_contrast = features.get('spectral_contrast_mean', np.zeros(7))
            feature_list.extend(spectral_contrast.tolist())
            
            # Tonnetz features
            tonnetz = features.get('tonnetz_mean', np.zeros(6))
            feature_list.extend(tonnetz.tolist())
            
            # Tempogram features (sample first 20)
            tempogram = features.get('tempogram_mean', np.zeros(384))
            feature_list.extend(tempogram[:20].tolist())
            
            # Pad or truncate to expected size
            target_size = 512
            if len(feature_list) > target_size:
                feature_list = feature_list[:target_size]
            elif len(feature_list) < target_size:
                feature_list.extend([0.0] * (target_size - len(feature_list)))
            
            return np.array(feature_list, dtype=np.float32)
            
        except Exception as e:
            logger.error(f"Error preparing feature vector: {e}")
            return np.zeros(512, dtype=np.float32)
    
    def _discover_patterns(self, embedding: np.ndarray, 
                         metadata: ContentMetadata,
                         learning_mode: LearningMode) -> List[LearningPattern]:
        """Discover new patterns from content embedding"""
        try:
            discovered_patterns = []
            
            # Use pattern discovery engine to find novel patterns
            embedding_tensor = torch.tensor(embedding, dtype=torch.float32).unsqueeze(0)
            
            with torch.no_grad():
                reconstruction, mu, logvar, novelty_score = self.pattern_engine(embedding_tensor)
                
                # Check if this represents a novel pattern
                if float(novelty_score) > self.novelty_threshold:
                    # Classify the pattern
                    pattern_categories = self.encoder.classify_patterns(embedding_tensor)
                    
                    # Create patterns for high-confidence categories
                    for i, category in enumerate(PatternCategory):
                        confidence = float(pattern_categories[0][i])
                        
                        if confidence > self.min_pattern_confidence:
                            pattern = self._create_learning_pattern(
                                embedding, category, confidence, metadata
                            )
                            discovered_patterns.append(pattern)
                            self.learned_patterns[pattern.pattern_id] = pattern
            
            return discovered_patterns
            
        except Exception as e:
            logger.error(f"Error discovering patterns: {e}")
            return []
    
    def _create_learning_pattern(self, embedding: np.ndarray,
                               category: PatternCategory,
                               confidence: float,
                               metadata: ContentMetadata) -> LearningPattern:
        """Create a new learning pattern"""
        pattern_id = f"{category.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(embedding.tobytes()) % 10000}"
        
        # Calculate performance correlation from metadata
        performance_correlation = np.mean(list(metadata.performance_metrics.values())) if metadata.performance_metrics else 0.5
        
        return LearningPattern(
            pattern_id=pattern_id,
            pattern_category=category,
            feature_vector=embedding,
            confidence_score=confidence,
            content_types={metadata.content_type},
            platforms={metadata.platform},
            performance_correlation=performance_correlation,
            discovery_timestamp=datetime.now(),
            usage_count=1,
            effectiveness_score=performance_correlation  # Initial estimate
        )
    
    def _refine_existing_patterns(self, embedding: np.ndarray,
                                metadata: ContentMetadata) -> List[str]:
        """Refine existing patterns with new data"""
        refined_patterns = []
        
        try:
            # Find similar existing patterns
            for pattern_id, pattern in self.learned_patterns.items():
                similarity = cosine_similarity([embedding], [pattern.feature_vector])[0][0]
                
                if similarity > self.pattern_similarity_threshold:
                    # Update pattern with new information
                    self._update_pattern(pattern, embedding, metadata, similarity)
                    refined_patterns.append(pattern_id)
            
            return refined_patterns
            
        except Exception as e:
            logger.error(f"Error refining existing patterns: {e}")
            return []
    
    def _update_pattern(self, pattern: LearningPattern, 
                       new_embedding: np.ndarray,
                       metadata: ContentMetadata,
                       similarity: float):
        """Update existing pattern with new data"""
        try:
            # Update feature vector (weighted average)
            weight = min(0.3, 1.0 / pattern.usage_count)  # Decay weight over time
            pattern.feature_vector = (1 - weight) * pattern.feature_vector + weight * new_embedding
            
            # Update metadata
            pattern.content_types.add(metadata.content_type)
            pattern.platforms.add(metadata.platform)
            pattern.usage_count += 1
            
            # Update performance correlation
            if metadata.performance_metrics:
                new_performance = np.mean(list(metadata.performance_metrics.values()))
                pattern.performance_correlation = (
                    pattern.performance_correlation * 0.8 + new_performance * 0.2
                )
            
            # Update effectiveness score
            pattern.effectiveness_score = (
                pattern.effectiveness_score * 0.9 + 
                (similarity * pattern.performance_correlation) * 0.1
            )
            
        except Exception as e:
            logger.error(f"Error updating pattern: {e}")
    
    def _identify_cross_domain_insights(self, embedding: np.ndarray,
                                      metadata: ContentMetadata) -> List[CrossDomainInsight]:
        """Identify insights that transfer across domains"""
        insights = []
        
        try:
            # Look for patterns that work across different content types
            cross_type_patterns = [
                pattern for pattern in self.learned_patterns.values()
                if len(pattern.content_types) > 1 and pattern.effectiveness_score > 0.7
            ]
            
            for pattern in cross_type_patterns:
                # Calculate compatibility with current content
                embedding_tensor = torch.tensor(embedding, dtype=torch.float32).unsqueeze(0)
                pattern_tensor = torch.tensor(pattern.feature_vector, dtype=torch.float32).unsqueeze(0)
                
                with torch.no_grad():
                    compatibility = self.encoder.predict_compatibility(embedding_tensor, pattern_tensor)
                    
                    if float(compatibility) > 0.8:
                        insight = CrossDomainInsight(
                            insight_id=f"insight_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{pattern.pattern_id}",
                            source_domains=list(pattern.content_types),
                            target_domains=[metadata.content_type.value],
                            pattern_transfer_success=float(compatibility),
                            adaptation_requirements=self._generate_adaptation_requirements(pattern, metadata),
                            performance_impact=pattern.effectiveness_score,
                            confidence_level=pattern.confidence_score * float(compatibility),
                            discovered_at=datetime.now()
                        )
                        insights.append(insight)
            
            return insights
            
        except Exception as e:
            logger.error(f"Error identifying cross-domain insights: {e}")
            return []
    
    def _generate_adaptation_requirements(self, pattern: LearningPattern,
                                        metadata: ContentMetadata) -> List[str]:
        """Generate requirements for adapting pattern to new domain"""
        requirements = []
        
        # Content type specific adaptations
        if metadata.content_type == ContentType.SPEECH and ContentType.MUSIC in pattern.content_types:
            requirements.extend([
                "Reduce harmonic complexity",
                "Emphasize clarity and intelligibility",
                "Adjust dynamic range for speech"
            ])
        elif metadata.content_type == ContentType.MUSIC and ContentType.SPEECH in pattern.content_types:
            requirements.extend([
                "Enhance harmonic content",
                "Add rhythmic elements",
                "Increase dynamic variation"
            ])
        
        # Platform specific adaptations
        if metadata.platform != list(pattern.platforms)[0]:
            requirements.append(f"Adapt for {metadata.platform} platform requirements")
        
        return requirements
    
    def _update_models(self, features: Dict[str, Any],
                      embedding: np.ndarray,
                      metadata: ContentMetadata,
                      learning_mode: LearningMode) -> Dict[str, float]:
        """Update neural network models with new data"""
        improvements = {}
        
        try:
            if learning_mode in [LearningMode.SUPERVISED, LearningMode.SEMI_SUPERVISED]:
                # Supervised learning updates
                improvements.update(self._supervised_update(features, embedding, metadata))
            
            if learning_mode in [LearningMode.UNSUPERVISED, LearningMode.SEMI_SUPERVISED]:
                # Unsupervised learning updates
                improvements.update(self._unsupervised_update(embedding, metadata))
            
            if learning_mode == LearningMode.REINFORCEMENT:
                # Reinforcement learning updates
                improvements.update(self._reinforcement_update(embedding, metadata))
            
            return improvements
            
        except Exception as e:
            logger.error(f"Error updating models: {e}")
            return {}
    
    def _supervised_update(self, features: Dict[str, Any],
                          embedding: np.ndarray,
                          metadata: ContentMetadata) -> Dict[str, float]:
        """Perform supervised learning update"""
        try:
            # Prepare training data
            feature_vector = self._prepare_feature_vector(features)
            feature_tensor = torch.tensor(feature_vector, dtype=torch.float32).unsqueeze(0)
            
            content_type_idx = self.content_type_mappings[metadata.content_type]
            content_type_tensor = torch.zeros(len(ContentType))
            content_type_tensor[content_type_idx] = 1.0
            content_type_tensor = content_type_tensor.unsqueeze(0)
            
            # Forward pass
            predicted_embedding = self.encoder(feature_tensor, content_type_tensor)
            target_embedding = torch.tensor(embedding, dtype=torch.float32).unsqueeze(0)
            
            # Calculate loss
            loss = nn.MSELoss()(predicted_embedding, target_embedding)
            
            # Backward pass
            self.optimizer_encoder.zero_grad()
            loss.backward()
            self.optimizer_encoder.step()
            
            return {'supervised_loss_improvement': float(loss.item())}
            
        except Exception as e:
            logger.error(f"Error in supervised update: {e}")
            return {}
    
    def _unsupervised_update(self, embedding: np.ndarray,
                           metadata: ContentMetadata) -> Dict[str, float]:
        """Perform unsupervised learning update"""
        try:
            # VAE training for pattern discovery
            embedding_tensor = torch.tensor(embedding, dtype=torch.float32).unsqueeze(0)
            
            reconstruction, mu, logvar, novelty_score = self.pattern_engine(embedding_tensor)
            
            # Calculate VAE loss
            recon_loss = nn.MSELoss()(reconstruction, embedding_tensor)
            kld_loss = -0.5 * torch.sum(1 + logvar - mu.pow(2) - logvar.exp())
            vae_loss = recon_loss + 0.1 * kld_loss
            
            # Update pattern discovery engine
            self.optimizer_pattern.zero_grad()
            vae_loss.backward()
            self.optimizer_pattern.step()
            
            return {
                'unsupervised_recon_loss': float(recon_loss.item()),
                'unsupervised_kld_loss': float(kld_loss.item())
            }
            
        except Exception as e:
            logger.error(f"Error in unsupervised update: {e}")
            return {}
    
    def _reinforcement_update(self, embedding: np.ndarray,
                            metadata: ContentMetadata) -> Dict[str, float]:
        """Perform reinforcement learning update based on performance feedback"""
        try:
            # Use performance metrics as reward signal
            if metadata.performance_metrics:
                reward = np.mean(list(metadata.performance_metrics.values()))
                
                # Find most similar pattern and update its effectiveness
                best_similarity = 0
                best_pattern = None
                
                for pattern in self.learned_patterns.values():
                    similarity = cosine_similarity([embedding], [pattern.feature_vector])[0][0]
                    if similarity > best_similarity:
                        best_similarity = similarity
                        best_pattern = pattern
                
                if best_pattern and best_similarity > 0.7:
                    # Update effectiveness score based on reward
                    learning_rate = 0.1
                    best_pattern.effectiveness_score = (
                        best_pattern.effectiveness_score * (1 - learning_rate) +
                        reward * learning_rate
                    )
                
                return {'reinforcement_reward': reward}
            
            return {}
            
        except Exception as e:
            logger.error(f"Error in reinforcement update: {e}")
            return {}
    
    def _calculate_learning_accuracy(self, discovered_patterns: List[LearningPattern],
                                   refined_patterns: List[str]) -> float:
        """Calculate learning accuracy based on pattern quality"""
        try:
            if not discovered_patterns and not refined_patterns:
                return 0.0
            
            # Score based on pattern confidence and effectiveness
            total_score = 0
            count = 0
            
            for pattern in discovered_patterns:
                total_score += pattern.confidence_score * pattern.effectiveness_score
                count += 1
            
            for pattern_id in refined_patterns:
                if pattern_id in self.learned_patterns:
                    pattern = self.learned_patterns[pattern_id]
                    total_score += pattern.confidence_score * pattern.effectiveness_score
                    count += 1
            
            return total_score / count if count > 0 else 0.0
            
        except Exception as e:
            logger.error(f"Error calculating learning accuracy: {e}")
            return 0.0
    
    def _identify_learning_targets(self) -> List[str]:
        """Identify areas that need more learning"""
        targets = []
        
        try:
            # Content types with few patterns
            content_type_counts = defaultdict(int)
            for pattern in self.learned_patterns.values():
                for content_type in pattern.content_types:
                    content_type_counts[content_type.value] += 1
            
            # Find underrepresented content types
            for content_type in ContentType:
                if content_type_counts[content_type.value] < 5:  # Threshold
                    targets.append(f"Need more {content_type.value} content")
            
            # Pattern categories with low effectiveness
            category_effectiveness = defaultdict(list)
            for pattern in self.learned_patterns.values():
                category_effectiveness[pattern.pattern_category.value].append(pattern.effectiveness_score)
            
            for category, scores in category_effectiveness.items():
                if scores and np.mean(scores) < 0.6:
                    targets.append(f"Improve {category} pattern effectiveness")
            
            return targets[:5]  # Return top 5 targets
            
        except Exception as e:
            logger.error(f"Error identifying learning targets: {e}")
            return []
    
    def _record_learning_session(self, metadata: ContentMetadata,
                                discovered_patterns: List[LearningPattern],
                                convergence_time: float):
        """Record learning session for tracking"""
        session_record = {
            'content_id': metadata.content_id,
            'content_type': metadata.content_type.value,
            'platform': metadata.platform,
            'timestamp': datetime.now(),
            'patterns_discovered': len(discovered_patterns),
            'convergence_time': convergence_time,
            'performance_metrics': metadata.performance_metrics
        }
        
        self.learning_history.append(session_record)
        self._update_performance_metrics()
    
    def _update_performance_metrics(self):
        """Update overall performance metrics"""
        if not self.learning_history:
            return
        
        recent_sessions = list(self.learning_history)[-100:]  # Last 100 sessions
        
        total_patterns = sum(s['patterns_discovered'] for s in recent_sessions)
        avg_convergence = np.mean([s['convergence_time'] for s in recent_sessions])
        
        # Calculate average effectiveness of all patterns
        if self.learned_patterns:
            avg_effectiveness = np.mean([p.effectiveness_score for p in self.learned_patterns.values()])
        else:
            avg_effectiveness = 0.0
        
        self.performance_metrics.update({
            'total_patterns_learned': len(self.learned_patterns),
            'learning_accuracy': avg_effectiveness,
            'pattern_effectiveness': avg_effectiveness,
            'convergence_rate': 1.0 / avg_convergence if avg_convergence > 0 else 0
        })
    
    def transfer_patterns(self, source_domain: str, target_domain: str,
                         adaptation_strategy: str = 'conservative') -> Dict[str, Any]:
        """Transfer learned patterns between domains"""
        try:
            # Find patterns from source domain
            source_patterns = [
                pattern for pattern in self.learned_patterns.values()
                if source_domain in [ct.value for ct in pattern.content_types]
                and pattern.effectiveness_score > 0.6
            ]
            
            if not source_patterns:
                return {'transferred_patterns': 0, 'success_rate': 0.0}
            
            successful_transfers = 0
            transfer_results = []
            
            for pattern in source_patterns:
                # Evaluate transfer potential
                transfer_potential = self._evaluate_transfer_potential(
                    pattern, target_domain, adaptation_strategy
                )
                
                if transfer_potential > 0.7:
                    # Create adapted pattern for target domain
                    adapted_pattern = self._adapt_pattern_for_domain(
                        pattern, target_domain, adaptation_strategy
                    )
                    
                    if adapted_pattern:
                        self.learned_patterns[adapted_pattern.pattern_id] = adapted_pattern
                        successful_transfers += 1
                        transfer_results.append({
                            'source_pattern': pattern.pattern_id,
                            'adapted_pattern': adapted_pattern.pattern_id,
                            'transfer_potential': transfer_potential
                        })
            
            success_rate = successful_transfers / len(source_patterns)
            
            return {
                'transferred_patterns': successful_transfers,
                'success_rate': success_rate,
                'transfer_results': transfer_results
            }
            
        except Exception as e:
            logger.error(f"Error transferring patterns: {e}")
            return {'transferred_patterns': 0, 'success_rate': 0.0}
    
    def _evaluate_transfer_potential(self, pattern: LearningPattern,
                                   target_domain: str,
                                   strategy: str) -> float:
        """Evaluate potential for transferring pattern to target domain"""
        try:
            base_potential = pattern.effectiveness_score * pattern.confidence_score
            
            # Adjust based on domain similarity
            domain_similarity = self._calculate_domain_similarity(
                list(pattern.content_types)[0].value, target_domain
            )
            
            # Adjust based on strategy
            strategy_multiplier = {
                'conservative': 0.7,
                'moderate': 1.0,
                'aggressive': 1.3
            }.get(strategy, 1.0)
            
            transfer_potential = base_potential * domain_similarity * strategy_multiplier
            
            return min(1.0, transfer_potential)
            
        except Exception as e:
            logger.error(f"Error evaluating transfer potential: {e}")
            return 0.0
    
    def _calculate_domain_similarity(self, source_domain: str, target_domain: str) -> float:
        """Calculate similarity between domains"""
        # Simplified domain similarity matrix
        similarity_matrix = {
            ('music', 'jingle'): 0.8,
            ('music', 'ambient'): 0.7,
            ('speech', 'podcast'): 0.9,
            ('speech', 'voiceover'): 0.8,
            ('sound_effect', 'transition'): 0.7,
            ('podcast', 'voiceover'): 0.6
        }
        
        # Check both directions
        similarity = similarity_matrix.get((source_domain, target_domain), 
                                         similarity_matrix.get((target_domain, source_domain), 0.3))
        
        return similarity
    
    def _adapt_pattern_for_domain(self, pattern: LearningPattern,
                                target_domain: str,
                                strategy: str) -> Optional[LearningPattern]:
        """Adapt pattern for target domain"""
        try:
            # Create adapted pattern
            adapted_id = f"{pattern.pattern_id}_adapted_{target_domain}"
            
            # Modify feature vector based on domain requirements
            adapted_features = self._adapt_feature_vector(
                pattern.feature_vector, target_domain, strategy
            )
            
            # Create new pattern
            adapted_pattern = LearningPattern(
                pattern_id=adapted_id,
                pattern_category=pattern.pattern_category,
                feature_vector=adapted_features,
                confidence_score=pattern.confidence_score * 0.8,  # Reduce confidence for adapted pattern
                content_types={ContentType(target_domain)},
                platforms=pattern.platforms.copy(),
                performance_correlation=pattern.performance_correlation * 0.9,
                discovery_timestamp=datetime.now(),
                usage_count=0,
                effectiveness_score=pattern.effectiveness_score * 0.8,
                related_patterns=[pattern.pattern_id]
            )
            
            return adapted_pattern
            
        except Exception as e:
            logger.error(f"Error adapting pattern for domain: {e}")
            return None
    
    def _adapt_feature_vector(self, features: np.ndarray,
                            target_domain: str,
                            strategy: str) -> np.ndarray:
        """Adapt feature vector for target domain"""
        adapted_features = features.copy()
        
        # Domain-specific adaptations
        if target_domain == 'speech':
            # Reduce harmonic complexity, emphasize spectral clarity
            adapted_features[:40] *= 0.7  # Reduce MFCC variance
            adapted_features[40:52] *= 1.2  # Enhance chroma clarity
        elif target_domain == 'music':
            # Enhance harmonic content
            adapted_features[40:52] *= 1.3  # Boost chroma features
            adapted_features[59:66] *= 1.2  # Boost tonnetz features
        
        # Strategy-specific modifications
        if strategy == 'aggressive':
            # Apply stronger adaptations
            adaptation_strength = 1.5
        elif strategy == 'conservative':
            # Apply gentler adaptations
            adaptation_strength = 0.7
        else:
            adaptation_strength = 1.0
        
        # Apply strategy multiplier to non-MFCC features
        adapted_features[52:] *= adaptation_strength
        
        return adapted_features
    
    def get_learning_insights(self, time_window: timedelta = timedelta(days=7)) -> Dict[str, Any]:
        """Get insights from recent learning"""
        cutoff_time = datetime.now() - time_window
        
        recent_sessions = [
            s for s in self.learning_history 
            if s['timestamp'] > cutoff_time
        ]
        
        if not recent_sessions:
            return {'total_sessions': 0}
        
        # Content type distribution
        content_type_dist = Counter(s['content_type'] for s in recent_sessions)
        
        # Platform distribution
        platform_dist = Counter(s['platform'] for s in recent_sessions)
        
        # Pattern category distribution
        category_dist = Counter(p.pattern_category.value for p in self.learned_patterns.values())
        
        # Cross-domain success rate
        cross_domain_patterns = [
            p for p in self.learned_patterns.values() 
            if len(p.content_types) > 1
        ]
        cross_domain_rate = len(cross_domain_patterns) / len(self.learned_patterns) if self.learned_patterns else 0
        
        return {
            'total_sessions': len(recent_sessions),
            'total_patterns_learned': len(self.learned_patterns),
            'content_type_distribution': dict(content_type_dist),
            'platform_distribution': dict(platform_dist),
            'pattern_category_distribution': dict(category_dist),
            'cross_domain_success_rate': cross_domain_rate,
            'average_pattern_effectiveness': np.mean([p.effectiveness_score for p in self.learned_patterns.values()]) if self.learned_patterns else 0,
            'recent_insights': len([i for i in self.cross_domain_insights if i.discovered_at > cutoff_time]),
            'performance_metrics': self.performance_metrics.copy()
        }
    
    def get_pattern_recommendations(self, content_type: ContentType,
                                  platform: str,
                                  performance_threshold: float = 0.7) -> List[Dict[str, Any]]:
        """Get pattern recommendations for specific content and platform"""
        try:
            # Find relevant patterns
            relevant_patterns = [
                pattern for pattern in self.learned_patterns.values()
                if (content_type in pattern.content_types or len(pattern.content_types & {content_type}) > 0)
                and (platform in pattern.platforms or len(pattern.platforms) == 0)
                and pattern.effectiveness_score >= performance_threshold
            ]
            
            # Sort by effectiveness
            relevant_patterns.sort(key=lambda p: p.effectiveness_score, reverse=True)
            
            recommendations = []
            for pattern in relevant_patterns[:10]:  # Top 10
                recommendations.append({
                    'pattern_id': pattern.pattern_id,
                    'category': pattern.pattern_category.value,
                    'effectiveness_score': pattern.effectiveness_score,
                    'confidence_score': pattern.confidence_score,
                    'usage_count': pattern.usage_count,
                    'content_types': [ct.value for ct in pattern.content_types],
                    'platforms': list(pattern.platforms),
                    'performance_correlation': pattern.performance_correlation,
                    'discovery_date': pattern.discovery_timestamp.isoformat()
                })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error getting pattern recommendations: {e}")
            return []
    
    def save_models(self, model_path: str) -> None:
        """Save all models and learned patterns"""
        try:
            save_dict = {
                'encoder_state': self.encoder.state_dict(),
                'pattern_engine_state': self.pattern_engine.state_dict(),
                'learned_patterns': {
                    pid: {
                        'pattern_id': p.pattern_id,
                        'pattern_category': p.pattern_category.value,
                        'feature_vector': p.feature_vector.tolist(),
                        'confidence_score': p.confidence_score,
                        'content_types': [ct.value for ct in p.content_types],
                        'platforms': list(p.platforms),
                        'performance_correlation': p.performance_correlation,
                        'discovery_timestamp': p.discovery_timestamp.isoformat(),
                        'usage_count': p.usage_count,
                        'effectiveness_score': p.effectiveness_score,
                        'related_patterns': p.related_patterns
                    } for pid, p in self.learned_patterns.items()
                },
                'performance_metrics': self.performance_metrics
            }
            
            torch.save(save_dict, model_path)
            logger.info(f"Cross-content audio learner saved to {model_path}")
            
        except Exception as e:
            logger.error(f"Error saving models: {e}")
    
    def load_models(self, model_path: str) -> None:
        """Load all models and learned patterns"""
        try:
            save_dict = torch.load(model_path)
            
            # Load model states
            self.encoder.load_state_dict(save_dict['encoder_state'])
            self.pattern_engine.load_state_dict(save_dict['pattern_engine_state'])
            
            # Load learned patterns
            self.learned_patterns = {}
            for pid, pattern_data in save_dict['learned_patterns'].items():
                pattern = LearningPattern(
                    pattern_id=pattern_data['pattern_id'],
                    pattern_category=PatternCategory(pattern_data['pattern_category']),
                    feature_vector=np.array(pattern_data['feature_vector']),
                    confidence_score=pattern_data['confidence_score'],
                    content_types={ContentType(ct) for ct in pattern_data['content_types']},
                    platforms=set(pattern_data['platforms']),
                    performance_correlation=pattern_data['performance_correlation'],
                    discovery_timestamp=datetime.fromisoformat(pattern_data['discovery_timestamp']),
                    usage_count=pattern_data['usage_count'],
                    effectiveness_score=pattern_data['effectiveness_score'],
                    related_patterns=pattern_data['related_patterns']
                )
                self.learned_patterns[pid] = pattern
            
            # Load performance metrics
            self.performance_metrics = save_dict['performance_metrics']
            
            logger.info(f"Cross-content audio learner loaded from {model_path}")
            
        except Exception as e:
            logger.error(f"Error loading models: {e}")