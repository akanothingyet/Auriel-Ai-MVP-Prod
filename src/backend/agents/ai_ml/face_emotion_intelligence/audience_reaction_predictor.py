"""
Audience Reaction Predictor
===========================

Predicts audience reactions and engagement based on facial emotion analysis.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime
import logging

from ..core.base_model import BaseModel
from ..core.interfaces import ModelOutput
from ..features.feature_vector import FeatureVector

logger = logging.getLogger(__name__)


@dataclass
class AudienceReaction:
    """Represents predicted audience reaction."""
    reaction_type: str
    confidence: float
    intensity: float
    demographic_segments: Dict[str, float]
    predicted_actions: List[str]
    engagement_score: float
    timestamp: datetime


@dataclass
class ReactionPrediction:
    """Complete reaction prediction result."""
    overall_reaction: AudienceReaction
    segment_reactions: Dict[str, AudienceReaction]
    confidence_level: float
    processing_time: float
    model_version: str


class AudienceReactionNetwork(nn.Module):
    """Neural network for predicting audience reactions."""
    
    def __init__(self, input_dim: int = 512, hidden_dim: int = 256, num_reactions: int = 10):
        super().__init__()
        
        self.emotion_encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.Dropout(0.2)
        )
        
        # Reaction type predictor
        self.reaction_predictor = nn.Linear(hidden_dim // 2, num_reactions)
        
        # Engagement score predictor
        self.engagement_predictor = nn.Linear(hidden_dim // 2, 1)
        
        # Intensity predictor
        self.intensity_predictor = nn.Linear(hidden_dim // 2, 1)
        
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Forward pass through the network."""
        encoded = self.emotion_encoder(x)
        
        reactions = torch.softmax(self.reaction_predictor(encoded), dim=1)
        engagement = torch.sigmoid(self.engagement_predictor(encoded))
        intensity = torch.sigmoid(self.intensity_predictor(encoded))
        
        return reactions, engagement, intensity


