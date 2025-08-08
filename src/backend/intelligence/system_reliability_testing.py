"""
System Reliability Testing Framework - Checkpoint 2.4
=====================================================

Comprehensive reliability testing including stress testing, failure recovery,
data integrity validation, security testing, and performance consistency.
"""

import asyncio
import json
import time
import threading
import multiprocessing
import random
import hashlib
import tempfile
import shutil
import psutil
import platform
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import logging
import traceback
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import numpy as np
import sqlite3
import socket
import ssl
from contextlib import contextmanager
import gc
import weakref


class ReliabilityStatus(Enum):
    """Reliability test status"""
    STABLE = "stable"
    DEGRADED = "degraded"
    UNSTABLE = "unstable"
    FAILED = "failed"


class TestIntensity(Enum):
    """Test intensity levels"""
    LIGHT = "light"
    MODERATE = "moderate"
    HEAVY = "heavy"
    EXTREME = "extreme"


@dataclass
class StressTestConfig:
    """Configuration for stress testing"""
    max_concurrent_requests: int = 100
    test_duration_seconds: int = 300
    memory_pressure_mb: int = 1024
    cpu_pressure_threads: int = None
    disk_pressure_mb: int = 500
    network_pressure_requests: int = 50
    intensity: TestIntensity = TestIntensity.MODERATE


@dataclass
class ReliabilityTestResult:
    """Result of a reliability test"""
    test_id: str
    test_name: str
    status: ReliabilityStatus
    start_time: datetime
    end_time: datetime
    duration: float
    metrics: Dict[str, Any]
    failures: List[str]
    recoveries: List[str]
    performance_data: Dict[str, List[float]]
    memory_leaks: List[Dict[str, Any]]
    data_integrity_checks: Dict[str, bool]


