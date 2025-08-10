"""
Auriel AI Machine Learning Agent
================================

This module contains the core AI/ML functionality for the Auriel AI system,
including pattern recognition, feature extraction, and continuous learning.

Key Components:
- Core: Base classes and interfaces for ML models
- Features: Feature extraction for visual, audio, and temporal patterns
- Patterns: Pattern recognition and success identification
- Learning: Continuous learning loop and model management
- Models: Specific model implementations
- Config: Configuration management for ML systems
"""

from .core import (
    BaseModel,
    ModelInterface,
    TrainingPipeline,
    InferencePipeline
)

from .features import (
    VisualFeatureExtractor,
    AudioFeatureExtractor,
    TemporalFeatureExtractor,
    EmotionDetector,
    EngagementPredictor,
    EngagementMetrics,
    FeatureVector,
    FeatureStore
)

from .patterns import (
    PatternRecognizer,
    SuccessAnalyzer,
    FailureAnalyzer,
    TrendDetector,
    AnomalyDetector,
    PatternDatabase
)

from .learning import (
    ContinuousLearner,
    ModelVersionManager,
    PerformanceMonitor,
    RetrainingScheduler,
    ABTestingFramework,
    ImprovementTracker
)

__all__ = [
    # Core
    'BaseModel',
    'ModelInterface',
    'TrainingPipeline',
    'InferencePipeline',
    
    # Features
    'VisualFeatureExtractor',
    'AudioFeatureExtractor',
    'TemporalFeatureExtractor',
    'FeatureVector',
    'FeatureStore',
    
    # Patterns
    'PatternRecognizer',
    'SuccessAnalyzer',
    'FailureAnalyzer',
    'TrendDetector',
    'AnomalyDetector',
    'PatternDatabase',
    
    # Learning
    'ContinuousLearner',
    'ModelVersionManager',
    'PerformanceMonitor',
    'RetrainingScheduler',
    'ABTestingFramework',
    'ImprovementTracker',
    
    # AI Systems Registry
    'AI_SYSTEMS_REGISTRY',
    'get_system_class',
    'get_available_systems',
    'get_systems_by_category',
]

__version__ = '0.1.0'

