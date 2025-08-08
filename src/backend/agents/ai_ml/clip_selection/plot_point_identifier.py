"""Plot Point Identification System for Narrative Intelligence.

This module identifies critical plot points, turning points, and narrative beats
within video content to understand story structure and pacing.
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
from sklearn.cluster import DBSCAN

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager


class PlotPointType(Enum):
    """Types of plot points in narrative structure."""
    OPENING = "opening"                    # Story opening
    INCITING_INCIDENT = "inciting_incident"  # Event that starts the main conflict
    FIRST_PLOT_POINT = "first_plot_point"   # End of Act I
    FIRST_PINCH_POINT = "first_pinch_point"  # Pressure from antagonist
    MIDPOINT = "midpoint"                  # Major revelation or shift
    SECOND_PINCH_POINT = "second_pinch_point"  # Increased pressure
    SECOND_PLOT_POINT = "second_plot_point"  # End of Act II
    CLIMAX = "climax"                      # Final confrontation
    RESOLUTION = "resolution"              # Story conclusion
    TWIST = "twist"                        # Unexpected revelation
    REVEAL = "reveal"                      # Important information disclosed
    CONFLICT_ESCALATION = "conflict_escalation"  # Tension increases
    DECISION_POINT = "decision_point"      # Character makes important choice
    REVERSAL = "reversal"                  # Fortune changes
    RECOGNITION = "recognition"            # Character realizes something
    HOOK = "hook"                         # Attention-grabbing moment
    CLIFFHANGER = "cliffhanger"           # Unresolved tension


class PlotIntensity(Enum):
    """Intensity levels of plot points."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class PlotPoint:
    """Represents a specific plot point in the narrative."""
    timestamp: float
    point_type: PlotPointType
    intensity: PlotIntensity
    confidence: float
    description: str
    context: Dict[str, Any] = field(default_factory=dict)
    impact_score: float = 0.0
    engagement_prediction: float = 0.0
    preceding_tension: float = 0.0
    following_release: float = 0.0
    narrative_function: str = ""
    clip_potential: float = 0.0


@dataclass
class PlotStructure:
    """Represents the overall plot structure of content."""
    plot_points: List[PlotPoint] = field(default_factory=list)
    act_boundaries: List[float] = field(default_factory=list)
    tension_curve: np.ndarray = field(default_factory=lambda: np.array([]))
    pacing_analysis: Dict[str, Any] = field(default_factory=dict)
    structure_quality: float = 0.0
    engagement_potential: float = 0.0
    optimal_clip_points: List[Tuple[float, float]] = field(default_factory=list)


