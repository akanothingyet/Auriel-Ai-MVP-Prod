"""
AI Performance Benchmarking Framework
Checkpoint 15.1.4: Create performance benchmarking for all AI operations

This module provides comprehensive performance benchmarking for all AI operations including:
- Baseline performance measurement framework
- Performance regression testing capabilities  
- Performance comparison and trend analysis
- Automated performance validation and alerting
"""

import pytest
import asyncio
import json
import time
import uuid
import statistics
import sqlite3
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
import httpx
import numpy as np
import threading
import concurrent.futures
import psutil
import gc
import resource
from contextlib import contextmanager

# Performance Benchmark Configuration Classes
@dataclass
class BenchmarkConfig:
    """Configuration for performance benchmarking"""
    benchmark_id: str
    name: str
    description: str
    operation_type: str  # inference, training, preprocessing, postprocessing
    target_model: str
    expected_latency_ms: float
    expected_throughput_ops_per_sec: float
    resource_limits: Dict[str, float]  # memory_mb, cpu_percent, gpu_percent
    sla_requirements: Dict[str, float]  # p95_latency_ms, p99_latency_ms, avg_latency_ms
    test_duration_seconds: int = 60
    warmup_requests: int = 10
    
@dataclass
class PerformanceMetrics:
    """Performance metrics collection"""
    operation_id: str
    latency_ms: float
    throughput_ops_per_sec: float
    memory_usage_mb: float
    cpu_usage_percent: float
    gpu_usage_percent: float = 0.0
    gpu_memory_mb: float = 0.0
    network_io_mb: float = 0.0
    disk_io_mb: float = 0.0
    error_rate: float = 0.0
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

@dataclass
class BenchmarkResult:
    """Benchmark execution result"""
    benchmark_id: str
    model_name: str
    operation_type: str
    test_duration_seconds: int
    total_operations: int
    successful_operations: int
    failed_operations: int
    
    # Latency metrics
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    max_latency_ms: float
    min_latency_ms: float
    
    # Throughput metrics
    avg_throughput_ops_per_sec: float
    peak_throughput_ops_per_sec: float
    
    # Resource utilization
    avg_memory_usage_mb: float
    peak_memory_usage_mb: float
    avg_cpu_usage_percent: float
    peak_cpu_usage_percent: float
    avg_gpu_usage_percent: float = 0.0
    peak_gpu_usage_percent: float = 0.0
    
    # SLA compliance
    sla_compliance: Dict[str, bool]
    performance_score: float  # 0-100 score
    
    # Metadata
    baseline_comparison: Optional[Dict[str, float]] = None
    regression_detected: bool = False
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

