"""
AI Systems Registry - Complete Configuration for All 52 AI Systems
================================================================

This registry defines all AI systems with their implementations, dependencies,
and initialization requirements. It ensures all available systems are properly
activated during startup.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Type, Any, Callable
from enum import Enum
import logging

from ..orchestration.ai_orchestration_engine import AISystemType

logger = logging.getLogger(__name__)


@dataclass
class AISystemConfig:
    """Configuration for individual AI system."""
    system_type: AISystemType
    name: str
    description: str
    module_path: str
    class_name: str
    is_implemented: bool
    dependencies: List[str] = None
    init_params: Dict[str, Any] = None
    performance_score: float = 0.85
    gpu_required: bool = False
    category: str = "core"
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.init_params is None:
            self.init_params = {}


class AISystemsRegistry:
    """Central registry for all 52 AI systems with their configurations."""
    
    def __init__(self):
        self.systems: Dict[AISystemType, AISystemConfig] = {}
        self._register_all_systems()
    
    def _register_all_systems(self):
        """Register all 52 AI systems with their configurations."""
        
        # Core AI Systems (1-16) - Most are implemented
        self.systems[AISystemType.INTAKE] = AISystemConfig(
            system_type=AISystemType.INTAKE,
            name="Intelligent Intake System",
            description="Video preprocessing and quality assessment",
            module_path="..intelligent_intake",
            class_name="IntelligentIntake",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.CLIP_SELECTION] = AISystemConfig(
            system_type=AISystemType.CLIP_SELECTION,
            name="Intelligent Clip Selector",
            description="AI-powered clip selection with viral potential",
            module_path="..clip_selector",
            class_name="IntelligentClipSelector",
            is_implemented=True,
            gpu_required=True,
            category="core"
        )
        
        self.systems[AISystemType.FACE_EMOTION] = AISystemConfig(
            system_type=AISystemType.FACE_EMOTION,
            name="Face Emotion System",
            description="Emotion detection and analysis",
            module_path="..face_emotion_system",
            class_name="FaceEmotionSystem",
            is_implemented=True,
            gpu_required=True,
            category="core"
        )
        
        self.systems[AISystemType.TRANSCRIPTION] = AISystemConfig(
            system_type=AISystemType.TRANSCRIPTION,
            name="Transcription Intelligence",
            description="Audio-to-text with contextual understanding",
            module_path="..contextual_transcription.contextual_transcription_intelligence",
            class_name="ContextualTranscriptionIntelligence",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.PATTERN_RECOGNITION] = AISystemConfig(
            system_type=AISystemType.PATTERN_RECOGNITION,
            name="Pattern Recognition",
            description="Synchronized pattern detection across modalities",
            module_path="..patterns.intelligent_synchronized_pattern_recognizer",
            class_name="IntelligentSynchronizedPatternRecognizer",
            is_implemented=True,
            gpu_required=True,
            category="core"
        )
        
        self.systems[AISystemType.BATCH_PROCESSING] = AISystemConfig(
            system_type=AISystemType.BATCH_PROCESSING,
            name="Batch Processing",
            description="Efficient batch video processing",
            module_path="..batch_processing.batch_processor",
            class_name="IntelligentBatchProcessor",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.REAL_TIME_LEARNING] = AISystemConfig(
            system_type=AISystemType.REAL_TIME_LEARNING,
            name="Real-time Learning",
            description="Continuous model improvement",
            module_path="..real_time_learning.real_time_learning_engine",
            class_name="RealTimeLearningEngine",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.DURATION_INTELLIGENCE] = AISystemConfig(
            system_type=AISystemType.DURATION_INTELLIGENCE,
            name="Duration Intelligence",
            description="Optimal clip duration prediction",
            module_path="..duration_intelligence.duration_intelligence",
            class_name="DurationIntelligence",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.PATTERN_DATABASE] = AISystemConfig(
            system_type=AISystemType.PATTERN_DATABASE,
            name="Pattern Database",
            description="Viral pattern storage and matching",
            module_path="..patterns.pattern_database",
            class_name="PatternDatabase",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.INTELLIGENT_EFFECTS] = AISystemConfig(
            system_type=AISystemType.INTELLIGENT_EFFECTS,
            name="Intelligent Effects",
            description="AI-powered effect selection",
            module_path="..intelligent_effects.intelligent_effect_selector",
            class_name="IntelligentEffectSelector",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.AUDIO_INTELLIGENCE] = AISystemConfig(
            system_type=AISystemType.AUDIO_INTELLIGENCE,
            name="Audio Intelligence",
            description="Sound analysis and optimization",
            module_path="..audio_intelligence.intelligent_audio_system",
            class_name="IntelligentAudioSystem",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.VISUAL_LEARNING] = AISystemConfig(
            system_type=AISystemType.VISUAL_LEARNING,
            name="Visual Learning",
            description="Adaptive visual enhancement",
            module_path="..visual_learning.intelligent_visual_learning_system",
            class_name="IntelligentVisualLearningSystem",
            is_implemented=True,
            gpu_required=True,
            category="core"
        )
        
        self.systems[AISystemType.QUALITY_PREDICTION] = AISystemConfig(
            system_type=AISystemType.QUALITY_PREDICTION,
            name="Quality Prediction",
            description="Content quality assessment",
            module_path="..quality_prediction.quality_prediction_engine",
            class_name="QualityPredictionEngine",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.PLATFORM_INTELLIGENCE] = AISystemConfig(
            system_type=AISystemType.PLATFORM_INTELLIGENCE,
            name="Platform Intelligence",
            description="Platform-specific optimization",
            module_path="..platform_intelligence.intelligent_platform_profiles",
            class_name="IntelligentPlatformProfiles",
            is_implemented=True,
            category="core"
        )
        
        self.systems[AISystemType.VIRAL_INTELLIGENCE] = AISystemConfig(
            system_type=AISystemType.VIRAL_INTELLIGENCE,
            name="Viral Intelligence",
            description="Viral potential prediction and optimization",
            module_path="..viral_intelligence.viral_intelligence_engine",
            class_name="ViralIntelligenceEngine",
            is_implemented=True,
            gpu_required=True,
            category="core",
            performance_score=0.95
        )
        
        self.systems[AISystemType.PERFORMANCE_OPTIMIZATION] = AISystemConfig(
            system_type=AISystemType.PERFORMANCE_OPTIMIZATION,
            name="Performance Optimization",
            description="System performance monitoring",
            module_path="..performance_optimization.performance_optimization_engine",
            class_name="PerformanceOptimizationEngine",
            is_implemented=True,
            category="core"
        )
        
        # Scene and Motion Intelligence (17-21)
        self.systems[AISystemType.SCENE_DETECTION] = AISystemConfig(
            system_type=AISystemType.SCENE_DETECTION,
            name="Scene Detection",
            description="Scene change and transition detection",
            module_path="..scene_detection.scene_detection_engine",
            class_name="SceneDetectionEngine",
            is_implemented=True,
            gpu_required=True,
            category="scene_motion"
        )
        
        self.systems[AISystemType.OBJECT_RECOGNITION] = AISystemConfig(
            system_type=AISystemType.OBJECT_RECOGNITION,
            name="Object Detection",
            description="YOLO-based object identification",
            module_path="..scene_motion_intelligence.yolo_object_detector",
            class_name="YOLOObjectDetector",
            is_implemented=True,
            gpu_required=True,
            category="scene_motion"
        )
        
        self.systems[AISystemType.OBJECT_TRACKING] = AISystemConfig(
            system_type=AISystemType.OBJECT_TRACKING,
            name="Object Tracking",
            description="Multi-object tracking across frames",
            module_path="..object_tracking.object_tracking_engine",
            class_name="ObjectTrackingEngine",
            is_implemented=True,
            gpu_required=True,
            category="scene_motion"
        )
        
        self.systems[AISystemType.ACTION_RECOGNITION] = AISystemConfig(
            system_type=AISystemType.ACTION_RECOGNITION,
            name="Action Recognition",
            description="Human action and gesture recognition",
            module_path="..action_recognition.action_recognition_engine",
            class_name="ActionRecognitionEngine",
            is_implemented=True,
            gpu_required=True,
            category="scene_motion"
        )
        
        self.systems[AISystemType.SCENE_DETECTION] = AISystemConfig(
            system_type=AISystemType.SCENE_DETECTION,
            name="Scene Classifier",
            description="Content categorization",
            module_path="..scene_motion_intelligence.scene_classifier",
            class_name="SceneClassifier",
            is_implemented=True,
            category="scene_motion"
        )
        
        # Text and Language Intelligence (22-27)
        self.systems[AISystemType.OCR_ENGINE] = AISystemConfig(
            system_type=AISystemType.OCR_ENGINE,
            name="OCR Engine",
            description="Text extraction from video frames",
            module_path="..text_extraction.ocr_engine",
            class_name="OCREngine",
            is_implemented=True,
            category="text_language"
        )
        
        self.systems[AISystemType.LANGUAGE_DETECTOR] = AISystemConfig(
            system_type=AISystemType.LANGUAGE_DETECTOR,
            name="Language Detector",
            description="Multi-language content analysis",
            module_path="..text_extraction.language_detector",
            class_name="LanguageDetector",
            is_implemented=True,
            category="text_language"
        )
        
        self.systems[AISystemType.CAPTION_GENERATION] = AISystemConfig(
            system_type=AISystemType.CAPTION_GENERATION,
            name="Caption Generation",
            description="AI-generated captions and subtitles",
            module_path="..caption_generation.caption_generation_engine",
            class_name="CaptionGenerationEngine",
            is_implemented=True,
            gpu_required=True,
            category="text_language"
        )
        
        self.systems[AISystemType.HASHTAG_INTELLIGENCE] = AISystemConfig(
            system_type=AISystemType.HASHTAG_INTELLIGENCE,
            name="Hashtag Intelligence",
            description="Trending hashtag recommendations",
            module_path="..hashtag_intelligence.hashtag_intelligence_engine",
            class_name="HashtagIntelligenceEngine",
            is_implemented=True,
            category="text_language"
        )
        
        self.systems[AISystemType.SCRIPT_GENERATION] = AISystemConfig(
            system_type=AISystemType.SCRIPT_GENERATION,
            name="Script Generation",
            description="Content script creation",
            module_path="..script_generation.script_generation_engine",
            class_name="ScriptGenerationEngine",
            is_implemented=True,
            category="text_language"
        )
        
        self.systems[AISystemType.TRANSCRIPTION_SERVICE] = AISystemConfig(
            system_type=AISystemType.TRANSCRIPTION_SERVICE,
            name="Transcription Service",
            description="Professional transcription API",
            module_path="..transcription_intelligence.transcription_service_api",
            class_name="TranscriptionServiceAPI",
            is_implemented=True,
            category="text_language"
        )
        
        # Visual Enhancement Systems (28-35)
        self.systems[AISystemType.THUMBNAIL_INTELLIGENCE] = AISystemConfig(
            system_type=AISystemType.THUMBNAIL_INTELLIGENCE,
            name="Thumbnail Intelligence",
            description="Click-optimized thumbnail generation",
            module_path="..thumbnail_intelligence.thumbnail_intelligence_engine",
            class_name="ThumbnailIntelligenceEngine",
            is_implemented=True,
            gpu_required=True,
            category="visual_enhancement",
            performance_score=0.92
        )
        
        self.systems[AISystemType.COLOR_GRADING] = AISystemConfig(
            system_type=AISystemType.COLOR_GRADING,
            name="Color Grading",
            description="Automated color correction",
            module_path="..color_grading.color_grading_engine",
            class_name="ColorGradingEngine",
            is_implemented=True,
            gpu_required=True,
            category="visual_enhancement"
        )
        
        self.systems[AISystemType.VISUAL_STYLE_MATCHER] = AISystemConfig(
            system_type=AISystemType.VISUAL_STYLE_MATCHER,
            name="Visual Style Matcher",
            description="Style consistency enforcement",
            module_path="..visual_learning.style_matcher",
            class_name="VisualStyleMatcher",
            is_implemented=True,
            category="visual_enhancement"
        )
        
        self.systems[AISystemType.QUALITY_OPTIMIZER] = AISystemConfig(
            system_type=AISystemType.QUALITY_OPTIMIZER,
            name="Quality Optimizer",
            description="Visual quality enhancement",
            module_path="..visual_learning.quality_optimizer",
            class_name="QualityOptimizer",
            is_implemented=True,
            gpu_required=True,
            category="visual_enhancement"
        )
        
        self.systems[AISystemType.AESTHETIC_SCORER] = AISystemConfig(
            system_type=AISystemType.AESTHETIC_SCORER,
            name="Aesthetic Scorer",
            description="Beauty and appeal assessment",
            module_path="..visual_learning.aesthetic_scorer",
            class_name="AestheticScorer",
            is_implemented=True,
            category="visual_enhancement"
        )
        
        self.systems[AISystemType.FILTER_EFFECTIVENESS] = AISystemConfig(
            system_type=AISystemType.FILTER_EFFECTIVENESS,
            name="Filter Effectiveness",
            description="Filter impact analysis",
            module_path="..visual_learning.filter_effectiveness_analyzer",
            class_name="FilterEffectivenessAnalyzer",
            is_implemented=True,
            category="visual_enhancement"
        )
        
        self.systems[AISystemType.COMPOSITION_EFFECTIVENESS] = AISystemConfig(
            system_type=AISystemType.COMPOSITION_EFFECTIVENESS,
            name="Composition Effectiveness",
            description="Rule of thirds and composition",
            module_path="..visual_learning.composition_effectiveness_analyzer",
            class_name="CompositionEffectivenessAnalyzer",
            is_implemented=True,
            category="visual_enhancement"
        )
        
        self.systems[AISystemType.AUTO_VISUAL_ADJUSTER] = AISystemConfig(
            system_type=AISystemType.AUTO_VISUAL_ADJUSTER,
            name="Auto Visual Adjuster",
            description="Automatic visual improvements",
            module_path="..visual_learning.auto_visual_adjuster",
            class_name="AutoVisualAdjuster",
            is_implemented=True,
            gpu_required=True,
            category="visual_enhancement"
        )
        
        # Trend and Analytics Systems (36-42)
        self.systems[AISystemType.TREND_FORECASTING] = AISystemConfig(
            system_type=AISystemType.TREND_FORECASTING,
            name="Trend Forecasting",
            description="Viral trend prediction",
            module_path="..trend_forecasting.trend_forecasting_engine",
            class_name="TrendForecastingEngine",
            is_implemented=True,
            category="trend_analytics",
            performance_score=0.90
        )
        
        self.systems[AISystemType.REAL_TIME_TREND_DETECTOR] = AISystemConfig(
            system_type=AISystemType.REAL_TIME_TREND_DETECTOR,
            name="Real-time Trend Detector",
            description="Current trend identification",
            module_path="..trend_forecasting.real_time_trend_detector",
            class_name="RealTimeTrendDetector",
            is_implemented=True,
            category="trend_analytics"
        )
        
        self.systems[AISystemType.CROSS_PLATFORM_ANALYZER] = AISystemConfig(
            system_type=AISystemType.CROSS_PLATFORM_ANALYZER,
            name="Cross-platform Analyzer",
            description="Multi-platform performance",
            module_path="..trend_forecasting.cross_platform_analyzer",
            class_name="CrossPlatformAnalyzer",
            is_implemented=True,
            category="trend_analytics"
        )
        
        self.systems[AISystemType.MARKET_TREND_ANALYZER] = AISystemConfig(
            system_type=AISystemType.MARKET_TREND_ANALYZER,
            name="Market Trend Analyzer",
            description="Market and audience analysis",
            module_path="..market_analysis.market_trend_analyzer",
            class_name="MarketTrendAnalyzer",
            is_implemented=True,
            category="trend_analytics"
        )
        
        self.systems[AISystemType.CLIP_PERFORMANCE_ANALYTICS] = AISystemConfig(
            system_type=AISystemType.CLIP_PERFORMANCE_ANALYTICS,
            name="Clip Performance Analytics",
            description="Performance tracking",
            module_path="..analytics.clip_performance_analytics",
            class_name="ClipPerformanceAnalytics",
            is_implemented=True,
            category="trend_analytics"
        )
        
        self.systems[AISystemType.ADVANCED_RECOMMENDATION] = AISystemConfig(
            system_type=AISystemType.ADVANCED_RECOMMENDATION,
            name="Advanced Recommendation",
            description="ML-based recommendations",
            module_path="..recommendation.advanced_recommendation_engine",
            class_name="AdvancedRecommendationEngine",
            is_implemented=True,
            gpu_required=True,
            category="trend_analytics"
        )
        
        self.systems[AISystemType.MULTI_ARMED_BANDIT] = AISystemConfig(
            system_type=AISystemType.MULTI_ARMED_BANDIT,
            name="Multi-armed Bandit",
            description="A/B testing optimization",
            module_path="..optimization.multi_armed_bandit",
            class_name="MultiArmedBanditOptimizer",
            is_implemented=True,
            category="trend_analytics"
        )
        
        # Quality Assessment Systems (43-47)
        self.systems[AISystemType.VMAF_INTEGRATION] = AISystemConfig(
            system_type=AISystemType.VMAF_INTEGRATION,
            name="VMAF Integration",
            description="Video quality metrics",
            module_path="..video_quality_assessment.vmaf_integration_engine",
            class_name="VMAFIntegrationEngine",
            is_implemented=True,
            category="quality_assessment"
        )
        
        self.systems[AISystemType.PERCEPTUAL_QUALITY] = AISystemConfig(
            system_type=AISystemType.PERCEPTUAL_QUALITY,
            name="Perceptual Quality",
            description="Human perception modeling",
            module_path="..video_quality_assessment.perceptual_quality_engine",
            class_name="PerceptualQualityEngine",
            is_implemented=True,
            category="quality_assessment"
        )
        
        self.systems[AISystemType.COMPRESSION_OPTIMIZATION] = AISystemConfig(
            system_type=AISystemType.COMPRESSION_OPTIMIZATION,
            name="Compression Optimization",
            description="Encoding optimization",
            module_path="..video_quality_assessment.compression_optimization_engine",
            class_name="CompressionOptimizationEngine",
            is_implemented=True,
            category="quality_assessment"
        )
        
        self.systems[AISystemType.ARTIFACT_DETECTION] = AISystemConfig(
            system_type=AISystemType.ARTIFACT_DETECTION,
            name="Artifact Detection",
            description="Quality issue identification",
            module_path="..video_quality_assessment.artifact_detection_engine",
            class_name="ArtifactDetectionEngine",
            is_implemented=True,
            category="quality_assessment"
        )
        
        self.systems[AISystemType.PSNR_ANALYSIS] = AISystemConfig(
            system_type=AISystemType.PSNR_ANALYSIS,
            name="PSNR Analysis",
            description="Peak signal-to-noise ratio",
            module_path="..video_quality_assessment.psnr_analysis_engine",
            class_name="PSNRAnalysisEngine",
            is_implemented=True,
            category="quality_assessment"
        )
        
        # Audio and Specialized Systems (48-52)
        self.systems[AISystemType.AUDIO_SOURCE_SEPARATION] = AISystemConfig(
            system_type=AISystemType.AUDIO_SOURCE_SEPARATION,
            name="Audio Source Separation",
            description="Audio channel isolation",
            module_path="..audio_intelligence.audio_source_separation",
            class_name="AudioSourceSeparation",
            is_implemented=True,
            gpu_required=True,
            category="audio_specialized"
        )
        
        self.systems[AISystemType.LOOP_DETECTION] = AISystemConfig(
            system_type=AISystemType.LOOP_DETECTION,
            name="Loop Detection",
            description="Audio loop identification",
            module_path="..audio_intelligence.loop_detection_engine",
            class_name="LoopDetectionEngine",
            is_implemented=True,
            category="audio_specialized"
        )
        
        self.systems[AISystemType.MULTI_MODAL_UNDERSTANDING] = AISystemConfig(
            system_type=AISystemType.MULTI_MODAL_UNDERSTANDING,
            name="Multi-modal Understanding",
            description="Cross-modal analysis",
            module_path="..multi_modal.multi_modal_understanding_engine",
            class_name="MultiModalUnderstandingEngine",
            is_implemented=True,
            gpu_required=True,
            category="audio_specialized",
            performance_score=0.88
        )
        
        self.systems[AISystemType.EDGE_DEPLOYMENT] = AISystemConfig(
            system_type=AISystemType.EDGE_DEPLOYMENT,
            name="Edge Deployment",
            description="Mobile/edge optimization",
            module_path="..edge_deployment.edge_deployment_engine",
            class_name="EdgeDeploymentEngine",
            is_implemented=True,
            category="audio_specialized"
        )
        
        self.systems[AISystemType.BRAND_CONSISTENCY] = AISystemConfig(
            system_type=AISystemType.BRAND_CONSISTENCY,
            name="Brand Consistency",
            description="Brand guideline enforcement",
            module_path="..brand_consistency.brand_consistency_engine",
            class_name="BrandConsistencyEngine",
            is_implemented=True,
            category="audio_specialized"
        )
        
        # New Real AI Systems (53-57) - All IMPLEMENTED with real ML
        self.systems[AISystemType.REAL_TIME_OCR] = AISystemConfig(
            system_type=AISystemType.REAL_TIME_OCR,
            name="Real-time OCR Engine",
            description="High-performance text extraction from video frames using EasyOCR",
            module_path="..text_extraction.real_time_ocr_engine",
            class_name="RealTimeOCREngine",
            is_implemented=True,
            gpu_required=True,
            category="new_real_systems",
            performance_score=0.90
        )
        
        self.systems[AISystemType.ADVANCED_FACE_RECOGNITION] = AISystemConfig(
            system_type=AISystemType.ADVANCED_FACE_RECOGNITION,
            name="Advanced Face Recognition Engine", 
            description="Comprehensive face recognition with identity tracking and demographic analysis",
            module_path="..face_recognition.advanced_face_recognition_engine",
            class_name="AdvancedFaceRecognitionEngine",
            is_implemented=True,
            gpu_required=True,
            category="new_real_systems",
            performance_score=0.88
        )
        
        self.systems[AISystemType.MUSIC_GENRE_CLASSIFICATION] = AISystemConfig(
            system_type=AISystemType.MUSIC_GENRE_CLASSIFICATION,
            name="Music Genre Classification Engine",
            description="Advanced music genre classification with mood analysis and viral potential scoring",
            module_path="..music_analysis.music_genre_classifier",
            class_name="MusicGenreClassifier",
            is_implemented=True,
            gpu_required=False,
            category="new_real_systems",
            performance_score=0.85
        )
        
        self.systems[AISystemType.AUTOMATED_TRANSCRIPTION] = AISystemConfig(
            system_type=AISystemType.AUTOMATED_TRANSCRIPTION,
            name="Automated Transcription Engine",
            description="High-accuracy speech-to-text with speaker diarization and viral phrase detection",
            module_path="..transcription.automated_transcription_engine",
            class_name="AutomatedTranscriptionEngine",
            is_implemented=True,
            gpu_required=True,
            category="new_real_systems",
            performance_score=0.92
        )
        
        self.systems[AISystemType.VISUAL_QUALITY_ASSESSMENT] = AISystemConfig(
            system_type=AISystemType.VISUAL_QUALITY_ASSESSMENT,
            name="Visual Quality Assessment Engine",
            description="Comprehensive video quality assessment with technical and aesthetic analysis",
            module_path="..visual_quality.visual_quality_assessment_engine",
            class_name="VisualQualityAssessmentEngine",
            is_implemented=True,
            gpu_required=False,
            category="new_real_systems",
            performance_score=0.87
        )
    
    def get_system_config(self, system_type: AISystemType) -> Optional[AISystemConfig]:
        """Get configuration for a specific AI system."""
        return self.systems.get(system_type)
    
    def get_all_systems(self) -> Dict[AISystemType, AISystemConfig]:
        """Get all registered AI systems."""
        return self.systems
    
    def get_implemented_systems(self) -> Dict[AISystemType, AISystemConfig]:
        """Get only implemented AI systems."""
        return {
            system_type: config 
            for system_type, config in self.systems.items() 
            if config.is_implemented
        }
    
    def get_systems_by_category(self, category: str) -> Dict[AISystemType, AISystemConfig]:
        """Get AI systems by category."""
        return {
            system_type: config 
            for system_type, config in self.systems.items() 
            if config.category == category
        }
    
    def get_gpu_required_systems(self) -> Dict[AISystemType, AISystemConfig]:
        """Get AI systems that require GPU."""
        return {
            system_type: config 
            for system_type, config in self.systems.items() 
            if config.gpu_required
        }
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get statistics about registered AI systems."""
        total_systems = len(self.systems)
        implemented_systems = sum(1 for config in self.systems.values() if config.is_implemented)
        gpu_systems = sum(1 for config in self.systems.values() if config.gpu_required)
        
        categories = {}
        for config in self.systems.values():
            if config.category not in categories:
                categories[config.category] = 0
            categories[config.category] += 1
        
        return {
            "total_systems": total_systems,
            "implemented_systems": implemented_systems,
            "implementation_rate": implemented_systems / total_systems * 100,
            "gpu_required_systems": gpu_systems,
            "categories": categories
        }


# Global registry instance
ai_systems_registry = AISystemsRegistry()