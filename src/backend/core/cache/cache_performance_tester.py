"""
Cache Performance Testing System
===============================

Comprehensive performance testing framework for cache systems including
load testing, stress testing, and performance benchmarking.
"""

import logging
import asyncio
import time
import threading
from typing import Dict, List, Optional, Any, Callable, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json
import statistics
import random
import string
from concurrent.futures import ThreadPoolExecutor, as_completed
import traceback

logger = logging.getLogger(__name__)


class TestType(Enum):
    """Types of cache performance tests"""
    LOAD_TEST = "load_test"           # Normal load simulation
    STRESS_TEST = "stress_test"       # Beyond normal capacity
    SPIKE_TEST = "spike_test"         # Sudden traffic spikes
    ENDURANCE_TEST = "endurance_test" # Long-running stability
    WARMUP_TEST = "warmup_test"       # Cache warming performance


class TestPhase(Enum):
    """Test execution phases"""
    PREPARING = "preparing"
    WARMING_UP = "warming_up"
    RUNNING = "running"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class TestConfiguration:
    """Configuration for a performance test"""
    test_name: str
    test_type: TestType
    duration_seconds: int
    concurrent_users: int
    requests_per_second: int = 0  # 0 = unlimited
    warmup_duration: int = 30
    cooldown_duration: int = 10
    test_data_size: int = 1000  # Number of test items
    cache_key_prefix: str = "test_"
    test_operations: List[str] = field(default_factory=lambda: ['get', 'set', 'delete'])
    operation_weights: Dict[str, float] = field(default_factory=lambda: {'get': 0.7, 'set': 0.2, 'delete': 0.1})


@dataclass
class TestResult:
    """Results from a performance test"""
    test_name: str
    test_type: TestType
    start_time: datetime
    end_time: datetime
    duration_seconds: float
    total_operations: int
    successful_operations: int
    failed_operations: int
    operations_per_second: float
    average_response_time: float
    min_response_time: float
    max_response_time: float
    p95_response_time: float
    p99_response_time: float
    error_rate: float
    cache_hit_rate: float
    memory_usage_mb: float
    cpu_usage_percent: float
    detailed_metrics: Dict[str, Any] = field(default_factory=dict)


