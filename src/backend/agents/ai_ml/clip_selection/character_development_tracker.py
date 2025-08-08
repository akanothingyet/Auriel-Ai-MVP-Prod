"""Character Development Tracking System for Narrative Intelligence.

This module tracks character development, persona changes, and emotional arcs
within video content to better understand storytelling effectiveness.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Dict, Tuple, Optional, Any, Set
from dataclasses import dataclass, field
import logging
from enum import Enum
from datetime import datetime

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager


class CharacterType(Enum):
    """Types of characters in video content."""
    PROTAGONIST = "protagonist"  # Main character
    ANTAGONIST = "antagonist"    # Opposing force
    SUPPORTING = "supporting"    # Supporting characters
    NARRATOR = "narrator"        # Voice-over narrator
    CROWD = "crowd"             # Background characters
    EXPERT = "expert"           # Subject matter expert
    UNKNOWN = "unknown"         # Unidentified character


class DevelopmentStage(Enum):
    """Character development stages."""
    INTRODUCTION = "introduction"
    SETUP = "setup"
    INCITING_INCIDENT = "inciting_incident"
    RISING_ACTION = "rising_action"
    MIDPOINT = "midpoint"
    CRISIS = "crisis"
    CLIMAX = "climax"
    RESOLUTION = "resolution"
    DENOUEMENT = "denouement"


@dataclass
class CharacterTraits:
    """Represents character traits and attributes."""
    confidence: float = 0.0
    energy: float = 0.0
    emotion_stability: float = 0.0
    dominance: float = 0.0
    expertise: float = 0.0
    relatability: float = 0.0
    authenticity: float = 0.0
    charisma: float = 0.0
    
    def to_vector(self) -> np.ndarray:
        """Convert traits to feature vector."""
        return np.array([
            self.confidence, self.energy, self.emotion_stability,
            self.dominance, self.expertise, self.relatability,
            self.authenticity, self.charisma
        ])
    
    @classmethod
    def from_vector(cls, vector: np.ndarray) -> 'CharacterTraits':
        """Create traits from feature vector."""
        return cls(*vector.tolist())


@dataclass
class CharacterMoment:
    """Represents a specific moment in character development."""
    timestamp: float
    traits: CharacterTraits
    emotional_state: Dict[str, float]
    dialogue_content: str
    visual_presence: float
    interaction_quality: float
    development_stage: DevelopmentStage
    significance: float


@dataclass
class CharacterArc:
    """Represents a complete character development arc."""
    character_id: str
    character_type: CharacterType
    first_appearance: float
    last_appearance: float
    key_moments: List[CharacterMoment] = field(default_factory=list)
    trait_evolution: Dict[str, List[Tuple[float, float]]] = field(default_factory=dict)
    emotional_journey: Dict[str, List[Tuple[float, float]]] = field(default_factory=dict)
    development_score: float = 0.0
    engagement_impact: float = 0.0
    narrative_importance: float = 0.0
    transformation_points: List[float] = field(default_factory=list)


class CharacterNetwork(nn.Module):
    """Neural network for character analysis and tracking."""
    
    def __init__(self, input_dim: int = 512, hidden_dim: int = 256):
        super().__init__()
        
        # Character detection and classification
        self.character_detector = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, len(CharacterType))
        )
        
        # Character trait analysis
        self.trait_analyzer = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 8)  # 8 character traits
        )
        
        # Emotional state predictor
        self.emotion_predictor = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 7)  # 7 basic emotions
        )
        
        # Development stage classifier
        self.stage_classifier = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, len(DevelopmentStage))
        )
        
        # Significance scorer
        self.significance_scorer = nn.Sequential(
            nn.Linear(input_dim + 8 + 7, hidden_dim // 2),  # input + traits + emotions
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze character features.
        
        Args:
            x: Input features [batch, feature_dim]
            
        Returns:
            Dictionary containing character analysis
        """
        # Character type classification
        char_logits = self.character_detector(x)
        
        # Trait analysis
        traits = torch.sigmoid(self.trait_analyzer(x))
        
        # Emotional state
        emotions = torch.sigmoid(self.emotion_predictor(x))
        
        # Development stage
        stage_logits = self.stage_classifier(x)
        
        # Significance score
        combined_features = torch.cat([x, traits, emotions], dim=-1)
        significance = self.significance_scorer(combined_features)
        
        return {
            'character_logits': char_logits,
            'traits': traits,
            'emotions': emotions,
            'stage_logits': stage_logits,
            'significance': significance
        }


