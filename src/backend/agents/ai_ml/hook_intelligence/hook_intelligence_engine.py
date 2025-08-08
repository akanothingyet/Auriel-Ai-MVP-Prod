"""
Hook Intelligence Engine
========================

Detects compelling opening moments for maximum retention using advanced attention models,
psychological engagement patterns, and viral content analysis. Focuses on the critical
first 3-7 seconds that determine video success.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import cv2
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict
import json
from pathlib import Path
import asyncio
from datetime import datetime, timedelta

try:
    import librosa
    import librosa.display
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logging.warning("Librosa not available. Audio analysis features will be limited.")

try:
    from transformers import pipeline, AutoTokenizer, AutoModel
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("Transformers not available. NLP features will be limited.")

try:
    from ..core.gpu_manager import GPUManager
    from ..core.base_model import BaseModel
except ImportError:
    # Fallback implementations
    class GPUManager:
        def get_device(self):
            return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    class BaseModel:
        def __init__(self, config=None, **kwargs):
            self.config = config or {}

logger = logging.getLogger(__name__)


class HookType(Enum):
    """Types of hooks that can be detected."""
    VISUAL_IMPACT = "visual_impact"
    EMOTIONAL_TRIGGER = "emotional_trigger"
    CURIOSITY_GAP = "curiosity_gap"
    IMMEDIATE_VALUE = "immediate_value"
    SOCIAL_PROOF = "social_proof"
    CONTROVERSY = "controversy"
    PATTERN_INTERRUPT = "pattern_interrupt"
    STORY_PROMISE = "story_promise"
    QUESTION_HOOK = "question_hook"
    TRANSFORMATION_PREVIEW = "transformation_preview"


class RetentionStrategy(Enum):
    """Different retention optimization strategies."""
    INSTANT_GRATIFICATION = "instant_gratification"
    SLOW_BURN = "slow_burn"
    CURIOSITY_LOOP = "curiosity_loop"
    EMOTIONAL_ROLLERCOASTER = "emotional_rollercoaster"
    INFORMATION_GAP = "information_gap"


@dataclass
class HookDetection:
    """Represents a detected hook with analysis."""
    start_time: float
    end_time: float
    hook_type: HookType
    retention_potential: float
    engagement_score: float
    psychological_triggers: List[str]
    visual_elements: Dict[str, float]
    audio_elements: Dict[str, float]
    text_elements: List[str]
    recommended_strategy: RetentionStrategy
    confidence: float
    metadata: Dict[str, Any] = field(default_factory=dict)


class MultiModalAttentionHookDetector(nn.Module):
    """Multi-modal neural network for detecting compelling hooks."""
    
    def __init__(self, 
                 visual_dim: int = 512, 
                 audio_dim: int = 128, 
                 text_dim: int = 256,
                 hidden_dim: int = 512):
        super().__init__()
        
        # Visual processing pathway
        self.visual_encoder = nn.Sequential(
            nn.Linear(visual_dim, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU()
        )
        
        # Audio processing pathway
        self.audio_encoder = nn.Sequential(
            nn.Linear(audio_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU()
        )
        
        # Text processing pathway
        self.text_encoder = nn.Sequential(
            nn.Linear(text_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU()
        )
        
        # Cross-modal attention
        fusion_dim = hidden_dim // 2 + hidden_dim // 4 + hidden_dim // 4
        self.cross_attention = nn.MultiheadAttention(
            embed_dim=fusion_dim,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Hook type classifier
        self.hook_classifier = nn.Sequential(
            nn.Linear(fusion_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, len(HookType))
        )
        
        # Retention potential predictor
        self.retention_predictor = nn.Sequential(
            nn.Linear(fusion_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Engagement score predictor
        self.engagement_predictor = nn.Sequential(
            nn.Linear(fusion_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Strategy recommender
        self.strategy_recommender = nn.Sequential(
            nn.Linear(fusion_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, len(RetentionStrategy))
        )
    
    def forward(self, visual_features: torch.Tensor, 
                audio_features: torch.Tensor, 
                text_features: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass for hook detection.
        
        Args:
            visual_features: Visual feature tensor (batch_size, visual_dim)
            audio_features: Audio feature tensor (batch_size, audio_dim)
            text_features: Text feature tensor (batch_size, text_dim)
            
        Returns:
            hook_scores: Hook type classification scores
            retention_scores: Retention potential scores
            engagement_scores: Engagement prediction scores
            strategy_scores: Strategy recommendation scores
        """
        # Encode each modality
        visual_encoded = self.visual_encoder(visual_features)
        audio_encoded = self.audio_encoder(audio_features)
        text_encoded = self.text_encoder(text_features)
        
        # Fuse modalities
        fused_features = torch.cat([visual_encoded, audio_encoded, text_encoded], dim=1)
        
        # Add sequence dimension for attention
        fused_features = fused_features.unsqueeze(1)
        
        # Apply cross-modal attention
        attended_features, attention_weights = self.cross_attention(
            fused_features, fused_features, fused_features
        )
        
        # Remove sequence dimension
        attended_features = attended_features.squeeze(1)
        
        # Make predictions
        hook_scores = self.hook_classifier(attended_features)
        retention_scores = self.retention_predictor(attended_features)
        engagement_scores = self.engagement_predictor(attended_features)
        strategy_scores = self.strategy_recommender(attended_features)
        
        return hook_scores, retention_scores, engagement_scores, strategy_scores


