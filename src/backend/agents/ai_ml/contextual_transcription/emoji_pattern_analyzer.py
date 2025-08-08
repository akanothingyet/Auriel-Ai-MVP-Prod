"""
Emoji Pattern Analyzer

Analyzes emoji usage patterns for engagement optimization.
"""

from typing import List, Dict, Any
import re
import logging

from ..core.base_model import BaseModel

logger = logging.getLogger(__name__)


class EmojiPatternAnalyzer(BaseModel):
    """Analyzes emoji patterns in transcripts"""
    
    def analyze_emojis(self, transcript: str, platform: str = 'general') -> Dict[str, Any]:
        """Analyze emoji usage patterns"""
        # Simplified emoji detection
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags
            "]+", 
            flags=re.UNICODE
        )
        
        emojis_found = emoji_pattern.findall(transcript)
        
        return {
            'emojis_found': emojis_found,
            'emoji_count': len(emojis_found),
            'emoji_density': len(emojis_found) / max(len(transcript.split()), 1),
            'platform_recommendations': self._get_platform_recommendations(platform)
        }
        
    def _get_platform_recommendations(self, platform: str) -> Dict[str, Any]:
        """Get platform-specific emoji recommendations"""
        recommendations = {
            'tiktok': {
                'recommended_density': 0.02,
                'popular_emojis': ['😂', '💀', '✨', '🔥', '💯'],
                'usage': 'Use sparingly for emphasis'
            },
            'instagram': {
                'recommended_density': 0.03,
                'popular_emojis': ['❤️', '✨', '🙌', '💕', '🎉'],
                'usage': 'Use to enhance aesthetic'
            },
            'youtube': {
                'recommended_density': 0.01,
                'popular_emojis': ['👍', '🔔', '❤️', '🎬', '📺'],
                'usage': 'Use minimally in subtitles'
            }
        }
        
        return recommendations.get(platform, {
            'recommended_density': 0.015,
            'usage': 'Use moderately for emphasis'
        })