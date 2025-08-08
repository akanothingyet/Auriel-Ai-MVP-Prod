#!/usr/bin/env python3
"""
Performance Validation Suite for Auriel AI
==========================================

This module provides comprehensive performance testing and validation
for the Auriel AI platform, ensuring all components meet performance
requirements for production deployment.

Test Categories:
- ⚡ Processing Speed Validation (Target: <5 minutes per video)
- 💻 UI Response Time Testing (Target: <100ms)
- 🔄 Concurrent Processing Testing
- 📊 Resource Utilization Monitoring
- 🚀 Load Testing & Stress Testing
- 📈 Performance Benchmarking

Success Criteria:
- ✅ Video processing <5 minutes for typical videos
- ✅ UI responses <100ms for all operations
- ✅ Concurrent processing capabilities validated
- ✅ Resource utilization within acceptable limits
- ✅ System remains stable under load
- ✅ Performance meets production requirements
"""

import asyncio
import json
import logging
import time
import psutil
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import statistics
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from backend.agents.ai_ml.ai_systems_integration import (
    AISystemsIntegrationCoordinator,
    VideoAnalysisRequest,
    ProcessingPriority
)
from backend.python.core.logging.logger import setup_logging, get_logger

# Setup logging
setup_logging(log_level="INFO")
logger = get_logger(__name__)

# Performance test configuration
PERFORMANCE_CONFIG = {
    'max_processing_time': 300.0,    # 5 minutes max for video processing
    'ui_response_threshold': 0.1,    # 100ms for UI operations
    'load_test_duration': 60,        # 1 minute load test
    'concurrent_users': 5,           # Concurrent users for load testing
    'stress_test_requests': 20,      # Number of requests for stress testing
    'benchmark_samples': 10,         # Number of samples for benchmarking
    'memory_threshold': 0.8,         # 80% memory usage threshold
    'cpu_threshold': 0.9,            # 90% CPU usage threshold
    'response_time_percentiles': [50, 90, 95, 99]  # Percentiles to track
}