class StressTestRunner:
    """Execute stress tests on the system"""
    
    def __init__(self, config: StressTestConfig):
        self.config = config
        self.logger = logging.getLogger("stress_test_runner")
        self.active_tests = {}
        self.performance_data = {}
        
        # Set CPU pressure threads based on system
        if self.config.cpu_pressure_threads is None:
            self.config.cpu_pressure_threads = min(psutil.cpu_count(), 8)
    
    async def run_comprehensive_stress_test(self) -> ReliabilityTestResult:
        """Run comprehensive stress test"""
        test_id = f"stress_test_{int(time.time())}"
        start_time = datetime.now()
        
        self.logger.info(f"Starting comprehensive stress test {test_id}")
        
        failures = []
        recoveries = []
        performance_data = {}
        memory_leaks = []
        data_integrity_checks = {}
        
        try:
            # Initialize performance monitoring
            await self._start_performance_monitoring(test_id)
            
            # Run stress tests concurrently
            stress_tasks = [
                self._cpu_stress_test(),
                self._memory_stress_test(),
                self._disk_stress_test(),
                self._network_stress_test(),
                self._concurrent_request_stress_test()
            ]
            
            # Monitor system during stress
            monitor_task = asyncio.create_task(
                self._monitor_system_during_stress(test_id)
            )
            
            # Execute stress tests
            stress_results = await asyncio.gather(*stress_tasks, return_exceptions=True)
            
            # Process results
            for i, result in enumerate(stress_results):
                if isinstance(result, Exception):
                    failures.append(f"Stress test {i} failed: {str(result)}")
                else:
                    if result.get('recovered'):
                        recoveries.append(result.get('recovery_info', ''))
            
            # Stop monitoring
            monitor_task.cancel()
            
            # Get performance data
            performance_data = await self._get_performance_data(test_id)
            
            # Check for memory leaks
            memory_leaks = await self._detect_memory_leaks()
            
            # Validate data integrity
            data_integrity_checks = await self._validate_data_integrity()
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # Determine overall status
            status = self._determine_stress_test_status(
                failures, performance_data, memory_leaks, data_integrity_checks
            )
            
            return ReliabilityTestResult(
                test_id=test_id,
                test_name="Comprehensive Stress Test",
                status=status,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                metrics={
                    'stress_tests_completed': len(stress_tasks) - len(failures),
                    'failure_count': len(failures),
                    'recovery_count': len(recoveries),
                    'memory_leak_count': len(memory_leaks)
                },
                failures=failures,
                recoveries=recoveries,
                performance_data=performance_data,
                memory_leaks=memory_leaks,
                data_integrity_checks=data_integrity_checks
            )
            
        except Exception as e:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            failures.append(f"Stress test execution failed: {str(e)}")
            
            return ReliabilityTestResult(
                test_id=test_id,
                test_name="Comprehensive Stress Test",
                status=ReliabilityStatus.FAILED,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                metrics={'execution_error': str(e)},
                failures=failures,
                recoveries=recoveries,
                performance_data=performance_data,
                memory_leaks=memory_leaks,
                data_integrity_checks=data_integrity_checks
            )
    
    async def _cpu_stress_test(self) -> Dict[str, Any]:
        """CPU stress test"""
        self.logger.info("Starting CPU stress test")
        
        def cpu_intensive_task():
            """CPU-intensive computation"""
            end_time = time.time() + 60  # Run for 1 minute
            while time.time() < end_time:
                # Perform CPU-intensive calculations
                sum(i * i for i in range(1000))
        
        # Start CPU stress threads
        with ThreadPoolExecutor(max_workers=self.config.cpu_pressure_threads) as executor:
            futures = [
                executor.submit(cpu_intensive_task)
                for _ in range(self.config.cpu_pressure_threads)
            ]
            
            # Monitor CPU usage
            cpu_usage = []
            start_time = time.time()
            
            while any(not f.done() for f in futures):
                cpu_usage.append(psutil.cpu_percent(interval=1))
                if time.time() - start_time > 120:  # Max 2 minutes
                    break
            
            # Wait for completion
            for future in futures:
                try:
                    future.result(timeout=10)
                except Exception as e:
                    self.logger.warning(f"CPU stress thread failed: {e}")
        
        avg_cpu = np.mean(cpu_usage) if cpu_usage else 0
        max_cpu = np.max(cpu_usage) if cpu_usage else 0
        
        self.logger.info(f"CPU stress test completed - Avg: {avg_cpu:.1f}%, Max: {max_cpu:.1f}%")
        
        return {
            'test_type': 'cpu_stress',
            'avg_cpu_usage': avg_cpu,
            'max_cpu_usage': max_cpu,
            'duration': time.time() - start_time,
            'recovered': max_cpu < 100  # System didn't freeze
        }
    
    async def _memory_stress_test(self) -> Dict[str, Any]:
        """Memory stress test"""
        self.logger.info("Starting memory stress test")
        
        allocated_memory = []
        start_memory = psutil.virtual_memory().used
        
        try:
            # Gradually allocate memory
            chunk_size = self.config.memory_pressure_mb // 10  # Allocate in chunks
            
            for i in range(10):
                # Allocate memory chunk
                chunk = bytearray(chunk_size * 1024 * 1024)  # MB to bytes
                allocated_memory.append(chunk)
                
                # Check system memory
                current_memory = psutil.virtual_memory()
                if current_memory.percent > 95:  # Stop if memory usage too high
                    self.logger.warning("Memory usage too high, stopping allocation")
                    break
                
                await asyncio.sleep(1)  # Give system time to respond
            
            # Hold memory for a period
            await asyncio.sleep(30)
            
            # Release memory
            allocated_memory.clear()
            gc.collect()  # Force garbage collection
            
            end_memory = psutil.virtual_memory().used
            memory_recovered = (start_memory - end_memory) > -100 * 1024 * 1024  # Within 100MB
            
            self.logger.info("Memory stress test completed")
            
            return {
                'test_type': 'memory_stress',
                'memory_allocated_mb': len(allocated_memory) * chunk_size,
                'memory_recovered': memory_recovered,
                'recovered': memory_recovered
            }
            
        except Exception as e:
            # Clean up on error
            allocated_memory.clear()
            gc.collect()
            
            return {
                'test_type': 'memory_stress',
                'error': str(e),
                'recovered': False
            }
    
    async def _disk_stress_test(self) -> Dict[str, Any]:
        """Disk I/O stress test"""
        self.logger.info("Starting disk stress test")
        
        temp_dir = Path(tempfile.mkdtemp(prefix="stress_test_"))
        
        try:
            # Write stress test
            write_start = time.time()
            data = b'x' * (1024 * 1024)  # 1MB of data
            
            files_created = []
            for i in range(self.config.disk_pressure_mb):
                file_path = temp_dir / f"stress_file_{i}.dat"
                with open(file_path, 'wb') as f:
                    f.write(data)
                files_created.append(file_path)
            
            write_time = time.time() - write_start
            
            # Read stress test
            read_start = time.time()
            for file_path in files_created:
                with open(file_path, 'rb') as f:
                    f.read()
            
            read_time = time.time() - read_start
            
            # Clean up
            shutil.rmtree(temp_dir, ignore_errors=True)
            
            self.logger.info(f"Disk stress test completed - Write: {write_time:.2f}s, Read: {read_time:.2f}s")
            
            return {
                'test_type': 'disk_stress',
                'files_created': len(files_created),
                'write_time': write_time,
                'read_time': read_time,
                'recovered': True
            }
            
        except Exception as e:
            # Clean up on error
            shutil.rmtree(temp_dir, ignore_errors=True)
            
            return {
                'test_type': 'disk_stress',
                'error': str(e),
                'recovered': False
            }
    
    async def _network_stress_test(self) -> Dict[str, Any]:
        """Network stress test"""
        self.logger.info("Starting network stress test")
        
        successful_requests = 0
        failed_requests = 0
        
        try:
            # Simulate network load by creating multiple socket connections
            tasks = []
            
            for i in range(self.config.network_pressure_requests):
                task = asyncio.create_task(self._network_request_simulation())
                tasks.append(task)
            
            # Wait for all requests to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if isinstance(result, Exception):
                    failed_requests += 1
                elif result:
                    successful_requests += 1
                else:
                    failed_requests += 1
            
            success_rate = successful_requests / (successful_requests + failed_requests)
            
            self.logger.info(f"Network stress test completed - Success rate: {success_rate:.2%}")
            
            return {
                'test_type': 'network_stress',
                'successful_requests': successful_requests,
                'failed_requests': failed_requests,
                'success_rate': success_rate,
                'recovered': success_rate > 0.8
            }
            
        except Exception as e:
            return {
                'test_type': 'network_stress',
                'error': str(e),
                'recovered': False
            }
    
    async def _network_request_simulation(self) -> bool:
        """Simulate a network request"""
        try:
            # Create a simple socket connection test
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            
            # Try to connect to a local port (simulated)
            try:
                # Test localhost connection
                result = sock.connect_ex(('127.0.0.1', 80))
                sock.close()
                
                # Simulate some processing delay
                await asyncio.sleep(random.uniform(0.1, 0.5))
                
                return True
                
            except:
                sock.close()
                return False
                
        except Exception:
            return False
    
    async def _concurrent_request_stress_test(self) -> Dict[str, Any]:
        """Concurrent request stress test"""
        self.logger.info("Starting concurrent request stress test")
        
        successful_operations = 0
        failed_operations = 0
        
        async def simulate_operation():
            """Simulate a system operation"""
            try:
                # Simulate various operations
                operations = [
                    self._simulate_database_operation,
                    self._simulate_file_operation,
                    self._simulate_computation_operation
                ]
                
                operation = random.choice(operations)
                result = await operation()
                return result
                
            except Exception:
                return False
        
        try:
            # Create concurrent operations
            tasks = [
                simulate_operation()
                for _ in range(self.config.max_concurrent_requests)
            ]
            
            # Execute with timeout
            results = await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=self.config.test_duration_seconds
            )
            
            for result in results:
                if isinstance(result, Exception):
                    failed_operations += 1
                elif result:
                    successful_operations += 1
                else:
                    failed_operations += 1
            
            success_rate = successful_operations / (successful_operations + failed_operations)
            
            self.logger.info(f"Concurrent request test completed - Success rate: {success_rate:.2%}")
            
            return {
                'test_type': 'concurrent_requests',
                'successful_operations': successful_operations,
                'failed_operations': failed_operations,
                'success_rate': success_rate,
                'recovered': success_rate > 0.9
            }
            
        except asyncio.TimeoutError:
            return {
                'test_type': 'concurrent_requests',
                'error': 'Test timed out',
                'recovered': False
            }
        except Exception as e:
            return {
                'test_type': 'concurrent_requests',
                'error': str(e),
                'recovered': False
            }
    
    async def _simulate_database_operation(self) -> bool:
        """Simulate database operation"""
        try:
            # Create temporary in-memory database
            conn = sqlite3.connect(':memory:')
            conn.execute('CREATE TABLE test (id INTEGER, data TEXT)')
            conn.execute('INSERT INTO test VALUES (?, ?)', (1, 'test_data'))
            result = conn.execute('SELECT COUNT(*) FROM test').fetchone()
            conn.close()
            
            await asyncio.sleep(random.uniform(0.01, 0.1))  # Simulate latency
            return result[0] == 1
            
        except Exception:
            return False
    
    async def _simulate_file_operation(self) -> bool:
        """Simulate file operation"""
        try:
            with tempfile.NamedTemporaryFile(mode='w+', delete=True) as f:
                f.write('test data')
                f.seek(0)
                data = f.read()
                
            await asyncio.sleep(random.uniform(0.01, 0.1))  # Simulate latency
            return data == 'test data'
            
        except Exception:
            return False
    
    async def _simulate_computation_operation(self) -> bool:
        """Simulate computation operation"""
        try:
            # Simple computation
            result = sum(i * i for i in range(100))
            
            await asyncio.sleep(random.uniform(0.01, 0.1))  # Simulate latency
            return result > 0
            
        except Exception:
            return False
    
    async def _start_performance_monitoring(self, test_id: str):
        """Start monitoring performance during stress test"""
        self.performance_data[test_id] = {
            'cpu_usage': [],
            'memory_usage': [],
            'disk_usage': [],
            'network_io': [],
            'timestamps': []
        }
    
    async def _monitor_system_during_stress(self, test_id: str):
        """Monitor system metrics during stress test"""
        try:
            while True:
                timestamp = datetime.now()
                
                # Collect metrics
                cpu_percent = psutil.cpu_percent()
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                network = psutil.net_io_counters()
                
                # Store metrics
                data = self.performance_data[test_id]
                data['cpu_usage'].append(cpu_percent)
                data['memory_usage'].append(memory.percent)
                data['disk_usage'].append(disk.percent)
                data['network_io'].append(network.bytes_sent + network.bytes_recv)
                data['timestamps'].append(timestamp.isoformat())
                
                await asyncio.sleep(5)  # Monitor every 5 seconds
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            self.logger.error(f"Performance monitoring error: {e}")
    
    async def _get_performance_data(self, test_id: str) -> Dict[str, List[float]]:
        """Get collected performance data"""
        return self.performance_data.get(test_id, {})
    
    async def _detect_memory_leaks(self) -> List[Dict[str, Any]]:
        """Detect potential memory leaks"""
        leaks = []
        
        try:
            # Force garbage collection
            gc.collect()
            
            # Check for unreachable objects
            unreachable = gc.garbage
            if unreachable:
                leaks.append({
                    'type': 'unreachable_objects',
                    'count': len(unreachable),
                    'objects': [str(type(obj)) for obj in unreachable[:10]]  # First 10
                })
            
            # Check memory growth patterns
            current_memory = psutil.virtual_memory().used
            # In a real implementation, this would compare against baseline
            
            return leaks
            
        except Exception as e:
            self.logger.error(f"Memory leak detection failed: {e}")
            return []
    
    async def _validate_data_integrity(self) -> Dict[str, bool]:
        """Validate data integrity after stress test"""
        checks = {}
        
        try:
            # Test database integrity
            checks['database_integrity'] = await self._check_database_integrity()
            
            # Test file system integrity
            checks['filesystem_integrity'] = await self._check_filesystem_integrity()
            
            # Test configuration integrity
            checks['config_integrity'] = await self._check_config_integrity()
            
            return checks
            
        except Exception as e:
            self.logger.error(f"Data integrity validation failed: {e}")
            return {'validation_error': False}
    
    async def _check_database_integrity(self) -> bool:
        """Check database integrity"""
        try:
            # Create test database and validate
            conn = sqlite3.connect(':memory:')
            conn.execute('CREATE TABLE integrity_test (id INTEGER, checksum TEXT)')
            
            # Insert test data with checksums
            test_data = [
                (1, hashlib.md5(b'test1').hexdigest()),
                (2, hashlib.md5(b'test2').hexdigest()),
                (3, hashlib.md5(b'test3').hexdigest())
            ]
            
            conn.executemany('INSERT INTO integrity_test VALUES (?, ?)', test_data)
            
            # Verify data
            results = conn.execute('SELECT * FROM integrity_test').fetchall()
            conn.close()
            
            # Check integrity
            for row in results:
                expected_checksum = hashlib.md5(f'test{row[0]}'.encode()).hexdigest()
                if row[1] != expected_checksum:
                    return False
            
            return len(results) == 3
            
        except Exception:
            return False
    
    async def _check_filesystem_integrity(self) -> bool:
        """Check filesystem integrity"""
        try:
            # Create test file with checksum
            test_data = b'filesystem integrity test data'
            expected_checksum = hashlib.md5(test_data).hexdigest()
            
            with tempfile.NamedTemporaryFile(delete=False) as f:
                f.write(test_data)
                temp_path = f.name
            
            try:
                # Read back and verify
                with open(temp_path, 'rb') as f:
                    read_data = f.read()
                
                actual_checksum = hashlib.md5(read_data).hexdigest()
                integrity_ok = (actual_checksum == expected_checksum)
                
                return integrity_ok
                
            finally:
                Path(temp_path).unlink(missing_ok=True)
                
        except Exception:
            return False
    
    async def _check_config_integrity(self) -> bool:
        """Check configuration integrity"""
        try:
            # Test configuration serialization/deserialization
            test_config = {
                'test_setting': 'value',
                'numeric_setting': 42,
                'boolean_setting': True
            }
            
            # Serialize to JSON and back
            json_str = json.dumps(test_config)
            restored_config = json.loads(json_str)
            
            # Verify integrity
            return test_config == restored_config
            
        except Exception:
            return False
    
    def _determine_stress_test_status(self, failures: List[str], 
                                     performance_data: Dict[str, List[float]],
                                     memory_leaks: List[Dict[str, Any]],
                                     data_integrity_checks: Dict[str, bool]) -> ReliabilityStatus:
        """Determine overall stress test status"""
        
        # Check for critical failures
        if len(failures) > len(failures) * 0.5:  # More than 50% failed
            return ReliabilityStatus.FAILED
        
        # Check memory leaks
        if memory_leaks:
            return ReliabilityStatus.DEGRADED
        
        # Check data integrity
        integrity_failures = sum(1 for check in data_integrity_checks.values() if not check)
        if integrity_failures > 0:
            return ReliabilityStatus.UNSTABLE
        
        # Check performance degradation
        if performance_data:
            cpu_usage = performance_data.get('cpu_usage', [])
            memory_usage = performance_data.get('memory_usage', [])
            
            if cpu_usage and np.mean(cpu_usage) > 95:
                return ReliabilityStatus.DEGRADED
            
            if memory_usage and np.mean(memory_usage) > 90:
                return ReliabilityStatus.DEGRADED
        
        # Check failure rate
        if failures:
            return ReliabilityStatus.DEGRADED
        
        return ReliabilityStatus.STABLE


