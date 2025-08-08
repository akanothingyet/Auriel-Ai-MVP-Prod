"""Story Arc Understanding Component.

This module analyzes narrative structures and story arcs in video content to identify
compelling storylines that maintain viewer engagement.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from enum import Enum

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager
from ..features.temporal_extractor import TemporalFeatureExtractor


class StoryArcType(Enum):
    """Common story arc patterns in viral content."""
    RAGS_TO_RICHES = "rags_to_riches"  # Progress from bad to good
    TRAGEDY = "tragedy"  # Progress from good to bad
    MAN_IN_HOLE = "man_in_hole"  # Good to bad to good
    CINDERELLA = "cinderella"  # Rise, fall, rise again
    HERO_JOURNEY = "hero_journey"  # Call to adventure, trials, return
    COMEDY = "comedy"  # Confusion to resolution
    REBIRTH = "rebirth"  # Transformation narrative
    FLAT = "flat"  # No significant arc
    EPISODIC = "episodic"  # Multiple mini-arcs
    CLIFFHANGER = "cliffhanger"  # Builds to unresolved tension


@dataclass
class StoryArc:
    """Represents a story arc in video content."""
    arc_type: StoryArcType
    start_time: float
    end_time: float
    key_moments: List[Dict[str, Any]]
    tension_curve: np.ndarray
    resolution_score: float
    engagement_prediction: float
    narrative_coherence: float
    emotional_journey: Dict[str, float]


@dataclass
class NarrativeElement:
    """Represents a narrative element within a story."""
    element_type: str  # 'setup', 'conflict', 'rising_action', 'climax', 'resolution'
    timestamp: float
    duration: float
    importance: float
    description: str


class StoryArcNetwork(nn.Module):
    """Neural network for story arc analysis using transformer architecture."""
    
    def __init__(self, input_dim: int = 512, hidden_dim: int = 256, num_heads: int = 8):
        super().__init__()
        
        # Transformer encoder for sequence understanding
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=input_dim,
            nhead=num_heads,
            dim_feedforward=hidden_dim * 4,
            dropout=0.1,
            batch_first=True
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=4)
        
        # Arc type classification
        self.arc_classifier = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, len(StoryArcType))
        )
        
        # Narrative element detection
        self.element_detector = nn.Sequential(
            nn.Conv1d(input_dim, hidden_dim, kernel_size=5, padding=2),
            nn.ReLU(),
            nn.Conv1d(hidden_dim, 128, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.Conv1d(128, 5, kernel_size=1)  # 5 narrative elements
        )
        
        # Tension curve prediction
        self.tension_predictor = nn.LSTM(
            input_dim, 
            hidden_dim, 
            num_layers=2,
            batch_first=True,
            bidirectional=True
        )
        self.tension_output = nn.Linear(hidden_dim * 2, 1)
        
        # Coherence scoring
        self.coherence_scorer = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> Dict[str, torch.Tensor]:
        """Analyze story arc in video sequence.
        
        Args:
            x: Input features [batch, seq_len, feature_dim]
            mask: Padding mask [batch, seq_len]
            
        Returns:
            Dictionary containing story arc analysis
        """
        # Transformer encoding
        transformer_out = self.transformer(x, src_key_padding_mask=mask)
        
        # Global representation (mean pooling)
        if mask is not None:
            mask_expanded = mask.unsqueeze(-1).expand_as(transformer_out)
            masked_out = transformer_out.masked_fill(mask_expanded, 0)
            lengths = (~mask).sum(dim=1, keepdim=True).float()
            global_repr = masked_out.sum(dim=1) / lengths
        else:
            global_repr = transformer_out.mean(dim=1)
        
        # Arc type classification
        arc_logits = self.arc_classifier(global_repr)
        
        # Narrative element detection
        x_transposed = transformer_out.transpose(1, 2)
        element_scores = self.element_detector(x_transposed)
        
        # Tension curve prediction
        tension_hidden, _ = self.tension_predictor(transformer_out)
        tension_curve = self.tension_output(tension_hidden).squeeze(-1)
        
        # Coherence scoring
        coherence_score = self.coherence_scorer(global_repr)
        
        return {
            'arc_logits': arc_logits,
            'element_scores': element_scores.transpose(1, 2),
            'tension_curve': torch.sigmoid(tension_curve),
            'coherence_score': coherence_score,
            'sequence_features': transformer_out
        }


class StoryArcAnalyzer(BaseModel):
    """Analyzes story arcs and narrative structures in video content."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize temporal feature extractor
        self.temporal_extractor = TemporalFeatureExtractor(config)
        
        # Initialize story arc network
        self.model = StoryArcNetwork(
            input_dim=self.config.get('story_input_dim', 512),
            hidden_dim=self.config.get('story_hidden_dim', 256),
            num_heads=self.config.get('story_num_heads', 8)
        )
        
        # Move to GPU if available
        self.device = self.gpu_manager.get_optimal_device()
        self.model.to(self.device)
        
        # Story arc templates for matching
        self.arc_templates = self._initialize_arc_templates()
        
    def _initialize_arc_templates(self) -> Dict[StoryArcType, np.ndarray]:
        """Initialize template tension curves for different story arc types."""
        templates = {}
        
        # Create normalized tension curves for each arc type
        curve_length = 100
        t = np.linspace(0, 1, curve_length)
        
        # Rags to riches: steady rise
        templates[StoryArcType.RAGS_TO_RICHES] = t
        
        # Tragedy: steady fall
        templates[StoryArcType.TRAGEDY] = 1 - t
        
        # Man in hole: down then up
        templates[StoryArcType.MAN_IN_HOLE] = np.concatenate([
            1 - 2*t[:curve_length//2],
            2*t[curve_length//2:] - 1
        ])
        
        # Cinderella: rise, fall, rise
        templates[StoryArcType.CINDERELLA] = np.sin(3 * np.pi * t) * 0.5 + 0.5
        
        # Hero journey: multiple peaks and valleys
        templates[StoryArcType.HERO_JOURNEY] = (
            0.5 + 0.3 * np.sin(2 * np.pi * t) + 0.2 * np.sin(4 * np.pi * t)
        )
        
        # Comedy: confusion to clarity
        templates[StoryArcType.COMEDY] = 0.3 + 0.7 * (1 / (1 + np.exp(-10 * (t - 0.7))))
        
        # Rebirth: transformation point
        templates[StoryArcType.REBIRTH] = 0.2 + 0.8 * (1 / (1 + np.exp(-20 * (t - 0.5))))
        
        # Flat: no change
        templates[StoryArcType.FLAT] = np.ones_like(t) * 0.5
        
        # Episodic: multiple mini-arcs
        templates[StoryArcType.EPISODIC] = 0.5 + 0.3 * np.sin(8 * np.pi * t)
        
        # Cliffhanger: rising tension without resolution
        templates[StoryArcType.CLIFFHANGER] = t ** 2
        
        return templates
        
    def analyze_story_arc(self, video_features: Dict[str, np.ndarray],
                         timestamps: np.ndarray) -> StoryArc:
        """Analyze the story arc of video content.
        
        Args:
            video_features: Dictionary containing various video features
            timestamps: Array of timestamps
            
        Returns:
            StoryArc object with complete analysis
        """
        # Extract narrative features
        narrative_features = self._extract_narrative_features(video_features)
        
        # Run story arc analysis
        arc_analysis = self._run_arc_analysis(narrative_features)
        
        # Identify key narrative elements
        narrative_elements = self._identify_narrative_elements(arc_analysis, timestamps)
        
        # Determine arc type
        arc_type = self._determine_arc_type(arc_analysis)
        
        # Calculate narrative metrics
        metrics = self._calculate_narrative_metrics(arc_analysis, narrative_elements)
        
        # Create story arc object
        story_arc = StoryArc(
            arc_type=arc_type,
            start_time=timestamps[0],
            end_time=timestamps[-1],
            key_moments=self._extract_key_moments(narrative_elements),
            tension_curve=arc_analysis['tension_curve'],
            resolution_score=metrics['resolution_score'],
            engagement_prediction=metrics['engagement_prediction'],
            narrative_coherence=metrics['coherence_score'],
            emotional_journey=metrics['emotional_journey']
        )
        
        return story_arc
        
    def _extract_narrative_features(self, video_features: Dict[str, np.ndarray]) -> np.ndarray:
        """Extract features relevant to narrative analysis."""
        # Combine multiple feature types for narrative understanding
        features_list = []
        
        # Visual features (scene changes, object persistence)
        if 'visual_features' in video_features:
            features_list.append(video_features['visual_features'])
            
        # Audio features (dialogue, music, sound effects)
        if 'audio_features' in video_features:
            features_list.append(video_features['audio_features'])
            
        # Temporal features (pacing, rhythm)
        if 'temporal_features' in video_features:
            features_list.append(video_features['temporal_features'])
            
        # Emotion features (emotional journey)
        if 'emotion_features' in video_features:
            features_list.append(video_features['emotion_features'])
            
        # Concatenate all features
        if features_list:
            combined_features = np.concatenate(features_list, axis=-1)
        else:
            # Fallback: extract temporal features
            combined_features = self.temporal_extractor.extract_features(video_features)
            
        return combined_features
        
    def _run_arc_analysis(self, narrative_features: np.ndarray) -> Dict[str, Any]:
        """Run neural network analysis on narrative features."""
        self.model.eval()
        
        with torch.no_grad():
            # Prepare input
            features_tensor = torch.FloatTensor(narrative_features).unsqueeze(0).to(self.device)
            
            # Run model
            outputs = self.model(features_tensor)
            
            # Convert to numpy
            arc_analysis = {
                'arc_logits': outputs['arc_logits'].cpu().numpy(),
                'element_scores': outputs['element_scores'].squeeze(0).cpu().numpy(),
                'tension_curve': outputs['tension_curve'].squeeze(0).cpu().numpy(),
                'coherence_score': outputs['coherence_score'].item(),
                'sequence_features': outputs['sequence_features'].squeeze(0).cpu().numpy()
            }
            
        return arc_analysis
        
    def _identify_narrative_elements(self, arc_analysis: Dict[str, Any],
                                   timestamps: np.ndarray) -> List[NarrativeElement]:
        """Identify key narrative elements in the story."""
        elements = []
        element_types = ['setup', 'conflict', 'rising_action', 'climax', 'resolution']
        element_scores = arc_analysis['element_scores']
        
        # Find peaks for each element type
        for i, element_type in enumerate(element_types):
            scores = element_scores[:, i]
            
            # Find significant occurrences
            threshold = np.mean(scores) + np.std(scores)
            peaks = np.where(scores > threshold)[0]
            
            if len(peaks) > 0:
                # Group consecutive peaks
                groups = []
                current_group = [peaks[0]]
                
                for j in range(1, len(peaks)):
                    if peaks[j] - peaks[j-1] <= 5:  # Within 5 frames
                        current_group.append(peaks[j])
                    else:
                        groups.append(current_group)
                        current_group = [peaks[j]]
                groups.append(current_group)
                
                # Create narrative elements for each group
                for group in groups:
                    start_idx = group[0]
                    end_idx = group[-1]
                    
                    element = NarrativeElement(
                        element_type=element_type,
                        timestamp=timestamps[start_idx],
                        duration=timestamps[end_idx] - timestamps[start_idx] if end_idx > start_idx else 0.1,
                        importance=float(np.max(scores[start_idx:end_idx+1])),
                        description=self._generate_element_description(element_type, scores[start_idx])
                    )
                    elements.append(element)
                    
        # Sort by timestamp
        elements.sort(key=lambda x: x.timestamp)
        
        return elements
        
    def _generate_element_description(self, element_type: str, score: float) -> str:
        """Generate description for narrative element."""
        descriptions = {
            'setup': f"Story setup with {score:.1%} confidence",
            'conflict': f"Conflict introduction at {score:.1%} intensity",
            'rising_action': f"Rising action building tension ({score:.1%})",
            'climax': f"Story climax point ({score:.1%} peak)",
            'resolution': f"Resolution moment ({score:.1%} closure)"
        }
        return descriptions.get(element_type, f"{element_type} ({score:.1%})")
        
    def _determine_arc_type(self, arc_analysis: Dict[str, Any]) -> StoryArcType:
        """Determine the story arc type from analysis."""
        # Get arc type from classifier
        arc_logits = arc_analysis['arc_logits'][0]
        arc_probs = self._softmax(arc_logits)
        predicted_idx = np.argmax(arc_probs)
        
        # Map index to arc type
        arc_types = list(StoryArcType)
        predicted_type = arc_types[predicted_idx]
        
        # Verify with template matching
        tension_curve = arc_analysis['tension_curve']
        template_scores = self._match_arc_templates(tension_curve)
        
        # Use template matching if confidence is low
        if arc_probs[predicted_idx] < 0.5:
            template_type = max(template_scores, key=template_scores.get)
            if template_scores[template_type] > 0.7:
                predicted_type = template_type
                
        return predicted_type
        
    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """Compute softmax probabilities."""
        exp_x = np.exp(x - np.max(x))
        return exp_x / np.sum(exp_x)
        
    def _match_arc_templates(self, tension_curve: np.ndarray) -> Dict[StoryArcType, float]:
        """Match tension curve against arc templates."""
        scores = {}
        
        # Resample tension curve to match template length
        curve_resampled = np.interp(
            np.linspace(0, 1, 100),
            np.linspace(0, 1, len(tension_curve)),
            tension_curve
        )
        
        # Calculate correlation with each template
        for arc_type, template in self.arc_templates.items():
            correlation = np.corrcoef(curve_resampled, template)[0, 1]
            scores[arc_type] = max(0, correlation)  # Only positive correlations
            
        return scores
        
    def _calculate_narrative_metrics(self, arc_analysis: Dict[str, Any],
                                   narrative_elements: List[NarrativeElement]) -> Dict[str, Any]:
        """Calculate various narrative quality metrics."""
        metrics = {}
        
        # Coherence score from model
        metrics['coherence_score'] = arc_analysis['coherence_score']
        
        # Resolution score (how well the story concludes)
        resolution_elements = [e for e in narrative_elements if e.element_type == 'resolution']
        if resolution_elements:
            metrics['resolution_score'] = np.mean([e.importance for e in resolution_elements])
        else:
            # Check if tension curve resolves
            tension_curve = arc_analysis['tension_curve']
            final_tension = np.mean(tension_curve[-10:])  # Last 10% of content
            metrics['resolution_score'] = 1.0 - final_tension  # Lower tension = better resolution
            
        # Engagement prediction based on narrative structure
        engagement_factors = []
        
        # Factor 1: Presence of key elements
        element_types_present = set(e.element_type for e in narrative_elements)
        element_coverage = len(element_types_present) / 5.0
        engagement_factors.append(element_coverage)
        
        # Factor 2: Tension variation
        tension_std = np.std(arc_analysis['tension_curve'])
        tension_factor = min(1.0, tension_std * 3)  # Normalize
        engagement_factors.append(tension_factor)
        
        # Factor 3: Climax presence and timing
        climax_elements = [e for e in narrative_elements if e.element_type == 'climax']
        if climax_elements:
            # Ideal climax timing is around 70-85% through the content
            climax_timing = climax_elements[0].timestamp / (narrative_elements[-1].timestamp + 0.1)
            climax_factor = 1.0 - abs(climax_timing - 0.77) * 2
            engagement_factors.append(max(0, climax_factor))
        else:
            engagement_factors.append(0.3)
            
        metrics['engagement_prediction'] = np.mean(engagement_factors)
        
        # Emotional journey analysis
        metrics['emotional_journey'] = self._analyze_emotional_journey(arc_analysis)
        
        return metrics
        
    def _analyze_emotional_journey(self, arc_analysis: Dict[str, Any]) -> Dict[str, float]:
        """Analyze the emotional journey throughout the narrative."""
        tension_curve = arc_analysis['tension_curve']
        
        return {
            'intensity_range': float(np.max(tension_curve) - np.min(tension_curve)),
            'average_tension': float(np.mean(tension_curve)),
            'tension_variance': float(np.var(tension_curve)),
            'peak_count': int(np.sum(np.diff(np.sign(np.diff(tension_curve))) < 0) / 2),
            'final_state': float(tension_curve[-1])
        }
        
    def _extract_key_moments(self, narrative_elements: List[NarrativeElement]) -> List[Dict[str, Any]]:
        """Extract key moments from narrative elements."""
        key_moments = []
        
        for element in narrative_elements:
            if element.importance > 0.7:  # Only high-importance elements
                key_moments.append({
                    'timestamp': element.timestamp,
                    'type': element.element_type,
                    'importance': element.importance,
                    'description': element.description
                })
                
        return key_moments
        
    def find_story_segments(self, story_arc: StoryArc, 
                          desired_duration: float = 30.0) -> List[Tuple[float, float]]:
        """Find the best story segments for clips.
        
        Args:
            story_arc: Analyzed story arc
            desired_duration: Desired clip duration in seconds
            
        Returns:
            List of (start_time, end_time) tuples for recommended clips
        """
        segments = []
        
        # Strategy 1: Include climax
        climax_moments = [m for m in story_arc.key_moments if m['type'] == 'climax']
        if climax_moments:
            climax_time = climax_moments[0]['timestamp']
            # Include setup and resolution around climax
            start_time = max(story_arc.start_time, climax_time - desired_duration * 0.6)
            end_time = min(story_arc.end_time, climax_time + desired_duration * 0.4)
            segments.append((start_time, end_time))
            
        # Strategy 2: Complete mini-arcs
        if story_arc.arc_type == StoryArcType.EPISODIC:
            # Find complete cycles in tension curve
            peaks = self._find_tension_peaks(story_arc.tension_curve)
            for i in range(0, len(peaks) - 1, 2):
                if i + 1 < len(peaks):
                    start_idx = peaks[i]
                    end_idx = peaks[i + 1]
                    duration = (end_idx - start_idx) / 30.0  # Assuming 30fps
                    if duration <= desired_duration:
                        segments.append((
                            story_arc.start_time + start_idx / 30.0,
                            story_arc.start_time + end_idx / 30.0
                        ))
                        
        # Strategy 3: High tension segments
        tension_threshold = np.percentile(story_arc.tension_curve, 70)
        high_tension_indices = np.where(story_arc.tension_curve > tension_threshold)[0]
        
        if len(high_tension_indices) > 0:
            # Group consecutive high tension frames
            groups = []
            current_group = [high_tension_indices[0]]
            
            for i in range(1, len(high_tension_indices)):
                if high_tension_indices[i] - high_tension_indices[i-1] <= 30:  # Within 1 second
                    current_group.append(high_tension_indices[i])
                else:
                    groups.append(current_group)
                    current_group = [high_tension_indices[i]]
            groups.append(current_group)
            
            # Create segments from groups
            for group in groups:
                if len(group) > 30:  # At least 1 second
                    start_time = story_arc.start_time + group[0] / 30.0
                    end_time = story_arc.start_time + group[-1] / 30.0
                    if end_time - start_time <= desired_duration:
                        segments.append((start_time, end_time))
                        
        # Remove duplicates and sort
        segments = list(set(segments))
        segments.sort(key=lambda x: x[0])
        
        return segments
        
    def _find_tension_peaks(self, tension_curve: np.ndarray) -> List[int]:
        """Find peaks in tension curve."""
        from scipy.signal import find_peaks
        
        peaks, _ = find_peaks(tension_curve, distance=30, prominence=0.2)
        return peaks.tolist()