class PsychologicalTriggerAnalyzer:
    """Analyzes psychological triggers in video content."""
    
    def __init__(self):
        self.trigger_patterns = self._load_trigger_patterns()
        self.emotional_keywords = self._load_emotional_keywords()
        self.curiosity_patterns = self._load_curiosity_patterns()
    
    def _load_trigger_patterns(self) -> Dict[str, List[str]]:
        """Load psychological trigger patterns."""
        return {
            "urgency": [
                r"\b(now|today|urgent|immediate|quick|fast|hurry)\b",
                r"\b(limited|exclusive|only|last chance)\b",
                r"\b(before it's too late|act now|don't miss)\b"
            ],
            "scarcity": [
                r"\b(rare|unique|exclusive|limited|few|only \d+)\b",
                r"\b(sold out|running out|almost gone)\b",
                r"\b(first time|never seen|unprecedented)\b"
            ],
            "social_proof": [
                r"\b(everyone|millions|thousands|viral)\b",
                r"\b(trending|popular|famous|celebrity)\b",
                r"\b(proven|tested|verified|approved)\b"
            ],
            "curiosity": [
                r"\b(secret|hidden|revealed|truth|mystery)\b",
                r"\b(you won't believe|shocking|surprising)\b",
                r"\b(what happens next|wait for it|plot twist)\b"
            ],
            "authority": [
                r"\b(expert|professional|certified|official)\b",
                r"\b(study|research|scientist|doctor)\b",
                r"\b(proven|evidence|data|facts)\b"
            ],
            "fear": [
                r"\b(danger|risk|warning|mistake|fail)\b",
                r"\b(avoid|prevent|protect|safe|secure)\b",
                r"\b(wrong|bad|terrible|awful|disaster)\b"
            ]
        }
    
    def _load_emotional_keywords(self) -> Dict[str, List[str]]:
        """Load emotional keyword mappings."""
        return {
            "excitement": ["amazing", "incredible", "awesome", "fantastic", "unbelievable", "wow"],
            "surprise": ["shocking", "unexpected", "surprising", "plot twist", "revelation"],
            "curiosity": ["secret", "mystery", "hidden", "revealed", "truth", "behind scenes"],
            "fear": ["dangerous", "scary", "terrifying", "warning", "avoid", "mistake"],
            "joy": ["happy", "celebration", "success", "victory", "achievement", "win"],
            "anger": ["outrageous", "ridiculous", "unacceptable", "frustrated", "angry"]
        }
    
    def _load_curiosity_patterns(self) -> List[str]:
        """Load curiosity gap patterns."""
        return [
            r"what (?:happens|happened|you'll see|comes next)",
            r"you (?:won't believe|'ll never guess|have to see)",
            r"wait (?:for it|until you see|till the end)",
            r"but (?:then|suddenly|here's the twist)",
            r"the (?:truth|secret|real reason|shocking truth)",
            r"(?:this|that|what) will (?:shock|amaze|surprise) you"
        ]
    
    def analyze_psychological_triggers(self, text: str) -> Dict[str, List[str]]:
        """Analyze psychological triggers in text."""
        triggers = defaultdict(list)
        text_lower = text.lower()
        
        for trigger_type, patterns in self.trigger_patterns.items():
            for pattern in patterns:
                import re
                matches = re.findall(pattern, text_lower)
                if matches:
                    triggers[trigger_type].extend(matches)
        
        return dict(triggers)
    
    def calculate_hook_strength(self, triggers: Dict[str, List[str]]) -> float:
        """Calculate overall hook strength based on triggers."""
        weights = {
            "urgency": 0.2,
            "scarcity": 0.15,
            "social_proof": 0.15,
            "curiosity": 0.25,
            "authority": 0.1,
            "fear": 0.15
        }
        
        strength = 0.0
        for trigger_type, matches in triggers.items():
            if matches and trigger_type in weights:
                # Diminishing returns for multiple matches of same type
                score = min(1.0, len(matches) * 0.3)
                strength += score * weights[trigger_type]
        
        return min(1.0, strength)


