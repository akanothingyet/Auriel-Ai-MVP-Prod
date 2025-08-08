"""
Pattern Types and Categories
============================

Comprehensive pattern type definitions for the pattern recognition database.
"""

from enum import Enum
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import numpy as np


class PatternCategory(Enum):
    """Main pattern categories."""
    VISUAL = "visual"
    AUDIO = "audio"
    TEMPORAL = "temporal"
    EMOTIONAL = "emotional"
    ENGAGEMENT = "engagement"
    NARRATIVE = "narrative"
    TECHNICAL = "technical"
    SOCIAL = "social"


class PatternType(Enum):
    """General pattern type enum for backward compatibility."""
    # Visual patterns
    VISUAL_HOOK = "visual_hook"
    COLOR_SCHEME = "color_scheme"
    COMPOSITION = "composition"
    TRANSITION = "transition"
    MOVEMENT = "movement"
    
    # Audio patterns
    MUSIC_HOOK = "music_hook"
    VOICE_STYLE = "voice_style"
    SOUND_EFFECT = "sound_effect"
    BEAT_PATTERN = "beat_pattern"
    
    # Temporal patterns
    PACING = "pacing"
    RHYTHM = "rhythm"
    DURATION = "duration"
    TIMING = "timing"
    
    # Emotional patterns
    EMOTIONAL_ARC = "emotional_arc"
    PEAK_EMOTION = "peak_emotion"
    SENTIMENT_FLOW = "sentiment_flow"
    
    # Engagement patterns
    HOOK_PATTERN = "hook_pattern"
    RETENTION_PATTERN = "retention_pattern"
    VIRAL_MOMENT = "viral_moment"


class VisualPatternType(Enum):
    """Visual pattern subcategories."""
    COLOR_SCHEME = "color_scheme"
    COMPOSITION = "composition"
    TRANSITION = "transition"
    MOVEMENT = "movement"
    LIGHTING = "lighting"
    FILTER_EFFECT = "filter_effect"
    TEXT_OVERLAY = "text_overlay"
    VISUAL_RHYTHM = "visual_rhythm"
    ASPECT_RATIO = "aspect_ratio"
    FRAMING = "framing"


class AudioPatternType(Enum):
    """Audio pattern subcategories."""
    MUSIC_GENRE = "music_genre"
    VOICE_STYLE = "voice_style"
    SOUND_EFFECT = "sound_effect"
    SILENCE_PATTERN = "silence_pattern"
    AUDIO_TRANSITION = "audio_transition"
    BEAT_PATTERN = "beat_pattern"
    VOLUME_DYNAMICS = "volume_dynamics"
    FREQUENCY_PROFILE = "frequency_profile"
    VOCAL_EMOTION = "vocal_emotion"
    AMBIENT_SOUND = "ambient_sound"


class TemporalPatternType(Enum):
    """Temporal pattern subcategories."""
    PACING = "pacing"
    DURATION = "duration"
    CUT_TIMING = "cut_timing"
    SCENE_LENGTH = "scene_length"
    HOOK_TIMING = "hook_timing"
    CLIMAX_TIMING = "climax_timing"
    LOOP_PATTERN = "loop_pattern"
    RHYTHM_SYNC = "rhythm_sync"
    PAUSE_PATTERN = "pause_pattern"
    ACCELERATION = "acceleration"


class EmotionalPatternType(Enum):
    """Emotional pattern subcategories."""
    EMOTION_SEQUENCE = "emotion_sequence"
    PEAK_EMOTION = "peak_emotion"
    EMOTION_TRANSITION = "emotion_transition"
    MOOD_PROGRESSION = "mood_progression"
    TENSION_CURVE = "tension_curve"
    RELEASE_PATTERN = "release_pattern"
    SURPRISE_ELEMENT = "surprise_element"
    EMOTIONAL_CONTRAST = "emotional_contrast"
    EMPATHY_TRIGGER = "empathy_trigger"
    CATHARSIS_MOMENT = "catharsis_moment"


class EngagementPatternType(Enum):
    """Engagement pattern subcategories."""
    HOOK_TYPE = "hook_type"
    RETENTION_CURVE = "retention_curve"
    SHARE_TRIGGER = "share_trigger"
    COMMENT_DRIVER = "comment_driver"
    REPLAY_FACTOR = "replay_factor"
    INTERACTION_PROMPT = "interaction_prompt"
    CURIOSITY_GAP = "curiosity_gap"
    COMPLETION_INCENTIVE = "completion_incentive"
    VIRAL_ELEMENT = "viral_element"
    CALL_TO_ACTION = "call_to_action"


