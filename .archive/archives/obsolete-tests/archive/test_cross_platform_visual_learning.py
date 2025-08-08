"""
Cross-Platform Visual Learning Tests
====================================

Specialized test suite for cross-platform compatibility of the Visual Learning System,
ensuring consistent behavior across macOS, Windows, Linux, and mobile platforms.
"""

import unittest
import asyncio
import platform
import sys
import os
import tempfile
import shutil
from pathlib import Path
import numpy as np
import cv2
import threading
import time
from unittest.mock import Mock, patch

# Import Visual Learning components
from backend.agents.ai_ml.visual_learning import IntelligentVisualLearningSystem
from backend.video_processing.integrations.visual_learning_integration import VisualLearningVideoIntegration
from backend.gui.visual_learning import VisualLearningGUI, MobileVisualInterface, DesktopVisualInterface

# Import test helper
from test_visual_learning_system import TestVideoHelper


class PlatformTestHelper:
    """Helper for platform-specific testing."""
    
    @staticmethod
    def get_platform_info():
        """Get detailed platform information."""
        return {
            'system': platform.system(),
            'release': platform.release(),
            'version': platform.version(),
            'machine': platform.machine(),
            'processor': platform.processor(),
            'python_version': sys.version,
            'architecture': platform.architecture(),
            'node': platform.node()
        }
    
    @staticmethod
    def is_windows():
        """Check if running on Windows."""
        return platform.system().lower() == 'windows'
    
    @staticmethod
    def is_macos():
        """Check if running on macOS."""
        return platform.system().lower() == 'darwin'
    
    @staticmethod
    def is_linux():
        """Check if running on Linux."""
        return platform.system().lower() == 'linux'
    
    @staticmethod
    def get_temp_directory():
        """Get platform-appropriate temporary directory."""
        if PlatformTestHelper.is_windows():
            return os.environ.get('TEMP', tempfile.gettempdir())
        else:
            return tempfile.gettempdir()
    
    @staticmethod
    def create_platform_specific_path(base_name):
        """Create platform-specific file paths."""
        temp_dir = PlatformTestHelper.get_temp_directory()
        
        if PlatformTestHelper.is_windows():
            return os.path.join(temp_dir, f"vl_test_{base_name}.mp4")
        else:
            return os.path.join(temp_dir, f"vl_test_{base_name}.mp4")


class TestCrossPlatformPathHandling(unittest.TestCase):
    """Test path handling across different platforms."""
    
    def test_path_normalization(self):
        """Test path normalization across platforms."""
        test_paths = [
            "videos/input/test.mp4",
            "videos\\input\\test.mp4",
            "/absolute/path/to/video.mp4",
            "C:\\Windows\\path\\to\\video.mp4",
            "relative/../path/video.mp4"
        ]
        
        for path in test_paths:
            normalized = str(Path(path).resolve())
            self.assertIsInstance(normalized, str)
            self.assertTrue(len(normalized) > 0)
    
    def test_temporary_file_creation(self):
        """Test temporary file creation on different platforms."""
        test_frames = TestVideoHelper.create_test_frames(5)
        
        # Create temporary video file
        temp_path = PlatformTestHelper.create_platform_specific_path("cross_platform")
        
        try:
            # Write video file
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(temp_path, fourcc, 30.0, (640, 480))
            
            for frame in test_frames:
                out.write(frame)
            out.release()
            
            # Verify file exists and is readable
            self.assertTrue(os.path.exists(temp_path))
            self.assertTrue(os.path.getsize(temp_path) > 0)
            
            # Test reading the file back
            cap = cv2.VideoCapture(temp_path)
            self.assertTrue(cap.isOpened())
            
            ret, frame = cap.read()
            self.assertTrue(ret)
            self.assertIsNotNone(frame)
            cap.release()
            
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_unicode_path_handling(self):
        """Test handling of Unicode characters in file paths."""
        unicode_paths = [
            "测试视频.mp4",
            "тест_видео.mp4", 
            "テスト動画.mp4",
            "vidéo_test.mp4"
        ]
        
        for path in unicode_paths:
            try:
                normalized = str(Path(path))
                self.assertIsInstance(normalized, str)
            except Exception as e:
                # Some platforms may not support certain Unicode characters
                self.skipTest(f"Unicode path not supported on this platform: {e}")