class HookIntelligenceEngine(BaseModel):
    """Main engine for detecting and analyzing video hooks."""
    
    def __init__(self, config: Optional[Dict] = None, gpu_manager: Optional[GPUManager] = None):
        super().__init__(config)
        
        self.gpu_manager = gpu_manager or GPUManager()
        self.device = self.gpu_manager.get_device()
        
        # Configuration
        self.config = config or {}
        self.hook_window_duration = self.config.get('hook_window_duration', 7.0)  # First 7 seconds
        self.analysis_frame_rate = self.config.get('analysis_frame_rate', 2.0)  # 2 FPS for analysis
        self.confidence_threshold = self.config.get('confidence_threshold', 0.6)
        
        # Initialize models
        self.hook_detector = MultiModalAttentionHookDetector().to(self.device)
        self.trigger_analyzer = PsychologicalTriggerAnalyzer()
        
        # Initialize NLP models if available
        self._init_nlp_models()
        
        logger.info(f"HookIntelligenceEngine initialized on device: {self.device}")
    
    def _init_nlp_models(self):
        """Initialize NLP models for text analysis."""
        if TRANSFORMERS_AVAILABLE:
            try:
                # Emotion detection
                self.emotion_analyzer = pipeline(
                    "text-classification",
                    model="j-hartmann/emotion-english-distilroberta-base",
                    device=0 if torch.cuda.is_available() else -1
                )
                
                # Sentence embeddings for text features
                from sentence_transformers import SentenceTransformer
                self.sentence_encoder = SentenceTransformer('all-MiniLM-L6-v2')
                
                logger.info("NLP models loaded successfully")
            except Exception as e:
                logger.error(f"Error loading NLP models: {e}")
                self.emotion_analyzer = None
                self.sentence_encoder = None
        else:
            self.emotion_analyzer = None
            self.sentence_encoder = None
    
    async def analyze_hook_potential(self, video_path: str, 
                                   audio_path: Optional[str] = None,
                                   transcript: Optional[str] = None) -> List[HookDetection]:
        """
        Analyze hook potential in video content.
        
        Args:
            video_path: Path to video file
            audio_path: Optional separate audio file
            transcript: Optional transcript text for the opening
            
        Returns:
            List of detected hooks with analysis
        """
        try:
            logger.info(f"Analyzing hook potential for: {video_path}")
            
            # Extract opening segment features
            visual_features = await self._extract_opening_visual_features(video_path)
            audio_features = await self._extract_opening_audio_features(audio_path or video_path)
            text_features = self._extract_text_features(transcript)
            
            # Analyze with neural network
            hook_analysis = await self._analyze_with_neural_network(
                visual_features, audio_features, text_features
            )
            
            # Analyze psychological triggers
            psychological_analysis = self._analyze_psychological_triggers(transcript)
            
            # Combine analyses
            combined_detections = self._combine_hook_analyses(
                hook_analysis, psychological_analysis, transcript
            )
            
            # Rank and filter detections
            final_detections = self._rank_and_filter_hooks(combined_detections)
            
            logger.info(f"Detected {len(final_detections)} potential hooks")
            return final_detections
            
        except Exception as e:
            logger.error(f"Error analyzing hook potential: {e}")
            return []
    
    async def _extract_opening_visual_features(self, video_path: str) -> np.ndarray:
        """Extract visual features from the opening segment."""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {video_path}")
            
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(fps * self.hook_window_duration)
            sample_interval = max(1, int(fps / self.analysis_frame_rate))
            
            features = []
            frame_count = 0
            
            while frame_count < total_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % sample_interval == 0:
                    frame_features = self._extract_visual_hook_features(frame)
                    features.append(frame_features)
                
                frame_count += 1
            
            cap.release()
            
            if not features:
                return np.zeros(512)
            
            # Aggregate features across opening segment
            features_array = np.array(features)
            aggregated = np.concatenate([
                np.mean(features_array, axis=0),
                np.std(features_array, axis=0),
                np.max(features_array, axis=0) - np.min(features_array, axis=0)
            ])
            
            return aggregated
            
        except Exception as e:
            logger.error(f"Error extracting opening visual features: {e}")
            return np.zeros(512)
    
    def _extract_visual_hook_features(self, frame: np.ndarray) -> np.ndarray:
        """Extract hook-specific visual features from a frame."""
        try:
            # Resize for processing
            frame_resized = cv2.resize(frame, (224, 224))
            
            features = []
            
            # Color analysis
            hsv = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2HSV)
            
            # Color vibrancy (saturation analysis)
            saturation_mean = np.mean(hsv[:, :, 1])
            saturation_std = np.std(hsv[:, :, 1])
            features.extend([saturation_mean, saturation_std])
            
            # Brightness analysis
            brightness_mean = np.mean(hsv[:, :, 2])
            brightness_std = np.std(hsv[:, :, 2])
            features.extend([brightness_mean, brightness_std])
            
            # Edge density (visual complexity)
            gray = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / (edges.shape[0] * edges.shape[1])
            features.append(edge_density)
            
            # Motion estimation
            laplacian_variance = cv2.Laplacian(gray, cv2.CV_64F).var()
            features.append(laplacian_variance)
            
            # Face detection (for human presence)
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            face_count = len(faces)
            face_area_ratio = sum([w*h for (x, y, w, h) in faces]) / (gray.shape[0] * gray.shape[1])
            features.extend([face_count, face_area_ratio])
            
            # Text detection (for on-screen text)
            # Simple approach: detect high-contrast regions
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            text_like_regions = len([c for c in contours if cv2.contourArea(c) > 100])
            features.append(text_like_regions)
            
            # Color histogram features (truncated)
            hist_b = cv2.calcHist([frame_resized], [0], None, [32], [0, 256])
            hist_g = cv2.calcHist([frame_resized], [1], None, [32], [0, 256])
            hist_r = cv2.calcHist([frame_resized], [2], None, [32], [0, 256])
            
            features.extend(hist_b.flatten()[:16])  # Use only first 16 bins
            features.extend(hist_g.flatten()[:16])
            features.extend(hist_r.flatten()[:16])
            
            # Pad or truncate to fixed size
            features = np.array(features)
            target_size = 128  # Smaller than before for efficiency
            
            if len(features) < target_size:
                features = np.pad(features, (0, target_size - len(features)), mode='constant')
            else:
                features = features[:target_size]
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting visual hook features: {e}")
            return np.zeros(128)
    
    async def _extract_opening_audio_features(self, audio_path: str) -> np.ndarray:
        """Extract audio features from the opening segment."""
        if not LIBROSA_AVAILABLE:
            return np.zeros(128)
        
        try:
            # Load opening segment
            y, sr = librosa.load(audio_path, duration=self.hook_window_duration)
            
            if len(y) == 0:
                return np.zeros(128)
            
            features = []
            
            # Energy analysis
            rms = librosa.feature.rms(y=y)[0]
            rms_mean = np.mean(rms)
            rms_std = np.std(rms)
            rms_max = np.max(rms)
            features.extend([rms_mean, rms_std, rms_max])
            
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr)[0]
            
            features.extend([
                np.mean(spectral_centroids), np.std(spectral_centroids),
                np.mean(spectral_rolloff), np.std(spectral_rolloff),
                np.mean(spectral_bandwidth), np.std(spectral_bandwidth)
            ])
            
            # MFCCs (first 13 coefficients)
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            mfcc_features = []
            for i in range(min(13, mfccs.shape[0])):
                mfcc_features.extend([np.mean(mfccs[i]), np.std(mfccs[i])])
            features.extend(mfcc_features)
            
            # Zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(y)[0]
            features.extend([np.mean(zcr), np.std(zcr)])
            
            # Onset detection
            onset_frames = librosa.onset.onset_detect(y=y, sr=sr)
            onset_rate = len(onset_frames) / (len(y) / sr)  # Onsets per second
            features.append(onset_rate)
            
            # Tempo
            try:
                tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
                features.append(tempo)
            except:
                features.append(0.0)
            
            # Pad or truncate to fixed size
            features = np.array(features)
            target_size = 128
            
            if len(features) < target_size:
                features = np.pad(features, (0, target_size - len(features)), mode='constant')
            else:
                features = features[:target_size]
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting opening audio features: {e}")
            return np.zeros(128)
    
    def _extract_text_features(self, transcript: Optional[str]) -> np.ndarray:
        """Extract text features from transcript."""
        if not transcript:
            return np.zeros(256)
        
        try:
            # Basic text statistics
            features = []
            
            text_clean = transcript.lower().strip()
            words = text_clean.split()
            
            # Length features
            features.extend([
                len(text_clean),
                len(words),
                np.mean([len(word) for word in words]) if words else 0,
                len([w for w in words if len(w) > 6])  # Long words
            ])
            
            # Punctuation analysis
            exclamations = text_clean.count('!')
            questions = text_clean.count('?')
            capitals = sum(1 for c in transcript if c.isupper())
            
            features.extend([exclamations, questions, capitals])
            
            # Sentiment and emotion features
            if self.emotion_analyzer:
                try:
                    emotions = self.emotion_analyzer(transcript[:512])  # Truncate for model
                    if emotions:
                        emotion_scores = {e['label']: e['score'] for e in emotions}
                        # Add top emotion scores
                        for emotion in ['joy', 'surprise', 'fear', 'anger', 'sadness']:
                            features.append(emotion_scores.get(emotion, 0.0))
                except:
                    features.extend([0.0] * 5)
            else:
                features.extend([0.0] * 5)
            
            # Sentence embeddings
            if self.sentence_encoder:
                try:
                    embedding = self.sentence_encoder.encode(transcript[:512])
                    # Use first 200 dimensions
                    features.extend(embedding[:200].tolist())
                except:
                    features.extend([0.0] * 200)
            else:
                features.extend([0.0] * 200)
            
            # Pad or truncate to fixed size
            features = np.array(features)
            target_size = 256
            
            if len(features) < target_size:
                features = np.pad(features, (0, target_size - len(features)), mode='constant')
            else:
                features = features[:target_size]
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting text features: {e}")
            return np.zeros(256)
    
    async def _analyze_with_neural_network(self, visual_features: np.ndarray,
                                         audio_features: np.ndarray,
                                         text_features: np.ndarray) -> Dict[str, Any]:
        """Analyze features with the neural network."""
        try:
            # Convert to tensors
            visual_tensor = torch.FloatTensor(visual_features).unsqueeze(0).to(self.device)
            audio_tensor = torch.FloatTensor(audio_features).unsqueeze(0).to(self.device)
            text_tensor = torch.FloatTensor(text_features).unsqueeze(0).to(self.device)
            
            # Get predictions
            with torch.no_grad():
                hook_scores, retention_scores, engagement_scores, strategy_scores = self.hook_detector(
                    visual_tensor, audio_tensor, text_tensor
                )
            
            # Convert to numpy
            hook_scores = torch.softmax(hook_scores, dim=1).cpu().numpy()[0]
            retention_score = float(retention_scores.cpu().numpy()[0, 0])
            engagement_score = float(engagement_scores.cpu().numpy()[0, 0])
            strategy_scores = torch.softmax(strategy_scores, dim=1).cpu().numpy()[0]
            
            # Determine best hook type and strategy
            best_hook_idx = np.argmax(hook_scores)
            best_hook_type = list(HookType)[best_hook_idx]
            best_hook_confidence = float(hook_scores[best_hook_idx])
            
            best_strategy_idx = np.argmax(strategy_scores)
            best_strategy = list(RetentionStrategy)[best_strategy_idx]
            
            return {
                'hook_type': best_hook_type,
                'hook_confidence': best_hook_confidence,
                'retention_potential': retention_score,
                'engagement_score': engagement_score,
                'recommended_strategy': best_strategy,
                'all_hook_scores': {hook_type.value: float(score) 
                                   for hook_type, score in zip(HookType, hook_scores)},
                'all_strategy_scores': {strategy.value: float(score)
                                       for strategy, score in zip(RetentionStrategy, strategy_scores)}
            }
            
        except Exception as e:
            logger.error(f"Error analyzing with neural network: {e}")
            return {
                'hook_type': HookType.VISUAL_IMPACT,
                'hook_confidence': 0.0,
                'retention_potential': 0.0,
                'engagement_score': 0.0,
                'recommended_strategy': RetentionStrategy.INSTANT_GRATIFICATION
            }
    
    def _analyze_psychological_triggers(self, transcript: Optional[str]) -> Dict[str, Any]:
        """Analyze psychological triggers in the transcript."""
        if not transcript:
            return {'triggers': {}, 'hook_strength': 0.0}
        
        try:
            triggers = self.trigger_analyzer.analyze_psychological_triggers(transcript)
            hook_strength = self.trigger_analyzer.calculate_hook_strength(triggers)
            
            return {
                'triggers': triggers,
                'hook_strength': hook_strength
            }
            
        except Exception as e:
            logger.error(f"Error analyzing psychological triggers: {e}")
            return {'triggers': {}, 'hook_strength': 0.0}
    
    def _combine_hook_analyses(self, neural_analysis: Dict[str, Any], 
                              psychological_analysis: Dict[str, Any],
                              transcript: Optional[str]) -> List[HookDetection]:
        """Combine neural network and psychological analyses."""
        detections = []
        
        try:
            # Create main hook detection
            detection = HookDetection(
                start_time=0.0,
                end_time=self.hook_window_duration,
                hook_type=neural_analysis['hook_type'],
                retention_potential=neural_analysis['retention_potential'],
                engagement_score=neural_analysis['engagement_score'],
                psychological_triggers=list(psychological_analysis['triggers'].keys()),
                visual_elements={},  # Will be populated from features
                audio_elements={},   # Will be populated from features
                text_elements=transcript.split() if transcript else [],
                recommended_strategy=neural_analysis['recommended_strategy'],
                confidence=neural_analysis['hook_confidence'],
                metadata={
                    'neural_analysis': neural_analysis,
                    'psychological_analysis': psychological_analysis,
                    'hook_strength': psychological_analysis['hook_strength']
                }
            )
            
            detections.append(detection)
            
            # Create additional detections for strong psychological triggers
            for trigger_type, matches in psychological_analysis['triggers'].items():
                if matches and len(matches) > 0:
                    trigger_detection = HookDetection(
                        start_time=0.0,
                        end_time=min(3.0, self.hook_window_duration),  # First 3 seconds
                        hook_type=self._map_trigger_to_hook_type(trigger_type),
                        retention_potential=psychological_analysis['hook_strength'],
                        engagement_score=min(1.0, len(matches) * 0.2),
                        psychological_triggers=[trigger_type],
                        visual_elements={},
                        audio_elements={},
                        text_elements=matches,
                        recommended_strategy=self._recommend_strategy_for_trigger(trigger_type),
                        confidence=min(1.0, len(matches) * 0.3),
                        metadata={
                            'source': 'psychological_trigger',
                            'trigger_type': trigger_type,
                            'matches': matches
                        }
                    )
                    
                    detections.append(trigger_detection)
            
        except Exception as e:
            logger.error(f"Error combining hook analyses: {e}")
        
        return detections
    
    def _map_trigger_to_hook_type(self, trigger_type: str) -> HookType:
        """Map psychological trigger type to hook type."""
        mapping = {
            'urgency': HookType.IMMEDIATE_VALUE,
            'scarcity': HookType.SOCIAL_PROOF,
            'social_proof': HookType.SOCIAL_PROOF,
            'curiosity': HookType.CURIOSITY_GAP,
            'authority': HookType.IMMEDIATE_VALUE,
            'fear': HookType.EMOTIONAL_TRIGGER
        }
        return mapping.get(trigger_type, HookType.PATTERN_INTERRUPT)
    
    def _recommend_strategy_for_trigger(self, trigger_type: str) -> RetentionStrategy:
        """Recommend retention strategy based on trigger type."""
        mapping = {
            'urgency': RetentionStrategy.INSTANT_GRATIFICATION,
            'scarcity': RetentionStrategy.INFORMATION_GAP,
            'social_proof': RetentionStrategy.EMOTIONAL_ROLLERCOASTER,
            'curiosity': RetentionStrategy.CURIOSITY_LOOP,
            'authority': RetentionStrategy.SLOW_BURN,
            'fear': RetentionStrategy.EMOTIONAL_ROLLERCOASTER
        }
        return mapping.get(trigger_type, RetentionStrategy.INSTANT_GRATIFICATION)
    
    def _rank_and_filter_hooks(self, detections: List[HookDetection]) -> List[HookDetection]:
        """Rank and filter hook detections."""
        # Filter by confidence threshold
        filtered = [d for d in detections if d.confidence >= self.confidence_threshold]
        
        # Remove duplicates based on similarity
        unique_detections = self._remove_duplicate_detections(filtered)
        
        # Sort by combined score
        def hook_score(detection):
            return (
                detection.retention_potential * 0.4 +
                detection.engagement_score * 0.3 +
                detection.confidence * 0.3
            )
        
        unique_detections.sort(key=hook_score, reverse=True)
        
        # Limit to top detections
        max_detections = self.config.get('max_hook_detections', 5)
        return unique_detections[:max_detections]
    
    def _remove_duplicate_detections(self, detections: List[HookDetection]) -> List[HookDetection]:
        """Remove duplicate or very similar detections."""
        if len(detections) <= 1:
            return detections
        
        unique = []
        
        for detection in detections:
            is_duplicate = False
            
            for existing in unique:
                # Check for overlap and similar type
                time_overlap = (detection.start_time < existing.end_time and 
                               detection.end_time > existing.start_time)
                same_type = detection.hook_type == existing.hook_type
                
                if time_overlap and same_type:
                    # Keep the one with higher confidence
                    if detection.confidence > existing.confidence:
                        unique.remove(existing)
                        unique.append(detection)
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique.append(detection)
        
        return unique
    
    def generate_hook_recommendations(self, detections: List[HookDetection]) -> Dict[str, Any]:
        """Generate actionable recommendations based on hook analysis."""
        if not detections:
            return {'recommendations': [], 'overall_score': 0.0}
        
        recommendations = []
        
        # Overall hook strength
        overall_score = np.mean([d.retention_potential for d in detections])
        
        # Top detection analysis
        top_detection = detections[0]
        
        # General recommendations
        if overall_score < 0.3:
            recommendations.append({
                'type': 'critical',
                'message': 'Hook strength is very low. Consider a complete re-approach to the opening.',
                'suggestions': [
                    'Start with a strong visual or audio impact',
                    'Use psychological triggers like curiosity or urgency',
                    'Lead with the most interesting part of your content',
                    'Consider adding text overlay or captions for impact'
                ]
            })
        elif overall_score < 0.6:
            recommendations.append({
                'type': 'improvement',
                'message': 'Hook has moderate potential but could be strengthened.',
                'suggestions': [
                    'Enhance the opening with more engaging visuals',
                    'Add more psychological triggers in the first few seconds',
                    'Consider faster pacing in the opening'
                ]
            })
        else:
            recommendations.append({
                'type': 'positive',
                'message': 'Strong hook detected! Minor optimizations could make it even better.',
                'suggestions': [
                    'Fine-tune timing for maximum impact',
                    'Ensure the promise in the hook is fulfilled',
                    'Consider A/B testing different versions'
                ]
            })
        
        # Specific recommendations based on hook type
        hook_specific_recs = self._get_hook_type_recommendations(top_detection.hook_type)
        recommendations.extend(hook_specific_recs)
        
        # Strategy recommendations
        strategy_recs = self._get_strategy_recommendations(top_detection.recommended_strategy)
        recommendations.extend(strategy_recs)
        
        return {
            'recommendations': recommendations,
            'overall_score': overall_score,
            'top_hook_type': top_detection.hook_type.value,
            'recommended_strategy': top_detection.recommended_strategy.value,
            'psychological_triggers': top_detection.psychological_triggers
        }
    
    def _get_hook_type_recommendations(self, hook_type: HookType) -> List[Dict[str, Any]]:
        """Get recommendations specific to hook type."""
        recommendations = {
            HookType.VISUAL_IMPACT: [{
                'type': 'visual',
                'message': 'Visual impact hook detected.',
                'suggestions': [
                    'Ensure high visual quality and contrast',
                    'Use dynamic camera movements or cuts',
                    'Consider adding visual effects or graphics'
                ]
            }],
            HookType.EMOTIONAL_TRIGGER: [{
                'type': 'emotional',
                'message': 'Emotional trigger hook detected.',
                'suggestions': [
                    'Amplify emotional elements with music',
                    'Use close-up shots for emotional connection',
                    'Ensure emotional payoff throughout the video'
                ]
            }],
            HookType.CURIOSITY_GAP: [{
                'type': 'curiosity',
                'message': 'Curiosity gap hook detected.',
                'suggestions': [
                    'Clearly establish what will be revealed',
                    'Use suspenseful pacing and music',
                    'Don\'t reveal too much too soon'
                ]
            }],
            HookType.QUESTION_HOOK: [{
                'type': 'question',
                'message': 'Question hook detected.',
                'suggestions': [
                    'Make the question relatable to your audience',
                    'Provide a clear answer later in the video',
                    'Use engaging visuals while asking the question'
                ]
            }]
        }
        
        return recommendations.get(hook_type, [])
    
    def _get_strategy_recommendations(self, strategy: RetentionStrategy) -> List[Dict[str, Any]]:
        """Get recommendations for retention strategy."""
        recommendations = {
            RetentionStrategy.INSTANT_GRATIFICATION: [{
                'type': 'strategy',
                'message': 'Instant gratification strategy recommended.',
                'suggestions': [
                    'Deliver value immediately in the first few seconds',
                    'Use fast-paced editing and quick cuts',
                    'Show the most exciting part upfront'
                ]
            }],
            RetentionStrategy.CURIOSITY_LOOP: [{
                'type': 'strategy',
                'message': 'Curiosity loop strategy recommended.',
                'suggestions': [
                    'Create multiple layers of intrigue',
                    'Use cliffhangers and callbacks',
                    'Build tension gradually throughout'
                ]
            }],
            RetentionStrategy.EMOTIONAL_ROLLERCOASTER: [{
                'type': 'strategy',
                'message': 'Emotional rollercoaster strategy recommended.',
                'suggestions': [
                    'Vary emotional intensity throughout',
                    'Use music to enhance emotional moments',
                    'Create emotional peaks and valleys'
                ]
            }]
        }
        
        return recommendations.get(strategy, [])


# Factory function for easy instantiation
def create_hook_intelligence_engine(config: Optional[Dict] = None) -> HookIntelligenceEngine:
    """Create and return a configured HookIntelligenceEngine instance."""
    return HookIntelligenceEngine(config=config)


# Export main classes
__all__ = [
    'HookIntelligenceEngine',
    'HookDetection',
    'HookType',
    'RetentionStrategy',
    'create_hook_intelligence_engine'
]