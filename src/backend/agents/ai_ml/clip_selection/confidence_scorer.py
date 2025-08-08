"""Confidence Scoring Mechanism.

This module calculates confidence scores for clip selections.
"""

import numpy as np
from typing import Dict, List, Optional, Any
import logging

from ..core.base_model import BaseModel


class ConfidenceScorer(BaseModel):
    """Calculates confidence scores for clip selections and predictions."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        
    def calculate_confidence(self, clip_data: Dict[str, Any]) -> float:
        """Calculate overall confidence score for a clip selection."""
        confidence_factors = []
        
        # Factor 1: Model agreement
        if 'model_scores' in clip_data:
            model_agreement = np.std(list(clip_data['model_scores'].values()))
            confidence_factors.append(1.0 - model_agreement)  # Lower std = higher confidence
            
        # Factor 2: Feature quality
        feature_quality = clip_data.get('feature_quality', 0.5)
        confidence_factors.append(feature_quality)
        
        # Factor 3: Historical accuracy
        historical_accuracy = clip_data.get('historical_accuracy', 0.7)
        confidence_factors.append(historical_accuracy)
        
        # Factor 4: Data completeness
        required_fields = ['hooks', 'emotions', 'patterns', 'engagement']
        present_fields = sum(1 for field in required_fields if field in clip_data)
        data_completeness = present_fields / len(required_fields)
        confidence_factors.append(data_completeness)
        
        return float(np.mean(confidence_factors)) if confidence_factors else 0.5