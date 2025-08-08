"""Adaptive Clip Selection System.

This module adapts clip selection based on feedback and learning.
"""

import numpy as np
from typing import Dict, List, Optional, Any
import logging

from ..core.base_model import BaseModel
from ..learning.continuous_learner import ContinuousLearner


class AdaptiveClipSelector(BaseModel):
    """Adapts clip selection strategies based on performance feedback."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        
        # Initialize continuous learner
        self.learner = ContinuousLearner(config)
        
        # Selection strategy weights
        self.strategy_weights = {
            'hook_based': 0.25,
            'emotion_based': 0.25,
            'pattern_based': 0.25,
            'story_based': 0.25
        }
        
    def adapt_selection(self, feedback_data: Dict[str, Any]):
        """Adapt selection strategies based on feedback."""
        # Update strategy weights based on performance
        for strategy, performance in feedback_data.get('strategy_performance', {}).items():
            if strategy in self.strategy_weights:
                # Increase weight for high-performing strategies
                if performance > 0.7:
                    self.strategy_weights[strategy] *= 1.1
                elif performance < 0.3:
                    self.strategy_weights[strategy] *= 0.9
                    
        # Normalize weights
        total = sum(self.strategy_weights.values())
        for strategy in self.strategy_weights:
            self.strategy_weights[strategy] /= total
            
    def get_adaptive_criteria(self) -> Dict[str, float]:
        """Get current adaptive selection criteria."""
        return {
            'hook_strength': self.strategy_weights['hook_based'],
            'emotion_intensity': self.strategy_weights['emotion_based'],
            'pattern_match': self.strategy_weights['pattern_based'],
            'story_coherence': self.strategy_weights['story_based'],
            'viral_potential': 0.2  # Always important
        }