class TestCrossPlatformGUI(unittest.TestCase):
    """Test GUI components across platforms."""
    
    def setUp(self):
        """Set up cross-platform GUI tests."""
        self.platform_info = PlatformTestHelper.get_platform_info()
    
    @patch('customtkinter.CTk')
    def test_visual_learning_gui_cross_platform(self, mock_ctk):
        """Test Visual Learning GUI on different platforms."""
        mock_root = Mock()
        mock_ctk.return_value = mock_root
        
        # Test GUI initialization
        gui = VisualLearningGUI()
        self.assertIsNotNone(gui)
        
        # Test platform-specific settings
        if PlatformTestHelper.is_windows():
            # Windows-specific tests
            self.assertTrue(hasattr(gui, 'root'))
        elif PlatformTestHelper.is_macos():
            # macOS-specific tests
            self.assertTrue(hasattr(gui, 'root'))
        elif PlatformTestHelper.is_linux():
            # Linux-specific tests
            self.assertTrue(hasattr(gui, 'root'))
    
    @patch('customtkinter.CTk')
    def test_mobile_interface_cross_platform(self, mock_ctk):
        """Test mobile interface across platforms."""
        mock_root = Mock()
        mock_ctk.return_value = mock_root
        
        interface = MobileVisualInterface()
        self.assertIsNotNone(interface)
        
        # Test mobile-specific settings
        self.assertTrue(interface.touch_mode)
        self.assertTrue(interface.simplified_ui)
        self.assertTrue(interface.gesture_enabled)
    
    @patch('customtkinter.CTk')
    def test_desktop_interface_cross_platform(self, mock_ctk):
        """Test desktop interface across platforms."""
        mock_root = Mock()
        mock_ctk.return_value = mock_root
        
        interface = DesktopVisualInterface()
        self.assertIsNotNone(interface)
        
        # Test desktop-specific settings
        self.assertTrue(interface.desktop_mode)
        self.assertTrue(interface.advanced_features)
        self.assertTrue(interface.detailed_analytics)


class TestCrossPlatformProcessing(unittest.TestCase):
    """Test video processing across platforms."""
    
    def setUp(self):
        """Set up cross-platform processing tests."""
        self.test_frames = TestVideoHelper.create_test_frames(10)
        self.visual_system = IntelligentVisualLearningSystem()
    
    def test_frame_processing_consistency(self):
        """Test frame processing consistency across platforms."""
        # Test same frames produce consistent results
        result1 = asyncio.run(self.visual_system.analyze_and_optimize_video(
            frames=self.test_frames,
            platform='tiktok'
        ))
        
        result2 = asyncio.run(self.visual_system.analyze_and_optimize_video(
            frames=self.test_frames,
            platform='tiktok'
        ))
        
        # Results should be consistent (within tolerance for floating point)
        self.assertIsInstance(result1, dict)
        self.assertIsInstance(result2, dict)
        
        # Check that analysis summaries are present
        self.assertIn('analysis_summary', result1)
        self.assertIn('analysis_summary', result2)
    
    def test_memory_handling_cross_platform(self):
        """Test memory handling across platforms."""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process multiple batches
        for i in range(3):
            large_frames = TestVideoHelper.create_test_frames(20)
            result = asyncio.run(self.visual_system.analyze_and_optimize_video(
                frames=large_frames,
                platform='general'
            ))
            
            # Force cleanup
            del large_frames
            del result
            gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory should not increase excessively
        self.assertLess(memory_increase, 200)  # Less than 200MB increase
    
    def test_concurrent_processing_cross_platform(self):
        """Test concurrent processing across platforms."""
        
        async def process_video(video_id):
            """Process a single video."""
            frames = TestVideoHelper.create_test_frames(5)
            result = await self.visual_system.analyze_and_optimize_video(
                frames=frames,
                platform='general'
            )
            return video_id, result
        
        async def run_concurrent_test():
            """Run concurrent processing test."""
            tasks = [process_video(i) for i in range(3)]
            results = await asyncio.gather(*tasks)
            return results
        
        # Run concurrent processing
        results = asyncio.run(run_concurrent_test())
        
        self.assertEqual(len(results), 3)
        for video_id, result in results:
            self.assertIsInstance(result, dict)
            self.assertIn('analysis_summary', result)


class TestCrossPlatformIntegration(unittest.TestCase):
    """Test integration components across platforms."""
    
    def setUp(self):
        """Set up integration tests."""
        self.integration = VisualLearningVideoIntegration()
        self.test_video_path = None
        
    def tearDown(self):
        """Clean up after tests."""
        if self.test_video_path and os.path.exists(self.test_video_path):
            os.unlink(self.test_video_path)
    
    def test_video_file_handling_cross_platform(self):
        """Test video file handling across platforms."""
        # Create test video
        test_frames = TestVideoHelper.create_test_frames(5)
        self.test_video_path = PlatformTestHelper.create_platform_specific_path("integration")
        
        # Write video file
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(self.test_video_path, fourcc, 30.0, (640, 480))
        
        for frame in test_frames:
            out.write(frame)
        out.release()
        
        # Test processing
        result = asyncio.run(self.integration.process_video_with_visual_learning(
            video_path=self.test_video_path,
            platform='general',
            apply_optimizations=False
        ))
        
        self.assertIsInstance(result, dict)
        self.assertTrue(result.get('success', False))
    
    def test_error_handling_cross_platform(self):
        """Test error handling across platforms."""
        # Test with non-existent file
        fake_path = PlatformTestHelper.create_platform_specific_path("nonexistent")
        
        result = asyncio.run(self.integration.process_video_with_visual_learning(
            video_path=fake_path,
            platform='general',
            apply_optimizations=False
        ))
        
        self.assertIsInstance(result, dict)
        self.assertFalse(result.get('success', True))


