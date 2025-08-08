"""
Cross-Cultural Emotion Adaptation System
========================================

Adapts emotion recognition models for different cultural contexts and demographics.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

from ..core.base_model import BaseModel
from ..core.interfaces import ModelOutput
from ..features.feature_vector import FeatureVector

logger = logging.getLogger(__name__)


class CulturalContext(Enum):
    """Different cultural contexts for emotion recognition."""
    WESTERN = "western"
    EAST_ASIAN = "east_asian"
    MIDDLE_EASTERN = "middle_eastern"
    AFRICAN = "african"
    LATIN_AMERICAN = "latin_american"
    SOUTH_ASIAN = "south_asian"
    INDIGENOUS = "indigenous"
    MIXED = "mixed"


@dataclass
class CulturalAdaptation:
    """Represents cultural adaptation parameters."""
    context: CulturalContext
    confidence: float
    emotion_mappings: Dict[str, float]
    intensity_adjustments: Dict[str, float]
    expression_patterns: Dict[str, List[float]]
    recommendations: List[str]


class CrossCulturalAdapter(BaseModel):
    """Adapts emotion recognition across different cultural contexts."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        # Cultural emotion expression patterns
        self.cultural_patterns = {
            CulturalContext.WESTERN: {
                'joy': 1.0, 'sadness': 0.9, 'anger': 0.8, 'surprise': 1.0,
                'fear': 0.7, 'disgust': 0.8, 'contempt': 0.6, 'neutral': 0.9
            },
            CulturalContext.EAST_ASIAN: {
                'joy': 0.8, 'sadness': 0.7, 'anger': 0.6, 'surprise': 0.9,
                'fear': 0.8, 'disgust': 0.7, 'contempt': 0.5, 'neutral': 1.1
            },
            CulturalContext.MIDDLE_EASTERN: {
                'joy': 0.9, 'sadness': 0.8, 'anger': 0.9, 'surprise': 0.8,
                'fear': 0.7, 'disgust': 0.8, 'contempt': 0.7, 'neutral': 0.9
            },
            CulturalContext.AFRICAN: {
                'joy': 1.1, 'sadness': 0.9, 'anger': 0.8, 'surprise': 1.0,
                'fear': 0.8, 'disgust': 0.8, 'contempt': 0.7, 'neutral': 0.9
            },
            CulturalContext.LATIN_AMERICAN: {
                'joy': 1.2, 'sadness': 0.9, 'anger': 0.9, 'surprise': 1.1,
                'fear': 0.8, 'disgust': 0.8, 'contempt': 0.7, 'neutral': 0.8
            },
            CulturalContext.SOUTH_ASIAN: {
                'joy': 0.9, 'sadness': 0.8, 'anger': 0.7, 'surprise': 0.9,
                'fear': 0.8, 'disgust': 0.7, 'contempt': 0.6, 'neutral': 1.0
            },
            CulturalContext.INDIGENOUS: {
                'joy': 0.8, 'sadness': 0.9, 'anger': 0.7, 'surprise': 0.8,
                'fear': 0.9, 'disgust': 0.8, 'contempt': 0.6, 'neutral': 1.0
            },
            CulturalContext.MIXED: {
                'joy': 1.0, 'sadness': 0.9, 'anger': 0.8, 'surprise': 1.0,
                'fear': 0.8, 'disgust': 0.8, 'contempt': 0.7, 'neutral': 0.9
            }
        }
        
        # Cultural context detection features
        self.context_features = {
            'facial_structure': 0.3,
            'expression_intensity': 0.2,
            'micro_expressions': 0.2,
            'gaze_patterns': 0.15,
            'context_clues': 0.15
        }
        
        # Adaptation history
        self.adaptation_history: List[CulturalAdaptation] = []
        
        logger.info("Cross-Cultural Emotion Adapter initialized")
    
    def detect_cultural_context(self, features: FeatureVector) -> CulturalContext:
        """Detect the most likely cultural context from features."""
        try:
            # Simple heuristic-based detection
            # In a real implementation, this would use ML models
            
            # Extract relevant features
            if hasattr(features, 'metadata') and features.metadata:
                # Check for explicit cultural context
                if 'cultural_context' in features.metadata:
                    context_str = features.metadata['cultural_context']
                    try:
                        return CulturalContext(context_str)
                    except ValueError:
                        pass
                
                # Check for demographic information
                if 'demographics' in features.metadata:
                    demographics = features.metadata['demographics']
                    if 'ethnicity' in demographics:
                        ethnicity = demographics['ethnicity'].lower()
                        if any(term in ethnicity for term in ['asian', 'chinese', 'japanese', 'korean']):
                            return CulturalContext.EAST_ASIAN
                        elif any(term in ethnicity for term in ['arab', 'middle', 'persian']):
                            return CulturalContext.MIDDLE_EASTERN
                        elif any(term in ethnicity for term in ['african', 'black']):
                            return CulturalContext.AFRICAN
                        elif any(term in ethnicity for term in ['latin', 'hispanic', 'spanish']):
                            return CulturalContext.LATIN_AMERICAN
                        elif any(term in ethnicity for term in ['indian', 'pakistani', 'bangladeshi']):
                            return CulturalContext.SOUTH_ASIAN
                        elif any(term in ethnicity for term in ['indigenous', 'native']):
                            return CulturalContext.INDIGENOUS
            
            # Default to mixed if no clear indicators
            return CulturalContext.MIXED
            
        except Exception as e:
            logger.error(f"Error detecting cultural context: {e}")
            return CulturalContext.MIXED
    
    def adapt_emotions(self, 
                      emotions: Dict[str, float], 
                      cultural_context: CulturalContext) -> Dict[str, float]:
        """Adapt emotion scores based on cultural context."""
        try:
            # Get cultural adaptation patterns
            patterns = self.cultural_patterns.get(cultural_context, self.cultural_patterns[CulturalContext.MIXED])
            
            # Apply cultural adjustments
            adapted_emotions = {}
            for emotion, score in emotions.items():
                if emotion in patterns:
                    adapted_emotions[emotion] = score * patterns[emotion]
                else:
                    adapted_emotions[emotion] = score
            
            # Normalize scores
            total_score = sum(adapted_emotions.values())
            if total_score > 0:
                adapted_emotions = {k: v / total_score for k, v in adapted_emotions.items()}
            
            return adapted_emotions
            
        except Exception as e:
            logger.error(f"Error adapting emotions: {e}")
            return emotions
    
    def generate_adaptation_recommendations(self, 
                                          cultural_context: CulturalContext,
                                          emotions: Dict[str, float]) -> List[str]:
        """Generate recommendations for cultural adaptation."""
        recommendations = []
        
        # Context-specific recommendations
        if cultural_context == CulturalContext.EAST_ASIAN:
            recommendations.extend([
                "Consider cultural norms around emotional expression",
                "Account for subtle micro-expressions",
                "Be aware of context-dependent emotional displays"
            ])
        elif cultural_context == CulturalContext.MIDDLE_EASTERN:
            recommendations.extend([
                "Consider gender-specific expression patterns",
                "Account for religious and cultural modesty",
                "Be aware of family and social context influences"
            ])
        elif cultural_context == CulturalContext.AFRICAN:
            recommendations.extend([
                "Consider diverse cultural backgrounds within region",
                "Account for community-oriented expression patterns",
                "Be aware of historical and social context"
            ])
        elif cultural_context == CulturalContext.LATIN_AMERICAN:
            recommendations.extend([
                "Consider expressive cultural norms",
                "Account for family and relationship contexts",
                "Be aware of regional variations"
            ])
        elif cultural_context == CulturalContext.SOUTH_ASIAN:
            recommendations.extend([
                "Consider hierarchical social structures",
                "Account for intergenerational communication patterns",
                "Be aware of regional and linguistic diversity"
            ])
        elif cultural_context == CulturalContext.INDIGENOUS:
            recommendations.extend([
                "Consider traditional expression patterns",
                "Account for connection to nature and spirituality",
                "Be aware of historical trauma and resilience"
            ])
        
        # Emotion-specific recommendations
        dominant_emotion = max(emotions, key=emotions.get) if emotions else 'neutral'
        
        if dominant_emotion == 'joy':
            recommendations.append("Consider cultural appropriateness of joy expression")
        elif dominant_emotion == 'sadness':
            recommendations.append("Be sensitive to cultural norms around sadness display")
        elif dominant_emotion == 'anger':
            recommendations.append("Consider cultural acceptance of anger expression")
        
        return recommendations[:5]  # Return top 5 recommendations
    
    def create_cultural_adaptation(self, 
                                 features: FeatureVector, 
                                 emotions: Dict[str, float]) -> CulturalAdaptation:
        """Create a complete cultural adaptation."""
        try:
            # Detect cultural context
            cultural_context = self.detect_cultural_context(features)
            
            # Adapt emotions
            adapted_emotions = self.adapt_emotions(emotions, cultural_context)
            
            # Calculate adaptation confidence
            confidence = self._calculate_adaptation_confidence(features, cultural_context)
            
            # Generate recommendations
            recommendations = self.generate_adaptation_recommendations(cultural_context, adapted_emotions)
            
            # Create adaptation object
            adaptation = CulturalAdaptation(
                context=cultural_context,
                confidence=confidence,
                emotion_mappings=adapted_emotions,
                intensity_adjustments=self._calculate_intensity_adjustments(emotions, adapted_emotions),
                expression_patterns=self._extract_expression_patterns(features),
                recommendations=recommendations
            )
            
            # Store in history
            self.adaptation_history.append(adaptation)
            
            # Keep only recent adaptations
            if len(self.adaptation_history) > 1000:
                self.adaptation_history.pop(0)
            
            return adaptation
            
        except Exception as e:
            logger.error(f"Error creating cultural adaptation: {e}")
            return self._get_default_adaptation()
    
    def _calculate_adaptation_confidence(self, 
                                       features: FeatureVector, 
                                       cultural_context: CulturalContext) -> float:
        """Calculate confidence in cultural adaptation."""
        # Simple confidence calculation based on available features
        confidence = 0.5  # Base confidence
        
        if hasattr(features, 'metadata') and features.metadata:
            if 'cultural_context' in features.metadata:
                confidence += 0.3  # Explicit context provided
            if 'demographics' in features.metadata:
                confidence += 0.2  # Demographic info available
        
        return min(1.0, confidence)
    
    def _calculate_intensity_adjustments(self, 
                                       original: Dict[str, float], 
                                       adapted: Dict[str, float]) -> Dict[str, float]:
        """Calculate intensity adjustments applied."""
        adjustments = {}
        
        for emotion in original:
            if emotion in adapted:
                original_val = original[emotion]
                adapted_val = adapted[emotion]
                if original_val > 0:
                    adjustments[emotion] = adapted_val / original_val
                else:
                    adjustments[emotion] = 1.0
            else:
                adjustments[emotion] = 1.0
        
        return adjustments
    
    def _extract_expression_patterns(self, features: FeatureVector) -> Dict[str, List[float]]:
        """Extract expression patterns from features."""
        # Simplified pattern extraction
        patterns = {
            'facial_landmarks': features.features[:68].tolist() if len(features.features) >= 68 else [],
            'intensity_curve': features.features[68:78].tolist() if len(features.features) >= 78 else [],
            'micro_expressions': features.features[78:88].tolist() if len(features.features) >= 88 else []
        }
        
        return patterns
    
    def _get_default_adaptation(self) -> CulturalAdaptation:
        """Get default adaptation for error cases."""
        return CulturalAdaptation(
            context=CulturalContext.MIXED,
            confidence=0.5,
            emotion_mappings={'neutral': 1.0},
            intensity_adjustments={'neutral': 1.0},
            expression_patterns={},
            recommendations=["Using default cultural adaptation"]
        )
    
    def get_adaptation_statistics(self) -> Dict[str, Any]:
        """Get statistics about cultural adaptations."""
        if not self.adaptation_history:
            return {'message': 'No adaptation history available'}
        
        # Calculate statistics
        contexts = [a.context.value for a in self.adaptation_history]
        context_counts = {}
        for context in contexts:
            context_counts[context] = context_counts.get(context, 0) + 1
        
        avg_confidence = np.mean([a.confidence for a in self.adaptation_history])
        
        return {
            'total_adaptations': len(self.adaptation_history),
            'context_distribution': context_counts,
            'average_confidence': avg_confidence,
            'most_common_context': max(context_counts, key=context_counts.get) if context_counts else None
        }
    
    def forward(self, features: FeatureVector) -> ModelOutput:
        """Process features through the cultural adapter."""
        
        # Create adaptation (emotions would normally be provided)
        default_emotions = {'neutral': 1.0}
        adaptation = self.create_cultural_adaptation(features, default_emotions)
        
        return ModelOutput(
            predictions={
                'cultural_context': adaptation.context.value,
                'adapted_emotions': adaptation.emotion_mappings
            },
            confidence=adaptation.confidence,
            metadata={'adaptation': adaptation}
        )