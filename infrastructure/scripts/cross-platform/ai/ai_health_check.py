#!/usr/bin/env python3
"""
Auriel AI Systems Health Check
============================

Comprehensive health check for all 52 AI intelligence systems.
Verifies operational status, response times, and functionality.
"""

import os
import sys
import time
import asyncio
import logging
import traceback
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import json

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class AISystemInfo:
    """Information about an AI system."""
    system_id: int
    name: str
    category: str
    file_path: str
    class_name: str
    description: str
    is_operational: bool = False
    response_time: float = 0.0
    error_message: str = ""
    health_score: float = 0.0
    last_check: Optional[datetime] = None

class AISystemsHealthChecker:
    """Comprehensive health checker for all 52 AI systems."""
    
    def __init__(self):
        self.systems: Dict[int, AISystemInfo] = {}
        self.failed_systems: List[int] = []
        self.total_checks = 0
        self.successful_checks = 0
        self._initialize_system_registry()
    
    def _initialize_system_registry(self):
        """Initialize registry of all 52 AI systems."""
        
        # Core AI Systems (1-16) - From orchestration engine
        self.systems[1] = AISystemInfo(
            1, "Intelligent Intake System", "Core Processing",
            "src/agents/ai_ml/video_processing/intelligent_intake_system.py",
            "IntelligentIntakeSystem",
            "Primary video analysis and metadata extraction"
        )
        
        self.systems[2] = AISystemInfo(
            2, "Intelligent Clip Selector", "Content Selection",
            "src/agents/ai_ml/clip_selection/intelligent_clip_selector.py",
            "IntelligentClipSelector",
            "AI-powered clip selection and optimization"
        )
        
        self.systems[3] = AISystemInfo(
            3, "Face Emotion Intelligence", "Emotion Analysis",
            "src/agents/ai_ml/face_emotion/intelligent_face_emotion_system.py",
            "IntelligentFaceEmotionSystem",
            "Real-time facial emotion detection and analysis"
        )
        
        self.systems[4] = AISystemInfo(
            4, "Contextual Transcription", "Speech Processing",
            "src/agents/ai_ml/contextual_transcription/contextual_transcription_intelligence.py",
            "ContextualTranscriptionIntelligence",
            "Intelligent speech-to-text with context awareness"
        )
        
        self.systems[5] = AISystemInfo(
            5, "Pattern Recognition System", "Pattern Analysis",
            "src/agents/ai_ml/patterns/synchronized_pattern_recognition.py",
            "IntelligentSynchronizedPatternRecognizer",
            "Advanced pattern recognition and synchronization"
        )
        
        self.systems[6] = AISystemInfo(
            6, "Batch Processing Engine", "Processing Management",
            "src/agents/ai_ml/batch_processing/batch_processor.py",
            "IntelligentBatchProcessor",
            "Efficient batch processing of multiple videos"
        )
        
        self.systems[7] = AISystemInfo(
            7, "Real-Time Learning Engine", "Adaptive Learning",
            "src/agents/ai_ml/real_time_learning/real_time_learning_engine.py",
            "RealTimeLearningEngine",
            "Continuous learning and model adaptation"
        )
        
        self.systems[8] = AISystemInfo(
            8, "Duration Intelligence", "Timing Optimization",
            "src/agents/ai_ml/duration_intelligence/duration_intelligence.py",
            "DurationIntelligence",
            "Optimal content duration prediction"
        )
        
        self.systems[9] = AISystemInfo(
            9, "Pattern Database", "Data Management",
            "src/agents/ai_ml/patterns/pattern_database.py",
            "PatternDatabase",
            "Centralized pattern storage and retrieval"
        )
        
        self.systems[10] = AISystemInfo(
            10, "Intelligent Effects", "Visual Enhancement",
            "src/agents/ai_ml/intelligent_effects/intelligent_effect_selector.py",
            "IntelligentEffectSelector",
            "AI-driven visual effects selection"
        )
        
        self.systems[11] = AISystemInfo(
            11, "Audio Intelligence", "Audio Processing",
            "src/agents/ai_ml/audio_intelligence/intelligent_audio_system.py",
            "IntelligentAudioSystem",
            "Advanced audio analysis and enhancement"
        )
        
        self.systems[12] = AISystemInfo(
            12, "Visual Learning System", "Visual Analysis",
            "src/agents/ai_ml/visual_learning/intelligent_visual_learning_system.py",
            "IntelligentVisualLearningSystem",
            "Advanced visual pattern learning and analysis"
        )
        
        self.systems[13] = AISystemInfo(
            13, "Quality Prediction Engine", "Quality Assessment",
            "src/agents/ai_ml/quality_prediction/quality_prediction_engine.py",
            "QualityPredictionEngine",
            "Content quality prediction and optimization"
        )
        
        self.systems[14] = AISystemInfo(
            14, "Platform Intelligence", "Platform Optimization",
            "src/agents/ai_ml/platform_intelligence/intelligent_platform_profiles.py",
            "IntelligentPlatformProfiles",
            "Multi-platform optimization and targeting"
        )
        
        self.systems[15] = AISystemInfo(
            15, "Viral Intelligence Engine", "Virality Prediction",
            "src/agents/ai_ml/viral_intelligence/viral_intelligence_engine.py",
            "ViralIntelligenceEngine",
            "Advanced viral potential prediction"
        )
        
        self.systems[16] = AISystemInfo(
            16, "Performance Optimization", "System Optimization",
            "src/agents/ai_ml/performance_optimization/performance_optimization_engine.py",
            "PerformanceOptimizationEngine",
            "System-wide performance optimization"
        )
        
        # Extended AI Systems (17-52) - Additional specialized systems
        
        # Scene and Motion Intelligence (17-21)
        self.systems[17] = AISystemInfo(
            17, "Scene Detection Engine", "Scene Analysis",
            "src/agents/ai_ml/scene_detection/scene_detection_engine.py",
            "SceneDetectionEngine",
            "Intelligent scene change detection"
        )
        
        self.systems[18] = AISystemInfo(
            18, "Object Detection Engine", "Object Recognition",
            "src/agents/ai_ml/object_detection/detection_engine.py",
            "DetectionEngine",
            "Real-time object detection and tracking"
        )
        
        self.systems[19] = AISystemInfo(
            19, "Object Tracking Engine", "Motion Tracking",
            "src/agents/ai_ml/object_tracking/tracking_engine.py",
            "TrackingEngine",
            "Advanced object tracking across frames"
        )
        
        self.systems[20] = AISystemInfo(
            20, "Action Recognition Engine", "Action Analysis",
            "src/agents/ai_ml/action_recognition/action_engine.py",
            "ActionEngine",
            "Human action and gesture recognition"
        )
        
        self.systems[21] = AISystemInfo(
            21, "Scene Classifier", "Scene Understanding",
            "src/agents/ai_ml/scene_motion_intelligence/scene_classifier.py",
            "SceneClassifier",
            "Advanced scene classification and understanding"
        )
        
        # Text and Language Intelligence (22-27)
        self.systems[22] = AISystemInfo(
            22, "OCR Engine", "Text Extraction",
            "src/agents/ai_ml/text_extraction/ocr_engine.py",
            "OCREngine",
            "Optical character recognition from video"
        )
        
        self.systems[23] = AISystemInfo(
            23, "Language Detector", "Language Processing",
            "src/agents/ai_ml/text_extraction/language_detector.py",
            "LanguageDetector",
            "Multi-language detection and processing"
        )
        
        self.systems[24] = AISystemInfo(
            24, "Caption Generation Intelligence", "Caption Generation",
            "src/agents/ai_ml/caption_generation/caption_generation_intelligence.py",
            "CaptionGenerationIntelligence",
            "AI-powered caption generation"
        )
        
        self.systems[25] = AISystemInfo(
            25, "Hashtag Intelligence", "Social Optimization",
            "src/agents/ai_ml/hashtag_intelligence/hashtag_intelligence_engine.py",
            "HashtagIntelligenceEngine",
            "Intelligent hashtag generation and optimization"
        )
        
        self.systems[26] = AISystemInfo(
            26, "Script Generation Engine", "Content Creation",
            "src/agents/ai_ml/content_creation/script_generation_engine.py",
            "ScriptGenerationEngine",
            "AI-powered script and content generation"
        )
        
        self.systems[27] = AISystemInfo(
            27, "Transcription Service API", "Speech Processing",
            "src/agents/ai_ml/transcription_intelligence/transcription_service_api.py",
            "TranscriptionServiceAPI",
            "Advanced transcription service integration"
        )
        
        # Visual Enhancement Systems (28-35)
        self.systems[28] = AISystemInfo(
            28, "Thumbnail Intelligence", "Thumbnail Optimization",
            "src/agents/ai_ml/thumbnail_intelligence/thumbnail_intelligence_engine.py",
            "ThumbnailIntelligenceEngine",
            "AI-powered thumbnail generation and optimization"
        )
        
        self.systems[29] = AISystemInfo(
            29, "Color Grading Intelligence", "Color Enhancement",
            "src/agents/ai_ml/color_grading_intelligence/lut_intelligence_system.py",
            "LUTIntelligenceSystem",
            "Intelligent color grading and LUT optimization"
        )
        
        self.systems[30] = AISystemInfo(
            30, "Visual Style Matcher", "Style Analysis",
            "src/agents/ai_ml/visual_learning/style_matcher.py",
            "StyleMatcher",
            "Visual style matching and adaptation"
        )
        
        self.systems[31] = AISystemInfo(
            31, "Quality Optimizer", "Quality Enhancement",
            "src/agents/ai_ml/visual_learning/quality_optimizer.py",
            "QualityOptimizer",
            "Automated quality enhancement"
        )
        
        self.systems[32] = AISystemInfo(
            32, "Aesthetic Scorer", "Aesthetic Analysis",
            "src/agents/ai_ml/visual_learning/aesthetic_scorer.py",
            "AestheticScorer",
            "AI-powered aesthetic scoring"
        )
        
        self.systems[33] = AISystemInfo(
            33, "Filter Effectiveness Analyzer", "Filter Optimization",
            "src/agents/ai_ml/visual_learning/filter_effectiveness_analyzer.py",
            "FilterEffectivenessAnalyzer",
            "Video filter effectiveness analysis"
        )
        
        self.systems[34] = AISystemInfo(
            34, "Composition Analyzer", "Composition Analysis",
            "src/agents/ai_ml/visual_learning/composition_effectiveness_analyzer.py",
            "CompositionEffectivenessAnalyzer",
            "Video composition effectiveness analysis"
        )
        
        self.systems[35] = AISystemInfo(
            35, "Auto Visual Adjuster", "Visual Automation",
            "src/agents/ai_ml/visual_learning/auto_visual_adjuster.py",
            "AutoVisualAdjuster",
            "Automated visual adjustments and enhancements"
        )
        
        # Trend and Analytics Systems (36-42)
        self.systems[36] = AISystemInfo(
            36, "Trend Forecasting Engine", "Trend Analysis",
            "src/agents/ai_ml/trend_forecasting/trend_forecasting_engine.py",
            "TrendForecastingEngine",
            "Advanced trend prediction and forecasting"
        )
        
        self.systems[37] = AISystemInfo(
            37, "Real-Time Trend Detector", "Trend Detection",
            "src/agents/ai_ml/trend_forecasting/real_time_trend_detector.py",
            "RealTimeTrendDetector",
            "Real-time trend detection and analysis"
        )
        
        self.systems[38] = AISystemInfo(
            38, "Cross-Platform Analyzer", "Platform Analysis",
            "src/agents/ai_ml/trend_forecasting/cross_platform_analyzer.py",
            "CrossPlatformAnalyzer",
            "Multi-platform trend analysis"
        )
        
        self.systems[39] = AISystemInfo(
            39, "Competitive Intelligence", "Market Analysis",
            "src/agents/ai_ml/competitive_intelligence/market_trend_analyzer.py",
            "MarketTrendAnalyzer",
            "Competitive market trend analysis"
        )
        
        self.systems[40] = AISystemInfo(
            40, "Performance Analytics Engine", "Analytics",
            "src/agents/ai_ml/clip_performance_analytics/clip_performance_analytics_engine.py",
            "ClipPerformanceAnalyticsEngine",
            "Comprehensive performance analytics"
        )
        
        self.systems[41] = AISystemInfo(
            41, "Advanced Recommendation Engine", "Recommendations",
            "src/agents/ai_ml/recommendation/advanced_recommendation_engine.py",
            "AdvancedRecommendationEngine",
            "AI-powered content recommendations"
        )
        
        self.systems[42] = AISystemInfo(
            42, "Multi-Armed Bandit Optimizer", "Optimization",
            "src/agents/ai_ml/recommendation_engine/multi_armed_bandit_optimizer.py",
            "MultiArmedBanditOptimizer",
            "Advanced optimization using multi-armed bandit algorithms"
        )
        
        # Quality Assessment Systems (43-47)
        self.systems[43] = AISystemInfo(
            43, "VMAF Integration Engine", "Video Quality",
            "src/agents/ai_ml/video_quality_assessment/vmaf_integration_engine.py",
            "VMAFIntegrationEngine",
            "VMAF-based video quality assessment"
        )
        
        self.systems[44] = AISystemInfo(
            44, "Perceptual Quality Engine", "Quality Assessment",
            "src/agents/ai_ml/video_quality_assessment/perceptual_quality_engine.py",
            "PerceptualQualityEngine",
            "Perceptual video quality analysis"
        )
        
        self.systems[45] = AISystemInfo(
            45, "Compression Optimization", "Compression",
            "src/agents/ai_ml/video_quality_assessment/compression_optimization_engine.py",
            "CompressionOptimizationEngine",
            "Intelligent video compression optimization"
        )
        
        self.systems[46] = AISystemInfo(
            46, "Artifact Detection Engine", "Quality Control",
            "src/agents/ai_ml/video_quality_assessment/artifact_detection_engine.py",
            "ArtifactDetectionEngine",
            "Video artifact detection and correction"
        )
        
        self.systems[47] = AISystemInfo(
            47, "PSNR Analysis Engine", "Quality Metrics",
            "src/agents/ai_ml/video_quality_assessment/psnr_analysis_engine.py",
            "PSNRAnalysisEngine",
            "Peak signal-to-noise ratio analysis"
        )
        
        # Audio and Specialized Systems (48-52)
        self.systems[48] = AISystemInfo(
            48, "Audio Source Separation", "Audio Processing",
            "src/agents/ai_ml/audio_source_separation/separation_engine.py",
            "SeparationEngine",
            "Advanced audio source separation"
        )
        
        self.systems[49] = AISystemInfo(
            49, "Loop Detection Engine", "Audio Analysis",
            "src/agents/ai_ml/loop_optimization/loop_detection_engine.py",
            "LoopDetectionEngine",
            "Audio loop point detection and optimization"
        )
        
        self.systems[50] = AISystemInfo(
            50, "Multi-Modal Understanding", "Cross-Modal Analysis",
            "src/agents/ai_ml/multi_modal_understanding/multi_modal_understanding_engine.py",
            "MultiModalUnderstandingEngine",
            "Cross-modal content understanding"
        )
        
        self.systems[51] = AISystemInfo(
            51, "Edge Deployment System", "Deployment",
            "src/agents/ai_ml/edge_deployment/edge_deployment_system.py",
            "EdgeDeploymentSystem",
            "Edge computing deployment and optimization"
        )
        
        self.systems[52] = AISystemInfo(
            52, "Brand Consistency System", "Brand Management",
            "src/agents/ai_ml/brand_consistency/accessibility_features_system.py",
            "AccessibilityFeaturesSystem",
            "Brand consistency and accessibility features"
        )
    
    async def check_system_health(self, system_id: int) -> bool:
        """Check health of a specific AI system."""
        if system_id not in self.systems:
            logger.error(f"System {system_id} not found in registry")
            return False
        
        system = self.systems[system_id]
        start_time = time.time()
        
        try:
            # Check if file exists
            full_path = project_root / system.file_path
            if not full_path.exists():
                system.error_message = f"File not found: {system.file_path}"
                system.is_operational = False
                return False
            
            # Try to import the module
            module_path = system.file_path.replace('/', '.').replace('.py', '')
            try:
                module = __import__(module_path, fromlist=[system.class_name])
                system_class = getattr(module, system.class_name)
                
                # Try to instantiate the class
                if system.class_name in ['IntelligentPlatformProfiles']:
                    # Special case for systems that require config
                    from backend.agents.ai_ml.config.model_config import ModelConfig, ModelType
                    config = ModelConfig(
                        name=system.name.lower().replace(' ', '_'),
                        version="1.0.0",
                        model_type=ModelType.PATTERN_RECOGNIZER,
                        description=system.description
                    )
                    instance = system_class(config)
                else:
                    instance = system_class()
                
                # Check if instance has required methods
                required_methods = ['analyze_video', 'process', 'predict_quality']
                has_method = any(hasattr(instance, method) for method in required_methods)
                
                if has_method:
                    system.is_operational = True
                    system.response_time = time.time() - start_time
                    system.health_score = 1.0
                    system.error_message = ""
                else:
                    system.is_operational = False
                    system.error_message = "No required processing methods found"
                    
            except Exception as e:
                system.is_operational = False
                system.error_message = f"Import/instantiation failed: {str(e)}"
        
        except Exception as e:
            system.is_operational = False
            system.error_message = f"Health check failed: {str(e)}"
        
        system.last_check = datetime.now()
        return system.is_operational
    
    async def run_comprehensive_health_check(self) -> Dict[str, Any]:
        """Run comprehensive health check on all 52 AI systems."""
        logger.info("Starting comprehensive health check for all 52 AI systems...")
        
        start_time = time.time()
        check_tasks = []
        
        # Create health check tasks for all systems
        for system_id in range(1, 53):
            task = self.check_system_health(system_id)
            check_tasks.append(task)
        
        # Run all health checks concurrently
        results = await asyncio.gather(*check_tasks, return_exceptions=True)
        
        # Process results
        operational_count = 0
        failed_systems = []
        
        for i, result in enumerate(results):
            system_id = i + 1
            if isinstance(result, Exception):
                failed_systems.append(system_id)
                self.systems[system_id].error_message = str(result)
            elif result:
                operational_count += 1
            else:
                failed_systems.append(system_id)
        
        total_time = time.time() - start_time
        
        # Generate summary report
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_systems': 52,
            'operational_systems': operational_count,
            'failed_systems': len(failed_systems),
            'success_rate': (operational_count / 52) * 100,
            'total_check_time': total_time,
            'average_response_time': sum(s.response_time for s in self.systems.values()) / 52,
            'failed_system_ids': failed_systems,
            'system_details': {}
        }
        
        # Add detailed system information
        for system_id, system in self.systems.items():
            report['system_details'][system_id] = {
                'name': system.name,
                'category': system.category,
                'operational': system.is_operational,
                'response_time': system.response_time,
                'health_score': system.health_score,
                'error_message': system.error_message,
                'last_check': system.last_check.isoformat() if system.last_check else None
            }
        
        return report
    
    def generate_health_report(self, report: Dict[str, Any]) -> str:
        """Generate a formatted health report."""
        lines = []
        lines.append("=" * 80)
        lines.append("AURIEL AI SYSTEMS HEALTH CHECK REPORT")
        lines.append("=" * 80)
        lines.append(f"Report Generated: {report['timestamp']}")
        lines.append(f"Total Systems Checked: {report['total_systems']}")
        lines.append(f"Operational Systems: {report['operational_systems']}")
        lines.append(f"Failed Systems: {report['failed_systems']}")
        lines.append(f"Success Rate: {report['success_rate']:.1f}%")
        lines.append(f"Total Check Time: {report['total_check_time']:.2f} seconds")
        lines.append(f"Average Response Time: {report['average_response_time']:.3f} seconds")
        lines.append("")
        
        # System Status Summary
        lines.append("SYSTEM STATUS SUMMARY")
        lines.append("-" * 40)
        
        # Group by category
        categories = {}
        for system_id, details in report['system_details'].items():
            category = details['category']
            if category not in categories:
                categories[category] = []
            categories[category].append((system_id, details))
        
        for category, systems in categories.items():
            lines.append(f"\n{category}:")
            for system_id, details in systems:
                status = "✅ OPERATIONAL" if details['operational'] else "❌ FAILED"
                response_time = f"({details['response_time']:.3f}s)" if details['operational'] else ""
                lines.append(f"  {system_id:2d}. {details['name']} {status} {response_time}")
        
        # Failed Systems Details
        if report['failed_systems'] > 0:
            lines.append("\n" + "=" * 40)
            lines.append("FAILED SYSTEMS DETAILS")
            lines.append("=" * 40)
            
            for system_id in report['failed_system_ids']:
                details = report['system_details'][str(system_id)]
                lines.append(f"\nSystem {system_id}: {details['name']}")
                lines.append(f"  Category: {details['category']}")
                lines.append(f"  Error: {details['error_message']}")
        
        lines.append("\n" + "=" * 80)
        return "\n".join(lines)

async def main():
    """Main health check execution."""
    try:
        # Initialize health checker
        checker = AISystemsHealthChecker()
        
        # Run comprehensive health check
        report = await checker.run_comprehensive_health_check()
        
        # Generate and display report
        health_report = checker.generate_health_report(report)
        print(health_report)
        
        # Save report to file
        report_file = project_root / "logs" / f"ai_health_check_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_file.parent.mkdir(exist_ok=True)
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        # Save text report
        text_report_file = project_root / "logs" / f"ai_health_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(text_report_file, 'w') as f:
            f.write(health_report)
        
        logger.info(f"Health check completed. Reports saved to:")
        logger.info(f"  JSON: {report_file}")
        logger.info(f"  Text: {text_report_file}")
        
        # Return exit code based on success rate
        success_rate = report['success_rate']
        if success_rate >= 90:
            return 0  # Excellent
        elif success_rate >= 75:
            return 1  # Good but some issues
        elif success_rate >= 50:
            return 2  # Major issues
        else:
            return 3  # Critical failures
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        traceback.print_exc()
        return 4

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)