@dataclass
class PatternMetadata:
    """Metadata for pattern storage."""
    pattern_id: str
    category: PatternCategory
    subcategory: str
    name: str
    description: str
    platforms: List[str]
    content_types: List[str]
    success_metrics: Dict[str, float]
    feature_vector: Optional[np.ndarray] = None
    tags: List[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    usage_count: int = 0
    confidence_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            'pattern_id': self.pattern_id,
            'category': self.category.value,
            'subcategory': self.subcategory,
            'name': self.name,
            'description': self.description,
            'platforms': self.platforms,
            'content_types': self.content_types,
            'success_metrics': self.success_metrics,
            'feature_vector': self.feature_vector.tolist() if self.feature_vector is not None else None,
            'tags': self.tags or [],
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'usage_count': self.usage_count,
            'confidence_score': self.confidence_score
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PatternMetadata':
        """Create from dictionary."""
        feature_vector = None
        if data.get('feature_vector'):
            feature_vector = np.array(data['feature_vector'])
        
        return cls(
            pattern_id=data['pattern_id'],
            category=PatternCategory(data['category']),
            subcategory=data['subcategory'],
            name=data['name'],
            description=data['description'],
            platforms=data['platforms'],
            content_types=data['content_types'],
            success_metrics=data['success_metrics'],
            feature_vector=feature_vector,
            tags=data.get('tags', []),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at'),
            usage_count=data.get('usage_count', 0),
            confidence_score=data.get('confidence_score', 0.0)
        )


class PatternTypeRegistry:
    """Registry for all pattern types."""
    
    @staticmethod
    def get_all_types() -> Dict[PatternCategory, List[str]]:
        """Get all pattern types organized by category."""
        return {
            PatternCategory.VISUAL: [t.value for t in VisualPatternType],
            PatternCategory.AUDIO: [t.value for t in AudioPatternType],
            PatternCategory.TEMPORAL: [t.value for t in TemporalPatternType],
            PatternCategory.EMOTIONAL: [t.value for t in EmotionalPatternType],
            PatternCategory.ENGAGEMENT: [t.value for t in EngagementPatternType]
        }
    
    @staticmethod
    def get_pattern_dimensions() -> Dict[PatternCategory, int]:
        """Get feature vector dimensions for each pattern category."""
        return {
            PatternCategory.VISUAL: 256,      # Visual features (CNN embeddings)
            PatternCategory.AUDIO: 128,       # Audio features (spectral analysis)
            PatternCategory.TEMPORAL: 64,     # Temporal features (timing patterns)
            PatternCategory.EMOTIONAL: 128,   # Emotional features (sentiment embeddings)
            PatternCategory.ENGAGEMENT: 64    # Engagement features (behavioral metrics)
        }
    
    @staticmethod
    def get_platform_weights() -> Dict[str, Dict[PatternCategory, float]]:
        """Get platform-specific weights for pattern categories."""
        return {
            'tiktok': {
                PatternCategory.VISUAL: 1.2,
                PatternCategory.AUDIO: 1.5,
                PatternCategory.TEMPORAL: 1.3,
                PatternCategory.EMOTIONAL: 1.0,
                PatternCategory.ENGAGEMENT: 1.4
            },
            'youtube': {
                PatternCategory.VISUAL: 1.0,
                PatternCategory.AUDIO: 1.0,
                PatternCategory.TEMPORAL: 0.9,
                PatternCategory.EMOTIONAL: 1.2,
                PatternCategory.ENGAGEMENT: 1.1
            },
            'instagram': {
                PatternCategory.VISUAL: 1.5,
                PatternCategory.AUDIO: 1.1,
                PatternCategory.TEMPORAL: 1.0,
                PatternCategory.EMOTIONAL: 1.1,
                PatternCategory.ENGAGEMENT: 1.2
            }
        }
    
    @staticmethod
    def validate_pattern_type(category: str, subcategory: str) -> bool:
        """Validate if a pattern type combination is valid."""
        try:
            cat = PatternCategory(category)
            all_types = PatternTypeRegistry.get_all_types()
            return subcategory in all_types.get(cat, [])
        except ValueError:
            return False


# Pattern feature extractors interface
class PatternFeatureExtractor:
    """Base class for pattern feature extraction."""
    
    def extract(self, data: Any) -> np.ndarray:
        """Extract features from data."""
        raise NotImplementedError
    
    def get_dimension(self) -> int:
        """Get feature vector dimension."""
        raise NotImplementedError