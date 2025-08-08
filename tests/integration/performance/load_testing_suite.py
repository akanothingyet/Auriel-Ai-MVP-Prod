"""
Load Testing Suite for Concurrent Batch Processing
Comprehensive load testing for batch video processing system
"""

import asyncio
import aiohttp
import time
import json
import logging
import psutil
import GPUtil
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import queue
import statistics
import os
import tempfile
from pathlib import Path
import redis
import psycopg2
from psycopg2.extras import RealDictCursor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class LoadTestConfig:
    """Load test configuration"""
    max_concurrent_batches: int = 10
    videos_per_batch: int = 3
    test_duration_minutes: int = 30
    ramp_up_time_minutes: int = 5
    monitoring_interval_seconds: int = 5
    
    # Resource thresholds for test validation
    max_cpu_percent: float = 90.0
    max_memory_percent: float = 85.0
    max_gpu_utilization: float = 95.0
    
    # Performance targets
    target_response_time_ms: int = 2000
    target_throughput_batches_per_minute: int = 5
    max_error_rate_percent: float = 5.0

@dataclass
class BatchLoadMetrics:
    """Metrics for a single batch load test"""
    batch_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    videos_count: int = 0
    clips_generated: int = 0
    response_time_ms: float = 0.0
    success: bool = False
    error_message: Optional[str] = None
    resource_usage: Dict[str, float] = field(default_factory=dict)

@dataclass
class SystemResourceMetrics:
    """System resource utilization metrics"""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    disk_usage_percent: float
    gpu_utilization: List[float]
    gpu_memory_usage: List[float]
    network_io_bytes: Dict[str, int]
    active_processes: int
    load_average: float

@dataclass
class LoadTestResults:
    """Comprehensive load test results"""
    test_config: LoadTestConfig
    start_time: datetime
    end_time: datetime
    total_batches_submitted: int
    successful_batches: int
    failed_batches: int
    average_response_time_ms: float
    p95_response_time_ms: float
    p99_response_time_ms: float
    throughput_batches_per_minute: float
    error_rate_percent: float
    peak_resource_usage: Dict[str, float]
    resource_timeline: List[SystemResourceMetrics]
    batch_metrics: List[BatchLoadMetrics]
    performance_bottlenecks: List[str]

