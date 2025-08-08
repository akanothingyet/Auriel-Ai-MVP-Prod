"""
Controversy Detector

Identifies potentially controversial content that could drive viral engagement.
"""

from typing import List, Dict, Any
import re
import logging

from ..core.base_model import BaseModel

logger = logging.getLogger(__name__)


class ControversyDetector(BaseModel):
    """Detects controversial content in transcripts"""
    
    def detect_controversy(self, transcript: str) -> Dict[str, Any]:
        """Detect potentially controversial content"""
        controversial_topics = [
            'politics', 'religion', 'conspiracy', 'controversial',
            'debate', 'unpopular opinion', 'hot take', 'disagree',
            'myth', 'exposed', 'truth about', 'nobody talks about'
        ]
        
        text_lower = transcript.lower()
        found_topics = []
        controversy_score = 0.0
        
        for topic in controversial_topics:
            if topic in text_lower:
                found_topics.append(topic)
                controversy_score += 0.1
                
        # Check for strong opinion language
        opinion_phrases = [
            'completely wrong', 'totally disagree', 'absolutely',
            'never', 'always', 'everyone thinks', 'nobody realizes'
        ]
        
        for phrase in opinion_phrases:
            if phrase in text_lower:
                controversy_score += 0.05
                
        controversy_score = min(1.0, controversy_score)
        
        return {
            'controversy_score': controversy_score,
            'controversial_topics': found_topics,
            'risk_level': self._assess_risk_level(controversy_score),
            'recommendations': self._generate_recommendations(controversy_score)
        }
        
    def _assess_risk_level(self, score: float) -> str:
        """Assess controversy risk level"""
        if score > 0.7:
            return 'high'
        elif score > 0.4:
            return 'medium'
        elif score > 0.2:
            return 'low'
        else:
            return 'minimal'
            
    def _generate_recommendations(self, score: float) -> List[str]:
        """Generate controversy handling recommendations"""
        recommendations = []
        
        if score > 0.7:
            recommendations.append("High controversy - ensure balanced perspective")
            recommendations.append("Consider content warnings if necessary")
        elif score > 0.4:
            recommendations.append("Moderate controversy can drive engagement")
            recommendations.append("Frame as discussion starter")
        else:
            recommendations.append("Consider adding thought-provoking elements")
            
        return recommendations