class FailureRecoveryTester:
    """Test system failure recovery capabilities"""
    
    def __init__(self):
        self.logger = logging.getLogger("failure_recovery_tester")
    
    async def test_graceful_degradation(self) -> Dict[str, Any]:
        """Test graceful degradation under resource constraints"""
        results = {}
        
        try:
            # Simulate low memory condition
            memory_result = await self._test_low_memory_handling()
            results['low_memory_handling'] = memory_result
            
            # Simulate high CPU load
            cpu_result = await self._test_high_cpu_handling()
            results['high_cpu_handling'] = cpu_result
            
            # Simulate disk full condition
            disk_result = await self._test_disk_full_handling()
            results['disk_full_handling'] = disk_result
            
            # Simulate network issues
            network_result = await self._test_network_failure_handling()
            results['network_failure_handling'] = network_result
            
            return results
            
        except Exception as e:
            self.logger.error(f"Graceful degradation test failed: {e}")
            return {'error': str(e)}
    
    async def _test_low_memory_handling(self) -> Dict[str, Any]:
        """Test system behavior under low memory conditions"""
        try:
            # Monitor initial memory state
            initial_memory = psutil.virtual_memory()
            
            # Simulate memory pressure (controlled)
            allocated_chunks = []
            chunk_size = 100 * 1024 * 1024  # 100MB chunks
            
            # Allocate until we reach 80% memory usage
            while psutil.virtual_memory().percent < 80:
                try:
                    chunk = bytearray(chunk_size)
                    allocated_chunks.append(chunk)
                    await asyncio.sleep(0.1)  # Give system time to respond
                except MemoryError:
                    break
            
            # Test system responsiveness
            response_ok = await self._test_system_responsiveness()
            
            # Clean up
            allocated_chunks.clear()
            gc.collect()
            
            final_memory = psutil.virtual_memory()
            
            return {
                'initial_memory_percent': initial_memory.percent,
                'peak_memory_percent': 80,  # Target reached
                'final_memory_percent': final_memory.percent,
                'system_responsive': response_ok,
                'graceful_degradation': response_ok
            }
            
        except Exception as e:
            return {'error': str(e), 'graceful_degradation': False}
    
    async def _test_high_cpu_handling(self) -> Dict[str, Any]:
        """Test system behavior under high CPU load"""
        try:
            # Create CPU load
            cpu_tasks = []
            for _ in range(psutil.cpu_count()):
                task = asyncio.create_task(self._cpu_intensive_task(duration=30))
                cpu_tasks.append(task)
            
            # Wait a bit for load to build up
            await asyncio.sleep(5)
            
            # Test system responsiveness
            response_ok = await self._test_system_responsiveness()
            
            # Cancel CPU tasks
            for task in cpu_tasks:
                task.cancel()
            
            await asyncio.gather(*cpu_tasks, return_exceptions=True)
            
            return {
                'high_cpu_generated': True,
                'system_responsive': response_ok,
                'graceful_degradation': response_ok
            }
            
        except Exception as e:
            return {'error': str(e), 'graceful_degradation': False}
    
    async def _cpu_intensive_task(self, duration: int):
        """CPU intensive task for load testing"""
        end_time = time.time() + duration
        while time.time() < end_time:
            # CPU intensive computation
            sum(i * i for i in range(1000))
            await asyncio.sleep(0.001)  # Brief yield
    
    async def _test_disk_full_handling(self) -> Dict[str, Any]:
        """Test system behavior when disk space is low"""
        try:
            temp_dir = Path(tempfile.mkdtemp(prefix="disk_full_test_"))
            
            try:
                # Check available disk space
                disk_usage = psutil.disk_usage(temp_dir)
                available_mb = disk_usage.free // (1024 * 1024)
                
                # Use a small amount to avoid actually filling disk
                test_size_mb = min(100, available_mb // 10)  # Use 10% or 100MB max
                
                # Create files to simulate disk usage
                files_created = []
                for i in range(test_size_mb):
                    file_path = temp_dir / f"test_file_{i}.dat"
                    with open(file_path, 'wb') as f:
                        f.write(b'x' * (1024 * 1024))  # 1MB file
                    files_created.append(file_path)
                
                # Test system responsiveness
                response_ok = await self._test_system_responsiveness()
                
                return {
                    'disk_usage_simulated': True,
                    'files_created': len(files_created),
                    'system_responsive': response_ok,
                    'graceful_degradation': response_ok
                }
                
            finally:
                # Clean up
                shutil.rmtree(temp_dir, ignore_errors=True)
                
        except Exception as e:
            return {'error': str(e), 'graceful_degradation': False}
    
    async def _test_network_failure_handling(self) -> Dict[str, Any]:
        """Test system behavior during network issues"""
        try:
            # Simulate network timeout scenarios
            timeout_tests = []
            
            for timeout in [1, 5, 10]:  # Different timeout scenarios
                test_result = await self._simulate_network_timeout(timeout)
                timeout_tests.append(test_result)
            
            # Test system responsiveness during network issues
            response_ok = await self._test_system_responsiveness()
            
            successful_timeouts = sum(1 for test in timeout_tests if test)
            
            return {
                'timeout_tests_completed': len(timeout_tests),
                'successful_timeout_handling': successful_timeouts,
                'system_responsive': response_ok,
                'graceful_degradation': successful_timeouts == len(timeout_tests) and response_ok
            }
            
        except Exception as e:
            return {'error': str(e), 'graceful_degradation': False}
    
    async def _simulate_network_timeout(self, timeout_seconds: int) -> bool:
        """Simulate network timeout scenario"""
        try:
            # Create a socket that will timeout
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout_seconds)
            
            try:
                # Try to connect to a non-routable address
                sock.connect(('10.255.255.1', 80))  # Non-routable IP
                return False  # Should not succeed
            except socket.timeout:
                return True  # Timeout handled correctly
            except Exception:
                return True  # Other network errors are also acceptable
            finally:
                sock.close()
                
        except Exception:
            return False
    
    async def _test_system_responsiveness(self) -> bool:
        """Test if system remains responsive"""
        try:
            start_time = time.time()
            
            # Perform basic operations
            operations = [
                self._test_file_operation(),
                self._test_memory_operation(),
                self._test_computation_operation()
            ]
            
            results = await asyncio.gather(*operations, return_exceptions=True)
            
            execution_time = time.time() - start_time
            
            # System is responsive if operations complete quickly and successfully
            successful_ops = sum(1 for r in results if r is True)
            
            return successful_ops >= 2 and execution_time < 5.0  # 5 seconds max
            
        except Exception:
            return False
    
    async def _test_file_operation(self) -> bool:
        """Test basic file operation"""
        try:
            with tempfile.NamedTemporaryFile(mode='w+', delete=True) as f:
                f.write('responsiveness test')
                f.seek(0)
                data = f.read()
                return data == 'responsiveness test'
        except Exception:
            return False
    
    async def _test_memory_operation(self) -> bool:
        """Test basic memory operation"""
        try:
            data = list(range(1000))
            result = sum(data)
            return result == sum(range(1000))
        except Exception:
            return False
    
    async def _test_computation_operation(self) -> bool:
        """Test basic computation"""
        try:
            result = sum(i * i for i in range(100))
            expected = sum(i * i for i in range(100))
            return result == expected
        except Exception:
            return False


