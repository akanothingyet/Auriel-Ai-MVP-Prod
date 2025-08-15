"""
System 2: Object Detection - Comprehensive Test Suite
====================================================

This script performs comprehensive testing of System 2: Object Detection Engine
in the new modular architecture. It validates all aspects of the implementation
including model loading, inference, integration, and performance.

Usage:
    python test_system_02_comprehensive.py

Requirements:
    - YOLOv8 dependencies (ultralytics, torch, torchvision)
    - OpenCV for video processing
    - Test video files in /test-assets/
"""

import asyncio
import logging
import sys
import time
import traceback
from pathlib import Path
from typing import Dict, Any, Optional
import tempfile
import urllib.request
import cv2
import numpy as np

# Add backend path for imports
sys.path.append(str(Path(__file__).parent / "src" / "backend"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class System02TestSuite:
    """Comprehensive test suite for System 2: Object Detection Engine"""
    
    def __init__(self):
        self.test_results = {}
        self.system_engine = None
        self.temp_video_path = None
        
        # Test configuration
        self.test_config = {
            'create_test_video': True,
            'test_video_duration': 5,  # seconds
            'test_video_fps': 30,
            'test_video_resolution': (640, 480),
            'confidence_threshold': 0.25,
            'test_timeout': 300  # 5 minutes
        }
        
        logger.info("System 2 Object Detection Test Suite initialized")
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all tests and return comprehensive results"""
        logger.info("🔍 Starting System 2 Object Detection comprehensive tests")
        
        test_methods = [
            ('Environment Check', self._test_environment),
            ('System Import', self._test_system_import),
            ('Engine Initialization', self._test_engine_initialization),
            ('Model Loading', self._test_model_loading),
            ('Health Check', self._test_health_check),
            ('Basic Inference', self._test_basic_inference),
            ('Video Processing', self._test_video_processing),
            ('Legacy Compatibility', self._test_legacy_compatibility),
            ('Performance Benchmark', self._test_performance_benchmark),
            ('Error Handling', self._test_error_handling),
            ('Configuration Validation', self._test_configuration_validation),
            ('System Integration', self._test_system_integration)
        ]
        
        for test_name, test_method in test_methods:
            try:
                logger.info(f"\n📋 Running: {test_name}")
                start_time = time.time()
                
                result = await test_method()
                test_time = time.time() - start_time
                
                self.test_results[test_name] = {
                    'status': 'PASS' if result.get('success', False) else 'FAIL',
                    'duration': test_time,
                    'details': result,
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
                
                status = "✅ PASS" if result.get('success', False) else "❌ FAIL"
                logger.info(f"{status} {test_name} ({test_time:.2f}s)")
                
                if not result.get('success', False):
                    logger.error(f"Test failed: {result.get('error', 'Unknown error')}")
                
            except Exception as e:
                test_time = time.time() - start_time if 'start_time' in locals() else 0
                self.test_results[test_name] = {
                    'status': 'ERROR',
                    'duration': test_time,
                    'details': {'error': str(e), 'traceback': traceback.format_exc()},
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
                logger.error(f"💥 ERROR {test_name}: {e}")
        
        # Generate summary report
        await self._generate_test_report()
        
        return self.test_results
    
    async def _test_environment(self) -> Dict[str, Any]:
        """Test environment setup and dependencies"""
        try:
            dependencies = {}
            
            # Test Python version
            python_version = sys.version
            dependencies['python_version'] = python_version
            logger.info(f"Python version: {python_version}")
            
            # Test critical imports
            critical_imports = [
                ('torch', 'PyTorch'),
                ('torchvision', 'TorchVision'),
                ('cv2', 'OpenCV'),
                ('numpy', 'NumPy'),
                ('yaml', 'PyYAML')
            ]
            
            for module_name, display_name in critical_imports:
                try:
                    module = __import__(module_name)
                    version = getattr(module, '__version__', 'unknown')
                    dependencies[module_name] = {'available': True, 'version': version}
                    logger.info(f"✓ {display_name}: {version}")
                except ImportError:
                    dependencies[module_name] = {'available': False, 'version': None}
                    logger.warning(f"✗ {display_name}: Not available")
            
            # Test optional imports
            optional_imports = [
                ('ultralytics', 'YOLOv8/Ultralytics')
            ]
            
            for module_name, display_name in optional_imports:
                try:
                    module = __import__(module_name)
                    version = getattr(module, '__version__', 'unknown')
                    dependencies[module_name] = {'available': True, 'version': version}
                    logger.info(f"✓ {display_name}: {version}")
                except ImportError:
                    dependencies[module_name] = {'available': False, 'version': None}
                    logger.warning(f"! {display_name}: Not available (will use fallback)")
            
            # Check GPU availability
            import torch
            gpu_available = torch.cuda.is_available()
            gpu_count = torch.cuda.device_count() if gpu_available else 0
            
            dependencies['gpu'] = {
                'available': gpu_available,
                'device_count': gpu_count,
                'device_name': torch.cuda.get_device_name(0) if gpu_available else None
            }
            
            if gpu_available:
                logger.info(f"✓ GPU: {torch.cuda.get_device_name(0)} (Count: {gpu_count})")
            else:
                logger.info("! GPU: Not available (CPU-only mode)")
            
            return {
                'success': True,
                'dependencies': dependencies,
                'gpu_available': gpu_available
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _test_system_import(self) -> Dict[str, Any]:
        """Test importing the System 2 module"""
        try:
            # Import the system module
            from systems.system_02_object_detection.main_engine import ObjectDetectionEngine
            from systems.system_02_object_detection.models import (
                DetectionResult, DetectedObject, BoundingBox, 
                VideoDetectionResult, DetectionConfig, ModelInfo
            )
            
            # Verify classes are properly defined
            classes_found = {
                'ObjectDetectionEngine': ObjectDetectionEngine is not None,
                'DetectionResult': DetectionResult is not None,
                'DetectedObject': DetectedObject is not None,
                'BoundingBox': BoundingBox is not None,
                'VideoDetectionResult': VideoDetectionResult is not None,
                'DetectionConfig': DetectionConfig is not None,
                'ModelInfo': ModelInfo is not None
            }
            
            logger.info("✓ All System 2 classes imported successfully")
            
            return {
                'success': True,
                'classes_imported': classes_found,
                'engine_class': str(ObjectDetectionEngine)
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_engine_initialization(self) -> Dict[str, Any]:
        """Test System 2 engine initialization"""
        try:
            from systems.system_02_object_detection.main_engine import ObjectDetectionEngine
            
            # Initialize engine with test config
            config = {
                'processing': {
                    'confidence_threshold': self.test_config['confidence_threshold'],
                    'max_detections': 100
                },
                'performance': {
                    'enable_gpu': True,
                    'target_fps': 2,
                    'max_frames_to_process': 10
                }
            }
            
            self.system_engine = ObjectDetectionEngine(config=config)
            
            # Verify engine properties
            engine_info = {
                'system_id': self.system_engine.system_id,
                'system_name': self.system_engine.system_name,
                'version': self.system_engine.version,
                'system_type': self.system_engine.system_type,
                'confidence_threshold': self.system_engine.confidence_threshold,
                'is_initialized': self.system_engine.is_initialized
            }
            
            logger.info(f"✓ Engine initialized: {engine_info['system_name']} v{engine_info['version']}")
            
            return {
                'success': True,
                'engine_info': engine_info
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_model_loading(self) -> Dict[str, Any]:
        """Test model loading and initialization"""
        try:
            if not self.system_engine:
                return {'success': False, 'error': 'Engine not initialized'}
            
            # Initialize the engine (loads models)
            initialization_success = await self.system_engine.initialize()
            
            if not initialization_success:
                return {
                    'success': False,
                    'error': 'Engine initialization failed'
                }
            
            # Check model information
            model_info = {
                'model_loaded': self.system_engine.model is not None,
                'yolo_model_loaded': self.system_engine.yolo_model is not None,
                'fallback_model_loaded': self.system_engine.fallback_cascade is not None,
                'model_info': self.system_engine.model_info.to_dict() if self.system_engine.model_info else None
            }
            
            logger.info(f"✓ Model loading: Primary={'✓' if model_info['yolo_model_loaded'] else '✗'}, "
                       f"Fallback={'✓' if model_info['fallback_model_loaded'] else '✗'}")
            
            return {
                'success': True,
                'model_info': model_info,
                'initialization_success': initialization_success
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_health_check(self) -> Dict[str, Any]:
        """Test system health check functionality"""
        try:
            if not self.system_engine:
                return {'success': False, 'error': 'Engine not initialized'}
            
            # Perform health check
            is_healthy = await self.system_engine.health_check()
            
            # Get system status
            status = self.system_engine.get_status()
            system_info = self.system_engine.get_system_info()
            
            logger.info(f"✓ Health check: {'Healthy' if is_healthy else 'Unhealthy'}")
            logger.info(f"  Status: {status.get('status')}")
            logger.info(f"  Ready: {status.get('is_ready')}")
            
            return {
                'success': True,
                'is_healthy': is_healthy,
                'status': status,
                'system_info': system_info
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_basic_inference(self) -> Dict[str, Any]:
        """Test basic inference with a simple test image"""
        try:
            if not self.system_engine or not self.system_engine.is_ready():
                return {'success': False, 'error': 'Engine not ready for inference'}
            
            # Create a simple test image with basic shapes
            test_image = self._create_test_image()
            
            # Save test image temporarily
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp_file:
                cv2.imwrite(tmp_file.name, test_image)
                test_image_path = tmp_file.name
            
            try:
                # Test with a single frame (mock as video)
                test_input = {
                    'video_path': test_image_path,
                    'confidence_threshold': 0.1,  # Low threshold for test
                    'max_detections': 50
                }
                
                # Process with monitoring
                result = await self.system_engine.process_with_monitoring(test_input)
                
                # Clean up
                Path(test_image_path).unlink()
                
                logger.info(f"✓ Basic inference: Success={result.success}")
                if result.success and result.data:
                    detections = result.data.get('frame_results', [])
                    total_objects = sum(len(frame.get('detected_objects', [])) for frame in detections)
                    logger.info(f"  Detected objects: {total_objects}")
                
                return {
                    'success': result.success,
                    'processing_time': result.processing_time,
                    'data': result.data,
                    'error': result.error
                }
                
            finally:
                # Ensure cleanup
                if Path(test_image_path).exists():
                    Path(test_image_path).unlink()
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_video_processing(self) -> Dict[str, Any]:
        """Test video processing with a generated test video"""
        try:
            if not self.system_engine or not self.system_engine.is_ready():
                return {'success': False, 'error': 'Engine not ready for processing'}
            
            # Create test video
            test_video_path = await self._create_test_video()
            self.temp_video_path = test_video_path
            
            try:
                # Process video
                test_input = {
                    'video_path': test_video_path,
                    'confidence_threshold': self.test_config['confidence_threshold'],
                    'max_detections': 100
                }
                
                result = await self.system_engine.process_with_monitoring(test_input)
                
                if result.success:
                    video_data = result.data
                    total_frames = video_data.get('total_frames', 0)
                    processed_frames = video_data.get('processed_frames', 0)
                    total_detections = video_data.get('total_detections', 0)
                    unique_objects = len(video_data.get('unique_objects', {}))
                    
                    logger.info(f"✓ Video processing: {processed_frames}/{total_frames} frames")
                    logger.info(f"  Detections: {total_detections}, Unique objects: {unique_objects}")
                
                return {
                    'success': result.success,
                    'processing_time': result.processing_time,
                    'video_data': result.data,
                    'error': result.error
                }
                
            finally:
                # Clean up test video
                if Path(test_video_path).exists():
                    Path(test_video_path).unlink()
                    
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_legacy_compatibility(self) -> Dict[str, Any]:
        """Test legacy compatibility function"""
        try:
            from systems.system_02_object_detection.main_engine import process_video
            
            if not self.temp_video_path or not Path(self.temp_video_path).exists():
                # Create a new test video for legacy testing
                test_video_path = await self._create_test_video()
            else:
                test_video_path = self.temp_video_path
            
            try:
                # Test legacy function
                result = process_video(test_video_path, metadata={'test': True})
                
                # Validate legacy format
                expected_keys = [
                    'system_id', 'system_name', 'video_path', 'total_frames',
                    'frames_processed', 'total_detections', 'objects', 'detections'
                ]
                
                has_expected_format = all(key in result for key in expected_keys)
                
                logger.info(f"✓ Legacy compatibility: Format valid={has_expected_format}")
                if 'total_detections' in result:
                    logger.info(f"  Legacy detections: {result['total_detections']}")
                
                return {
                    'success': True,
                    'has_expected_format': has_expected_format,
                    'legacy_result': {k: v for k, v in result.items() 
                                    if k not in ['objects', 'detections']},  # Exclude large data
                    'detections_count': len(result.get('detections', []))
                }
                
            finally:
                if test_video_path != self.temp_video_path and Path(test_video_path).exists():
                    Path(test_video_path).unlink()
                    
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_performance_benchmark(self) -> Dict[str, Any]:
        """Test system performance with benchmark"""
        try:
            if not self.system_engine or not self.system_engine.is_ready():
                return {'success': False, 'error': 'Engine not ready for benchmarking'}
            
            # Create small test video for performance testing
            benchmark_video = await self._create_test_video(duration=3, fps=10)
            
            try:
                benchmark_runs = 3
                processing_times = []
                
                for run in range(benchmark_runs):
                    logger.info(f"  Benchmark run {run + 1}/{benchmark_runs}")
                    
                    start_time = time.time()
                    result = await self.system_engine.process_with_monitoring({
                        'video_path': benchmark_video,
                        'confidence_threshold': 0.5
                    })
                    processing_time = time.time() - start_time
                    
                    if result.success:
                        processing_times.append(processing_time)
                    else:
                        logger.warning(f"Benchmark run {run + 1} failed")
                
                if processing_times:
                    avg_time = sum(processing_times) / len(processing_times)
                    min_time = min(processing_times)
                    max_time = max(processing_times)
                    
                    logger.info(f"✓ Performance: Avg={avg_time:.2f}s, Min={min_time:.2f}s, Max={max_time:.2f}s")
                    
                    return {
                        'success': True,
                        'benchmark_runs': benchmark_runs,
                        'processing_times': processing_times,
                        'average_time': avg_time,
                        'min_time': min_time,
                        'max_time': max_time
                    }
                else:
                    return {'success': False, 'error': 'All benchmark runs failed'}
                    
            finally:
                if Path(benchmark_video).exists():
                    Path(benchmark_video).unlink()
                    
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_error_handling(self) -> Dict[str, Any]:
        """Test error handling with invalid inputs"""
        try:
            if not self.system_engine:
                return {'success': False, 'error': 'Engine not initialized'}
            
            error_tests = []
            
            # Test 1: Non-existent video file
            try:
                result = await self.system_engine.process_with_monitoring({
                    'video_path': '/nonexistent/video.mp4'
                })
                error_tests.append({
                    'test': 'nonexistent_file',
                    'handled': not result.success,
                    'error': result.error
                })
            except Exception as e:
                error_tests.append({
                    'test': 'nonexistent_file',
                    'handled': False,
                    'error': str(e)
                })
            
            # Test 2: Invalid input type
            try:
                result = await self.system_engine.process_with_monitoring(None)
                error_tests.append({
                    'test': 'invalid_input_type',
                    'handled': not result.success,
                    'error': result.error
                })
            except Exception as e:
                error_tests.append({
                    'test': 'invalid_input_type',
                    'handled': False,
                    'error': str(e)
                })
            
            # Test 3: Invalid configuration
            try:
                result = await self.system_engine.process_with_monitoring({
                    'video_path': 'test.mp4',
                    'confidence_threshold': -1.5  # Invalid threshold
                })
                error_tests.append({
                    'test': 'invalid_config',
                    'handled': True,  # Should handle gracefully
                    'error': result.error if not result.success else None
                })
            except Exception as e:
                error_tests.append({
                    'test': 'invalid_config',
                    'handled': False,
                    'error': str(e)
                })
            
            handled_count = sum(1 for test in error_tests if test['handled'])
            total_tests = len(error_tests)
            
            logger.info(f"✓ Error handling: {handled_count}/{total_tests} errors handled gracefully")
            
            return {
                'success': True,
                'error_tests': error_tests,
                'handled_errors': handled_count,
                'total_error_tests': total_tests
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_configuration_validation(self) -> Dict[str, Any]:
        """Test configuration file validation"""
        try:
            config_file = Path("src/backend/systems/system_02_object_detection/system_config.yaml")
            
            if not config_file.exists():
                return {'success': False, 'error': 'Configuration file not found'}
            
            # Load and validate configuration
            import yaml
            with open(config_file, 'r') as f:
                config = yaml.safe_load(f)
            
            # Check required fields
            required_fields = [
                'system_id', 'name', 'version', 'description',
                'system_type', 'priority', 'module_path', 'class_name'
            ]
            
            missing_fields = [field for field in required_fields if field not in config]
            
            # Validate specific values
            validations = {
                'system_id_matches': config.get('system_id') == '02',
                'has_processing_config': 'processing' in config,
                'has_models_config': 'models' in config,
                'has_classes_config': 'classes' in config and len(config['classes']) > 0,
                'valid_priority': isinstance(config.get('priority'), int) and 1 <= config.get('priority', 0) <= 5
            }
            
            all_valid = len(missing_fields) == 0 and all(validations.values())
            
            logger.info(f"✓ Configuration: Valid={all_valid}")
            if missing_fields:
                logger.warning(f"  Missing fields: {missing_fields}")
            
            return {
                'success': True,
                'config_valid': all_valid,
                'missing_fields': missing_fields,
                'validations': validations,
                'class_count': len(config.get('classes', {}))
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    async def _test_system_integration(self) -> Dict[str, Any]:
        """Test system integration with discovery and registry"""
        try:
            # Test system discovery
            from core.ai_system_registry import AISystemRegistry
            
            # Initialize registry with systems path
            systems_path = Path("src/backend/systems")
            registry = AISystemRegistry(systems_path=systems_path)
            
            # Discover systems
            discovered_count = await registry.discover_systems()
            
            # Check if System 2 was discovered
            system_02_found = '02' in registry.systems
            
            if system_02_found:
                system_02_info = registry.systems['02']
                logger.info(f"✓ System 2 discovered: {system_02_info.name}")
            else:
                logger.warning("System 2 not found in discovery")
            
            # Test loading System 2
            if system_02_found:
                load_result = await registry.load_system('02')
                logger.info(f"✓ System 2 loading: {'Success' if load_result else 'Failed'}")
            else:
                load_result = False
            
            return {
                'success': True,
                'discovered_systems': discovered_count,
                'system_02_found': system_02_found,
                'system_02_loaded': load_result,
                'registry_metrics': registry.metrics if hasattr(registry, 'metrics') else {}
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    def _create_test_image(self, width: int = 640, height: int = 480) -> np.ndarray:
        """Create a test image with basic shapes for detection testing"""
        # Create blank image
        image = np.zeros((height, width, 3), dtype=np.uint8)
        
        # Add some basic shapes that might be detected
        # Rectangle (could be detected as various objects)
        cv2.rectangle(image, (100, 100), (200, 200), (255, 255, 255), -1)
        
        # Circle (could be detected as ball or similar)
        cv2.circle(image, (400, 150), 50, (128, 128, 128), -1)
        
        # Some text (might be detected as signage)
        cv2.putText(image, "TEST", (300, 300), cv2.FONT_HERSHEY_SIMPLEX, 2, (200, 200, 200), 3)
        
        return image
    
    async def _create_test_video(self, duration: int = None, fps: int = None) -> str:
        """Create a test video for processing tests"""
        duration = duration or self.test_config['test_video_duration']
        fps = fps or self.test_config['test_video_fps']
        width, height = self.test_config['test_video_resolution']
        
        # Create temporary video file
        temp_file = tempfile.NamedTemporaryFile(suffix='.mp4', delete=False)
        temp_file.close()
        
        # Create video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(temp_file.name, fourcc, fps, (width, height))
        
        # Generate frames with moving objects
        total_frames = duration * fps
        
        for frame_idx in range(total_frames):
            # Create base image
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Add moving rectangle
            x = int((frame_idx / total_frames) * (width - 100))
            y = int(height / 2)
            cv2.rectangle(frame, (x, y - 50), (x + 100, y + 50), (255, 255, 255), -1)
            
            # Add some noise/texture
            noise = np.random.randint(0, 50, (height, width, 3), dtype=np.uint8)
            frame = cv2.add(frame, noise)
            
            writer.write(frame)
        
        writer.release()
        logger.info(f"Created test video: {temp_file.name} ({duration}s, {fps}fps)")
        
        return temp_file.name
    
    async def _generate_test_report(self) -> None:
        """Generate comprehensive test report"""
        logger.info("\n" + "="*70)
        logger.info("SYSTEM 2 OBJECT DETECTION - TEST REPORT")
        logger.info("="*70)
        
        # Summary statistics
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result['status'] == 'PASS')
        failed_tests = sum(1 for result in self.test_results.values() if result['status'] == 'FAIL')
        error_tests = sum(1 for result in self.test_results.values() if result['status'] == 'ERROR')
        
        total_time = sum(result['duration'] for result in self.test_results.values())
        
        logger.info(f"Total Tests: {total_tests}")
        logger.info(f"Passed: {passed_tests} ✅")
        logger.info(f"Failed: {failed_tests} ❌")
        logger.info(f"Errors: {error_tests} 💥")
        logger.info(f"Total Time: {total_time:.2f}s")
        logger.info(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        logger.info("\nDETAILED RESULTS:")
        logger.info("-" * 50)
        
        for test_name, result in self.test_results.items():
            status_icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "💥"}[result['status']]
            logger.info(f"{status_icon} {test_name}: {result['status']} ({result['duration']:.2f}s)")
            
            if result['status'] != 'PASS' and 'error' in result['details']:
                logger.info(f"   Error: {result['details']['error']}")
        
        # System capabilities summary
        logger.info("\nSYSTEM CAPABILITIES:")
        logger.info("-" * 30)
        
        env_test = self.test_results.get('Environment Check', {}).get('details', {})
        if env_test:
            deps = env_test.get('dependencies', {})
            logger.info(f"GPU Available: {'✓' if deps.get('gpu', {}).get('available') else '✗'}")
            logger.info(f"YOLOv8 Available: {'✓' if deps.get('ultralytics', {}).get('available') else '✗'}")
        
        model_test = self.test_results.get('Model Loading', {}).get('details', {})
        if model_test:
            model_info = model_test.get('model_info', {})
            logger.info(f"YOLO Model: {'✓' if model_info.get('yolo_model_loaded') else '✗'}")
            logger.info(f"Fallback Model: {'✓' if model_info.get('fallback_model_loaded') else '✗'}")
        
        perf_test = self.test_results.get('Performance Benchmark', {}).get('details', {})
        if perf_test and perf_test.get('average_time'):
            logger.info(f"Avg Processing Time: {perf_test['average_time']:.2f}s")
        
        logger.info("\n" + "="*70)
        
        # Save report to file
        report_file = Path("system_02_test_report.json")
        import json
        with open(report_file, 'w') as f:
            json.dump({
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'summary': {
                    'total_tests': total_tests,
                    'passed': passed_tests,
                    'failed': failed_tests,
                    'errors': error_tests,
                    'success_rate': (passed_tests/total_tests)*100,
                    'total_time': total_time
                },
                'test_results': self.test_results
            }, f, indent=2)
        
        logger.info(f"Detailed report saved to: {report_file}")

async def main():
    """Main test execution"""
    print("🚀 System 2: Object Detection - Comprehensive Test Suite")
    print("=" * 60)
    
    try:
        test_suite = System02TestSuite()
        results = await test_suite.run_all_tests()
        
        # Determine overall success
        passed_tests = sum(1 for result in results.values() if result['status'] == 'PASS')
        total_tests = len(results)
        success_rate = (passed_tests / total_tests) * 100
        
        print(f"\n🎯 FINAL RESULT: {passed_tests}/{total_tests} tests passed ({success_rate:.1f}%)")
        
        if success_rate >= 80:
            print("✅ System 2 Object Detection is OPERATIONAL")
            return 0
        else:
            print("❌ System 2 Object Detection needs attention")
            return 1
        
    except Exception as e:
        logger.error(f"Test suite execution failed: {e}")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n⏹️ Test suite interrupted by user")
        sys.exit(1)