# Complete AI Systems Registry - 48 Systems
AI_SYSTEMS_REGISTRY = {
    # Video Analysis Systems (1-12)
    1: 'src.backend.agents.ai_ml.video_processing.scene_detection',
    2: 'src.backend.agents.ai_ml.video_processing.object_recognition',
    3: 'src.backend.agents.ai_ml.video_processing.face_detection',
    4: 'src.backend.agents.ai_ml.video_processing.emotion_analysis',
    5: 'src.backend.agents.ai_ml.video_processing.activity_recognition',
    6: 'src.backend.agents.ai_ml.video_processing.quality_assessment',
    7: 'src.backend.agents.ai_ml.video_processing.motion_tracking',
    8: 'src.backend.agents.ai_ml.video_processing.color_analysis',
    9: 'src.backend.agents.ai_ml.video_processing.composition_analysis',
    10: 'src.backend.agents.ai_ml.video_processing.temporal_analysis',
    11: 'src.backend.agents.ai_ml.video_processing.content_moderation',
    12: 'src.backend.agents.ai_ml.video_processing.visual_effects_detection',
    
    # Audio Intelligence Systems (13-22)
    13: 'src.backend.agents.ai_ml.audio_processing.speech_recognition',
    14: 'src.backend.agents.ai_ml.audio_processing.speaker_identification',
    15: 'src.backend.agents.ai_ml.audio_processing.emotion_detection',
    16: 'src.backend.agents.ai_ml.audio_processing.music_analysis',
    17: 'src.backend.agents.ai_ml.audio_processing.sound_classification',
    18: 'src.backend.agents.ai_ml.audio_processing.noise_reduction',
    19: 'src.backend.agents.ai_ml.audio_processing.audio_quality',
    20: 'src.backend.agents.ai_ml.audio_processing.rhythm_analysis',
    21: 'src.backend.agents.ai_ml.audio_processing.audio_enhancement',
    22: 'src.backend.agents.ai_ml.audio_processing.voice_cloning',
    
    # Content Intelligence Systems (23-32)
    23: 'src.backend.agents.ai_ml.content_intelligence.topic_modeling',
    24: 'src.backend.agents.ai_ml.content_intelligence.sentiment_analysis',
    25: 'src.backend.agents.ai_ml.content_intelligence.keyword_extraction',
    26: 'src.backend.agents.ai_ml.content_intelligence.trend_prediction',
    27: 'src.backend.agents.ai_ml.content_intelligence.audience_analysis',
    28: 'src.backend.agents.ai_ml.content_intelligence.engagement_prediction',
    29: 'src.backend.agents.ai_ml.content_intelligence.virality_scoring',
    30: 'src.backend.agents.ai_ml.content_intelligence.competitor_analysis',
    31: 'src.backend.agents.ai_ml.content_intelligence.content_categorization',
    32: 'src.backend.agents.ai_ml.content_intelligence.brand_analysis',
    
    # Content Creation Systems (33-40)
    33: 'src.backend.agents.ai_ml.content_creation.clip_generation',
    34: 'src.backend.agents.ai_ml.content_creation.thumbnail_creation',
    35: 'src.backend.agents.ai_ml.content_creation.title_generation',
    36: 'src.backend.agents.ai_ml.content_creation.description_writing',
    37: 'src.backend.agents.ai_ml.content_creation.hashtag_suggestion',
    38: 'src.backend.agents.ai_ml.content_creation.captions_generation',
    39: 'src.backend.agents.ai_ml.content_creation.video_editing',
    40: 'src.backend.agents.ai_ml.content_creation.creative_enhancement',
    
    # Discovery & Optimization Systems (41-46)
    41: 'src.backend.agents.ai_ml.optimization.performance_analytics',
    42: 'src.backend.agents.ai_ml.optimization.recommendation_engine',
    43: 'src.backend.agents.ai_ml.optimization.a_b_testing',
    44: 'src.backend.agents.ai_ml.optimization.conversion_optimization',
    45: 'src.backend.agents.ai_ml.optimization.audience_targeting',
    46: 'src.backend.agents.ai_ml.optimization.platform_optimization',
    
    # Safety & Compliance Systems (47-48)
    47: 'src.backend.agents.ai_ml.safety.content_filtering',
    48: 'src.backend.agents.ai_ml.safety.compliance_checking'
}

def get_system_class(system_id: int):
    """
    Dynamically load and return an AI system class by its ID.
    
    Args:
        system_id (int): The unique identifier for the AI system
        
    Returns:
        class: The AI system class
        
    Raises:
        ValueError: If system_id is not found in registry
        ImportError: If the module cannot be imported
    """
    if system_id not in AI_SYSTEMS_REGISTRY:
        raise ValueError(f"System ID {system_id} not found in AI_SYSTEMS_REGISTRY")
    
    module_path = AI_SYSTEMS_REGISTRY[system_id]
    
    try:
        # Import the module dynamically
        from importlib import import_module
        module = import_module(module_path)
        
        # Get the main class from the module
        # Assume the main class follows naming convention: ModuleNameProcessor/Engine/System
        module_name = module_path.split('.')[-1]
        class_name = ''.join(word.capitalize() for word in module_name.split('_'))
        
        # Try common suffixes
        for suffix in ['Processor', 'Engine', 'System', 'Analyzer', 'Detector', '']:
            try:
                return getattr(module, class_name + suffix)
            except AttributeError:
                continue
        
        # If no standard naming found, return the first class found
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if isinstance(attr, type) and not attr_name.startswith('_'):
                return attr
        
        raise ImportError(f"No suitable class found in module {module_path}")
        
    except ImportError as e:
        raise ImportError(f"Failed to import module {module_path}: {e}")

