"""Emotional Journey Mapping System for Narrative Intelligence.

This module maps emotional arcs, sentiment changes, and psychological journeys
throughout video content to understand audience engagement patterns.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import logging
from scipy import signal, interpolate
from sklearn.preprocessing import MinMaxScaler
from sklearn.cluster import KMeans

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager


class EmotionType(Enum):
    """Basic emotion types based on Plutchik's model."""
    JOY = "joy"
    SADNESS = "sadness"
    ANGER = "anger"
    FEAR = "fear"
    SURPRISE = "surprise"
    DISGUST = "disgust"
    TRUST = "trust"
    ANTICIPATION = "anticipation"
    
    
class EmotionalIntensity(Enum):
    """Intensity levels for emotions."""
    SUBTLE = 1
    MODERATE = 2
    STRONG = 3
    OVERWHELMING = 4


class EmotionalArc(Enum):
    """Types of emotional narrative arcs."""
    RISING = "rising"           # Emotional intensity increases
    FALLING = "falling"         # Emotional intensity decreases
    STABLE = "stable"           # Emotional intensity remains constant
    OSCILLATING = "oscillating" # Emotional intensity varies rapidly
    U_SHAPED = "u_shaped"       # Low-high-low pattern
    INVERTED_U = "inverted_u"   # High-low-high pattern
    COMPLEX = "complex"         # Multiple patterns combined


@dataclass
class EmotionalMoment:
    """Represents a specific emotional moment in the content."""
    timestamp: float
    primary_emotion: EmotionType
    secondary_emotion: Optional[EmotionType]
    intensity: EmotionalIntensity
    valence: float  # -1 (negative) to +1 (positive)
    arousal: float  # 0 (calm) to 1 (excited)
    dominance: float  # 0 (submissive) to 1 (dominant)
    emotion_scores: Dict[EmotionType, float] = field(default_factory=dict)
    context: str = ""
    engagement_potential: float = 0.0
    transition_from_previous: Optional[str] = None


@dataclass
class EmotionalSegment:
    """Represents a cohesive emotional segment."""
    start_time: float
    end_time: float
    dominant_emotion: EmotionType
    arc_type: EmotionalArc
    moments: List[EmotionalMoment] = field(default_factory=list)
    average_intensity: float = 0.0
    emotional_stability: float = 0.0
    engagement_score: float = 0.0
    narrative_function: str = ""


@dataclass
class EmotionalJourney:
    """Represents the complete emotional journey of content."""
    segments: List[EmotionalSegment] = field(default_factory=list)
    overall_arc: EmotionalArc = EmotionalArc.STABLE
    emotional_range: float = 0.0
    peak_moments: List[EmotionalMoment] = field(default_factory=list)
    valley_moments: List[EmotionalMoment] = field(default_factory=list)
    transition_points: List[float] = field(default_factory=list)
    engagement_curve: np.ndarray = field(default_factory=lambda: np.array([]))
    valence_curve: np.ndarray = field(default_factory=lambda: np.array([]))
    arousal_curve: np.ndarray = field(default_factory=lambda: np.array([]))
    emotional_complexity: float = 0.0
    audience_resonance: float = 0.0


