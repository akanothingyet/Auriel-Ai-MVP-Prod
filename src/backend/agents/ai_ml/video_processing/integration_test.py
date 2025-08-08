"""
Video Processing Pipeline Integration Test
==========================================

Comprehensive integration test for the complete video processing pipeline:
- Tests all video processing components
- Validates AI system integrations
- Verifies platform export functionality
- Checks batch processing coordination
- Monitors performance and resource usage
- Generates detailed test report

Designed for production readiness validation.
"""

import asyncio
import logging
import time
import os
import tempfile
import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import subprocess
import numpy as np

# Import all video processing components
from .video_processing_pipeline import VideoProcessingPipeline, get_video_processing_pipeline, ProcessingPriority
from .platform_export_engine import PlatformExportEngine, get_platform_export_engine, ExportQuality
from .batch_processing_coordinator import BatchProcessingCoordinator, get_batch_processing_coordinator, BatchPriority
from .gpu_video_accelerator import GPUVideoAccelerator, get_gpu_video_accelerator
from .video_processing_monitor import VideoProcessingMonitor, get_video_processing_monitor
from ..orchestration.ai_orchestration_engine import AIOrchestrationEngine
from ..production_ai_pipeline import ProductionAIProcessor

logger = logging.getLogger(__name__)


class IntegrationTestResult:
    """Integration test result container."""
    
    def __init__(self, test_name: str):
        self.test_name = test_name
        self.start_time = datetime.now()
        self.end_time = None
        self.success = False
        self.error_message = None
        self.details = {}
        self.performance_metrics = {}
        self.sub_tests = []
    
    def complete(self, success: bool, error_message: str = None, details: Dict = None):
        """Mark test as completed."""
        self.end_time = datetime.now()
        self.success = success
        self.error_message = error_message
        if details:
            self.details.update(details)
        
        # Calculate duration
        self.performance_metrics['duration_seconds'] = (self.end_time - self.start_time).total_seconds()
    
    def add_sub_test(self, sub_result: 'IntegrationTestResult'):
        """Add a sub-test result."""
        self.sub_tests.append(sub_result)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for reporting."""
        return {
            'test_name': self.test_name,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'success': self.success,
            'error_message': self.error_message,
            'duration_seconds': self.performance_metrics.get('duration_seconds', 0),
            'details': self.details,
            'performance_metrics': self.performance_metrics,
            'sub_tests': [sub.to_dict() for sub in self.sub_tests]
        }


class VideoProcessingIntegrationTest:
    """
    Comprehensive integration test suite for video processing pipeline.
    
    Tests all components and their interactions:
    - Video processing pipeline
    - Platform export engine
    - Batch processing coordinator
    - GPU acceleration
    - AI system integrations
    - Monitoring system
    """
    
    def __init__(self):
        """Initialize integration test suite."""
        self.test_results = []
        self.test_video_paths = []
        self.temp_dir = None
        
        # Initialize components
        self.video_pipeline = None
        self.export_engine = None
        self.batch_coordinator = None
        self.gpu_accelerator = None
        self.monitor = None
        self.ai_orchestrator = None
        
        # Test configuration
        self.test_platforms = ['tiktok', 'youtube_shorts', 'instagram_reels']
        self.test_video_duration = 30.0  # seconds
        self.test_video_count = 3
        
        logger.info("Video Processing Integration Test Suite initialized")
    
    async def run_full_integration_test(self) -> Dict[str, Any]:
        """
        Run the complete integration test suite.
        
        Returns:
            Comprehensive test report
        """
        overall_result = IntegrationTestResult("Full Integration Test Suite")
        
        try:
            logger.info("🚀 Starting Video Processing Integration Test Suite")
            
            # Setup phase
            await self._setup_test_environment()
            
            # Test 1: Component Initialization
            init_result = await self._test_component_initialization()
            overall_result.add_sub_test(init_result)
            
            if not init_result.success:
                raise Exception("Component initialization failed")
            
            # Test 2: Test Video Generation
            video_gen_result = await self._test_video_generation()
            overall_result.add_sub_test(video_gen_result)
            
            if not video_gen_result.success:
                raise Exception("Test video generation failed")
            
            # Test 3: Single Video Processing
            single_processing_result = await self._test_single_video_processing()
            overall_result.add_sub_test(single_processing_result)
            
            # Test 4: Platform Export Testing
            export_result = await self._test_platform_exports()
            overall_result.add_sub_test(export_result)
            
            # Test 5: Batch Processing
            batch_result = await self._test_batch_processing()
            overall_result.add_sub_test(batch_result)
            
            # Test 6: AI System Integration
            ai_result = await self._test_ai_integration()
            overall_result.add_sub_test(ai_result)
            
            # Test 7: GPU Acceleration
            gpu_result = await self._test_gpu_acceleration()
            overall_result.add_sub_test(gpu_result)
            
            # Test 8: Monitoring System
            monitoring_result = await self._test_monitoring_system()
            overall_result.add_sub_test(monitoring_result)
            
            # Test 9: Performance and Load Testing
            performance_result = await self._test_performance_and_load()
            overall_result.add_sub_test(performance_result)
            
            # Test 10: Error Handling and Recovery
            error_handling_result = await self._test_error_handling()
            overall_result.add_sub_test(error_handling_result)
            
            # Calculate overall success
            successful_tests = sum(1 for result in overall_result.sub_tests if result.success)
            total_tests = len(overall_result.sub_tests)
            
            overall_success = successful_tests == total_tests
            overall_result.complete(
                success=overall_success,
                details={
                    'successful_tests': successful_tests,
                    'total_tests': total_tests,
                    'success_rate': successful_tests / total_tests if total_tests > 0 else 0
                }
            )
            
            logger.info(f"✅ Integration test suite completed: {successful_tests}/{total_tests} tests passed")
            
        except Exception as e:
            logger.error(f"❌ Integration test suite failed: {e}")
            overall_result.complete(success=False, error_message=str(e))
        
        finally:
            # Cleanup
            await self._cleanup_test_environment()
        
        return self._generate_test_report(overall_result)
    
    async def _setup_test_environment(self):
        """Set up test environment."""
        # Create temporary directory
        self.temp_dir = Path(tempfile.mkdtemp(prefix="auriel_video_test_"))
        logger.info(f"Test environment created: {self.temp_dir}")
    
    async def _test_component_initialization(self) -> IntegrationTestResult:
        """Test initialization of all video processing components."""
        result = IntegrationTestResult("Component Initialization")
        
        try:
            # Initialize video processing pipeline
            self.video_pipeline = get_video_processing_pipeline()
            pipeline_status = self.video_pipeline.get_pipeline_status()
            
            # Initialize platform export engine
            self.export_engine = get_platform_export_engine()
            supported_platforms = self.export_engine.get_supported_platforms()
            
            # Initialize batch processing coordinator
            self.batch_coordinator = get_batch_processing_coordinator()
            coordinator_metrics = self.batch_coordinator.get_performance_metrics()
            
            # Initialize GPU accelerator
            self.gpu_accelerator = get_gpu_video_accelerator()
            gpu_status = self.gpu_accelerator.get_acceleration_status()
            
            # Initialize monitoring system
            self.monitor = get_video_processing_monitor()
            dashboard_data = self.monitor.get_dashboard_data()
            
            # Initialize AI orchestrator
            self.ai_orchestrator = AIOrchestrationEngine()
            ai_status = self.ai_orchestrator.get_system_status()
            
            result.complete(
                success=True,
                details={
                    'pipeline_status': pipeline_status['pipeline_status'],
                    'supported_platforms': len(supported_platforms),
                    'gpu_available': gpu_status['hardware_acceleration_available'],
                    'ai_systems_available': len(ai_status),
                    'monitoring_active': dashboard_data['health_status']['overall'] != 'critical'
                }
            )
            
            logger.info("✅ All components initialized successfully")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ Component initialization failed: {e}")
        
        return result
    
    async def _test_video_generation(self) -> IntegrationTestResult:
        """Generate test videos for integration testing."""
        result = IntegrationTestResult("Test Video Generation")
        
        try:
            generated_videos = []
            
            for i in range(self.test_video_count):
                video_path = self.temp_dir / f"test_video_{i+1}.mp4"
                
                # Generate test video using FFmpeg
                cmd = [
                    'ffmpeg',
                    '-f', 'lavfi',
                    '-i', f'testsrc2=duration={self.test_video_duration}:size=1920x1080:rate=30',
                    '-f', 'lavfi', 
                    '-i', f'sine=frequency=1000:duration={self.test_video_duration}',
                    '-c:v', 'libx264',
                    '-preset', 'fast',
                    '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac',
                    '-y', str(video_path)
                ]
                
                proc_result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                if proc_result.returncode == 0 and video_path.exists():
                    generated_videos.append(str(video_path))
                    logger.info(f"Generated test video: {video_path}")
                else:
                    raise Exception(f"Failed to generate test video {i+1}: {proc_result.stderr}")
            
            self.test_video_paths = generated_videos
            
            result.complete(
                success=True,
                details={
                    'videos_generated': len(generated_videos),
                    'video_duration': self.test_video_duration,
                    'video_paths': generated_videos
                }
            )
            
            logger.info(f"✅ Generated {len(generated_videos)} test videos")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ Test video generation failed: {e}")
        
        return result
    
    async def _test_single_video_processing(self) -> IntegrationTestResult:
        """Test single video processing through the complete pipeline."""
        result = IntegrationTestResult("Single Video Processing")
        
        try:
            if not self.test_video_paths:
                raise Exception("No test videos available")
            
            test_video = self.test_video_paths[0]
            
            # Submit video for processing
            job_id = await self.video_pipeline.submit_video_for_processing(
                user_id="test_user",
                video_path=test_video,
                target_platforms=self.test_platforms,
                processing_options={'test_mode': True},
                priority=ProcessingPriority.HIGH
            )
            
            # Wait for processing to complete
            start_time = time.time()
            timeout = 300  # 5 minutes
            
            while time.time() - start_time < timeout:
                status = self.video_pipeline.get_job_status(job_id)
                
                if not status:
                    raise Exception("Job status not found")
                
                if status['stage'] == 'completed':
                    break
                elif status['stage'] == 'failed':
                    raise Exception(f"Processing failed: {status.get('error_message', 'Unknown error')}")
                
                await asyncio.sleep(2)
            else:
                raise Exception("Processing timed out")
            
            # Get final status
            final_status = self.video_pipeline.get_job_status(job_id)
            processing_time = time.time() - start_time
            
            result.complete(
                success=True,
                details={
                    'job_id': job_id,
                    'processing_time_seconds': processing_time,
                    'final_stage': final_status['stage'],
                    'target_platforms': self.test_platforms
                }
            )
            
            logger.info(f"✅ Single video processing completed in {processing_time:.2f}s")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ Single video processing failed: {e}")
        
        return result
    
    async def _test_platform_exports(self) -> IntegrationTestResult:
        """Test platform-specific export functionality."""
        result = IntegrationTestResult("Platform Export Testing")
        
        try:
            if not self.test_video_paths:
                raise Exception("No test videos available")
            
            test_video = self.test_video_paths[0]
            export_jobs = []
            
            # Create exports for each platform
            for platform in self.test_platforms:
                export_job_id = await self.export_engine.create_platform_export(
                    source_video_path=test_video,
                    platform=platform,
                    start_time=0.0,
                    duration=15.0,  # 15-second clips
                    quality=ExportQuality.STANDARD
                )
                
                export_jobs.append((platform, export_job_id))
            
            # Wait for all exports to complete
            completed_exports = []
            failed_exports = []
            
            timeout = 180  # 3 minutes per export
            
            for platform, export_job_id in export_jobs:
                start_time = time.time()
                
                while time.time() - start_time < timeout:
                    status = self.export_engine.get_export_status(export_job_id)
                    
                    if not status:
                        failed_exports.append((platform, "Status not found"))
                        break
                    
                    if status['status'] == 'completed':
                        completed_exports.append((platform, export_job_id, status))
                        break
                    elif status['status'] == 'failed':
                        failed_exports.append((platform, status.get('error_message', 'Unknown error')))
                        break
                    
                    await asyncio.sleep(1)
                else:
                    failed_exports.append((platform, "Export timed out"))
            
            success = len(completed_exports) > 0 and len(failed_exports) == 0
            
            result.complete(
                success=success,
                details={
                    'completed_exports': len(completed_exports),
                    'failed_exports': len(failed_exports),
                    'platforms_tested': self.test_platforms,
                    'export_details': [
                        {
                            'platform': platform,
                            'job_id': job_id,
                            'output_path': status.get('output_path'),
                            'file_size_mb': status.get('export_metadata', {}).get('file_size_mb', 0)
                        }
                        for platform, job_id, status in completed_exports
                    ]
                }
            )
            
            logger.info(f"✅ Platform exports: {len(completed_exports)} successful, {len(failed_exports)} failed")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ Platform export testing failed: {e}")
        
        return result
    
    async def _test_batch_processing(self) -> IntegrationTestResult:
        """Test batch processing functionality."""
        result = IntegrationTestResult("Batch Processing")
        
        try:
            if len(self.test_video_paths) < 2:
                raise Exception("Insufficient test videos for batch processing")
            
            # Create batch job
            video_configs = []
            for video_path in self.test_video_paths[:2]:  # Use first 2 videos
                video_configs.append({
                    'video_path': video_path,
                    'target_platforms': ['tiktok', 'instagram_reels'],
                    'start_time': 0.0,
                    'duration': 20.0
                })
            
            batch_id = await self.batch_coordinator.create_batch(
                user_id="test_user",
                batch_name="Integration Test Batch",
                video_configs=video_configs,
                priority=BatchPriority.HIGH,
                export_quality=ExportQuality.STANDARD,
                ai_optimization=True,
                parallel_processing=True,
                description="Integration test batch processing"
            )
            
            # Wait for batch to complete
            start_time = time.time()
            timeout = 600  # 10 minutes
            
            while time.time() - start_time < timeout:
                status = self.batch_coordinator.get_batch_status(batch_id)
                
                if not status:
                    raise Exception("Batch status not found")
                
                if status['status'] == 'completed':
                    break
                elif status['status'] == 'failed':
                    raise Exception("Batch processing failed")
                
                await asyncio.sleep(5)  # Check every 5 seconds
            else:
                raise Exception("Batch processing timed out")
            
            # Get final batch status
            final_status = self.batch_coordinator.get_batch_status(batch_id)
            batch_time = time.time() - start_time
            
            result.complete(
                success=True,
                details={
                    'batch_id': batch_id,
                    'processing_time_seconds': batch_time,
                    'total_videos': final_status['progress']['total_videos'],
                    'completed_videos': final_status['progress']['completed_videos'],
                    'failed_videos': final_status['progress']['failed_videos'],
                    'successful_exports': final_status['progress']['successful_exports'],
                    'overall_progress': final_status['progress']['overall_progress']
                }
            )
            
            logger.info(f"✅ Batch processing completed in {batch_time:.2f}s")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ Batch processing failed: {e}")
        
        return result
    
    async def _test_ai_integration(self) -> IntegrationTestResult:
        """Test AI system integration."""
        result = IntegrationTestResult("AI System Integration")
        
        try:
            if not self.test_video_paths:
                raise Exception("No test videos available")
            
            test_video = self.test_video_paths[0]
            
            # Test AI processor
            ai_processor = ProductionAIProcessor()
            ai_result = ai_processor.process_video_comprehensive(
                video_path=test_video,
                job_id="ai_integration_test",
                metadata={'test_mode': True}
            )
            
            if not ai_result or not ai_result.get('processing_metadata', {}).get('success'):
                raise Exception("AI processing failed")
            
            # Test AI orchestrator system status
            ai_status = self.ai_orchestrator.get_system_status()
            active_systems = sum(1 for system_status in ai_status.values() if system_status.get('available', False))
            
            result.complete(
                success=True,
                details={
                    'ai_processing_time': ai_result['processing_metadata']['processing_time_seconds'],
                    'ai_systems_used': ai_result['processing_metadata']['ai_systems_used'],
                    'active_ai_systems': active_systems,
                    'clips_generated': len(ai_result.get('clips', [])),
                    'overall_viral_score': ai_result.get('overall_scores', {}).get('viral_potential', 0),
                    'quality_score': ai_result.get('overall_scores', {}).get('quality_score', 0)
                }
            )
            
            logger.info(f"✅ AI integration test passed: {active_systems} systems active")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ AI integration test failed: {e}")
        
        return result
    
    async def _test_gpu_acceleration(self) -> IntegrationTestResult:
        """Test GPU acceleration functionality."""
        result = IntegrationTestResult("GPU Acceleration")
        
        try:
            gpu_status = self.gpu_accelerator.get_acceleration_status()
            
            # Test GPU capabilities
            if gpu_status['hardware_acceleration_available']:
                # Run performance benchmark
                benchmark_results = self.gpu_accelerator.benchmark_encoding_performance(test_duration=5.0)
                
                gpu_available = 'gpu_encoding_time' in benchmark_results
                cpu_available = 'cpu_encoding_time' in benchmark_results
                
                speedup = benchmark_results.get('gpu_speedup', 1.0)
                
                result.complete(
                    success=True,
                    details={
                        'gpu_available': gpu_available,
                        'gpu_count': gpu_status['gpu_count'],
                        'acceleration_types': gpu_status['capabilities']['available_types'],
                        'preferred_acceleration': gpu_status['capabilities']['preferred_type'],
                        'benchmark_speedup': speedup,
                        'gpu_encoding_time': benchmark_results.get('gpu_encoding_time', 0),
                        'cpu_encoding_time': benchmark_results.get('cpu_encoding_time', 0)
                    }
                )
                
                logger.info(f"✅ GPU acceleration available: {speedup:.1f}x speedup")
            else:
                # CPU-only mode
                result.complete(
                    success=True,
                    details={
                        'gpu_available': False,
                        'fallback_mode': 'cpu_only',
                        'reason': 'No GPU hardware detected'
                    }
                )
                
                logger.info("✅ CPU-only processing mode confirmed")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ GPU acceleration test failed: {e}")
        
        return result
    
    async def _test_monitoring_system(self) -> IntegrationTestResult:
        """Test monitoring and metrics system."""
        result = IntegrationTestResult("Monitoring System")
        
        try:
            # Get current metrics
            current_metrics = self.monitor.get_current_metrics()
            
            # Get dashboard data
            dashboard_data = self.monitor.get_dashboard_data()
            
            # Check active alerts
            active_alerts = self.monitor.get_active_alerts()
            
            # Test metric recording
            self.monitor.record_metric("test_metric", 42.0, labels={'test': 'integration'})
            
            # Export metrics
            json_export = self.monitor.export_metrics("json", time_window=None)
            
            result.complete(
                success=True,
                details={
                    'total_metrics': len(current_metrics),
                    'health_status': dashboard_data['health_status']['overall'],
                    'active_alerts': len(active_alerts),
                    'system_info': dashboard_data['system_info'],
                    'export_successful': bool(json_export)
                }
            )
            
            logger.info(f"✅ Monitoring system operational: {len(current_metrics)} metrics tracked")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ Monitoring system test failed: {e}")
        
        return result
    
    async def _test_performance_and_load(self) -> IntegrationTestResult:
        """Test system performance under load."""
        result = IntegrationTestResult("Performance and Load Testing")
        
        try:
            if not self.test_video_paths:
                raise Exception("No test videos available")
            
            # Create multiple concurrent jobs
            concurrent_jobs = 3
            job_ids = []
            
            start_time = time.time()
            
            # Submit concurrent jobs
            for i in range(concurrent_jobs):
                test_video = self.test_video_paths[i % len(self.test_video_paths)]
                
                job_id = await self.video_pipeline.submit_video_for_processing(
                    user_id=f"load_test_user_{i}",
                    video_path=test_video,
                    target_platforms=['tiktok'],
                    processing_options={'test_mode': True, 'load_test': True},
                    priority=ProcessingPriority.MEDIUM
                )
                
                job_ids.append(job_id)
            
            # Wait for all jobs to complete
            completed_jobs = 0
            failed_jobs = 0
            timeout = 600  # 10 minutes
            
            while time.time() - start_time < timeout and completed_jobs + failed_jobs < concurrent_jobs:
                for job_id in job_ids:
                    status = self.video_pipeline.get_job_status(job_id)
                    
                    if status:
                        if status['stage'] == 'completed':
                            completed_jobs += 1
                            job_ids.remove(job_id)
                        elif status['stage'] == 'failed':
                            failed_jobs += 1
                            job_ids.remove(job_id)
                
                await asyncio.sleep(2)
            
            total_time = time.time() - start_time
            
            # Get resource utilization during test
            resource_metrics = self.monitor.get_current_metrics()
            cpu_usage = resource_metrics.get('cpu_usage_percent', {}).get('value', 0)
            memory_usage = resource_metrics.get('memory_usage_percent', {}).get('value', 0)
            
            success = completed_jobs > 0 and failed_jobs == 0
            
            result.complete(
                success=success,
                details={
                    'concurrent_jobs': concurrent_jobs,
                    'completed_jobs': completed_jobs,
                    'failed_jobs': failed_jobs,
                    'total_processing_time': total_time,
                    'average_job_time': total_time / concurrent_jobs if concurrent_jobs > 0 else 0,
                    'peak_cpu_usage': cpu_usage,
                    'peak_memory_usage': memory_usage,
                    'throughput_jobs_per_minute': (completed_jobs / total_time) * 60 if total_time > 0 else 0
                }
            )
            
            logger.info(f"✅ Load test completed: {completed_jobs}/{concurrent_jobs} jobs successful")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ Performance and load test failed: {e}")
        
        return result
    
    async def _test_error_handling(self) -> IntegrationTestResult:
        """Test error handling and recovery mechanisms."""
        result = IntegrationTestResult("Error Handling and Recovery")
        
        try:
            error_test_results = []
            
            # Test 1: Invalid video file
            try:
                invalid_video_path = str(self.temp_dir / "nonexistent_video.mp4")
                job_id = await self.video_pipeline.submit_video_for_processing(
                    user_id="error_test_user",
                    video_path=invalid_video_path,
                    target_platforms=['tiktok'],
                    priority=ProcessingPriority.MEDIUM
                )
                error_test_results.append(False)  # Should have failed
            except Exception:
                error_test_results.append(True)  # Expected to fail
            
            # Test 2: Invalid platform
            try:
                test_video = self.test_video_paths[0] if self.test_video_paths else None
                if test_video:
                    export_job_id = await self.export_engine.create_platform_export(
                        source_video_path=test_video,
                        platform="invalid_platform",
                        start_time=0.0,
                        duration=10.0,
                        quality=ExportQuality.STANDARD
                    )
                    error_test_results.append(False)  # Should have failed
                else:
                    error_test_results.append(True)  # No test video available
            except Exception:
                error_test_results.append(True)  # Expected to fail
            
            # Test 3: Batch with invalid videos
            try:
                invalid_configs = [
                    {'video_path': str(self.temp_dir / "fake1.mp4"), 'target_platforms': ['tiktok']},
                    {'video_path': str(self.temp_dir / "fake2.mp4"), 'target_platforms': ['tiktok']}
                ]
                
                batch_id = await self.batch_coordinator.create_batch(
                    user_id="error_test_user",
                    batch_name="Error Test Batch",
                    video_configs=invalid_configs,
                    priority=BatchPriority.NORMAL
                )
                error_test_results.append(False)  # Should have failed
            except Exception:
                error_test_results.append(True)  # Expected to fail
            
            successful_error_tests = sum(error_test_results)
            total_error_tests = len(error_test_results)
            
            result.complete(
                success=successful_error_tests == total_error_tests,
                details={
                    'error_tests_passed': successful_error_tests,
                    'total_error_tests': total_error_tests,
                    'error_handling_rate': successful_error_tests / total_error_tests if total_error_tests > 0 else 0
                }
            )
            
            logger.info(f"✅ Error handling test: {successful_error_tests}/{total_error_tests} scenarios handled correctly")
            
        except Exception as e:
            result.complete(success=False, error_message=str(e))
            logger.error(f"❌ Error handling test failed: {e}")
        
        return result
    
    async def _cleanup_test_environment(self):
        """Clean up test environment."""
        try:
            # Clean up test videos
            for video_path in self.test_video_paths:
                if os.path.exists(video_path):
                    os.remove(video_path)
            
            # Clean up temporary directory
            if self.temp_dir and self.temp_dir.exists():
                import shutil
                shutil.rmtree(self.temp_dir)
            
            logger.info("Test environment cleaned up")
            
        except Exception as e:
            logger.error(f"Error cleaning up test environment: {e}")
    
    def _generate_test_report(self, overall_result: IntegrationTestResult) -> Dict[str, Any]:
        """Generate comprehensive test report."""
        
        # Collect all test results
        all_tests = [overall_result] + overall_result.sub_tests
        
        # Calculate statistics
        total_tests = len(overall_result.sub_tests)
        successful_tests = sum(1 for test in overall_result.sub_tests if test.success)
        failed_tests = total_tests - successful_tests
        
        # Calculate performance metrics
        total_test_time = sum(test.performance_metrics.get('duration_seconds', 0) for test in all_tests)
        
        # System information
        system_info = {
            'hostname': os.uname().nodename if hasattr(os, 'uname') else 'unknown',
            'platform': os.name,
            'python_version': f"{os.sys.version_info.major}.{os.sys.version_info.minor}.{os.sys.version_info.micro}",
            'test_timestamp': datetime.now().isoformat()
        }
        
        # Component status
        component_status = {}
        if self.video_pipeline:
            component_status['video_pipeline'] = self.video_pipeline.get_pipeline_status()
        if self.export_engine:
            component_status['export_engine'] = self.export_engine.get_export_performance_metrics()
        if self.batch_coordinator:
            component_status['batch_coordinator'] = self.batch_coordinator.get_performance_metrics()
        if self.gpu_accelerator:
            component_status['gpu_accelerator'] = self.gpu_accelerator.get_acceleration_status()
        if self.monitor:
            component_status['monitor'] = self.monitor.get_dashboard_data()
        
        report = {
            'test_summary': {
                'overall_success': overall_result.success,
                'total_tests': total_tests,
                'successful_tests': successful_tests,
                'failed_tests': failed_tests,
                'success_rate': successful_tests / total_tests if total_tests > 0 else 0,
                'total_test_duration_seconds': total_test_time,
                'test_start_time': overall_result.start_time.isoformat(),
                'test_end_time': overall_result.end_time.isoformat() if overall_result.end_time else None
            },
            'system_information': system_info,
            'component_status': component_status,
            'detailed_results': overall_result.to_dict(),
            'recommendations': self._generate_recommendations(overall_result),
            'next_steps': self._generate_next_steps(overall_result)
        }
        
        return report
    
    def _generate_recommendations(self, overall_result: IntegrationTestResult) -> List[str]:
        """Generate recommendations based on test results."""
        recommendations = []
        
        # Check individual test results for recommendations
        for test in overall_result.sub_tests:
            if not test.success:
                if "Component Initialization" in test.test_name:
                    recommendations.append("Review component configuration and dependencies")
                elif "Video Generation" in test.test_name:
                    recommendations.append("Ensure FFmpeg is installed and accessible")
                elif "GPU Acceleration" in test.test_name:
                    recommendations.append("Check GPU drivers and CUDA installation")
                elif "AI Integration" in test.test_name:
                    recommendations.append("Verify AI model files and dependencies")
                elif "Performance" in test.test_name:
                    recommendations.append("Consider scaling resources for higher load")
        
        # General recommendations
        if overall_result.success:
            recommendations.append("System is ready for production deployment")
            recommendations.append("Consider setting up monitoring alerts")
            recommendations.append("Plan for regular performance testing")
        else:
            recommendations.append("Address failed tests before production deployment")
            recommendations.append("Review error logs for detailed failure analysis")
        
        return recommendations
    
    def _generate_next_steps(self, overall_result: IntegrationTestResult) -> List[str]:
        """Generate next steps based on test results."""
        next_steps = []
        
        if overall_result.success:
            next_steps.extend([
                "Deploy to staging environment for user acceptance testing",
                "Set up production monitoring and alerting",
                "Create operational runbooks and documentation",
                "Schedule regular health checks and performance tests"
            ])
        else:
            next_steps.extend([
                "Fix failing test components",
                "Re-run integration tests after fixes",
                "Perform additional debugging on failed components",
                "Consider incremental deployment approach"
            ])
        
        next_steps.extend([
            "Set up automated testing pipeline",
            "Create backup and recovery procedures",
            "Plan for capacity scaling based on load requirements"
        ])
        
        return next_steps


async def main():
    """Main entry point for integration testing."""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run integration test
    test_suite = VideoProcessingIntegrationTest()
    report = await test_suite.run_full_integration_test()
    
    # Save report
    report_path = Path("video_processing_integration_test_report.json")
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    # Print summary
    print(f"\n{'='*60}")
    print("VIDEO PROCESSING INTEGRATION TEST REPORT")
    print(f"{'='*60}")
    print(f"Overall Success: {'✅ PASS' if report['test_summary']['overall_success'] else '❌ FAIL'}")
    print(f"Tests Passed: {report['test_summary']['successful_tests']}/{report['test_summary']['total_tests']}")
    print(f"Success Rate: {report['test_summary']['success_rate']:.1%}")
    print(f"Total Duration: {report['test_summary']['total_test_duration_seconds']:.2f} seconds")
    print(f"Report saved to: {report_path}")
    print(f"{'='*60}\n")
    
    return report


if __name__ == "__main__":
    asyncio.run(main())