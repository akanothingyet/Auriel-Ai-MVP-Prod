#!/usr/bin/env python3
"""
Auriel AI Systems Activation Script
Activates all 52 AI systems by ensuring proper initialization
"""

import os
import sys
import json
import time
import logging
import subprocess
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ai_systems_activation.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class AISystemsActivator:
    """Activates all 52 AI systems with proper initialization"""
    
    def __init__(self):
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "total_systems": 52,
            "activated_systems": [],
            "failed_systems": [],
            "mock_systems": [],
            "initialization_errors": {},
            "performance_metrics": {},
            "recommendations": []
        }
        self.ai_systems = {}
        self.system_status = {}
        
    def install_missing_dependencies(self) -> bool:
        """Attempt to install missing dependencies"""
        logger.info("🔧 Checking and installing missing dependencies...")
        
        # List of critical packages that might be missing
        critical_packages = [
            "dlib",
            "face-recognition", 
            "insightface",
            "deepface",
            "mediapipe",
            "demucs",
            "parselmouth",
            "ultralytics",
            "yolov5",
            "scenedetect[opencv]",
            "pytesseract",
            "easyocr",
            "prophet",
            "whisper",
            "speechbrain",
            "timm",
            "kornia",
            "supervision",
            "nudenet"
        ]
        
        failed_installs = []
        
        for package in critical_packages:
            try:
                # Check if package is already installed
                __import__(package.replace("-", "_").split("[")[0])
                logger.info(f"✅ {package} already installed")
            except ImportError:
                logger.info(f"📦 Installing {package}...")
                try:
                    # Special handling for certain packages
                    if package == "dlib":
                        subprocess.check_call([sys.executable, "-m", "pip", "install", "cmake"])
                        subprocess.check_call([sys.executable, "-m", "pip", "install", "dlib"])
                    elif package == "parselmouth":
                        subprocess.check_call([sys.executable, "-m", "pip", "install", "praat-parselmouth"])
                    elif package == "whisper":
                        subprocess.check_call([sys.executable, "-m", "pip", "install", "openai-whisper"])
                    else:
                        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
                    logger.info(f"✅ Successfully installed {package}")
                except subprocess.CalledProcessError as e:
                    logger.error(f"❌ Failed to install {package}: {e}")
                    failed_installs.append(package)
                    
        if failed_installs:
            logger.warning(f"⚠️  Failed to install: {', '.join(failed_installs)}")
            self.results["recommendations"].append(
                f"Manually install failed packages: pip install {' '.join(failed_installs)}"
            )
            
        return len(failed_installs) == 0
    
    def download_required_models(self):
        """Download required ML models"""
        logger.info("📥 Downloading required ML models...")
        
        # Download spaCy models
        try:
            subprocess.check_call([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])
            logger.info("✅ Downloaded spaCy language model")
        except:
            logger.warning("⚠️  Failed to download spaCy model")
            
        # Download NLTK data
        try:
            import nltk
            nltk.download('punkt', quiet=True)
            nltk.download('vader_lexicon', quiet=True)
            nltk.download('stopwords', quiet=True)
            logger.info("✅ Downloaded NLTK data")
        except:
            logger.warning("⚠️  Failed to download NLTK data")
    
    def initialize_ai_orchestration(self):
        """Initialize the AI orchestration engine"""
        logger.info("🚀 Initializing AI Orchestration Engine...")
        
        try:
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            # Create orchestration engine with forced real implementations
            self.orchestration_engine = AIOrchestrationEngine()
            
            # Get system status
            system_health = self.orchestration_engine.get_system_health()
            
            logger.info(f"✅ AI Orchestration Engine initialized")
            logger.info(f"   Total systems: {system_health['total_systems']}")
            logger.info(f"   Available systems: {system_health['available_systems']}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize orchestration engine: {e}")
            return False
    
    def activate_individual_systems(self):
        """Attempt to activate each AI system individually"""
        logger.info("\n🤖 Activating Individual AI Systems...")
        
        # Import all system types
        try:
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AISystemType
        except ImportError as e:
            logger.error(f"Failed to import AISystemType: {e}")
            return
        
        # Map of system types to their implementation modules
        system_implementations = {
            AISystemType.INTAKE: "src.agents.ai_ml.intelligent_intake.IntelligentIntake",
            AISystemType.CLIP_SELECTION: "src.agents.ai_ml.clip_selector.ClipSelector",
            AISystemType.FACE_EMOTION: "src.agents.ai_ml.face_emotion_system.FaceEmotionSystem",
            AISystemType.VIRAL_INTELLIGENCE: "src.agents.ai_ml.viral_intelligence.viral_intelligence_engine.ViralIntelligenceEngine",
            AISystemType.PATTERN_RECOGNITION: "src.agents.ai_ml.patterns.synchronized_pattern_recognition.SynchronizedPatternRecognition",
            AISystemType.VISUAL_LEARNING: "src.agents.ai_ml.visual_learning.intelligent_visual_learning_system.IntelligentVisualLearningSystem",
            AISystemType.THUMBNAIL_INTELLIGENCE: "src.agents.ai_ml.thumbnail_intelligence.thumbnail_intelligence_engine.ThumbnailIntelligenceEngine",
            AISystemType.SCENE_DETECTION: "src.agents.ai_ml.scene_detection.scene_detection_engine.SceneDetectionEngine",
            AISystemType.OBJECT_DETECTION: "src.agents.ai_ml.scene_motion_intelligence.object_detection_engine.ObjectDetectionEngine",
            AISystemType.OCR_ENGINE: "src.agents.ai_ml.text_extraction.ocr_engine.OCREngine",
            AISystemType.LANGUAGE_DETECTOR: "src.agents.ai_ml.text_extraction.language_detector.LanguageDetector",
            AISystemType.TRANSCRIPTION_SERVICE: "src.agents.ai_ml.transcription_intelligence.transcription_service_api.TranscriptionServiceAPI",
            AISystemType.TREND_FORECASTING: "src.agents.ai_ml.trend_forecasting.trend_forecasting_engine.TrendForecastingEngine",
            AISystemType.REAL_TIME_TREND_DETECTOR: "src.agents.ai_ml.trend_forecasting.real_time_trend_detector.RealTimeTrendDetector",
            AISystemType.CROSS_PLATFORM_ANALYZER: "src.agents.ai_ml.trend_forecasting.cross_platform_analyzer.CrossPlatformAnalyzer",
            AISystemType.VMAF_INTEGRATION: "src.agents.ai_ml.video_quality_assessment.vmaf_integration_engine.VMAFIntegrationEngine",
            AISystemType.PERCEPTUAL_QUALITY: "src.agents.ai_ml.video_quality_assessment.perceptual_quality_engine.PerceptualQualityEngine",
            AISystemType.COMPRESSION_OPTIMIZATION: "src.agents.ai_ml.video_quality_assessment.compression_optimization_engine.CompressionOptimizationEngine",
            AISystemType.ARTIFACT_DETECTION: "src.agents.ai_ml.video_quality_assessment.artifact_detection_engine.ArtifactDetectionEngine",
            AISystemType.PSNR_ANALYSIS: "src.agents.ai_ml.video_quality_assessment.psnr_analysis_engine.PSNRAnalysisEngine",
            AISystemType.AUDIO_SOURCE_SEPARATION: "src.agents.ai_ml.audio_intelligence.source_separation_engine.SourceSeparationEngine",
            AISystemType.LOOP_DETECTION: "src.agents.ai_ml.audio_intelligence.loop_detection_engine.LoopDetectionEngine",
            AISystemType.MULTI_MODAL_UNDERSTANDING: "src.agents.ai_ml.multimodal.multi_modal_understanding_engine.MultiModalUnderstandingEngine",
            AISystemType.EDGE_DEPLOYMENT: "src.agents.ai_ml.deployment.edge_deployment_engine.EdgeDeploymentEngine",
            AISystemType.BRAND_CONSISTENCY: "src.agents.ai_ml.brand.brand_consistency_engine.BrandConsistencyEngine",
            AISystemType.COLOR_GRADING: "src.agents.ai_ml.visual_learning.color_success_analyzer.ColorSuccessAnalyzer",
            AISystemType.VISUAL_STYLE_MATCHER: "src.agents.ai_ml.visual_learning.style_matcher.StyleMatcher",
            AISystemType.QUALITY_OPTIMIZER: "src.agents.ai_ml.visual_learning.quality_optimizer.QualityOptimizer",
            AISystemType.AESTHETIC_SCORER: "src.agents.ai_ml.visual_learning.aesthetic_scorer.AestheticScorer",
            AISystemType.FILTER_EFFECTIVENESS: "src.agents.ai_ml.visual_learning.filter_effectiveness_analyzer.FilterEffectivenessAnalyzer",
            AISystemType.COMPOSITION_EFFECTIVENESS: "src.agents.ai_ml.visual_learning.composition_effectiveness_analyzer.CompositionEffectivenessAnalyzer",
            AISystemType.AUTO_VISUAL_ADJUSTER: "src.agents.ai_ml.visual_learning.auto_visual_adjuster.AutoVisualAdjuster",
            AISystemType.CAPTION_GENERATION: "src.agents.ai_ml.nlp.caption_generation_engine.CaptionGenerationEngine",
            AISystemType.HASHTAG_INTELLIGENCE: "src.agents.ai_ml.nlp.hashtag_intelligence_engine.HashtagIntelligenceEngine",
            AISystemType.SCRIPT_GENERATION: "src.agents.ai_ml.nlp.script_generation_engine.ScriptGenerationEngine",
            AISystemType.MARKET_TREND_ANALYZER: "src.agents.ai_ml.analytics.market_trend_analyzer.MarketTrendAnalyzer",
            AISystemType.CLIP_PERFORMANCE_ANALYTICS: "src.agents.ai_ml.analytics.clip_performance_analytics.ClipPerformanceAnalytics",
            AISystemType.ADVANCED_RECOMMENDATION: "src.agents.ai_ml.recommendation_engine.advanced_recommendation_engine.AdvancedRecommendationEngine",
            AISystemType.MULTI_ARMED_BANDIT: "src.agents.ai_ml.recommendation_engine.multi_armed_bandit_optimizer.MultiArmedBanditOptimizer"
        }
        
        # Process each system
        for system_type in AISystemType:
            if system_type == AISystemType.GUI_INTERFACE:
                continue  # Skip GUI interface
                
            system_name = system_type.value
            logger.info(f"\n🔄 Activating {system_name}...")
            
            try:
                # Check if system has real implementation in orchestration engine
                if hasattr(self.orchestration_engine, 'ai_systems') and system_type in self.orchestration_engine.ai_systems:
                    ai_system = self.orchestration_engine.ai_systems[system_type]
                    
                    # Check if it's a functional mock
                    if hasattr(ai_system, '__class__') and 'FunctionalAISystem' in str(ai_system.__class__):
                        logger.warning(f"⚠️  {system_name} is using functional mock")
                        self.results["mock_systems"].append(system_name)
                        
                        # Try to load real implementation
                        if system_type in system_implementations:
                            module_path, class_name = system_implementations[system_type].rsplit('.', 1)
                            try:
                                module = __import__(module_path, fromlist=[class_name])
                                system_class = getattr(module, class_name)
                                
                                # Initialize real system
                                real_system = system_class()
                                self.orchestration_engine.ai_systems[system_type] = real_system
                                
                                logger.info(f"✅ {system_name} activated with real implementation")
                                self.results["activated_systems"].append(system_name)
                                
                            except Exception as e:
                                logger.error(f"❌ Failed to activate {system_name}: {e}")
                                self.results["failed_systems"].append(system_name)
                                self.results["initialization_errors"][system_name] = str(e)
                    else:
                        logger.info(f"✅ {system_name} already has real implementation")
                        self.results["activated_systems"].append(system_name)
                else:
                    logger.warning(f"⚠️  {system_name} not found in orchestration engine")
                    self.results["failed_systems"].append(system_name)
                    
            except Exception as e:
                logger.error(f"❌ Error processing {system_name}: {e}")
                self.results["failed_systems"].append(system_name)
                self.results["initialization_errors"][system_name] = str(e)
    
    def test_activated_systems(self):
        """Test activated AI systems with sample data"""
        logger.info("\n🧪 Testing Activated AI Systems...")
        
        test_video_path = "/tmp/test_video.mp4"
        test_results = {}
        
        for system_type, ai_system in self.orchestration_engine.ai_systems.items():
            system_name = system_type.value
            
            try:
                # Skip GUI and mock systems
                if system_type == AISystemType.GUI_INTERFACE:
                    continue
                    
                if hasattr(ai_system, '__class__') and 'FunctionalAISystem' in str(ai_system.__class__):
                    test_results[system_name] = "MOCK"
                    continue
                
                # Test the system
                start_time = time.time()
                
                if hasattr(ai_system, 'process'):
                    # Try to process with minimal parameters
                    result = ai_system.process(test_video_path)
                    elapsed_time = time.time() - start_time
                    
                    test_results[system_name] = "PASS"
                    self.results["performance_metrics"][system_name] = {
                        "response_time": elapsed_time,
                        "status": "operational"
                    }
                    logger.info(f"✅ {system_name} test passed ({elapsed_time:.2f}s)")
                else:
                    test_results[system_name] = "NO_PROCESS_METHOD"
                    logger.warning(f"⚠️  {system_name} has no process method")
                    
            except Exception as e:
                test_results[system_name] = f"FAIL: {str(e)[:50]}"
                logger.error(f"❌ {system_name} test failed: {e}")
        
        self.results["test_results"] = test_results
    
    def generate_activation_report(self):
        """Generate comprehensive activation report"""
        logger.info("\n📊 Generating Activation Report...")
        
        # Calculate statistics
        total_systems = 52
        activated = len(self.results["activated_systems"])
        failed = len(self.results["failed_systems"])
        mocks = len(self.results["mock_systems"])
        
        # Generate recommendations
        if self.results["failed_systems"]:
            self.results["recommendations"].append(
                "Install missing dependencies for failed systems"
            )
            
        if self.results["mock_systems"]:
            self.results["recommendations"].append(
                "Review mock systems and ensure their dependencies are installed"
            )
        
        # Save report
        report_path = "ai_systems_activation_report.json"
        with open(report_path, "w") as f:
            json.dump(self.results, f, indent=2)
            
        # Print summary
        print("\n" + "=" * 60)
        print("🤖 AI SYSTEMS ACTIVATION SUMMARY")
        print("=" * 60)
        print(f"Total AI Systems: {total_systems}")
        print(f"Successfully Activated: {activated}")
        print(f"Failed Activation: {failed}")
        print(f"Using Functional Mocks: {mocks}")
        print(f"Success Rate: {(activated/total_systems)*100:.1f}%")
        
        if self.results["recommendations"]:
            print("\n💡 Recommendations:")
            for rec in self.results["recommendations"]:
                print(f"  • {rec}")
                
        print(f"\n📄 Detailed report saved to: {report_path}")
        print("=" * 60)
        
        return activated == total_systems
    
    def run_activation(self):
        """Run the complete activation process"""
        logger.info("🚀 Starting Auriel AI Systems Activation...")
        
        # Step 1: Install missing dependencies
        self.install_missing_dependencies()
        
        # Step 2: Download required models
        self.download_required_models()
        
        # Step 3: Initialize orchestration engine
        if not self.initialize_ai_orchestration():
            logger.error("Failed to initialize orchestration engine")
            return False
            
        # Step 4: Activate individual systems
        self.activate_individual_systems()
        
        # Step 5: Test activated systems
        self.test_activated_systems()
        
        # Step 6: Generate report
        success = self.generate_activation_report()
        
        if success:
            logger.info("🎉 All AI systems successfully activated!")
        else:
            logger.warning("⚠️  Some AI systems failed to activate. Check the report for details.")
            
        return success


def main():
    """Main execution function"""
    activator = AISystemsActivator()
    success = activator.run_activation()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()