class AudienceReactionPredictor(BaseModel):
    """Predicts audience reactions from facial emotion analysis."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        self.reaction_types = [
            'positive_engagement', 'negative_reaction', 'neutral_attention',
            'excitement', 'boredom', 'confusion', 'agreement', 'disagreement',
            'emotional_connection', 'distraction'
        ]
        
        self.demographic_segments = [
            'gen_z', 'millennial', 'gen_x', 'boomer',
            'male', 'female', 'non_binary',
            'casual_viewer', 'engaged_follower', 'new_audience'
        ]
        
        # Initialize model
        self.model = AudienceReactionNetwork()
        self.model_version = "1.0.0"
        
        # Prediction history for learning
        self.prediction_history: List[ReactionPrediction] = []
        
        logger.info("Audience Reaction Predictor initialized")
    
    def predict_reaction(
        self,
        emotion_features: FeatureVector,
        demographic_context: Optional[Dict[str, Any]] = None,
        platform_context: Optional[str] = None
    ) -> ReactionPrediction:
        """Predict audience reaction from emotion features."""
        
        try:
            start_time = datetime.now()
            
            # Prepare input tensor
            input_tensor = torch.FloatTensor(emotion_features.features).unsqueeze(0)
            
            # Get predictions
            self.model.eval()
            with torch.no_grad():
                reaction_probs, engagement, intensity = self.model(input_tensor)
            
            # Convert to numpy for processing
            reaction_probs = reaction_probs.cpu().numpy()[0]
            engagement_score = engagement.cpu().numpy()[0][0]
            intensity_score = intensity.cpu().numpy()[0][0]
            
            # Determine primary reaction
            primary_reaction_idx = np.argmax(reaction_probs)
            primary_reaction = self.reaction_types[primary_reaction_idx]
            primary_confidence = reaction_probs[primary_reaction_idx]
            
            # Predict actions based on reaction
            predicted_actions = self._predict_actions(
                primary_reaction, engagement_score, intensity_score
            )
            
            # Create overall reaction
            overall_reaction = AudienceReaction(
                reaction_type=primary_reaction,
                confidence=float(primary_confidence),
                intensity=float(intensity_score),
                demographic_segments=self._predict_demographic_segments(
                    reaction_probs, demographic_context
                ),
                predicted_actions=predicted_actions,
                engagement_score=float(engagement_score),
                timestamp=datetime.now()
            )
            
            # Create segment-specific reactions
            segment_reactions = self._predict_segment_reactions(
                reaction_probs, engagement_score, intensity_score, demographic_context
            )
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Create prediction result
            prediction = ReactionPrediction(
                overall_reaction=overall_reaction,
                segment_reactions=segment_reactions,
                confidence_level=float(primary_confidence),
                processing_time=processing_time,
                model_version=self.model_version
            )
            
            # Store in history
            self.prediction_history.append(prediction)
            
            # Keep only recent predictions
            if len(self.prediction_history) > 1000:
                self.prediction_history.pop(0)
            
            return prediction
            
        except Exception as e:
            logger.error(f"Error predicting audience reaction: {e}")
            return self._get_default_prediction()
    
    def _predict_actions(
        self,
        reaction_type: str,
        engagement_score: float,
        intensity_score: float
    ) -> List[str]:
        """Predict likely audience actions based on reaction."""
        
        actions = []
        
        # High engagement actions
        if engagement_score > 0.7:
            actions.extend(['like', 'share', 'comment'])
            
        # Reaction-specific actions
        if reaction_type == 'positive_engagement':
            actions.extend(['follow', 'subscribe', 'save'])
        elif reaction_type == 'excitement':
            actions.extend(['share', 'tag_friends', 'multiple_views'])
        elif reaction_type == 'negative_reaction':
            actions.extend(['skip', 'dislike', 'report'])
        elif reaction_type == 'boredom':
            actions.extend(['skip', 'scroll_past', 'close'])
        elif reaction_type == 'confusion':
            actions.extend(['rewatch', 'seek_explanation', 'comment_question'])
        elif reaction_type == 'emotional_connection':
            actions.extend(['save', 'share', 'follow', 'engage_with_creator'])
        
        # Intensity-based actions
        if intensity_score > 0.8:
            actions.extend(['strong_reaction', 'immediate_action'])
        elif intensity_score < 0.3:
            actions.extend(['passive_viewing', 'background_consumption'])
        
        return list(set(actions))  # Remove duplicates
    
    def _predict_demographic_segments(
        self,
        reaction_probs: np.ndarray,
        demographic_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, float]:
        """Predict reaction likelihood for different demographic segments."""
        
        segment_predictions = {}
        
        # Use demographic context if available
        if demographic_context:
            for segment in self.demographic_segments:
                if segment in demographic_context:
                    segment_predictions[segment] = float(demographic_context[segment])
                else:
                    segment_predictions[segment] = 0.5  # Default neutral
        else:
            # Use heuristics based on reaction type
            primary_reaction_idx = np.argmax(reaction_probs)
            primary_reaction = self.reaction_types[primary_reaction_idx]
            
            # Age-based predictions
            if primary_reaction in ['excitement', 'positive_engagement']:
                segment_predictions['gen_z'] = 0.8
                segment_predictions['millennial'] = 0.7
                segment_predictions['gen_x'] = 0.6
                segment_predictions['boomer'] = 0.5
            elif primary_reaction in ['confusion', 'negative_reaction']:
                segment_predictions['gen_z'] = 0.3
                segment_predictions['millennial'] = 0.4
                segment_predictions['gen_x'] = 0.5
                segment_predictions['boomer'] = 0.6
            else:
                # Neutral predictions
                for segment in ['gen_z', 'millennial', 'gen_x', 'boomer']:
                    segment_predictions[segment] = 0.5
            
            # Gender-based predictions (default to neutral)
            for segment in ['male', 'female', 'non_binary']:
                segment_predictions[segment] = 0.5
            
            # Engagement-based predictions
            segment_predictions['casual_viewer'] = 0.4
            segment_predictions['engaged_follower'] = 0.8
            segment_predictions['new_audience'] = 0.6
        
        return segment_predictions
    
    def _predict_segment_reactions(
        self,
        reaction_probs: np.ndarray,
        engagement_score: float,
        intensity_score: float,
        demographic_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, AudienceReaction]:
        """Predict reactions for specific demographic segments."""
        
        segment_reactions = {}
        
        for segment in self.demographic_segments:
            # Adjust reaction probabilities based on segment
            adjusted_probs = reaction_probs.copy()
            
            # Segment-specific adjustments
            if segment == 'gen_z':
                adjusted_probs[self.reaction_types.index('excitement')] *= 1.2
                adjusted_probs[self.reaction_types.index('positive_engagement')] *= 1.1
            elif segment == 'boomer':
                adjusted_probs[self.reaction_types.index('confusion')] *= 1.1
                adjusted_probs[self.reaction_types.index('neutral_attention')] *= 1.2
            elif segment == 'engaged_follower':
                adjusted_probs[self.reaction_types.index('positive_engagement')] *= 1.3
                adjusted_probs[self.reaction_types.index('emotional_connection')] *= 1.2
            elif segment == 'new_audience':
                adjusted_probs[self.reaction_types.index('neutral_attention')] *= 1.2
                adjusted_probs[self.reaction_types.index('confusion')] *= 1.1
            
            # Normalize probabilities
            adjusted_probs = adjusted_probs / np.sum(adjusted_probs)
            
            # Create segment reaction
            primary_idx = np.argmax(adjusted_probs)
            segment_reactions[segment] = AudienceReaction(
                reaction_type=self.reaction_types[primary_idx],
                confidence=float(adjusted_probs[primary_idx]),
                intensity=float(intensity_score),
                demographic_segments={segment: 1.0},
                predicted_actions=self._predict_actions(
                    self.reaction_types[primary_idx], engagement_score, intensity_score
                ),
                engagement_score=float(engagement_score),
                timestamp=datetime.now()
            )
        
        return segment_reactions
    
    def _get_default_prediction(self) -> ReactionPrediction:
        """Get default prediction when error occurs."""
        
        default_reaction = AudienceReaction(
            reaction_type='neutral_attention',
            confidence=0.5,
            intensity=0.5,
            demographic_segments={segment: 0.5 for segment in self.demographic_segments},
            predicted_actions=['passive_viewing'],
            engagement_score=0.5,
            timestamp=datetime.now()
        )
        
        return ReactionPrediction(
            overall_reaction=default_reaction,
            segment_reactions={segment: default_reaction for segment in self.demographic_segments},
            confidence_level=0.5,
            processing_time=0.0,
            model_version=self.model_version
        )
    
    def get_prediction_history(self) -> List[ReactionPrediction]:
        """Get recent prediction history."""
        return self.prediction_history.copy()
    
    def get_reaction_statistics(self) -> Dict[str, Any]:
        """Get statistics about predicted reactions."""
        
        if not self.prediction_history:
            return {'message': 'No prediction history available'}
        
        reaction_counts = {}
        total_engagement = 0
        total_confidence = 0
        
        for prediction in self.prediction_history:
            reaction_type = prediction.overall_reaction.reaction_type
            reaction_counts[reaction_type] = reaction_counts.get(reaction_type, 0) + 1
            total_engagement += prediction.overall_reaction.engagement_score
            total_confidence += prediction.confidence_level
        
        avg_engagement = total_engagement / len(self.prediction_history)
        avg_confidence = total_confidence / len(self.prediction_history)
        
        return {
            'total_predictions': len(self.prediction_history),
            'reaction_distribution': reaction_counts,
            'average_engagement': avg_engagement,
            'average_confidence': avg_confidence,
            'most_common_reaction': max(reaction_counts, key=reaction_counts.get) if reaction_counts else None
        }
    
    def forward(self, features: FeatureVector) -> ModelOutput:
        """Process features through the model."""
        
        prediction = self.predict_reaction(features)
        
        return ModelOutput(
            predictions={
                'reaction_type': prediction.overall_reaction.reaction_type,
                'engagement_score': prediction.overall_reaction.engagement_score,
                'intensity': prediction.overall_reaction.intensity
            },
            confidence=prediction.confidence_level,
            metadata={
                'prediction': prediction,
                'model_version': self.model_version
            }
        )