def get_available_systems():
    """
    Get a list of all available AI systems.
    
    Returns:
        dict: Dictionary mapping system IDs to their descriptions
    """
    system_descriptions = {
        # Video Analysis (1-12)
        1: "Scene Detection - Identifies scene boundaries and transitions",
        2: "Object Recognition - Detects and classifies objects in video",
        3: "Face Detection - Identifies faces and facial features",
        4: "Emotion Analysis - Analyzes emotional expressions",
        5: "Activity Recognition - Recognizes human activities and gestures",
        6: "Quality Assessment - Evaluates video technical quality",
        7: "Motion Tracking - Tracks object and camera movement",
        8: "Color Analysis - Analyzes color palettes and schemes",
        9: "Composition Analysis - Evaluates visual composition",
        10: "Temporal Analysis - Analyzes timing and pacing",
        11: "Content Moderation - Filters inappropriate content",
        12: "Visual Effects Detection - Identifies special effects usage",
        
        # Audio Intelligence (13-22)
        13: "Speech Recognition - Converts speech to text",
        14: "Speaker Identification - Identifies different speakers",
        15: "Audio Emotion Detection - Detects emotions in voice",
        16: "Music Analysis - Analyzes musical content and structure",
        17: "Sound Classification - Classifies environmental sounds",
        18: "Noise Reduction - Removes background noise",
        19: "Audio Quality Assessment - Evaluates audio technical quality",
        20: "Rhythm Analysis - Analyzes musical rhythm and beat",
        21: "Audio Enhancement - Improves audio clarity",
        22: "Voice Cloning - Synthesizes voice patterns",
        
        # Content Intelligence (23-32)
        23: "Topic Modeling - Identifies main topics and themes",
        24: "Sentiment Analysis - Analyzes emotional tone",
        25: "Keyword Extraction - Extracts important keywords",
        26: "Trend Prediction - Predicts content trends",
        27: "Audience Analysis - Analyzes target audience",
        28: "Engagement Prediction - Predicts audience engagement",
        29: "Virality Scoring - Scores potential for viral spread",
        30: "Competitor Analysis - Analyzes competitive content",
        31: "Content Categorization - Categorizes content types",
        32: "Brand Analysis - Analyzes brand presence and sentiment",
        
        # Content Creation (33-40)
        33: "Clip Generation - Creates short clips from long videos",
        34: "Thumbnail Creation - Generates compelling thumbnails",
        35: "Title Generation - Creates engaging titles",
        36: "Description Writing - Writes video descriptions",
        37: "Hashtag Suggestion - Suggests relevant hashtags",
        38: "Captions Generation - Creates video captions",
        39: "Video Editing - Performs automated video editing",
        40: "Creative Enhancement - Enhances creative elements",
        
        # Discovery & Optimization (41-46)
        41: "Performance Analytics - Analyzes content performance",
        42: "Recommendation Engine - Provides content recommendations",
        43: "A/B Testing - Conducts automated A/B tests",
        44: "Conversion Optimization - Optimizes for conversions",
        45: "Audience Targeting - Optimizes audience targeting",
        46: "Platform Optimization - Optimizes for specific platforms",
        
        # Safety & Compliance (47-48)
        47: "Content Filtering - Filters inappropriate content",
        48: "Compliance Checking - Checks regulatory compliance"
    }
    
    return system_descriptions

def get_systems_by_category():
    """
    Get AI systems grouped by category.
    
    Returns:
        dict: Dictionary mapping categories to system IDs
    """
    return {
        'video_analysis': list(range(1, 13)),
        'audio_intelligence': list(range(13, 23)),
        'content_intelligence': list(range(23, 33)),
        'content_creation': list(range(33, 41)),
        'discovery_optimization': list(range(41, 47)),
        'safety_compliance': list(range(47, 49))
    }