"""
Reading Speed Optimizer

Optimizes subtitle reading speed for different platforms and audiences.
"""

from typing import List, Dict, Any
import numpy as np
import logging

from ..core.base_model import BaseModel

logger = logging.getLogger(__name__)


class ReadingSpeedOptimizer(BaseModel):
    """Optimizes reading speed for subtitles"""
    
    def optimize_reading_speed(self, text_segments: List[str], 
                             platform: str = 'general') -> Dict[str, Any]:
        """Optimize reading speed for platform"""
        platform_speeds = {
            'tiktok': 180,    # Fast-paced
            'youtube': 150,   # Moderate
            'instagram': 160, # Slightly fast
            'linkedin': 140,  # Professional pace
            'general': 150
        }
        
        target_wpm = platform_speeds.get(platform, 150)
        
        # Calculate optimal display times
        optimized_segments = []
        for segment in text_segments:
            word_count = len(segment.split())
            display_time = (word_count / target_wpm) * 60  # Convert to seconds
            
            optimized_segments.append({
                'text': segment,
                'word_count': word_count,
                'display_time': display_time,
                'reading_speed': target_wpm
            })
            
        return {
            'optimized_segments': optimized_segments,
            'target_wpm': target_wpm,
            'platform': platform,
            'recommendations': [
                f"Target reading speed: {target_wpm} WPM for {platform}",
                "Adjust timing for complex vocabulary",
                "Consider audience demographics"
            ]
        }