class PerformanceValidator:
    """
    Comprehensive performance validator for the Auriel AI platform.
    
    This validator ensures all components meet production performance
    requirements including processing speed, UI responsiveness, and
    system resource utilization.
    """
    
    def __init__(self):
        """Initialize the performance validator."""
        self.ai_coordinator = None
        self.monitoring_active = False
        self.performance_data = {
            'start_time': datetime.now(),
            'processing_speed_tests': {},
            'ui_response_tests': {},
            'concurrent_processing_tests': {},
            'resource_utilization_tests': {},
            'load_tests': {},
            'stress_tests': {},
            'benchmark_results': {},
            'performance_summary': {},
            'overall_status': 'PENDING',
            'error_log': []
        }
        
        # System monitoring data
        self.system_metrics = {
            'cpu_usage': [],
            'memory_usage': [],
            'disk_io': [],
            'network_io': [],
            'timestamps': []
        }
        
        logger.info("⚡ Performance Validator initialized")
    
    async def run_performance_validation(self) -> Dict[str, Any]:
        """
        Run comprehensive performance validation.
        
        Returns detailed performance validation results including
        benchmarks, load test results, and resource utilization analysis.
        """
        logger.info("=" * 80)
        logger.info("⚡ STARTING COMPREHENSIVE PERFORMANCE VALIDATION")
        logger.info("=" * 80)
        
        try:
            # Initialize systems
            await self._initialize_performance_environment()
            
            # Start system monitoring
            self._start_system_monitoring()
            
            # Run performance test suites
            await self._validate_processing_speed()
            await self._validate_ui_response_times()
            await self._validate_concurrent_processing()
            await self._validate_resource_utilization()
            await self._validate_load_handling()
            await self._validate_stress_testing()
            await self._run_performance_benchmarks()
            
            # Stop monitoring and compile results
            self._stop_system_monitoring()
            await self._compile_performance_results()
            
            # Generate performance report
            await self._generate_performance_report()
            
            logger.info("✅ Performance validation completed successfully!")
            
        except Exception as e:
            logger.error(f"❌ Performance validation failed: {e}")
            self.performance_data['overall_status'] = 'FAILED'
            self.performance_data['error_log'].append({
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'test_phase': 'performance_validation'
            })
        
        finally:
            self.performance_data['end_time'] = datetime.now()
            self.performance_data['total_duration'] = (
                self.performance_data['end_time'] - self.performance_data['start_time']
            ).total_seconds()
            
            # Ensure monitoring is stopped
            self._stop_system_monitoring()
        
        return self.performance_data
    
    async def _initialize_performance_environment(self):
        """Initialize the performance testing environment."""
        logger.info("🔧 Initializing performance testing environment...")
        
        # Initialize AI coordinator
        self.ai_coordinator = AISystemsIntegrationCoordinator()
        
        # Wait for full initialization
        await asyncio.sleep(3)
        
        # Verify system is ready for performance testing
        system_status = self.ai_coordinator.get_system_status()
        if system_status['integration_status'] != 'active':
            raise Exception(f"System not ready for performance testing: {system_status['integration_status']}")
        
        # Clear any existing system load
        await asyncio.sleep(2)
        
        logger.info("✅ Performance testing environment initialized")
    
    def _start_system_monitoring(self):
        """Start system resource monitoring."""
        logger.info("📊 Starting system monitoring...")
        
        self.monitoring_active = True
        
        def monitor_system():
            while self.monitoring_active:
                try:
                    # Collect system metrics
                    cpu_percent = psutil.cpu_percent(interval=1)
                    memory_info = psutil.virtual_memory()
                    disk_io = psutil.disk_io_counters()
                    network_io = psutil.net_io_counters()
                    
                    # Store metrics
                    timestamp = time.time()
                    self.system_metrics['cpu_usage'].append(cpu_percent)
                    self.system_metrics['memory_usage'].append(memory_info.percent)
                    self.system_metrics['disk_io'].append({
                        'read_bytes': disk_io.read_bytes if disk_io else 0,
                        'write_bytes': disk_io.write_bytes if disk_io else 0
                    })
                    self.system_metrics['network_io'].append({
                        'bytes_sent': network_io.bytes_sent if network_io else 0,
                        'bytes_recv': network_io.bytes_recv if network_io else 0
                    })
                    self.system_metrics['timestamps'].append(timestamp)
                    
                    # Keep only last 1000 measurements to avoid memory issues
                    for key in self.system_metrics:
                        if len(self.system_metrics[key]) > 1000:
                            self.system_metrics[key] = self.system_metrics[key][-1000:]
                    
                except Exception as e:
                    logger.warning(f"System monitoring error: {e}")
                
                time.sleep(1)  # Monitor every second
        
        # Start monitoring in background thread
        self.monitoring_thread = threading.Thread(target=monitor_system, daemon=True)
        self.monitoring_thread.start()
        
        logger.info("✅ System monitoring started")
    
    def _stop_system_monitoring(self):
        """Stop system resource monitoring."""
        logger.info("📊 Stopping system monitoring...")
        self.monitoring_active = False
        
        # Wait for monitoring thread to finish
        if hasattr(self, 'monitoring_thread'):
            self.monitoring_thread.join(timeout=2.0)
        
        logger.info("✅ System monitoring stopped")
    
    async def _validate_processing_speed(self):
        """Validate video processing speed performance."""
        logger.info("🏃 Validating processing speed performance...")
        
        test_start = time.time()
        
        try:
            # Test different processing scenarios
            speed_tests = []
            
            # Test 1: Basic processing speed
            basic_test_start = time.time()
            basic_request = VideoAnalysisRequest(
                video_path="/test/basic_speed_test.mp4",
                platform_targets=['youtube'],
                max_clips=3,
                metadata={'speed_test': 'basic'}
            )
            
            basic_result = await self.ai_coordinator.process_video_comprehensive(basic_request)
            basic_processing_time = time.time() - basic_test_start
            
            speed_tests.append({
                'test_name': 'basic_processing',
                'success': basic_result.success,
                'processing_time': basic_processing_time,
                'meets_requirement': basic_processing_time <= PERFORMANCE_CONFIG['max_processing_time'],
                'clips_generated': len(basic_result.intelligent_clips),
                'ai_systems_used': len(basic_result.ai_systems_used)
            })
            
            # Test 2: Multi-platform processing speed
            multiplatform_test_start = time.time()
            multiplatform_request = VideoAnalysisRequest(
                video_path="/test/multiplatform_speed_test.mp4",
                platform_targets=['youtube', 'tiktok', 'instagram'],
                max_clips=5,
                viral_optimization=True,
                metadata={'speed_test': 'multiplatform'}
            )
            
            multiplatform_result = await self.ai_coordinator.process_video_comprehensive(multiplatform_request)
            multiplatform_processing_time = time.time() - multiplatform_test_start
            
            speed_tests.append({
                'test_name': 'multiplatform_processing',
                'success': multiplatform_result.success,
                'processing_time': multiplatform_processing_time,
                'meets_requirement': multiplatform_processing_time <= PERFORMANCE_CONFIG['max_processing_time'] * 1.5,  # 1.5x allowance for complexity
                'platforms_processed': len(multiplatform_result.platform_performance),
                'viral_optimization_applied': multiplatform_result.overall_viral_score > 0
            })
            
            # Test 3: High-priority processing speed
            priority_test_start = time.time()
            priority_request = VideoAnalysisRequest(
                video_path="/test/priority_speed_test.mp4",
                platform_targets=['tiktok'],
                max_clips=2,
                priority=ProcessingPriority.HIGH,
                metadata={'speed_test': 'priority'}
            )
            
            priority_result = await self.ai_coordinator.process_video_comprehensive(priority_request)
            priority_processing_time = time.time() - priority_test_start
            
            speed_tests.append({
                'test_name': 'priority_processing',
                'success': priority_result.success,
                'processing_time': priority_processing_time,
                'meets_requirement': priority_processing_time <= PERFORMANCE_CONFIG['max_processing_time'] * 0.8,  # 20% faster for high priority
                'priority_handled': True
            })
            
            # Analyze speed test results
            successful_tests = sum(1 for test in speed_tests if test['success'])
            meeting_requirements = sum(1 for test in speed_tests if test.get('meets_requirement', False))
            
            processing_times = [test['processing_time'] for test in speed_tests if test['success']]
            avg_processing_time = statistics.mean(processing_times) if processing_times else 0
            max_processing_time = max(processing_times) if processing_times else 0
            min_processing_time = min(processing_times) if processing_times else 0
            
            speed_performance = {
                'successful_tests': successful_tests,
                'total_tests': len(speed_tests),
                'meeting_requirements': meeting_requirements,
                'success_rate': (successful_tests / len(speed_tests)) * 100,
                'requirement_compliance': (meeting_requirements / len(speed_tests)) * 100,
                'average_processing_time': avg_processing_time,
                'max_processing_time': max_processing_time,
                'min_processing_time': min_processing_time,
                'performance_rating': self._calculate_performance_rating(avg_processing_time, PERFORMANCE_CONFIG['max_processing_time'])
            }
            
            speed_acceptable = (
                speed_performance['success_rate'] >= 90.0 and
                speed_performance['requirement_compliance'] >= 80.0
            )
            
            self.performance_data['processing_speed_tests'] = {
                'speed_tests': speed_tests,
                'speed_performance': speed_performance,
                'speed_acceptable': speed_acceptable,
                'test_duration': time.time() - test_start,
                'status': 'PASSED' if speed_acceptable else 'FAILED'
            }
            
            logger.info(f"✅ Processing speed validated: {avg_processing_time:.1f}s average")
            
        except Exception as e:
            logger.error(f"❌ Processing speed validation failed: {e}")
            self.performance_data['processing_speed_tests'] = {
                'status': 'FAILED',
                'error': str(e),
                'test_duration': time.time() - test_start
            }
    
    async def _validate_ui_response_times(self):
        """Validate UI response time performance."""
        logger.info("💻 Validating UI response times...")
        
        test_start = time.time()
        
        try:
            # Test various UI operations
            ui_operations = [
                ('system_status_check', lambda: self.ai_coordinator.get_system_status()),
                ('live_processing_status', lambda: self.ai_coordinator.get_live_processing_status()),
                ('system_health_check', lambda: self.ai_coordinator.get_system_status()['system_health']),
                ('performance_metrics', lambda: self.ai_coordinator.get_system_status()['performance_metrics']),
                ('capabilities_check', lambda: self.ai_coordinator.get_system_status()['capabilities'])
            ]
            
            ui_response_results = []
            
            for operation_name, operation_func in ui_operations:
                # Test each operation multiple times for statistical accuracy
                response_times = []
                
                for _ in range(10):  # 10 samples per operation
                    start_time = time.time()
                    
                    try:
                        if asyncio.iscoroutinefunction(operation_func):
                            await operation_func()
                        else:
                            operation_func()
                        
                        response_time = time.time() - start_time
                        response_times.append(response_time)
                        
                    except Exception as e:
                        logger.warning(f"UI operation {operation_name} failed: {e}")
                        response_times.append(float('inf'))  # Mark as failed
                
                # Calculate statistics
                valid_times = [t for t in response_times if t != float('inf')]
                
                if valid_times:
                    avg_response_time = statistics.mean(valid_times)
                    min_response_time = min(valid_times)
                    max_response_time = max(valid_times)
                    percentile_95 = statistics.quantiles(valid_times, n=20)[18] if len(valid_times) >= 5 else avg_response_time
                else:
                    avg_response_time = min_response_time = max_response_time = percentile_95 = float('inf')
                
                meets_threshold = avg_response_time <= PERFORMANCE_CONFIG['ui_response_threshold']
                success_rate = (len(valid_times) / len(response_times)) * 100
                
                ui_response_results.append({
                    'operation': operation_name,
                    'samples': len(response_times),
                    'successful_samples': len(valid_times),
                    'success_rate': success_rate,
                    'average_response_time': avg_response_time,
                    'min_response_time': min_response_time,
                    'max_response_time': max_response_time,
                    'percentile_95': percentile_95,
                    'meets_threshold': meets_threshold,
                    'performance_rating': self._calculate_performance_rating(avg_response_time, PERFORMANCE_CONFIG['ui_response_threshold'])
                })
            
            # Calculate overall UI performance
            operations_meeting_threshold = sum(1 for result in ui_response_results if result['meets_threshold'])
            overall_success_rate = statistics.mean([result['success_rate'] for result in ui_response_results])
            overall_avg_response_time = statistics.mean([
                result['average_response_time'] for result in ui_response_results 
                if result['average_response_time'] != float('inf')
            ])
            
            ui_performance = {
                'total_operations': len(ui_operations),
                'operations_meeting_threshold': operations_meeting_threshold,
                'threshold_compliance': (operations_meeting_threshold / len(ui_operations)) * 100,
                'overall_success_rate': overall_success_rate,
                'overall_average_response_time': overall_avg_response_time,
                'ui_responsive': operations_meeting_threshold >= len(ui_operations) * 0.9  # 90% must meet threshold
            }
            
            ui_acceptable = (
                ui_performance['threshold_compliance'] >= 90.0 and
                ui_performance['overall_success_rate'] >= 95.0
            )
            
            self.performance_data['ui_response_tests'] = {
                'ui_operations': ui_response_results,
                'ui_performance': ui_performance,
                'ui_acceptable': ui_acceptable,
                'test_duration': time.time() - test_start,
                'status': 'PASSED' if ui_acceptable else 'FAILED'
            }
            
            logger.info(f"✅ UI response times validated: {overall_avg_response_time*1000:.1f}ms average")
            
        except Exception as e:
            logger.error(f"❌ UI response time validation failed: {e}")
            self.performance_data['ui_response_tests'] = {
                'status': 'FAILED',
                'error': str(e),
                'test_duration': time.time() - test_start
            }
    
    async def _validate_concurrent_processing(self):
        """Validate concurrent processing performance."""
        logger.info("🔄 Validating concurrent processing performance...")
        
        test_start = time.time()
        
        try:
            # Create concurrent requests
            concurrent_count = PERFORMANCE_CONFIG['concurrent_users']
            requests = []
            
            for i in range(concurrent_count):
                request = VideoAnalysisRequest(
                    video_path=f"/test/concurrent_test_{i}.mp4",
                    platform_targets=['youtube'] if i % 2 == 0 else ['tiktok'],
                    max_clips=2,
                    metadata={'concurrent_test': True, 'request_index': i}
                )
                requests.append(request)
            
            # Execute concurrent processing
            concurrent_start = time.time()
            
            tasks = [
                self.ai_coordinator.process_video_comprehensive(request)
                for request in requests
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            concurrent_processing_time = time.time() - concurrent_start
            
            # Analyze concurrent processing results
            successful_results = []
            failed_results = []
            exceptions = []
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    exceptions.append({'request_index': i, 'exception': str(result)})
                elif hasattr(result, 'success') and result.success:
                    successful_results.append(result)
                else:
                    failed_results.append(result)
            
            # Calculate concurrency metrics
            success_rate = (len(successful_results) / len(requests)) * 100
            
            individual_times = [result.processing_time for result in successful_results]
            avg_individual_time = statistics.mean(individual_times) if individual_times else 0
            total_individual_time = sum(individual_times)
            
            # Concurrency efficiency: how much faster concurrent vs sequential
            concurrency_efficiency = (
                total_individual_time / concurrent_processing_time 
                if concurrent_processing_time > 0 else 0
            )
            
            # System stability check during concurrent processing
            system_status = self.ai_coordinator.get_system_status()
            system_stable = system_status['integration_status'] == 'active'
            
            concurrent_performance = {
                'concurrent_requests': len(requests),
                'successful_requests': len(successful_results),
                'failed_requests': len(failed_results),
                'exceptions': len(exceptions),
                'success_rate': success_rate,
                'concurrent_processing_time': concurrent_processing_time,
                'average_individual_time': avg_individual_time,
                'concurrency_efficiency': concurrency_efficiency,
                'system_remained_stable': system_stable,
                'throughput': len(successful_results) / concurrent_processing_time if concurrent_processing_time > 0 else 0
            }
            
            concurrent_acceptable = (
                success_rate >= 80.0 and              # 80% success rate minimum
                system_stable and                     # System remains stable
                concurrency_efficiency >= 1.5        # At least 1.5x efficiency
            )
            
            self.performance_data['concurrent_processing_tests'] = {
                'concurrent_performance': concurrent_performance,
                'concurrent_acceptable': concurrent_acceptable,
                'test_duration': time.time() - test_start,
                'status': 'PASSED' if concurrent_acceptable else 'FAILED'
            }
            
            logger.info(f"✅ Concurrent processing validated: {success_rate:.1f}% success rate, {concurrency_efficiency:.1f}x efficiency")
            
        except Exception as e:
            logger.error(f"❌ Concurrent processing validation failed: {e}")
            self.performance_data['concurrent_processing_tests'] = {
                'status': 'FAILED',
                'error': str(e),
                'test_duration': time.time() - test_start
            }
    
    async def _validate_resource_utilization(self):
        """Validate system resource utilization under load."""
        logger.info("📊 Validating resource utilization...")
        
        test_start = time.time()
        
        try:
            # Get baseline resource usage
            baseline_cpu = statistics.mean(self.system_metrics['cpu_usage'][-10:]) if len(self.system_metrics['cpu_usage']) >= 10 else 0
            baseline_memory = statistics.mean(self.system_metrics['memory_usage'][-10:]) if len(self.system_metrics['memory_usage']) >= 10 else 0
            
            # Run a resource-intensive operation
            resource_test_request = VideoAnalysisRequest(
                video_path="/test/resource_intensive.mp4",
                platform_targets=['youtube', 'tiktok', 'instagram'],
                max_clips=8,
                viral_optimization=True,
                priority=ProcessingPriority.HIGH,
                metadata={'resource_test': True}
            )
            
            # Start monitoring resource usage during processing
            pre_processing_metrics = len(self.system_metrics['cpu_usage'])
            
            processing_result = await self.ai_coordinator.process_video_comprehensive(resource_test_request)
            
            # Get resource usage during processing
            post_processing_metrics = len(self.system_metrics['cpu_usage'])
            processing_metrics_count = post_processing_metrics - pre_processing_metrics
            
            if processing_metrics_count > 0:
                processing_cpu = self.system_metrics['cpu_usage'][-processing_metrics_count:]
                processing_memory = self.system_metrics['memory_usage'][-processing_metrics_count:]
                
                max_cpu_usage = max(processing_cpu) if processing_cpu else baseline_cpu
                avg_cpu_usage = statistics.mean(processing_cpu) if processing_cpu else baseline_cpu
                max_memory_usage = max(processing_memory) if processing_memory else baseline_memory
                avg_memory_usage = statistics.mean(processing_memory) if processing_memory else baseline_memory
            else:
                # Fallback to current usage if monitoring didn't capture enough data
                max_cpu_usage = avg_cpu_usage = baseline_cpu
                max_memory_usage = avg_memory_usage = baseline_memory
            
            # Analyze resource utilization
            resource_analysis = {
                'baseline_cpu': baseline_cpu,
                'baseline_memory': baseline_memory,
                'max_cpu_usage': max_cpu_usage,
                'avg_cpu_usage_during_processing': avg_cpu_usage,
                'max_memory_usage': max_memory_usage,
                'avg_memory_usage_during_processing': avg_memory_usage,
                'cpu_threshold_exceeded': max_cpu_usage > (PERFORMANCE_CONFIG['cpu_threshold'] * 100),
                'memory_threshold_exceeded': max_memory_usage > (PERFORMANCE_CONFIG['memory_threshold'] * 100),
                'processing_successful': processing_result.success,
                'resource_efficiency': self._calculate_resource_efficiency(avg_cpu_usage, avg_memory_usage)
            }
            
            # Check if resource usage is within acceptable limits
            resource_acceptable = (
                not resource_analysis['cpu_threshold_exceeded'] and
                not resource_analysis['memory_threshold_exceeded'] and
                processing_result.success
            )
            
            # Get additional system information
            system_info = {
                'total_memory_gb': psutil.virtual_memory().total / (1024**3),
                'available_memory_gb': psutil.virtual_memory().available / (1024**3),
                'cpu_count': psutil.cpu_count(),
                'disk_usage': psutil.disk_usage('/').percent if hasattr(psutil, 'disk_usage') else 0
            }
            
            self.performance_data['resource_utilization_tests'] = {
                'resource_analysis': resource_analysis,
                'system_info': system_info,
                'resource_acceptable': resource_acceptable,
                'test_duration': time.time() - test_start,
                'status': 'PASSED' if resource_acceptable else 'FAILED'
            }
            
            logger.info(f"✅ Resource utilization validated: CPU {avg_cpu_usage:.1f}%, Memory {avg_memory_usage:.1f}%")
            
        except Exception as e:
            logger.error(f"❌ Resource utilization validation failed: {e}")
            self.performance_data['resource_utilization_tests'] = {
                'status': 'FAILED',
                'error': str(e),
                'test_duration': time.time() - test_start
            }
    
    async def _validate_load_handling(self):
        """Validate system load handling capabilities."""
        logger.info("🚀 Validating load handling capabilities...")
        
        test_start = time.time()
        
        try:
            # Simulate sustained load over time
            load_duration = PERFORMANCE_CONFIG['load_test_duration']
            requests_per_minute = 6  # 1 request every 10 seconds
            
            load_test_results = []
            load_start = time.time()
            
            while (time.time() - load_start) < load_duration:
                # Create a load test request
                request = VideoAnalysisRequest(
                    video_path=f"/test/load_test_{int(time.time())}.mp4",
                    platform_targets=['youtube'],
                    max_clips=2,
                    metadata={'load_test': True, 'timestamp': time.time()}
                )
                
                # Process request and measure performance
                request_start = time.time()
                
                try:
                    result = await self.ai_coordinator.process_video_comprehensive(request)
                    request_time = time.time() - request_start
                    
                    load_test_results.append({
                        'timestamp': request_start,
                        'success': result.success,
                        'processing_time': request_time,
                        'response_acceptable': request_time <= PERFORMANCE_CONFIG['max_processing_time']
                    })
                    
                except Exception as e:
                    load_test_results.append({
                        'timestamp': request_start,
                        'success': False,
                        'error': str(e),
                        'processing_time': time.time() - request_start,
                        'response_acceptable': False
                    })
                
                # Wait before next request (simulate realistic load)
                await asyncio.sleep(10)  # 10 seconds between requests
            
            # Analyze load test results
            successful_requests = sum(1 for result in load_test_results if result['success'])
            total_requests = len(load_test_results)
            success_rate = (successful_requests / total_requests) * 100 if total_requests > 0 else 0
            
            processing_times = [result['processing_time'] for result in load_test_results if result['success']]
            
            if processing_times:
                avg_processing_time = statistics.mean(processing_times)
                max_processing_time = max(processing_times)
                min_processing_time = min(processing_times)
                processing_time_std = statistics.stdev(processing_times) if len(processing_times) > 1 else 0
            else:
                avg_processing_time = max_processing_time = min_processing_time = processing_time_std = 0
            
            # Calculate throughput
            actual_duration = time.time() - load_start
            throughput = successful_requests / (actual_duration / 60)  # requests per minute
            
            load_performance = {
                'load_duration': actual_duration,
                'total_requests': total_requests,
                'successful_requests': successful_requests,
                'success_rate': success_rate,
                'throughput_per_minute': throughput,
                'average_processing_time': avg_processing_time,
                'max_processing_time': max_processing_time,
                'min_processing_time': min_processing_time,
                'processing_time_std': processing_time_std,
                'consistent_performance': processing_time_std < (avg_processing_time * 0.3)  # Std dev < 30% of mean
            }
            
            load_acceptable = (
                success_rate >= 90.0 and                                    # 90% success rate
                avg_processing_time <= PERFORMANCE_CONFIG['max_processing_time'] and  # Average within limits
                load_performance['consistent_performance']                   # Consistent performance
            )
            
            self.performance_data['load_tests'] = {
                'load_test_results': load_test_results,
                'load_performance': load_performance,
                'load_acceptable': load_acceptable,
                'test_duration': time.time() - test_start,
                'status': 'PASSED' if load_acceptable else 'FAILED'
            }
            
            logger.info(f"✅ Load handling validated: {success_rate:.1f}% success rate, {throughput:.1f} req/min throughput")
            
        except Exception as e:
            logger.error(f"❌ Load handling validation failed: {e}")
            self.performance_data['load_tests'] = {
                'status': 'FAILED',
                'error': str(e),
                'test_duration': time.time() - test_start
            }
    
    async def _validate_stress_testing(self):
        """Validate system behavior under stress conditions."""
        logger.info("💥 Validating stress testing...")
        
        test_start = time.time()
        
        try:
            # Create stress test with many simultaneous requests
            stress_request_count = PERFORMANCE_CONFIG['stress_test_requests']
            stress_requests = []
            
            for i in range(stress_request_count):
                request = VideoAnalysisRequest(
                    video_path=f"/test/stress_test_{i}.mp4",
                    platform_targets=['youtube', 'tiktok'][i % 2],
                    max_clips=3,
                    viral_optimization=True,
                    metadata={'stress_test': True, 'stress_index': i}
                )
                stress_requests.append(request)
            
            # Execute all requests simultaneously (stress test)
            stress_start = time.time()
            
            tasks = [
                self.ai_coordinator.process_video_comprehensive(request)
                for request in stress_requests
            ]
            
            stress_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            stress_duration = time.time() - stress_start
            
            # Analyze stress test results
            successful_results = []
            failed_results = []
            exceptions = []
            
            for i, result in enumerate(stress_results):
                if isinstance(result, Exception):
                    exceptions.append({'stress_index': i, 'exception': str(result)})
                elif hasattr(result, 'success') and result.success:
                    successful_results.append(result)
                else:
                    failed_results.append(result)
            
            # Check system stability after stress test
            post_stress_status = self.ai_coordinator.get_system_status()
            system_recovered = post_stress_status['integration_status'] == 'active'
            
            # Calculate stress test metrics
            stress_success_rate = (len(successful_results) / len(stress_requests)) * 100
            stress_failure_rate = (len(exceptions) / len(stress_requests)) * 100
            
            processing_times = [result.processing_time for result in successful_results]
            avg_stress_processing_time = statistics.mean(processing_times) if processing_times else 0
            
            stress_performance = {
                'stress_requests': len(stress_requests),
                'successful_requests': len(successful_results),
                'failed_requests': len(failed_results),
                'exceptions': len(exceptions),
                'success_rate': stress_success_rate,
                'failure_rate': stress_failure_rate,
                'stress_duration': stress_duration,
                'average_processing_time': avg_stress_processing_time,
                'system_recovered': system_recovered,
                'graceful_degradation': stress_success_rate >= 50.0,  # At least 50% should succeed under stress
                'stress_throughput': len(successful_results) / stress_duration if stress_duration > 0 else 0
            }
            
            stress_acceptable = (
                stress_performance['graceful_degradation'] and   # Graceful degradation
                system_recovered and                             # System recovers
                stress_failure_rate <= 30.0                     # Failure rate acceptable
            )
            
            self.performance_data['stress_tests'] = {
                'stress_performance': stress_performance,
                'stress_acceptable': stress_acceptable,
                'test_duration': time.time() - test_start,
                'status': 'PASSED' if stress_acceptable else 'FAILED'
            }
            
            logger.info(f"✅ Stress testing validated: {stress_success_rate:.1f}% success rate under stress")
            
        except Exception as e:
            logger.error(f"❌ Stress testing validation failed: {e}")
            self.performance_data['stress_tests'] = {
                'status': 'FAILED',
                'error': str(e),
                'test_duration': time.time() - test_start
            }
    
    async def _run_performance_benchmarks(self):
        """Run comprehensive performance benchmarks."""
        logger.info("📈 Running performance benchmarks...")
        
        test_start = time.time()
        
        try:
            # Benchmark different scenarios
            benchmark_scenarios = [
                {
                    'name': 'light_load',
                    'description': 'Light processing load',
                    'platform_targets': ['youtube'],
                    'max_clips': 2,
                    'viral_optimization': False
                },
                {
                    'name': 'medium_load',
                    'description': 'Medium processing load',
                    'platform_targets': ['youtube', 'tiktok'],
                    'max_clips': 4,
                    'viral_optimization': True
                },
                {
                    'name': 'heavy_load',
                    'description': 'Heavy processing load',
                    'platform_targets': ['youtube', 'tiktok', 'instagram'],
                    'max_clips': 6,
                    'viral_optimization': True
                }
            ]
            
            benchmark_results = {}
            
            for scenario in benchmark_scenarios:
                scenario_name = scenario['name']
                sample_count = PERFORMANCE_CONFIG['benchmark_samples']
                
                logger.info(f"  📊 Benchmarking {scenario_name} scenario...")
                
                scenario_times = []
                scenario_successes = 0
                
                for i in range(sample_count):
                    request = VideoAnalysisRequest(
                        video_path=f"/test/benchmark_{scenario_name}_{i}.mp4",
                        platform_targets=scenario['platform_targets'],
                        max_clips=scenario['max_clips'],
                        viral_optimization=scenario['viral_optimization'],
                        metadata={'benchmark': scenario_name, 'sample': i}
                    )
                    
                    sample_start = time.time()
                    result = await self.ai_coordinator.process_video_comprehensive(request)
                    sample_time = time.time() - sample_start
                    
                    scenario_times.append(sample_time)
                    if result.success:
                        scenario_successes += 1
                
                # Calculate benchmark statistics
                if scenario_times:
                    benchmark_stats = {
                        'samples': sample_count,
                        'successful_samples': scenario_successes,
                        'success_rate': (scenario_successes / sample_count) * 100,
                        'min_time': min(scenario_times),
                        'max_time': max(scenario_times),
                        'avg_time': statistics.mean(scenario_times),
                        'median_time': statistics.median(scenario_times),
                        'std_dev': statistics.stdev(scenario_times) if len(scenario_times) > 1 else 0,
                        'percentiles': {}
                    }
                    
                    # Calculate percentiles
                    for percentile in PERFORMANCE_CONFIG['response_time_percentiles']:
                        benchmark_stats['percentiles'][f'p{percentile}'] = statistics.quantiles(
                            scenario_times, n=100
                        )[percentile-1] if len(scenario_times) >= percentile else benchmark_stats['avg_time']
                    
                    # Performance rating
                    benchmark_stats['performance_rating'] = self._calculate_performance_rating(
                        benchmark_stats['avg_time'], 
                        PERFORMANCE_CONFIG['max_processing_time']
                    )
                    
                    benchmark_results[scenario_name] = benchmark_stats
            
            # Calculate overall benchmark summary
            overall_benchmark = {
                'scenarios_tested': len(benchmark_scenarios),
                'total_samples': sum(result['samples'] for result in benchmark_results.values()),
                'overall_success_rate': statistics.mean([
                    result['success_rate'] for result in benchmark_results.values()
                ]),
                'performance_consistent': all(
                    result['std_dev'] < (result['avg_time'] * 0.25)  # Std dev < 25% of mean
                    for result in benchmark_results.values()
                ),
                'benchmark_quality': 'excellent' if all(
                    result['performance_rating'] in ['excellent', 'good']
                    for result in benchmark_results.values()
                ) else 'acceptable'
            }
            
            benchmarks_acceptable = (
                overall_benchmark['overall_success_rate'] >= 90.0 and
                overall_benchmark['performance_consistent']
            )
            
            self.performance_data['benchmark_results'] = {
                'benchmark_scenarios': benchmark_results,
                'overall_benchmark': overall_benchmark,
                'benchmarks_acceptable': benchmarks_acceptable,
                'test_duration': time.time() - test_start,
                'status': 'PASSED' if benchmarks_acceptable else 'FAILED'
            }
            
            logger.info(f"✅ Performance benchmarks completed: {overall_benchmark['overall_success_rate']:.1f}% success rate")
            
        except Exception as e:
            logger.error(f"❌ Performance benchmarking failed: {e}")
            self.performance_data['benchmark_results'] = {
                'status': 'FAILED',
                'error': str(e),
                'test_duration': time.time() - test_start
            }
    
    async def _compile_performance_results(self):
        """Compile comprehensive performance results."""
        logger.info("📊 Compiling performance results...")
        
        # Calculate overall performance metrics
        test_categories = [
            'processing_speed_tests',
            'ui_response_tests',
            'concurrent_processing_tests',
            'resource_utilization_tests',
            'load_tests',
            'stress_tests',
            'benchmark_results'
        ]
        
        passed_categories = 0
        total_categories = len(test_categories)
        
        for category in test_categories:
            if (category in self.performance_data and 
                self.performance_data[category].get('status') == 'PASSED'):
                passed_categories += 1
        
        success_rate = (passed_categories / total_categories) * 100
        
        # Determine overall performance status
        if success_rate >= 95.0:
            overall_status = 'EXCELLENT'
        elif success_rate >= 85.0:
            overall_status = 'GOOD'
        elif success_rate >= 70.0:
            overall_status = 'ACCEPTABLE'
        else:
            overall_status = 'NEEDS_IMPROVEMENT'
        
        # Compile performance summary
        performance_summary = {
            'overall_status': overall_status,
            'success_rate': success_rate,
            'passed_categories': passed_categories,
            'total_categories': total_categories,
            'production_ready': success_rate >= 85.0,
            'performance_acceptable': success_rate >= 80.0,
            
            # Key performance indicators
            'processing_speed_acceptable': self.performance_data.get('processing_speed_tests', {}).get('status') == 'PASSED',
            'ui_responsive': self.performance_data.get('ui_response_tests', {}).get('status') == 'PASSED',
            'concurrent_capable': self.performance_data.get('concurrent_processing_tests', {}).get('status') == 'PASSED',
            'resource_efficient': self.performance_data.get('resource_utilization_tests', {}).get('status') == 'PASSED',
            'load_resilient': self.performance_data.get('load_tests', {}).get('status') == 'PASSED',
            'stress_tolerant': self.performance_data.get('stress_tests', {}).get('status') == 'PASSED',
            'benchmarks_passed': self.performance_data.get('benchmark_results', {}).get('status') == 'PASSED'
        }
        
        # Add system resource summary
        if self.system_metrics['cpu_usage'] and self.system_metrics['memory_usage']:
            performance_summary['resource_summary'] = {
                'peak_cpu_usage': max(self.system_metrics['cpu_usage']),
                'average_cpu_usage': statistics.mean(self.system_metrics['cpu_usage']),
                'peak_memory_usage': max(self.system_metrics['memory_usage']),
                'average_memory_usage': statistics.mean(self.system_metrics['memory_usage']),
                'monitoring_duration': len(self.system_metrics['cpu_usage'])
            }
        
        self.performance_data['performance_summary'] = performance_summary
        self.performance_data['overall_status'] = overall_status
    
    async def _generate_performance_report(self):
        """Generate comprehensive performance report."""
        logger.info("📋 Generating performance report...")
        
        # Create performance report
        report_path = Path(__file__).parent / f"performance_validation_report_{int(time.time())}.json"
        
        # Enhanced report data
        report_data = {
            **self.performance_data,
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'validator_version': '1.0.0',
                'test_scope': 'Comprehensive Performance Validation',
                'performance_targets': {
                    'max_processing_time': PERFORMANCE_CONFIG['max_processing_time'],
                    'ui_response_threshold': PERFORMANCE_CONFIG['ui_response_threshold'],
                    'cpu_threshold': PERFORMANCE_CONFIG['cpu_threshold'],
                    'memory_threshold': PERFORMANCE_CONFIG['memory_threshold']
                }
            },
            'recommendations': self._generate_performance_recommendations(),
            'optimization_suggestions': self._generate_optimization_suggestions()
        }
        
        # Write report to file
        with open(report_path, 'w') as f:
            json.dump(report_data, f, indent=2, default=str)
        
        logger.info(f"📄 Performance validation report saved: {report_path}")
        
        # Print performance summary
        self._print_performance_summary()
    
    def _calculate_performance_rating(self, actual_time: float, target_time: float) -> str:
        """Calculate performance rating based on actual vs target time."""
        if actual_time <= target_time * 0.5:
            return 'excellent'
        elif actual_time <= target_time * 0.75:
            return 'good'
        elif actual_time <= target_time:
            return 'acceptable'
        else:
            return 'poor'
    
    def _calculate_resource_efficiency(self, cpu_usage: float, memory_usage: float) -> str:
        """Calculate resource efficiency rating."""
        efficiency_score = ((100 - cpu_usage) + (100 - memory_usage)) / 2
        
        if efficiency_score >= 50:
            return 'excellent'
        elif efficiency_score >= 30:
            return 'good'
        elif efficiency_score >= 20:
            return 'acceptable'
        else:
            return 'poor'
    
    def _generate_performance_recommendations(self) -> List[str]:
        """Generate performance-specific recommendations."""
        recommendations = []
        
        # Analyze results and generate recommendations
        if self.performance_data.get('processing_speed_tests', {}).get('status') != 'PASSED':
            recommendations.append("Optimize video processing algorithms and AI model inference speeds")
        
        if self.performance_data.get('ui_response_tests', {}).get('status') != 'PASSED':
            recommendations.append("Improve UI responsiveness - implement caching and optimize database queries")
        
        if self.performance_data.get('concurrent_processing_tests', {}).get('status') != 'PASSED':
            recommendations.append("Enhance concurrent processing capabilities - consider thread pool optimization")
        
        if self.performance_data.get('resource_utilization_tests', {}).get('status') != 'PASSED':
            recommendations.append("Optimize resource utilization - review memory usage and CPU efficiency")
        
        if self.performance_data.get('load_tests', {}).get('status') != 'PASSED':
            recommendations.append("Improve load handling - implement better queuing and load balancing")
        
        if self.performance_data.get('stress_tests', {}).get('status') != 'PASSED':
            recommendations.append("Enhance stress tolerance - implement circuit breakers and graceful degradation")
        
        if not recommendations:
            recommendations.append("Performance is excellent - system ready for production deployment")
        
        return recommendations
    
    def _generate_optimization_suggestions(self) -> List[str]:
        """Generate specific optimization suggestions."""
        suggestions = []
        
        # Add optimization suggestions based on performance data
        summary = self.performance_data.get('performance_summary', {})
        
        if summary.get('resource_summary'):
            resource = summary['resource_summary']
            if resource['peak_cpu_usage'] > 80:
                suggestions.append("Consider CPU optimization - peak usage exceeded 80%")
            if resource['peak_memory_usage'] > 80:
                suggestions.append("Consider memory optimization - peak usage exceeded 80%")
        
        # Add AI-specific optimizations
        suggestions.extend([
            "Implement model quantization for AI systems to reduce memory usage",
            "Enable GPU acceleration where available for faster processing",
            "Implement intelligent caching for frequently processed content",
            "Consider horizontal scaling for high-load scenarios",
            "Optimize database queries and indexing for better performance"
        ])
        
        return suggestions
    
    def _print_performance_summary(self):
        """Print performance validation summary."""
        print("\n" + "=" * 80)
        print("⚡ PERFORMANCE VALIDATION SUMMARY")
        print("=" * 80)
        
        summary = self.performance_data.get('performance_summary', {})
        
        print(f"🎯 Overall Status: {self.performance_data['overall_status']}")
        print(f"📊 Success Rate: {summary.get('success_rate', 0):.1f}%")
        print(f"⏱️  Total Duration: {self.performance_data.get('total_duration', 0):.1f} seconds")
        
        print(f"\n🚀 Performance Indicators:")
        print(f"  ⚡ Processing Speed: {'✅ Acceptable' if summary.get('processing_speed_acceptable') else '❌ Issues'}")
        print(f"  💻 UI Responsive: {'✅ Yes' if summary.get('ui_responsive') else '❌ No'}")
        print(f"  🔄 Concurrent Capable: {'✅ Yes' if summary.get('concurrent_capable') else '❌ No'}")
        print(f"  📊 Resource Efficient: {'✅ Yes' if summary.get('resource_efficient') else '❌ No'}")
        print(f"  🚀 Load Resilient: {'✅ Yes' if summary.get('load_resilient') else '❌ No'}")
        print(f"  💥 Stress Tolerant: {'✅ Yes' if summary.get('stress_tolerant') else '❌ No'}")
        
        if summary.get('resource_summary'):
            resource = summary['resource_summary']
            print(f"\n📊 Resource Usage:")
            print(f"  CPU: Peak {resource['peak_cpu_usage']:.1f}%, Avg {resource['average_cpu_usage']:.1f}%")
            print(f"  Memory: Peak {resource['peak_memory_usage']:.1f}%, Avg {resource['average_memory_usage']:.1f}%")
        
        print(f"\n🏭 Production Readiness:")
        print(f"  Ready for Production: {'YES' if summary.get('production_ready') else 'NO'}")
        print(f"  Performance Acceptable: {'YES' if summary.get('performance_acceptable') else 'NO'}")
        
        print("\n" + "=" * 80)


# Test execution function
async def run_performance_validation():
    """Run the performance validation suite."""
    validator = PerformanceValidator()
    return await validator.run_performance_validation()


if __name__ == "__main__":
    # Run performance validation
    results = asyncio.run(run_performance_validation())
    
    # Print final results
    print(f"\n🎉 Performance Validation Completed!")
    print(f"Overall Status: {results['overall_status']}")
    print(f"Success Rate: {results.get('performance_summary', {}).get('success_rate', 0):.1f}%")