class CharacterDevelopmentTracker(BaseModel):
    """Tracks character development throughout video content."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize character analysis network
        self.model = CharacterNetwork(
            input_dim=self.config.get('character_input_dim', 512),
            hidden_dim=self.config.get('character_hidden_dim', 256)
        )
        
        # Move to GPU if available
        self.device = self.gpu_manager.get_optimal_device()
        self.model.to(self.device)
        
        # Character tracking state
        self.active_characters: Dict[str, CharacterArc] = {}
        self.emotion_labels = ['joy', 'sadness', 'anger', 'fear', 'surprise', 'disgust', 'neutral']
        self.trait_labels = ['confidence', 'energy', 'emotion_stability', 'dominance', 
                           'expertise', 'relatability', 'authenticity', 'charisma']
        
        # Thresholds
        self.significance_threshold = self.config.get('significance_threshold', 0.7)
        self.trait_change_threshold = self.config.get('trait_change_threshold', 0.3)
        
    def track_characters(self, video_features: Dict[str, np.ndarray],
                        face_features: Optional[np.ndarray] = None,
                        audio_features: Optional[np.ndarray] = None,
                        timestamps: Optional[np.ndarray] = None) -> List[CharacterArc]:
        """Track character development throughout video.
        
        Args:
            video_features: Dictionary of video features
            face_features: Optional face detection features
            audio_features: Optional audio/speech features  
            timestamps: Array of timestamps
            
        Returns:
            List of CharacterArc objects
        """
        if timestamps is None:
            timestamps = np.arange(len(video_features.get('visual_features', [])))
            
        # Reset tracking state for new analysis
        self.active_characters = {}
        
        # Extract character features
        character_features = self._extract_character_features(
            video_features, face_features, audio_features
        )
        
        # Process each frame/segment
        for i, (timestamp, features) in enumerate(zip(timestamps, character_features)):
            self._process_frame(timestamp, features, i)
            
        # Finalize character arcs
        character_arcs = self._finalize_character_arcs()
        
        # Calculate development metrics
        for arc in character_arcs:
            self._calculate_development_metrics(arc)
            
        return character_arcs
        
    def _extract_character_features(self, video_features: Dict[str, np.ndarray],
                                  face_features: Optional[np.ndarray] = None,
                                  audio_features: Optional[np.ndarray] = None) -> np.ndarray:
        """Extract features relevant to character analysis."""
        features_list = []
        
        # Visual features (appearance, body language)
        if 'visual_features' in video_features:
            features_list.append(video_features['visual_features'])
            
        # Face features (facial expressions, identity)
        if face_features is not None:
            features_list.append(face_features)
            
        # Audio features (voice, tone, speech patterns)
        if audio_features is not None:
            features_list.append(audio_features)
        elif 'audio_features' in video_features:
            features_list.append(video_features['audio_features'])
            
        # Text features (dialogue, captions)
        if 'text_features' in video_features:
            features_list.append(video_features['text_features'])
            
        # Combine all available features
        if features_list:
            combined_features = np.concatenate(features_list, axis=-1)
        else:
            # Fallback to basic visual features
            combined_features = video_features.get('visual_features', np.zeros((100, 512)))
            
        return combined_features
        
    def _process_frame(self, timestamp: float, features: np.ndarray, frame_idx: int):
        """Process a single frame for character analysis."""
        self.model.eval()
        
        with torch.no_grad():
            # Prepare input
            features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
            
            # Run character analysis
            analysis = self.model(features_tensor)
            
            # Convert to numpy
            char_probs = F.softmax(analysis['character_logits'], dim=-1).cpu().numpy()[0]
            traits = analysis['traits'].cpu().numpy()[0]
            emotions = analysis['emotions'].cpu().numpy()[0]
            stage_probs = F.softmax(analysis['stage_logits'], dim=-1).cpu().numpy()[0]
            significance = analysis['significance'].cpu().numpy()[0][0]
            
        # Determine character type
        char_type_idx = np.argmax(char_probs)
        char_type = list(CharacterType)[char_type_idx]
        char_confidence = char_probs[char_type_idx]
        
        # Only process significant character moments
        if char_confidence > 0.5 and significance > self.significance_threshold:
            # Create or update character
            char_id = self._get_character_id(char_type, features, timestamp)
            
            # Create character moment
            moment = self._create_character_moment(
                timestamp, traits, emotions, stage_probs, significance
            )
            
            # Update character arc
            self._update_character_arc(char_id, char_type, moment)
            
    def _get_character_id(self, char_type: CharacterType, features: np.ndarray, 
                         timestamp: float) -> str:
        """Get or create character ID based on features and context."""
        # For now, use a simple approach based on character type and timing
        # In a more sophisticated system, this would use face recognition or voice ID
        
        base_id = f"{char_type.value}_{int(timestamp // 30)}"  # Group by 30-second windows
        
        # Check for existing similar characters
        for existing_id in self.active_characters.keys():
            if existing_id.startswith(char_type.value):
                # Use cosine similarity to check if it's the same character
                existing_arc = self.active_characters[existing_id]
                if existing_arc.key_moments:
                    # Compare with most recent moment features
                    # This is simplified - real implementation would use face/voice matching
                    time_diff = timestamp - existing_arc.last_appearance
                    if time_diff < 60:  # Within 1 minute
                        return existing_id
                        
        return base_id
        
    def _create_character_moment(self, timestamp: float, traits: np.ndarray,
                               emotions: np.ndarray, stage_probs: np.ndarray,
                               significance: float) -> CharacterMoment:
        """Create a character moment from analysis results."""
        # Convert traits to CharacterTraits object
        character_traits = CharacterTraits.from_vector(traits)
        
        # Create emotion dictionary
        emotional_state = {
            emotion: float(score) 
            for emotion, score in zip(self.emotion_labels, emotions)
        }
        
        # Determine development stage
        stage_idx = np.argmax(stage_probs)
        stage = list(DevelopmentStage)[stage_idx]
        
        return CharacterMoment(
            timestamp=timestamp,
            traits=character_traits,
            emotional_state=emotional_state,
            dialogue_content="",  # Would be filled from transcript
            visual_presence=float(np.mean(traits)),  # Simplified metric
            interaction_quality=float(significance),
            development_stage=stage,
            significance=significance
        )
        
    def _update_character_arc(self, char_id: str, char_type: CharacterType, 
                            moment: CharacterMoment):
        """Update or create character arc."""
        if char_id not in self.active_characters:
            # Create new character arc
            self.active_characters[char_id] = CharacterArc(
                character_id=char_id,
                character_type=char_type,
                first_appearance=moment.timestamp,
                last_appearance=moment.timestamp
            )
            
        arc = self.active_characters[char_id]
        
        # Update appearance time
        arc.last_appearance = moment.timestamp
        
        # Add moment
        arc.key_moments.append(moment)
        
        # Update trait evolution
        self._update_trait_evolution(arc, moment)
        
        # Update emotional journey
        self._update_emotional_journey(arc, moment)
        
        # Check for transformation points
        self._check_transformation_point(arc, moment)
        
    def _update_trait_evolution(self, arc: CharacterArc, moment: CharacterMoment):
        """Update character trait evolution over time."""
        trait_vector = moment.traits.to_vector()
        
        for trait_name, value in zip(self.trait_labels, trait_vector):
            if trait_name not in arc.trait_evolution:
                arc.trait_evolution[trait_name] = []
                
            arc.trait_evolution[trait_name].append((moment.timestamp, float(value)))
            
    def _update_emotional_journey(self, arc: CharacterArc, moment: CharacterMoment):
        """Update character emotional journey over time."""
        for emotion, intensity in moment.emotional_state.items():
            if emotion not in arc.emotional_journey:
                arc.emotional_journey[emotion] = []
                
            arc.emotional_journey[emotion].append((moment.timestamp, intensity))
            
    def _check_transformation_point(self, arc: CharacterArc, moment: CharacterMoment):
        """Check if this moment represents a character transformation."""
        if len(arc.key_moments) < 2:
            return
            
        # Compare with previous significant moment
        prev_moment = arc.key_moments[-2]
        
        # Calculate trait changes
        prev_traits = prev_moment.traits.to_vector()
        curr_traits = moment.traits.to_vector()
        trait_changes = np.abs(curr_traits - prev_traits)
        
        # Check for significant changes
        if np.any(trait_changes > self.trait_change_threshold):
            arc.transformation_points.append(moment.timestamp)
            
    def _finalize_character_arcs(self) -> List[CharacterArc]:
        """Finalize and clean up character arcs."""
        finalized_arcs = []
        
        for arc in self.active_characters.values():
            # Only keep arcs with meaningful development
            if len(arc.key_moments) >= 2:
                # Sort moments by timestamp
                arc.key_moments.sort(key=lambda x: x.timestamp)
                finalized_arcs.append(arc)
                
        return finalized_arcs
        
    def _calculate_development_metrics(self, arc: CharacterArc):
        """Calculate character development metrics."""
        if len(arc.key_moments) < 2:
            return
            
        # Development score: how much the character changes
        first_moment = arc.key_moments[0]
        last_moment = arc.key_moments[-1]
        
        first_traits = first_moment.traits.to_vector()
        last_traits = last_moment.traits.to_vector()
        
        trait_development = np.mean(np.abs(last_traits - first_traits))
        arc.development_score = float(trait_development)
        
        # Engagement impact: significance of moments
        significances = [m.significance for m in arc.key_moments]
        arc.engagement_impact = float(np.mean(significances))
        
        # Narrative importance: presence and development stage distribution
        stage_counts = {}
        for moment in arc.key_moments:
            stage = moment.development_stage
            stage_counts[stage] = stage_counts.get(stage, 0) + 1
            
        # Characters present in more development stages are more important
        arc.narrative_importance = len(stage_counts) / len(DevelopmentStage)
        
    def analyze_character_relationships(self, character_arcs: List[CharacterArc]) -> Dict[str, Any]:
        """Analyze relationships and interactions between characters."""
        relationships = {}
        
        for i, arc1 in enumerate(character_arcs):
            for j, arc2 in enumerate(character_arcs[i+1:], i+1):
                relationship = self._analyze_pair_relationship(arc1, arc2)
                if relationship['interaction_strength'] > 0.3:
                    key = f"{arc1.character_id}_{arc2.character_id}"
                    relationships[key] = relationship
                    
        return {
            'relationships': relationships,
            'character_count': len(character_arcs),
            'total_interactions': len(relationships),
            'relationship_complexity': np.mean([r['interaction_strength'] for r in relationships.values()]) if relationships else 0
        }
        
    def _analyze_pair_relationship(self, arc1: CharacterArc, arc2: CharacterArc) -> Dict[str, Any]:
        """Analyze relationship between two characters."""
        # Find overlapping time periods
        overlap_start = max(arc1.first_appearance, arc2.first_appearance)
        overlap_end = min(arc1.last_appearance, arc2.last_appearance)
        
        if overlap_start >= overlap_end:
            return {'interaction_strength': 0.0, 'relationship_type': 'none'}
            
        # Find moments during overlap
        arc1_overlap = [m for m in arc1.key_moments if overlap_start <= m.timestamp <= overlap_end]
        arc2_overlap = [m for m in arc2.key_moments if overlap_start <= m.timestamp <= overlap_end]
        
        if not arc1_overlap or not arc2_overlap:
            return {'interaction_strength': 0.0, 'relationship_type': 'none'}
            
        # Calculate interaction strength based on temporal proximity
        interaction_strength = 0.0
        for m1 in arc1_overlap:
            for m2 in arc2_overlap:
                time_diff = abs(m1.timestamp - m2.timestamp)
                if time_diff < 5.0:  # Within 5 seconds
                    strength = 1.0 - (time_diff / 5.0)
                    interaction_strength = max(interaction_strength, strength)
                    
        # Determine relationship type based on character types
        relationship_type = self._determine_relationship_type(arc1.character_type, arc2.character_type)
        
        return {
            'interaction_strength': interaction_strength,
            'relationship_type': relationship_type,
            'overlap_duration': overlap_end - overlap_start,
            'moment_count_1': len(arc1_overlap),
            'moment_count_2': len(arc2_overlap)
        }
        
    def _determine_relationship_type(self, type1: CharacterType, type2: CharacterType) -> str:
        """Determine relationship type between two character types."""
        if type1 == CharacterType.PROTAGONIST and type2 == CharacterType.ANTAGONIST:
            return 'conflict'
        elif type1 == CharacterType.PROTAGONIST and type2 == CharacterType.SUPPORTING:
            return 'support'
        elif type1 == CharacterType.NARRATOR:
            return 'narration'
        elif type1 == type2:
            return 'similar'
        else:
            return 'interaction'
            
    def get_development_insights(self, character_arcs: List[CharacterArc]) -> Dict[str, Any]:
        """Get insights about character development for content optimization."""
        insights = {
            'total_characters': len(character_arcs),
            'well_developed_characters': 0,
            'transformation_moments': 0,
            'engagement_potential': 0.0,
            'narrative_strength': 0.0,
            'recommendations': []
        }
        
        if not character_arcs:
            return insights
            
        # Analyze each character
        development_scores = []
        engagement_scores = []
        narrative_scores = []
        
        for arc in character_arcs:
            development_scores.append(arc.development_score)
            engagement_scores.append(arc.engagement_impact)
            narrative_scores.append(arc.narrative_importance)
            
            if arc.development_score > 0.3:
                insights['well_developed_characters'] += 1
                
            insights['transformation_moments'] += len(arc.transformation_points)
            
        # Calculate overall metrics
        insights['engagement_potential'] = np.mean(engagement_scores) if engagement_scores else 0.0
        insights['narrative_strength'] = np.mean(narrative_scores) if narrative_scores else 0.0
        
        # Generate recommendations
        insights['recommendations'] = self._generate_development_recommendations(
            character_arcs, insights
        )
        
        return insights
        
    def _generate_development_recommendations(self, character_arcs: List[CharacterArc],
                                           insights: Dict[str, Any]) -> List[str]:
        """Generate recommendations for improving character development."""
        recommendations = []
        
        # Check character development
        if insights['well_developed_characters'] == 0:
            recommendations.append("Consider adding more character development and transformation moments")
            
        # Check protagonist presence
        protagonists = [arc for arc in character_arcs if arc.character_type == CharacterType.PROTAGONIST]
        if not protagonists:
            recommendations.append("Add a clear protagonist to strengthen narrative focus")
        elif len(protagonists) > 2:
            recommendations.append("Consider reducing protagonist count for clearer storytelling")
            
        # Check narrative balance
        if insights['narrative_strength'] < 0.3:
            recommendations.append("Develop characters through more narrative stages for better story structure")
            
        # Check engagement potential
        if insights['engagement_potential'] < 0.5:
            recommendations.append("Increase character significance and emotional moments for better engagement")
            
        return recommendations