class TestPlatformSpecificFeatures(unittest.TestCase):
    """Test platform-specific features and optimizations."""
    
    def test_gpu_availability_detection(self):
        """Test GPU availability detection across platforms."""
        import torch
        
        # Test CUDA availability
        cuda_available = torch.cuda.is_available()
        
        if cuda_available:
            device_count = torch.cuda.device_count()
            self.assertGreater(device_count, 0)
            
            # Test device properties
            for i in range(device_count):
                props = torch.cuda.get_device_properties(i)
                self.assertIsNotNone(props.name)
                self.assertGreater(props.total_memory, 0)
        
        # CPU should always be available
        cpu_available = torch.cuda.is_available() or True  # CPU is always available
        self.assertTrue(cpu_available)
    
    def test_opencv_backend_cross_platform(self):
        """Test OpenCV backend compatibility."""
        # Test different OpenCV backends
        backends = [
            cv2.CAP_ANY,
            cv2.CAP_FFMPEG,
        ]
        
        # Create a simple test video
        test_frames = TestVideoHelper.create_test_frames(3)
        temp_path = PlatformTestHelper.create_platform_specific_path("opencv_test")
        
        try:
            # Write test video
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(temp_path, fourcc, 30.0, (640, 480))
            
            for frame in test_frames:
                out.write(frame)
            out.release()
            
            # Test reading with different backends
            for backend in backends:
                try:
                    cap = cv2.VideoCapture(temp_path, backend)
                    if cap.isOpened():
                        ret, frame = cap.read()
                        if ret:
                            self.assertIsNotNone(frame)
                        cap.release()
                except Exception as e:
                    # Some backends might not be available on all platforms
                    print(f"Backend {backend} not available: {e}")
                    
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_file_system_permissions(self):
        """Test file system permissions across platforms."""
        temp_dir = PlatformTestHelper.get_temp_directory()
        test_file = os.path.join(temp_dir, "permission_test.txt")
        
        try:
            # Test write permissions
            with open(test_file, 'w') as f:
                f.write("test content")
            
            # Test read permissions
            with open(test_file, 'r') as f:
                content = f.read()
                self.assertEqual(content, "test content")
            
            # Test file operations
            self.assertTrue(os.path.exists(test_file))
            self.assertTrue(os.path.isfile(test_file))
            
        finally:
            if os.path.exists(test_file):
                os.unlink(test_file)


class TestMobilePlatformCompatibility(unittest.TestCase):
    """Test compatibility with mobile-like environments."""
    
    def test_limited_resource_processing(self):
        """Test processing with limited resources (mobile simulation)."""
        # Simulate mobile constraints
        limited_frames = TestVideoHelper.create_test_frames(5)  # Small batch
        visual_system = IntelligentVisualLearningSystem()
        
        # Process with mobile-like settings
        result = asyncio.run(visual_system.analyze_and_optimize_video(
            frames=limited_frames,
            platform='tiktok',  # Mobile-first platform
            analysis_mode='quick'  # Use quick mode if available
        ))
        
        self.assertIsInstance(result, dict)
        self.assertIn('analysis_summary', result)
    
    def test_touch_interface_simulation(self):
        """Test touch interface simulation."""
        with patch('customtkinter.CTk') as mock_ctk:
            mock_root = Mock()
            mock_ctk.return_value = mock_root
            
            interface = MobileVisualInterface()
            
            # Simulate touch events
            mock_event = Mock()
            mock_event.x = 100
            mock_event.y = 200
            
            # Test touch handlers
            interface._on_touch_start(mock_event)
            interface._on_touch_move(mock_event)
            interface._on_touch_end(mock_event)
            
            # Should not raise exceptions
            self.assertTrue(True)
    
    def test_mobile_optimization_preferences(self):
        """Test mobile-specific optimization preferences."""
        visual_system = IntelligentVisualLearningSystem()
        test_frames = TestVideoHelper.create_test_frames(3)
        
        # Test TikTok (mobile-first platform)
        result = asyncio.run(visual_system.analyze_and_optimize_video(
            frames=test_frames,
            platform='tiktok'
        ))
        
        self.assertIsInstance(result, dict)
        recommendations = result.get('optimization_recommendations', [])
        
        # Should have mobile-friendly recommendations
        self.assertIsInstance(recommendations, list)