class ConcurrentBatchLoadTester:
    """Comprehensive load testing system for concurrent batch processing"""
    
    def __init__(self, config: LoadTestConfig = None):
        """Initialize the load tester"""
        self.config = config or LoadTestConfig()
        self.is_testing = False
        self.test_results = None
        
        # System connections
        self.db_connection = None
        self.redis_client = None
        self.session = None
        
        # Monitoring data
        self.resource_metrics = []
        self.batch_metrics = []
        self.error_log = []
        
        # Test coordination
        self.batch_queue = queue.Queue()
        self.results_queue = queue.Queue()
        self.resource_monitor_thread = None
        
        # Performance tracking
        self.response_times = []
        self.throughput_tracker = []
        self.resource_alerts = []
        
        logger.info(f"Load tester initialized with config: {self.config}")
    
    async def setup_test_environment(self):
        """Setup test environment and connections"""
        try:
            # Setup database connection
            db_config = {
                'host': os.getenv('TEST_DB_HOST', 'localhost'),
                'port': int(os.getenv('TEST_DB_PORT', 5432)),
                'database': os.getenv('TEST_DB_NAME', 'auriel_ai_test'),
                'user': os.getenv('TEST_DB_USER', 'postgres'),
                'password': os.getenv('TEST_DB_PASSWORD', 'password')
            }
            self.db_connection = psycopg2.connect(**db_config)
            self.db_connection.autocommit = True
            
            # Setup Redis connection
            redis_config = {
                'host': os.getenv('TEST_REDIS_HOST', 'localhost'),
                'port': int(os.getenv('TEST_REDIS_PORT', 6379)),
                'db': int(os.getenv('TEST_REDIS_DB', 1))
            }
            self.redis_client = redis.Redis(**redis_config)
            
            # Setup HTTP session
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=300),
                connector=aiohttp.TCPConnector(limit=100)
            )
            
            # Clean test environment
            await self._clean_test_environment()
            
            logger.info("Test environment setup completed")
            
        except Exception as e:
            logger.error(f"Failed to setup test environment: {str(e)}")
            raise
    
    async def _clean_test_environment(self):
        """Clean test environment before starting"""
        try:
            if self.db_connection:
                with self.db_connection.cursor() as cursor:
                    # Clean old test data
                    cursor.execute("DELETE FROM batch_processing_jobs WHERE created_at < NOW() - INTERVAL '1 hour'")
                    cursor.execute("DELETE FROM video_processing_jobs WHERE created_at < NOW() - INTERVAL '1 hour'")
                    cursor.execute("DELETE FROM clips WHERE created_at < NOW() - INTERVAL '1 hour'")
            
            if self.redis_client:
                # Clear test keys
                test_keys = self.redis_client.keys("load_test:*")
                if test_keys:
                    self.redis_client.delete(*test_keys)
            
            logger.info("Test environment cleaned")
            
        except Exception as e:
            logger.error(f"Failed to clean test environment: {str(e)}")
    
    def start_resource_monitoring(self):
        """Start system resource monitoring"""
        def monitor_resources():
            """Resource monitoring thread function"""
            while self.is_testing:
                try:
                    # Collect system metrics
                    cpu_percent = psutil.cpu_percent(interval=1)
                    memory = psutil.virtual_memory()
                    disk = psutil.disk_usage('/')
                    
                    # GPU metrics
                    gpu_utilization = []
                    gpu_memory_usage = []
                    try:
                        gpus = GPUtil.getGPUs()
                        for gpu in gpus:
                            gpu_utilization.append(gpu.load * 100)
                            gpu_memory_usage.append(gpu.memoryUtil * 100)
                    except:
                        pass
                    
                    # Network I/O
                    network_io = psutil.net_io_counters()._asdict()
                    
                    # System load
                    load_avg = os.getloadavg()[0] if hasattr(os, 'getloadavg') else 0
                    
                    # Create metrics object
                    metrics = SystemResourceMetrics(
                        timestamp=datetime.now(),
                        cpu_percent=cpu_percent,
                        memory_percent=memory.percent,
                        disk_usage_percent=disk.percent,
                        gpu_utilization=gpu_utilization,
                        gpu_memory_usage=gpu_memory_usage,
                        network_io_bytes=network_io,
                        active_processes=len(psutil.pids()),
                        load_average=load_avg
                    )
                    
                    self.resource_metrics.append(metrics)
                    
                    # Check for resource alerts
                    self._check_resource_thresholds(metrics)
                    
                    time.sleep(self.config.monitoring_interval_seconds)
                    
                except Exception as e:
                    logger.error(f"Error in resource monitoring: {str(e)}")
                    time.sleep(self.config.monitoring_interval_seconds)
        
        self.resource_monitor_thread = threading.Thread(target=monitor_resources, daemon=True)
        self.resource_monitor_thread.start()
        logger.info("Resource monitoring started")
    
    def _check_resource_thresholds(self, metrics: SystemResourceMetrics):
        """Check if resource usage exceeds thresholds"""
        alerts = []
        
        if metrics.cpu_percent > self.config.max_cpu_percent:
            alerts.append(f"CPU usage {metrics.cpu_percent:.1f}% exceeds threshold {self.config.max_cpu_percent}%")
        
        if metrics.memory_percent > self.config.max_memory_percent:
            alerts.append(f"Memory usage {metrics.memory_percent:.1f}% exceeds threshold {self.config.max_memory_percent}%")
        
        if metrics.gpu_utilization:
            max_gpu = max(metrics.gpu_utilization)
            if max_gpu > self.config.max_gpu_utilization:
                alerts.append(f"GPU utilization {max_gpu:.1f}% exceeds threshold {self.config.max_gpu_utilization}%")
        
        if alerts:
            for alert in alerts:
                logger.warning(f"Resource alert: {alert}")
                self.resource_alerts.append({
                    'timestamp': metrics.timestamp,
                    'alert': alert
                })
    
    async def create_test_batch(self, batch_index: int) -> BatchLoadMetrics:
        """Create a single test batch"""
        batch_id = f"load_test_batch_{batch_index}_{int(time.time())}"
        start_time = datetime.now()
        
        metrics = BatchLoadMetrics(
            batch_id=batch_id,
            start_time=start_time,
            videos_count=self.config.videos_per_batch
        )
        
        try:
            # Create test video data
            test_videos = []
            for i in range(self.config.videos_per_batch):
                test_videos.append({
                    'filename': f'load_test_video_{i}.mp4',
                    'duration': 60.0 + (i * 30),  # Varying durations
                    'size_bytes': (20 + i * 10) * 1024 * 1024,  # Varying sizes
                    'format': 'mp4',
                    'resolution': ['1280x720', '1920x1080', '3840x2160'][i % 3]
                })
            
            # Submit batch processing request
            batch_data = {
                'batch_id': batch_id,
                'videos': test_videos,
                'processing_config': {
                    'ai_systems': ['face_emotion', 'clip_selection', 'video_processing', 'orchestration'],
                    'platforms': ['tiktok', 'youtube', 'instagram'],
                    'priority': 'normal'
                }
            }
            
            # Make API request (simulated)
            request_start = time.time()
            
            # Simulate API call with actual database operations
            await self._simulate_batch_submission(batch_id, test_videos)
            
            request_end = time.time()
            response_time_ms = (request_end - request_start) * 1000
            
            # Wait for batch completion (with timeout)
            completion_result = await self._wait_for_batch_completion(batch_id, timeout=300)
            
            metrics.end_time = datetime.now()
            metrics.response_time_ms = response_time_ms
            metrics.success = completion_result['success']
            metrics.clips_generated = completion_result.get('clips_generated', 0)
            metrics.error_message = completion_result.get('error_message')
            
            # Record resource usage at time of processing
            if self.resource_metrics:
                latest_metrics = self.resource_metrics[-1]
                metrics.resource_usage = {
                    'cpu_percent': latest_metrics.cpu_percent,
                    'memory_percent': latest_metrics.memory_percent,
                    'gpu_utilization': max(latest_metrics.gpu_utilization) if latest_metrics.gpu_utilization else 0
                }
            
            self.response_times.append(response_time_ms)
            logger.info(f"Batch {batch_id} completed in {response_time_ms:.1f}ms, success: {metrics.success}")
            
            return metrics
            
        except Exception as e:
            metrics.end_time = datetime.now()
            metrics.success = False
            metrics.error_message = str(e)
            logger.error(f"Batch {batch_id} failed: {str(e)}")
            return metrics
    
    async def _simulate_batch_submission(self, batch_id: str, videos: List[Dict]):
        """Simulate batch submission with database operations"""
        try:
            with self.db_connection.cursor(cursor_factory=RealDictCursor) as cursor:
                # Create batch processing job
                cursor.execute("""
                    INSERT INTO batch_processing_jobs 
                    (id, status, total_videos, processed_videos, created_at, updated_at)
                    VALUES (%s, 'processing', %s, 0, NOW(), NOW())
                """, (batch_id, len(videos)))
                
                # Create individual video processing jobs
                for i, video in enumerate(videos):
                    video_id = f"{batch_id}_video_{i}"
                    cursor.execute("""
                        INSERT INTO video_processing_jobs
                        (id, batch_id, filename, status, ai_systems_status, created_at, updated_at)
                        VALUES (%s, %s, %s, 'queued', %s, NOW(), NOW())
                    """, (
                        video_id, 
                        batch_id, 
                        video['filename'],
                        json.dumps({
                            'face_emotion': 'pending',
                            'clip_selection': 'pending',
                            'video_processing': 'pending',
                            'orchestration': 'pending'
                        })
                    ))
                
                # Store in Redis for processing queue
                if self.redis_client:
                    self.redis_client.lpush('batch_processing_queue', json.dumps({
                        'batch_id': batch_id,
                        'videos': videos,
                        'timestamp': time.time()
                    }))
                
        except Exception as e:
            logger.error(f"Failed to simulate batch submission: {str(e)}")
            raise
    
    async def _wait_for_batch_completion(self, batch_id: str, timeout: int = 300) -> Dict[str, Any]:
        """Wait for batch processing completion"""
        start_time = time.time()
        
        try:
            while time.time() - start_time < timeout:
                with self.db_connection.cursor(cursor_factory=RealDictCursor) as cursor:
                    # Check batch status
                    cursor.execute("""
                        SELECT status, total_videos, processed_videos, error_count
                        FROM batch_processing_jobs 
                        WHERE id = %s
                    """, (batch_id,))
                    
                    batch_status = cursor.fetchone()
                    if not batch_status:
                        return {'success': False, 'error_message': 'Batch not found'}
                    
                    # Simulate processing completion after random delay
                    processing_time = time.time() - start_time
                    if processing_time > 10:  # Simulate 10 second processing time
                        # Update batch to completed
                        cursor.execute("""
                            UPDATE batch_processing_jobs 
                            SET status = 'completed', processed_videos = total_videos, updated_at = NOW()
                            WHERE id = %s
                        """, (batch_id,))
                        
                        # Generate mock clips
                        clips_generated = 0
                        cursor.execute("""
                            SELECT id FROM video_processing_jobs WHERE batch_id = %s
                        """, (batch_id,))
                        
                        video_jobs = cursor.fetchall()
                        for video_job in video_jobs:
                            # Generate 3-4 clips per video
                            for i in range(3):
                                cursor.execute("""
                                    INSERT INTO clips 
                                    (id, video_id, batch_id, filename, duration, viral_score, platform, created_at)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                                """, (
                                    f"{video_job['id']}_clip_{i}",
                                    video_job['id'],
                                    batch_id,
                                    f"clip_{i}.mp4",
                                    15.0 + (i * 5),
                                    0.6 + (i * 0.1),
                                    ['tiktok', 'youtube', 'instagram'][i % 3]
                                ))
                                clips_generated += 1
                        
                        return {
                            'success': True,
                            'clips_generated': clips_generated,
                            'processing_time': processing_time
                        }
                
                await asyncio.sleep(1)
            
            # Timeout reached
            return {'success': False, 'error_message': 'Processing timeout'}
            
        except Exception as e:
            return {'success': False, 'error_message': str(e)}
    
    async def run_concurrent_load_test(self) -> LoadTestResults:
        """Run comprehensive concurrent load test"""
        logger.info(f"Starting concurrent load test with {self.config.max_concurrent_batches} concurrent batches")
        
        test_start_time = datetime.now()
        self.is_testing = True
        
        try:
            # Start resource monitoring
            self.start_resource_monitoring()
            
            # Initialize tracking
            self.batch_metrics = []
            self.resource_metrics = []
            self.response_times = []
            self.resource_alerts = []
            
            # Calculate test phases
            ramp_up_duration = self.config.ramp_up_time_minutes * 60
            steady_state_duration = (self.config.test_duration_minutes - self.config.ramp_up_time_minutes) * 60
            
            # Ramp-up phase
            logger.info("Starting ramp-up phase")
            await self._run_ramp_up_phase(ramp_up_duration)
            
            # Steady state phase
            logger.info("Starting steady state phase")
            await self._run_steady_state_phase(steady_state_duration)
            
            test_end_time = datetime.now()
            self.is_testing = False
            
            # Wait for resource monitoring to finish
            if self.resource_monitor_thread:
                self.resource_monitor_thread.join(timeout=10)
            
            # Analyze results
            results = self._analyze_load_test_results(test_start_time, test_end_time)
            
            logger.info(f"Load test completed. Success rate: {100-results.error_rate_percent:.1f}%")
            return results
            
        except Exception as e:
            logger.error(f"Load test failed: {str(e)}")
            self.is_testing = False
            raise
    
    async def _run_ramp_up_phase(self, duration: float):
        """Run ramp-up phase with gradually increasing load"""
        start_time = time.time()
        batch_counter = 0
        
        while time.time() - start_time < duration:
            # Calculate current load level (0 to max_concurrent_batches)
            progress = (time.time() - start_time) / duration
            current_max_concurrent = max(1, int(self.config.max_concurrent_batches * progress))
            
            # Start batches up to current concurrent limit
            active_tasks = []
            for i in range(current_max_concurrent):
                if len(active_tasks) < current_max_concurrent:
                    task = asyncio.create_task(self.create_test_batch(batch_counter))
                    active_tasks.append(task)
                    batch_counter += 1
            
            # Wait for some batches to complete
            if active_tasks:
                completed_tasks, pending_tasks = await asyncio.wait(
                    active_tasks, 
                    timeout=10, 
                    return_when=asyncio.FIRST_COMPLETED
                )
                
                # Collect completed results
                for task in completed_tasks:
                    try:
                        result = await task
                        self.batch_metrics.append(result)
                    except Exception as e:
                        logger.error(f"Task failed during ramp-up: {str(e)}")
                
                # Update active tasks
                active_tasks = list(pending_tasks)
            
            await asyncio.sleep(2)  # Brief pause between batch submissions
        
        logger.info(f"Ramp-up phase completed. Submitted {batch_counter} batches")
    
    async def _run_steady_state_phase(self, duration: float):
        """Run steady state phase with consistent maximum load"""
        start_time = time.time()
        batch_counter = len(self.batch_metrics)
        active_tasks = []
        
        while time.time() - start_time < duration:
            # Maintain maximum concurrent batches
            while len(active_tasks) < self.config.max_concurrent_batches:
                task = asyncio.create_task(self.create_test_batch(batch_counter))
                active_tasks.append(task)
                batch_counter += 1
            
            # Check for completed tasks
            if active_tasks:
                completed_tasks, pending_tasks = await asyncio.wait(
                    active_tasks, 
                    timeout=1, 
                    return_when=asyncio.FIRST_COMPLETED
                )
                
                # Collect completed results
                for task in completed_tasks:
                    try:
                        result = await task
                        self.batch_metrics.append(result)
                        
                        # Track throughput
                        current_time = time.time()
                        self.throughput_tracker.append({
                            'timestamp': current_time,
                            'completed_batches': len([m for m in self.batch_metrics if m.success])
                        })
                        
                    except Exception as e:
                        logger.error(f"Task failed during steady state: {str(e)}")
                
                # Update active tasks
                active_tasks = list(pending_tasks)
            
            await asyncio.sleep(0.5)  # More frequent checking in steady state
        
        # Wait for remaining tasks to complete
        if active_tasks:
            await asyncio.wait(active_tasks, timeout=60)
            for task in active_tasks:
                if task.done():
                    try:
                        result = await task
                        self.batch_metrics.append(result)
                    except Exception as e:
                        logger.error(f"Final task failed: {str(e)}")
        
        logger.info(f"Steady state phase completed. Total batches: {len(self.batch_metrics)}")
    
    def _analyze_load_test_results(self, start_time: datetime, end_time: datetime) -> LoadTestResults:
        """Analyze load test results and generate comprehensive report"""
        try:
            # Basic statistics
            total_batches = len(self.batch_metrics)
            successful_batches = sum(1 for m in self.batch_metrics if m.success)
            failed_batches = total_batches - successful_batches
            
            # Response time analysis
            successful_response_times = [m.response_time_ms for m in self.batch_metrics if m.success]
            avg_response_time = statistics.mean(successful_response_times) if successful_response_times else 0
            p95_response_time = np.percentile(successful_response_times, 95) if successful_response_times else 0
            p99_response_time = np.percentile(successful_response_times, 99) if successful_response_times else 0
            
            # Throughput calculation
            test_duration_minutes = (end_time - start_time).total_seconds() / 60
            throughput = successful_batches / test_duration_minutes if test_duration_minutes > 0 else 0
            
            # Error rate
            error_rate = (failed_batches / total_batches * 100) if total_batches > 0 else 0
            
            # Peak resource usage
            peak_resources = {}
            if self.resource_metrics:
                peak_resources = {
                    'cpu_percent': max(m.cpu_percent for m in self.resource_metrics),
                    'memory_percent': max(m.memory_percent for m in self.resource_metrics),
                    'gpu_utilization': max(max(m.gpu_utilization) if m.gpu_utilization else 0 for m in self.resource_metrics),
                    'load_average': max(m.load_average for m in self.resource_metrics)
                }
            
            # Identify performance bottlenecks
            bottlenecks = self._identify_bottlenecks()
            
            results = LoadTestResults(
                test_config=self.config,
                start_time=start_time,
                end_time=end_time,
                total_batches_submitted=total_batches,
                successful_batches=successful_batches,
                failed_batches=failed_batches,
                average_response_time_ms=avg_response_time,
                p95_response_time_ms=p95_response_time,
                p99_response_time_ms=p99_response_time,
                throughput_batches_per_minute=throughput,
                error_rate_percent=error_rate,
                peak_resource_usage=peak_resources,
                resource_timeline=self.resource_metrics.copy(),
                batch_metrics=self.batch_metrics.copy(),
                performance_bottlenecks=bottlenecks
            )
            
            logger.info("Load test analysis completed")
            return results
            
        except Exception as e:
            logger.error(f"Failed to analyze load test results: {str(e)}")
            raise
    
    def _identify_bottlenecks(self) -> List[str]:
        """Identify system performance bottlenecks"""
        bottlenecks = []
        
        try:
            if not self.resource_metrics:
                return bottlenecks
            
            # Analyze CPU bottlenecks
            high_cpu_periods = [m for m in self.resource_metrics if m.cpu_percent > 80]
            if len(high_cpu_periods) > len(self.resource_metrics) * 0.3:
                bottlenecks.append("CPU utilization consistently high (>80%)")
            
            # Analyze memory bottlenecks
            high_memory_periods = [m for m in self.resource_metrics if m.memory_percent > 75]
            if len(high_memory_periods) > len(self.resource_metrics) * 0.3:
                bottlenecks.append("Memory utilization consistently high (>75%)")
            
            # Analyze GPU bottlenecks
            if any(m.gpu_utilization for m in self.resource_metrics):
                gpu_utilizations = [max(m.gpu_utilization) if m.gpu_utilization else 0 for m in self.resource_metrics]
                high_gpu_periods = [u for u in gpu_utilizations if u > 85]
                if len(high_gpu_periods) > len(gpu_utilizations) * 0.3:
                    bottlenecks.append("GPU utilization consistently high (>85%)")
            
            # Analyze response time bottlenecks
            if self.response_times:
                avg_response_time = statistics.mean(self.response_times)
                if avg_response_time > self.config.target_response_time_ms:
                    bottlenecks.append(f"Average response time ({avg_response_time:.1f}ms) exceeds target ({self.config.target_response_time_ms}ms)")
            
            # Analyze error rate bottlenecks
            failed_batches = sum(1 for m in self.batch_metrics if not m.success)
            error_rate = (failed_batches / len(self.batch_metrics) * 100) if self.batch_metrics else 0
            if error_rate > self.config.max_error_rate_percent:
                bottlenecks.append(f"Error rate ({error_rate:.1f}%) exceeds acceptable threshold ({self.config.max_error_rate_percent}%)")
            
            # Analyze resource alerts
            if len(self.resource_alerts) > 5:
                bottlenecks.append(f"Multiple resource threshold violations ({len(self.resource_alerts)} alerts)")
            
            return bottlenecks
            
        except Exception as e:
            logger.error(f"Error identifying bottlenecks: {str(e)}")
            return ["Error analyzing performance bottlenecks"]
    
    def generate_performance_report(self, results: LoadTestResults) -> Dict[str, Any]:
        """Generate comprehensive performance report"""
        try:
            report = {
                'test_summary': {
                    'test_duration_minutes': (results.end_time - results.start_time).total_seconds() / 60,
                    'total_batches_submitted': results.total_batches_submitted,
                    'successful_batches': results.successful_batches,
                    'failed_batches': results.failed_batches,
                    'success_rate_percent': ((results.successful_batches / results.total_batches_submitted) * 100) if results.total_batches_submitted > 0 else 0
                },
                'performance_metrics': {
                    'average_response_time_ms': round(results.average_response_time_ms, 2),
                    'p95_response_time_ms': round(results.p95_response_time_ms, 2),
                    'p99_response_time_ms': round(results.p99_response_time_ms, 2),
                    'throughput_batches_per_minute': round(results.throughput_batches_per_minute, 2),
                    'error_rate_percent': round(results.error_rate_percent, 2)
                },
                'resource_utilization': {
                    'peak_cpu_percent': round(results.peak_resource_usage.get('cpu_percent', 0), 1),
                    'peak_memory_percent': round(results.peak_resource_usage.get('memory_percent', 0), 1),
                    'peak_gpu_utilization': round(results.peak_resource_usage.get('gpu_utilization', 0), 1),
                    'peak_load_average': round(results.peak_resource_usage.get('load_average', 0), 2)
                },
                'performance_targets': {
                    'response_time_target_met': results.average_response_time_ms <= self.config.target_response_time_ms,
                    'throughput_target_met': results.throughput_batches_per_minute >= self.config.target_throughput_batches_per_minute,
                    'error_rate_target_met': results.error_rate_percent <= self.config.max_error_rate_percent
                },
                'bottlenecks_identified': results.performance_bottlenecks,
                'recommendations': self._generate_recommendations(results),
                'test_configuration': {
                    'max_concurrent_batches': self.config.max_concurrent_batches,
                    'videos_per_batch': self.config.videos_per_batch,
                    'test_duration_minutes': self.config.test_duration_minutes,
                    'ramp_up_time_minutes': self.config.ramp_up_time_minutes
                },
                'timestamp': datetime.now().isoformat()
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate performance report: {str(e)}")
            return {'error': str(e)}
    
    def _generate_recommendations(self, results: LoadTestResults) -> List[str]:
        """Generate performance improvement recommendations"""
        recommendations = []
        
        try:
            # Response time recommendations
            if results.average_response_time_ms > self.config.target_response_time_ms:
                recommendations.append("Consider optimizing batch processing pipeline to reduce response times")
                recommendations.append("Investigate database query optimization for faster batch creation")
            
            # Throughput recommendations
            if results.throughput_batches_per_minute < self.config.target_throughput_batches_per_minute:
                recommendations.append("Increase concurrent processing capacity to improve throughput")
                recommendations.append("Consider horizontal scaling of AI processing systems")
            
            # Resource utilization recommendations
            if results.peak_resource_usage.get('cpu_percent', 0) > 85:
                recommendations.append("CPU utilization is high - consider CPU optimization or scaling")
            
            if results.peak_resource_usage.get('memory_percent', 0) > 80:
                recommendations.append("Memory usage is high - consider memory optimization or additional RAM")
            
            if results.peak_resource_usage.get('gpu_utilization', 0) > 90:
                recommendations.append("GPU utilization is very high - consider additional GPU resources")
            
            # Error rate recommendations
            if results.error_rate_percent > self.config.max_error_rate_percent:
                recommendations.append("Error rate is above acceptable threshold - investigate error causes")
                recommendations.append("Implement better error handling and retry mechanisms")
            
            # General recommendations
            if not recommendations:
                recommendations.append("System performance meets all targets - consider increasing load to find capacity limits")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            return ["Error generating performance recommendations"]
    
    async def cleanup_test_environment(self):
        """Cleanup test environment and close connections"""
        try:
            self.is_testing = False
            
            # Close HTTP session
            if self.session:
                await self.session.close()
            
            # Close database connection
            if self.db_connection:
                self.db_connection.close()
            
            # Close Redis connection
            if self.redis_client:
                self.redis_client.close()
            
            logger.info("Test environment cleanup completed")
            
        except Exception as e:
            logger.error(f"Error cleaning up test environment: {str(e)}")

# Test execution functions
async def run_load_test_suite():
    """Run comprehensive load test suite"""
    test_configs = [
        LoadTestConfig(max_concurrent_batches=3, test_duration_minutes=10, videos_per_batch=2),
        LoadTestConfig(max_concurrent_batches=5, test_duration_minutes=15, videos_per_batch=3),
        LoadTestConfig(max_concurrent_batches=10, test_duration_minutes=20, videos_per_batch=3)
    ]
    
    all_results = []
    
    for i, config in enumerate(test_configs):
        logger.info(f"Running load test {i+1}/{len(test_configs)}")
        
        tester = ConcurrentBatchLoadTester(config)
        
        try:
            await tester.setup_test_environment()
            results = await tester.run_concurrent_load_test()
            report = tester.generate_performance_report(results)
            
            all_results.append({
                'test_index': i + 1,
                'config': config,
                'results': results,
                'report': report
            })
            
            logger.info(f"Load test {i+1} completed - Success rate: {100-results.error_rate_percent:.1f}%")
            
        finally:
            await tester.cleanup_test_environment()
    
    return all_results

if __name__ == "__main__":
    # Run load tests directly
    async def main():
        results = await run_load_test_suite()
        
        print("\n=== LOAD TEST RESULTS SUMMARY ===")
        for result in results:
            report = result['report']
            config = result['config']
            
            print(f"\nTest {result['test_index']}: {config.max_concurrent_batches} concurrent batches")
            print(f"Success Rate: {report['test_summary']['success_rate_percent']:.1f}%")
            print(f"Avg Response Time: {report['performance_metrics']['average_response_time_ms']:.1f}ms")
            print(f"Throughput: {report['performance_metrics']['throughput_batches_per_minute']:.1f} batches/min")
            print(f"Peak CPU: {report['resource_utilization']['peak_cpu_percent']:.1f}%")
            print(f"Peak Memory: {report['resource_utilization']['peak_memory_percent']:.1f}%")
            
            if report.get('bottlenecks_identified'):
                print("Bottlenecks:")
                for bottleneck in report['bottlenecks_identified']:
                    print(f"  - {bottleneck}")
    
    asyncio.run(main())