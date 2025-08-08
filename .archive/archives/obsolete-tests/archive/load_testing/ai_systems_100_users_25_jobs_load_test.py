#!/usr/bin/env python3
"""
AI Systems Load Test - 100 Concurrent Users, 25 Video Processing Jobs
====================================================================

Customized load testing for Auriel AI systems with:
- 100 concurrent users
- 25 video processing jobs (reduced from original 1000)
- Resource monitoring and bottleneck identification
- Performance optimization recommendations

Created: 2025-01-27
Author: Claude 4 - Testing & Quality Assurance Specialist
"""

import asyncio
import aiohttp
import json
import time
import random
import statistics
import logging
import psutil
import threading
import queue
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import pandas as pd
import numpy as np
import sqlite3
from collections import defaultdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class CustomLoadTestConfiguration:
    """Configuration for the customized load test with 100 users and 25 jobs."""
    concurrent_users: int = 100
    total_video_jobs: int = 25
    test_duration_seconds: int = 1800  # 30 minutes (reduced from 1 hour)
    ramp_up_time_seconds: int = 180    # 3 minutes
    think_time_min: float = 1.0
    think_time_max: float = 5.0
    base_url: str = "http://localhost:54321"
    database_path: str = "tests/load_testing/ai_systems_100u_25j_load_test.db"
    enable_gpu_monitoring: bool = True
    enable_detailed_profiling: bool = True
    performance_thresholds: Dict[str, float] = field(default_factory=lambda: {
        "avg_response_time_ms": 3000,  # More lenient for fewer jobs
        "p95_response_time_ms": 8000,
        "success_rate": 0.95,
        "throughput_rps": 15,  # Adjusted for reduced load
        "cpu_utilization": 80.0,
        "memory_utilization": 85.0,
        "gpu_utilization": 90.0
    })

@dataclass
class AISystemLoadMetrics:
    """Enhanced metrics for individual AI systems with reduced load."""
    system_name: str
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    avg_response_time_ms: float = 0.0
    p95_response_time_ms: float = 0.0
    p99_response_time_ms: float = 0.0
    min_response_time_ms: float = 0.0
    max_response_time_ms: float = 0.0
    throughput_rps: float = 0.0
    error_rate: float = 0.0
    avg_cpu_usage: float = 0.0
    avg_memory_usage: float = 0.0
    avg_gpu_usage: float = 0.0
    bottlenecks_detected: List[str] = field(default_factory=list)
    peak_concurrent_requests: int = 0
    avg_concurrent_requests: float = 0.0

@dataclass
class VideoProcessingJobSlim:
    """Lightweight video processing job for reduced load testing."""
    job_id: str
    user_id: str
    video_path: str
    platform_target: str
    processing_systems: List[str]
    priority: str
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: str = "pending"
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    expected_clips: int = field(default=3)  # Smaller expected output