class AIPerformanceBenchmarkFramework:
    """
    Comprehensive performance benchmarking framework for AI operations
    Measures baseline performance, detects regressions, and validates SLA compliance
    """
    
    def __init__(self, base_url: str = "http://localhost:54321/functions/v1"):
        self.base_url = base_url
        self.benchmark_results: List[BenchmarkResult] = []
        self.baseline_metrics: Dict[str, BenchmarkResult] = {}
        self.db_path = "ai_performance_benchmarks.db"
        self._init_database()
        
        # Performance monitoring setup
        self.monitoring_active = False
        self.performance_data: List[PerformanceMetrics] = []
        
        # Benchmark configurations
        self.benchmark_configs = self._define_benchmark_configs()
        
        # AI Operations Registry
        self.ai_operations = {
            "viral-prediction": {
                "endpoint": f"{base_url}/predict-viral-score",
                "operation_type": "inference",
                "expected_latency_ms": 2000,
                "expected_throughput": 10.0,
                "resource_intensive": True,
                "gpu_required": True
            },
            "pattern-recognition": {
                "endpoint": f"{base_url}/recognize-patterns",
                "operation_type": "inference", 
                "expected_latency_ms": 3000,
                "expected_throughput": 8.0,
                "resource_intensive": True,
                "gpu_required": True
            },
            "content-moderation": {
                "endpoint": f"{base_url}/moderate-content",
                "operation_type": "inference",
                "expected_latency_ms": 1500,
                "expected_throughput": 15.0,
                "resource_intensive": False,
                "gpu_required": False
            },
            "video-processing": {
                "endpoint": f"{base_url}/process-video",
                "operation_type": "preprocessing",
                "expected_latency_ms": 5000,
                "expected_throughput": 5.0,
                "resource_intensive": True,
                "gpu_required": True
            },
            "ml-inference": {
                "endpoint": f"{base_url}/ml-inference",
                "operation_type": "inference",
                "expected_latency_ms": 1000,
                "expected_throughput": 20.0,
                "resource_intensive": False,
                "gpu_required": False
            },
            "batch-processing": {
                "endpoint": f"{base_url}/batch-process",
                "operation_type": "batch",
                "expected_latency_ms": 10000,
                "expected_throughput": 2.0,
                "resource_intensive": True,
                "gpu_required": True
            }
        }
    
    def _init_database(self):
        """Initialize SQLite database for benchmark results storage"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS benchmark_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    benchmark_id TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    operation_type TEXT NOT NULL,
                    test_duration_seconds INTEGER,
                    total_operations INTEGER,
                    successful_operations INTEGER,
                    failed_operations INTEGER,
                    avg_latency_ms REAL,
                    p95_latency_ms REAL,
                    p99_latency_ms REAL,
                    avg_throughput_ops_per_sec REAL,
                    avg_memory_usage_mb REAL,
                    avg_cpu_usage_percent REAL,
                    performance_score REAL,
                    sla_compliance TEXT,
                    regression_detected BOOLEAN,
                    timestamp TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS performance_baselines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation_name TEXT UNIQUE NOT NULL,
                    baseline_latency_ms REAL,
                    baseline_throughput_ops_per_sec REAL,
                    baseline_memory_mb REAL,
                    baseline_cpu_percent REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS performance_trends (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation_name TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    metric_value REAL,
                    timestamp TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
    
    def _define_benchmark_configs(self) -> List[BenchmarkConfig]:
        """Define comprehensive benchmark configurations"""
        return [
            BenchmarkConfig(
                benchmark_id="viral_pred_baseline",
                name="Viral Prediction Baseline Performance",
                description="Baseline performance measurement for viral score prediction",
                operation_type="inference",
                target_model="viral-prediction",
                expected_latency_ms=2000.0,
                expected_throughput_ops_per_sec=10.0,
                resource_limits={
                    "memory_mb": 1024.0,
                    "cpu_percent": 80.0,
                    "gpu_percent": 90.0
                },
                sla_requirements={
                    "p95_latency_ms": 2500.0,
                    "p99_latency_ms": 3000.0,
                    "avg_latency_ms": 2000.0
                },
                test_duration_seconds=120,
                warmup_requests=20
            ),
            BenchmarkConfig(
                benchmark_id="pattern_rec_baseline",
                name="Pattern Recognition Baseline Performance", 
                description="Baseline performance measurement for pattern recognition",
                operation_type="inference",
                target_model="pattern-recognition",
                expected_latency_ms=3000.0,
                expected_throughput_ops_per_sec=8.0,
                resource_limits={
                    "memory_mb": 1536.0,
                    "cpu_percent": 75.0,
                    "gpu_percent": 95.0
                },
                sla_requirements={
                    "p95_latency_ms": 4000.0,
                    "p99_latency_ms": 5000.0,
                    "avg_latency_ms": 3000.0
                },
                test_duration_seconds=120,
                warmup_requests=15
            ),
            BenchmarkConfig(
                benchmark_id="content_mod_baseline",
                name="Content Moderation Baseline Performance",
                description="Baseline performance measurement for content moderation",
                operation_type="inference",
                target_model="content-moderation",
                expected_latency_ms=1500.0,
                expected_throughput_ops_per_sec=15.0,
                resource_limits={
                    "memory_mb": 512.0,
                    "cpu_percent": 60.0,
                    "gpu_percent": 0.0  # CPU-only
                },
                sla_requirements={
                    "p95_latency_ms": 2000.0,
                    "p99_latency_ms": 2500.0,
                    "avg_latency_ms": 1500.0
                },
                test_duration_seconds=90,
                warmup_requests=25
            ),
            BenchmarkConfig(
                benchmark_id="video_proc_baseline",
                name="Video Processing Baseline Performance",
                description="Baseline performance measurement for video processing",
                operation_type="preprocessing",
                target_model="video-processing",
                expected_latency_ms=5000.0,
                expected_throughput_ops_per_sec=5.0,
                resource_limits={
                    "memory_mb": 2048.0,
                    "cpu_percent": 85.0,
                    "gpu_percent": 95.0
                },
                sla_requirements={
                    "p95_latency_ms": 7000.0,
                    "p99_latency_ms": 8000.0,
                    "avg_latency_ms": 5000.0
                },
                test_duration_seconds=180,
                warmup_requests=10
            ),
            BenchmarkConfig(
                benchmark_id="ml_inference_baseline",
                name="ML Inference Baseline Performance",
                description="Baseline performance measurement for generic ML inference",
                operation_type="inference",
                target_model="ml-inference",
                expected_latency_ms=1000.0,
                expected_throughput_ops_per_sec=20.0,
                resource_limits={
                    "memory_mb": 768.0,
                    "cpu_percent": 70.0,
                    "gpu_percent": 50.0
                },
                sla_requirements={
                    "p95_latency_ms": 1500.0,
                    "p99_latency_ms": 2000.0,
                    "avg_latency_ms": 1000.0
                },
                test_duration_seconds=90,
                warmup_requests=30
            ),
            BenchmarkConfig(
                benchmark_id="batch_proc_baseline",
                name="Batch Processing Baseline Performance",
                description="Baseline performance measurement for batch processing",
                operation_type="batch",
                target_model="batch-processing",
                expected_latency_ms=10000.0,
                expected_throughput_ops_per_sec=2.0,
                resource_limits={
                    "memory_mb": 3072.0,
                    "cpu_percent": 90.0,
                    "gpu_percent": 95.0
                },
                sla_requirements={
                    "p95_latency_ms": 15000.0,
                    "p99_latency_ms": 20000.0,
                    "avg_latency_ms": 10000.0
                },
                test_duration_seconds=300,
                warmup_requests=5
            )
        ]
    
    @contextmanager
    def _performance_monitor(self, operation_id: str):
        """Context manager for performance monitoring during benchmarks"""
        self.monitoring_active = True
        self.performance_data = []
        
        # Start monitoring thread
        monitor_thread = threading.Thread(
            target=self._monitor_system_resources,
            args=(operation_id,),
            daemon=True
        )
        monitor_thread.start()
        
        try:
            yield
        finally:
            self.monitoring_active = False
            monitor_thread.join(timeout=1)
    
    def _monitor_system_resources(self, operation_id: str):
        """Monitor system resources during benchmark execution"""
        while self.monitoring_active:
            try:
                # CPU and Memory metrics
                cpu_percent = psutil.cpu_percent()
                memory = psutil.virtual_memory()
                memory_mb = memory.used / (1024 * 1024)
                
                # Network I/O
                net_io = psutil.net_io_counters()
                network_mb = (net_io.bytes_sent + net_io.bytes_recv) / (1024 * 1024)
                
                # Disk I/O  
                disk_io = psutil.disk_io_counters()
                disk_mb = (disk_io.read_bytes + disk_io.write_bytes) / (1024 * 1024) if disk_io else 0
                
                # GPU metrics (mock implementation)
                gpu_percent, gpu_memory_mb = self._get_gpu_metrics()
                
                metrics = PerformanceMetrics(
                    operation_id=operation_id,
                    latency_ms=0,  # Will be set by calling function
                    throughput_ops_per_sec=0,  # Will be set by calling function
                    memory_usage_mb=memory_mb,
                    cpu_usage_percent=cpu_percent,
                    gpu_usage_percent=gpu_percent,
                    gpu_memory_mb=gpu_memory_mb,
                    network_io_mb=network_mb,
                    disk_io_mb=disk_mb
                )
                
                self.performance_data.append(metrics)
                time.sleep(0.5)  # Sample every 500ms
                
            except Exception as e:
                print(f"Resource monitoring error: {e}")
                break
    
    def _get_gpu_metrics(self) -> Tuple[float, float]:
        """Get GPU utilization metrics (mock implementation)"""
        try:
            # Mock GPU metrics - in real implementation, use nvidia-ml-py or similar
            gpu_percent = np.random.uniform(10, 95)
            gpu_memory_mb = np.random.uniform(500, 2000)
            return gpu_percent, gpu_memory_mb
        except Exception:
            return 0.0, 0.0
    
    async def run_benchmark(self, config: BenchmarkConfig) -> BenchmarkResult:
        """Execute performance benchmark for specific configuration"""
        print(f"🏃 Running benchmark: {config.name}")
        
        # Get operation configuration
        operation_config = self.ai_operations.get(config.target_model)
        if not operation_config:
            raise ValueError(f"Unknown operation: {config.target_model}")
        
        # Warmup phase
        print(f"  🔥 Warming up with {config.warmup_requests} requests...")
        await self._warmup_phase(operation_config["endpoint"], config.warmup_requests)
        
        # Initialize metrics
        latencies = []
        throughput_measurements = []
        successful_ops = 0
        failed_ops = 0
        start_time = time.time()
        
        # Performance monitoring
        with self._performance_monitor(config.benchmark_id):
            print(f"  📊 Executing benchmark for {config.test_duration_seconds} seconds...")
            
            # Benchmark execution loop
            end_time = start_time + config.test_duration_seconds
            
            while time.time() < end_time:
                batch_start = time.time()
                batch_tasks = []
                
                # Create batch of concurrent requests
                batch_size = min(10, int(operation_config["expected_throughput"]))
                for _ in range(batch_size):
                    task = asyncio.create_task(
                        self._execute_operation(operation_config["endpoint"])
                    )
                    batch_tasks.append(task)
                
                # Wait for batch completion
                try:
                    batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                    
                    # Process batch results
                    for result in batch_results:
                        if isinstance(result, Exception):
                            failed_ops += 1
                        else:
                            successful_ops += 1
                            latencies.append(result["latency_ms"])
                    
                    # Calculate batch throughput
                    batch_duration = time.time() - batch_start
                    batch_throughput = len([r for r in batch_results if not isinstance(r, Exception)]) / batch_duration
                    throughput_measurements.append(batch_throughput)
                    
                except Exception as e:
                    print(f"  ⚠️ Batch execution error: {e}")
                    failed_ops += batch_size
                
                # Small delay to prevent overwhelming the system
                await asyncio.sleep(0.1)
        
        # Calculate performance metrics
        total_duration = time.time() - start_time
        total_ops = successful_ops + failed_ops
        
        # Latency statistics
        if latencies:
            avg_latency = statistics.mean(latencies)
            p50_latency = statistics.median(latencies)
            p95_latency = np.percentile(latencies, 95)
            p99_latency = np.percentile(latencies, 99)
            max_latency = max(latencies)
            min_latency = min(latencies)
        else:
            avg_latency = p50_latency = p95_latency = p99_latency = max_latency = min_latency = 0
        
        # Throughput statistics
        if throughput_measurements:
            avg_throughput = statistics.mean(throughput_measurements)
            peak_throughput = max(throughput_measurements)
        else:
            avg_throughput = peak_throughput = 0
        
        # Resource utilization statistics
        if self.performance_data:
            avg_memory = statistics.mean([m.memory_usage_mb for m in self.performance_data])
            peak_memory = max([m.memory_usage_mb for m in self.performance_data])
            avg_cpu = statistics.mean([m.cpu_usage_percent for m in self.performance_data])
            peak_cpu = max([m.cpu_usage_percent for m in self.performance_data])
            avg_gpu = statistics.mean([m.gpu_usage_percent for m in self.performance_data])
            peak_gpu = max([m.gpu_usage_percent for m in self.performance_data])
        else:
            avg_memory = peak_memory = avg_cpu = peak_cpu = avg_gpu = peak_gpu = 0
        
        # SLA compliance check
        sla_compliance = self._check_sla_compliance(
            config.sla_requirements,
            avg_latency, p95_latency, p99_latency
        )
        
        # Performance score calculation
        performance_score = self._calculate_performance_score(
            config, avg_latency, avg_throughput, sla_compliance
        )
        
        # Create benchmark result
        result = BenchmarkResult(
            benchmark_id=config.benchmark_id,
            model_name=config.target_model,
            operation_type=config.operation_type,
            test_duration_seconds=int(total_duration),
            total_operations=total_ops,
            successful_operations=successful_ops,
            failed_operations=failed_ops,
            avg_latency_ms=avg_latency,
            p50_latency_ms=p50_latency,
            p95_latency_ms=p95_latency,
            p99_latency_ms=p99_latency,
            max_latency_ms=max_latency,
            min_latency_ms=min_latency,
            avg_throughput_ops_per_sec=avg_throughput,
            peak_throughput_ops_per_sec=peak_throughput,
            avg_memory_usage_mb=avg_memory,
            peak_memory_usage_mb=peak_memory,
            avg_cpu_usage_percent=avg_cpu,
            peak_cpu_usage_percent=peak_cpu,
            avg_gpu_usage_percent=avg_gpu,
            peak_gpu_usage_percent=peak_gpu,
            sla_compliance=sla_compliance,
            performance_score=performance_score
        )
        
        # Store result
        self.benchmark_results.append(result)
        self._store_benchmark_result(result)
        
        print(f"  ✅ Benchmark completed - Score: {performance_score:.1f}/100")
        return result
    
    async def _warmup_phase(self, endpoint: str, warmup_requests: int):
        """Execute warmup requests to stabilize performance"""
        tasks = []
        for _ in range(warmup_requests):
            task = asyncio.create_task(self._execute_operation(endpoint))
            tasks.append(task)
        
        try:
            await asyncio.gather(*tasks, return_exceptions=True)
            # Allow system to stabilize
            await asyncio.sleep(2)
        except Exception as e:
            print(f"  ⚠️ Warmup phase error: {e}")
    
    async def _execute_operation(self, endpoint: str) -> Dict[str, Any]:
        """Execute single AI operation and measure performance"""
        operation_start = time.time()
        
        try:
            # Generate test data based on operation type
            test_data = self._generate_test_data(endpoint)
            
            # Execute request
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(endpoint, json=test_data)
                
                operation_end = time.time()
                latency_ms = (operation_end - operation_start) * 1000
                
                return {
                    "latency_ms": latency_ms,
                    "status_code": response.status_code, 
                    "success": response.status_code == 200,
                    "response_size": len(response.content)
                }
                
        except Exception as e:
            operation_end = time.time()
            latency_ms = (operation_end - operation_start) * 1000
            
            return {
                "latency_ms": latency_ms,
                "status_code": 0,
                "success": False,
                "error": str(e)
            }
    
    def _generate_test_data(self, endpoint: str) -> Dict[str, Any]:
        """Generate appropriate test data for different AI operations"""
        if "predict-viral-score" in endpoint:
            return {
                "video_id": f"test_video_{uuid.uuid4().hex[:8]}",
                "video_url": "https://example.com/test_video.mp4",
                "video_metadata": {
                    "duration": 30,
                    "resolution": "1920x1080",
                    "tags": ["entertainment", "viral", "trending"]
                }
            }
        elif "recognize-patterns" in endpoint:
            return {
                "video_id": f"test_video_{uuid.uuid4().hex[:8]}",
                "analysis_type": "comprehensive",
                "pattern_types": ["visual", "audio", "engagement"]
            }
        elif "moderate-content" in endpoint:
            return {
                "content_id": f"test_content_{uuid.uuid4().hex[:8]}",
                "content_type": "video",
                "moderation_rules": ["nsfw", "violence", "hate_speech"]
            }
        elif "process-video" in endpoint:
            return {
                "video_id": f"test_video_{uuid.uuid4().hex[:8]}",
                "processing_options": {
                    "extract_clips": True,
                    "analyze_audio": True,
                    "detect_faces": True
                }
            }
        elif "ml-inference" in endpoint:
            return {
                "model_name": "test_model",
                "input_data": {
                    "features": [0.1, 0.2, 0.3, 0.4, 0.5]
                }
            }
        elif "batch-process" in endpoint:
            return {
                "batch_id": f"batch_{uuid.uuid4().hex[:8]}",
                "items": [
                    {"item_id": f"item_{i}", "data": f"test_data_{i}"}
                    for i in range(10)
                ]
            }
        else:
            return {"test_data": "generic_test_input"}
    
    def _check_sla_compliance(self, requirements: Dict[str, float], 
                            avg_latency: float, p95_latency: float, p99_latency: float) -> Dict[str, bool]:
        """Check SLA compliance for performance requirements"""
        compliance = {}
        
        if "avg_latency_ms" in requirements:
            compliance["avg_latency"] = avg_latency <= requirements["avg_latency_ms"]
        
        if "p95_latency_ms" in requirements:
            compliance["p95_latency"] = p95_latency <= requirements["p95_latency_ms"]
        
        if "p99_latency_ms" in requirements:
            compliance["p99_latency"] = p99_latency <= requirements["p99_latency_ms"]
        
        return compliance
    
    def _calculate_performance_score(self, config: BenchmarkConfig, avg_latency: float, 
                                   avg_throughput: float, sla_compliance: Dict[str, bool]) -> float:
        """Calculate overall performance score (0-100)"""
        score = 100.0
        
        # Latency score component (40% weight)
        expected_latency = config.expected_latency_ms
        if avg_latency > expected_latency:
            latency_penalty = min(40, (avg_latency - expected_latency) / expected_latency * 40)
            score -= latency_penalty
        
        # Throughput score component (30% weight)
        expected_throughput = config.expected_throughput_ops_per_sec
        if avg_throughput < expected_throughput:
            throughput_penalty = min(30, (expected_throughput - avg_throughput) / expected_throughput * 30)
            score -= throughput_penalty
        
        # SLA compliance score component (30% weight)
        if sla_compliance:
            compliance_rate = sum(sla_compliance.values()) / len(sla_compliance)
            score -= (1 - compliance_rate) * 30
        
        return max(0, score)
    
    def _store_benchmark_result(self, result: BenchmarkResult):
        """Store benchmark result in database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO benchmark_results 
                    (benchmark_id, model_name, operation_type, test_duration_seconds,
                     total_operations, successful_operations, failed_operations,
                     avg_latency_ms, p95_latency_ms, p99_latency_ms,
                     avg_throughput_ops_per_sec, avg_memory_usage_mb, avg_cpu_usage_percent,
                     performance_score, sla_compliance, regression_detected, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    result.benchmark_id,
                    result.model_name,
                    result.operation_type,
                    result.test_duration_seconds,
                    result.total_operations,
                    result.successful_operations,
                    result.failed_operations,
                    result.avg_latency_ms,
                    result.p95_latency_ms,
                    result.p99_latency_ms,
                    result.avg_throughput_ops_per_sec,
                    result.avg_memory_usage_mb,
                    result.avg_cpu_usage_percent,
                    result.performance_score,
                    json.dumps(result.sla_compliance),
                    result.regression_detected,
                    result.timestamp
                ))
        except Exception as e:
            print(f"Failed to store benchmark result: {e}")
    
    async def establish_baselines(self) -> Dict[str, BenchmarkResult]:
        """Establish performance baselines for all AI operations"""
        print("📏 Establishing performance baselines...")
        
        baselines = {}
        
        for config in self.benchmark_configs:
            try:
                print(f"  📊 Creating baseline for {config.target_model}...")
                result = await self.run_benchmark(config)
                baselines[config.target_model] = result
                
                # Store as baseline
                self._store_baseline(config.target_model, result)
                
            except Exception as e:
                print(f"  ❌ Failed to create baseline for {config.target_model}: {e}")
        
        self.baseline_metrics = baselines
        print(f"✅ Established {len(baselines)} performance baselines")
        
        return baselines
    
    def _store_baseline(self, operation_name: str, result: BenchmarkResult):
        """Store performance baseline in database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO performance_baselines 
                    (operation_name, baseline_latency_ms, baseline_throughput_ops_per_sec,
                     baseline_memory_mb, baseline_cpu_percent, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    operation_name,
                    result.avg_latency_ms,
                    result.avg_throughput_ops_per_sec,
                    result.avg_memory_usage_mb,
                    result.avg_cpu_usage_percent,
                    datetime.now().isoformat()
                ))
        except Exception as e:
            print(f"Failed to store baseline: {e}")
    
    async def detect_regressions(self, current_results: List[BenchmarkResult]) -> List[Dict[str, Any]]:
        """Detect performance regressions compared to baselines"""
        print("🔍 Detecting performance regressions...")
        
        regressions = []
        
        for result in current_results:
            baseline = self.baseline_metrics.get(result.model_name)
            if not baseline:
                print(f"  ⚠️ No baseline found for {result.model_name}")
                continue
            
            # Check for latency regression (>10% increase)
            latency_regression = result.avg_latency_ms > baseline.avg_latency_ms * 1.1
            
            # Check for throughput regression (>10% decrease)
            throughput_regression = result.avg_throughput_ops_per_sec < baseline.avg_throughput_ops_per_sec * 0.9
            
            # Check for memory regression (>20% increase)
            memory_regression = result.avg_memory_usage_mb > baseline.avg_memory_usage_mb * 1.2
            
            if latency_regression or throughput_regression or memory_regression:
                regression_info = {
                    "model_name": result.model_name,
                    "regression_types": [],
                    "severity": "low",
                    "details": {}
                }
                
                if latency_regression:
                    regression_info["regression_types"].append("latency")
                    regression_info["details"]["latency"] = {
                        "baseline_ms": baseline.avg_latency_ms,
                        "current_ms": result.avg_latency_ms,
                        "increase_percent": ((result.avg_latency_ms - baseline.avg_latency_ms) / baseline.avg_latency_ms) * 100
                    }
                
                if throughput_regression:
                    regression_info["regression_types"].append("throughput")
                    regression_info["details"]["throughput"] = {
                        "baseline_ops_per_sec": baseline.avg_throughput_ops_per_sec,
                        "current_ops_per_sec": result.avg_throughput_ops_per_sec,
                        "decrease_percent": ((baseline.avg_throughput_ops_per_sec - result.avg_throughput_ops_per_sec) / baseline.avg_throughput_ops_per_sec) * 100
                    }
                
                if memory_regression:
                    regression_info["regression_types"].append("memory")
                    regression_info["details"]["memory"] = {
                        "baseline_mb": baseline.avg_memory_usage_mb,
                        "current_mb": result.avg_memory_usage_mb,
                        "increase_percent": ((result.avg_memory_usage_mb - baseline.avg_memory_usage_mb) / baseline.avg_memory_usage_mb) * 100
                    }
                
                # Determine severity
                if len(regression_info["regression_types"]) >= 2:
                    regression_info["severity"] = "high"
                elif latency_regression and result.avg_latency_ms > baseline.avg_latency_ms * 1.5:
                    regression_info["severity"] = "high"
                else:
                    regression_info["severity"] = "medium"
                
                regressions.append(regression_info)
                result.regression_detected = True
                
                print(f"  🚨 Regression detected in {result.model_name}: {', '.join(regression_info['regression_types'])}")
        
        print(f"📊 Found {len(regressions)} performance regressions")
        return regressions
    
    async def analyze_performance_trends(self, days: int = 7) -> Dict[str, Any]:
        """Analyze performance trends over specified time period"""
        print(f"📈 Analyzing performance trends over {days} days...")
        
        trends = {}
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Get historical data
                cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
                
                cursor = conn.execute('''
                    SELECT model_name, avg_latency_ms, avg_throughput_ops_per_sec, 
                           avg_memory_usage_mb, performance_score, timestamp
                    FROM benchmark_results 
                    WHERE timestamp > ?
                    ORDER BY model_name, timestamp
                ''', (cutoff_date,))
                
                results = cursor.fetchall()
                
                # Group by model
                model_data = {}
                for row in results:
                    model_name = row[0]
                    if model_name not in model_data:
                        model_data[model_name] = []
                    model_data[model_name].append({
                        "latency_ms": row[1],
                        "throughput_ops_per_sec": row[2],
                        "memory_mb": row[3],
                        "performance_score": row[4],
                        "timestamp": row[5]
                    })
                
                # Analyze trends for each model
                for model_name, data in model_data.items():
                    if len(data) < 2:
                        continue
                    
                    # Calculate trends
                    latencies = [d["latency_ms"] for d in data]
                    throughputs = [d["throughput_ops_per_sec"] for d in data]
                    memory_usage = [d["memory_mb"] for d in data]
                    scores = [d["performance_score"] for d in data]
                    
                    trends[model_name] = {
                        "latency_trend": self._calculate_trend(latencies),
                        "throughput_trend": self._calculate_trend(throughputs),
                        "memory_trend": self._calculate_trend(memory_usage),
                        "performance_score_trend": self._calculate_trend(scores),
                        "data_points": len(data),
                        "trend_period_days": days
                    }
                    
        except Exception as e:
            print(f"Error analyzing trends: {e}")
            
        return trends
    
    def _calculate_trend(self, values: List[float]) -> Dict[str, Any]:
        """Calculate trend direction and magnitude for a series of values"""
        if len(values) < 2:
            return {"direction": "stable", "magnitude": 0, "confidence": "low"}
        
        # Simple linear trend calculation
        x = list(range(len(values)))
        n = len(values)
        
        # Calculate slope (trend)
        sum_x = sum(x)
        sum_y = sum(values)
        sum_xy = sum(x[i] * values[i] for i in range(n))
        sum_x2 = sum(x[i] ** 2 for i in range(n))
        
        if n * sum_x2 - sum_x ** 2 == 0:
            slope = 0
        else:
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
        
        # Determine direction and magnitude
        if abs(slope) < 0.1:
            direction = "stable"
            magnitude = 0
        elif slope > 0:
            direction = "increasing"
            magnitude = slope
        else:
            direction = "decreasing"
            magnitude = abs(slope)
        
        # Confidence based on data points and consistency
        confidence = "high" if n >= 5 else "medium" if n >= 3 else "low"
        
        return {
            "direction": direction,
            "magnitude": magnitude,
            "confidence": confidence,
            "slope": slope
        }
    
    async def run_comprehensive_benchmarks(self) -> Dict[str, Any]:
        """Run comprehensive performance benchmarking for all AI operations"""
        print("🚀 Starting comprehensive AI performance benchmarking...")
        
        # Establish baselines if not exists
        if not self.baseline_metrics:
            await self.establish_baselines()
        
        # Run current benchmarks
        current_results = []
        for config in self.benchmark_configs:
            try:
                result = await self.run_benchmark(config)
                current_results.append(result)
            except Exception as e:
                print(f"❌ Benchmark failed for {config.target_model}: {e}")
        
        # Detect regressions
        regressions = await self.detect_regressions(current_results)
        
        # Analyze trends
        trends = await self.analyze_performance_trends()
        
        # Compile comprehensive results
        benchmark_summary = {
            "benchmark_session": {
                "timestamp": datetime.now().isoformat(),
                "total_benchmarks": len(current_results),
                "successful_benchmarks": len([r for r in current_results if r.performance_score > 0]),
                "failed_benchmarks": len([r for r in current_results if r.performance_score == 0])
            },
            "performance_summary": {
                "average_performance_score": statistics.mean([r.performance_score for r in current_results]) if current_results else 0,
                "best_performing_model": max(current_results, key=lambda x: x.performance_score).model_name if current_results else None,
                "worst_performing_model": min(current_results, key=lambda x: x.performance_score).model_name if current_results else None,
                "sla_compliance_rate": self._calculate_sla_compliance_rate(current_results)
            },
            "regression_analysis": {
                "regressions_detected": len(regressions),
                "high_severity_regressions": len([r for r in regressions if r["severity"] == "high"]),
                "regression_details": regressions
            },
            "performance_trends": trends,
            "detailed_results": [asdict(r) for r in current_results],
            "recommendations": self._generate_performance_recommendations(current_results, regressions)
        }
        
        print(f"✅ Comprehensive benchmarking completed!")
        print(f"📊 Average Performance Score: {benchmark_summary['performance_summary']['average_performance_score']:.1f}/100")
        print(f"🚨 Regressions Detected: {len(regressions)}")
        
        return benchmark_summary
    
    def _calculate_sla_compliance_rate(self, results: List[BenchmarkResult]) -> float:
        """Calculate overall SLA compliance rate"""
        if not results:
            return 0.0
        
        total_sla_checks = 0
        passed_sla_checks = 0
        
        for result in results:
            if result.sla_compliance:
                total_sla_checks += len(result.sla_compliance)
                passed_sla_checks += sum(result.sla_compliance.values())
        
        return passed_sla_checks / total_sla_checks if total_sla_checks > 0 else 0.0
    
    def _generate_performance_recommendations(self, results: List[BenchmarkResult], 
                                            regressions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate performance optimization recommendations"""
        recommendations = []
        
        # Analyze results for optimization opportunities
        for result in results:
            if result.performance_score < 80:
                recommendations.append({
                    "model": result.model_name,
                    "priority": "high" if result.performance_score < 60 else "medium",
                    "issue": "Low performance score",
                    "recommendation": f"Optimize {result.model_name} - current score: {result.performance_score:.1f}/100",
                    "specific_actions": self._get_specific_optimization_actions(result)
                })
        
        # Add regression-specific recommendations
        for regression in regressions:
            recommendations.append({
                "model": regression["model_name"],
                "priority": regression["severity"],
                "issue": f"Performance regression in {', '.join(regression['regression_types'])}",
                "recommendation": f"Address performance regression in {regression['model_name']}",
                "specific_actions": self._get_regression_fix_actions(regression)
            })
        
        return recommendations
    
    def _get_specific_optimization_actions(self, result: BenchmarkResult) -> List[str]:
        """Get specific optimization actions for a benchmark result"""
        actions = []
        
        if result.avg_latency_ms > result.p95_latency_ms * 0.8:  # High average latency
            actions.append("Investigate and optimize average response time")
        
        if result.peak_memory_usage_mb > result.avg_memory_usage_mb * 2:  # High memory spikes
            actions.append("Optimize memory usage to reduce spikes")
        
        if result.avg_cpu_usage_percent > 80:  # High CPU usage
            actions.append("Optimize CPU utilization")
        
        if result.failed_operations > 0:  # Error rate
            actions.append("Investigate and fix operation failures")
        
        return actions if actions else ["Review general performance optimization opportunities"]
    
    def _get_regression_fix_actions(self, regression: Dict[str, Any]) -> List[str]:
        """Get specific actions to fix performance regressions"""
        actions = []
        
        for regression_type in regression["regression_types"]:
            if regression_type == "latency":
                actions.append("Profile and optimize request processing pipeline")
            elif regression_type == "throughput":
                actions.append("Investigate bottlenecks limiting throughput")
            elif regression_type == "memory":
                actions.append("Review memory leaks and optimize memory usage")
        
        actions.append("Compare with baseline implementation to identify changes")
        return actions

# Test execution functions
async def test_performance_benchmarking():
    """Test AI performance benchmarking framework"""
    framework = AIPerformanceBenchmarkFramework()
    return await framework.run_comprehensive_benchmarks()

def test_benchmark_framework_init():
    """Test benchmark framework initialization"""
    framework = AIPerformanceBenchmarkFramework()
    
    # Verify framework initialization
    assert len(framework.benchmark_configs) > 0, "Benchmark configs should be defined"
    assert len(framework.ai_operations) > 0, "AI operations should be registered"
    
    # Verify database initialization
    assert Path(framework.db_path).exists(), "Database should be created"
    
    print("Performance benchmark framework initialization test passed!")

if __name__ == "__main__":
    # Run synchronous tests
    test_benchmark_framework_init()
    
    # Run async tests
    import asyncio
    asyncio.run(test_performance_benchmarking())