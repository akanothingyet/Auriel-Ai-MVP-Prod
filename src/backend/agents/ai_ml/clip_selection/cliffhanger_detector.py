"""Cliffhanger Detection and Optimization System for Narrative Intelligence.

This module detects cliffhanger moments, analyzes their effectiveness,
and optimizes content for maximum viewer retention and engagement.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import logging
from scipy import signal
from sklearn.metrics import pairwise_distances

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager


class CliffhangerType(Enum):
    """Types of cliffhanger techniques."""
    UNRESOLVED_CONFLICT = "unresolved_conflict"    # Conflict without resolution
    DRAMATIC_QUESTION = "dramatic_question"        # Question left unanswered
    PLOT_TWIST = "plot_twist"                     # Unexpected revelation
    CHARACTER_DANGER = "character_danger"         # Character in peril
    EMOTIONAL_PEAK = "emotional_peak"             # High emotional tension
    REVELATION_CUTOFF = "revelation_cutoff"       # Information partially revealed
    DECISION_POINT = "decision_point"             # Important choice pending
    SUSPENSE_BUILD = "suspense_build"             # Building tension without release
    FALSE_ENDING = "false_ending"                 # Apparent resolution that isn't
    SETUP_PAYOFF = "setup_payoff"                # Setup without immediate payoff
    

class CliffhangerIntensity(Enum):
    """Intensity levels of cliffhangers."""
    MILD = 1      # Slight tension or curiosity
    MODERATE = 2  # Clear unresolved element
    STRONG = 3    # Compelling hook that demands continuation
    EXTREME = 4   # Irresistible urge to continue


class CliffhangerTiming(Enum):
    """Timing patterns for cliffhangers."""
    END_OF_CONTENT = "end_of_content"      # Traditional ending cliffhanger
    MID_CONTENT = "mid_content"            # Mid-episode cliffhanger
    RAPID_SUCCESSION = "rapid_succession"   # Multiple quick cliffhangers
    SLOW_BUILD = "slow_build"              # Gradually building tension
    SUDDEN_CUTOFF = "sudden_cutoff"        # Abrupt interruption


@dataclass
class CliffhangerMoment:
    """Represents a specific cliffhanger moment."""
    timestamp: float
    cliffhanger_type: CliffhangerType
    intensity: CliffhangerIntensity
    timing_pattern: CliffhangerTiming
    setup_duration: float  # How long the setup took
    tension_buildup: float  # Rate of tension increase
    resolution_delay: float  # Expected time to resolution
    engagement_prediction: float  # Predicted viewer retention
    hook_strength: float  # Strength of the hook (0-1)
    context_description: str = ""
    optimization_score: float = 0.0
    improvement_suggestions: List[str] = field(default_factory=list)
    

@dataclass
class CliffhangerSequence:
    """Represents a sequence of related cliffhangers."""
    cliffhangers: List[CliffhangerMoment] = field(default_factory=list)
    sequence_type: str = ""  # escalating, parallel, nested, etc.
    overall_effectiveness: float = 0.0
    pacing_quality: float = 0.0
    resolution_satisfaction: float = 0.0
    viewer_retention_prediction: float = 0.0


@dataclass
class CliffhangerAnalysis:
    """Complete cliffhanger analysis of content."""
    individual_cliffhangers: List[CliffhangerMoment] = field(default_factory=list)
    cliffhanger_sequences: List[CliffhangerSequence] = field(default_factory=list)
    overall_tension_curve: np.ndarray = field(default_factory=lambda: np.array([]))
    optimal_cut_points: List[float] = field(default_factory=list)
    retention_predictions: Dict[float, float] = field(default_factory=dict)
    content_stickiness: float = 0.0
    binge_potential: float = 0.0
    recommendations: List[str] = field(default_factory=list)


class CliffhangerNetwork(nn.Module):
    """Neural network for cliffhanger detection and analysis."""
    
    def __init__(self, input_dim: int = 512, hidden_dim: int = 256):
        super().__init__()
        
        # Multi-scale temporal analysis
        self.short_term_conv = nn.Conv1d(input_dim, hidden_dim, kernel_size=3, padding=1)
        self.medium_term_conv = nn.Conv1d(input_dim, hidden_dim, kernel_size=7, padding=3)
        self.long_term_conv = nn.Conv1d(input_dim, hidden_dim, kernel_size=15, padding=7)
        
        # Temporal fusion
        self.temporal_fusion = nn.Sequential(
            nn.Conv1d(hidden_dim * 3, hidden_dim * 2, kernel_size=5, padding=2),
            nn.BatchNorm1d(hidden_dim * 2),
            nn.ReLU(),
            nn.Conv1d(hidden_dim * 2, hidden_dim, kernel_size=3, padding=1),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU()
        )
        
        # LSTM for sequential dependencies
        self.sequence_lstm = nn.LSTM(
            hidden_dim,
            hidden_dim,
            num_layers=3,
            batch_first=True,
            bidirectional=True,
            dropout=0.3
        )
        
        # Attention mechanism for tension focus
        self.tension_attention = nn.MultiheadAttention(
            embed_dim=hidden_dim * 2,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Cliffhanger detection head
        self.cliffhanger_detector = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, len(CliffhangerType))
        )
        
        # Intensity prediction
        self.intensity_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2, 64),
            nn.ReLU(),
            nn.Linear(64, len(CliffhangerIntensity))
        )
        
        # Timing pattern classifier
        self.timing_classifier = nn.Sequential(
            nn.Linear(hidden_dim * 2, 64),
            nn.ReLU(),
            nn.Linear(64, len(CliffhangerTiming))
        )
        
        # Tension buildup predictor
        self.tension_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2, 128),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Dropout(0.2),
            nn.Linear(128, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Hook strength predictor
        self.hook_strength_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2 + len(CliffhangerType), 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Engagement prediction
        self.engagement_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2 + len(CliffhangerType) + len(CliffhangerIntensity), 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> Dict[str, torch.Tensor]:
        """Detect cliffhangers in temporal sequence.
        
        Args:
            x: Input sequence [batch, seq_len, feature_dim]
            mask: Sequence mask [batch, seq_len]
            
        Returns:
            Dictionary containing cliffhanger predictions
        """
        batch_size, seq_len, _ = x.shape
        
        # Multi-scale temporal analysis
        x_transposed = x.transpose(1, 2)  # [batch, features, seq_len]
        short_features = F.relu(self.short_term_conv(x_transposed))
        medium_features = F.relu(self.medium_term_conv(x_transposed))
        long_features = F.relu(self.long_term_conv(x_transposed))
        
        # Fuse multi-scale features
        combined_features = torch.cat([short_features, medium_features, long_features], dim=1)
        fused_features = self.temporal_fusion(combined_features)
        fused_features = fused_features.transpose(1, 2)  # [batch, seq_len, hidden]
        
        # Sequential processing
        if mask is not None:
            lengths = (~mask).sum(dim=1).cpu()
            packed_input = nn.utils.rnn.pack_padded_sequence(
                fused_features, lengths, batch_first=True, enforce_sorted=False
            )
            lstm_out, _ = self.sequence_lstm(packed_input)
            lstm_out, _ = nn.utils.rnn.pad_packed_sequence(lstm_out, batch_first=True)
        else:
            lstm_out, _ = self.sequence_lstm(fused_features)
            
        # Attention for tension focus
        attended_features, attention_weights = self.tension_attention(
            lstm_out, lstm_out, lstm_out, key_padding_mask=mask
        )
        
        # Predictions
        flat_features = attended_features.reshape(-1, attended_features.size(-1))
        
        # Cliffhanger type classification
        cliffhanger_logits = self.cliffhanger_detector(flat_features)
        cliffhanger_logits = cliffhanger_logits.reshape(batch_size, seq_len, -1)
        
        # Intensity prediction
        intensity_logits = self.intensity_predictor(flat_features)
        intensity_logits = intensity_logits.reshape(batch_size, seq_len, -1)
        
        # Timing pattern classification
        timing_logits = self.timing_classifier(flat_features)
        timing_logits = timing_logits.reshape(batch_size, seq_len, -1)
        
        # Tension buildup prediction
        tension_scores = self.tension_predictor(flat_features)
        tension_scores = tension_scores.reshape(batch_size, seq_len)
        
        # Hook strength prediction (combine features with cliffhanger type)
        cliffhanger_probs = F.softmax(cliffhanger_logits, dim=-1)
        hook_input = torch.cat([attended_features, cliffhanger_probs], dim=-1)
        hook_flat = hook_input.reshape(-1, hook_input.size(-1))
        hook_strength = self.hook_strength_predictor(hook_flat)
        hook_strength = hook_strength.reshape(batch_size, seq_len)
        
        # Engagement prediction (combine features with type and intensity)
        intensity_probs = F.softmax(intensity_logits, dim=-1)
        engagement_input = torch.cat([attended_features, cliffhanger_probs, intensity_probs], dim=-1)
        engagement_flat = engagement_input.reshape(-1, engagement_input.size(-1))
        engagement_scores = self.engagement_predictor(engagement_flat)
        engagement_scores = engagement_scores.reshape(batch_size, seq_len)
        
        return {
            'cliffhanger_logits': cliffhanger_logits,
            'intensity_logits': intensity_logits,
            'timing_logits': timing_logits,
            'tension_scores': tension_scores,
            'hook_strength': hook_strength,
            'engagement_scores': engagement_scores,
            'attention_weights': attention_weights,
            'features': attended_features
        }


class CliffhangerDetector(BaseModel):
    """Detects and optimizes cliffhangers for maximum engagement."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize cliffhanger network
        self.model = CliffhangerNetwork(
            input_dim=self.config.get('cliffhanger_input_dim', 512),
            hidden_dim=self.config.get('cliffhanger_hidden_dim', 256)
        )
        
        # Move to GPU if available
        self.device = self.gpu_manager.get_optimal_device()
        self.model.to(self.device)
        
        # Configuration thresholds
        self.detection_threshold = self.config.get('cliffhanger_detection_threshold', 0.6)
        self.tension_threshold = self.config.get('tension_threshold', 0.7)
        self.hook_strength_threshold = self.config.get('hook_strength_threshold', 0.5)
        
        # Cliffhanger effectiveness patterns
        self.effectiveness_patterns = self._initialize_effectiveness_patterns()
        
    def _initialize_effectiveness_patterns(self) -> Dict[str, Dict[str, float]]:
        """Initialize patterns for cliffhanger effectiveness."""
        return {
            'timing_effectiveness': {
                'end_of_content': 0.9,
                'mid_content': 0.7,
                'rapid_succession': 0.6,
                'slow_build': 0.8,
                'sudden_cutoff': 0.85
            },
            'type_retention': {
                'character_danger': 0.9,
                'plot_twist': 0.85,
                'dramatic_question': 0.8,
                'unresolved_conflict': 0.75,
                'emotional_peak': 0.7,
                'revelation_cutoff': 0.8,
                'decision_point': 0.65,
                'suspense_build': 0.75,
                'false_ending': 0.9,
                'setup_payoff': 0.7
            },
            'intensity_multipliers': {
                1: 0.3,  # MILD
                2: 0.6,  # MODERATE
                3: 0.9,  # STRONG
                4: 1.0   # EXTREME
            }
        }
        
    def detect_cliffhangers(self, video_features: Dict[str, np.ndarray],
                          audio_features: Optional[np.ndarray] = None,
                          text_features: Optional[np.ndarray] = None,
                          narrative_features: Optional[np.ndarray] = None,
                          timestamps: Optional[np.ndarray] = None) -> CliffhangerAnalysis:
        """Detect and analyze cliffhangers in video content.
        
        Args:
            video_features: Dictionary of video features
            audio_features: Optional audio features
            text_features: Optional text/dialogue features
            narrative_features: Optional narrative structure features
            timestamps: Array of timestamps
            
        Returns:
            CliffhangerAnalysis object with complete analysis
        """
        if timestamps is None:
            timestamps = np.arange(len(video_features.get('visual_features', [])))
            
        # Prepare features for cliffhanger analysis
        combined_features = self._prepare_cliffhanger_features(
            video_features, audio_features, text_features, narrative_features
        )
        
        # Run cliffhanger detection
        predictions = self._detect_cliffhanger_moments(combined_features)
        
        # Extract individual cliffhangers
        cliffhangers = self._extract_cliffhanger_moments(predictions, timestamps)
        
        # Analyze cliffhanger sequences
        sequences = self._analyze_cliffhanger_sequences(cliffhangers)
        
        # Create complete analysis
        analysis = self._create_cliffhanger_analysis(cliffhangers, sequences, predictions, timestamps)
        
        # Generate optimization recommendations
        self._generate_optimization_recommendations(analysis)
        
        return analysis
        
    def _prepare_cliffhanger_features(self, video_features: Dict[str, np.ndarray],
                                    audio_features: Optional[np.ndarray] = None,
                                    text_features: Optional[np.ndarray] = None,
                                    narrative_features: Optional[np.ndarray] = None) -> np.ndarray:
        """Prepare features specifically for cliffhanger analysis."""
        feature_components = []
        
        # Visual features (cuts, composition changes, facial expressions)
        if 'visual_features' in video_features:
            feature_components.append(video_features['visual_features'])
            
        # Audio features (music tension, dialogue patterns, silence)
        if audio_features is not None:
            feature_components.append(audio_features)
        elif 'audio_features' in video_features:
            feature_components.append(video_features['audio_features'])
            
        # Text features (dialogue content, question patterns)
        if text_features is not None:
            feature_components.append(text_features)
        elif 'text_features' in video_features:
            feature_components.append(video_features['text_features'])
            
        # Narrative features (plot points, tension curve)
        if narrative_features is not None:
            feature_components.append(narrative_features)
        elif 'narrative_features' in video_features:
            feature_components.append(video_features['narrative_features'])
            
        # Temporal features (pacing, rhythm changes)
        if 'temporal_features' in video_features:
            feature_components.append(video_features['temporal_features'])
            
        # Combine all features
        if feature_components:
            combined_features = np.concatenate(feature_components, axis=-1)
        else:
            # Fallback to basic visual features
            combined_features = video_features.get('visual_features', np.random.randn(100, 512))
            
        return combined_features
        
    def _detect_cliffhanger_moments(self, features: np.ndarray) -> Dict[str, np.ndarray]:
        """Run neural network detection of cliffhanger moments."""
        self.model.eval()
        
        with torch.no_grad():
            # Prepare input
            features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
            
            # Run model
            outputs = self.model(features_tensor)
            
            # Convert to numpy
            predictions = {
                'cliffhanger_logits': outputs['cliffhanger_logits'].cpu().numpy(),
                'intensity_logits': outputs['intensity_logits'].cpu().numpy(),
                'timing_logits': outputs['timing_logits'].cpu().numpy(),
                'tension_scores': outputs['tension_scores'].cpu().numpy(),
                'hook_strength': outputs['hook_strength'].cpu().numpy(),
                'engagement_scores': outputs['engagement_scores'].cpu().numpy(),
                'attention_weights': outputs['attention_weights'].cpu().numpy()
            }
            
        return predictions
        
    def _extract_cliffhanger_moments(self, predictions: Dict[str, np.ndarray],
                                   timestamps: np.ndarray) -> List[CliffhangerMoment]:
        """Extract cliffhanger moments from model predictions."""
        cliffhangers = []
        
        # Remove batch dimension
        cliffhanger_logits = predictions['cliffhanger_logits'][0]
        intensity_logits = predictions['intensity_logits'][0]
        timing_logits = predictions['timing_logits'][0]
        tension_scores = predictions['tension_scores'][0]
        hook_strength = predictions['hook_strength'][0]
        engagement_scores = predictions['engagement_scores'][0]
        
        # Convert to probabilities
        cliffhanger_probs = self._softmax(cliffhanger_logits)
        intensity_probs = self._softmax(intensity_logits)
        timing_probs = self._softmax(timing_logits)
        
        # Detect significant cliffhanger moments
        for i, timestamp in enumerate(timestamps):
            # Check if this moment has cliffhanger potential
            max_cliffhanger_prob = np.max(cliffhanger_probs[i])
            tension_score = tension_scores[i]
            hook_score = hook_strength[i]
            
            # Apply detection threshold
            if (max_cliffhanger_prob > self.detection_threshold and 
                tension_score > self.tension_threshold and
                hook_score > self.hook_strength_threshold):
                
                # Get cliffhanger type
                type_idx = np.argmax(cliffhanger_probs[i])
                cliffhanger_type = list(CliffhangerType)[type_idx]
                
                # Get intensity
                intensity_idx = np.argmax(intensity_probs[i])
                intensity = list(CliffhangerIntensity)[intensity_idx]
                
                # Get timing pattern
                timing_idx = np.argmax(timing_probs[i])
                timing_pattern = list(CliffhangerTiming)[timing_idx]
                
                # Calculate setup duration (look backward for tension buildup)
                setup_duration = self._calculate_setup_duration(tension_scores, i)
                
                # Calculate tension buildup rate
                tension_buildup = self._calculate_tension_buildup(tension_scores, i)
                
                # Estimate resolution delay
                resolution_delay = self._estimate_resolution_delay(cliffhanger_type, intensity)
                
                # Create cliffhanger moment
                cliffhanger = CliffhangerMoment(
                    timestamp=float(timestamp),
                    cliffhanger_type=cliffhanger_type,
                    intensity=intensity,
                    timing_pattern=timing_pattern,
                    setup_duration=setup_duration,
                    tension_buildup=tension_buildup,
                    resolution_delay=resolution_delay,
                    engagement_prediction=float(engagement_scores[i]),
                    hook_strength=float(hook_score),
                    context_description=self._generate_cliffhanger_description(
                        cliffhanger_type, intensity, timing_pattern
                    )
                )
                
                # Calculate optimization score
                cliffhanger.optimization_score = self._calculate_optimization_score(cliffhanger)
                
                # Generate improvement suggestions
                cliffhanger.improvement_suggestions = self._generate_improvement_suggestions(cliffhanger)
                
                cliffhangers.append(cliffhanger)
                
        return cliffhangers
        
    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """Compute softmax probabilities."""
        exp_x = np.exp(x - np.max(x, axis=-1, keepdims=True))
        return exp_x / np.sum(exp_x, axis=-1, keepdims=True)
        
    def _calculate_setup_duration(self, tension_scores: np.ndarray, current_idx: int) -> float:
        """Calculate how long the tension has been building up."""
        if current_idx == 0:
            return 0.0
            
        # Look backward for the start of tension buildup
        threshold = tension_scores[current_idx] * 0.5
        
        for i in range(current_idx - 1, -1, -1):
            if tension_scores[i] < threshold:
                return float(current_idx - i)
                
        return float(current_idx)  # Tension from the beginning
        
    def _calculate_tension_buildup(self, tension_scores: np.ndarray, current_idx: int) -> float:
        """Calculate the rate of tension buildup."""
        if current_idx == 0:
            return 0.0
            
        # Calculate slope of tension curve leading up to this point
        lookback = min(10, current_idx)
        start_idx = current_idx - lookback
        
        x = np.arange(lookback + 1)
        y = tension_scores[start_idx:current_idx + 1]
        
        # Simple linear regression slope
        if len(x) > 1:
            slope = np.polyfit(x, y, 1)[0]
            return max(0.0, float(slope))
        else:
            return 0.0
            
    def _estimate_resolution_delay(self, cliffhanger_type: CliffhangerType,
                                 intensity: CliffhangerIntensity) -> float:
        """Estimate how long viewers will wait for resolution."""
        # Base delays by type (in seconds)
        base_delays = {
            CliffhangerType.CHARACTER_DANGER: 60.0,
            CliffhangerType.PLOT_TWIST: 45.0,
            CliffhangerType.DRAMATIC_QUESTION: 30.0,
            CliffhangerType.UNRESOLVED_CONFLICT: 40.0,
            CliffhangerType.EMOTIONAL_PEAK: 25.0,
            CliffhangerType.REVELATION_CUTOFF: 35.0,
            CliffhangerType.DECISION_POINT: 20.0,
            CliffhangerType.SUSPENSE_BUILD: 50.0,
            CliffhangerType.FALSE_ENDING: 70.0,
            CliffhangerType.SETUP_PAYOFF: 30.0
        }
        
        base_delay = base_delays.get(cliffhanger_type, 30.0)
        intensity_multiplier = intensity.value / 2.0  # Scale by intensity
        
        return base_delay * intensity_multiplier
        
    def _generate_cliffhanger_description(self, cliffhanger_type: CliffhangerType,
                                        intensity: CliffhangerIntensity,
                                        timing: CliffhangerTiming) -> str:
        """Generate description for cliffhanger moment."""
        intensity_desc = {
            CliffhangerIntensity.MILD: "mild",
            CliffhangerIntensity.MODERATE: "moderate",
            CliffhangerIntensity.STRONG: "strong",
            CliffhangerIntensity.EXTREME: "extreme"
        }
        
        timing_desc = {
            CliffhangerTiming.END_OF_CONTENT: "at content end",
            CliffhangerTiming.MID_CONTENT: "mid-content",
            CliffhangerTiming.RAPID_SUCCESSION: "in quick succession",
            CliffhangerTiming.SLOW_BUILD: "with slow buildup",
            CliffhangerTiming.SUDDEN_CUTOFF: "with sudden cutoff"
        }
        
        type_desc = cliffhanger_type.value.replace('_', ' ')
        
        return f"{intensity_desc[intensity]} {type_desc} {timing_desc[timing]}"
        
    def _calculate_optimization_score(self, cliffhanger: CliffhangerMoment) -> float:
        """Calculate how well-optimized this cliffhanger is."""
        factors = []
        
        # Factor 1: Type effectiveness
        type_effectiveness = self.effectiveness_patterns['type_retention'].get(
            cliffhanger.cliffhanger_type.value, 0.5
        )
        factors.append(type_effectiveness)
        
        # Factor 2: Timing effectiveness
        timing_effectiveness = self.effectiveness_patterns['timing_effectiveness'].get(
            cliffhanger.timing_pattern.value, 0.5
        )
        factors.append(timing_effectiveness)
        
        # Factor 3: Intensity appropriateness
        intensity_multiplier = self.effectiveness_patterns['intensity_multipliers'].get(
            cliffhanger.intensity.value, 0.5
        )
        factors.append(intensity_multiplier)
        
        # Factor 4: Buildup quality
        buildup_quality = min(1.0, cliffhanger.tension_buildup * 2)
        factors.append(buildup_quality)
        
        # Factor 5: Hook strength
        factors.append(cliffhanger.hook_strength)
        
        return np.mean(factors)
        
    def _generate_improvement_suggestions(self, cliffhanger: CliffhangerMoment) -> List[str]:
        """Generate suggestions for improving cliffhanger effectiveness."""
        suggestions = []
        
        # Low hook strength
        if cliffhanger.hook_strength < 0.6:
            suggestions.append("Strengthen the hook with more compelling stakes or mystery")
            
        # Poor timing
        if cliffhanger.timing_pattern == CliffhangerTiming.RAPID_SUCCESSION:
            suggestions.append("Space out cliffhangers to avoid overwhelming viewers")
            
        # Insufficient buildup
        if cliffhanger.tension_buildup < 0.3:
            suggestions.append("Build more tension leading up to the cliffhanger moment")
            
        # Low intensity for high-stakes situations
        if (cliffhanger.cliffhanger_type in [CliffhangerType.CHARACTER_DANGER, CliffhangerType.PLOT_TWIST] and
            cliffhanger.intensity.value < 3):
            suggestions.append("Increase emotional intensity for maximum impact")
            
        # Setup duration issues
        if cliffhanger.setup_duration > 30:
            suggestions.append("Shorten setup to maintain pacing")
        elif cliffhanger.setup_duration < 5:
            suggestions.append("Extend setup for better tension building")
            
        return suggestions
        
    def _analyze_cliffhanger_sequences(self, cliffhangers: List[CliffhangerMoment]) -> List[CliffhangerSequence]:
        """Analyze sequences and patterns of cliffhangers."""
        if len(cliffhangers) < 2:
            return []
            
        sequences = []
        
        # Group nearby cliffhangers into sequences
        current_sequence = [cliffhangers[0]]
        sequence_gap_threshold = 60.0  # 60 seconds
        
        for i in range(1, len(cliffhangers)):
            current_cliff = cliffhangers[i]
            previous_cliff = current_sequence[-1]
            
            time_gap = current_cliff.timestamp - previous_cliff.timestamp
            
            if time_gap <= sequence_gap_threshold:
                current_sequence.append(current_cliff)
            else:
                # Finalize current sequence
                if len(current_sequence) > 1:
                    sequence = self._create_cliffhanger_sequence(current_sequence)
                    sequences.append(sequence)
                    
                # Start new sequence
                current_sequence = [current_cliff]
                
        # Add final sequence
        if len(current_sequence) > 1:
            sequence = self._create_cliffhanger_sequence(current_sequence)
            sequences.append(sequence)
            
        return sequences
        
    def _create_cliffhanger_sequence(self, cliffhangers: List[CliffhangerMoment]) -> CliffhangerSequence:
        """Create a cliffhanger sequence from a list of cliffhangers."""
        sequence = CliffhangerSequence(cliffhangers=cliffhangers)
        
        # Determine sequence type
        sequence.sequence_type = self._determine_sequence_type(cliffhangers)
        
        # Calculate overall effectiveness
        effectiveness_scores = [c.optimization_score for c in cliffhangers]
        sequence.overall_effectiveness = np.mean(effectiveness_scores)
        
        # Calculate pacing quality
        sequence.pacing_quality = self._calculate_pacing_quality(cliffhangers)
        
        # Estimate viewer retention
        engagement_scores = [c.engagement_prediction for c in cliffhangers]
        sequence.viewer_retention_prediction = np.mean(engagement_scores)
        
        # Resolution satisfaction (simplified)
        sequence.resolution_satisfaction = 0.7  # Would need resolution analysis
        
        return sequence
        
    def _determine_sequence_type(self, cliffhangers: List[CliffhangerMoment]) -> str:
        """Determine the type of cliffhanger sequence."""
        if len(cliffhangers) < 2:
            return "single"
            
        # Check for escalating intensity
        intensities = [c.intensity.value for c in cliffhangers]
        if all(intensities[i] <= intensities[i+1] for i in range(len(intensities)-1)):
            return "escalating"
        elif all(intensities[i] >= intensities[i+1] for i in range(len(intensities)-1)):
            return "de-escalating"
            
        # Check for parallel cliffhangers (similar timing)
        timing_types = [c.timing_pattern for c in cliffhangers]
        if len(set(timing_types)) == 1:
            return "parallel"
            
        # Check for nested cliffhangers
        types = [c.cliffhanger_type for c in cliffhangers]
        if len(set(types)) > len(types) * 0.7:  # High variety
            return "nested"
            
        return "complex"
        
    def _calculate_pacing_quality(self, cliffhangers: List[CliffhangerMoment]) -> float:
        """Calculate the pacing quality of a cliffhanger sequence."""
        if len(cliffhangers) < 2:
            return 0.5
            
        # Calculate time gaps between cliffhangers
        gaps = [cliffhangers[i+1].timestamp - cliffhangers[i].timestamp 
                for i in range(len(cliffhangers)-1)]
                
        # Good pacing has consistent but not too frequent cliffhangers
        avg_gap = np.mean(gaps)
        gap_variance = np.var(gaps)
        
        # Ideal gap is around 30-60 seconds
        gap_quality = 1.0 - abs(avg_gap - 45) / 45
        gap_quality = max(0, gap_quality)
        
        # Low variance indicates consistent pacing
        consistency_quality = max(0, 1.0 - gap_variance / 100)
        
        return (gap_quality + consistency_quality) / 2
        
    def _create_cliffhanger_analysis(self, cliffhangers: List[CliffhangerMoment],
                                   sequences: List[CliffhangerSequence],
                                   predictions: Dict[str, np.ndarray],
                                   timestamps: np.ndarray) -> CliffhangerAnalysis:
        """Create complete cliffhanger analysis."""
        analysis = CliffhangerAnalysis(
            individual_cliffhangers=cliffhangers,
            cliffhanger_sequences=sequences
        )
        
        # Create overall tension curve
        analysis.overall_tension_curve = predictions['tension_scores'][0]
        
        # Find optimal cut points
        analysis.optimal_cut_points = self._find_optimal_cut_points(
            cliffhangers, analysis.overall_tension_curve, timestamps
        )
        
        # Calculate retention predictions
        analysis.retention_predictions = self._calculate_retention_predictions(
            cliffhangers, timestamps
        )
        
        # Calculate content stickiness
        analysis.content_stickiness = self._calculate_content_stickiness(cliffhangers)
        
        # Calculate binge potential
        analysis.binge_potential = self._calculate_binge_potential(sequences)
        
        return analysis
        
    def _find_optimal_cut_points(self, cliffhangers: List[CliffhangerMoment],
                               tension_curve: np.ndarray,
                               timestamps: np.ndarray) -> List[float]:
        """Find optimal points to cut content for maximum cliffhanger effect."""
        cut_points = []
        
        # Strategy 1: Cut right at peak cliffhangers
        high_impact_cliffhangers = [c for c in cliffhangers if c.optimization_score > 0.7]
        for cliffhanger in high_impact_cliffhangers:
            cut_points.append(cliffhanger.timestamp)
            
        # Strategy 2: Cut at tension peaks
        if len(tension_curve) > 10:
            peaks, _ = signal.find_peaks(tension_curve, height=0.7, distance=30)
            for peak_idx in peaks:
                if peak_idx < len(timestamps):
                    cut_points.append(timestamps[peak_idx])
                    
        # Strategy 3: Cut before resolution of major cliffhangers
        for cliffhanger in cliffhangers:
            if cliffhanger.intensity.value >= 3:  # Strong or extreme
                # Cut slightly before expected resolution
                resolution_time = cliffhanger.timestamp + cliffhanger.resolution_delay * 0.8
                cut_points.append(resolution_time)
                
        # Remove duplicates and sort
        cut_points = sorted(list(set(cut_points)))
        
        return cut_points
        
    def _calculate_retention_predictions(self, cliffhangers: List[CliffhangerMoment],
                                       timestamps: np.ndarray) -> Dict[float, float]:
        """Calculate viewer retention predictions at different time points."""
        retention = {}
        
        base_retention = 0.8  # Starting retention rate
        decay_rate = 0.02     # Natural decay per minute
        
        for timestamp in timestamps[::30]:  # Sample every 30 frames
            # Calculate time-based decay
            time_minutes = timestamp / 60.0
            time_retention = base_retention * np.exp(-decay_rate * time_minutes)
            
            # Boost from nearby cliffhangers
            cliffhanger_boost = 0.0
            for cliffhanger in cliffhangers:
                time_diff = abs(timestamp - cliffhanger.timestamp)
                if time_diff <= cliffhanger.resolution_delay:
                    # Within the "hook window"
                    distance_factor = 1.0 - (time_diff / cliffhanger.resolution_delay)
                    boost = (cliffhanger.hook_strength * cliffhanger.intensity.value / 4.0 * 
                           distance_factor * 0.3)
                    cliffhanger_boost = max(cliffhanger_boost, boost)
                    
            final_retention = min(1.0, time_retention + cliffhanger_boost)
            retention[float(timestamp)] = final_retention
            
        return retention
        
    def _calculate_content_stickiness(self, cliffhangers: List[CliffhangerMoment]) -> float:
        """Calculate overall content stickiness based on cliffhangers."""
        if not cliffhangers:
            return 0.3
            
        # Factor 1: Average hook strength
        avg_hook_strength = np.mean([c.hook_strength for c in cliffhangers])
        
        # Factor 2: Cliffhanger density
        if len(cliffhangers) > 1:
            total_time = cliffhangers[-1].timestamp - cliffhangers[0].timestamp
            density = len(cliffhangers) / (total_time / 60)  # Per minute
            density_factor = min(1.0, density / 2.0)  # Normalize
        else:
            density_factor = 0.5
            
        # Factor 3: Intensity distribution
        intensities = [c.intensity.value for c in cliffhangers]
        intensity_factor = np.mean(intensities) / 4.0
        
        # Factor 4: Type variety
        types = set(c.cliffhanger_type for c in cliffhangers)
        variety_factor = len(types) / len(CliffhangerType)
        
        stickiness = (avg_hook_strength + density_factor + 
                     intensity_factor + variety_factor) / 4.0
        
        return min(1.0, stickiness)
        
    def _calculate_binge_potential(self, sequences: List[CliffhangerSequence]) -> float:
        """Calculate potential for binge-watching based on cliffhanger sequences."""
        if not sequences:
            return 0.3
            
        # Factor 1: Sequence effectiveness
        avg_effectiveness = np.mean([s.overall_effectiveness for s in sequences])
        
        # Factor 2: Sequence length and complexity
        sequence_lengths = [len(s.cliffhangers) for s in sequences]
        avg_length = np.mean(sequence_lengths)
        length_factor = min(1.0, avg_length / 5.0)
        
        # Factor 3: Viewer retention prediction
        avg_retention = np.mean([s.viewer_retention_prediction for s in sequences])
        
        binge_potential = (avg_effectiveness + length_factor + avg_retention) / 3.0
        
        return min(1.0, binge_potential)
        
    def _generate_optimization_recommendations(self, analysis: CliffhangerAnalysis):
        """Generate optimization recommendations for the content."""
        recommendations = []
        
        # Overall cliffhanger count
        cliffhanger_count = len(analysis.individual_cliffhangers)
        if cliffhanger_count == 0:
            recommendations.append("Add cliffhangers to improve viewer retention")
        elif cliffhanger_count > 10:
            recommendations.append("Reduce cliffhanger density to avoid overwhelming viewers")
            
        # Content stickiness
        if analysis.content_stickiness < 0.5:
            recommendations.append("Strengthen cliffhangers with higher stakes and better pacing")
            
        # Binge potential
        if analysis.binge_potential < 0.4:
            recommendations.append("Create longer cliffhanger sequences for better binge-watching")
            
        # Sequence analysis
        if analysis.cliffhanger_sequences:
            avg_pacing = np.mean([s.pacing_quality for s in analysis.cliffhanger_sequences])
            if avg_pacing < 0.5:
                recommendations.append("Improve cliffhanger pacing for better flow")
        else:
            recommendations.append("Create cliffhanger sequences instead of isolated moments")
            
        # Optimization scores
        if analysis.individual_cliffhangers:
            avg_optimization = np.mean([c.optimization_score for c in analysis.individual_cliffhangers])
            if avg_optimization < 0.6:
                recommendations.append("Optimize existing cliffhangers for maximum effectiveness")
                
        analysis.recommendations = recommendations
        
    def get_cliffhanger_insights(self, analysis: CliffhangerAnalysis) -> Dict[str, Any]:
        """Get insights about cliffhanger usage for content optimization."""
        insights = {
            'cliffhanger_count': len(analysis.individual_cliffhangers),
            'sequence_count': len(analysis.cliffhanger_sequences),
            'content_stickiness': analysis.content_stickiness,
            'binge_potential': analysis.binge_potential,
            'optimal_cut_points': len(analysis.optimal_cut_points),
            'cliffhanger_types': {},
            'intensity_distribution': {},
            'timing_patterns': {},
            'recommendations': analysis.recommendations
        }
        
        if analysis.individual_cliffhangers:
            # Analyze cliffhanger types
            type_counts = {}
            for cliffhanger in analysis.individual_cliffhangers:
                type_name = cliffhanger.cliffhanger_type.value
                type_counts[type_name] = type_counts.get(type_name, 0) + 1
            insights['cliffhanger_types'] = type_counts
            
            # Analyze intensity distribution
            intensity_counts = {}
            for cliffhanger in analysis.individual_cliffhangers:
                intensity_name = cliffhanger.intensity.name
                intensity_counts[intensity_name] = intensity_counts.get(intensity_name, 0) + 1
            insights['intensity_distribution'] = intensity_counts
            
            # Analyze timing patterns
            timing_counts = {}
            for cliffhanger in analysis.individual_cliffhangers:
                timing_name = cliffhanger.timing_pattern.value
                timing_counts[timing_name] = timing_counts.get(timing_name, 0) + 1
            insights['timing_patterns'] = timing_counts
            
        return insights