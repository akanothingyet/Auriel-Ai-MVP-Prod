"""
Quality Measurement System

Measures comprehensive quality metrics for clips including technical,
content, and engagement quality.
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any

class QualityMeasurementSystem:
    """Quality measurement system"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.info("QualityMeasurementSystem initialized")
    
    def measure_quality(self, clip_data: Dict[str, Any]) -> Dict[str, float]:
        """Measure comprehensive quality metrics for a clip"""
        
        # Technical quality
        technical_quality = self._measure_technical_quality(clip_data)
        
        # Content quality
        content_quality = self._measure_content_quality(clip_data)
        
        # Engagement quality
        engagement_quality = self._measure_engagement_quality(clip_data)
        
        # Overall quality
        overall_quality = np.mean([technical_quality, content_quality, engagement_quality])
        
        return {
            'technical_quality': technical_quality,
            'content_quality': content_quality,
            'engagement_quality': engagement_quality,
            'overall_quality': overall_quality,
            'overall_confidence': min(0.9, overall_quality * 0.8 + 0.2)
        }
    
    def _measure_technical_quality(self, clip_data: Dict[str, Any]) -> float:
        """Measure technical quality"""
        tech_specs = clip_data.get('technical_specs', {})
        
        # Resolution score
        resolution = tech_specs.get('resolution', '1920x1080')
        if '1080' in resolution:
            resolution_score = 1.0
        elif '720' in resolution:
            resolution_score = 0.8
        else:
            resolution_score = 0.6
        
        # Frame rate score
        frame_rate = tech_specs.get('frame_rate', 30)
        if frame_rate >= 60:
            frame_rate_score = 1.0
        elif frame_rate >= 30:
            frame_rate_score = 0.8
        else:
            frame_rate_score = 0.6
        
        # Audio quality
        audio_quality = tech_specs.get('audio_quality', 0.8)
        
        return np.mean([resolution_score, frame_rate_score, audio_quality])
    
    def _measure_content_quality(self, clip_data: Dict[str, Any]) -> float:
        """Measure content quality"""
        content_analysis = clip_data.get('content_analysis', {})
        
        story_quality = content_analysis.get('story_completeness', 0.7)
        visual_quality = content_analysis.get('visual_appeal', 0.7)
        audio_quality = content_analysis.get('audio_quality', 0.7)
        
        return np.mean([story_quality, visual_quality, audio_quality])
    
    def _measure_engagement_quality(self, clip_data: Dict[str, Any]) -> float:
        """Measure engagement quality"""
        engagement_data = clip_data.get('engagement_analysis', {})
        
        hook_quality = engagement_data.get('hook_strength', 0.7)
        retention_quality = engagement_data.get('retention_potential', 0.7)
        shareability = engagement_data.get('shareability_score', 0.7)
        
        return np.mean([hook_quality, retention_quality, shareability])