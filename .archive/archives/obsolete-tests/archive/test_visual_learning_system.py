"""
Visual Learning System Test Suite
================================

Comprehensive test suite for the Visual Learning System including unit tests,
integration tests, and cross-platform testing to ensure reliability and 
performance across all supported platforms and environments.
"""

import unittest
import asyncio
import numpy as np
import cv2
import tempfile
import os
import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import torch

# Import Visual Learning System components
from backend.agents.ai_ml.visual_learning import IntelligentVisualLearningSystem
from backend.agents.ai_ml.visual_learning.visual_intelligence import (
    ColorSuccessAnalyzer, StyleTrendDetector, AestheticScorer,
    CompositionEffectivenessAnalyzer, MovementPatternLearner,
    TransitionEffectivenessAnalyzer, PlatformVisualOptimizer
)
from backend.agents.ai_ml.visual_learning.style_learning import (
    FilterEffectivenessAnalyzer, LUTOptimizer, PlatformStylePreferences
)
from backend.agents.ai_ml.visual_learning.adaptive_enhancement import (
    AutoVisualAdjuster, StyleMatcher, TrendAligner, QualityOptimizer
)
from backend.agents.ai_ml.visual_learning.performance_predictor import PerformancePredictor
from backend.agents.ai_ml.visual_learning.secure_visual_learning import SecureVisualLearning

# Import integration components
from backend.video_processing.integrations.visual_learning_integration import (
    VisualLearningVideoIntegration, process_video_with_visual_learning
)
from backend.video_processing.integrations.pipeline_orchestrator import (
    PipelineOrchestrator, ProcessingMode, ProcessingPriority
)

# Import GUI components
from backend.gui.visual_learning import (
    VisualLearningGUI, MobileVisualInterface, DesktopVisualInterface
)


class TestVideoHelper:
    """Helper class for creating test video data."""
    
    @staticmethod
    def create_test_frames(count=10, width=640, height=480):
        """Create test video frames."""
        frames = []
        for i in range(count):
            # Create frame with gradient pattern
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Add gradient pattern
            for y in range(height):
                for x in range(width):
                    frame[y, x] = [
                        int(255 * x / width),  # Red gradient
                        int(255 * y / height),  # Green gradient
                        int(255 * (x + y) / (width + height))  # Blue gradient
                    ]
            
            # Add some random noise for realism
            noise = np.random.randint(0, 50, (height, width, 3), dtype=np.uint8)
            frame = cv2.add(frame, noise)
            
            frames.append(frame)
        
        return frames
    
    @staticmethod
    def create_test_video_file(frames, filename="test_video.mp4"):
        """Create a test video file."""
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
        
        # Use OpenCV to write video
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(temp_file.name, fourcc, 30.0, (frames[0].shape[1], frames[0].shape[0]))
        
        for frame in frames:
            out.write(frame)
        
        out.release()
        return temp_file.name