class PlotPointNetwork(nn.Module):
    """Neural network for plot point detection and classification."""
    
    def __init__(self, input_dim: int = 512, hidden_dim: int = 256, sequence_length: int = 100):
        super().__init__()
        
        self.sequence_length = sequence_length
        
        # Temporal CNN for local pattern detection
        self.temporal_conv = nn.Sequential(
            nn.Conv1d(input_dim, hidden_dim, kernel_size=7, padding=3),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Conv1d(hidden_dim, hidden_dim, kernel_size=5, padding=2),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(),
            nn.Conv1d(hidden_dim, hidden_dim//2, kernel_size=3, padding=1),
            nn.BatchNorm1d(hidden_dim//2),
            nn.ReLU()
        )
        
        # LSTM for long-term dependencies
        self.lstm = nn.LSTM(
            hidden_dim//2, 
            hidden_dim//2, 
            num_layers=2,
            batch_first=True,
            bidirectional=True,
            dropout=0.3
        )
        
        # Attention mechanism for plot point detection
        self.attention = nn.MultiheadAttention(
            embed_dim=hidden_dim,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Plot point classifier
        self.point_classifier = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim//2),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim//2, len(PlotPointType))
        )
        
        # Intensity predictor
        self.intensity_predictor = nn.Sequential(
            nn.Linear(hidden_dim, 64),
            nn.ReLU(),
            nn.Linear(64, len(PlotIntensity))
        )
        
        # Confidence scorer
        self.confidence_scorer = nn.Sequential(
            nn.Linear(hidden_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Impact scorer
        self.impact_scorer = nn.Sequential(
            nn.Linear(hidden_dim + len(PlotPointType), 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> Dict[str, torch.Tensor]:
        """Detect plot points in sequence.
        
        Args:
            x: Input sequence [batch, seq_len, feature_dim]
            mask: Padding mask [batch, seq_len]
            
        Returns:
            Dictionary containing plot point predictions
        """
        batch_size, seq_len, _ = x.shape
        
        # Temporal convolution
        x_conv = x.transpose(1, 2)  # [batch, features, seq_len]
        conv_out = self.temporal_conv(x_conv)
        conv_out = conv_out.transpose(1, 2)  # [batch, seq_len, hidden]
        
        # LSTM processing
        if mask is not None:
            # Pack padded sequence for LSTM
            lengths = (~mask).sum(dim=1).cpu()
            packed_input = nn.utils.rnn.pack_padded_sequence(
                conv_out, lengths, batch_first=True, enforce_sorted=False
            )
            lstm_out, _ = self.lstm(packed_input)
            lstm_out, _ = nn.utils.rnn.pad_packed_sequence(lstm_out, batch_first=True)
        else:
            lstm_out, _ = self.lstm(conv_out)
            
        # Attention for important moments
        attn_out, attention_weights = self.attention(lstm_out, lstm_out, lstm_out, key_padding_mask=mask)
        
        # Plot point classification
        point_logits = self.point_classifier(attn_out)
        
        # Intensity prediction
        intensity_logits = self.intensity_predictor(attn_out)
        
        # Confidence scoring
        confidence_scores = self.confidence_scorer(attn_out)
        
        # Impact scoring (combine features with plot type predictions)
        point_probs = F.softmax(point_logits, dim=-1)
        combined_features = torch.cat([attn_out, point_probs], dim=-1)
        impact_scores = self.impact_scorer(combined_features)
        
        return {
            'point_logits': point_logits,
            'intensity_logits': intensity_logits,
            'confidence_scores': confidence_scores.squeeze(-1),
            'impact_scores': impact_scores.squeeze(-1),
            'attention_weights': attention_weights,
            'features': attn_out
        }


class PlotPointIdentifier(BaseModel):
    """Identifies plot points and analyzes narrative structure."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize plot point network
        self.model = PlotPointNetwork(
            input_dim=self.config.get('plot_input_dim', 512),
            hidden_dim=self.config.get('plot_hidden_dim', 256),
            sequence_length=self.config.get('plot_sequence_length', 100)
        )
        
        # Move to GPU if available
        self.device = self.gpu_manager.get_optimal_device()
        self.model.to(self.device)
        
        # Configuration thresholds
        self.confidence_threshold = self.config.get('plot_confidence_threshold', 0.6)
        self.impact_threshold = self.config.get('plot_impact_threshold', 0.5)
        self.cluster_eps = self.config.get('plot_cluster_eps', 5.0)
        self.cluster_min_samples = self.config.get('plot_cluster_min_samples', 2)
        
        # Plot point templates for classical story structures
        self.story_templates = self._initialize_story_templates()
        
    def _initialize_story_templates(self) -> Dict[str, Dict[PlotPointType, float]]:
        """Initialize templates for common story structures."""
        templates = {}
        
        # Three-Act Structure
        templates['three_act'] = {
            PlotPointType.OPENING: 0.0,
            PlotPointType.INCITING_INCIDENT: 0.1,
            PlotPointType.FIRST_PLOT_POINT: 0.25,
            PlotPointType.FIRST_PINCH_POINT: 0.37,
            PlotPointType.MIDPOINT: 0.5,
            PlotPointType.SECOND_PINCH_POINT: 0.63,
            PlotPointType.SECOND_PLOT_POINT: 0.75,
            PlotPointType.CLIMAX: 0.85,
            PlotPointType.RESOLUTION: 0.95
        }
        
        # Hero's Journey
        templates['hero_journey'] = {
            PlotPointType.OPENING: 0.0,
            PlotPointType.INCITING_INCIDENT: 0.12,
            PlotPointType.FIRST_PLOT_POINT: 0.2,
            PlotPointType.FIRST_PINCH_POINT: 0.35,
            PlotPointType.MIDPOINT: 0.5,
            PlotPointType.SECOND_PINCH_POINT: 0.65,
            PlotPointType.CLIMAX: 0.8,
            PlotPointType.RESOLUTION: 0.9
        }
        
        # Short Form Content
        templates['short_form'] = {
            PlotPointType.HOOK: 0.0,
            PlotPointType.INCITING_INCIDENT: 0.15,
            PlotPointType.CONFLICT_ESCALATION: 0.4,
            PlotPointType.CLIMAX: 0.7,
            PlotPointType.RESOLUTION: 0.85
        }
        
        return templates
        
    def identify_plot_points(self, video_features: Dict[str, np.ndarray],
                           audio_features: Optional[np.ndarray] = None,
                           text_features: Optional[np.ndarray] = None,
                           timestamps: Optional[np.ndarray] = None) -> PlotStructure:
        """Identify plot points in video content.
        
        Args:
            video_features: Dictionary of video features
            audio_features: Optional audio features
            text_features: Optional text/dialogue features
            timestamps: Array of timestamps
            
        Returns:
            PlotStructure object with identified plot points
        """
        if timestamps is None:
            timestamps = np.arange(len(video_features.get('visual_features', [])))
            
        # Prepare narrative features
        narrative_features = self._prepare_narrative_features(
            video_features, audio_features, text_features
        )
        
        # Run plot point detection
        plot_predictions = self._detect_plot_points(narrative_features)
        
        # Extract plot points
        plot_points = self._extract_plot_points(plot_predictions, timestamps)
        
        # Analyze plot structure
        plot_structure = self._analyze_plot_structure(plot_points, timestamps)
        
        # Calculate engagement metrics
        self._calculate_engagement_metrics(plot_structure, narrative_features)
        
        # Find optimal clip points
        plot_structure.optimal_clip_points = self._find_optimal_clip_points(plot_structure)
        
        return plot_structure
        
    def _prepare_narrative_features(self, video_features: Dict[str, np.ndarray],
                                  audio_features: Optional[np.ndarray] = None,
                                  text_features: Optional[np.ndarray] = None) -> np.ndarray:
        """Prepare features for narrative analysis."""
        feature_components = []
        
        # Visual features (scene changes, composition, movement)
        if 'visual_features' in video_features:
            feature_components.append(video_features['visual_features'])
            
        # Audio features (music, dialogue, sound effects)
        if audio_features is not None:
            feature_components.append(audio_features)
        elif 'audio_features' in video_features:
            feature_components.append(video_features['audio_features'])
            
        # Text features (dialogue, narration)
        if text_features is not None:
            feature_components.append(text_features)
        elif 'text_features' in video_features:
            feature_components.append(video_features['text_features'])
            
        # Emotional features (tension, excitement)
        if 'emotion_features' in video_features:
            feature_components.append(video_features['emotion_features'])
            
        # Temporal features (pacing, rhythm)
        if 'temporal_features' in video_features:
            feature_components.append(video_features['temporal_features'])
            
        # Combine all features
        if feature_components:
            combined_features = np.concatenate(feature_components, axis=-1)
        else:
            # Fallback to basic visual features
            combined_features = video_features.get('visual_features', np.random.randn(100, 512))
            
        return combined_features
        
    def _detect_plot_points(self, narrative_features: np.ndarray) -> Dict[str, np.ndarray]:
        """Run neural network detection of plot points."""
        self.model.eval()
        
        with torch.no_grad():
            # Prepare input
            features_tensor = torch.FloatTensor(narrative_features).unsqueeze(0).to(self.device)
            
            # Run model
            outputs = self.model(features_tensor)
            
            # Convert to numpy
            predictions = {
                'point_logits': outputs['point_logits'].cpu().numpy(),
                'intensity_logits': outputs['intensity_logits'].cpu().numpy(),
                'confidence_scores': outputs['confidence_scores'].cpu().numpy(),
                'impact_scores': outputs['impact_scores'].cpu().numpy(),
                'attention_weights': outputs['attention_weights'].cpu().numpy(),
                'features': outputs['features'].cpu().numpy()
            }
            
        return predictions
        
    def _extract_plot_points(self, predictions: Dict[str, np.ndarray],
                           timestamps: np.ndarray) -> List[PlotPoint]:
        """Extract plot points from model predictions."""
        plot_points = []
        
        # Get predictions for sequence
        point_logits = predictions['point_logits'][0]  # Remove batch dimension
        intensity_logits = predictions['intensity_logits'][0]
        confidence_scores = predictions['confidence_scores'][0]
        impact_scores = predictions['impact_scores'][0]
        
        # Convert logits to probabilities
        point_probs = self._softmax(point_logits, axis=-1)
        intensity_probs = self._softmax(intensity_logits, axis=-1)
        
        # Find significant moments
        for i, timestamp in enumerate(timestamps):
            confidence = confidence_scores[i]
            impact = impact_scores[i]
            
            # Only consider moments above confidence threshold
            if confidence > self.confidence_threshold:
                # Get most likely plot point type
                point_type_idx = np.argmax(point_probs[i])
                point_type = list(PlotPointType)[point_type_idx]
                point_confidence = point_probs[i][point_type_idx]
                
                # Get intensity
                intensity_idx = np.argmax(intensity_probs[i])
                intensity = list(PlotIntensity)[intensity_idx]
                
                # Create plot point if significant enough
                if point_confidence > 0.4 and impact > self.impact_threshold:
                    plot_point = PlotPoint(
                        timestamp=float(timestamp),
                        point_type=point_type,
                        intensity=intensity,
                        confidence=float(confidence),
                        description=self._generate_plot_description(point_type, intensity, point_confidence),
                        impact_score=float(impact),
                        engagement_prediction=float(point_confidence * impact),
                        preceding_tension=float(np.mean(impact_scores[max(0, i-5):i])) if i > 0 else 0.0,
                        following_release=float(np.mean(impact_scores[i:min(len(impact_scores), i+5)])),
                        narrative_function=self._get_narrative_function(point_type),
                        clip_potential=float(self._calculate_clip_potential(point_type, intensity, impact))
                    )
                    
                    plot_points.append(plot_point)
                    
        # Remove duplicates and nearby points
        plot_points = self._cluster_nearby_points(plot_points)
        
        return plot_points
        
    def _softmax(self, x: np.ndarray, axis: int = -1) -> np.ndarray:
        """Compute softmax probabilities."""
        exp_x = np.exp(x - np.max(x, axis=axis, keepdims=True))
        return exp_x / np.sum(exp_x, axis=axis, keepdims=True)
        
    def _generate_plot_description(self, point_type: PlotPointType, intensity: PlotIntensity,
                                 confidence: float) -> str:
        """Generate description for plot point."""
        descriptions = {
            PlotPointType.OPENING: f"Story opening ({intensity.name.lower()} intensity)",
            PlotPointType.INCITING_INCIDENT: f"Inciting incident triggers main conflict ({confidence:.1%} confidence)",
            PlotPointType.FIRST_PLOT_POINT: f"First act conclusion, story direction established",
            PlotPointType.MIDPOINT: f"Major story shift or revelation ({intensity.name.lower()} impact)",
            PlotPointType.CLIMAX: f"Story climax and peak tension ({confidence:.1%} confidence)",
            PlotPointType.RESOLUTION: f"Story resolution and closure",
            PlotPointType.TWIST: f"Unexpected plot twist ({intensity.name.lower()} surprise)",
            PlotPointType.REVEAL: f"Important information revealed",
            PlotPointType.CONFLICT_ESCALATION: f"Tension and conflict intensify",
            PlotPointType.DECISION_POINT: f"Critical character decision moment",
            PlotPointType.HOOK: f"Attention-grabbing hook ({intensity.name.lower()} engagement)",
            PlotPointType.CLIFFHANGER: f"Unresolved tension creates cliffhanger"
        }
        
        return descriptions.get(point_type, f"{point_type.value} ({confidence:.1%} confidence)")
        
    def _get_narrative_function(self, point_type: PlotPointType) -> str:
        """Get the narrative function of a plot point."""
        functions = {
            PlotPointType.OPENING: "Establishes context and tone",
            PlotPointType.INCITING_INCIDENT: "Initiates main story conflict",
            PlotPointType.FIRST_PLOT_POINT: "Commits protagonist to journey",
            PlotPointType.MIDPOINT: "Shifts story direction or reveals truth",
            PlotPointType.CLIMAX: "Resolves main conflict",
            PlotPointType.RESOLUTION: "Provides closure and new normal",
            PlotPointType.TWIST: "Surprises audience, reframes story",
            PlotPointType.REVEAL: "Provides crucial information",
            PlotPointType.HOOK: "Captures viewer attention",
            PlotPointType.CLIFFHANGER: "Creates anticipation for continuation"
        }
        
        return functions.get(point_type, "Advances narrative")
        
    def _calculate_clip_potential(self, point_type: PlotPointType, intensity: PlotIntensity,
                                impact: float) -> float:
        """Calculate how good this plot point would be for a clip."""
        # Base scores for different plot point types
        type_scores = {
            PlotPointType.CLIMAX: 0.9,
            PlotPointType.TWIST: 0.8,
            PlotPointType.HOOK: 0.85,
            PlotPointType.CLIFFHANGER: 0.9,
            PlotPointType.REVEAL: 0.7,
            PlotPointType.CONFLICT_ESCALATION: 0.75,
            PlotPointType.DECISION_POINT: 0.65,
            PlotPointType.INCITING_INCIDENT: 0.7,
            PlotPointType.MIDPOINT: 0.6
        }
        
        base_score = type_scores.get(point_type, 0.4)
        intensity_multiplier = intensity.value / 4.0  # Normalize to 0-1
        
        return min(1.0, base_score * intensity_multiplier * impact)
        
    def _cluster_nearby_points(self, plot_points: List[PlotPoint]) -> List[PlotPoint]:
        """Cluster nearby plot points to remove duplicates."""
        if len(plot_points) < 2:
            return plot_points
            
        # Extract timestamps for clustering
        timestamps = np.array([[p.timestamp] for p in plot_points])
        
        # Use DBSCAN to cluster nearby points
        clustering = DBSCAN(eps=self.cluster_eps, min_samples=self.cluster_min_samples)
        clusters = clustering.fit_predict(timestamps)
        
        # Keep the best point from each cluster
        clustered_points = []
        for cluster_id in set(clusters):
            if cluster_id == -1:  # Noise points (keep all)
                noise_points = [p for i, p in enumerate(plot_points) if clusters[i] == cluster_id]
                clustered_points.extend(noise_points)
            else:
                # Keep the point with highest confidence * impact
                cluster_points = [p for i, p in enumerate(plot_points) if clusters[i] == cluster_id]
                best_point = max(cluster_points, key=lambda x: x.confidence * x.impact_score)
                clustered_points.append(best_point)
                
        # Sort by timestamp
        clustered_points.sort(key=lambda x: x.timestamp)
        
        return clustered_points
        
    def _analyze_plot_structure(self, plot_points: List[PlotPoint],
                              timestamps: np.ndarray) -> PlotStructure:
        """Analyze overall plot structure."""
        structure = PlotStructure(plot_points=plot_points)
        
        # Calculate tension curve
        structure.tension_curve = self._calculate_tension_curve(plot_points, timestamps)
        
        # Identify act boundaries
        structure.act_boundaries = self._identify_act_boundaries(plot_points, timestamps)
        
        # Analyze pacing
        structure.pacing_analysis = self._analyze_pacing(plot_points, timestamps)
        
        # Calculate structure quality
        structure.structure_quality = self._calculate_structure_quality(plot_points, timestamps)
        
        # Calculate engagement potential
        structure.engagement_potential = self._calculate_engagement_potential(plot_points)
        
        return structure
        
    def _calculate_tension_curve(self, plot_points: List[PlotPoint],
                               timestamps: np.ndarray) -> np.ndarray:
        """Calculate tension curve based on plot points."""
        tension_curve = np.zeros(len(timestamps))
        
        # Base tension from impact scores
        for point in plot_points:
            # Find closest timestamp index
            idx = np.argmin(np.abs(timestamps - point.timestamp))
            
            # Add tension spike at plot point
            tension_value = point.impact_score * point.intensity.value / 4.0
            
            # Create tension spike with falloff
            for i in range(max(0, idx-10), min(len(tension_curve), idx+10)):
                distance = abs(i - idx)
                falloff = max(0, 1.0 - distance / 10.0)
                tension_curve[i] = max(tension_curve[i], tension_value * falloff)
                
        # Smooth the curve
        if len(tension_curve) > 10:
            tension_curve = signal.savgol_filter(tension_curve, window_length=11, polyorder=3)
            
        return tension_curve
        
    def _identify_act_boundaries(self, plot_points: List[PlotPoint],
                               timestamps: np.ndarray) -> List[float]:
        """Identify act boundaries based on plot points."""
        boundaries = [timestamps[0]]  # Start of content
        
        # Look for key structural plot points
        total_duration = timestamps[-1] - timestamps[0]
        
        # Find first plot point (end of Act I)
        first_plot_points = [p for p in plot_points if p.point_type == PlotPointType.FIRST_PLOT_POINT]
        if first_plot_points:
            boundaries.append(first_plot_points[0].timestamp)
        else:
            # Estimate at 25% mark
            boundaries.append(timestamps[0] + total_duration * 0.25)
            
        # Find second plot point (end of Act II)
        second_plot_points = [p for p in plot_points if p.point_type == PlotPointType.SECOND_PLOT_POINT]
        if second_plot_points:
            boundaries.append(second_plot_points[0].timestamp)
        else:
            # Estimate at 75% mark
            boundaries.append(timestamps[0] + total_duration * 0.75)
            
        boundaries.append(timestamps[-1])  # End of content
        
        return sorted(set(boundaries))  # Remove duplicates and sort
        
    def _analyze_pacing(self, plot_points: List[PlotPoint],
                       timestamps: np.ndarray) -> Dict[str, Any]:
        """Analyze story pacing."""
        if len(plot_points) < 2:
            return {'average_gap': 0, 'pacing_variance': 0, 'density': 0}
            
        # Calculate gaps between plot points
        gaps = [plot_points[i+1].timestamp - plot_points[i].timestamp 
                for i in range(len(plot_points) - 1)]
                
        total_duration = timestamps[-1] - timestamps[0]
        
        return {
            'average_gap': np.mean(gaps) if gaps else 0,
            'pacing_variance': np.var(gaps) if gaps else 0,
            'density': len(plot_points) / total_duration if total_duration > 0 else 0,
            'plot_point_count': len(plot_points),
            'gaps': gaps
        }
        
    def _calculate_structure_quality(self, plot_points: List[PlotPoint],
                                   timestamps: np.ndarray) -> float:
        """Calculate overall structure quality."""
        quality_factors = []
        
        # Factor 1: Presence of key plot points
        key_types = {PlotPointType.INCITING_INCIDENT, PlotPointType.CLIMAX, PlotPointType.RESOLUTION}
        present_key_types = {p.point_type for p in plot_points}
        key_coverage = len(present_key_types & key_types) / len(key_types)
        quality_factors.append(key_coverage)
        
        # Factor 2: Plot point distribution
        if len(plot_points) >= 2:
            total_duration = timestamps[-1] - timestamps[0]
            point_positions = [(p.timestamp - timestamps[0]) / total_duration for p in plot_points]
            
            # Check for good distribution (not all clustered)
            position_variance = np.var(point_positions) if len(point_positions) > 1 else 0
            distribution_factor = min(1.0, position_variance * 2)
            quality_factors.append(distribution_factor)
        else:
            quality_factors.append(0.3)
            
        # Factor 3: Average confidence and impact
        if plot_points:
            avg_confidence = np.mean([p.confidence for p in plot_points])
            avg_impact = np.mean([p.impact_score for p in plot_points])
            quality_factors.append(avg_confidence * avg_impact)
        else:
            quality_factors.append(0.0)
            
        return np.mean(quality_factors)
        
    def _calculate_engagement_potential(self, plot_points: List[PlotPoint]) -> float:
        """Calculate overall engagement potential."""
        if not plot_points:
            return 0.0
            
        # High-engagement plot point types
        high_engagement_types = {
            PlotPointType.CLIMAX, PlotPointType.TWIST, PlotPointType.HOOK,
            PlotPointType.CLIFFHANGER, PlotPointType.REVEAL
        }
        
        engagement_scores = []
        for point in plot_points:
            base_score = point.engagement_prediction
            
            # Boost for high-engagement types
            if point.point_type in high_engagement_types:
                base_score *= 1.5
                
            # Boost for high intensity
            intensity_boost = point.intensity.value / 4.0
            base_score *= (1 + intensity_boost)
            
            engagement_scores.append(min(1.0, base_score))
            
        return np.mean(engagement_scores)
        
    def _find_optimal_clip_points(self, structure: PlotStructure) -> List[Tuple[float, float]]:
        """Find optimal points for creating clips based on plot structure."""
        clip_points = []
        
        # Strategy 1: High clip potential plot points
        high_potential_points = [p for p in structure.plot_points if p.clip_potential > 0.7]
        for point in high_potential_points:
            # Create 30-second clip centered on plot point
            start_time = max(0, point.timestamp - 15)
            end_time = point.timestamp + 15
            clip_points.append((start_time, end_time))
            
        # Strategy 2: Act climaxes
        act_boundaries = structure.act_boundaries
        for i in range(len(act_boundaries) - 1):
            act_start = act_boundaries[i]
            act_end = act_boundaries[i + 1]
            
            # Find plot points in this act
            act_points = [p for p in structure.plot_points 
                         if act_start <= p.timestamp <= act_end]
            
            if act_points:
                # Find highest impact point in act
                best_point = max(act_points, key=lambda x: x.impact_score)
                start_time = max(act_start, best_point.timestamp - 20)
                end_time = min(act_end, best_point.timestamp + 10)
                clip_points.append((start_time, end_time))
                
        # Strategy 3: Tension peaks
        if len(structure.tension_curve) > 0:
            # Find peaks in tension curve
            peaks, _ = signal.find_peaks(structure.tension_curve, height=0.5, distance=30)
            
            for peak_idx in peaks:
                # Convert index to timestamp
                if peak_idx < len(structure.plot_points):
                    timestamp = structure.plot_points[0].timestamp + peak_idx  # Simplified
                    start_time = max(0, timestamp - 15)
                    end_time = timestamp + 15
                    clip_points.append((start_time, end_time))
                    
        # Remove duplicates and overlaps
        clip_points = self._merge_overlapping_clips(clip_points)
        
        return sorted(clip_points)
        
    def _merge_overlapping_clips(self, clip_points: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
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
                # Merge clips
                merged[-1] = (last[0], max(last[1], current[1]))
            else:
                merged.append(current)
                
        return merged
        
    def get_plot_insights(self, structure: PlotStructure) -> Dict[str, Any]:
        """Get insights about plot structure for content optimization."""
        insights = {
            'plot_point_count': len(structure.plot_points),
            'structure_quality': structure.structure_quality,
            'engagement_potential': structure.engagement_potential,
            'pacing_quality': 0.0,
            'recommendations': []
        }
        
        # Calculate pacing quality
        if structure.pacing_analysis['density'] > 0:
            # Good pacing has regular but not too frequent plot points
            optimal_density = 0.1  # ~1 plot point per 10 seconds
            pacing_diff = abs(structure.pacing_analysis['density'] - optimal_density)
            insights['pacing_quality'] = max(0, 1.0 - pacing_diff * 10)
        else:
            insights['pacing_quality'] = 0.0
            
        # Generate recommendations
        recommendations = []
        
        if structure.structure_quality < 0.5:
            recommendations.append("Add more structural plot points (inciting incident, climax, resolution)")
            
        if structure.engagement_potential < 0.5:
            recommendations.append("Include more high-impact moments (twists, reveals, hooks)")
            
        if insights['pacing_quality'] < 0.4:
            if structure.pacing_analysis['density'] > 0.15:
                recommendations.append("Reduce plot point density for better pacing")
            else:
                recommendations.append("Add more plot points to improve story momentum")
                
        if len(structure.plot_points) == 0:
            recommendations.append("No clear plot points detected - consider adding more dramatic moments")
        elif len(structure.plot_points) < 3:
            recommendations.append("Add more plot points for stronger narrative structure")
            
        insights['recommendations'] = recommendations
        
        return insights