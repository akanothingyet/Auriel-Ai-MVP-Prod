"""
Performance Benchmark Validation for Video Processing Pipeline
Terminal 3 Testing Framework - Performance Validation
====================================================

Focused performance benchmarking for video processing pipeline components.
"""

import asyncio
import logging
import json
import time
import tempfile
import shutil
import os
import sys
import threading
import concurrent.futures
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import psutil
import gc

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PerformanceBenchmark:
    """Performance benchmark result container."""
    
    def __init__(self, test_name: str):
        self.test_name = test_name
        self.success = False
        self.execution_time = 0.0
        self.error_message = None
        self.performance_metrics = {}
        self.resource_usage = {}
        self.benchmark_results = {}


class VideoProcessingPerformanceBenchmark:
    """Performance benchmark validator for video processing pipeline."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.benchmark_results: List[PerformanceBenchmark] = []
        self.temp_dir = None
        
        # Performance targets (in seconds)
        self.performance_targets = {
            'ai_system_initialization': 30.0,
            'ai_system_processing': 10.0,
            'memory_usage_limit': 1024,  # MB
            'cpu_usage_limit': 80.0,  # percentage
            'concurrent_processing': 3,  # simultaneous operations
        }
    
    def setup_benchmark_environment(self):
        """Set up benchmark environment."""
        self.logger.info("⚡ Setting up performance benchmark environment...")
        
        # Create temporary directory
        self.temp_dir = tempfile.mkdtemp(prefix="performance_benchmark_")
        self.logger.info(f"📁 Benchmark directory: {self.temp_dir}")
        
        # Create test files
        test_files = []
        for i in range(5):
            file_path = os.path.join(self.temp_dir, f"benchmark_video_{i}.mp4")
            with open(file_path, 'w') as f:
                f.write(f"Benchmark video content {i}\nDuration: {15 + i*5}s")
            test_files.append(file_path)
        
        self.test_files = test_files
        self.logger.info(f"📹 Created {len(test_files)} benchmark test files")
    
    def teardown_benchmark_environment(self):
        """Clean up benchmark environment."""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
            self.logger.info("🧹 Benchmark environment cleaned up")
    
    def measure_resource_usage(self, duration: float = 1.0) -> Dict[str, Any]:
        """Measure system resource usage."""
        try:
            process = psutil.Process()
            
            # Measure over the specified duration
            cpu_percent = process.cpu_percent(interval=duration)
            memory_info = process.memory_info()
            
            system_cpu = psutil.cpu_percent(interval=0.1)
            system_memory = psutil.virtual_memory()
            
            return {
                'process_cpu_percent': cpu_percent,
                'process_memory_mb': memory_info.rss / 1024 / 1024,
                'process_memory_vms_mb': memory_info.vms / 1024 / 1024,
                'system_cpu_percent': system_cpu,
                'system_memory_percent': system_memory.percent,
                'system_memory_available_mb': system_memory.available / 1024 / 1024
            }
        except Exception as e:
            return {'error': str(e)}
    
    async def benchmark_ai_orchestrator_initialization(self) -> PerformanceBenchmark:
        """Benchmark 1: AI Orchestrator Initialization Performance."""
        benchmark = PerformanceBenchmark("AI Orchestrator Initialization")
        start_time = time.time()
        
        try:
            self.logger.info("⚡ Benchmarking AI orchestrator initialization...")
            
            # Measure resource usage before initialization
            initial_resources = self.measure_resource_usage(0.1)
            
            # Initialize AI orchestrator with timing
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            init_start = time.time()
            ai_engine = AIOrchestrationEngine()
            init_time = time.time() - init_start
            
            # Measure resource usage after initialization
            final_resources = self.measure_resource_usage(0.1)
            
            # Get system status and performance metrics
            system_status = ai_engine.get_system_status()
            performance_metrics = ai_engine.get_performance_metrics()
            
            # Calculate resource deltas
            memory_delta = final_resources.get('process_memory_mb', 0) - initial_resources.get('process_memory_mb', 0)
            
            benchmark.performance_metrics = {
                'initialization_time': init_time,
                'systems_initialized': len(system_status),
                'systems_available': performance_metrics.get('available_systems', 0),
                'availability_percentage': performance_metrics.get('availability_percentage', 0),
                'memory_used_mb': memory_delta,
                'average_performance_score': performance_metrics.get('average_performance_score', 0),
            }
            
            benchmark.resource_usage = {
                'initial': initial_resources,
                'final': final_resources,
                'memory_delta_mb': memory_delta
            }
            
            # Benchmark results
            benchmark.benchmark_results = {
                'init_time_within_target': init_time <= self.performance_targets['ai_system_initialization'],
                'memory_usage_acceptable': memory_delta <= self.performance_targets['memory_usage_limit'],
                'availability_acceptable': performance_metrics.get('availability_percentage', 0) >= 80.0,
                'performance_score_acceptable': performance_metrics.get('average_performance_score', 0) >= 0.7
            }
            
            # Success criteria
            benchmark.success = all(benchmark.benchmark_results.values())
            
            if benchmark.success:
                self.logger.info(f"✅ AI orchestrator initialization benchmark passed - {init_time:.2f}s, {memory_delta:.1f}MB")
            else:
                self.logger.warning(f"⚠️ AI orchestrator initialization benchmark issues - {init_time:.2f}s, {memory_delta:.1f}MB")
            
            # Cleanup
            try:
                ai_engine.cleanup()
                # Force garbage collection
                gc.collect()
            except Exception as cleanup_error:
                self.logger.warning(f"Warning during cleanup: {cleanup_error}")
                
        except Exception as e:
            benchmark.error_message = str(e)
            self.logger.error(f"❌ AI orchestrator initialization benchmark failed: {e}")
        
        benchmark.execution_time = time.time() - start_time
        return benchmark
    
    async def benchmark_ai_processing_performance(self) -> PerformanceBenchmark:
        """Benchmark 2: AI Processing Performance."""
        benchmark = PerformanceBenchmark("AI Processing Performance")
        start_time = time.time()
        
        try:
            self.logger.info("⚡ Benchmarking AI processing performance...")
            
            # Initialize AI orchestrator
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine, ProcessingRequest, ProcessingPriority, AISystemType
            ai_engine = AIOrchestrationEngine()
            
            processing_times = []
            memory_usage = []
            
            # Test processing with multiple files
            for i, test_file in enumerate(self.test_files[:3]):  # Test first 3 files
                # Measure resources before processing
                pre_resources = self.measure_resource_usage(0.1)
                
                # Create processing request
                processing_request = ProcessingRequest(
                    request_id=f"benchmark_request_{i}",
                    video_path=test_file,
                    platform_target='tiktok',
                    priority=ProcessingPriority.HIGH,
                    systems_required=[
                        AISystemType.INTAKE,
                        AISystemType.CLIP_SELECTION,
                        AISystemType.QUALITY_PREDICTION
                    ],
                    user_preferences={'user_id': f'benchmark_user_{i}'},
                    processing_config={'benchmark': True},
                    timestamp=datetime.now()
                )
                
                # Process video with timing
                process_start = time.time()
                processing_result = await ai_engine.process_video(processing_request)
                process_time = time.time() - process_start
                
                # Measure resources after processing
                post_resources = self.measure_resource_usage(0.1)
                
                processing_times.append(process_time)
                memory_usage.append(post_resources.get('process_memory_mb', 0) - pre_resources.get('process_memory_mb', 0))
                
                self.logger.info(f"   File {i+1}: {process_time:.2f}s, Success: {processing_result.success}")
            
            # Calculate performance metrics
            avg_processing_time = sum(processing_times) / len(processing_times) if processing_times else 0
            max_processing_time = max(processing_times) if processing_times else 0
            avg_memory_delta = sum(memory_usage) / len(memory_usage) if memory_usage else 0
            
            benchmark.performance_metrics = {
                'average_processing_time': avg_processing_time,
                'max_processing_time': max_processing_time,
                'min_processing_time': min(processing_times) if processing_times else 0,
                'total_files_processed': len(processing_times),
                'average_memory_delta_mb': avg_memory_delta,
                'processing_times': processing_times,
                'memory_usage_deltas': memory_usage
            }
            
            benchmark.benchmark_results = {
                'avg_time_within_target': avg_processing_time <= self.performance_targets['ai_system_processing'],
                'max_time_within_target': max_processing_time <= self.performance_targets['ai_system_processing'] * 1.5,
                'memory_usage_acceptable': avg_memory_delta <= self.performance_targets['memory_usage_limit'] / 2,
                'all_files_processed': len(processing_times) == 3
            }
            
            # Success criteria
            benchmark.success = all(benchmark.benchmark_results.values())
            
            if benchmark.success:
                self.logger.info(f"✅ AI processing performance benchmark passed - Avg: {avg_processing_time:.2f}s")
            else:
                self.logger.warning(f"⚠️ AI processing performance benchmark issues - Avg: {avg_processing_time:.2f}s")
            
            # Cleanup
            ai_engine.cleanup()
            gc.collect()
                
        except Exception as e:
            benchmark.error_message = str(e)
            self.logger.error(f"❌ AI processing performance benchmark failed: {e}")
        
        benchmark.execution_time = time.time() - start_time
        return benchmark
    
    async def benchmark_concurrent_processing(self) -> PerformanceBenchmark:
        """Benchmark 3: Concurrent Processing Performance."""
        benchmark = PerformanceBenchmark("Concurrent Processing")
        start_time = time.time()
        
        try:
            self.logger.info("⚡ Benchmarking concurrent processing performance...")
            
            # Measure initial resources
            initial_resources = self.measure_resource_usage(0.1)
            
            # Create concurrent processing tasks
            async def process_file_concurrent(file_path: str, task_id: int):
                from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine, ProcessingRequest, ProcessingPriority, AISystemType
                
                ai_engine = AIOrchestrationEngine()
                
                try:
                    processing_request = ProcessingRequest(
                        request_id=f"concurrent_benchmark_{task_id}",
                        video_path=file_path,
                        platform_target='tiktok',
                        priority=ProcessingPriority.MEDIUM,
                        systems_required=[AISystemType.INTAKE, AISystemType.QUALITY_PREDICTION],
                        user_preferences={'user_id': f'concurrent_user_{task_id}'},
                        processing_config={'concurrent_benchmark': True},
                        timestamp=datetime.now()
                    )
                    
                    task_start = time.time()
                    result = await ai_engine.process_video(processing_request)
                    task_time = time.time() - task_start
                    
                    return {
                        'task_id': task_id,
                        'processing_time': task_time,
                        'success': result.success,
                        'file_path': file_path
                    }
                finally:
                    ai_engine.cleanup()
            
            # Execute concurrent tasks
            concurrent_tasks = []
            for i, file_path in enumerate(self.test_files[:self.performance_targets['concurrent_processing']]):
                task = process_file_concurrent(file_path, i)
                concurrent_tasks.append(task)
            
            concurrent_start = time.time()
            concurrent_results = await asyncio.gather(*concurrent_tasks, return_exceptions=True)
            concurrent_time = time.time() - concurrent_start
            
            # Measure final resources
            final_resources = self.measure_resource_usage(0.1)
            
            # Analyze results
            successful_tasks = []
            failed_tasks = []
            
            for result in concurrent_results:
                if isinstance(result, Exception):
                    failed_tasks.append({'error': str(result)})
                else:
                    if result.get('success', False):
                        successful_tasks.append(result)
                    else:
                        failed_tasks.append(result)
            
            # Calculate metrics
            success_rate = len(successful_tasks) / len(concurrent_tasks) if concurrent_tasks else 0
            avg_task_time = sum(task['processing_time'] for task in successful_tasks) / len(successful_tasks) if successful_tasks else 0
            memory_delta = final_resources.get('process_memory_mb', 0) - initial_resources.get('process_memory_mb', 0)
            
            benchmark.performance_metrics = {
                'concurrent_processing_time': concurrent_time,
                'total_tasks': len(concurrent_tasks),
                'successful_tasks': len(successful_tasks),
                'failed_tasks': len(failed_tasks),
                'success_rate': success_rate,
                'average_task_time': avg_task_time,
                'memory_delta_mb': memory_delta
            }
            
            benchmark.resource_usage = {
                'initial': initial_resources,
                'final': final_resources,
                'memory_delta_mb': memory_delta
            }
            
            benchmark.benchmark_results = {
                'success_rate_acceptable': success_rate >= 0.8,
                'concurrent_time_acceptable': concurrent_time <= self.performance_targets['ai_system_processing'] * 2,
                'avg_task_time_acceptable': avg_task_time <= self.performance_targets['ai_system_processing'],
                'memory_usage_acceptable': memory_delta <= self.performance_targets['memory_usage_limit']
            }
            
            # Success criteria
            benchmark.success = all(benchmark.benchmark_results.values())
            
            if benchmark.success:
                self.logger.info(f"✅ Concurrent processing benchmark passed - {len(successful_tasks)}/{len(concurrent_tasks)} succeeded")
            else:
                self.logger.warning(f"⚠️ Concurrent processing benchmark issues - {len(successful_tasks)}/{len(concurrent_tasks)} succeeded")
            
            # Force cleanup
            gc.collect()
                
        except Exception as e:
            benchmark.error_message = str(e)
            self.logger.error(f"❌ Concurrent processing benchmark failed: {e}")
        
        benchmark.execution_time = time.time() - start_time
        return benchmark
    
    async def benchmark_memory_efficiency(self) -> PerformanceBenchmark:
        """Benchmark 4: Memory Efficiency."""
        benchmark = PerformanceBenchmark("Memory Efficiency")
        start_time = time.time()
        
        try:
            self.logger.info("⚡ Benchmarking memory efficiency...")
            
            # Force garbage collection before starting
            gc.collect()
            initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
            
            # Initialize and run multiple AI processing cycles
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            memory_measurements = []
            ai_engine = AIOrchestrationEngine()
            
            for cycle in range(3):  # Run 3 cycles
                cycle_start_memory = psutil.Process().memory_info().rss / 1024 / 1024
                
                # Simulate processing workload
                system_status = ai_engine.get_system_status()
                performance_metrics = ai_engine.get_performance_metrics()
                
                # Force garbage collection
                gc.collect()
                
                cycle_end_memory = psutil.Process().memory_info().rss / 1024 / 1024
                memory_measurements.append({
                    'cycle': cycle,
                    'start_memory_mb': cycle_start_memory,
                    'end_memory_mb': cycle_end_memory,
                    'delta_mb': cycle_end_memory - cycle_start_memory
                })
                
                self.logger.info(f"   Cycle {cycle+1}: {cycle_end_memory:.1f}MB ({cycle_end_memory - cycle_start_memory:+.1f}MB)")
            
            # Final memory measurement
            ai_engine.cleanup()
            gc.collect()
            final_memory = psutil.Process().memory_info().rss / 1024 / 1024
            
            total_memory_delta = final_memory - initial_memory
            max_memory_used = max(m['end_memory_mb'] for m in memory_measurements)
            avg_cycle_delta = sum(m['delta_mb'] for m in memory_measurements) / len(memory_measurements)
            
            benchmark.performance_metrics = {
                'initial_memory_mb': initial_memory,
                'final_memory_mb': final_memory,
                'total_memory_delta_mb': total_memory_delta,
                'max_memory_used_mb': max_memory_used,
                'average_cycle_delta_mb': avg_cycle_delta,
                'memory_measurements': memory_measurements
            }
            
            benchmark.benchmark_results = {
                'total_memory_acceptable': abs(total_memory_delta) <= self.performance_targets['memory_usage_limit'] / 2,
                'max_memory_acceptable': max_memory_used <= initial_memory + self.performance_targets['memory_usage_limit'],
                'avg_cycle_delta_acceptable': abs(avg_cycle_delta) <= 50,  # Less than 50MB per cycle
                'memory_stable': abs(total_memory_delta) <= 100  # Total delta less than 100MB
            }
            
            # Success criteria
            benchmark.success = all(benchmark.benchmark_results.values())
            
            if benchmark.success:
                self.logger.info(f"✅ Memory efficiency benchmark passed - Delta: {total_memory_delta:+.1f}MB")
            else:
                self.logger.warning(f"⚠️ Memory efficiency benchmark issues - Delta: {total_memory_delta:+.1f}MB")
                
        except Exception as e:
            benchmark.error_message = str(e)
            self.logger.error(f"❌ Memory efficiency benchmark failed: {e}")
        
        benchmark.execution_time = time.time() - start_time
        return benchmark
    
    async def run_performance_benchmarks(self) -> Dict[str, Any]:
        """Run all performance benchmarks."""
        self.logger.info("🚀 Starting Video Processing Performance Benchmarks")
        self.logger.info("=" * 80)
        
        self.setup_benchmark_environment()
        
        try:
            # Run benchmark tests
            benchmark_tests = [
                self.benchmark_ai_orchestrator_initialization(),
                self.benchmark_ai_processing_performance(),
                self.benchmark_concurrent_processing(),
                self.benchmark_memory_efficiency()
            ]
            
            # Execute benchmarks
            self.benchmark_results = await asyncio.gather(*benchmark_tests, return_exceptions=True)
            
            # Handle any exceptions
            for i, result in enumerate(self.benchmark_results):
                if isinstance(result, Exception):
                    benchmark = PerformanceBenchmark(f"Benchmark {i+1}")
                    benchmark.error_message = str(result)
                    self.benchmark_results[i] = benchmark
            
        finally:
            self.teardown_benchmark_environment()
        
        return self._generate_benchmark_report()
    
    def _generate_benchmark_report(self) -> Dict[str, Any]:
        """Generate performance benchmark report."""
        total_benchmarks = len(self.benchmark_results)
        passed_benchmarks = sum(1 for benchmark in self.benchmark_results if benchmark.success)
        total_time = sum(benchmark.execution_time for benchmark in self.benchmark_results)
        
        success_rate = (passed_benchmarks / total_benchmarks) * 100 if total_benchmarks > 0 else 0
        
        self.logger.info("=" * 80)
        self.logger.info("🏁 Performance Benchmark Results:")
        self.logger.info("=" * 80)
        
        for benchmark in self.benchmark_results:
            status = "✅ PASS" if benchmark.success else "❌ FAIL"
            time_str = f"({benchmark.execution_time:.2f}s)"
            self.logger.info(f"  {benchmark.test_name:30} : {status} {time_str}")
            
            if not benchmark.success and benchmark.error_message:
                self.logger.info(f"    └─ Error: {benchmark.error_message}")
        
        self.logger.info("=" * 80)
        self.logger.info(f"📊 Benchmark Summary:")
        self.logger.info(f"   Benchmarks Passed: {passed_benchmarks}/{total_benchmarks}")
        self.logger.info(f"   Success Rate: {success_rate:.1f}%")
        self.logger.info(f"   Total Time: {total_time:.2f}s")
        
        # Performance metrics summary
        self.logger.info("⚡ Performance Metrics Summary:")
        for benchmark in self.benchmark_results:
            if benchmark.performance_metrics:
                self.logger.info(f"   {benchmark.test_name}:")
                for metric, value in list(benchmark.performance_metrics.items())[:5]:  # Show first 5 metrics
                    if isinstance(value, (int, float)) and not isinstance(value, bool):
                        self.logger.info(f"     {metric}: {value:.2f}")
        
        # Determine overall status
        if success_rate >= 90:
            status = "🎉 EXCELLENT - Performance targets met!"
        elif success_rate >= 75:
            status = "✅ GOOD - Performance mostly acceptable"
        elif success_rate >= 50:
            status = "⚠️ FAIR - Performance needs improvement"
        else:
            status = "❌ POOR - Performance targets not met"
        
        self.logger.info(f"{status}")
        
        return {
            'overall_status': status,
            'success_rate': success_rate,
            'total_benchmarks': total_benchmarks,
            'passed_benchmarks': passed_benchmarks,
            'total_execution_time': total_time,
            'performance_targets': self.performance_targets,
            'benchmark_details': {
                benchmark.test_name: {
                    'success': benchmark.success,
                    'execution_time': benchmark.execution_time,
                    'error_message': benchmark.error_message,
                    'performance_metrics': benchmark.performance_metrics,
                    'resource_usage': benchmark.resource_usage,
                    'benchmark_results': benchmark.benchmark_results
                }
                for benchmark in self.benchmark_results
            }
        }


async def main():
    """Main benchmark runner."""
    benchmark_validator = VideoProcessingPerformanceBenchmark()
    results = await benchmark_validator.run_performance_benchmarks()
    
    # Save results to file
    results_file = PROJECT_ROOT / f"performance_benchmark_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    logger.info(f"📁 Detailed benchmark results saved to: {results_file}")
    
    # Exit with appropriate code
    success_rate = results['success_rate']
    return 0 if success_rate >= 75 else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)