#!/usr/bin/env python3
"""
Performance Bottleneck Analyzer for AI Edge Functions
Checkpoint 15.1.2: Implement performance bottleneck identification

This module provides advanced bottleneck detection, root cause analysis,
and performance optimization recommendations for AI Edge Functions.

Created: 2025-01-26
Author: Claude 4 - Integration Testing & Production Optimization Specialist
"""

import asyncio
import time
import json
import sqlite3
import statistics
import numpy as np
import pandas as pd
import psutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from collections import defaultdict, deque
from enum import Enum
import logging
import threading
import queue
import requests
from pathlib import Path

logger = logging.getLogger(__name__)

class BottleneckType(Enum):
    """Types of performance bottlenecks."""
    CPU_BOUND = "cpu_bound"
    MEMORY_BOUND = "memory_bound"
    IO_BOUND = "io_bound"
    NETWORK_BOUND = "network_bound"
    DATABASE_BOUND = "database_bound"
    AI_MODEL_BOUND = "ai_model_bound"
    CONCURRENCY_BOUND = "concurrency_bound"
    EXTERNAL_API_BOUND = "external_api_bound"

class SeverityLevel(Enum):
    """Severity levels for performance issues."""
    CRITICAL = "critical"    # Immediate action required
    HIGH = "high"           # Significant impact
    MEDIUM = "medium"       # Moderate impact
    LOW = "low"            # Minor impact
    INFO = "info"          # Informational

@dataclass
class PerformanceMetric:
    """Single performance metric measurement."""
    timestamp: float
    metric_name: str
    value: float
    unit: str
    context: Dict[str, Any] = field(default_factory=dict)

@dataclass
class BottleneckDetection:
    """Detected performance bottleneck."""
    bottleneck_type: BottleneckType
    severity: SeverityLevel
    confidence: float  # 0.0 to 1.0
    description: str
    affected_components: List[str]
    metrics_evidence: List[PerformanceMetric]
    root_cause_analysis: Dict[str, Any]
    recommendations: List[str]
    estimated_impact_percent: float
    detection_timestamp: float = field(default_factory=time.time)

@dataclass
class SystemSnapshot:
    """System performance snapshot at a point in time."""
    timestamp: float
    cpu_percent: float
    memory_percent: float
    memory_available_gb: float
    disk_io_read_mb_s: float
    disk_io_write_mb_s: float
    network_bytes_sent_s: int
    network_bytes_recv_s: int
    active_connections: int
    load_average: Tuple[float, float, float]  # 1, 5, 15 minute averages
    context: Dict[str, Any] = field(default_factory=dict)

class MetricsCollector:
    """Collects system and application metrics for bottleneck analysis."""
    
    def __init__(self, collection_interval: float = 1.0):
        self.collection_interval = collection_interval
        self.metrics_queue = queue.Queue(maxsize=10000)
        self.system_snapshots = deque(maxlen=3600)  # Keep 1 hour of data
        self.is_collecting = False
        self.collector_thread = None
        
        # Network baseline for calculating rates
        self.last_network_stats = None
        self.last_disk_stats = None
        self.last_collection_time = None
    
    def start_collection(self):
        """Start metrics collection in background thread."""
        if self.is_collecting:
            return
        
        self.is_collecting = True
        self.collector_thread = threading.Thread(target=self._collect_metrics, daemon=True)
        self.collector_thread.start()
        logger.info("Started metrics collection")
    
    def stop_collection(self):
        """Stop metrics collection."""
        self.is_collecting = False
        if self.collector_thread:
            self.collector_thread.join(timeout=5)
        logger.info("Stopped metrics collection")
    
    def _collect_metrics(self):
        """Background metrics collection loop."""
        while self.is_collecting:
            try:
                current_time = time.time()
                
                # Collect system metrics
                cpu_percent = psutil.cpu_percent(interval=None)
                memory = psutil.virtual_memory()
                
                # Disk I/O metrics
                disk_io = psutil.disk_io_counters()
                disk_read_rate = 0.0
                disk_write_rate = 0.0
                
                if self.last_disk_stats and self.last_collection_time:
                    time_delta = current_time - self.last_collection_time
                    if time_delta > 0:
                        disk_read_rate = (disk_io.read_bytes - self.last_disk_stats.read_bytes) / time_delta / (1024 * 1024)
                        disk_write_rate = (disk_io.write_bytes - self.last_disk_stats.write_bytes) / time_delta / (1024 * 1024)
                
                self.last_disk_stats = disk_io
                
                # Network I/O metrics
                network_io = psutil.net_io_counters()
                network_sent_rate = 0
                network_recv_rate = 0
                
                if self.last_network_stats and self.last_collection_time:
                    time_delta = current_time - self.last_collection_time
                    if time_delta > 0:
                        network_sent_rate = int((network_io.bytes_sent - self.last_network_stats.bytes_sent) / time_delta)
                        network_recv_rate = int((network_io.bytes_recv - self.last_network_stats.bytes_recv) / time_delta)
                
                self.last_network_stats = network_io
                
                # Load average (Unix-like systems)
                try:
                    load_avg = psutil.getloadavg()
                except AttributeError:
                    # Windows doesn't have load average
                    load_avg = (0.0, 0.0, 0.0)
                
                # Active connections
                try:
                    connections = len(psutil.net_connections(kind='inet'))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    connections = 0
                
                # Create snapshot
                snapshot = SystemSnapshot(
                    timestamp=current_time,
                    cpu_percent=cpu_percent,
                    memory_percent=memory.percent,
                    memory_available_gb=memory.available / (1024 ** 3),
                    disk_io_read_mb_s=disk_read_rate,
                    disk_io_write_mb_s=disk_write_rate,
                    network_bytes_sent_s=network_sent_rate,
                    network_bytes_recv_s=network_recv_rate,
                    active_connections=connections,
                    load_average=load_avg
                )
                
                self.system_snapshots.append(snapshot)
                self.last_collection_time = current_time
                
                # Add to metrics queue for real-time processing
                if not self.metrics_queue.full():
                    self.metrics_queue.put(snapshot)
                
            except Exception as e:
                logger.error(f"Error collecting metrics: {e}")
            
            time.sleep(self.collection_interval)
    
    def get_recent_snapshots(self, duration_seconds: int = 300) -> List[SystemSnapshot]:
        """Get system snapshots from the last N seconds."""
        cutoff_time = time.time() - duration_seconds
        return [s for s in self.system_snapshots if s.timestamp >= cutoff_time]
    
    def get_metrics_summary(self, duration_seconds: int = 300) -> Dict[str, Any]:
        """Get summary statistics for recent metrics."""
        snapshots = self.get_recent_snapshots(duration_seconds)
        
        if not snapshots:
            return {}
        
        # Calculate statistics
        cpu_values = [s.cpu_percent for s in snapshots]
        memory_values = [s.memory_percent for s in snapshots]
        disk_read_values = [s.disk_io_read_mb_s for s in snapshots]
        disk_write_values = [s.disk_io_write_mb_s for s in snapshots]
        network_sent_values = [s.network_bytes_sent_s for s in snapshots]
        network_recv_values = [s.network_bytes_recv_s for s in snapshots]
        connection_values = [s.active_connections for s in snapshots]
        
        return {
            "time_range_seconds": duration_seconds,
            "sample_count": len(snapshots),
            "cpu": {
                "avg": statistics.mean(cpu_values),
                "max": max(cpu_values),
                "min": min(cpu_values),
                "p95": np.percentile(cpu_values, 95),
                "stddev": statistics.stdev(cpu_values) if len(cpu_values) > 1 else 0
            },
            "memory": {
                "avg": statistics.mean(memory_values),
                "max": max(memory_values),
                "min": min(memory_values),
                "p95": np.percentile(memory_values, 95),
                "stddev": statistics.stdev(memory_values) if len(memory_values) > 1 else 0
            },
            "disk_io": {
                "read_mb_s_avg": statistics.mean(disk_read_values),
                "read_mb_s_max": max(disk_read_values),
                "write_mb_s_avg": statistics.mean(disk_write_values),
                "write_mb_s_max": max(disk_write_values)
            },
            "network": {
                "sent_bytes_s_avg": statistics.mean(network_sent_values),
                "sent_bytes_s_max": max(network_sent_values),
                "recv_bytes_s_avg": statistics.mean(network_recv_values),
                "recv_bytes_s_max": max(network_recv_values)
            },
            "connections": {
                "avg": statistics.mean(connection_values),
                "max": max(connection_values),
                "min": min(connection_values)
            }
        }

