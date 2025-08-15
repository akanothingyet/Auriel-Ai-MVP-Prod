"""
System Registrar - Comprehensive registration of all 52 AI systems
================================================================

This module automatically registers all 52 AI systems by scanning the systems
directory and creating appropriate SystemInfo objects for each one.
"""

import logging
from pathlib import Path
from typing import Dict, List
from .ai_system_registry import SystemInfo, SystemType, SystemPriority

logger = logging.getLogger(__name__)

def register_all_systems(registry) -> int:
    """
    Register all 52 AI systems with the registry
    
    Args:
        registry: AISystemRegistry instance
        
    Returns:
        int: Number of systems registered
    """
    systems_registered = 0
    
    # Mapping of actual available engines to system IDs
    # This maps system IDs to their actual implementations
    engine_mappings = [
        # Video Analysis Systems (01-12)
        {'id': '01', 'name': 'Scene Detection Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.CRITICAL, 'module': 'src.backend.systems.system_01_scene_detection.main_engine', 'class': 'SceneDetectionEngine'},
        {'id': '02', 'name': 'Object Detection Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.HIGH, 'module': 'src.backend.systems.system_02_object_detection.main_engine', 'class': 'ObjectDetectionEngine'},
        {'id': '03', 'name': 'Motion Tracking Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.HIGH, 'module': 'src.backend.systems.system_03_motion_tracking.main_engine', 'class': 'MotionTrackingEngine'},
        {'id': '04', 'name': 'Action Recognition Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_04_action_recognition.main_engine', 'class': 'ActionRecognitionEngine'},
        {'id': '05', 'name': 'Face Recognition Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_05_face_recognition.main_engine', 'class': 'FaceRecognitionEngine'},
        {'id': '06', 'name': 'Emotion Detection Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_06_emotion_detection.main_engine', 'class': 'EmotionDetectionEngine'},
        {'id': '07', 'name': 'Text Extraction Engine', 'type': SystemType.TEXT_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_07_text_extraction.main_engine', 'class': 'TextExtractionEngine'},
        {'id': '08', 'name': 'Color Analysis Engine', 'type': SystemType.VISUAL_INTELLIGENCE, 'priority': SystemPriority.LOW, 'module': 'src.backend.systems.system_08_color_analysis.main_engine', 'class': 'ColorAnalysisEngine'},
        {'id': '09', 'name': 'Scene Motion Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_09_scene_motion.main_engine', 'class': 'SceneMotionEngine'},
        {'id': '10', 'name': 'Pattern Recognition Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_10_pattern_recognition.main_engine', 'class': 'PatternRecognitionEngine'},
        {'id': '11', 'name': 'Synchronized Pattern Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_11_synchronized_pattern.main_engine', 'class': 'SynchronizedPatternEngine'},
        {'id': '12', 'name': 'Story Arc Engine', 'type': SystemType.CONTENT_CREATION, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_12_story_arc.main_engine', 'class': 'StoryArcEngine'},
        
        # Audio Processing Systems (13-21)
        {'id': '13', 'name': 'Audio Analysis Engine', 'type': SystemType.AUDIO_PROCESSING, 'priority': SystemPriority.HIGH, 'module': 'src.backend.systems.system_13_audio_analysis.main_engine', 'class': 'AudioAnalysisEngine'},
        {'id': '14', 'name': 'Music Recognition Engine', 'type': SystemType.AUDIO_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_14_music_recognition.main_engine', 'class': 'MusicRecognitionEngine'},
        {'id': '15', 'name': 'Speech Analysis Engine', 'type': SystemType.AUDIO_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_15_speech_analysis.main_engine', 'class': 'SpeechAnalysisEngine'},
        {'id': '16', 'name': 'Music Copyright Detection Engine', 'type': SystemType.AUDIO_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_16_music_copyright_detection.main_engine', 'class': 'MusicCopyrightDetectionEngine'},
        {'id': '17', 'name': 'Advanced Transcription Engine', 'type': SystemType.TEXT_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_17_advanced_transcription.main_engine', 'class': 'AdvancedTranscriptionEngine'},
        {'id': '18', 'name': 'Audio Intelligence Engine', 'type': SystemType.AUDIO_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_18_audio_intelligence.main_engine', 'class': 'AudioIntelligenceEngine'},
        {'id': '19', 'name': 'Advanced Audio Analysis Engine', 'type': SystemType.AUDIO_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_19_advanced_audio_analysis.main_engine', 'class': 'AdvancedAudioAnalysisEngine'},
        {'id': '20', 'name': 'Music Speech Separator Engine', 'type': SystemType.AUDIO_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_20_music_speech_separator.main_engine', 'class': 'MusicSpeechSeparatorEngine'},
        {'id': '21', 'name': 'Audio Quality Engine', 'type': SystemType.AUDIO_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_21_audio_quality.main_engine', 'class': 'AudioQualityEngine'},
        
        # Social Media Intelligence (22-31)
        {'id': '22', 'name': 'Loop Detection Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_22_loop_detection.main_engine', 'class': 'LoopDetectionEngine'},
        {'id': '23', 'name': 'Viral Prediction Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.HIGH, 'module': 'src.backend.systems.system_23_viral_prediction.main_engine', 'class': 'ViralPredictionEngine'},
        {'id': '24', 'name': 'Trend Analysis Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.HIGH, 'module': 'src.backend.systems.system_24_trend_analysis.main_engine', 'class': 'TrendAnalysisEngine'},
        {'id': '25', 'name': 'Quality Scoring Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_25_quality_scoring.main_engine', 'class': 'QualityScoringEngine'},
        {'id': '26', 'name': 'Edit Suggestion Engine', 'type': SystemType.CONTENT_CREATION, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_26_edit_suggestion.main_engine', 'class': 'EditSuggestionEngine'},
        {'id': '27', 'name': 'Viral Intelligence Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.HIGH, 'module': 'src.backend.systems.system_27_viral_intelligence.main_engine', 'class': 'ViralIntelligenceEngine'},
        {'id': '28', 'name': 'Quality Prediction Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_28_quality_prediction.main_engine', 'class': 'QualityPredictionEngine'},
        {'id': '29', 'name': 'Platform Intelligence Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_29_platform_intelligence.main_engine', 'class': 'PlatformIntelligenceEngine'},
        {'id': '30', 'name': 'Duration Intelligence Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_30_duration_intelligence.main_engine', 'class': 'DurationIntelligenceEngine'},
        {'id': '31', 'name': 'Competitive Intelligence Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_31_competitive_intelligence.main_engine', 'class': 'CompetitiveIntelligenceEngine'},
        
        # Advanced AI Systems (32-40)
        {'id': '32', 'name': 'Multimodal CLIP Engine', 'type': SystemType.VISUAL_INTELLIGENCE, 'priority': SystemPriority.HIGH, 'module': 'src.backend.systems.system_32_multimodal_clip.main_engine', 'class': 'MultimodalClipEngine'},
        {'id': '33', 'name': 'Caption Hook Engine', 'type': SystemType.TEXT_PROCESSING, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_33_caption_hook.main_engine', 'class': 'CaptionHookEngine'},
        {'id': '34', 'name': 'Thumbnail Intelligence Engine', 'type': SystemType.VISUAL_INTELLIGENCE, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_34_thumbnail_intelligence.main_engine', 'class': 'ThumbnailIntelligenceEngine'},
        {'id': '35', 'name': 'Effects Recommendation Engine', 'type': SystemType.CONTENT_CREATION, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_35_effects_recommendation.main_engine', 'class': 'EffectsRecommendationEngine'},
        {'id': '36', 'name': 'Visual Learning Engine', 'type': SystemType.VISUAL_INTELLIGENCE, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_36_visual_learning.main_engine', 'class': 'VisualLearningEngine'},
        {'id': '37', 'name': 'Color Grading Engine', 'type': SystemType.VISUAL_INTELLIGENCE, 'priority': SystemPriority.LOW, 'module': 'src.backend.systems.system_37_color_grading.main_engine', 'class': 'ColorGradingEngine'},
        {'id': '38', 'name': 'Content Creation Engine', 'type': SystemType.CONTENT_CREATION, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_38_content_creation.main_engine', 'class': 'ContentCreationEngine'},
        {'id': '39', 'name': 'Video Processing Engine', 'type': SystemType.VIDEO_ANALYSIS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_39_video_processing.main_engine', 'class': 'VideoProcessingEngine'},
        {'id': '40', 'name': 'Export Optimization Engine', 'type': SystemType.OPTIMIZATION, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_40_export_optimization.main_engine', 'class': 'ExportOptimizationEngine'},
        
        # Business Intelligence (41-52)
        {'id': '41', 'name': 'Hashtag Intelligence Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_41_hashtag_intelligence.main_engine', 'class': 'HashtagIntelligenceEngine'},
        {'id': '42', 'name': 'Trend Prediction Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_42_trend_prediction.main_engine', 'class': 'TrendPredictionEngine'},
        {'id': '43', 'name': 'Posting Time Optimization Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_43_posting_time_optimization.main_engine', 'class': 'PostingTimeOptimizationEngine'},
        {'id': '44', 'name': 'Realtime Trend Surfing Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_44_realtime_trend_surfing.main_engine', 'class': 'RealtimeTrendSurfingEngine'},
        {'id': '45', 'name': 'Recommendation Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_45_recommendation_engine.main_engine', 'class': 'RecommendationEngine'},
        {'id': '46', 'name': 'Trend Analysis Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_46_trend_analysis.main_engine', 'class': 'TrendAnalysisEngine'},
        {'id': '47', 'name': 'Content Moderation Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.HIGH, 'module': 'src.backend.systems.system_47_content_moderation.main_engine', 'class': 'ContentModerationEngine'},
        {'id': '48', 'name': 'Real-time Analytics Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_48_realtime_analytics.main_engine', 'class': 'RealtimeAnalyticsEngine'},
        {'id': '49', 'name': 'Performance Analytics Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_49_performance_analytics.main_engine', 'class': 'PerformanceAnalyticsEngine'},
        {'id': '50', 'name': 'AB Testing Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_50_ab_testing.main_engine', 'class': 'ABTestingEngine'},
        {'id': '51', 'name': 'Performance Optimization Engine', 'type': SystemType.OPTIMIZATION, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_51_performance_optimization.main_engine', 'class': 'PerformanceOptimizationEngine'},
        {'id': '52', 'name': 'Quality Assurance Engine', 'type': SystemType.ANALYTICS, 'priority': SystemPriority.MEDIUM, 'module': 'src.backend.systems.system_52_quality_assurance.main_engine', 'class': 'QualityAssuranceEngine'}
    ]
    
    # Define all 52 systems with their configurations
    systems_config = engine_mappings  # Register all 52 systems
    
    for system_config in systems_config:
        try:
            system_info = SystemInfo(
                system_id=system_config['id'],
                name=system_config['name'],
                version='1.0.0',
                system_type=system_config['type'],
                priority=system_config['priority'],
                module_path=system_config['module'],  # Use the correct module path
                class_name=system_config['class'],
                description=f"AI system: {system_config['name']}",
                dependencies=[],
                requires_gpu=system_config['id'] in ['02', '05', '06', '32'],  # GPU systems
                tags=['ai_system', 'production']
            )
            
            if registry.register_system(system_info):
                systems_registered += 1
                logger.debug(f"Registered system: {system_config['id']} - {system_config['name']}")
            else:
                logger.warning(f"Failed to register system: {system_config['id']}")
                
        except Exception as e:
            logger.error(f"Error registering system {system_config['id']}: {e}")
    
    logger.info(f"System registrar completed: {systems_registered} systems registered")
    return systems_registered