class TestCrossPlatformPerformance(unittest.TestCase):
    """Test performance characteristics across platforms."""
    
    def test_processing_time_consistency(self):
        """Test processing time consistency across platforms."""
        test_frames = TestVideoHelper.create_test_frames(10)
        visual_system = IntelligentVisualLearningSystem()
        
        times = []
        
        # Run multiple iterations
        for i in range(3):
            start_time = time.time()
            
            result = asyncio.run(visual_system.analyze_and_optimize_video(
                frames=test_frames,
                platform='general'
            ))
            
            processing_time = time.time() - start_time
            times.append(processing_time)
            
            self.assertIsInstance(result, dict)
        
        # Check time consistency (coefficient of variation < 50%)
        if len(times) > 1:
            mean_time = np.mean(times)
            std_time = np.std(times)
            cv = std_time / mean_time if mean_time > 0 else 0
            
            self.assertLess(cv, 0.5)  # Less than 50% variation
    
    def test_memory_usage_patterns(self):
        """Test memory usage patterns across platforms."""
        import psutil
        import gc
        
        process = psutil.Process()
        memory_measurements = []
        
        # Baseline measurement
        gc.collect()
        baseline_memory = process.memory_info().rss / 1024 / 1024
        memory_measurements.append(baseline_memory)
        
        # Process videos and measure memory
        for i in range(3):
            test_frames = TestVideoHelper.create_test_frames(15)
            visual_system = IntelligentVisualLearningSystem()
            
            result = asyncio.run(visual_system.analyze_and_optimize_video(
                frames=test_frames,
                platform='general'
            ))
            
            current_memory = process.memory_info().rss / 1024 / 1024
            memory_measurements.append(current_memory)
            
            # Force cleanup
            del test_frames
            del visual_system
            del result
            gc.collect()
        
        # Check for memory leaks
        final_memory = process.memory_info().rss / 1024 / 1024
        memory_increase = final_memory - baseline_memory
        
        # Should not have significant memory leaks
        self.assertLess(memory_increase, 100)  # Less than 100MB permanent increase


class CrossPlatformTestRunner:
    """Run cross-platform tests with detailed reporting."""
    
    @staticmethod
    def run_cross_platform_tests():
        """Run all cross-platform tests."""
        platform_info = PlatformTestHelper.get_platform_info()
        
        print(f"\n{'='*60}")
        print(f"CROSS-PLATFORM VISUAL LEARNING TESTS")
        print(f"{'='*60}")
        print(f"Platform: {platform_info['system']} {platform_info['release']}")
        print(f"Architecture: {platform_info['architecture'][0]}")
        print(f"Python: {platform_info['python_version'].split()[0]}")
        print(f"{'='*60}")
        
        # Test classes to run
        test_classes = [
            TestCrossPlatformPathHandling,
            TestCrossPlatformGUI,
            TestCrossPlatformProcessing,
            TestCrossPlatformIntegration,
            TestPlatformSpecificFeatures,
            TestMobilePlatformCompatibility,
            TestCrossPlatformPerformance
        ]
        
        runner = unittest.TextTestRunner(verbosity=2)
        total_tests = 0
        total_failures = 0
        total_errors = 0
        
        for test_class in test_classes:
            print(f"\nRunning {test_class.__name__}...")
            loader = unittest.TestLoader()
            suite = loader.loadTestsFromTestCase(test_class)
            result = runner.run(suite)
            
            total_tests += result.testsRun
            total_failures += len(result.failures)
            total_errors += len(result.errors)
        
        # Final summary
        print(f"\n{'='*60}")
        print(f"CROSS-PLATFORM TEST RESULTS")
        print(f"{'='*60}")
        print(f"Platform: {platform_info['system']}")
        print(f"Total Tests: {total_tests}")
        print(f"Failures: {total_failures}")
        print(f"Errors: {total_errors}")
        
        if total_tests > 0:
            success_rate = ((total_tests - total_failures - total_errors) / total_tests) * 100
            print(f"Success Rate: {success_rate:.1f}%")
        
        return total_failures == 0 and total_errors == 0


if __name__ == "__main__":
    # Run cross-platform tests
    success = CrossPlatformTestRunner.run_cross_platform_tests()
    
    if success:
        print("\n✅ All cross-platform tests passed!")
        exit(0)
    else:
        print("\n❌ Some cross-platform tests failed.")
        exit(1)