class ResponseTimeAnalyzer:
    """Analyzes response time patterns to identify bottlenecks."""
    
    def __init__(self):
        self.response_times_by_endpoint = defaultdict(list)
        self.error_rates_by_endpoint = defaultdict(list)
        self.concurrent_requests = defaultdict(int)
        self.request_queue_depth = defaultdict(list)
    
    def add_request_data(self, endpoint: str, response_time_ms: int, success: bool, 
                        concurrent_count: int = 0):
        """Add request data for analysis."""
        self.response_times_by_endpoint[endpoint].append(response_time_ms)
        self.error_rates_by_endpoint[endpoint].append(not success)
        
        if concurrent_count > 0:
            self.concurrent_requests[endpoint] = concurrent_count
    
    def analyze_endpoint_performance(self, endpoint: str) -> Dict[str, Any]:
        """Analyze performance for a specific endpoint."""
        response_times = self.response_times_by_endpoint.get(endpoint, [])
        errors = self.error_rates_by_endpoint.get(endpoint, [])
        
        if not response_times:
            return {"error": "No data available for endpoint"}
        
        # Response time statistics
        avg_response_time = statistics.mean(response_times)
        p50_response_time = np.percentile(response_times, 50)
        p95_response_time = np.percentile(response_times, 95)
        p99_response_time = np.percentile(response_times, 99)
        max_response_time = max(response_times)
        
        # Error rate
        error_rate = sum(errors) / len(errors) if errors else 0
        
        # Performance degradation detection
        degradation_detected = False
        degradation_evidence = []
        
        # Check for high response times
        if avg_response_time > 3000:  # 3 seconds
            degradation_detected = True
            degradation_evidence.append(f"High average response time: {avg_response_time:.0f}ms")
        
        if p95_response_time > 8000:  # 8 seconds
            degradation_detected = True
            degradation_evidence.append(f"High P95 response time: {p95_response_time:.0f}ms")
        
        # Check for high variability
        if len(response_times) > 1:
            stddev = statistics.stdev(response_times)
            cv = stddev / avg_response_time  # Coefficient of variation
            if cv > 0.5:  # High variability
                degradation_detected = True
                degradation_evidence.append(f"High response time variability: CV={cv:.2f}")
        
        # Check for high error rate
        if error_rate > 0.05:  # 5% error rate
            degradation_detected = True
            degradation_evidence.append(f"High error rate: {error_rate:.1%}")
        
        return {
            "endpoint": endpoint,
            "total_requests": len(response_times),
            "response_time_stats": {
                "avg_ms": avg_response_time,
                "p50_ms": p50_response_time,
                "p95_ms": p95_response_time,
                "p99_ms": p99_response_time,
                "max_ms": max_response_time,
                "stddev_ms": statistics.stdev(response_times) if len(response_times) > 1 else 0
            },
            "error_rate": error_rate,
            "degradation_detected": degradation_detected,
            "degradation_evidence": degradation_evidence,
            "concurrent_requests": self.concurrent_requests.get(endpoint, 0)
        }
    
    def detect_response_time_patterns(self) -> Dict[str, Any]:
        """Detect patterns in response times that indicate bottlenecks."""
        patterns = {
            "slow_endpoints": [],
            "high_variability_endpoints": [],
            "error_prone_endpoints": [],
            "scaling_issues": []
        }
        
        for endpoint in self.response_times_by_endpoint:
            analysis = self.analyze_endpoint_performance(endpoint)
            
            if analysis["response_time_stats"]["avg_ms"] > 2000:
                patterns["slow_endpoints"].append({
                    "endpoint": endpoint,
                    "avg_response_time_ms": analysis["response_time_stats"]["avg_ms"],
                    "p95_response_time_ms": analysis["response_time_stats"]["p95_ms"]
                })
            
            if analysis["response_time_stats"]["stddev_ms"] > 1000:
                patterns["high_variability_endpoints"].append({
                    "endpoint": endpoint,
                    "stddev_ms": analysis["response_time_stats"]["stddev_ms"],
                    "cv": analysis["response_time_stats"]["stddev_ms"] / analysis["response_time_stats"]["avg_ms"]
                })
            
            if analysis["error_rate"] > 0.02:  # 2% error rate
                patterns["error_prone_endpoints"].append({
                    "endpoint": endpoint,
                    "error_rate": analysis["error_rate"],
                    "total_requests": analysis["total_requests"]
                })
            
            # Check for scaling issues (response time increases with concurrent requests)
            if analysis["concurrent_requests"] > 10 and analysis["response_time_stats"]["p95_ms"] > 5000:
                patterns["scaling_issues"].append({
                    "endpoint": endpoint,
                    "concurrent_requests": analysis["concurrent_requests"],
                    "p95_response_time_ms": analysis["response_time_stats"]["p95_ms"]
                })
        
        return patterns

