"""Audience Preference Modeling System.

This module models audience preferences and predicts content appeal for different demographics.
"""

import numpy as np
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import logging

from ..core.base_model import BaseModel


@dataclass
class AudienceSegment:
    """Represents an audience segment with preferences."""
    segment_id: str
    demographics: Dict[str, Any]
    content_preferences: Dict[str, float]
    engagement_patterns: Dict[str, float]
    platform_usage: Dict[str, float]


class AudiencePreferenceModeler(BaseModel):
    """Models audience preferences for content optimization."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        
        # Initialize audience segments
        self.audience_segments = self._initialize_segments()
        
    def _initialize_segments(self) -> Dict[str, AudienceSegment]:
        """Initialize default audience segments."""
        return {
            'gen_z': AudienceSegment(
                segment_id='gen_z',
                demographics={'age_range': '13-24', 'tech_savvy': 0.9},
                content_preferences={
                    'fast_paced': 0.9,
                    'memes': 0.8,
                    'authenticity': 0.7,
                    'educational': 0.5
                },
                engagement_patterns={
                    'attention_span': 8.0,
                    'share_likelihood': 0.7,
                    'comment_rate': 0.6
                },
                platform_usage={'tiktok': 0.9, 'instagram': 0.8, 'youtube': 0.6}
            ),
            'millennials': AudienceSegment(
                segment_id='millennials',
                demographics={'age_range': '25-40', 'tech_savvy': 0.7},
                content_preferences={
                    'nostalgia': 0.8,
                    'life_hacks': 0.7,
                    'authenticity': 0.8,
                    'educational': 0.7
                },
                engagement_patterns={
                    'attention_span': 15.0,
                    'share_likelihood': 0.6,
                    'comment_rate': 0.5
                },
                platform_usage={'instagram': 0.8, 'youtube': 0.7, 'tiktok': 0.5}
            )
        }
        
    def predict_audience_fit(self, content_features: Dict[str, Any]) -> Dict[str, float]:
        """Predict how well content fits different audience segments."""
        fit_scores = {}
        
        for segment_id, segment in self.audience_segments.items():
            score = self._calculate_fit_score(content_features, segment)
            fit_scores[segment_id] = score
            
        return fit_scores
        
    def _calculate_fit_score(self, content_features: Dict[str, Any], 
                           segment: AudienceSegment) -> float:
        """Calculate fit score between content and audience segment."""
        score = 0.5  # Base score
        
        # Match content features with preferences
        for pref, weight in segment.content_preferences.items():
            if pref in content_features:
                score += content_features[pref] * weight * 0.1
                
        # Consider engagement patterns
        content_duration = content_features.get('duration', 30)
        if content_duration <= segment.engagement_patterns['attention_span']:
            score += 0.1
            
        return min(1.0, score)