class CustomAISystemsLoadTester:
    """
    Customized load testing framework for 100 users and 25 video jobs.
    
    Optimized for:
    - Reduced job volume with maintained user concurrency
    - Enhanced per-job monitoring
    - Detailed bottleneck analysis
    - Resource efficiency measurement
    """
    
    def __init__(self, config: CustomLoadTestConfiguration):
        self.config = config
        self.session_id = f"load_test_100u_25j_{int(time.time())}"
        
        # Initialize database
        self._init_database()
        
        # Resource monitoring
        self.resource_snapshots: List[Dict[str, Any]] = []
        self.monitoring_active = False
        self.resource_queue = queue.Queue()
        
        # AI system metrics
        self.ai_system_metrics: Dict[str, AISystemLoadMetrics] = {}
        self.video_jobs: Dict[str, VideoProcessingJobSlim] = {}
        
        # Performance tracking
        self.request_results: List[Dict[str, Any]] = []
        self.bottlenecks_detected: List[Dict[str, Any]] = []
        self.performance_alerts: List[Dict[str, Any]] = []
        self.concurrent_request_tracker: Dict[str, int] = defaultdict(int)
        
        # AI Systems to test (focused subset for intensive testing)
        self.ai_systems = self._get_priority_ai_systems_list()
        
        # Initialize metrics for each system
        for system in self.ai_systems:
            self.ai_system_metrics[system] = AISystemLoadMetrics(system_name=system)
    
    def _init_database(self):
        """Initialize SQLite database for storing detailed test results."""
        Path(self.config.database_path).parent.mkdir(parents=True, exist_ok=True)
        
        conn = sqlite3.connect(self.config.database_path)
        cursor = conn.cursor()
        
        # Test sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                start_time DATETIME NOT NULL,
                end_time DATETIME,
                config TEXT NOT NULL,
                status TEXT DEFAULT 'running',
                total_users INTEGER,
                total_jobs INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Request results table with enhanced tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS request_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                ai_system TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                start_time REAL NOT NULL,
                end_time REAL NOT NULL,
                response_time_ms INTEGER NOT NULL,
                status_code INTEGER NOT NULL,
                success BOOLEAN NOT NULL,
                payload_size INTEGER DEFAULT 0,
                response_size INTEGER DEFAULT 0,
                error_message TEXT,
                cpu_usage REAL DEFAULT 0.0,
                memory_usage REAL DEFAULT 0.0,
                gpu_usage REAL DEFAULT 0.0,
                concurrent_requests INTEGER DEFAULT 0,
                queue_wait_time_ms INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Resource snapshots table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS resource_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                timestamp REAL NOT NULL,
                cpu_percent REAL NOT NULL,
                memory_percent REAL NOT NULL,
                memory_available_mb REAL NOT NULL,
                disk_io_read_mb REAL DEFAULT 0.0,
                disk_io_write_mb REAL DEFAULT 0.0,
                network_bytes_sent INTEGER DEFAULT 0,
                network_bytes_recv INTEGER DEFAULT 0,
                gpu_utilization REAL DEFAULT 0.0,
                gpu_memory_used_mb REAL DEFAULT 0.0,
                active_connections INTEGER DEFAULT 0,
                load_average REAL DEFAULT 0.0,
                ai_requests_active INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Video processing jobs table (slimmed down)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS video_processing_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                video_path TEXT NOT NULL,
                platform_target TEXT NOT NULL,
                processing_systems TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at DATETIME NOT NULL,
                started_at DATETIME,
                completed_at DATETIME,
                expected_clips INTEGER DEFAULT 3,
                actual_clips INTEGER DEFAULT 0,
                result_data TEXT,
                error_message TEXT
            )
        ''')
        
        # AI system performance metrics
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ai_system_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                system_name TEXT NOT NULL,
                total_requests INTEGER DEFAULT 0,
                successful_requests INTEGER DEFAULT 0,
                failed_requests INTEGER DEFAULT 0,
                avg_response_time_ms REAL DEFAULT 0.0,
                p95_response_time_ms REAL DEFAULT 0.0,
                p99_response_time_ms REAL DEFAULT 0.0,
                throughput_rps REAL DEFAULT 0.0,
                error_rate REAL DEFAULT 0.0,
                avg_cpu_usage REAL DEFAULT 0.0,
                avg_memory_usage REAL DEFAULT 0.0,
                avg_gpu_usage REAL DEFAULT 0.0,
                peak_concurrent_requests INTEGER DEFAULT 0,
                avg_concurrent_requests REAL DEFAULT 0.0,
                bottlenecks_detected TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Bottlenecks and alerts
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS performance_bottlenecks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                timestamp DATETIME NOT NULL,
                bottleneck_type TEXT NOT NULL,
                ai_system TEXT,
                severity TEXT NOT NULL,
                description TEXT NOT NULL,
                metrics TEXT,
                recommendation TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _get_priority_ai_systems_list(self) -> List[str]:
        """Get priority AI systems for intensive testing with reduced job volume."""
        return [
            # Core processing pipeline (most critical)
            "intelligent-intake",
            "clip-selection", 
            "face-emotion",
            "viral-intelligence",
            "quality-prediction",
            
            # Secondary processing systems
            "pattern-recognition",
            "transcription",
            "batch-processing",
            "real-time-learning",
            "platform-intelligence",
            
            # Optimization and enhancement
            "performance-optimization",
            "video-quality-assessment",
            "aesthetic-scorer",
            "trend-forecasting",
            "audio-intelligence",
            
            # Security and monitoring
            "adversarial-detector",
            "security-monitor",
            "performance-monitor"
        ]
    
    def _start_resource_monitoring(self):
        """Start comprehensive resource monitoring optimized for intensive user load."""
        self.monitoring_active = True
        
        def monitor_resources():
            logger.info("Starting intensive resource monitoring...")
            
            while self.monitoring_active:
                try:
                    # System metrics
                    cpu_percent = psutil.cpu_percent(interval=1)
                    memory = psutil.virtual_memory()
                    disk_io = psutil.disk_io_counters()
                    network_io = psutil.net_io_counters()
                    
                    # Load average (Unix systems)
                    try:
                        load_avg = psutil.getloadavg()[0]
                    except (AttributeError, OSError):
                        load_avg = 0.0
                    
                    # GPU metrics (if available)
                    gpu_util = 0.0
                    gpu_memory = 0.0
                    if self.config.enable_gpu_monitoring:
                        try:
                            import GPUtil
                            gpus = GPUtil.getGPUs()
                            if gpus:
                                gpu_util = gpus[0].load * 100
                                gpu_memory = gpus[0].memoryUsed
                        except ImportError:
                            pass
                        except Exception as e:
                            logger.debug(f"GPU monitoring error: {e}")
                    
                    # Network connections and AI request tracking
                    try:
                        connections = len(psutil.net_connections(kind='inet'))
                    except (psutil.AccessDenied, OSError):
                        connections = 0
                    
                    # Count active AI requests
                    active_ai_requests = sum(self.concurrent_request_tracker.values())
                    
                    snapshot = {
                        "timestamp": time.time(),
                        "cpu_percent": cpu_percent,
                        "memory_percent": memory.percent,
                        "memory_available_mb": memory.available / (1024 * 1024),
                        "disk_io_read_mb": (disk_io.read_bytes / (1024 * 1024)) if disk_io else 0.0,
                        "disk_io_write_mb": (disk_io.write_bytes / (1024 * 1024)) if disk_io else 0.0,
                        "network_bytes_sent": network_io.bytes_sent if network_io else 0,
                        "network_bytes_recv": network_io.bytes_recv if network_io else 0,
                        "gpu_utilization": gpu_util,
                        "gpu_memory_used_mb": gpu_memory,
                        "active_connections": connections,
                        "load_average": load_avg,
                        "ai_requests_active": active_ai_requests
                    }
                    
                    self.resource_queue.put(snapshot)
                    
                    # Check for bottlenecks
                    self._check_resource_bottlenecks(snapshot)
                    
                except Exception as e:
                    logger.error(f"Resource monitoring error: {e}")
                
                time.sleep(1)  # Monitor every second for intensive load
        
        # Start monitoring thread
        monitor_thread = threading.Thread(target=monitor_resources, daemon=True)
        monitor_thread.start()
        logger.info("Intensive resource monitoring started")
    
    def _stop_resource_monitoring(self):
        """Stop resource monitoring and collect all snapshots."""
        self.monitoring_active = False
        
        # Collect all queued snapshots
        while not self.resource_queue.empty():
            try:
                snapshot = self.resource_queue.get_nowait()
                self.resource_snapshots.append(snapshot)
            except queue.Empty:
                break
        
        logger.info(f"Resource monitoring stopped. Collected {len(self.resource_snapshots)} snapshots")
    
    def _check_resource_bottlenecks(self, snapshot: Dict[str, Any]):
        """Check for resource bottlenecks with enhanced detection for high user load."""
        current_time = datetime.now()
        
        # CPU bottleneck
        if snapshot["cpu_percent"] > self.config.performance_thresholds["cpu_utilization"]:
            bottleneck = {
                "timestamp": current_time,
                "type": "cpu_bottleneck",
                "severity": "high" if snapshot["cpu_percent"] > 95 else "medium",
                "description": f"High CPU utilization: {snapshot['cpu_percent']:.1f}%",
                "metrics": {"cpu_percent": snapshot["cpu_percent"]},
                "recommendation": "Consider scaling horizontally or optimizing AI model inference for high user load"
            }
            self.bottlenecks_detected.append(bottleneck)
        
        # Memory bottleneck
        if snapshot["memory_percent"] > self.config.performance_thresholds["memory_utilization"]:
            bottleneck = {
                "timestamp": current_time,
                "type": "memory_bottleneck", 
                "severity": "high" if snapshot["memory_percent"] > 95 else "medium",
                "description": f"High memory utilization: {snapshot['memory_percent']:.1f}%",
                "metrics": {"memory_percent": snapshot["memory_percent"], "available_mb": snapshot["memory_available_mb"]},
                "recommendation": "Optimize AI model memory usage or increase available memory for concurrent users"
            }
            self.bottlenecks_detected.append(bottleneck)
        
        # Concurrent request bottleneck
        if snapshot["ai_requests_active"] > 150:  # Threshold for 100 users
            bottleneck = {
                "timestamp": current_time,
                "type": "concurrency_bottleneck",
                "severity": "medium",
                "description": f"High concurrent AI requests: {snapshot['ai_requests_active']}",
                "metrics": {"concurrent_requests": snapshot["ai_requests_active"]},
                "recommendation": "Implement request queuing and load balancing for high concurrency"
            }
            self.bottlenecks_detected.append(bottleneck)
    
    def _generate_video_processing_jobs(self) -> List[VideoProcessingJobSlim]:
        """Generate 25 video processing jobs distributed among 100 users."""
        jobs = []
        platforms = ["youtube", "tiktok", "instagram", "twitter"]
        platform_weights = [0.4, 0.3, 0.2, 0.1]
        priorities = ["low", "medium", "high", "critical"]
        priority_weights = [0.2, 0.5, 0.25, 0.05]
        
        # AI system combinations optimized for fewer jobs but more intensive processing
        system_combinations = [
            # Full processing pipeline (more common with fewer jobs)
            ["intelligent-intake", "clip-selection", "face-emotion", "viral-intelligence", "quality-prediction"],
            ["intelligent-intake", "clip-selection", "transcription", "pattern-recognition", "viral-intelligence"],
            ["intelligent-intake", "face-emotion", "aesthetic-scorer", "trend-forecasting", "platform-intelligence"],
            # Intensive analysis (more detailed with fewer jobs)
            ["intelligent-intake", "clip-selection", "face-emotion", "transcription", "pattern-recognition", "viral-intelligence", "quality-prediction"],
            ["intelligent-intake", "video-quality-assessment", "aesthetic-scorer", "audio-intelligence", "performance-optimization"],
            # Specialized processing
            ["batch-processing", "pattern-recognition", "trend-forecasting", "platform-intelligence"],
            ["real-time-learning", "intelligent-intake", "viral-intelligence", "adversarial-detector"],
            # Quality-focused processing
            ["video-quality-assessment", "quality-prediction", "aesthetic-scorer", "performance-optimization"]
        ]
        
        for i in range(self.config.total_video_jobs):
            job_id = f"job_{self.session_id}_{i:02d}"
            # Distribute jobs among users (some users may get multiple jobs)
            user_id = f"user_{(i % self.config.concurrent_users):03d}"
            video_path = f"/test/videos/intensive_video_{i:02d}.mp4"
            platform = np.random.choice(platforms, p=platform_weights)
            priority = np.random.choice(priorities, p=priority_weights)
            # More complex system combinations for intensive testing
            systems = random.choice(system_combinations)
            
            job = VideoProcessingJobSlim(
                job_id=job_id,
                user_id=user_id,
                video_path=video_path,
                platform_target=platform,
                processing_systems=systems,
                priority=priority,
                created_at=datetime.now() + timedelta(seconds=random.uniform(0, self.config.ramp_up_time_seconds)),
                expected_clips=random.randint(2, 5)  # Variable expected output
            )
            
            jobs.append(job)
            self.video_jobs[job_id] = job
        
        # Sort by creation time for realistic job scheduling
        jobs.sort(key=lambda x: x.created_at)
        
        logger.info(f"Generated {len(jobs)} intensive video processing jobs for {self.config.concurrent_users} users")
        return jobs
    
    async def _simulate_user_session(self, user_id: str, http_session: aiohttp.ClientSession, 
                                   user_jobs: List[VideoProcessingJobSlim]) -> List[Dict[str, Any]]:
        """Simulate a single user's session with intensive monitoring."""
        session_results = []
        user_start_time = time.time()
        
        logger.info(f"Starting intensive user session {user_id} with {len(user_jobs)} jobs")
        
        for job in user_jobs:
            # Wait until job creation time
            wait_time = (job.created_at - datetime.now()).total_seconds()
            if wait_time > 0:
                await asyncio.sleep(wait_time)
            
            job.started_at = datetime.now()
            job.status = "processing"
            
            # Process job through each AI system with enhanced tracking
            for ai_system in job.processing_systems:
                try:
                    # Track concurrent requests
                    self.concurrent_request_tracker[ai_system] += 1
                    
                    result = await self._process_ai_system_request(
                        user_id=user_id,
                        job_id=job.job_id,
                        ai_system=ai_system,
                        http_session=http_session,
                        job_data=job
                    )
                    session_results.append(result)
                    
                    # Update AI system metrics
                    self._update_ai_system_metrics(ai_system, result)
                    
                    # Track concurrent requests
                    self.concurrent_request_tracker[ai_system] -= 1
                    
                    # Shorter think time for intensive testing
                    think_time = random.uniform(self.config.think_time_min, self.config.think_time_max)
                    await asyncio.sleep(think_time)
                    
                except Exception as e:
                    logger.error(f"Error processing {ai_system} for job {job.job_id}: {e}")
                    # Ensure we decrement the counter even on error
                    self.concurrent_request_tracker[ai_system] = max(0, self.concurrent_request_tracker[ai_system] - 1)
                    
                    error_result = {
                        "user_id": user_id,
                        "job_id": job.job_id,
                        "ai_system": ai_system,
                        "success": False,
                        "error_message": str(e),
                        "response_time_ms": 0,
                        "timestamp": datetime.now()
                    }
                    session_results.append(error_result)
                    self._update_ai_system_metrics(ai_system, error_result)
            
            job.completed_at = datetime.now()
            job.status = "completed"
            job.actual_clips = random.randint(1, job.expected_clips)  # Simulate variable output
            
            logger.debug(f"User {user_id} completed intensive job {job.job_id}")
        
        session_duration = time.time() - user_start_time
        logger.info(f"User {user_id} intensive session completed in {session_duration:.2f}s with {len(session_results)} requests")
        
        return session_results
    
    async def _process_ai_system_request(self, user_id: str, job_id: str, ai_system: str, 
                                       http_session: aiohttp.ClientSession, 
                                       job_data: VideoProcessingJobSlim) -> Dict[str, Any]:
        """Process a request to a specific AI system with enhanced monitoring."""
        request_id = f"{job_id}_{ai_system}_{int(time.time())}"
        endpoint = f"/functions/v1/{ai_system}"
        
        # Generate realistic payload for the AI system
        payload = self._generate_ai_system_payload(ai_system, job_data)
        
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer test-token-{user_id}',
            'User-Agent': f'LoadTest-100Users-{user_id}',
            'X-Request-ID': request_id,
            'X-Job-ID': job_id,
            'X-AI-System': ai_system,
            'X-Load-Test': 'intensive-100u-25j'
        }
        
        start_time = time.time()
        queue_wait_start = time.time()
        
        try:
            url = f"{self.config.base_url}{endpoint}"
            
            async with http_session.post(
                url=url,
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=45)  # Shorter timeout for intensive testing
            ) as response:
                response_text = await response.text()
                end_time = time.time()
                response_time_ms = int((end_time - start_time) * 1000)
                queue_wait_time_ms = int((start_time - queue_wait_start) * 1000)
                
                success = 200 <= response.status < 300
                
                # Get current resource usage
                cpu_usage = psutil.cpu_percent()
                memory_usage = psutil.virtual_memory().percent
                gpu_usage = 0.0
                
                if self.config.enable_gpu_monitoring:
                    try:
                        import GPUtil
                        gpus = GPUtil.getGPUs()
                        if gpus:
                            gpu_usage = gpus[0].load * 100
                    except:
                        pass
                
                result = {
                    "session_id": self.session_id,
                    "request_id": request_id,
                    "user_id": user_id,
                    "job_id": job_id,
                    "ai_system": ai_system,
                    "endpoint": endpoint,
                    "start_time": start_time,
                    "end_time": end_time,
                    "response_time_ms": response_time_ms,
                    "status_code": response.status,
                    "success": success,
                    "payload_size": len(json.dumps(payload)),
                    "response_size": len(response_text),
                    "error_message": None if success else f"HTTP {response.status}: {response_text[:200]}",
                    "cpu_usage": cpu_usage,
                    "memory_usage": memory_usage,
                    "gpu_usage": gpu_usage,
                    "concurrent_requests": self.concurrent_request_tracker[ai_system],
                    "queue_wait_time_ms": queue_wait_time_ms,
                    "timestamp": datetime.now()
                }
                
                return result
                
        except asyncio.TimeoutError:
            end_time = time.time()
            response_time_ms = int((end_time - start_time) * 1000)
            
            return {
                "session_id": self.session_id,
                "request_id": request_id,
                "user_id": user_id,
                "job_id": job_id,
                "ai_system": ai_system,
                "endpoint": endpoint,
                "start_time": start_time,
                "end_time": end_time,
                "response_time_ms": response_time_ms,
                "status_code": 408,
                "success": False,
                "payload_size": len(json.dumps(payload)),
                "response_size": 0,
                "error_message": "Request timeout - intensive load",
                "cpu_usage": psutil.cpu_percent(),
                "memory_usage": psutil.virtual_memory().percent,
                "gpu_usage": 0.0,
                "concurrent_requests": self.concurrent_request_tracker[ai_system],
                "queue_wait_time_ms": 0,
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            end_time = time.time()
            response_time_ms = int((end_time - start_time) * 1000)
            
            return {
                "session_id": self.session_id,
                "request_id": request_id,
                "user_id": user_id,
                "job_id": job_id,
                "ai_system": ai_system,
                "endpoint": endpoint,
                "start_time": start_time,
                "end_time": end_time,
                "response_time_ms": response_time_ms,
                "status_code": 500,
                "success": False,
                "payload_size": len(json.dumps(payload)),
                "response_size": 0,
                "error_message": str(e),
                "cpu_usage": psutil.cpu_percent(),
                "memory_usage": psutil.virtual_memory().percent,
                "gpu_usage": 0.0,
                "concurrent_requests": self.concurrent_request_tracker[ai_system],
                "queue_wait_time_ms": 0,
                "timestamp": datetime.now()
            }
    
    def _generate_ai_system_payload(self, ai_system: str, job_data: VideoProcessingJobSlim) -> Dict[str, Any]:
        """Generate realistic payload for specific AI system optimized for intensive testing."""
        base_payload = {
            "job_id": job_data.job_id,
            "video_path": job_data.video_path,
            "platform_target": job_data.platform_target,
            "priority": job_data.priority,
            "expected_clips": job_data.expected_clips,
            "timestamp": datetime.now().isoformat(),
            "load_test_mode": "intensive_100u_25j"
        }
        
        # System-specific payload enhancements for intensive testing
        if ai_system == "intelligent-intake":
            base_payload.update({
                "analysis_depth": "comprehensive",
                "extract_metadata": True,
                "quality_check": True,
                "format_validation": True,
                "intensive_mode": True
            })
        
        elif ai_system == "clip-selection":
            base_payload.update({
                "target_duration": random.choice([15.0, 30.0, 60.0]),
                "max_clips": job_data.expected_clips,
                "viral_optimization": True,
                "engagement_focus": "high",
                "quality_threshold": 0.85,
                "intensive_analysis": True
            })
        
        elif ai_system == "face-emotion":
            base_payload.update({
                "emotion_depth": "comprehensive",
                "face_tracking": True,
                "emotion_timeline": True,
                "micro_expressions": True,
                "engagement_analysis": True,
                "multi_face_tracking": True
            })
        
        elif ai_system == "viral-intelligence":
            base_payload.update({
                "trend_analysis": True,
                "platform_optimization": True,
                "competitive_analysis": True,
                "seasonal_factors": True,
                "audience_targeting": job_data.platform_target,
                "intensive_scoring": True
            })
        
        elif ai_system == "quality-prediction":
            base_payload.update({
                "quality_metrics": ["vmaf", "psnr", "ssim", "lpips"],
                "prediction_confidence": True,
                "improvement_suggestions": True,
                "platform_specific": True,
                "detailed_analysis": True
            })
        
        else:
            # Generic AI system payload with intensive options
            base_payload.update({
                "analysis_type": "comprehensive",
                "confidence_threshold": 0.8,
                "return_metadata": True,
                "intensive_processing": True
            })
        
        return base_payload
    
    def _update_ai_system_metrics(self, ai_system: str, result: Dict[str, Any]):
        """Update metrics for a specific AI system with enhanced tracking."""
        metrics = self.ai_system_metrics[ai_system]
        
        metrics.total_requests += 1
        
        if result["success"]:
            metrics.successful_requests += 1
        else:
            metrics.failed_requests += 1
        
        # Track concurrent requests
        concurrent_requests = result.get("concurrent_requests", 0)
        metrics.peak_concurrent_requests = max(metrics.peak_concurrent_requests, concurrent_requests)
        
        # Add to request results for analysis
        self.request_results.append(result)
        
        # Update performance metrics if we have enough data
        if metrics.total_requests >= 5:  # Lower threshold for fewer jobs
            system_results = [r for r in self.request_results if r["ai_system"] == ai_system]
            response_times = [r["response_time_ms"] for r in system_results]
            concurrent_values = [r.get("concurrent_requests", 0) for r in system_results]
            
            metrics.avg_response_time_ms = statistics.mean(response_times)
            metrics.p95_response_time_ms = np.percentile(response_times, 95)
            metrics.p99_response_time_ms = np.percentile(response_times, 99)
            metrics.min_response_time_ms = min(response_times)
            metrics.max_response_time_ms = max(response_times)
            metrics.error_rate = metrics.failed_requests / metrics.total_requests
            metrics.avg_concurrent_requests = statistics.mean(concurrent_values)
            
            # Calculate throughput
            if system_results:
                duration = max(r["end_time"] for r in system_results) - min(r["start_time"] for r in system_results)
                metrics.throughput_rps = len(system_results) / duration if duration > 0 else 0
            
            # Resource usage averages
            metrics.avg_cpu_usage = statistics.mean([r["cpu_usage"] for r in system_results])
            metrics.avg_memory_usage = statistics.mean([r["memory_usage"] for r in system_results])
            metrics.avg_gpu_usage = statistics.mean([r["gpu_usage"] for r in system_results])
            
            # Check for bottlenecks
            self._check_ai_system_bottlenecks(ai_system, metrics)
    
    def _check_ai_system_bottlenecks(self, ai_system: str, metrics: AISystemLoadMetrics):
        """Check for bottlenecks in specific AI system with intensive load thresholds."""
        bottlenecks = []
        
        # Response time bottleneck (adjusted for intensive load)
        if metrics.avg_response_time_ms > self.config.performance_thresholds["avg_response_time_ms"]:
            bottlenecks.append(f"High average response time: {metrics.avg_response_time_ms:.0f}ms")
        
        # P95 response time bottleneck
        if metrics.p95_response_time_ms > self.config.performance_thresholds["p95_response_time_ms"]:
            bottlenecks.append(f"High P95 response time: {metrics.p95_response_time_ms:.0f}ms")
        
        # Error rate bottleneck
        if metrics.error_rate > (1 - self.config.performance_thresholds["success_rate"]):
            bottlenecks.append(f"High error rate: {metrics.error_rate:.2%}")
        
        # Throughput bottleneck (adjusted for fewer jobs)
        if metrics.throughput_rps < (self.config.performance_thresholds["throughput_rps"] * 0.6):
            bottlenecks.append(f"Low throughput: {metrics.throughput_rps:.1f} RPS")
        
        # Concurrency bottleneck
        if metrics.peak_concurrent_requests > 25:  # High for intensive user load
            bottlenecks.append(f"High peak concurrency: {metrics.peak_concurrent_requests} requests")
        
        metrics.bottlenecks_detected = bottlenecks
        
        # Log bottlenecks for this AI system
        if bottlenecks:
            bottleneck_record = {
                "timestamp": datetime.now(),
                "type": "ai_system_bottleneck",
                "ai_system": ai_system,
                "severity": "high" if len(bottlenecks) >= 3 else "medium",
                "description": f"Performance issues detected in {ai_system} under intensive load",
                "metrics": {
                    "avg_response_time_ms": metrics.avg_response_time_ms,
                    "error_rate": metrics.error_rate,
                    "throughput_rps": metrics.throughput_rps,
                    "peak_concurrent": metrics.peak_concurrent_requests
                },
                "bottlenecks": bottlenecks,
                "recommendation": self._generate_ai_system_recommendations(ai_system, bottlenecks)
            }
            self.bottlenecks_detected.append(bottleneck_record)
    
    def _generate_ai_system_recommendations(self, ai_system: str, bottlenecks: List[str]) -> str:
        """Generate optimization recommendations for AI system bottlenecks under intensive load."""
        recommendations = []
        
        if any("response time" in b for b in bottlenecks):
            recommendations.append(f"Optimize {ai_system} model inference for high user concurrency")
        
        if any("error rate" in b for b in bottlenecks):
            recommendations.append(f"Implement robust error handling and circuit breakers for {ai_system}")
        
        if any("throughput" in b for b in bottlenecks):
            recommendations.append(f"Scale {ai_system} horizontally to handle 100+ concurrent users")
        
        if any("concurrency" in b for b in bottlenecks):
            recommendations.append(f"Implement request queuing and load balancing for {ai_system}")
        
        return "; ".join(recommendations) if recommendations else "Monitor system performance under intensive user load"
    
    async def run_intensive_load_test(self) -> Dict[str, Any]:
        """
        Run the intensive load test with 100 concurrent users and 25 video processing jobs.
        
        Returns:
            Comprehensive test results and performance analysis
        """
        logger.info(f"Starting intensive AI systems load test - Session: {self.session_id}")
        logger.info(f"Configuration: {self.config.concurrent_users} users, {self.config.total_video_jobs} jobs")
        
        test_start_time = time.time()
        
        # Start resource monitoring
        self._start_resource_monitoring()
        
        try:
            # Generate video processing jobs
            jobs = self._generate_video_processing_jobs()
            
            # Distribute jobs among users (some users may have no jobs, others multiple)
            jobs_per_user = defaultdict(list)
            for job in jobs:
                jobs_per_user[job.user_id].append(job)
            
            # Create HTTP session with connection pooling optimized for 100 users
            connector = aiohttp.TCPConnector(
                limit=self.config.concurrent_users * 2,
                limit_per_host=self.config.concurrent_users * 2,
                ttl_dns_cache=300,
                use_dns_cache=True
            )
            
            all_results = []
            
            async with aiohttp.ClientSession(connector=connector) as http_session:
                # Create user simulation tasks for all 100 users
                user_tasks = []
                for user_id in [f"user_{i:03d}" for i in range(self.config.concurrent_users)]:
                    user_jobs = jobs_per_user[user_id]
                    # Create task even for users with no jobs (they simulate browsing/idle behavior)
                    task = asyncio.create_task(
                        self._simulate_user_session(user_id, http_session, user_jobs)
                    )
                    user_tasks.append(task)
                
                # Wait for all users to complete with timeout
                try:
                    results_lists = await asyncio.wait_for(
                        asyncio.gather(*user_tasks, return_exceptions=True),
                        timeout=self.config.test_duration_seconds + 600  # Extra buffer
                    )
                    
                    # Collect all results
                    for results in results_lists:
                        if isinstance(results, Exception):
                            logger.error(f"User simulation failed: {results}")
                        else:
                            all_results.extend(results)
                
                except asyncio.TimeoutError:
                    logger.warning("Intensive load test timed out, collecting partial results")
                    
                    # Cancel remaining tasks
                    for task in user_tasks:
                        if not task.done():
                            task.cancel()
            
            # Stop resource monitoring
            self._stop_resource_monitoring()
            
            test_duration = time.time() - test_start_time
            
            # Generate comprehensive analysis
            analysis = self._generate_intensive_analysis(test_duration)
            
            # Store all results to database
            self._store_results_to_database()
            
            logger.info(f"Intensive load test completed in {test_duration:.2f}s")
            logger.info(f"Processed {len(all_results)} total requests across {len(self.ai_systems)} AI systems")
            
            return analysis
            
        except Exception as e:
            logger.error(f"Intensive load test failed: {e}")
            self._stop_resource_monitoring()
            raise
    
    def _generate_intensive_analysis(self, test_duration: float) -> Dict[str, Any]:
        """Generate comprehensive analysis of intensive load test results."""
        
        # Overall statistics
        total_requests = len(self.request_results)
        successful_requests = sum(1 for r in self.request_results if r["success"])
        failed_requests = total_requests - successful_requests
        success_rate = successful_requests / total_requests if total_requests > 0 else 0
        
        # Response time analysis
        response_times = [r["response_time_ms"] for r in self.request_results]
        if response_times:
            avg_response_time = statistics.mean(response_times)
            median_response_time = statistics.median(response_times)
            p95_response_time = np.percentile(response_times, 95)
            p99_response_time = np.percentile(response_times, 99)
            min_response_time = min(response_times)
            max_response_time = max(response_times)
        else:
            avg_response_time = median_response_time = p95_response_time = 0
            p99_response_time = min_response_time = max_response_time = 0
        
        # Throughput calculation
        throughput_rps = total_requests / test_duration if test_duration > 0 else 0
        
        # User distribution analysis
        users_with_jobs = len(set(job.user_id for job in self.video_jobs.values()))
        avg_jobs_per_active_user = self.config.total_video_jobs / users_with_jobs if users_with_jobs > 0 else 0
        
        # Concurrency analysis
        peak_concurrent = max(sum(self.concurrent_request_tracker.values()) for _ in range(1)) if self.concurrent_request_tracker else 0
        
        # Resource utilization analysis
        if self.resource_snapshots:
            cpu_values = [s["cpu_percent"] for s in self.resource_snapshots]
            memory_values = [s["memory_percent"] for s in self.resource_snapshots]
            gpu_values = [s["gpu_utilization"] for s in self.resource_snapshots]
            concurrent_values = [s["ai_requests_active"] for s in self.resource_snapshots]
            
            resource_analysis = {
                "avg_cpu_percent": statistics.mean(cpu_values),
                "peak_cpu_percent": max(cpu_values),
                "avg_memory_percent": statistics.mean(memory_values),
                "peak_memory_percent": max(memory_values),
                "avg_gpu_percent": statistics.mean(gpu_values) if self.config.enable_gpu_monitoring else 0,
                "peak_gpu_percent": max(gpu_values) if self.config.enable_gpu_monitoring else 0,
                "avg_concurrent_requests": statistics.mean(concurrent_values),
                "peak_concurrent_requests": max(concurrent_values),
                "peak_connections": max(s["active_connections"] for s in self.resource_snapshots),
                "avg_load_average": statistics.mean([s["load_average"] for s in self.resource_snapshots])
            }
        else:
            resource_analysis = {}
        
        # AI System performance breakdown
        ai_system_summary = {}
        for system_name, metrics in self.ai_system_metrics.items():
            if metrics.total_requests > 0:
                ai_system_summary[system_name] = {
                    "total_requests": metrics.total_requests,
                    "success_rate": (metrics.successful_requests / metrics.total_requests) if metrics.total_requests > 0 else 0,
                    "avg_response_time_ms": metrics.avg_response_time_ms,
                    "p95_response_time_ms": metrics.p95_response_time_ms,
                    "throughput_rps": metrics.throughput_rps,
                    "error_rate": metrics.error_rate,
                    "peak_concurrent_requests": metrics.peak_concurrent_requests,
                    "avg_concurrent_requests": metrics.avg_concurrent_requests,
                    "bottlenecks": metrics.bottlenecks_detected
                }
        
        # Performance evaluation against thresholds
        performance_evaluation = {
            "avg_response_time": {
                "value": avg_response_time,
                "threshold": self.config.performance_thresholds["avg_response_time_ms"],
                "passed": avg_response_time <= self.config.performance_thresholds["avg_response_time_ms"]
            },
            "p95_response_time": {
                "value": p95_response_time,
                "threshold": self.config.performance_thresholds["p95_response_time_ms"],
                "passed": p95_response_time <= self.config.performance_thresholds["p95_response_time_ms"]
            },
            "success_rate": {
                "value": success_rate,
                "threshold": self.config.performance_thresholds["success_rate"],
                "passed": success_rate >= self.config.performance_thresholds["success_rate"]
            },
            "throughput": {
                "value": throughput_rps,
                "threshold": self.config.performance_thresholds["throughput_rps"],
                "passed": throughput_rps >= self.config.performance_thresholds["throughput_rps"]
            }
        }
        
        # Overall test result
        all_criteria_passed = all(criteria.get("passed", False) for criteria in performance_evaluation.values())
        
        # Top bottlenecks
        top_bottlenecks = sorted(
            self.bottlenecks_detected,
            key=lambda x: x.get("severity") == "high",
            reverse=True
        )[:10]
        
        # Recommendations
        recommendations = self._generate_intensive_optimization_recommendations(
            ai_system_summary, resource_analysis, top_bottlenecks
        )
        
        return {
            "test_session": {
                "session_id": self.session_id,
                "test_type": "intensive_100_users_25_jobs",
                "test_duration_seconds": test_duration,
                "concurrent_users": self.config.concurrent_users,
                "total_video_jobs": self.config.total_video_jobs,
                "users_with_jobs": users_with_jobs,
                "avg_jobs_per_active_user": avg_jobs_per_active_user,
                "configuration": self.config.__dict__
            },
            "overall_performance": {
                "total_requests": total_requests,
                "successful_requests": successful_requests,
                "failed_requests": failed_requests,
                "success_rate": success_rate,
                "throughput_rps": throughput_rps
            },
            "response_time_metrics": {
                "average_ms": avg_response_time,
                "median_ms": median_response_time,
                "p95_ms": p95_response_time,
                "p99_ms": p99_response_time,
                "min_ms": min_response_time,
                "max_ms": max_response_time
            },
            "concurrency_metrics": {
                "peak_concurrent_requests": peak_concurrent,
                "avg_concurrent_requests": resource_analysis.get("avg_concurrent_requests", 0),
                "concurrent_users": self.config.concurrent_users
            },
            "resource_utilization": resource_analysis,
            "ai_systems_performance": ai_system_summary,
            "user_distribution": {
                "total_users": self.config.concurrent_users,
                "users_with_jobs": users_with_jobs,
                "users_idle": self.config.concurrent_users - users_with_jobs,
                "avg_jobs_per_active_user": avg_jobs_per_active_user
            },
            "performance_evaluation": performance_evaluation,
            "overall_result": "PASSED" if all_criteria_passed else "FAILED",
            "bottlenecks_detected": top_bottlenecks,
            "optimization_recommendations": recommendations,
            "database_path": self.config.database_path,
            "test_efficiency": {
                "requests_per_job": total_requests / self.config.total_video_jobs if self.config.total_video_jobs > 0 else 0,
                "requests_per_user": total_requests / self.config.concurrent_users if self.config.concurrent_users > 0 else 0,
                "utilization_rate": users_with_jobs / self.config.concurrent_users if self.config.concurrent_users > 0 else 0
            }
        }
    
    def _generate_intensive_optimization_recommendations(self, ai_systems: Dict[str, Any], 
                                                       resources: Dict[str, Any], 
                                                       bottlenecks: List[Dict[str, Any]]) -> List[str]:
        """Generate optimization recommendations for intensive 100-user load testing."""
        recommendations = []
        
        # High concurrency recommendations
        if resources.get("peak_concurrent_requests", 0) > 50:
            recommendations.append("Implement advanced request queuing and load balancing for high user concurrency")
        
        if resources.get("peak_cpu_percent", 0) > 85:
            recommendations.append("Scale CPU resources horizontally - high utilization detected with 100 concurrent users")
        
        if resources.get("peak_memory_percent", 0) > 85:
            recommendations.append("Optimize memory usage or scale vertically - intensive user load detected")
        
        # AI system-specific recommendations for intensive load
        slow_systems = [name for name, metrics in ai_systems.items() 
                       if metrics.get("avg_response_time_ms", 0) > 3000]
        if slow_systems:
            recommendations.append(f"Optimize AI systems for high user load: {', '.join(slow_systems[:3])}")
        
        high_concurrency_systems = [name for name, metrics in ai_systems.items()
                                   if metrics.get("peak_concurrent_requests", 0) > 20]
        if high_concurrency_systems:
            recommendations.append(f"Implement better concurrency handling: {', '.join(high_concurrency_systems[:3])}")
        
        # User distribution recommendations
        total_users = 100
        users_with_jobs = len([name for name, metrics in ai_systems.items() if metrics.get("total_requests", 0) > 0])
        if users_with_jobs < total_users * 0.3:
            recommendations.append("Consider better job distribution among users to maximize resource utilization")
        
        # Intensive load specific recommendations
        recommendations.extend([
            "Implement connection pooling optimization for 100+ concurrent users",
            "Consider implementing user session caching to reduce overhead",
            "Optimize database connection pooling for high user concurrency",
            "Implement intelligent request routing based on current system load",
            "Consider implementing user request prioritization based on job complexity",
            "Optimize AI model serving for batch inference with high user load",
            "Implement circuit breakers to prevent cascade failures under load",
            "Consider implementing adaptive rate limiting per user",
            "Optimize resource allocation for mixed user activity patterns",
            "Implement comprehensive monitoring for user experience under load"
        ])
        
        return recommendations[:15]  # Limit to top 15 recommendations
    
    def _store_results_to_database(self):
        """Store all test results to database with enhanced tracking."""
        conn = sqlite3.connect(self.config.database_path)
        cursor = conn.cursor()
        
        try:
            # Store test session
            cursor.execute('''
                INSERT OR REPLACE INTO test_sessions 
                (session_id, start_time, end_time, config, status, total_users, total_jobs)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                self.session_id,
                datetime.now() - timedelta(seconds=1800),  # Approximate start time
                datetime.now(),
                json.dumps(self.config.__dict__, default=str),
                "completed",
                self.config.concurrent_users,
                self.config.total_video_jobs
            ))
            
            # Store request results with enhanced data
            for result in self.request_results:
                cursor.execute('''
                    INSERT INTO request_results 
                    (session_id, request_id, user_id, ai_system, endpoint, start_time, end_time,
                     response_time_ms, status_code, success, payload_size, response_size,
                     error_message, cpu_usage, memory_usage, gpu_usage, concurrent_requests, queue_wait_time_ms)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    result["session_id"], result["request_id"], result["user_id"],
                    result["ai_system"], result["endpoint"], result["start_time"],
                    result["end_time"], result["response_time_ms"], result["status_code"],
                    result["success"], result["payload_size"], result["response_size"],
                    result["error_message"], result["cpu_usage"], result["memory_usage"],
                    result["gpu_usage"], result.get("concurrent_requests", 0),
                    result.get("queue_wait_time_ms", 0)
                ))
            
            # Store resource snapshots with AI request tracking
            for snapshot in self.resource_snapshots:
                cursor.execute('''
                    INSERT INTO resource_snapshots 
                    (session_id, timestamp, cpu_percent, memory_percent, memory_available_mb,
                     disk_io_read_mb, disk_io_write_mb, network_bytes_sent, network_bytes_recv,
                     gpu_utilization, gpu_memory_used_mb, active_connections, load_average, ai_requests_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    self.session_id, snapshot["timestamp"], snapshot["cpu_percent"],
                    snapshot["memory_percent"], snapshot["memory_available_mb"],
                    snapshot["disk_io_read_mb"], snapshot["disk_io_write_mb"],
                    snapshot["network_bytes_sent"], snapshot["network_bytes_recv"],
                    snapshot["gpu_utilization"], snapshot["gpu_memory_used_mb"],
                    snapshot["active_connections"], snapshot["load_average"],
                    snapshot["ai_requests_active"]
                ))
            
            # Store video processing jobs
            for job in self.video_jobs.values():
                cursor.execute('''
                    INSERT INTO video_processing_jobs 
                    (session_id, job_id, user_id, video_path, platform_target,
                     processing_systems, priority, status, created_at, started_at,
                     completed_at, expected_clips, actual_clips, result_data, error_message)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    self.session_id, job.job_id, job.user_id, job.video_path,
                    job.platform_target, json.dumps(job.processing_systems),
                    job.priority, job.status, job.created_at, job.started_at,
                    job.completed_at, job.expected_clips, job.actual_clips,
                    json.dumps(job.result_data) if job.result_data else None,
                    job.error_message
                ))
            
            # Store AI system performance metrics
            for system_name, metrics in self.ai_system_metrics.items():
                cursor.execute('''
                    INSERT INTO ai_system_performance 
                    (session_id, system_name, total_requests, successful_requests, failed_requests,
                     avg_response_time_ms, p95_response_time_ms, p99_response_time_ms,
                     throughput_rps, error_rate, avg_cpu_usage, avg_memory_usage,
                     avg_gpu_usage, peak_concurrent_requests, avg_concurrent_requests, bottlenecks_detected)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    self.session_id, system_name, metrics.total_requests,
                    metrics.successful_requests, metrics.failed_requests,
                    metrics.avg_response_time_ms, metrics.p95_response_time_ms,
                    metrics.p99_response_time_ms, metrics.throughput_rps,
                    metrics.error_rate, metrics.avg_cpu_usage, metrics.avg_memory_usage,
                    metrics.avg_gpu_usage, metrics.peak_concurrent_requests,
                    metrics.avg_concurrent_requests, json.dumps(metrics.bottlenecks_detected)
                ))
            
            # Store bottlenecks detected
            for bottleneck in self.bottlenecks_detected:
                cursor.execute('''
                    INSERT INTO performance_bottlenecks 
                    (session_id, timestamp, bottleneck_type, ai_system, severity,
                     description, metrics, recommendation)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    self.session_id, bottleneck["timestamp"], bottleneck["type"],
                    bottleneck.get("ai_system"), bottleneck["severity"],
                    bottleneck["description"], json.dumps(bottleneck.get("metrics", {})),
                    bottleneck.get("recommendation", "")
                ))
            
            conn.commit()
            logger.info(f"Stored all intensive test results to database: {self.config.database_path}")
            
        except Exception as e:
            logger.error(f"Error storing results to database: {e}")
            conn.rollback()
        finally:
            conn.close()

def main():
    """Main function for running the intensive AI systems load test."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Intensive AI Systems Load Test - 100 Users, 25 Jobs")
    parser.add_argument("--users", type=int, default=100, help="Number of concurrent users")
    parser.add_argument("--jobs", type=int, default=25, help="Total video processing jobs")
    parser.add_argument("--duration", type=int, default=1800, help="Test duration in seconds")
    parser.add_argument("--base-url", default="http://localhost:54321", help="Base URL for API")
    parser.add_argument("--output", help="Output file for test report")
    parser.add_argument("--database", help="Database path for storing results")
    parser.add_argument("--disable-gpu", action="store_true", help="Disable GPU monitoring")
    
    args = parser.parse_args()
    
    # Create configuration
    config = CustomLoadTestConfiguration(
        concurrent_users=args.users,
        total_video_jobs=args.jobs,
        test_duration_seconds=args.duration,
        base_url=args.base_url,
        database_path=args.database or f"ai_systems_intensive_{args.users}u_{args.jobs}j_{int(time.time())}.db",
        enable_gpu_monitoring=not args.disable_gpu
    )
    
    # Run load test
    async def run_test():
        tester = CustomAISystemsLoadTester(config)
        
        try:
            results = await tester.run_intensive_load_test()
            
            # Save results
            output_file = args.output or f"ai_systems_intensive_load_test_report_{int(time.time())}.json"
            with open(output_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            
            logger.info(f"Intensive load test report saved to: {output_file}")
            logger.info(f"Database with detailed results: {config.database_path}")
            
            # Print summary
            print("\n" + "="*80)
            print("INTENSIVE AI SYSTEMS LOAD TEST SUMMARY")
            print("="*80)
            print(f"Test Type: {results['test_session']['test_type']}")
            print(f"Test Result: {results['overall_result']}")
            print(f"Concurrent Users: {results['test_session']['concurrent_users']:,}")
            print(f"Video Jobs: {results['test_session']['total_video_jobs']:,}")
            print(f"Users with Jobs: {results['test_session']['users_with_jobs']:,}")
            print(f"Total Requests: {results['overall_performance']['total_requests']:,}")
            print(f"Success Rate: {results['overall_performance']['success_rate']:.2%}")
            print(f"Average Response Time: {results['response_time_metrics']['average_ms']:.0f}ms")
            print(f"P95 Response Time: {results['response_time_metrics']['p95_ms']:.0f}ms")
            print(f"Throughput: {results['overall_performance']['throughput_rps']:.1f} RPS")
            
            if results['resource_utilization']:
                print(f"Peak CPU: {results['resource_utilization'].get('peak_cpu_percent', 0):.1f}%")
                print(f"Peak Memory: {results['resource_utilization'].get('peak_memory_percent', 0):.1f}%")
                print(f"Peak Concurrent Requests: {results['resource_utilization'].get('peak_concurrent_requests', 0)}")
                if config.enable_gpu_monitoring:
                    print(f"Peak GPU: {results['resource_utilization'].get('peak_gpu_percent', 0):.1f}%")
            
            print(f"\nUser Distribution:")
            print(f"  Users with Jobs: {results['user_distribution']['users_with_jobs']}")
            print(f"  Idle Users: {results['user_distribution']['users_idle']}")
            print(f"  Avg Jobs per Active User: {results['user_distribution']['avg_jobs_per_active_user']:.2f}")
            print(f"  User Utilization Rate: {results['test_efficiency']['utilization_rate']:.2%}")
            
            print(f"\nBottlenecks Detected: {len(results['bottlenecks_detected'])}")
            print(f"AI Systems Tested: {len(results['ai_systems_performance'])}")
            
            if results['bottlenecks_detected']:
                print("\nTop Bottlenecks:")
                for i, bottleneck in enumerate(results['bottlenecks_detected'][:5], 1):
                    print(f"  {i}. {bottleneck['description']} ({bottleneck['severity']})")
            
            print("\nTop Recommendations:")
            for i, rec in enumerate(results['optimization_recommendations'][:5], 1):
                print(f"  {i}. {rec}")
            
            print("="*80)
            
        except Exception as e:
            logger.error(f"Intensive load test failed: {e}")
            raise
    
    # Run the test
    asyncio.run(run_test())

if __name__ == "__main__":
    main()