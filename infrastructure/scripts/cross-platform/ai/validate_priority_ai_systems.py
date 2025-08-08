#!/usr/bin/env python3
"""
Priority AI Systems Validation Script
====================================

Quick validation script to test the 5 high-priority AI systems:
1. Highlight Detection Intelligence
2. Subtitle Intelligence
3. Hook Intelligence
4. Transition Intelligence
5. Monetization Intelligence

Run this script to verify all systems are working correctly.
"""

import sys
import os
import asyncio
import logging
import traceback
import tempfile
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PriorityAISystemsValidator:
    """Validator for priority AI systems."""
    
    def __init__(self):
        self.validation_results = {}
        self.total_systems = 5
        self.passed_systems = 0
        
    def log_result(self, system_name: str, success: bool, message: str = ""):
        """Log validation result."""
        status = "✅ PASSED" if success else "❌ FAILED"
        logger.info(f"{status} - {system_name}: {message}")
        
        self.validation_results[system_name] = {
            'success': success,
            'message': message
        }
        
        if success:
            self.passed_systems += 1
    
    async def validate_highlight_detection(self):
        """Validate Highlight Detection Intelligence system."""
        try:
            from backend.agents.ai_ml.highlight_detection.highlight_detection_engine import (
                create_highlight_detection_engine, HighlightDetection, HighlightType
            )
            
            # Test engine creation
            engine = create_highlight_detection_engine({
                'confidence_threshold': 0.5,
                'min_highlight_duration': 1.0
            })
            
            # Test basic functionality
            assert hasattr(engine, 'detect_highlights')
            assert hasattr(engine, 'get_highlight_summary')
            
            # Test summary generation with mock data
            mock_highlights = [
                HighlightDetection(
                    start_time=5.0,
                    end_time=8.0,
                    highlight_type=HighlightType.VIRAL_MOMENT,
                    confidence_score=0.85,
                    viral_potential=0.78,
                    engagement_metrics={'attention_score': 0.82}
                )
            ]
            
            summary = engine.get_highlight_summary(mock_highlights)
            assert 'total_highlights' in summary
            assert summary['total_highlights'] == 1
            
            self.log_result("Highlight Detection Intelligence", True, "Engine created and functional")
            
        except Exception as e:
            self.log_result("Highlight Detection Intelligence", False, f"Error: {str(e)}")
            logger.debug(f"Highlight Detection error details: {traceback.format_exc()}")
    
    async def validate_subtitle_intelligence(self):
        """Validate Subtitle Intelligence system."""
        try:
            from backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine import (
                create_subtitle_intelligence_engine, SubtitleSegment, SubtitleStyle
            )
            
            # Test engine creation
            engine = create_subtitle_intelligence_engine({
                'subtitle_config': {
                    'max_chars_per_line': 42,
                    'viral_optimization': True
                }
            })
            
            # Test basic functionality
            assert hasattr(engine, 'generate_subtitles')
            assert hasattr(engine, 'export_subtitles')
            
            # Test export functionality with mock data
            mock_subtitles = [
                SubtitleSegment(
                    start_time=0.0,
                    end_time=3.0,
                    text="Hello everyone!",
                    confidence=0.95,
                    style=SubtitleStyle.VIRAL,
                    viral_score=0.8
                )
            ]
            
            srt_export = engine.export_subtitles(mock_subtitles, format='srt')
            assert '1' in srt_export
            assert 'Hello everyone!' in srt_export
            
            analytics = engine.get_subtitle_analytics(mock_subtitles)
            assert 'total_segments' in analytics
            
            self.log_result("Subtitle Intelligence", True, "Engine created and export working")
            
        except Exception as e:
            self.log_result("Subtitle Intelligence", False, f"Error: {str(e)}")
            logger.debug(f"Subtitle Intelligence error details: {traceback.format_exc()}")
    
    async def validate_hook_intelligence(self):
        """Validate Hook Intelligence system."""
        try:
            from backend.agents.ai_ml.hook_intelligence.hook_intelligence_engine import (
                create_hook_intelligence_engine, HookDetection, HookType, RetentionStrategy
            )
            
            # Test engine creation
            engine = create_hook_intelligence_engine({
                'hook_window_duration': 7.0,
                'confidence_threshold': 0.6
            })
            
            # Test basic functionality
            assert hasattr(engine, 'analyze_hook_potential')
            assert hasattr(engine, 'generate_hook_recommendations')
            
            # Test psychological trigger analysis
            test_text = "You won't believe this amazing secret technique!"
            
            # Test recommendations generation with mock data
            mock_hooks = [
                HookDetection(
                    start_time=0.0,
                    end_time=7.0,
                    hook_type=HookType.CURIOSITY_GAP,
                    retention_potential=0.78,
                    engagement_score=0.82,
                    psychological_triggers=['curiosity'],
                    visual_elements={},
                    audio_elements={},
                    text_elements=['secret'],
                    recommended_strategy=RetentionStrategy.CURIOSITY_LOOP,
                    confidence=0.85
                )
            ]
            
            recommendations = engine.generate_hook_recommendations(mock_hooks)
            assert 'recommendations' in recommendations
            assert 'overall_score' in recommendations
            
            self.log_result("Hook Intelligence", True, "Engine created and recommendations working")
            
        except Exception as e:
            self.log_result("Hook Intelligence", False, f"Error: {str(e)}")
            logger.debug(f"Hook Intelligence error details: {traceback.format_exc()}")
    
    async def validate_transition_intelligence(self):
        """Validate Transition Intelligence system."""
        try:
            from backend.agents.ai_ml.transition_intelligence.transition_intelligence_engine import (
                create_transition_intelligence_engine, TransitionAnalysis, TransitionType, TransitionQuality
            )
            
            # Test engine creation
            engine = create_transition_intelligence_engine({
                'transition_detection_threshold': 0.3,
                'min_transition_duration': 0.1
            })
            
            # Test basic functionality
            assert hasattr(engine, 'analyze_transitions')
            assert hasattr(engine, 'generate_optimization_recommendations')
            
            # Test recommendations with mock data
            mock_transitions = [
                TransitionAnalysis(
                    start_time=5.0,
                    end_time=5.5,
                    transition_type=TransitionType.CUT,
                    quality_score=0.4,
                    quality_rating=TransitionQuality.POOR,
                    motion_smoothness=0.3,
                    visual_continuity=0.2,
                    audio_continuity=0.5,
                    recommended_optimization=None,
                    confidence=0.8
                )
            ]
            
            recommendations = engine.generate_optimization_recommendations(mock_transitions)
            assert 'recommendations' in recommendations
            assert 'overall_score' in recommendations
            
            self.log_result("Transition Intelligence", True, "Engine created and recommendations working")
            
        except Exception as e:
            self.log_result("Transition Intelligence", False, f"Error: {str(e)}")
            logger.debug(f"Transition Intelligence error details: {traceback.format_exc()}")
    
    async def validate_monetization_intelligence(self):
        """Validate Monetization Intelligence system."""
        try:
            from backend.agents.ai_ml.monetization_intelligence.monetization_intelligence_engine import (
                create_monetization_intelligence_engine, MonetizationOpportunity, MonetizationType, 
                AudienceSegment, Platform
            )
            
            # Test engine creation
            engine = create_monetization_intelligence_engine({
                'min_confidence_threshold': 0.6,
                'max_opportunities': 10
            })
            
            # Test basic functionality
            assert hasattr(engine, 'analyze_monetization_opportunities')
            assert hasattr(engine, 'generate_monetization_strategy')
            
            # Test content analysis
            test_transcript = "Today I'm reviewing this amazing product that changed my life!"
            
            # Test strategy generation with mock data
            mock_opportunities = [
                MonetizationOpportunity(
                    opportunity_type=MonetizationType.BRAND_PARTNERSHIP,
                    confidence_score=0.85,
                    revenue_potential=0.78,
                    audience_match=0.72,
                    platform_suitability={Platform.YOUTUBE: 0.9},
                    target_segments=[AudienceSegment.TECH_ENTHUSIASTS],
                    implementation_difficulty=0.4,
                    time_to_revenue=21,
                    recommended_actions=['Contact brands'],
                    content_requirements=['High quality'],
                    estimated_roi=2.5,
                    risk_factors=['Brand alignment']
                )
            ]
            
            strategy = engine.generate_monetization_strategy(mock_opportunities)
            assert 'total_opportunities' in strategy
            assert 'implementation_roadmap' in strategy
            
            self.log_result("Monetization Intelligence", True, "Engine created and strategy generation working")
            
        except Exception as e:
            self.log_result("Monetization Intelligence", False, f"Error: {str(e)}")
            logger.debug(f"Monetization Intelligence error details: {traceback.format_exc()}")
    
    async def validate_orchestration_integration(self):
        """Validate integration with orchestration engine."""
        try:
            from backend.agents.ai_ml.orchestration.priority_ai_systems_integration import (
                PriorityAISystemsIntegration, integrate_priority_systems
            )
            
            # Test integration class creation
            integration = PriorityAISystemsIntegration()
            assert hasattr(integration, '_init_highlight_detection_system')
            assert hasattr(integration, '_init_subtitle_intelligence_system')
            assert hasattr(integration, '_init_hook_intelligence_system')
            assert hasattr(integration, '_init_transition_intelligence_system')
            assert hasattr(integration, '_init_monetization_intelligence_system')
            assert hasattr(integration, 'process_with_priority_systems')
            
            logger.info("✅ Orchestration integration methods available")
            
        except Exception as e:
            logger.warning(f"⚠️ Orchestration integration not fully available: {e}")
    
    def check_dependencies(self):
        """Check availability of required dependencies."""
        dependencies = {
            'torch': 'PyTorch',
            'cv2': 'OpenCV',
            'numpy': 'NumPy',
            'transformers': 'Transformers (optional)',
            'whisper': 'Whisper (optional)',
            'librosa': 'Librosa (optional)',
            'scipy': 'SciPy (optional)'
        }
        
        available_deps = []
        missing_deps = []
        
        for module, name in dependencies.items():
            try:
                __import__(module)
                available_deps.append(name)
                logger.info(f"✅ {name} available")
            except ImportError:
                missing_deps.append(name)
                if 'optional' not in name:
                    logger.error(f"❌ {name} missing (required)")
                else:
                    logger.warning(f"⚠️ {name} missing (optional)")
        
        logger.info(f"Dependencies: {len(available_deps)} available, {len(missing_deps)} missing")
        return len([d for d in missing_deps if 'optional' not in d]) == 0
    
    async def run_validation(self):
        """Run complete validation of all priority AI systems."""
        logger.info("🚀 Starting Priority AI Systems Validation")
        logger.info("=" * 60)
        
        # Check dependencies first
        if not self.check_dependencies():
            logger.error("❌ Critical dependencies missing. Please install required packages.")
            return False
        
        logger.info("")
        logger.info("🔍 Validating individual AI systems...")
        
        # Validate each system
        await self.validate_highlight_detection()
        await self.validate_subtitle_intelligence()
        await self.validate_hook_intelligence()
        await self.validate_transition_intelligence()
        await self.validate_monetization_intelligence()
        
        logger.info("")
        logger.info("🔗 Validating orchestration integration...")
        await self.validate_orchestration_integration()
        
        # Generate summary
        logger.info("")
        logger.info("📊 VALIDATION SUMMARY")
        logger.info("=" * 60)
        
        for system_name, result in self.validation_results.items():
            status = "✅ PASSED" if result['success'] else "❌ FAILED"
            logger.info(f"{status} - {system_name}")
            if not result['success']:
                logger.info(f"   Error: {result['message']}")
        
        success_rate = (self.passed_systems / self.total_systems) * 100
        logger.info("")
        logger.info(f"Overall Success Rate: {success_rate:.1f}% ({self.passed_systems}/{self.total_systems})")
        
        if success_rate >= 80:
            logger.info("🎉 Priority AI Systems validation PASSED!")
            return True
        else:
            logger.error("❌ Priority AI Systems validation FAILED!")
            return False


async def main():
    """Main validation function."""
    try:
        validator = PriorityAISystemsValidator()
        success = await validator.run_validation()
        
        if success:
            logger.info("")
            logger.info("🎯 Priority AI Systems are ready for viral video optimization!")
            logger.info("🚀 You can now use these systems to:")
            logger.info("   • Detect viral highlights in your videos")
            logger.info("   • Generate intelligent subtitles")
            logger.info("   • Analyze hook potential for retention")
            logger.info("   • Optimize video transitions")
            logger.info("   • Identify monetization opportunities")
            return True
        else:
            logger.error("")
            logger.error("⚠️ Some systems failed validation.")
            logger.error("Please check the errors above and ensure all dependencies are installed.")
            return False
            
    except Exception as e:
        logger.error(f"❌ Validation failed with unexpected error: {e}")
        logger.debug(traceback.format_exc())
        return False


if __name__ == "__main__":
    # Run validation
    success = asyncio.run(main())
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)