class TestVisualIntelligenceCore(unittest.TestCase):
    """Test core Visual Intelligence components."""
    
    def setUp(self):
        """Set up test environment."""
        self.test_frames = TestVideoHelper.create_test_frames(5)
        
    def test_color_success_analyzer(self):
        """Test ColorSuccessAnalyzer functionality."""
        analyzer = ColorSuccessAnalyzer()
        
        # Test analysis
        result = analyzer.analyze_color_patterns(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('color_harmony_score', result)
        self.assertIn('dominant_colors', result)
        self.assertIn('color_distribution', result)
        self.assertTrue(0 <= result['color_harmony_score'] <= 1)
        
    def test_style_trend_detector(self):
        """Test StyleTrendDetector functionality."""
        detector = StyleTrendDetector()
        
        # Test trend detection
        result = detector.detect_style_trends(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('style_trends', result)
        self.assertIn('trend_scores', result)
        self.assertIn('style_categories', result)
        
    def test_aesthetic_scorer(self):
        """Test AestheticScorer functionality."""
        scorer = AestheticScorer()
        
        # Test aesthetic scoring
        result = scorer.score_aesthetic_quality(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('overall_aesthetic_score', result)
        self.assertIn('composition_score', result)
        self.assertIn('lighting_score', result)
        self.assertTrue(0 <= result['overall_aesthetic_score'] <= 1)
        
    def test_composition_effectiveness_analyzer(self):
        """Test CompositionEffectivenessAnalyzer functionality."""
        analyzer = CompositionEffectivenessAnalyzer()
        
        # Test composition analysis
        result = analyzer.analyze_composition_effectiveness(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('composition_score', result)
        self.assertIn('rule_of_thirds_score', result)
        self.assertIn('focal_point_strength', result)
        
    def test_movement_pattern_learner(self):
        """Test MovementPatternLearner functionality."""
        learner = MovementPatternLearner()
        
        # Test movement analysis
        result = learner.analyze_movement_patterns(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('movement_score', result)
        self.assertIn('motion_vectors', result)
        self.assertIn('stability_score', result)
        
    def test_transition_effectiveness_analyzer(self):
        """Test TransitionEffectivenessAnalyzer functionality."""
        analyzer = TransitionEffectivenessAnalyzer()
        
        # Test transition analysis
        result = analyzer.analyze_transition_effectiveness(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('transition_score', result)
        self.assertIn('smoothness_score', result)
        self.assertIn('impact_score', result)
        
    def test_platform_visual_optimizer(self):
        """Test PlatformVisualOptimizer functionality."""
        optimizer = PlatformVisualOptimizer()
        
        # Test platform optimization
        for platform in ['tiktok', 'instagram', 'youtube']:
            result = optimizer.optimize_for_platform(self.test_frames, platform)
            
            self.assertIsInstance(result, dict)
            self.assertIn('platform', result)
            self.assertIn('optimization_recommendations', result)
            self.assertEqual(result['platform'], platform)


class TestStyleLearningSystem(unittest.TestCase):
    """Test Style Learning System components."""
    
    def setUp(self):
        """Set up test environment."""
        self.test_frames = TestVideoHelper.create_test_frames(5)
        
    def test_filter_effectiveness_analyzer(self):
        """Test FilterEffectivenessAnalyzer functionality."""
        analyzer = FilterEffectivenessAnalyzer()
        
        # Test filter analysis
        result = analyzer.analyze_filter_effectiveness(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('filter_recommendations', result)
        self.assertIn('effectiveness_scores', result)
        
    def test_lut_optimizer(self):
        """Test LUTOptimizer functionality."""
        optimizer = LUTOptimizer()
        
        # Test LUT optimization
        result = optimizer.optimize_lut_application(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('lut_recommendations', result)
        self.assertIn('color_adjustments', result)
        
    def test_platform_style_preferences(self):
        """Test PlatformStylePreferences functionality."""
        preferences = PlatformStylePreferences()
        
        # Test platform preferences
        for platform in ['tiktok', 'instagram', 'youtube']:
            result = preferences.get_platform_style_preferences(platform)
            
            self.assertIsInstance(result, dict)
            self.assertIn('preferred_styles', result)
            self.assertIn('color_preferences', result)
            self.assertIn('filter_preferences', result)


class TestAdaptiveEnhancement(unittest.TestCase):
    """Test Adaptive Enhancement components."""
    
    def setUp(self):
        """Set up test environment."""
        self.test_frames = TestVideoHelper.create_test_frames(5)
        
    def test_auto_visual_adjuster(self):
        """Test AutoVisualAdjuster functionality."""
        adjuster = AutoVisualAdjuster()
        
        # Test automatic adjustments
        result = adjuster.auto_adjust_visual_parameters(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('adjustments', result)
        self.assertIn('confidence_scores', result)
        
    def test_style_matcher(self):
        """Test StyleMatcher functionality."""
        matcher = StyleMatcher()
        
        # Test style matching
        target_style = {'brightness': 0.5, 'contrast': 0.7, 'saturation': 0.6}
        result = matcher.match_style(self.test_frames, target_style)
        
        self.assertIsInstance(result, dict)
        self.assertIn('style_match_score', result)
        self.assertIn('adjustment_recommendations', result)
        
    def test_trend_aligner(self):
        """Test TrendAligner functionality."""
        aligner = TrendAligner()
        
        # Test trend alignment
        result = aligner.align_with_trends(self.test_frames, platform='tiktok')
        
        self.assertIsInstance(result, dict)
        self.assertIn('trend_alignment_score', result)
        self.assertIn('trend_recommendations', result)
        
    def test_quality_optimizer(self):
        """Test QualityOptimizer functionality."""
        optimizer = QualityOptimizer()
        
        # Test quality optimization
        result = optimizer.optimize_visual_quality(self.test_frames)
        
        self.assertIsInstance(result, dict)
        self.assertIn('quality_improvements', result)
        self.assertIn('optimization_scores', result)


class TestPerformancePredictor(unittest.TestCase):
    """Test Performance Predictor functionality."""
    
    def setUp(self):
        """Set up test environment."""
        self.test_frames = TestVideoHelper.create_test_frames(5)
        self.predictor = PerformancePredictor()
        
    def test_predict_performance(self):
        """Test performance prediction."""
        result = self.predictor.predict_performance(
            frames=self.test_frames,
            platform='tiktok',
            content_type='entertainment'
        )
        
        self.assertIsInstance(result, dict)
        self.assertIn('engagement_prediction', result)
        self.assertIn('platform_performance', result)
        self.assertIn('confidence_scores', result)
        
    def test_platform_specific_prediction(self):
        """Test platform-specific predictions."""
        platforms = ['tiktok', 'instagram', 'youtube']
        
        for platform in platforms:
            result = self.predictor.predict_performance(
                frames=self.test_frames,
                platform=platform
            )
            
            self.assertIsInstance(result, dict)
            self.assertIn('platform_performance', result)
            self.assertIn(platform, result.get('platform_performance', {}))


class TestSecureVisualLearning(unittest.TestCase):
    """Test Security layer for Visual Learning System."""
    
    def setUp(self):
        """Set up test environment."""
        self.security_layer = SecureVisualLearning()
        self.test_frames = TestVideoHelper.create_test_frames(3)
        
    def test_input_validation(self):
        """Test input validation."""
        # Test valid frames
        result = self.security_layer.validate_frames(self.test_frames)
        self.assertTrue(result['valid'])
        
        # Test invalid frames
        invalid_frames = [np.array([1, 2, 3])]  # Wrong shape
        result = self.security_layer.validate_frames(invalid_frames)
        self.assertFalse(result['valid'])
        
    def test_threat_detection(self):
        """Test threat detection."""
        # Test normal frames
        result = self.security_layer.detect_threats(self.test_frames)
        self.assertFalse(result['threats_detected'])
        
    def test_secure_processing(self):
        """Test secure processing wrapper."""
        # Mock processing function
        mock_processor = Mock(return_value={'result': 'success'})
        
        result = self.security_layer.secure_process(
            mock_processor,
            frames=self.test_frames,
            additional_param='test'
        )
        
        self.assertIsInstance(result, dict)
        mock_processor.assert_called_once()


class TestIntelligentVisualLearningSystem(unittest.TestCase):
    """Test main Visual Learning System orchestrator."""
    
    def setUp(self):
        """Set up test environment."""
        self.visual_system = IntelligentVisualLearningSystem()
        self.test_frames = TestVideoHelper.create_test_frames(5)
        
    @pytest.mark.asyncio
    async def test_analyze_and_optimize_video(self):
        """Test main video analysis and optimization."""
        result = await self.visual_system.analyze_and_optimize_video(
            frames=self.test_frames,
            platform='tiktok',
            content_type='entertainment'
        )
        
        self.assertIsInstance(result, dict)
        self.assertIn('analysis_summary', result)
        self.assertIn('optimization_recommendations', result)
        self.assertIn('performance_prediction', result)
        
    def test_platform_optimization(self):
        """Test platform-specific optimization."""
        platforms = ['tiktok', 'instagram', 'youtube', 'general']
        
        for platform in platforms:
            # Use synchronous version for testing
            result = asyncio.run(self.visual_system.analyze_and_optimize_video(
                frames=self.test_frames,
                platform=platform
            ))
            
            self.assertIsInstance(result, dict)
            self.assertIn('analysis_summary', result)
            
    def test_batch_processing(self):
        """Test batch processing capabilities."""
        batch_frames = [self.test_frames, self.test_frames]
        
        # Test batch analysis
        results = []
        for frames in batch_frames:
            result = asyncio.run(self.visual_system.analyze_and_optimize_video(
                frames=frames,
                platform='general'
            ))
            results.append(result)
        
        self.assertEqual(len(results), 2)
        for result in results:
            self.assertIsInstance(result, dict)


class TestVisualLearningIntegration(unittest.TestCase):
    """Test Visual Learning integration with video processing pipeline."""
    
    def setUp(self):
        """Set up test environment."""
        self.integration = VisualLearningVideoIntegration()
        self.test_video_path = None
        
        # Create test video file
        test_frames = TestVideoHelper.create_test_frames(10)
        self.test_video_path = TestVideoHelper.create_test_video_file(test_frames)
        
    def tearDown(self):
        """Clean up test environment."""
        if self.test_video_path and os.path.exists(self.test_video_path):
            os.unlink(self.test_video_path)
            
    @pytest.mark.asyncio
    async def test_process_video_with_visual_learning(self):
        """Test complete video processing with visual learning."""
        result = await self.integration.process_video_with_visual_learning(
            video_path=self.test_video_path,
            platform='tiktok',
            content_type='entertainment',
            optimization_level='standard',
            apply_optimizations=False  # Skip optimization for test
        )
        
        self.assertIsInstance(result, dict)
        self.assertTrue(result.get('success', False))
        self.assertIn('visual_analysis', result)
        self.assertIn('optimization_recommendations', result)
        self.assertIn('performance_insights', result)
        
    @pytest.mark.asyncio
    async def test_batch_video_processing(self):
        """Test batch video processing."""
        video_paths = [self.test_video_path]
        
        result = await self.integration.batch_process_videos(
            video_paths=video_paths,
            platform='instagram',
            optimization_level='light'
        )
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result['total_videos'], 1)
        self.assertIn('results', result)


class TestPipelineOrchestrator(unittest.TestCase):
    """Test Pipeline Orchestrator functionality."""
    
    def setUp(self):
        """Set up test environment."""
        self.orchestrator = PipelineOrchestrator(max_concurrent_jobs=2)
        self.test_video_path = None
        
        # Create test video file
        test_frames = TestVideoHelper.create_test_frames(5)
        self.test_video_path = TestVideoHelper.create_test_video_file(test_frames)
        
    def tearDown(self):
        """Clean up test environment."""
        if self.test_video_path and os.path.exists(self.test_video_path):
            os.unlink(self.test_video_path)
            
    @pytest.mark.asyncio
    async def test_submit_job(self):
        """Test job submission."""
        job_id = await self.orchestrator.submit_job(
            video_path=self.test_video_path,
            mode=ProcessingMode.ANALYSIS_ONLY,
            priority=ProcessingPriority.HIGH,
            platform='tiktok'
        )
        
        self.assertIsInstance(job_id, str)
        self.assertTrue(job_id.startswith('job_'))
        
        # Check job status
        status = await self.orchestrator.get_job_status(job_id)
        self.assertIsInstance(status, dict)
        self.assertIn('status', status)
        
    def test_pipeline_status(self):
        """Test pipeline status reporting."""
        status = self.orchestrator.get_pipeline_status()
        
        self.assertIsInstance(status, dict)
        self.assertIn('active_jobs', status)
        self.assertIn('queued_jobs', status)
        self.assertIn('performance_stats', status)
        
    @pytest.mark.asyncio
    async def test_health_check(self):
        """Test pipeline health check."""
        health = await self.orchestrator.health_check()
        
        self.assertIsInstance(health, dict)
        self.assertIn('overall_health', health)
        self.assertIn('components', health)


class TestVisualLearningGUI(unittest.TestCase):
    """Test Visual Learning GUI components."""
    
    @patch('tkinter.Tk')
    def test_visual_learning_gui_init(self, mock_tk):
        """Test VisualLearningGUI initialization."""
        # Mock the Tk instance
        mock_root = Mock()
        mock_tk.return_value = mock_root
        
        gui = VisualLearningGUI()
        
        self.assertIsNotNone(gui)
        self.assertIsNotNone(gui.visual_system)
        
    @patch('tkinter.Tk')
    def test_mobile_interface_init(self, mock_tk):
        """Test MobileVisualInterface initialization."""
        mock_root = Mock()
        mock_tk.return_value = mock_root
        
        interface = MobileVisualInterface()
        
        self.assertIsNotNone(interface)
        self.assertTrue(interface.touch_mode)
        self.assertTrue(interface.simplified_ui)
        
    @patch('tkinter.Tk')
    def test_desktop_interface_init(self, mock_tk):
        """Test DesktopVisualInterface initialization."""
        mock_root = Mock()
        mock_tk.return_value = mock_root
        
        interface = DesktopVisualInterface()
        
        self.assertIsNotNone(interface)
        self.assertTrue(interface.desktop_mode)
        self.assertTrue(interface.advanced_features)


class TestCrossPlatformCompatibility(unittest.TestCase):
    """Test cross-platform compatibility."""
    
    def test_path_handling(self):
        """Test cross-platform path handling."""
        # Test with different path formats
        test_paths = [
            "/unix/style/path/video.mp4",
            "C:\\Windows\\style\\path\\video.mp4",
            "relative/path/video.mp4"
        ]
        
        for path in test_paths:
            normalized = str(Path(path))
            self.assertIsInstance(normalized, str)
            
    def test_numpy_compatibility(self):
        """Test NumPy array compatibility across platforms."""
        frames = TestVideoHelper.create_test_frames(3)
        
        # Test array properties
        for frame in frames:
            self.assertEqual(len(frame.shape), 3)  # Height, Width, Channels
            self.assertEqual(frame.dtype, np.uint8)
            self.assertTrue(0 <= frame.min() <= 255)
            self.assertTrue(0 <= frame.max() <= 255)
            
    def test_torch_compatibility(self):
        """Test PyTorch compatibility across platforms."""
        if torch.cuda.is_available():
            # Test CUDA availability
            device = torch.device("cuda")
            tensor = torch.randn(3, 224, 224).to(device)
            self.assertEqual(tensor.device.type, "cuda")
        else:
            # Test CPU fallback
            device = torch.device("cpu")
            tensor = torch.randn(3, 224, 224).to(device)
            self.assertEqual(tensor.device.type, "cpu")


class TestPerformanceMetrics(unittest.TestCase):
    """Test performance and memory usage."""
    
    def test_memory_efficiency(self):
        """Test memory usage during processing."""
        import psutil
        import gc
        
        # Get initial memory usage
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process test frames
        test_frames = TestVideoHelper.create_test_frames(20)
        visual_system = IntelligentVisualLearningSystem()
        
        # Run analysis
        result = asyncio.run(visual_system.analyze_and_optimize_video(
            frames=test_frames,
            platform='tiktok'
        ))
        
        # Force garbage collection
        del test_frames
        del result
        gc.collect()
        
        # Get final memory usage
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 500MB for test)
        self.assertLess(memory_increase, 500)
        
    def test_processing_speed(self):
        """Test processing speed benchmarks."""
        import time
        
        test_frames = TestVideoHelper.create_test_frames(10)
        visual_system = IntelligentVisualLearningSystem()
        
        start_time = time.time()
        
        result = asyncio.run(visual_system.analyze_and_optimize_video(
            frames=test_frames,
            platform='tiktok'
        ))
        
        processing_time = time.time() - start_time
        
        # Processing should complete within reasonable time (30 seconds for test)
        self.assertLess(processing_time, 30)
        self.assertIsInstance(result, dict)


class TestErrorHandling(unittest.TestCase):
    """Test error handling and edge cases."""
    
    def test_empty_frames_handling(self):
        """Test handling of empty frame list."""
        visual_system = IntelligentVisualLearningSystem()
        
        result = asyncio.run(visual_system.analyze_and_optimize_video(
            frames=[],
            platform='tiktok'
        ))
        
        # Should handle gracefully
        self.assertIsInstance(result, dict)
        
    def test_invalid_platform_handling(self):
        """Test handling of invalid platform."""
        test_frames = TestVideoHelper.create_test_frames(3)
        visual_system = IntelligentVisualLearningSystem()
        
        result = asyncio.run(visual_system.analyze_and_optimize_video(
            frames=test_frames,
            platform='invalid_platform'
        ))
        
        # Should handle gracefully or default to general
        self.assertIsInstance(result, dict)
        
    def test_corrupted_frame_handling(self):
        """Test handling of corrupted frames."""
        # Create corrupted frame data
        corrupted_frames = [
            np.array([]),  # Empty array
            np.random.randint(0, 255, (100, 100), dtype=np.uint8),  # Wrong dimensions
            None  # None value
        ]
        
        security_layer = SecureVisualLearning()
        
        for frame in corrupted_frames:
            if frame is not None:
                result = security_layer.validate_frames([frame])
                # Should detect as invalid
                self.assertFalse(result.get('valid', True))


# Test Suite Configuration
class TestSuiteRunner:
    """Configure and run comprehensive test suite."""
    
    @staticmethod
    def run_unit_tests():
        """Run unit tests."""
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()
        
        # Add unit test classes
        unit_test_classes = [
            TestVisualIntelligenceCore,
            TestStyleLearningSystem,
            TestAdaptiveEnhancement,
            TestPerformancePredictor,
            TestSecureVisualLearning,
            TestIntelligentVisualLearningSystem
        ]
        
        for test_class in unit_test_classes:
            suite.addTests(loader.loadTestsFromTestCase(test_class))
            
        return suite
    
    @staticmethod
    def run_integration_tests():
        """Run integration tests."""
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()
        
        # Add integration test classes
        integration_test_classes = [
            TestVisualLearningIntegration,
            TestPipelineOrchestrator,
            TestVisualLearningGUI
        ]
        
        for test_class in integration_test_classes:
            suite.addTests(loader.loadTestsFromTestCase(test_class))
            
        return suite
    
    @staticmethod
    def run_cross_platform_tests():
        """Run cross-platform tests."""
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()
        
        # Add cross-platform test classes
        cross_platform_test_classes = [
            TestCrossPlatformCompatibility,
            TestPerformanceMetrics,
            TestErrorHandling
        ]
        
        for test_class in cross_platform_test_classes:
            suite.addTests(loader.loadTestsFromTestCase(test_class))
            
        return suite
    
    @staticmethod
    def run_all_tests():
        """Run complete test suite."""
        runner = unittest.TextTestRunner(verbosity=2)
        
        print("Running Unit Tests...")
        unit_suite = TestSuiteRunner.run_unit_tests()
        unit_result = runner.run(unit_suite)
        
        print("\nRunning Integration Tests...")
        integration_suite = TestSuiteRunner.run_integration_tests()
        integration_result = runner.run(integration_suite)
        
        print("\nRunning Cross-Platform Tests...")
        cross_platform_suite = TestSuiteRunner.run_cross_platform_tests()
        cross_platform_result = runner.run(cross_platform_suite)
        
        # Summary
        total_tests = (unit_result.testsRun + 
                      integration_result.testsRun + 
                      cross_platform_result.testsRun)
        
        total_failures = (len(unit_result.failures) + 
                         len(integration_result.failures) + 
                         len(cross_platform_result.failures))
        
        total_errors = (len(unit_result.errors) + 
                       len(integration_result.errors) + 
                       len(cross_platform_result.errors))
        
        print(f"\n{'='*60}")
        print(f"VISUAL LEARNING SYSTEM TEST RESULTS")
        print(f"{'='*60}")
        print(f"Total Tests Run: {total_tests}")
        print(f"Failures: {total_failures}")
        print(f"Errors: {total_errors}")
        print(f"Success Rate: {((total_tests - total_failures - total_errors) / total_tests * 100):.1f}%")
        
        return total_failures == 0 and total_errors == 0


if __name__ == "__main__":
    # Run comprehensive test suite
    success = TestSuiteRunner.run_all_tests()
    
    if success:
        print("\n✅ All Visual Learning System tests passed!")
        exit(0)
    else:
        print("\n❌ Some tests failed. Please review the output above.")
        exit(1)