class CachePerformanceTester:
    """
    Comprehensive cache performance testing system with support for
    various test scenarios and detailed performance analysis.
    """
    
    def __init__(self, cache_orchestrator):
        self.cache_orchestrator = cache_orchestrator
        
        # Test execution
        self.executor = ThreadPoolExecutor(max_workers=50, thread_name_prefix="cache-perf-test")
        
        # Test state
        self.current_test = None
        self.test_phase = TestPhase.PREPARING
        self.test_start_time = None
        self.test_data = {}
        
        # Results tracking
        self.operation_times = []
        self.operation_results = []
        self.performance_snapshots = []
        
        # System monitoring
        self.monitor_thread = None
        self.monitoring_active = False
        
        logger.info("Cache performance tester initialized")
    
    async def run_performance_test(self, config: TestConfiguration) -> TestResult:
        """Run a comprehensive performance test"""
        logger.info(f"Starting performance test: {config.test_name}")
        
        self.current_test = config
        self.test_start_time = datetime.now()
        
        # Clear previous results
        self.operation_times.clear()
        self.operation_results.clear()
        self.performance_snapshots.clear()
        
        try:
            # Phase 1: Preparation
            self.test_phase = TestPhase.PREPARING
            await self._prepare_test(config)
            
            # Phase 2: Warmup
            self.test_phase = TestPhase.WARMING_UP
            await self._warmup_phase(config)
            
            # Phase 3: Main test
            self.test_phase = TestPhase.RUNNING
            await self._run_main_test(config)
            
            # Phase 4: Analysis
            self.test_phase = TestPhase.ANALYZING
            result = await self._analyze_results(config)
            
            self.test_phase = TestPhase.COMPLETED
            logger.info(f"Performance test completed: {config.test_name}")
            
            return result
            
        except Exception as e:
            self.test_phase = TestPhase.FAILED
            logger.error(f"Performance test failed: {e}")
            logger.error(traceback.format_exc())
            raise
        
        finally:
            # Cleanup
            await self._cleanup_test(config)
    
    async def _prepare_test(self, config: TestConfiguration):
        """Prepare test environment and data"""
        logger.info(f"Preparing test: {config.test_name}")
        
        # Generate test data
        self.test_data = {}
        for i in range(config.test_data_size):
            key = f"{config.cache_key_prefix}item_{i}"
            value = self._generate_test_value(i)
            self.test_data[key] = value
        
        # Pre-populate cache if needed
        if config.test_type in [TestType.LOAD_TEST, TestType.SPIKE_TEST]:
            # Pre-populate 30% of test data for realistic cache hit rates
            populate_count = int(config.test_data_size * 0.3)
            populate_items = list(self.test_data.items())[:populate_count]
            
            logger.info(f"Pre-populating cache with {populate_count} items")
            
            for key, value in populate_items:
                try:
                    await asyncio.to_thread(
                        self.cache_orchestrator.redis_cache.set,
                        key, json.dumps(value), ex=3600
                    )
                except Exception as e:
                    logger.warning(f"Failed to pre-populate {key}: {e}")
        
        logger.info("Test preparation completed")
    
    async def _warmup_phase(self, config: TestConfiguration):
        """Execute warmup phase to stabilize cache performance"""
        if config.warmup_duration <= 0:
            return
        
        logger.info(f"Starting warmup phase ({config.warmup_duration}s)")
        
        # Start system monitoring
        self._start_monitoring()
        
        # Run warmup operations
        warmup_end_time = time.time() + config.warmup_duration
        warmup_operations = 0
        
        # Use fewer concurrent operations during warmup
        warmup_concurrency = max(1, config.concurrent_users // 4)
        
        while time.time() < warmup_end_time:
            # Submit warmup operations
            futures = []
            for _ in range(warmup_concurrency):
                future = self.executor.submit(self._execute_warmup_operation, config)
                futures.append(future)
            
            # Wait for completion
            for future in as_completed(futures, timeout=10):
                try:
                    future.result()
                    warmup_operations += 1
                except Exception as e:
                    logger.debug(f"Warmup operation failed: {e}")
            
            # Brief pause to avoid overwhelming the system
            await asyncio.sleep(0.1)
        
        logger.info(f"Warmup completed: {warmup_operations} operations")
        
        # Clear warmup data from results
        self.operation_times.clear()
        self.operation_results.clear()
    
    async def _run_main_test(self, config: TestConfiguration):
        """Execute the main performance test"""
        logger.info(f"Running main test phase ({config.duration_seconds}s)")
        
        test_end_time = time.time() + config.duration_seconds
        operation_count = 0
        
        # Calculate operation timing if rate limiting is enabled
        if config.requests_per_second > 0:
            operation_interval = 1.0 / config.requests_per_second
        else:
            operation_interval = 0
        
        # Execute test based on type
        if config.test_type == TestType.SPIKE_TEST:
            await self._run_spike_test(config, test_end_time)
        elif config.test_type == TestType.ENDURANCE_TEST:
            await self._run_endurance_test(config, test_end_time)
        else:
            await self._run_standard_test(config, test_end_time, operation_interval)
        
        logger.info(f"Main test phase completed: {len(self.operation_results)} operations")
    
    async def _run_standard_test(self, config: TestConfiguration, end_time: float, operation_interval: float):
        """Run standard load/stress test"""
        while time.time() < end_time:
            # Submit batch of concurrent operations
            futures = []
            for _ in range(config.concurrent_users):
                future = self.executor.submit(self._execute_test_operation, config)
                futures.append(future)
            
            # Wait for completion
            for future in as_completed(futures, timeout=30):
                try:
                    future.result()
                except Exception as e:
                    logger.debug(f"Test operation failed: {e}")
            
            # Rate limiting if configured
            if operation_interval > 0:
                await asyncio.sleep(operation_interval)
            else:
                # Brief pause to prevent overwhelming
                await asyncio.sleep(0.001)
    
    async def _run_spike_test(self, config: TestConfiguration, end_time: float):
        """Run spike test with sudden traffic increases"""
        logger.info("Running spike test pattern")
        
        # Spike pattern: normal -> spike -> normal -> spike
        spike_duration = config.duration_seconds // 6  # Each phase is 1/6 of total time
        phases = [
            ('normal', config.concurrent_users),
            ('spike', config.concurrent_users * 5),
            ('normal', config.concurrent_users),
            ('spike', config.concurrent_users * 10),
            ('normal', config.concurrent_users),
            ('recovery', config.concurrent_users // 2)
        ]
        
        for phase_name, concurrency in phases:
            phase_end = min(time.time() + spike_duration, end_time)
            logger.info(f"Spike test phase: {phase_name} (concurrency: {concurrency})")
            
            while time.time() < phase_end:
                # Submit operations for this phase
                futures = []
                for _ in range(concurrency):
                    future = self.executor.submit(self._execute_test_operation, config)
                    futures.append(future)
                
                # Wait for completion
                for future in as_completed(futures, timeout=10):
                    try:
                        future.result()
                    except Exception as e:
                        logger.debug(f"Spike test operation failed: {e}")
                
                await asyncio.sleep(0.01)  # Brief pause
    
    async def _run_endurance_test(self, config: TestConfiguration, end_time: float):
        """Run endurance test with consistent load"""
        logger.info("Running endurance test with consistent load")
        
        # Consistent moderate load for duration
        moderate_concurrency = max(1, config.concurrent_users // 2)
        
        while time.time() < end_time:
            # Submit consistent batch
            futures = []
            for _ in range(moderate_concurrency):
                future = self.executor.submit(self._execute_test_operation, config)
                futures.append(future)
            
            # Wait for completion
            for future in as_completed(futures, timeout=20):
                try:
                    future.result()
                except Exception as e:
                    logger.debug(f"Endurance test operation failed: {e}")
            
            # Longer pause for endurance testing
            await asyncio.sleep(0.1)
    
    def _execute_warmup_operation(self, config: TestConfiguration) -> Dict[str, Any]:
        """Execute a single warmup operation"""
        operation = random.choices(
            list(config.operation_weights.keys()),
            weights=list(config.operation_weights.values())
        )[0]
        
        key = random.choice(list(self.test_data.keys()))
        value = self.test_data[key]
        
        start_time = time.time()
        success = True
        error_msg = None
        
        try:
            if operation == 'get':
                result = self.cache_orchestrator.redis_cache.get(key)
            elif operation == 'set':
                self.cache_orchestrator.redis_cache.set(key, json.dumps(value), ex=3600)
            elif operation == 'delete':
                self.cache_orchestrator.redis_cache.delete(key)
            else:
                raise ValueError(f"Unknown operation: {operation}")
                
        except Exception as e:
            success = False
            error_msg = str(e)
        
        end_time = time.time()
        response_time = (end_time - start_time) * 1000  # Convert to milliseconds
        
        return {
            'operation': operation,
            'key': key,
            'response_time': response_time,
            'success': success,
            'error': error_msg,
            'timestamp': datetime.now()
        }
    
    def _execute_test_operation(self, config: TestConfiguration) -> Dict[str, Any]:
        """Execute a single test operation and record metrics"""
        operation = random.choices(
            list(config.operation_weights.keys()),
            weights=list(config.operation_weights.values())
        )[0]
        
        key = random.choice(list(self.test_data.keys()))
        value = self.test_data[key]
        
        start_time = time.time()
        success = True
        error_msg = None
        cache_hit = False
        
        try:
            if operation == 'get':
                result = self.cache_orchestrator.redis_cache.get(key)
                cache_hit = result is not None
            elif operation == 'set':
                self.cache_orchestrator.redis_cache.set(key, json.dumps(value), ex=3600)
            elif operation == 'delete':
                self.cache_orchestrator.redis_cache.delete(key)
            else:
                raise ValueError(f"Unknown operation: {operation}")
                
        except Exception as e:
            success = False
            error_msg = str(e)
        
        end_time = time.time()
        response_time = (end_time - start_time) * 1000  # Convert to milliseconds
        
        # Record operation result
        result = {
            'operation': operation,
            'key': key,
            'response_time': response_time,
            'success': success,
            'cache_hit': cache_hit,
            'error': error_msg,
            'timestamp': datetime.now()
        }
        
        # Thread-safe recording
        self.operation_times.append(response_time)
        self.operation_results.append(result)
        
        return result
    
    def _generate_test_value(self, index: int) -> Dict[str, Any]:
        """Generate test data value"""
        return {
            'id': index,
            'name': f'test_item_{index}',
            'description': ''.join(random.choices(string.ascii_letters + string.digits, k=100)),
            'tags': [f'tag_{i}' for i in range(random.randint(1, 5))],
            'metadata': {
                'created_at': datetime.now().isoformat(),
                'category': random.choice(['video', 'audio', 'image', 'text']),
                'size': random.randint(1000, 100000),
                'priority': random.randint(1, 10)
            }
        }
    
    def _start_monitoring(self):
        """Start system monitoring during test"""
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True,
            name="cache-perf-monitor"
        )
        self.monitor_thread.start()
    
    def _stop_monitoring(self):
        """Stop system monitoring"""
        self.monitoring_active = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
    
    def _monitoring_loop(self):
        """Background monitoring loop during test"""
        while self.monitoring_active:
            try:
                # Capture performance snapshot
                snapshot = {
                    'timestamp': datetime.now(),
                    'cache_stats': self.cache_orchestrator.get_unified_cache_stats(),
                    'operations_completed': len(self.operation_results),
                    'average_response_time': statistics.mean(self.operation_times) if self.operation_times else 0
                }
                
                self.performance_snapshots.append(snapshot)
                
                # Monitor system resources if available
                try:
                    import psutil
                    process = psutil.Process()
                    snapshot['cpu_percent'] = process.cpu_percent()
                    snapshot['memory_mb'] = process.memory_info().rss / (1024 * 1024)
                except ImportError:
                    pass
                
                time.sleep(5)  # Monitor every 5 seconds
                
            except Exception as e:
                logger.debug(f"Monitoring error: {e}")
                time.sleep(5)
    
    async def _analyze_results(self, config: TestConfiguration) -> TestResult:
        """Analyze test results and generate report"""
        logger.info("Analyzing test results")
        
        # Stop monitoring
        self._stop_monitoring()
        
        if not self.operation_results:
            raise ValueError("No operation results to analyze")
        
        # Calculate basic metrics
        successful_ops = sum(1 for r in self.operation_results if r['success'])
        failed_ops = len(self.operation_results) - successful_ops
        total_ops = len(self.operation_results)
        
        # Response time metrics
        successful_times = [r['response_time'] for r in self.operation_results if r['success']]
        
        if successful_times:
            avg_response_time = statistics.mean(successful_times)
            min_response_time = min(successful_times)
            max_response_time = max(successful_times)
            p95_response_time = self._calculate_percentile(successful_times, 0.95)
            p99_response_time = self._calculate_percentile(successful_times, 0.99)
        else:
            avg_response_time = min_response_time = max_response_time = 0
            p95_response_time = p99_response_time = 0
        
        # Cache hit rate
        get_operations = [r for r in self.operation_results if r['operation'] == 'get' and r['success']]
        if get_operations:
            cache_hits = sum(1 for r in get_operations if r.get('cache_hit', False))
            cache_hit_rate = cache_hits / len(get_operations)
        else:
            cache_hit_rate = 0
        
        # Test duration
        test_duration = (datetime.now() - self.test_start_time).total_seconds()
        ops_per_second = total_ops / test_duration if test_duration > 0 else 0
        
        # Error rate
        error_rate = failed_ops / total_ops if total_ops > 0 else 0
        
        # System metrics
        memory_usage = 0
        cpu_usage = 0
        if self.performance_snapshots:
            memory_values = [s.get('memory_mb', 0) for s in self.performance_snapshots]
            cpu_values = [s.get('cpu_percent', 0) for s in self.performance_snapshots]
            memory_usage = statistics.mean(memory_values) if memory_values else 0
            cpu_usage = statistics.mean(cpu_values) if cpu_values else 0
        
        # Create result object
        result = TestResult(
            test_name=config.test_name,
            test_type=config.test_type,
            start_time=self.test_start_time,
            end_time=datetime.now(),
            duration_seconds=test_duration,
            total_operations=total_ops,
            successful_operations=successful_ops,
            failed_operations=failed_ops,
            operations_per_second=ops_per_second,
            average_response_time=avg_response_time,
            min_response_time=min_response_time,
            max_response_time=max_response_time,
            p95_response_time=p95_response_time,
            p99_response_time=p99_response_time,
            error_rate=error_rate,
            cache_hit_rate=cache_hit_rate,
            memory_usage_mb=memory_usage,
            cpu_usage_percent=cpu_usage
        )
        
        # Add detailed metrics
        result.detailed_metrics = {
            'operation_breakdown': self._analyze_operation_breakdown(),
            'response_time_distribution': self._analyze_response_time_distribution(),
            'performance_over_time': self._analyze_performance_trends(),
            'error_analysis': self._analyze_errors()
        }
        
        return result
    
    def _calculate_percentile(self, values: List[float], percentile: float) -> float:
        """Calculate percentile value"""
        if not values:
            return 0
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile)
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    def _analyze_operation_breakdown(self) -> Dict[str, Any]:
        """Analyze operation type breakdown"""
        breakdown = {}
        
        for operation in ['get', 'set', 'delete']:
            ops = [r for r in self.operation_results if r['operation'] == operation]
            if ops:
                successful = sum(1 for r in ops if r['success'])
                times = [r['response_time'] for r in ops if r['success']]
                
                breakdown[operation] = {
                    'total_operations': len(ops),
                    'successful_operations': successful,
                    'error_rate': (len(ops) - successful) / len(ops),
                    'average_response_time': statistics.mean(times) if times else 0,
                    'p95_response_time': self._calculate_percentile(times, 0.95) if times else 0
                }
        
        return breakdown
    
    def _analyze_response_time_distribution(self) -> Dict[str, Any]:
        """Analyze response time distribution"""
        successful_times = [r['response_time'] for r in self.operation_results if r['success']]
        
        if not successful_times:
            return {}
        
        # Define buckets (in milliseconds)
        buckets = [1, 5, 10, 25, 50, 100, 250, 500, 1000, 2000, 5000]
        distribution = {f"<{bucket}ms": 0 for bucket in buckets}
        distribution[">=5000ms"] = 0
        
        for time_ms in successful_times:
            bucketed = False
            for bucket in buckets:
                if time_ms < bucket:
                    distribution[f"<{bucket}ms"] += 1
                    bucketed = True
                    break
            if not bucketed:
                distribution[">=5000ms"] += 1
        
        # Convert to percentages
        total = len(successful_times)
        for bucket in distribution:
            distribution[bucket] = (distribution[bucket] / total) * 100
        
        return distribution
    
    def _analyze_performance_trends(self) -> Dict[str, Any]:
        """Analyze performance trends over time"""
        if not self.performance_snapshots:
            return {}
        
        trends = {
            'timestamps': [s['timestamp'].isoformat() for s in self.performance_snapshots],
            'operations_per_second': [],
            'average_response_time': [s['average_response_time'] for s in self.performance_snapshots],
            'cache_hit_rate': []
        }
        
        # Calculate operations per second at each snapshot
        for i, snapshot in enumerate(self.performance_snapshots):
            if i == 0:
                ops_per_sec = 0
            else:
                time_diff = (snapshot['timestamp'] - self.performance_snapshots[i-1]['timestamp']).total_seconds()
                ops_diff = snapshot['operations_completed'] - self.performance_snapshots[i-1]['operations_completed']
                ops_per_sec = ops_diff / time_diff if time_diff > 0 else 0
            
            trends['operations_per_second'].append(ops_per_sec)
            
            # Extract cache hit rate from cache stats
            cache_stats = snapshot.get('cache_stats', {})
            hit_rate = cache_stats.get('overall_hit_rate', 0)
            trends['cache_hit_rate'].append(hit_rate)
        
        return trends
    
    def _analyze_errors(self) -> Dict[str, Any]:
        """Analyze error patterns"""
        error_ops = [r for r in self.operation_results if not r['success']]
        
        if not error_ops:
            return {'total_errors': 0}
        
        # Error breakdown by type
        error_types = {}
        for op in error_ops:
            error_msg = op.get('error', 'Unknown error')
            error_types[error_msg] = error_types.get(error_msg, 0) + 1
        
        # Error breakdown by operation
        error_by_operation = {}
        for operation in ['get', 'set', 'delete']:
            op_errors = [r for r in error_ops if r['operation'] == operation]
            error_by_operation[operation] = len(op_errors)
        
        return {
            'total_errors': len(error_ops),
            'error_types': error_types,
            'errors_by_operation': error_by_operation
        }
    
    async def _cleanup_test(self, config: TestConfiguration):
        """Cleanup test environment"""
        logger.info("Cleaning up test environment")
        
        # Stop monitoring if still active
        self._stop_monitoring()
        
        # Clean up test data from cache
        try:
            for key in self.test_data.keys():
                self.cache_orchestrator.redis_cache.delete(key)
        except Exception as e:
            logger.warning(f"Error cleaning up test data: {e}")
        
        # Clear test data
        self.test_data.clear()
        
        logger.info("Test cleanup completed")
    
    def generate_test_report(self, result: TestResult) -> str:
        """Generate a comprehensive test report"""
        report = f"""
Cache Performance Test Report
============================

Test Name: {result.test_name}
Test Type: {result.test_type.value.title()}
Duration: {result.duration_seconds:.1f} seconds
Start Time: {result.start_time.strftime('%Y-%m-%d %H:%M:%S')}
End Time: {result.end_time.strftime('%Y-%m-%d %H:%M:%S')}

Overall Performance
------------------
Total Operations: {result.total_operations:,}
Successful Operations: {result.successful_operations:,}
Failed Operations: {result.failed_operations:,}
Operations per Second: {result.operations_per_second:.1f}
Error Rate: {result.error_rate:.2%}

Response Time Metrics
--------------------
Average: {result.average_response_time:.2f} ms
Minimum: {result.min_response_time:.2f} ms
Maximum: {result.max_response_time:.2f} ms
95th Percentile: {result.p95_response_time:.2f} ms
99th Percentile: {result.p99_response_time:.2f} ms

Cache Performance
----------------
Cache Hit Rate: {result.cache_hit_rate:.2%}

System Resources
---------------
Average Memory Usage: {result.memory_usage_mb:.1f} MB
Average CPU Usage: {result.cpu_usage_percent:.1f}%

"""
        
        # Add detailed metrics if available
        if 'operation_breakdown' in result.detailed_metrics:
            report += "Operation Breakdown\n"
            report += "------------------\n"
            for op, metrics in result.detailed_metrics['operation_breakdown'].items():
                report += f"{op.upper()}:\n"
                report += f"  Total: {metrics['total_operations']:,}\n"
                report += f"  Success Rate: {(1-metrics['error_rate']):.2%}\n"
                report += f"  Avg Response: {metrics['average_response_time']:.2f} ms\n"
                report += f"  95th Percentile: {metrics['p95_response_time']:.2f} ms\n\n"
        
        if 'response_time_distribution' in result.detailed_metrics:
            report += "Response Time Distribution\n"
            report += "-------------------------\n"
            for bucket, percentage in result.detailed_metrics['response_time_distribution'].items():
                report += f"{bucket}: {percentage:.1f}%\n"
            report += "\n"
        
        if 'error_analysis' in result.detailed_metrics:
            error_analysis = result.detailed_metrics['error_analysis']
            if error_analysis['total_errors'] > 0:
                report += "Error Analysis\n"
                report += "-------------\n"
                report += f"Total Errors: {error_analysis['total_errors']}\n"
                report += "Error Types:\n"
                for error_type, count in error_analysis['error_types'].items():
                    report += f"  {error_type}: {count}\n"
                report += "\n"
        
        return report
    
    def cleanup(self):
        """Cleanup performance tester resources"""
        logger.info("Cleaning up cache performance tester")
        
        self._stop_monitoring()
        
        if self.executor:
            self.executor.shutdown(wait=True)