class EmotionalNetwork(nn.Module):
    """Neural network for emotional analysis and journey mapping."""
    
    def __init__(self, input_dim: int = 512, hidden_dim: int = 256):
        super().__init__()
        
        # Multi-modal feature extraction
        self.visual_processor = nn.Sequential(
            nn.Linear(input_dim // 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2)
        )
        
        self.audio_processor = nn.Sequential(
            nn.Linear(input_dim // 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2)
        )
        
        # Temporal modeling with LSTM
        self.temporal_lstm = nn.LSTM(
            hidden_dim, 
            hidden_dim,
            num_layers=3,
            batch_first=True,
            bidirectional=True,
            dropout=0.3
        )
        
        # Attention mechanism for emotional focus
        self.emotion_attention = nn.MultiheadAttention(
            embed_dim=hidden_dim * 2,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Emotion classification
        self.emotion_classifier = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, len(EmotionType))
        )
        
        # Intensity prediction
        self.intensity_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2, 64),
            nn.ReLU(),
            nn.Linear(64, len(EmotionalIntensity))
        )
        
        # VAD (Valence-Arousal-Dominance) regression
        self.vad_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2, 128),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 3)  # Valence, Arousal, Dominance
        )
        
        # Engagement prediction
        self.engagement_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2 + len(EmotionType) + 3, 128),  # features + emotions + VAD
            nn.ReLU(),
            nn.Linear(128, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
    def forward(self, visual_features: torch.Tensor, 
                audio_features: torch.Tensor,
                mask: Optional[torch.Tensor] = None) -> Dict[str, torch.Tensor]:
        """Process multimodal features for emotional analysis.
        
        Args:
            visual_features: Visual features [batch, seq_len, visual_dim]
            audio_features: Audio features [batch, seq_len, audio_dim]
            mask: Sequence mask [batch, seq_len]
            
        Returns:
            Dictionary containing emotional predictions
        """
        # Process modalities separately
        visual_processed = self.visual_processor(visual_features)
        audio_processed = self.audio_processor(audio_features)
        
        # Combine modalities
        combined_features = torch.cat([visual_processed, audio_processed], dim=-1)
        
        # Temporal modeling
        if mask is not None:
            lengths = (~mask).sum(dim=1).cpu()
            packed_input = nn.utils.rnn.pack_padded_sequence(
                combined_features, lengths, batch_first=True, enforce_sorted=False
            )
            lstm_out, _ = self.temporal_lstm(packed_input)
            lstm_out, _ = nn.utils.rnn.pad_packed_sequence(lstm_out, batch_first=True)
        else:
            lstm_out, _ = self.temporal_lstm(combined_features)
            
        # Attention for emotional focus
        attended_features, attention_weights = self.emotion_attention(
            lstm_out, lstm_out, lstm_out, key_padding_mask=mask
        )
        
        # Predictions
        batch_size, seq_len, feature_dim = attended_features.shape
        flat_features = attended_features.reshape(-1, feature_dim)
        
        # Emotion classification
        emotion_logits = self.emotion_classifier(flat_features)
        emotion_logits = emotion_logits.reshape(batch_size, seq_len, -1)
        
        # Intensity prediction
        intensity_logits = self.intensity_predictor(flat_features)
        intensity_logits = intensity_logits.reshape(batch_size, seq_len, -1)
        
        # VAD prediction
        vad_outputs = torch.tanh(self.vad_predictor(flat_features))  # Scale to [-1, 1] for valence, [0, 1] for arousal/dominance
        vad_outputs = vad_outputs.reshape(batch_size, seq_len, 3)
        
        # Engagement prediction
        emotion_probs = F.softmax(emotion_logits, dim=-1)
        engagement_input = torch.cat([attended_features, emotion_probs, vad_outputs], dim=-1)
        engagement_flat = engagement_input.reshape(-1, engagement_input.size(-1))
        engagement_scores = self.engagement_predictor(engagement_flat)
        engagement_scores = engagement_scores.reshape(batch_size, seq_len)
        
        return {
            'emotion_logits': emotion_logits,
            'intensity_logits': intensity_logits,
            'vad_outputs': vad_outputs,
            'engagement_scores': engagement_scores,
            'attention_weights': attention_weights,
            'features': attended_features
        }


class EmotionalJourneyMapper(BaseModel):
    """Maps emotional journeys throughout video content."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize emotional network
        self.model = EmotionalNetwork(
            input_dim=self.config.get('emotion_input_dim', 512),
            hidden_dim=self.config.get('emotion_hidden_dim', 256)
        )
        
        # Move to GPU if available
        self.device = self.gpu_manager.get_optimal_device()
        self.model.to(self.device)
        
        # Configuration
        self.intensity_threshold = self.config.get('emotion_intensity_threshold', 0.6)
        self.transition_threshold = self.config.get('emotion_transition_threshold', 0.4)
        self.segment_min_duration = self.config.get('emotion_segment_min_duration', 5.0)
        
        # Emotion clustering for segmentation
        self.emotion_clusterer = KMeans(n_clusters=5, random_state=42)
        
    def map_emotional_journey(self, video_features: Dict[str, np.ndarray],
                            audio_features: Optional[np.ndarray] = None,
                            face_emotion_features: Optional[np.ndarray] = None,
                            text_sentiment_features: Optional[np.ndarray] = None,
                            timestamps: Optional[np.ndarray] = None) -> EmotionalJourney:
        """Map the complete emotional journey of video content.
        
        Args:
            video_features: Dictionary of video features
            audio_features: Optional audio emotion features
            face_emotion_features: Optional facial emotion features
            text_sentiment_features: Optional text sentiment features
            timestamps: Array of timestamps
            
        Returns:
            EmotionalJourney object with complete emotional analysis
        """
        if timestamps is None:
            timestamps = np.arange(len(video_features.get('visual_features', [])))
            
        # Prepare emotional features
        visual_feats, audio_feats = self._prepare_emotional_features(
            video_features, audio_features, face_emotion_features, text_sentiment_features
        )
        
        # Run emotional analysis
        emotional_predictions = self._analyze_emotions(visual_feats, audio_feats)
        
        # Extract emotional moments
        emotional_moments = self._extract_emotional_moments(emotional_predictions, timestamps)
        
        # Segment emotional journey
        emotional_segments = self._segment_emotional_journey(emotional_moments, timestamps)
        
        # Create journey object
        journey = self._create_emotional_journey(emotional_segments, emotional_moments, timestamps)
        
        # Analyze overall journey characteristics
        self._analyze_journey_characteristics(journey, emotional_predictions, timestamps)
        
        return journey
        
    def _prepare_emotional_features(self, video_features: Dict[str, np.ndarray],
                                  audio_features: Optional[np.ndarray] = None,
                                  face_emotion_features: Optional[np.ndarray] = None,
                                  text_sentiment_features: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare features for emotional analysis."""
        # Visual features (facial expressions, body language, scene composition)
        visual_components = []
        
        if 'visual_features' in video_features:
            visual_components.append(video_features['visual_features'])
            
        if face_emotion_features is not None:
            visual_components.append(face_emotion_features)
            
        if 'face_features' in video_features:
            visual_components.append(video_features['face_features'])
            
        # Audio features (voice emotion, music sentiment, sound effects)
        audio_components = []
        
        if audio_features is not None:
            audio_components.append(audio_features)
        elif 'audio_features' in video_features:
            audio_components.append(video_features['audio_features'])
            
        if text_sentiment_features is not None:
            audio_components.append(text_sentiment_features)
            
        if 'text_features' in video_features:
            audio_components.append(video_features['text_features'])
            
        # Combine and normalize features
        if visual_components:
            visual_features = np.concatenate(visual_components, axis=-1)
        else:
            visual_features = video_features.get('visual_features', np.random.randn(100, 256))
            
        if audio_components:
            audio_features = np.concatenate(audio_components, axis=-1)
        else:
            audio_features = video_features.get('audio_features', np.random.randn(100, 256))
            
        # Ensure same sequence length
        min_length = min(len(visual_features), len(audio_features))
        visual_features = visual_features[:min_length]
        audio_features = audio_features[:min_length]
        
        # Pad/trim to expected dimensions
        target_visual_dim = 256
        target_audio_dim = 256
        
        if visual_features.shape[-1] > target_visual_dim:
            visual_features = visual_features[:, :target_visual_dim]
        elif visual_features.shape[-1] < target_visual_dim:
            padding = target_visual_dim - visual_features.shape[-1]
            visual_features = np.pad(visual_features, ((0, 0), (0, padding)), mode='constant')
            
        if audio_features.shape[-1] > target_audio_dim:
            audio_features = audio_features[:, :target_audio_dim]
        elif audio_features.shape[-1] < target_audio_dim:
            padding = target_audio_dim - audio_features.shape[-1]
            audio_features = np.pad(audio_features, ((0, 0), (0, padding)), mode='constant')
            
        return visual_features, audio_features
        
    def _analyze_emotions(self, visual_features: np.ndarray, 
                         audio_features: np.ndarray) -> Dict[str, np.ndarray]:
        """Run neural network analysis on emotional features."""
        self.model.eval()
        
        with torch.no_grad():
            # Prepare inputs
            visual_tensor = torch.FloatTensor(visual_features).unsqueeze(0).to(self.device)
            audio_tensor = torch.FloatTensor(audio_features).unsqueeze(0).to(self.device)
            
            # Run model
            outputs = self.model(visual_tensor, audio_tensor)
            
            # Convert to numpy
            predictions = {
                'emotion_logits': outputs['emotion_logits'].cpu().numpy(),
                'intensity_logits': outputs['intensity_logits'].cpu().numpy(),
                'vad_outputs': outputs['vad_outputs'].cpu().numpy(),
                'engagement_scores': outputs['engagement_scores'].cpu().numpy(),
                'attention_weights': outputs['attention_weights'].cpu().numpy()
            }
            
        return predictions
        
    def _extract_emotional_moments(self, predictions: Dict[str, np.ndarray],
                                 timestamps: np.ndarray) -> List[EmotionalMoment]:
        """Extract emotional moments from model predictions."""
        moments = []
        
        # Remove batch dimension
        emotion_logits = predictions['emotion_logits'][0]
        intensity_logits = predictions['intensity_logits'][0]
        vad_outputs = predictions['vad_outputs'][0]
        engagement_scores = predictions['engagement_scores'][0]
        
        # Convert logits to probabilities
        emotion_probs = self._softmax(emotion_logits)
        intensity_probs = self._softmax(intensity_logits)
        
        # Process each timestamp
        previous_primary_emotion = None
        
        for i, timestamp in enumerate(timestamps):
            # Get primary emotion
            emotion_idx = np.argmax(emotion_probs[i])
            primary_emotion = list(EmotionType)[emotion_idx]
            primary_confidence = emotion_probs[i][emotion_idx]
            
            # Get secondary emotion (second highest)
            emotion_scores_sorted = np.argsort(emotion_probs[i])[::-1]
            if emotion_probs[i][emotion_scores_sorted[1]] > 0.2:
                secondary_emotion = list(EmotionType)[emotion_scores_sorted[1]]
            else:
                secondary_emotion = None
                
            # Get intensity
            intensity_idx = np.argmax(intensity_probs[i])
            intensity = list(EmotionalIntensity)[intensity_idx]
            
            # Get VAD values
            valence = float(vad_outputs[i][0])
            arousal = float((vad_outputs[i][1] + 1) / 2)  # Convert from [-1,1] to [0,1]
            dominance = float((vad_outputs[i][2] + 1) / 2)  # Convert from [-1,1] to [0,1]
            
            # Create emotion scores dictionary
            emotion_scores = {
                emotion_type: float(score) 
                for emotion_type, score in zip(EmotionType, emotion_probs[i])
            }
            
            # Detect transition from previous moment
            transition = None
            if previous_primary_emotion and previous_primary_emotion != primary_emotion:
                transition = f"{previous_primary_emotion.value}_to_{primary_emotion.value}"
                
            # Only keep moments above intensity threshold or with significant transitions
            if primary_confidence > self.intensity_threshold or transition:
                moment = EmotionalMoment(
                    timestamp=float(timestamp),
                    primary_emotion=primary_emotion,
                    secondary_emotion=secondary_emotion,
                    intensity=intensity,
                    valence=valence,
                    arousal=arousal,
                    dominance=dominance,
                    emotion_scores=emotion_scores,
                    context=self._generate_emotional_context(primary_emotion, intensity, valence, arousal),
                    engagement_potential=float(engagement_scores[i]),
                    transition_from_previous=transition
                )
                
                moments.append(moment)
                
            previous_primary_emotion = primary_emotion
            
        return moments
        
    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """Compute softmax probabilities."""
        exp_x = np.exp(x - np.max(x, axis=-1, keepdims=True))
        return exp_x / np.sum(exp_x, axis=-1, keepdims=True)
        
    def _generate_emotional_context(self, emotion: EmotionType, intensity: EmotionalIntensity,
                                  valence: float, arousal: float) -> str:
        """Generate contextual description for emotional moment."""
        intensity_desc = {
            EmotionalIntensity.SUBTLE: "subtle",
            EmotionalIntensity.MODERATE: "moderate", 
            EmotionalIntensity.STRONG: "strong",
            EmotionalIntensity.OVERWHELMING: "overwhelming"
        }
        
        arousal_desc = "high-energy" if arousal > 0.6 else "low-energy" if arousal < 0.4 else "medium-energy"
        valence_desc = "positive" if valence > 0.2 else "negative" if valence < -0.2 else "neutral"
        
        return f"{intensity_desc[intensity]} {emotion.value} with {valence_desc} {arousal_desc} tone"
        
    def _segment_emotional_journey(self, moments: List[EmotionalMoment],
                                 timestamps: np.ndarray) -> List[EmotionalSegment]:
        """Segment the emotional journey into cohesive emotional periods."""
        if len(moments) < 2:
            return []
            
        segments = []
        current_segment_start = moments[0].timestamp
        current_emotion = moments[0].primary_emotion
        current_moments = [moments[0]]
        
        for i in range(1, len(moments)):
            moment = moments[i]
            
            # Check if emotion has changed significantly
            emotion_changed = moment.primary_emotion != current_emotion
            time_gap = moment.timestamp - current_moments[-1].timestamp
            
            # Start new segment if emotion changed or significant time gap
            if emotion_changed or time_gap > self.segment_min_duration * 2:
                # Finalize current segment
                if len(current_moments) > 0:
                    segment = self._create_emotional_segment(
                        current_segment_start, 
                        current_moments[-1].timestamp,
                        current_emotion,
                        current_moments
                    )
                    segments.append(segment)
                    
                # Start new segment
                current_segment_start = moment.timestamp
                current_emotion = moment.primary_emotion
                current_moments = [moment]
            else:
                current_moments.append(moment)
                
        # Add final segment
        if current_moments:
            segment = self._create_emotional_segment(
                current_segment_start,
                current_moments[-1].timestamp,
                current_emotion,
                current_moments
            )
            segments.append(segment)
            
        return segments
        
    def _create_emotional_segment(self, start_time: float, end_time: float,
                                emotion: EmotionType, moments: List[EmotionalMoment]) -> EmotionalSegment:
        """Create an emotional segment from moments."""
        # Determine arc type
        arc_type = self._determine_segment_arc(moments)
        
        # Calculate average intensity
        intensities = [m.intensity.value for m in moments]
        avg_intensity = np.mean(intensities)
        
        # Calculate emotional stability (low variance = stable)
        valences = [m.valence for m in moments]
        arousals = [m.arousal for m in moments]
        stability = 1.0 - (np.var(valences) + np.var(arousals)) / 2.0
        stability = max(0.0, stability)
        
        # Calculate engagement score
        engagement_scores = [m.engagement_potential for m in moments]
        engagement_score = np.mean(engagement_scores)
        
        # Determine narrative function
        narrative_function = self._determine_narrative_function(emotion, arc_type, avg_intensity)
        
        return EmotionalSegment(
            start_time=start_time,
            end_time=end_time,
            dominant_emotion=emotion,
            arc_type=arc_type,
            moments=moments,
            average_intensity=avg_intensity,
            emotional_stability=stability,
            engagement_score=engagement_score,
            narrative_function=narrative_function
        )
        
    def _determine_segment_arc(self, moments: List[EmotionalMoment]) -> EmotionalArc:
        """Determine the emotional arc type for a segment."""
        if len(moments) < 3:
            return EmotionalArc.STABLE
            
        # Calculate intensity trend
        intensities = [m.intensity.value for m in moments]
        
        # Simple trend detection
        first_third = np.mean(intensities[:len(intensities)//3])
        last_third = np.mean(intensities[-len(intensities)//3:])
        
        if last_third > first_third + 0.5:
            return EmotionalArc.RISING
        elif first_third > last_third + 0.5:
            return EmotionalArc.FALLING
        else:
            # Check for U-shaped or inverted-U patterns
            middle_third = np.mean(intensities[len(intensities)//3:-len(intensities)//3])
            
            if middle_third < first_third - 0.3 and middle_third < last_third - 0.3:
                return EmotionalArc.U_SHAPED
            elif middle_third > first_third + 0.3 and middle_third > last_third + 0.3:
                return EmotionalArc.INVERTED_U
            elif np.var(intensities) > 0.5:
                return EmotionalArc.OSCILLATING
            else:
                return EmotionalArc.STABLE
                
    def _determine_narrative_function(self, emotion: EmotionType, arc: EmotionalArc,
                                    intensity: float) -> str:
        """Determine the narrative function of an emotional segment."""
        functions = {
            (EmotionType.JOY, EmotionalArc.RISING): "Building positive momentum",
            (EmotionType.SADNESS, EmotionalArc.FALLING): "Emotional descent",
            (EmotionType.FEAR, EmotionalArc.OSCILLATING): "Building tension and suspense",
            (EmotionType.SURPRISE, EmotionalArc.INVERTED_U): "Plot twist or revelation",
            (EmotionType.ANGER, EmotionalArc.RISING): "Conflict escalation",
            (EmotionType.ANTICIPATION, EmotionalArc.U_SHAPED): "Setup and payoff"
        }
        
        specific_function = functions.get((emotion, arc))
        if specific_function:
            return specific_function
            
        # Generic function based on emotion
        generic_functions = {
            EmotionType.JOY: "Positive emotional moment",
            EmotionType.SADNESS: "Emotional low point", 
            EmotionType.ANGER: "Conflict or tension",
            EmotionType.FEAR: "Suspense building",
            EmotionType.SURPRISE: "Unexpected moment",
            EmotionType.TRUST: "Character bonding",
            EmotionType.ANTICIPATION: "Building expectation"
        }
        
        return generic_functions.get(emotion, "Emotional transition")
        
    def _create_emotional_journey(self, segments: List[EmotionalSegment],
                                moments: List[EmotionalMoment],
                                timestamps: np.ndarray) -> EmotionalJourney:
        """Create the complete emotional journey object."""
        journey = EmotionalJourney(segments=segments)
        
        if not moments:
            return journey
            
        # Determine overall arc
        journey.overall_arc = self._determine_overall_arc(segments)
        
        # Calculate emotional range
        all_valences = [m.valence for m in moments]
        all_arousals = [m.arousal for m in moments]
        journey.emotional_range = max(all_valences) - min(all_valences)
        
        # Find peak and valley moments
        journey.peak_moments = self._find_peak_moments(moments)
        journey.valley_moments = self._find_valley_moments(moments)
        
        # Find transition points
        journey.transition_points = self._find_transition_points(segments)
        
        # Create emotion curves
        journey.valence_curve = self._create_emotion_curve(moments, timestamps, 'valence')
        journey.arousal_curve = self._create_emotion_curve(moments, timestamps, 'arousal')
        journey.engagement_curve = self._create_emotion_curve(moments, timestamps, 'engagement_potential')
        
        return journey
        
    def _determine_overall_arc(self, segments: List[EmotionalSegment]) -> EmotionalArc:
        """Determine the overall emotional arc of the journey."""
        if len(segments) < 2:
            return EmotionalArc.STABLE
            
        # Analyze progression of average intensities
        segment_intensities = [s.average_intensity for s in segments]
        
        # Check for clear patterns
        if segment_intensities[-1] > segment_intensities[0] + 0.5:
            return EmotionalArc.RISING
        elif segment_intensities[0] > segment_intensities[-1] + 0.5:
            return EmotionalArc.FALLING
        elif len(segments) >= 3:
            mid_point = len(segments) // 2
            mid_intensity = segment_intensities[mid_point]
            
            if (mid_intensity < segment_intensities[0] - 0.3 and 
                mid_intensity < segment_intensities[-1] - 0.3):
                return EmotionalArc.U_SHAPED
            elif (mid_intensity > segment_intensities[0] + 0.3 and 
                  mid_intensity > segment_intensities[-1] + 0.3):
                return EmotionalArc.INVERTED_U
                
        # Check for high variance (oscillating)
        if np.var(segment_intensities) > 0.3:
            return EmotionalArc.OSCILLATING
            
        return EmotionalArc.STABLE
        
    def _find_peak_moments(self, moments: List[EmotionalMoment]) -> List[EmotionalMoment]:
        """Find peak emotional moments (high arousal and engagement)."""
        if not moments:
            return []
            
        # Calculate peak score (arousal * engagement * intensity)
        peak_scores = []
        for moment in moments:
            peak_score = (moment.arousal * moment.engagement_potential * 
                         moment.intensity.value / 4.0)
            peak_scores.append(peak_score)
            
        # Find local maxima
        peaks = signal.find_peaks(peak_scores, height=0.6, distance=3)[0]
        
        return [moments[i] for i in peaks if i < len(moments)]
        
    def _find_valley_moments(self, moments: List[EmotionalMoment]) -> List[EmotionalMoment]:
        """Find valley emotional moments (low points)."""
        if not moments:
            return []
            
        # Calculate valley score (inverse of peak score)
        valley_scores = []
        for moment in moments:
            valley_score = 1.0 - (moment.arousal * moment.engagement_potential * 
                                moment.intensity.value / 4.0)
            valley_scores.append(valley_score)
            
        # Find local maxima of valley scores (which are emotional valleys)
        valleys = signal.find_peaks(valley_scores, height=0.6, distance=3)[0]
        
        return [moments[i] for i in valleys if i < len(moments)]
        
    def _find_transition_points(self, segments: List[EmotionalSegment]) -> List[float]:
        """Find major emotional transition points."""
        transition_points = []
        
        for i in range(len(segments) - 1):
            current_segment = segments[i]
            next_segment = segments[i + 1]
            
            # Significant emotion change
            if current_segment.dominant_emotion != next_segment.dominant_emotion:
                transition_points.append(next_segment.start_time)
                
            # Significant intensity change
            intensity_diff = abs(next_segment.average_intensity - current_segment.average_intensity)
            if intensity_diff > 1.0:  # Threshold for significant change
                transition_points.append(next_segment.start_time)
                
        return transition_points
        
    def _create_emotion_curve(self, moments: List[EmotionalMoment],
                            timestamps: np.ndarray, attribute: str) -> np.ndarray:
        """Create a smooth emotion curve for a specific attribute."""
        if not moments:
            return np.zeros_like(timestamps)
            
        # Extract values and timestamps
        moment_times = [m.timestamp for m in moments]
        moment_values = [getattr(m, attribute) for m in moments]
        
        # Interpolate to full timeline
        if len(moment_times) > 1:
            interpolator = interpolate.interp1d(
                moment_times, moment_values, 
                kind='cubic' if len(moment_times) > 3 else 'linear',
                bounds_error=False, 
                fill_value='extrapolate'
            )
            curve = interpolator(timestamps)
        else:
            # Single moment - create flat curve
            curve = np.full_like(timestamps, moment_values[0] if moment_values else 0.0)
            
        # Smooth the curve
        if len(curve) > 10:
            curve = signal.savgol_filter(curve, window_length=min(11, len(curve)), polyorder=3)
            
        return curve
        
    def _analyze_journey_characteristics(self, journey: EmotionalJourney,
                                       predictions: Dict[str, np.ndarray],
                                       timestamps: np.ndarray):
        """Analyze overall characteristics of the emotional journey."""
        if not journey.segments:
            return
            
        # Calculate emotional complexity (variety and transitions)
        unique_emotions = set(s.dominant_emotion for s in journey.segments)
        emotion_variety = len(unique_emotions) / len(EmotionType)
        
        transition_count = len(journey.transition_points)
        transition_density = transition_count / (timestamps[-1] - timestamps[0]) if len(timestamps) > 1 else 0
        
        journey.emotional_complexity = (emotion_variety + min(1.0, transition_density * 60)) / 2.0
        
        # Calculate audience resonance (engagement potential)
        engagement_scores = [s.engagement_score for s in journey.segments]
        journey.audience_resonance = np.mean(engagement_scores) if engagement_scores else 0.0
        
    def get_emotional_insights(self, journey: EmotionalJourney) -> Dict[str, Any]:
        """Get insights about emotional journey for content optimization."""
        insights = {
            'segment_count': len(journey.segments),
            'emotional_complexity': journey.emotional_complexity,
            'audience_resonance': journey.audience_resonance,
            'emotional_range': journey.emotional_range,
            'peak_count': len(journey.peak_moments),
            'valley_count': len(journey.valley_moments),
            'transition_count': len(journey.transition_points),
            'overall_arc': journey.overall_arc.value,
            'dominant_emotions': [],
            'engagement_potential': 0.0,
            'recommendations': []
        }
        
        if journey.segments:
            # Analyze dominant emotions
            emotion_counts = {}
            total_duration = 0
            
            for segment in journey.segments:
                emotion = segment.dominant_emotion
                duration = segment.end_time - segment.start_time
                
                emotion_counts[emotion.value] = emotion_counts.get(emotion.value, 0) + duration
                total_duration += duration
                
            # Sort by duration
            insights['dominant_emotions'] = sorted(
                [(emotion, duration/total_duration) for emotion, duration in emotion_counts.items()],
                key=lambda x: x[1], reverse=True
            )
            
            # Overall engagement potential
            insights['engagement_potential'] = np.mean([s.engagement_score for s in journey.segments])
            
        # Generate recommendations
        recommendations = []
        
        if journey.emotional_complexity < 0.3:
            recommendations.append("Add more emotional variety and transitions for better engagement")
            
        if journey.audience_resonance < 0.5:
            recommendations.append("Increase emotional intensity and relatability")
            
        if len(journey.peak_moments) == 0:
            recommendations.append("Create more high-intensity emotional peaks")
            
        if journey.emotional_range < 0.5:
            recommendations.append("Expand emotional range for more dynamic storytelling")
            
        if journey.overall_arc == EmotionalArc.STABLE and len(journey.segments) > 2:
            recommendations.append("Develop a stronger emotional arc with clear progression")
            
        insights['recommendations'] = recommendations
        
        return insights
        
    def find_emotional_clip_points(self, journey: EmotionalJourney, 
                                 clip_duration: float = 30.0) -> List[Tuple[float, float, str]]:
        """Find optimal clip points based on emotional journey."""
        clip_points = []
        
        # Strategy 1: Peak moments
        for peak in journey.peak_moments:
            start_time = max(0, peak.timestamp - clip_duration * 0.6)
            end_time = peak.timestamp + clip_duration * 0.4
            description = f"Peak {peak.primary_emotion.value} moment"
            clip_points.append((start_time, end_time, description))
            
        # Strategy 2: Emotional transitions
        for transition_time in journey.transition_points:
            start_time = max(0, transition_time - clip_duration * 0.5)
            end_time = transition_time + clip_duration * 0.5
            description = "Emotional transition moment"
            clip_points.append((start_time, end_time, description))
            
        # Strategy 3: High engagement segments
        high_engagement_segments = [s for s in journey.segments if s.engagement_score > 0.7]
        for segment in high_engagement_segments:
            duration = segment.end_time - segment.start_time
            if duration >= clip_duration:
                # Take the middle portion
                mid_point = (segment.start_time + segment.end_time) / 2
                start_time = mid_point - clip_duration / 2
                end_time = mid_point + clip_duration / 2
            else:
                # Extend around the segment
                start_time = segment.start_time
                end_time = min(segment.end_time, start_time + clip_duration)
                
            description = f"High engagement {segment.dominant_emotion.value} segment"
            clip_points.append((start_time, end_time, description))
            
        # Remove overlaps and sort
        clip_points = self._merge_overlapping_clips(clip_points)
        
        return sorted(clip_points)
        
    def _merge_overlapping_clips(self, clip_points: List[Tuple[float, float, str]]) -> List[Tuple[float, float, str]]:
        """Merge overlapping clip points."""
        if not clip_points:
            return []
            
        # Sort by start time
        sorted_clips = sorted(clip_points)
        merged = [sorted_clips[0]]
        
        for current in sorted_clips[1:]:
            last = merged[-1]
            
            # Check for overlap
            if current[0] <= last[1]:
                # Merge clips, keep the description from the higher priority clip
                end_time = max(last[1], current[1])
                description = f"{last[2]} + {current[2]}"
                merged[-1] = (last[0], end_time, description)
            else:
                merged.append(current)
                
        return merged