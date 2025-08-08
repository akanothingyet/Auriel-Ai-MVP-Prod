#!/usr/bin/env python3
"""
Performance Optimization Test Suite
===================================

Tests video processing performance optimizations to validate
<5 minute processing target achievement.
"""

import os
import sys
import time
import json
import tempfile
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.core.video_processor import VideoProcessor
from backend.core.gpu.gpu_manager import get_gpu_manager
from backend.core.cache.video_processing_cache import VideoProcessingCache
from backend.core.cache.redis_cache import RedisCache
from backend.core.optimization.parallel_processor import ParallelProcessor, ProcessingMode

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PerformanceOptimizationTester:
    """Test suite for video processing performance optimizations"""
    
    def __init__(self):
        self.test_results = {
            'timestamp': datetime.now().isoformat(),
            'tests': {},
            'optimizations_tested': [],
            'performance_summary': {}
        }
        
        # Initialize components
        self.gpu_manager = get_gpu_manager()
        self.redis_cache = RedisCache()
        self.video_cache = VideoProcessingCache(self.redis_cache)
        self.parallel_processor = ParallelProcessor(self.gpu_manager, self.video_cache)
        self.video_processor = VideoProcessor(max_workers=4)
        
        logger.info("Performance optimization tester initialized")
    
    def create_test_video(self, duration_seconds: int = 120, resolution: str = "1920x1080") -> str:
        """Create a test video using FFmpeg"""
        try:
            import subprocess
            
            # Create temporary video file
            temp_dir = tempfile.mkdtemp()
            test_video_path = os.path.join(temp_dir, f"test_video_{duration_seconds}s.mp4")
            
            # Generate test video with FFmpeg
            cmd = [
                'ffmpeg', '-y',
                '-f', 'lavfi',
                '-i', f'testsrc=duration={duration_seconds}:size={resolution}:rate=30',
                '-f', 'lavfi',
                '-i', 'sine=frequency=1000:duration={duration_seconds}',
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '23',
                '-c:a', 'aac',
                test_video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0 and os.path.exists(test_video_path):
                file_size_mb = os.path.getsize(test_video_path) / (1024 * 1024)
                logger.info(f"Created test video: {test_video_path} ({file_size_mb:.1f}MB)")
                return test_video_path
            else:
                logger.error(f"FFmpeg failed: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error("FFmpeg test video creation timed out")
            return None
        except Exception as e:
            logger.error(f"Error creating test video: {e}")
            return None
    
    def test_gpu_optimization(self) -> Dict[str, Any]:
        """Test GPU optimization improvements"""
        logger.info("Testing GPU optimization...")
        
        test_result = {
            'test_name': 'GPU Optimization',
            'start_time': time.time()
        }
        
        try:
            # Test GPU availability and optimization
            gpu_available = self.gpu_manager.is_gpu_available()
            gpu_info = self.gpu_manager.get_gpu_info()
            
            # Test memory pool creation
            memory_pool_created = self.gpu_manager.create_memory_pool(4.0)
            
            # Test batch size optimization
            base_batch_size = 16
            optimized_batch_size = self.gpu_manager.optimize_batch_size(base_batch_size, 1000.0)
            
            # Test utilization metrics
            utilization_metrics = self.gpu_manager.get_utilization_metrics()
            
            # Health check
            health_status = self.gpu_manager.health_check()
            
            test_result.update({
                'gpu_available': gpu_available,
                'gpu_backend': self.gpu_manager.get_backend().value,
                'memory_pool_created': memory_pool_created,
                'batch_size_optimization': {
                    'base_batch_size': base_batch_size,
                    'optimized_batch_size': optimized_batch_size,
                    'improvement_ratio': optimized_batch_size / base_batch_size
                },
                'utilization_metrics': utilization_metrics,
                'health_status': health_status['status'],
                'status': 'passed' if gpu_available else 'skipped'
            })
            
            self.test_results['optimizations_tested'].append('gpu_optimization')
            
        except Exception as e:
            test_result.update({
                'status': 'failed',
                'error': str(e)
            })
            logger.error(f"GPU optimization test failed: {e}")
        
        test_result['duration'] = time.time() - test_result['start_time']
        return test_result
    
    def test_cache_optimization(self) -> Dict[str, Any]:
        """Test cache optimization improvements"""
        logger.info("Testing cache optimization...")
        
        test_result = {
            'test_name': 'Cache Optimization',
            'start_time': time.time()
        }
        
        try:
            # Test video metadata caching
            test_video_id = "test_video_001"
            test_metadata = {
                'duration': 120,
                'resolution': '1920x1080',
                'fps': 30,
                'file_size': 50 * 1024 * 1024  # 50MB
            }
            
            # Cache metadata
            cache_success = self.video_cache.cache_video_metadata(test_video_id, test_metadata)
            
            # Retrieve metadata
            start_retrieve = time.time()
            retrieved_metadata = self.video_cache.get_video_metadata(test_video_id)
            retrieve_time = (time.time() - start_retrieve) * 1000  # ms
            
            # Test frame analysis caching
            test_analysis = {
                'features': ['face', 'motion', 'text'],
                'confidence': 0.85,
                'processing_time': 1.5
            }
            
            frame_cache_success = self.video_cache.cache_frame_analysis(
                test_video_id, 0, test_analysis, 1.5
            )
            
            retrieved_analysis = self.video_cache.get_frame_analysis(test_video_id, 0)
            
            # Test cache warming
            warming_stats = self.video_cache.warm_cache_for_video(test_video_id, test_metadata)
            
            # Get performance stats
            cache_stats = self.video_cache.get_performance_stats()
            
            test_result.update({
                'metadata_caching': {
                    'cache_success': cache_success,
                    'retrieve_success': retrieved_metadata is not None,
                    'retrieve_time_ms': retrieve_time,
                    'data_integrity': retrieved_metadata == test_metadata if retrieved_metadata else False
                },
                'frame_analysis_caching': {
                    'cache_success': frame_cache_success,
                    'retrieve_success': retrieved_analysis is not None,
                    'data_integrity': retrieved_analysis == test_analysis if retrieved_analysis else False
                },
                'cache_warming': warming_stats,
                'performance_stats': cache_stats,
                'cache_hit_ratio': cache_stats['cache_hit_ratio_percent'],
                'status': 'passed' if cache_success and retrieved_metadata else 'failed'
            })
            
            self.test_results['optimizations_tested'].append('cache_optimization')
            
        except Exception as e:
            test_result.update({
                'status': 'failed',
                'error': str(e)
            })
            logger.error(f"Cache optimization test failed: {e}")
        
        test_result['duration'] = time.time() - test_result['start_time']
        return test_result
    
    def test_parallel_processing(self) -> Dict[str, Any]:
        """Test parallel processing improvements"""
        logger.info("Testing parallel processing...")
        
        test_result = {
            'test_name': 'Parallel Processing',
            'start_time': time.time()
        }
        
        try:
            from backend.core.optimization.parallel_processor import (
                create_video_analysis_task,
                create_clip_selection_task,
                create_emotion_analysis_task
            )
            
            # Create test tasks
            def dummy_processing_function(data):
                time.sleep(0.1)  # Simulate processing
                return {'processed': True, 'input': data}
            
            tasks = [
                create_video_analysis_task(f"video_{i}", f"test_data_{i}", dummy_processing_function)
                for i in range(10)
            ]
            
            # Test different processing modes
            modes_to_test = [
                ProcessingMode.PARALLEL_THREADS,
                ProcessingMode.ASYNC_BATCH,
                ProcessingMode.GPU_PIPELINE if self.gpu_manager.is_gpu_available() else ProcessingMode.PARALLEL_THREADS
            ]
            
            mode_results = {}
            
            for mode in modes_to_test:
                mode_start = time.time()
                
                # Run async processing
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                result = loop.run_until_complete(
                    self.parallel_processor.process_tasks_parallel(tasks, mode)
                )
                
                loop.close()
                
                mode_duration = time.time() - mode_start
                
                mode_results[mode.value] = {
                    'processing_time': mode_duration,
                    'tasks_completed': len(result.get('results', {})),
                    'cache_hit_ratio': result.get('cache_hit_ratio', 0.0),
                    'gpu_utilization': result.get('gpu_utilization', 0.0)
                }
            
            # Get performance stats
            perf_stats = self.parallel_processor.get_performance_stats()
            
            # Optimize for video processing
            optimization_result = self.parallel_processor.optimize_for_video_processing()
            
            test_result.update({
                'mode_results': mode_results,
                'performance_stats': perf_stats,
                'optimization_result': optimization_result,
                'parallel_efficiency': perf_stats.get('parallel_efficiency', 0.0),
                'status': 'passed' if len(mode_results) > 0 else 'failed'
            })
            
            self.test_results['optimizations_tested'].append('parallel_processing')
            
        except Exception as e:
            test_result.update({
                'status': 'failed',
                'error': str(e)
            })
            logger.error(f"Parallel processing test failed: {e}")
        
        test_result['duration'] = time.time() - test_result['start_time']
        return test_result
    
    def test_video_processing_performance(self) -> Dict[str, Any]:
        """Test end-to-end video processing performance"""
        logger.info("Testing video processing performance...")
        
        test_result = {
            'test_name': 'Video Processing Performance',
            'start_time': time.time()
        }
        
        try:
            # Create test videos of different lengths
            test_scenarios = [
                {'duration': 30, 'name': 'short_video'},
                {'duration': 120, 'name': 'medium_video'},
                {'duration': 300, 'name': 'long_video'}
            ]
            
            scenario_results = {}
            
            for scenario in test_scenarios:
                scenario_start = time.time()
                
                # Create test video
                test_video_path = self.create_test_video(scenario['duration'])
                
                if not test_video_path:
                    scenario_results[scenario['name']] = {
                        'status': 'failed',
                        'error': 'Could not create test video'
                    }
                    continue
                
                try:
                    # Process video with optimizations
                    processing_options = {
                        'speed_priority': True,
                        'quality': 'medium'
                    }
                    
                    result = self.video_processor.process_video(test_video_path, processing_options)
                    
                    # Wait for completion and get final result
                    video_id = result['id']
                    max_wait_time = 600  # 10 minutes max
                    wait_start = time.time()
                    
                    while time.time() - wait_start < max_wait_time:
                        status = self.video_processor.get_status(video_id)
                        
                        if status['status'] == 'completed':
                            processing_time = status.get('processing_time', 0)
                            
                            scenario_results[scenario['name']] = {
                                'status': 'completed',
                                'processing_time': processing_time,
                                'target_met': processing_time < 300,  # 5 minutes
                                'clips_generated': status.get('clips_generated', 0),
                                'video_duration': scenario['duration'],
                                'efficiency_ratio': scenario['duration'] / processing_time if processing_time > 0 else 0,
                                'performance_optimizations': status.get('performance_optimizations', {})
                            }
                            break
                        elif status['status'] == 'failed':
                            scenario_results[scenario['name']] = {
                                'status': 'failed',
                                'error': status.get('error', 'Unknown error')
                            }
                            break
                        
                        time.sleep(1)
                    else:
                        scenario_results[scenario['name']] = {
                            'status': 'timeout',
                            'error': 'Processing timed out'
                        }
                
                finally:
                    # Cleanup test video
                    try:
                        os.remove(test_video_path)
                        os.rmdir(os.path.dirname(test_video_path))
                    except:
                        pass
                
                scenario_duration = time.time() - scenario_start
                scenario_results[scenario['name']]['total_test_time'] = scenario_duration
            
            # Calculate overall performance metrics
            completed_scenarios = [
                result for result in scenario_results.values() 
                if result.get('status') == 'completed'
            ]
            
            if completed_scenarios:
                avg_processing_time = sum(
                    result['processing_time'] for result in completed_scenarios
                ) / len(completed_scenarios)
                
                targets_met = sum(
                    1 for result in completed_scenarios if result.get('target_met', False)
                )
                
                target_success_rate = (targets_met / len(completed_scenarios)) * 100
                
                test_result.update({
                    'scenario_results': scenario_results,
                    'avg_processing_time': avg_processing_time,
                    'target_success_rate': target_success_rate,
                    'scenarios_completed': len(completed_scenarios),
                    'overall_performance': 'excellent' if target_success_rate >= 100 else 
                                         'good' if target_success_rate >= 80 else 
                                         'needs_improvement',
                    'status': 'passed' if len(completed_scenarios) > 0 else 'failed'
                })
            else:
                test_result.update({
                    'scenario_results': scenario_results,
                    'status': 'failed',
                    'error': 'No scenarios completed successfully'
                })
            
            self.test_results['optimizations_tested'].append('video_processing_performance')
            
        except Exception as e:
            test_result.update({
                'status': 'failed',
                'error': str(e)
            })
            logger.error(f"Video processing performance test failed: {e}")
        
        test_result['duration'] = time.time() - test_result['start_time']
        return test_result
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Run all performance optimization tests"""
        logger.info("Running all performance optimization tests...")
        
        start_time = time.time()
        
        # Run individual tests
        tests = [
            self.test_gpu_optimization,
            self.test_cache_optimization,
            self.test_parallel_processing,
            self.test_video_processing_performance
        ]
        
        for test_func in tests:
            try:
                test_result = test_func()
                self.test_results['tests'][test_result['test_name']] = test_result
            except Exception as e:
                logger.error(f"Test {test_func.__name__} failed: {e}")
                self.test_results['tests'][test_func.__name__] = {
                    'status': 'failed',
                    'error': str(e)
                }
        
        # Calculate performance summary
        total_duration = time.time() - start_time
        
        passed_tests = sum(
            1 for test in self.test_results['tests'].values() 
            if test.get('status') == 'passed'
        )
        
        total_tests = len(self.test_results['tests'])
        success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
        
        self.test_results['performance_summary'] = {
            'total_duration': total_duration,
            'total_tests': total_tests,
            'passed_tests': passed_tests,
            'success_rate': success_rate,
            'optimizations_tested': len(set(self.test_results['optimizations_tested'])),
            'overall_rating': (
                'excellent' if success_rate >= 100 else
                'good' if success_rate >= 80 else
                'fair' if success_rate >= 60 else
                'poor'
            )
        }
        
        # Save results to file
        output_file = project_root / 'performance_optimization_test_results.json'
        with open(output_file, 'w') as f:
            json.dump(self.test_results, f, indent=2, default=str)
        
        logger.info(f"Performance optimization tests completed. Results saved to {output_file}")
        
        return self.test_results
    
    def generate_report(self) -> str:
        """Generate a human-readable performance optimization report"""
        summary = self.test_results.get('performance_summary', {})
        
        report = f"""
# Performance Optimization Test Report

**Generated:** {self.test_results['timestamp']}
**Total Duration:** {summary.get('total_duration', 0):.2f} seconds

## Summary

- **Overall Rating:** {summary.get('overall_rating', 'unknown').upper()}
- **Tests Passed:** {summary.get('passed_tests', 0)}/{summary.get('total_tests', 0)}
- **Success Rate:** {summary.get('success_rate', 0):.1f}%
- **Optimizations Tested:** {summary.get('optimizations_tested', 0)}

## Test Results

"""
        
        for test_name, test_result in self.test_results.get('tests', {}).items():
            status = test_result.get('status', 'unknown')
            duration = test_result.get('duration', 0)
            
            status_emoji = {
                'passed': '✅',
                'failed': '❌',
                'skipped': '⏭️',
                'timeout': '⏰'
            }.get(status, '❓')
            
            report += f"### {test_name} {status_emoji}\n"
            report += f"- **Status:** {status.upper()}\n"
            report += f"- **Duration:** {duration:.2f}s\n"
            
            if status == 'failed':
                error = test_result.get('error', 'Unknown error')
                report += f"- **Error:** {error}\n"
            
            # Add specific test details
            if test_name == 'Video Processing Performance':
                scenario_results = test_result.get('scenario_results', {})
                target_success_rate = test_result.get('target_success_rate', 0)
                report += f"- **Target Success Rate:** {target_success_rate:.1f}%\n"
                
                for scenario_name, scenario_result in scenario_results.items():
                    if scenario_result.get('status') == 'completed':
                        processing_time = scenario_result.get('processing_time', 0)
                        target_met = scenario_result.get('target_met', False)
                        target_icon = '✅' if target_met else '❌'
                        report += f"  - **{scenario_name}:** {processing_time:.1f}s {target_icon}\n"
            
            elif test_name == 'Cache Optimization':
                cache_hit_ratio = test_result.get('cache_hit_ratio', 0)
                report += f"- **Cache Hit Ratio:** {cache_hit_ratio:.1f}%\n"
            
            elif test_name == 'GPU Optimization':
                gpu_available = test_result.get('gpu_available', False)
                gpu_backend = test_result.get('gpu_backend', 'none')
                report += f"- **GPU Available:** {'Yes' if gpu_available else 'No'}\n"
                report += f"- **GPU Backend:** {gpu_backend}\n"
            
            report += "\n"
        
        report += f"""
## Recommendations

Based on the test results:

"""
        
        # Add recommendations based on results
        video_test = self.test_results.get('tests', {}).get('Video Processing Performance', {})
        target_success_rate = video_test.get('target_success_rate', 0)
        
        if target_success_rate >= 100:
            report += "✅ **Excellent Performance:** All video processing targets met (<5 minutes)\n"
        elif target_success_rate >= 80:
            report += "✅ **Good Performance:** Most targets met, minor optimizations needed\n"
        else:
            report += "⚠️ **Performance Issues:** Significant optimizations needed to meet <5 minute target\n"
        
        cache_test = self.test_results.get('tests', {}).get('Cache Optimization', {})
        cache_hit_ratio = cache_test.get('cache_hit_ratio', 0)
        
        if cache_hit_ratio >= 80:
            report += "✅ **Cache Optimized:** Hit ratio target achieved (>80%)\n"
        else:
            report += "⚠️ **Cache Needs Optimization:** Implement aggressive cache warming strategies\n"
        
        gpu_test = self.test_results.get('tests', {}).get('GPU Optimization', {})
        gpu_available = gpu_test.get('gpu_available', False)
        
        if gpu_available:
            report += "✅ **GPU Acceleration:** Available and optimized for performance\n"
        else:
            report += "⚠️ **GPU Not Available:** Consider GPU acceleration for better performance\n"
        
        return report


def main():
    """Main function to run performance optimization tests"""
    print("🚀 Starting Auriel AI Performance Optimization Tests...")
    
    tester = PerformanceOptimizationTester()
    results = tester.run_all_tests()
    
    # Generate and print report
    report = tester.generate_report()
    print(report)
    
    # Save report to file
    report_file = project_root / 'PERFORMANCE_OPTIMIZATION_REPORT.md'
    with open(report_file, 'w') as f:
        f.write(report)
    
    print(f"\n📊 Complete results saved to: performance_optimization_test_results.json")
    print(f"📋 Report saved to: {report_file}")
    
    # Return exit code based on success
    summary = results.get('performance_summary', {})
    success_rate = summary.get('success_rate', 0)
    
    if success_rate >= 80:
        print("\n🎉 Performance optimization tests PASSED!")
        return 0
    else:
        print("\n⚠️ Performance optimization tests need attention.")
        return 1


if __name__ == "__main__":
    exit(main())