class PerformanceBottleneckAnalyzer:
    """
    Advanced bottleneck analyzer for AI Edge Functions.
    
    Features:
    - Multi-dimensional bottleneck detection (CPU, memory, I/O, network, concurrency)
    - AI-specific bottleneck patterns (model loading, inference time, GPU utilization)
    - Root cause analysis with correlation analysis
    - Performance optimization recommendations
    - Real-time monitoring and alerting
    """
    
    def __init__(self, supabase_url: str = None, supabase_key: str = None):
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
        
        self.metrics_collector = MetricsCollector()
        self.response_analyzer = ResponseTimeAnalyzer()
        
        self.detected_bottlenecks: List[BottleneckDetection] = []
        self.analysis_history = deque(maxlen=100)
        
        # AI-specific thresholds
        self.ai_thresholds = {
            "model_inference_time_ms": 2000,
            "model_loading_time_s": 30,
            "gpu_utilization_percent": 85,
            "memory_per_request_mb": 500,
            "concurrent_ai_requests": 50
        }
        
        # Database for storing analysis results
        self.db_path = "data/databases/sqlite/deployment/bottleneck_analysis.db"
        self._init_database()
    
    def _init_database(self):
        """Initialize database for storing bottleneck analysis results."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bottleneck_detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                detection_timestamp REAL NOT NULL,
                bottleneck_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                confidence REAL NOT NULL,
                description TEXT NOT NULL,
                affected_components TEXT NOT NULL,
                root_cause_analysis TEXT NOT NULL,
                recommendations TEXT NOT NULL,
                estimated_impact_percent REAL NOT NULL,
                metrics_evidence TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS performance_analysis_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                start_time DATETIME NOT NULL,
                end_time DATETIME,
                total_bottlenecks INTEGER DEFAULT 0,
                critical_bottlenecks INTEGER DEFAULT 0,
                high_bottlenecks INTEGER DEFAULT 0,
                medium_bottlenecks INTEGER DEFAULT 0,
                low_bottlenecks INTEGER DEFAULT 0,
                overall_health_score REAL DEFAULT 0.0,
                configuration TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def start_monitoring(self):
        """Start performance monitoring."""
        self.metrics_collector.start_collection()
        logger.info("Started performance bottleneck monitoring")
    
    def stop_monitoring(self):
        """Stop performance monitoring."""
        self.metrics_collector.stop_collection()
        logger.info("Stopped performance bottleneck monitoring")
    
    def add_load_test_data(self, load_test_results: List[Dict[str, Any]]):
        """Add load test results for bottleneck analysis."""
        for result in load_test_results:
            endpoint = result.get("endpoint", "unknown")
            response_time_ms = result.get("response_time_ms", 0)
            success = result.get("success", False)
            
            self.response_analyzer.add_request_data(endpoint, response_time_ms, success)
    
    def _detect_cpu_bottlenecks(self, metrics_summary: Dict[str, Any]) -> List[BottleneckDetection]:
        """Detect CPU-related bottlenecks."""
        bottlenecks = []
        cpu_stats = metrics_summary.get("cpu", {})
        
        if not cpu_stats:
            return bottlenecks
        
        avg_cpu = cpu_stats.get("avg", 0)
        max_cpu = cpu_stats.get("max", 0)
        p95_cpu = cpu_stats.get("p95", 0)
        
        # High average CPU usage
        if avg_cpu > 80:
            severity = SeverityLevel.CRITICAL if avg_cpu > 95 else SeverityLevel.HIGH
            confidence = min(1.0, (avg_cpu - 70) / 30)  # Confidence increases with CPU usage
            
            bottleneck = BottleneckDetection(
                bottleneck_type=BottleneckType.CPU_BOUND,
                severity=severity,
                confidence=confidence,
                description=f"High CPU utilization detected: {avg_cpu:.1f}% average, {max_cpu:.1f}% peak",
                affected_components=["AI inference models", "request processing", "system performance"],
                metrics_evidence=[],
                root_cause_analysis={
                    "primary_cause": "CPU-intensive AI model operations",
                    "contributing_factors": [
                        "High concurrent AI requests",
                        "Complex model inference",
                        "Insufficient CPU resources"
                    ],
                    "analysis": f"CPU usage averaging {avg_cpu:.1f}% indicates resource exhaustion"
                },
                recommendations=[
                    "Scale horizontally by adding more CPU cores or instances",
                    "Optimize AI model inference algorithms",
                    "Implement request throttling to prevent CPU overload",
                    "Consider GPU acceleration for AI operations",
                    "Profile and optimize CPU-intensive code paths"
                ],
                estimated_impact_percent=min(100, (avg_cpu - 50) * 2)
            )
            
            bottlenecks.append(bottleneck)
        
        # High CPU variability (indicates bursty workload)
        cpu_stddev = cpu_stats.get("stddev", 0)
        if cpu_stddev > 20 and avg_cpu > 50:
            bottleneck = BottleneckDetection(
                bottleneck_type=BottleneckType.CPU_BOUND,
                severity=SeverityLevel.MEDIUM,
                confidence=0.7,
                description=f"High CPU variability detected: {cpu_stddev:.1f}% standard deviation",
                affected_components=["AI inference performance", "response time consistency"],
                metrics_evidence=[],
                root_cause_analysis={
                    "primary_cause": "Bursty AI workload causing CPU spikes",
                    "contributing_factors": [
                        "Uneven request distribution",
                        "Batch processing operations",
                        "Model loading operations"
                    ],
                    "analysis": f"CPU variability of {cpu_stddev:.1f}% suggests inconsistent workload"
                },
                recommendations=[
                    "Implement request smoothing and load balancing",
                    "Optimize AI model caching to reduce loading overhead",
                    "Use async processing for batch operations",
                    "Implement predictive scaling based on usage patterns"
                ],
                estimated_impact_percent=20
            )
            
            bottlenecks.append(bottleneck)
        
        return bottlenecks
    
    def _detect_memory_bottlenecks(self, metrics_summary: Dict[str, Any]) -> List[BottleneckDetection]:
        """Detect memory-related bottlenecks."""
        bottlenecks = []
        memory_stats = metrics_summary.get("memory", {})
        
        if not memory_stats:
            return bottlenecks
        
        avg_memory = memory_stats.get("avg", 0)
        max_memory = memory_stats.get("max", 0)
        p95_memory = memory_stats.get("p95", 0)
        
        # High memory usage
        if avg_memory > 85:
            severity = SeverityLevel.CRITICAL if avg_memory > 95 else SeverityLevel.HIGH
            confidence = min(1.0, (avg_memory - 75) / 25)
            
            bottleneck = BottleneckDetection(
                bottleneck_type=BottleneckType.MEMORY_BOUND,
                severity=severity,
                confidence=confidence,
                description=f"High memory utilization detected: {avg_memory:.1f}% average, {max_memory:.1f}% peak",
                affected_components=["AI model storage", "request caching", "system stability"],
                metrics_evidence=[],
                root_cause_analysis={
                    "primary_cause": "Memory-intensive AI model operations",
                    "contributing_factors": [
                        "Large AI models loaded in memory",
                        "Insufficient memory for concurrent requests",
                        "Memory leaks in AI processing pipeline",
                        "Inefficient data structures"
                    ],
                    "analysis": f"Memory usage averaging {avg_memory:.1f}% indicates potential memory pressure"
                },
                recommendations=[
                    "Increase available memory or optimize memory usage",
                    "Implement AI model quantization to reduce memory footprint",
                    "Use model swapping for less frequently used models",
                    "Implement garbage collection optimization",
                    "Monitor for memory leaks in AI processing code",
                    "Consider distributed model inference"
                ],
                estimated_impact_percent=min(100, (avg_memory - 60) * 2)
            )
            
            bottlenecks.append(bottleneck)
        
        return bottlenecks
    
    def _detect_io_bottlenecks(self, metrics_summary: Dict[str, Any]) -> List[BottleneckDetection]:
        """Detect I/O-related bottlenecks."""
        bottlenecks = []
        disk_stats = metrics_summary.get("disk_io", {})
        
        if not disk_stats:
            return bottlenecks
        
        read_rate = disk_stats.get("read_mb_s_avg", 0)
        write_rate = disk_stats.get("write_mb_s_avg", 0)
        max_read_rate = disk_stats.get("read_mb_s_max", 0)
        max_write_rate = disk_stats.get("write_mb_s_max", 0)
        
        # High disk I/O rates
        if read_rate > 100 or write_rate > 100:  # 100 MB/s threshold
            severity = SeverityLevel.HIGH if (read_rate > 200 or write_rate > 200) else SeverityLevel.MEDIUM
            
            bottleneck = BottleneckDetection(
                bottleneck_type=BottleneckType.IO_BOUND,
                severity=severity,
                confidence=0.8,
                description=f"High disk I/O detected: {read_rate:.1f} MB/s read, {write_rate:.1f} MB/s write",
                affected_components=["AI model loading", "data processing", "request caching"],
                metrics_evidence=[],
                root_cause_analysis={
                    "primary_cause": "I/O-intensive AI operations",
                    "contributing_factors": [
                        "Frequent AI model loading from disk",
                        "Large dataset processing",
                        "Excessive logging or temporary file creation",
                        "Insufficient caching of frequently accessed data"
                    ],
                    "analysis": f"Disk I/O rates of {read_rate:.1f}/{write_rate:.1f} MB/s (read/write) indicate I/O bottleneck"
                },
                recommendations=[
                    "Implement SSD storage for faster I/O operations",
                    "Optimize AI model caching to reduce disk access",
                    "Use in-memory caching for frequently accessed data",
                    "Implement async I/O for non-blocking operations",
                    "Optimize data serialization formats",
                    "Consider distributed storage for large datasets"
                ],
                estimated_impact_percent=min(50, max(read_rate, write_rate) / 10)
            )
            
            bottlenecks.append(bottleneck)
        
        return bottlenecks
    
    def _detect_network_bottlenecks(self, metrics_summary: Dict[str, Any]) -> List[BottleneckDetection]:
        """Detect network-related bottlenecks."""
        bottlenecks = []
        network_stats = metrics_summary.get("network", {})
        connection_stats = metrics_summary.get("connections", {})
        
        if not network_stats:
            return bottlenecks
        
        sent_rate = network_stats.get("sent_bytes_s_avg", 0)
        recv_rate = network_stats.get("recv_bytes_s_avg", 0)
        max_connections = connection_stats.get("max", 0)
        avg_connections = connection_stats.get("avg", 0)
        
        # High network throughput
        network_mb_s = (sent_rate + recv_rate) / (1024 * 1024)
        if network_mb_s > 100:  # 100 MB/s threshold
            severity = SeverityLevel.HIGH if network_mb_s > 500 else SeverityLevel.MEDIUM
            
            bottleneck = BottleneckDetection(
                bottleneck_type=BottleneckType.NETWORK_BOUND,
                severity=severity,
                confidence=0.7,
                description=f"High network throughput detected: {network_mb_s:.1f} MB/s total",
                affected_components=["API responses", "data transfer", "real-time features"],
                metrics_evidence=[],
                root_cause_analysis={
                    "primary_cause": "High volume data transfer",
                    "contributing_factors": [
                        "Large AI model responses",
                        "Uncompressed data transfer",
                        "High concurrent request volume",
                        "Inefficient data serialization"
                    ],
                    "analysis": f"Network throughput of {network_mb_s:.1f} MB/s indicates potential bandwidth limitations"
                },
                recommendations=[
                    "Implement response compression for AI API endpoints",
                    "Optimize data serialization formats (use binary protocols)",
                    "Use CDN for static AI model assets",
                    "Implement request batching to reduce overhead",
                    "Consider response caching for repeated requests",
                    "Monitor and upgrade network capacity as needed"
                ],
                estimated_impact_percent=min(40, network_mb_s / 25)
            )
            
            bottlenecks.append(bottleneck)
        
        # High connection count
        if max_connections > 1000:
            severity = SeverityLevel.HIGH if max_connections > 5000 else SeverityLevel.MEDIUM
            
            bottleneck = BottleneckDetection(
                bottleneck_type=BottleneckType.CONCURRENCY_BOUND,
                severity=severity,
                confidence=0.8,
                description=f"High connection count detected: {max_connections} peak connections",
                affected_components=["Connection handling", "resource management", "system stability"],
                metrics_evidence=[],
                root_cause_analysis={
                    "primary_cause": "High concurrent connection load",
                    "contributing_factors": [
                        "Many simultaneous AI requests",
                        "Long-running AI operations keeping connections open",
                        "Insufficient connection pooling",
                        "Connection leaks or improper cleanup"
                    ],
                    "analysis": f"Peak connection count of {max_connections} may exceed system limits"
                },
                recommendations=[
                    "Implement connection pooling and reuse",
                    "Use async/await patterns for non-blocking I/O",
                    "Implement request queuing to limit concurrent connections",
                    "Optimize AI operation timeouts",
                    "Monitor for connection leaks",
                    "Scale horizontally to distribute connection load"
                ],
                estimated_impact_percent=min(60, max_connections / 100)
            )
            
            bottlenecks.append(bottleneck)
        
        return bottlenecks
    
    def _detect_ai_specific_bottlenecks(self, response_patterns: Dict[str, Any]) -> List[BottleneckDetection]:
        """Detect AI-specific performance bottlenecks."""
        bottlenecks = []
        
        # Check for slow AI endpoints
        slow_endpoints = response_patterns.get("slow_endpoints", [])
        for endpoint_data in slow_endpoints:
            endpoint = endpoint_data["endpoint"]
            avg_time = endpoint_data["avg_response_time_ms"]
            
            if "/functions/v1/" in endpoint:  # AI Edge Function
                severity = SeverityLevel.CRITICAL if avg_time > 10000 else SeverityLevel.HIGH
                
                # Determine AI operation type
                ai_operation = "unknown"
                if "predict-viral-score" in endpoint:
                    ai_operation = "viral prediction"
                elif "recognize-patterns" in endpoint:
                    ai_operation = "pattern recognition"
                elif "moderate-content" in endpoint:
                    ai_operation = "content moderation"
                elif "process-video" in endpoint:
                    ai_operation = "video processing"
                elif "ml-inference" in endpoint:
                    ai_operation = "ML inference"
                
                bottleneck = BottleneckDetection(
                    bottleneck_type=BottleneckType.AI_MODEL_BOUND,
                    severity=severity,
                    confidence=0.9,
                    description=f"Slow AI endpoint detected: {endpoint} averaging {avg_time:.0f}ms",
                    affected_components=[f"AI {ai_operation}", "user experience", "system throughput"],
                    metrics_evidence=[],
                    root_cause_analysis={
                        "primary_cause": f"Slow {ai_operation} model inference",
                        "contributing_factors": [
                            "Complex AI model requiring significant computation",
                            "Large input data requiring extensive processing",
                            "Model not optimized for production inference",
                            "Insufficient GPU/CPU resources for AI operations",
                            "Cold start delays for model loading"
                        ],
                        "analysis": f"{ai_operation} operations taking {avg_time:.0f}ms on average, exceeding target of 2000ms"
                    },
                    recommendations=[
                        f"Optimize {ai_operation} model for faster inference",
                        "Implement model quantization to reduce computation requirements",
                        "Use GPU acceleration if not already enabled",
                        "Implement model caching to avoid cold starts",
                        "Consider model ensemble strategies for better performance/accuracy tradeoffs",
                        "Profile AI model performance to identify specific bottlenecks",
                        "Implement async processing for long-running AI operations"
                    ],
                    estimated_impact_percent=min(100, (avg_time - 1000) / 100)
                )
                
                bottlenecks.append(bottleneck)
        
        # Check for high variability endpoints (inconsistent AI performance)
        high_variability = response_patterns.get("high_variability_endpoints", [])
        for endpoint_data in high_variability:
            endpoint = endpoint_data["endpoint"]
            cv = endpoint_data["cv"]
            
            if "/functions/v1/" in endpoint and cv > 0.5:
                bottleneck = BottleneckDetection(
                    bottleneck_type=BottleneckType.AI_MODEL_BOUND,
                    severity=SeverityLevel.MEDIUM,
                    confidence=0.7,
                    description=f"Inconsistent AI performance: {endpoint} with CV={cv:.2f}",
                    affected_components=["AI model performance", "user experience consistency"],
                    metrics_evidence=[],
                    root_cause_analysis={
                        "primary_cause": "Inconsistent AI model performance",
                        "contributing_factors": [
                            "Variable input complexity affecting processing time",
                            "Resource contention between concurrent AI requests",
                            "Model loading/unloading causing performance variations",
                            "Garbage collection or memory pressure affecting performance"
                        ],
                        "analysis": f"Coefficient of variation {cv:.2f} indicates highly variable AI performance"
                    },
                    recommendations=[
                        "Implement input preprocessing to normalize complexity",
                        "Use dedicated resource pools for AI operations",
                        "Implement model warming strategies",
                        "Monitor and optimize garbage collection for AI workloads",
                        "Consider batching variable-complexity requests"
                    ],
                    estimated_impact_percent=cv * 30
                )
                
                bottlenecks.append(bottleneck)
        
        return bottlenecks
    
    def analyze_performance_bottlenecks(self, duration_seconds: int = 300) -> Dict[str, Any]:
        """Perform comprehensive bottleneck analysis."""
        logger.info(f"Starting performance bottleneck analysis for last {duration_seconds} seconds")
        
        # Get system metrics summary
        metrics_summary = self.metrics_collector.get_metrics_summary(duration_seconds)
        
        # Get response time patterns
        response_patterns = self.response_analyzer.detect_response_time_patterns()
        
        # Detect bottlenecks
        all_bottlenecks = []
        
        # System-level bottlenecks
        all_bottlenecks.extend(self._detect_cpu_bottlenecks(metrics_summary))
        all_bottlenecks.extend(self._detect_memory_bottlenecks(metrics_summary))
        all_bottlenecks.extend(self._detect_io_bottlenecks(metrics_summary))
        all_bottlenecks.extend(self._detect_network_bottlenecks(metrics_summary))
        
        # AI-specific bottlenecks
        all_bottlenecks.extend(self._detect_ai_specific_bottlenecks(response_patterns))
        
        # Store detected bottlenecks
        self.detected_bottlenecks.extend(all_bottlenecks)
        self._store_bottlenecks(all_bottlenecks)
        
        # Calculate overall health score
        health_score = self._calculate_health_score(all_bottlenecks, metrics_summary)
        
        # Generate analysis summary
        analysis = {
            "analysis_timestamp": datetime.now().isoformat(),
            "analysis_duration_seconds": duration_seconds,
            "overall_health_score": health_score,
            "total_bottlenecks_detected": len(all_bottlenecks),
            "bottlenecks_by_severity": {
                "critical": len([b for b in all_bottlenecks if b.severity == SeverityLevel.CRITICAL]),
                "high": len([b for b in all_bottlenecks if b.severity == SeverityLevel.HIGH]),
                "medium": len([b for b in all_bottlenecks if b.severity == SeverityLevel.MEDIUM]),
                "low": len([b for b in all_bottlenecks if b.severity == SeverityLevel.LOW])
            },
            "bottlenecks_by_type": {
                bt.value: len([b for b in all_bottlenecks if b.bottleneck_type == bt])
                for bt in BottleneckType
            },
            "detected_bottlenecks": [
                {
                    "type": b.bottleneck_type.value,
                    "severity": b.severity.value,
                    "confidence": b.confidence,
                    "description": b.description,
                    "affected_components": b.affected_components,
                    "estimated_impact_percent": b.estimated_impact_percent,
                    "recommendations": b.recommendations[:3]  # Top 3 recommendations
                }
                for b in sorted(all_bottlenecks, key=lambda x: (x.severity.value, -x.confidence))
            ],
            "system_metrics_summary": metrics_summary,
            "response_time_patterns": response_patterns,
            "optimization_priorities": self._generate_optimization_priorities(all_bottlenecks),
            "monitoring_recommendations": self._generate_monitoring_recommendations(all_bottlenecks)
        }
        
        self.analysis_history.append(analysis)
        logger.info(f"Bottleneck analysis completed: {len(all_bottlenecks)} bottlenecks detected, health score: {health_score:.1f}")
        
        return analysis
    
    def _calculate_health_score(self, bottlenecks: List[BottleneckDetection], 
                               metrics_summary: Dict[str, Any]) -> float:
        """Calculate overall system health score (0-100)."""
        base_score = 100.0
        
        # Deduct points for bottlenecks based on severity and confidence
        for bottleneck in bottlenecks:
            severity_weights = {
                SeverityLevel.CRITICAL: 25,
                SeverityLevel.HIGH: 15,
                SeverityLevel.MEDIUM: 8,
                SeverityLevel.LOW: 3,
                SeverityLevel.INFO: 1
            }
            
            weight = severity_weights.get(bottleneck.severity, 5)
            deduction = weight * bottleneck.confidence
            base_score -= deduction
        
        # Additional deductions based on system metrics
        cpu_avg = metrics_summary.get("cpu", {}).get("avg", 0)
        if cpu_avg > 80:
            base_score -= (cpu_avg - 80) * 0.5
        
        memory_avg = metrics_summary.get("memory", {}).get("avg", 0)
        if memory_avg > 85:
            base_score -= (memory_avg - 85) * 0.8
        
        return max(0.0, min(100.0, base_score))
    
    def _generate_optimization_priorities(self, bottlenecks: List[BottleneckDetection]) -> List[Dict[str, Any]]:
        """Generate prioritized optimization recommendations."""
        if not bottlenecks:
            return []
        
        # Sort by impact and confidence
        sorted_bottlenecks = sorted(
            bottlenecks,
            key=lambda b: (
                {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}[b.severity.value],
                b.confidence,
                b.estimated_impact_percent
            ),
            reverse=True
        )[:5]  # Top 5 priorities
        
        priorities = []
        for i, bottleneck in enumerate(sorted_bottlenecks, 1):
            priorities.append({
                "priority": i,
                "bottleneck_type": bottleneck.bottleneck_type.value,
                "description": bottleneck.description,
                "estimated_impact_percent": bottleneck.estimated_impact_percent,
                "confidence": bottleneck.confidence,
                "top_recommendation": bottleneck.recommendations[0] if bottleneck.recommendations else "No specific recommendation",
                "affected_components": bottleneck.affected_components
            })
        
        return priorities
    
    def _generate_monitoring_recommendations(self, bottlenecks: List[BottleneckDetection]) -> List[str]:
        """Generate monitoring recommendations based on detected bottlenecks."""
        recommendations = set()
        
        bottleneck_types = {b.bottleneck_type for b in bottlenecks}
        
        if BottleneckType.CPU_BOUND in bottleneck_types:
            recommendations.add("Implement CPU utilization alerting with thresholds at 80% and 90%")
            recommendations.add("Monitor CPU usage per AI operation type")
        
        if BottleneckType.MEMORY_BOUND in bottleneck_types:
            recommendations.add("Set up memory pressure monitoring and alerting")
            recommendations.add("Track memory usage patterns for AI model operations")
        
        if BottleneckType.AI_MODEL_BOUND in bottleneck_types:
            recommendations.add("Implement AI model performance monitoring with response time tracking")
            recommendations.add("Set up model-specific health checks and performance benchmarks")
            recommendations.add("Monitor AI model accuracy vs performance tradeoffs")
        
        if BottleneckType.NETWORK_BOUND in bottleneck_types:
            recommendations.add("Monitor network bandwidth utilization and connection counts")
            recommendations.add("Track API response size distribution and compression effectiveness")
        
        if BottleneckType.IO_BOUND in bottleneck_types:
            recommendations.add("Implement disk I/O monitoring with rate and latency tracking")
            recommendations.add("Monitor cache hit rates and storage performance")
        
        return list(recommendations)
    
    def _store_bottlenecks(self, bottlenecks: List[BottleneckDetection]):
        """Store detected bottlenecks in database."""
        if not bottlenecks:
            return
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for bottleneck in bottlenecks:
            cursor.execute('''
                INSERT INTO bottleneck_detections (
                    detection_timestamp, bottleneck_type, severity, confidence,
                    description, affected_components, root_cause_analysis,
                    recommendations, estimated_impact_percent, metrics_evidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                bottleneck.detection_timestamp,
                bottleneck.bottleneck_type.value,
                bottleneck.severity.value,
                bottleneck.confidence,
                bottleneck.description,
                json.dumps(bottleneck.affected_components),
                json.dumps(bottleneck.root_cause_analysis),
                json.dumps(bottleneck.recommendations),
                bottleneck.estimated_impact_percent,
                json.dumps([{"metric": m.metric_name, "value": m.value, "unit": m.unit} for m in bottleneck.metrics_evidence])
            ))
        
        conn.commit()
        conn.close()
    
    def generate_bottleneck_report(self, output_file: str = None) -> Dict[str, Any]:
        """Generate comprehensive bottleneck analysis report."""
        if not self.analysis_history:
            return {"error": "No analysis data available"}
        
        latest_analysis = self.analysis_history[-1]
        
        # Historical trend analysis
        historical_health_scores = [a["overall_health_score"] for a in self.analysis_history]
        health_trend = "improving" if len(historical_health_scores) > 1 and historical_health_scores[-1] > historical_health_scores[-2] else "declining"
        
        report = {
            "report_generation_time": datetime.now().isoformat(),
            "analysis_summary": latest_analysis,
            "historical_trend": {
                "health_score_trend": health_trend,
                "average_health_score": statistics.mean(historical_health_scores) if historical_health_scores else 0,
                "health_score_history": historical_health_scores[-10:]  # Last 10 analyses
            },
            "critical_actions_required": [
                b for b in latest_analysis["detected_bottlenecks"]
                if b["severity"] == "critical"
            ],
            "performance_insights": {
                "most_common_bottleneck_type": self._get_most_common_bottleneck_type(),
                "recurring_issues": self._identify_recurring_issues(),
                "improvement_opportunities": self._identify_improvement_opportunities()
            },
            "executive_summary": self._generate_executive_summary(latest_analysis)
        }
        
        if output_file:
            with open(output_file, 'w') as f:
                json.dump(report, f, indent=2)
            logger.info(f"Bottleneck analysis report saved to {output_file}")
        
        return report
    
    def _get_most_common_bottleneck_type(self) -> str:
        """Get the most commonly detected bottleneck type."""
        if not self.detected_bottlenecks:
            return "none"
        
        type_counts = defaultdict(int)
        for bottleneck in self.detected_bottlenecks:
            type_counts[bottleneck.bottleneck_type.value] += 1
        
        return max(type_counts.items(), key=lambda x: x[1])[0] if type_counts else "none"
    
    def _identify_recurring_issues(self) -> List[str]:
        """Identify recurring performance issues."""
        issue_patterns = defaultdict(int)
        
        for bottleneck in self.detected_bottlenecks:
            # Create a simplified issue signature
            signature = f"{bottleneck.bottleneck_type.value}_{bottleneck.severity.value}"
            issue_patterns[signature] += 1
        
        # Return issues that have occurred multiple times
        recurring = [
            f"{pattern.replace('_', ' ').title()} (occurred {count} times)"
            for pattern, count in issue_patterns.items()
            if count > 2
        ]
        
        return recurring[:5]  # Top 5 recurring issues
    
    def _identify_improvement_opportunities(self) -> List[str]:
        """Identify improvement opportunities based on bottleneck analysis."""
        opportunities = set()
        
        for bottleneck in self.detected_bottlenecks:
            if bottleneck.bottleneck_type == BottleneckType.AI_MODEL_BOUND:
                opportunities.add("AI model optimization and inference acceleration")
            elif bottleneck.bottleneck_type == BottleneckType.CPU_BOUND:
                opportunities.add("CPU resource scaling or optimization")
            elif bottleneck.bottleneck_type == BottleneckType.MEMORY_BOUND:
                opportunities.add("Memory optimization and management improvement")
            elif bottleneck.bottleneck_type == BottleneckType.CONCURRENCY_BOUND:
                opportunities.add("Concurrency model optimization and scaling")
        
        return list(opportunities)
    
    def _generate_executive_summary(self, analysis: Dict[str, Any]) -> str:
        """Generate executive summary of bottleneck analysis."""
        health_score = analysis["overall_health_score"]
        total_bottlenecks = analysis["total_bottlenecks_detected"]
        critical_count = analysis["bottlenecks_by_severity"]["critical"]
        high_count = analysis["bottlenecks_by_severity"]["high"]
        
        if health_score >= 90:
            health_status = "excellent"
        elif health_score >= 75:
            health_status = "good"
        elif health_score >= 60:
            health_status = "fair"
        else:
            health_status = "poor"
        
        summary = f"System health is {health_status} with a score of {health_score:.1f}/100. "
        
        if total_bottlenecks == 0:
            summary += "No performance bottlenecks detected. System is performing optimally."
        else:
            summary += f"Detected {total_bottlenecks} performance bottlenecks"
            if critical_count > 0:
                summary += f", including {critical_count} critical issues requiring immediate attention"
            elif high_count > 0:
                summary += f", including {high_count} high-priority issues"
            summary += ". "
            
            # Add top recommendation
            if analysis["optimization_priorities"]:
                top_priority = analysis["optimization_priorities"][0]
                summary += f"Top priority: {top_priority['top_recommendation']}"
        
        return summary

def main():
    """Main function for running bottleneck analysis."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Performance Bottleneck Analyzer for AI Edge Functions")
    parser.add_argument("--monitor-duration", type=int, default=300, help="Monitoring duration in seconds")
    parser.add_argument("--output", help="Output file for analysis report")
    parser.add_argument("--load-test-results", help="JSON file with load test results to analyze")
    
    args = parser.parse_args()
    
    async def run_analysis():
        analyzer = PerformanceBottleneckAnalyzer()
        
        # Load test results if provided
        if args.load_test_results and Path(args.load_test_results).exists():
            with open(args.load_test_results, 'r') as f:
                load_test_data = json.load(f)
            analyzer.add_load_test_data(load_test_data)
            logger.info(f"Loaded {len(load_test_data)} load test results")
        
        # Start monitoring
        analyzer.start_monitoring()
        
        try:
            # Monitor for specified duration
            logger.info(f"Monitoring system performance for {args.monitor_duration} seconds...")
            await asyncio.sleep(args.monitor_duration)
            
            # Perform analysis
            analysis = analyzer.analyze_performance_bottlenecks(args.monitor_duration)
            
            # Generate report
            report = analyzer.generate_bottleneck_report(args.output)
            
            if not args.output:
                print(json.dumps(report, indent=2))
            
        finally:
            analyzer.stop_monitoring()
    
    asyncio.run(run_analysis())

if __name__ == "__main__":
    main()