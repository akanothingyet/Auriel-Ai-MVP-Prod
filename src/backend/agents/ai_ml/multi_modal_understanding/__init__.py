"""
Multi-Modal Understanding System
================================

CLIP-based vision-language model integration for Auriel AI.
Provides cross-modal similarity search, semantic understanding, and content categorization.

Components:
- MultiModalUnderstandingEngine: Main orchestrator
- CLIPVisionLanguageModel: CLIP model integration with GPU optimization
- CrossModalSearchEngine: Text-to-video and video-to-text search
- SemanticContentAnalyzer: Content understanding and categorization
- ZeroShotClassifier: Classification for new content types

API Integration:
- Provides semantic understanding APIs for Phase 6 infrastructure
- Integrates with Phase 4 content analysis APIs
"""

from .multi_modal_understanding_engine import MultiModalUnderstandingEngine
from .clip_vision_language_model import CLIPVisionLanguageModel
from .cross_modal_search_engine import CrossModalSearchEngine
from .semantic_content_analyzer import SemanticContentAnalyzer
from .zero_shot_classifier import ZeroShotClassifier
from .visual_text_relationship_analyzer import VisualTextRelationshipAnalyzer

__all__ = [
    'MultiModalUnderstandingEngine',
    'CLIPVisionLanguageModel',
    'CrossModalSearchEngine', 
    'SemanticContentAnalyzer',
    'ZeroShotClassifier',
    'VisualTextRelationshipAnalyzer'
]