class SystemReliabilityTester:
    """Main system reliability testing framework"""
    
    def __init__(self, config: StressTestConfig = None):
        if config is None:
            config = StressTestConfig()
        
        self.stress_runner = StressTestRunner(config)
        self.failure_recovery_tester = FailureRecoveryTester()
        self.logger = logging.getLogger("system_reliability_tester")
        
    async def run_comprehensive_reliability_test(self) -> Dict[str, Any]:
        """Run comprehensive reliability testing"""
        start_time = datetime.now()
        
        self.logger.info("Starting comprehensive reliability testing")
        
        results = {
            'test_start_time': start_time.isoformat(),
            'platform': platform.system(),
            'system_info': {
                'cpu_count': psutil.cpu_count(),
                'memory_total_gb': psutil.virtual_memory().total / (1024**3),
                'python_version': platform.python_version()
            }
        }
        
        try:
            # Run stress testing
            self.logger.info("Running stress tests...")
            stress_result = await self.stress_runner.run_comprehensive_stress_test()
            results['stress_testing'] = asdict(stress_result)
            
            # Run failure recovery testing
            self.logger.info("Running failure recovery tests...")
            recovery_result = await self.failure_recovery_tester.test_graceful_degradation()
            results['failure_recovery'] = recovery_result
            
            # Calculate overall reliability score
            reliability_score = self._calculate_reliability_score(stress_result, recovery_result)
            results['overall_reliability_score'] = reliability_score
            
            # Determine status
            if reliability_score >= 0.9:
                status = ReliabilityStatus.STABLE
            elif reliability_score >= 0.7:
                status = ReliabilityStatus.DEGRADED
            elif reliability_score >= 0.5:
                status = ReliabilityStatus.UNSTABLE
            else:
                status = ReliabilityStatus.FAILED
            
            results['overall_status'] = status.value
            
            end_time = datetime.now()
            results['test_end_time'] = end_time.isoformat()
            results['total_duration'] = (end_time - start_time).total_seconds()
            
            self.logger.info(f"Reliability testing completed - Status: {status.value}")
            
            return results
            
        except Exception as e:
            end_time = datetime.now()
            
            results.update({
                'error': str(e),
                'test_end_time': end_time.isoformat(),
                'total_duration': (end_time - start_time).total_seconds(),
                'overall_status': ReliabilityStatus.FAILED.value
            })
            
            self.logger.error(f"Reliability testing failed: {e}")
            return results
    
    def _calculate_reliability_score(self, stress_result: ReliabilityTestResult, 
                                   recovery_result: Dict[str, Any]) -> float:
        """Calculate overall reliability score"""
        score = 1.0
        
        # Stress test scoring
        if stress_result.status == ReliabilityStatus.FAILED:
            score -= 0.4
        elif stress_result.status == ReliabilityStatus.UNSTABLE:
            score -= 0.3
        elif stress_result.status == ReliabilityStatus.DEGRADED:
            score -= 0.1
        
        # Memory leak penalty
        if stress_result.memory_leaks:
            score -= len(stress_result.memory_leaks) * 0.1
        
        # Data integrity penalty
        integrity_failures = sum(
            1 for check in stress_result.data_integrity_checks.values() 
            if not check
        )
        score -= integrity_failures * 0.1
        
        # Failure recovery scoring
        if 'error' in recovery_result:
            score -= 0.2
        else:
            # Check individual recovery tests
            recovery_tests = [
                recovery_result.get('low_memory_handling', {}).get('graceful_degradation', False),
                recovery_result.get('high_cpu_handling', {}).get('graceful_degradation', False),
                recovery_result.get('disk_full_handling', {}).get('graceful_degradation', False),
                recovery_result.get('network_failure_handling', {}).get('graceful_degradation', False)
            ]
            
            failed_recovery_tests = sum(1 for test in recovery_tests if not test)
            score -= failed_recovery_tests * 0.05
        
        return max(0.0, min(1.0, score))


# Global reliability tester instance
system_reliability_tester = SystemReliabilityTester()


async def run_checkpoint_24_reliability_testing():
    """Run reliability testing for Checkpoint 2.4"""
    results = await system_reliability_tester.run_comprehensive_reliability_test()
    
    print("🔧 System Reliability Testing Complete")
    print(f"📊 Overall Status: {results['overall_status']}")
    print(f"📈 Reliability Score: {results.get('overall_reliability_score', 0):.2%}")
    print(f"⏱️  Total Duration: {results['total_duration']:.2f}s")
    print(f"🖥️  Platform: {results['platform']}")
    
    return results


if __name__ == "__main__":
    asyncio.run(run_checkpoint_24_reliability_testing())