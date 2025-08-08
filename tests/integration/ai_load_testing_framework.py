#!/usr/bin/env python3
"""
Auriel AI Load Testing Framework for AI Edge Functions
Checkpoint 15.1.2: Implement load testing for concurrent AI processing

This framework provides comprehensive load testing capabilities for all AI Edge Functions
with concurrent user simulation, performance bottleneck identification, and CI/CD integration.

Created: 2025-01-26
Author: Claude 4 - Integration Testing & Production Optimization Specialist
"""

import asyncio
import aiohttp
import json
import time
import random
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
import numpy as np
from pathlib import Path
import logging
import yaml
import sqlite3
from collections import defaultdict
import psutil
import threading
import queue

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class LoadTestScenario:
    """Configuration for a load testing scenario."""
    name: str
    endpoint: str
    method: str = "POST"
    concurrent_users: int = 10
    requests_per_user: int = 10
    ramp_up_time: int = 30  # seconds
    test_duration: int = 300  # seconds
    think_time_min: float = 1.0  # seconds between requests
    think_time_max: float = 5.0
    payload_template: Dict[str, Any] = None
    headers: Dict[str, str] = None
    expected_response_time_ms: int = 2000
    expected_success_rate: float = 0.95
    platform_weights: Dict[str, float] = None  # For multi-platform testing

@dataclass
class LoadTestResult:
    """Results from a single request during load testing."""
    scenario_name: str
    user_id: int
    request_id: str
    endpoint: str
    start_time: float
    end_time: float
    response_time_ms: int
    status_code: int
    success: bool
    error_message: Optional[str] = None
    response_size_bytes: int = 0
    cpu_usage_percent: float = 0.0
    memory_usage_mb: float = 0.0
    timestamp: str = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.fromtimestamp(self.start_time).isoformat()

@dataclass
class SystemMetrics:
    """System resource metrics during load testing."""
    timestamp: float
    cpu_percent: float
    memory_percent: float
    memory_available_mb: float
    disk_io_read_mb: float
    disk_io_write_mb: float
    network_bytes_sent: int
    network_bytes_recv: int
    active_connections: int

class AILoadTestingFramework:
    """
    Comprehensive load testing framework for AI Edge Functions.
    
    Features:
    - Concurrent user simulation with realistic behavior patterns
    - Performance bottleneck identification with system monitoring
    - Configurable test scenarios for different AI operations
    - Real-time metrics collection and analysis
    - CI/CD integration with automated reporting
    """
    
    def __init__(self, base_url: str = "http://localhost:54321", config_path: Optional[str] = None):
        self.base_url = base_url.rstrip('/')
        self.config_path = config_path
        self.scenarios: List[LoadTestScenario] = []
        self.results: List[LoadTestResult] = []
        self.system_metrics: List[SystemMetrics] = []
        self.db_path = "data/databases/sqlite/deployment/load_test_results.db"
        self.metrics_queue = queue.Queue()
        self.monitoring_active = False
        
        # Initialize database
        self._init_database()
        
        # Load configuration if provided
        if config_path and Path(config_path).exists():
            self._load_configuration(config_path)
        else:
            self._create_default_scenarios()
    
    def _init_database(self):
        """Initialize SQLite database for storing test results."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create results table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS load_test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scenario_name TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                request_id TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                start_time REAL NOT NULL,
                end_time REAL NOT NULL,
                response_time_ms INTEGER NOT NULL,
                status_code INTEGER NOT NULL,
                success BOOLEAN NOT NULL,
                error_message TEXT,
                response_size_bytes INTEGER DEFAULT 0,
                cpu_usage_percent REAL DEFAULT 0.0,
                memory_usage_mb REAL DEFAULT 0.0,
                timestamp TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create system metrics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL NOT NULL,
                cpu_percent REAL NOT NULL,
                memory_percent REAL NOT NULL,
                memory_available_mb REAL NOT NULL,
                disk_io_read_mb REAL DEFAULT 0.0,
                disk_io_write_mb REAL DEFAULT 0.0,
                network_bytes_sent INTEGER DEFAULT 0,
                network_bytes_recv INTEGER DEFAULT 0,
                active_connections INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create test sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                start_time DATETIME NOT NULL,
                end_time DATETIME,
                total_requests INTEGER DEFAULT 0,
                successful_requests INTEGER DEFAULT 0,
                failed_requests INTEGER DEFAULT 0,
                avg_response_time_ms REAL DEFAULT 0.0,
                max_response_time_ms INTEGER DEFAULT 0,
                min_response_time_ms INTEGER DEFAULT 0,
                throughput_rps REAL DEFAULT 0.0,
                cpu_avg_percent REAL DEFAULT 0.0,
                memory_avg_percent REAL DEFAULT 0.0,
                status TEXT DEFAULT 'running',
                config TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _load_configuration(self, config_path: str):
        """Load test configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            self.scenarios = []
            for scenario_config in config.get('scenarios', []):
                scenario = LoadTestScenario(**scenario_config)
                self.scenarios.append(scenario)
                
            logger.info(f"Loaded {len(self.scenarios)} test scenarios from {config_path}")
        except Exception as e:
            logger.error(f"Failed to load configuration from {config_path}: {e}")
            self._create_default_scenarios()
    
    def _create_default_scenarios(self):
        """Create default load testing scenarios for all AI Edge Functions."""
        # AI Edge Functions endpoints based on the supabase functions discovered
        ai_endpoints = [
            "predict-viral-score",
            "recognize-patterns", 
            "moderate-content",
            "process-video",
            "ml-inference",
            "batch-process",
            "adaptive-learning",
            "ai-analytics",
            "ai-model-registry",
            "model-versioning",
            "batch-inference",
            "webhook-handler",
            "scheduled-jobs"
        ]
        
        platform_weights = {
            "youtube": 0.4,
            "tiktok": 0.3,
            "instagram": 0.2,
            "twitter": 0.1
        }
        
        for endpoint in ai_endpoints:
            # Light load scenario
            self.scenarios.append(LoadTestScenario(
                name=f"{endpoint}_light_load",
                endpoint=f"/functions/v1/{endpoint}",
                concurrent_users=5,
                requests_per_user=20,
                test_duration=120,
                expected_response_time_ms=1500,
                payload_template=self._get_payload_template(endpoint),
                platform_weights=platform_weights
            ))
            
            # Medium load scenario
            self.scenarios.append(LoadTestScenario(
                name=f"{endpoint}_medium_load",
                endpoint=f"/functions/v1/{endpoint}",
                concurrent_users=25,
                requests_per_user=50,
                test_duration=300,
                expected_response_time_ms=2000,
                payload_template=self._get_payload_template(endpoint),
                platform_weights=platform_weights
            ))
            
            # Heavy load scenario
            self.scenarios.append(LoadTestScenario(
                name=f"{endpoint}_heavy_load",
                endpoint=f"/functions/v1/{endpoint}",
                concurrent_users=100,
                requests_per_user=100,
                test_duration=600,
                expected_response_time_ms=3000,
                payload_template=self._get_payload_template(endpoint),
                platform_weights=platform_weights
            ))
            
            # Stress test scenario
            self.scenarios.append(LoadTestScenario(
                name=f"{endpoint}_stress_test",
                endpoint=f"/functions/v1/{endpoint}",
                concurrent_users=200,
                requests_per_user=200,
                test_duration=900,
                expected_response_time_ms=5000,
                expected_success_rate=0.85,  # Lower expectation under stress
                payload_template=self._get_payload_template(endpoint),
                platform_weights=platform_weights
            ))
        
        # Multi-endpoint scenario
        self.scenarios.append(LoadTestScenario(
            name="mixed_ai_workload",
            endpoint="mixed",  # Special marker for mixed workload
            concurrent_users=50,
            requests_per_user=100,
            test_duration=600,
            expected_response_time_ms=2500,
            platform_weights=platform_weights
        ))
        
        logger.info(f"Created {len(self.scenarios)} default test scenarios")
    
    def _get_payload_template(self, endpoint: str) -> Dict[str, Any]:
        """Generate appropriate payload template for each AI endpoint."""
        base_video_features = {
            "audio_features": [random.random() for _ in range(128)],
            "visual_features": [random.random() for _ in range(256)],
            "text_features": [random.random() for _ in range(128)],
            "emotion_features": [random.random() for _ in range(64)],
            "timing_features": [random.random() for _ in range(32)]
        }
        
        templates = {
            "predict-viral-score": {
                "video_id": "test_video_{random_id}",
                "platform": "{platform}",
                "content_features": base_video_features,
                "temporal_context": {
                    "target_audience": "general",
                    "content_category": "entertainment",
                    "cultural_context": "western",
                    "timing_context": "evening"
                },
                "trend_analysis": {
                    "include_seasonal_factors": True,
                    "trend_alignment_depth": "detailed"
                },
                "analysis_depth": "comprehensive",
                "enable_tracking": True
            },
            "recognize-patterns": {
                "video_id": "test_video_{random_id}",
                "platform": "{platform}",
                "content_features": base_video_features,
                "analysis_options": {
                    "include_audio_patterns": True,
                    "batch_processing": True,
                    "confidence_threshold": 0.7,
                    "pattern_categories": ["viral", "trending", "engaging"]
                },
                "timeline_mapping": True,
                "similarity_matching": True
            },
            "moderate-content": {
                "video_id": "test_video_{random_id}",
                "platform": "{platform}",
                "content_features": base_video_features,
                "moderation_options": {
                    "check_nsfw": True,
                    "check_violence": True,
                    "check_hate_speech": True,
                    "brand_safety": True,
                    "age_appropriateness": True
                },
                "confidence_threshold": 0.8,
                "platform_rules": True
            },
            "process-video": {
                "video_id": "test_video_{random_id}",
                "platform": "{platform}",
                "processing_options": {
                    "extract_clips": True,
                    "analyze_emotions": True,
                    "process_audio": True,
                    "generate_insights": True
                },
                "content_features": base_video_features,
                "priority": "normal"
            },
            "ml-inference": {
                "model_name": "viral_intelligence_engine",
                "model_version": "latest",
                "input_data": base_video_features,
                "inference_options": {
                    "batch_mode": False,
                    "confidence_threshold": 0.7,
                    "return_explanations": True
                }
            },
            "batch-process": {
                "batch_id": "batch_{random_id}",
                "video_ids": ["video_{i}" for i in range(5)],
                "processing_type": "comprehensive_analysis",
                "priority": "normal",
                "batch_options": {
                    "parallel_processing": True,
                    "progress_tracking": True,
                    "result_aggregation": True
                }
            },
            "adaptive-learning": {
                "video_id": "test_video_{random_id}",
                "learning_data": {
                    "user_interactions": [random.random() for _ in range(50)],
                    "engagement_metrics": [random.random() for _ in range(20)],
                    "feedback_scores": [random.random() for _ in range(10)]
                },
                "learning_options": {
                    "update_models": True,
                    "personalization": True,
                    "trend_adaptation": True
                }
            },
            "ai-analytics": {
                "video_id": "test_video_{random_id}",
                "analytics_type": "comprehensive",
                "metrics_requested": [
                    "engagement_prediction",
                    "audience_analysis", 
                    "competitive_analysis",
                    "trend_forecasting"
                ],
                "time_range": "7d"
            }
        }
        
        # Default template for endpoints not specifically defined
        default_template = {
            "video_id": "test_video_{random_id}",
            "platform": "{platform}",
            "content_features": base_video_features,
            "options": {"test_mode": True}
        }
        
        return templates.get(endpoint, default_template)
    
    def _generate_request_payload(self, template: Dict[str, Any], platform: str = None) -> Dict[str, Any]:
        """Generate a request payload from template with randomized values."""
        if not template:
            return {}
        
        # Convert template to JSON string and back to handle nested replacements
        template_str = json.dumps(template)
        
        # Replace placeholders
        random_id = random.randint(100000, 999999)
        template_str = template_str.replace("{random_id}", str(random_id))
        
        if platform:
            template_str = template_str.replace("{platform}", platform)
        else:
            # Choose random platform if not specified
            platforms = ["youtube", "tiktok", "instagram", "twitter"]
            platform = random.choice(platforms)
            template_str = template_str.replace("{platform}", platform)
        
        # Replace {i} placeholders with sequential numbers
        i = 0
        while "{i}" in template_str:
            template_str = template_str.replace("{i}", str(i), 1)
            i += 1
        
        try:
            return json.loads(template_str)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse template: {template_str}")
            return {}
    
    def _choose_platform_by_weight(self, weights: Dict[str, float]) -> str:
        """Choose a platform based on weighted distribution."""
        if not weights:
            return random.choice(["youtube", "tiktok", "instagram", "twitter"])
        
        platforms = list(weights.keys())
        probabilities = list(weights.values())
        return np.random.choice(platforms, p=probabilities)
    
    def _start_system_monitoring(self):
        """Start background system monitoring."""
        self.monitoring_active = True
        
        def monitor_system():
            while self.monitoring_active:
                try:
                    # Collect system metrics
                    cpu_percent = psutil.cpu_percent(interval=1)
                    memory = psutil.virtual_memory()
                    disk_io = psutil.disk_io_counters()
                    network_io = psutil.net_io_counters()
                    
                    # Count active network connections
                    connections = len(psutil.net_connections(kind='inet'))
                    
                    metrics = SystemMetrics(
                        timestamp=time.time(),
                        cpu_percent=cpu_percent,
                        memory_percent=memory.percent,
                        memory_available_mb=memory.available / (1024 * 1024),
                        disk_io_read_mb=(disk_io.read_bytes / (1024 * 1024)) if disk_io else 0.0,
                        disk_io_write_mb=(disk_io.write_bytes / (1024 * 1024)) if disk_io else 0.0,
                        network_bytes_sent=network_io.bytes_sent if network_io else 0,
                        network_bytes_recv=network_io.bytes_recv if network_io else 0,
                        active_connections=connections
                    )
                    
                    self.metrics_queue.put(metrics)
                    
                except Exception as e:
                    logger.error(f"System monitoring error: {e}")
                
                time.sleep(1)  # Collect metrics every second
        
        # Start monitoring in background thread
        monitor_thread = threading.Thread(target=monitor_system, daemon=True)
        monitor_thread.start()
    
    def _stop_system_monitoring(self):
        """Stop system monitoring and collect all metrics."""
        self.monitoring_active = False
        
        # Collect all queued metrics
        while not self.metrics_queue.empty():
            try:
                metrics = self.metrics_queue.get_nowait()
                self.system_metrics.append(metrics)
            except queue.Empty:
                break
    
    async def _make_request(self, session: aiohttp.ClientSession, scenario: LoadTestScenario, 
                           user_id: int, request_num: int) -> LoadTestResult:
        """Make a single HTTP request and return the result."""
        request_id = f"{scenario.name}_{user_id}_{request_num}_{int(time.time())}"
        
        # Handle mixed workload by choosing random endpoint
        if scenario.endpoint == "mixed":
            ai_endpoints = [
                "predict-viral-score", "recognize-patterns", "moderate-content",
                "process-video", "ml-inference", "ai-analytics"
            ]
            endpoint = f"/functions/v1/{random.choice(ai_endpoints)}"
            payload_template = self._get_payload_template(random.choice(ai_endpoints))
        else:
            endpoint = scenario.endpoint
            payload_template = scenario.payload_template
        
        # Choose platform based on weights
        platform = self._choose_platform_by_weight(scenario.platform_weights) if scenario.platform_weights else None
        
        # Generate request payload
        payload = self._generate_request_payload(payload_template, platform)
        
        # Prepare headers
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer test-token-{user_id}',
            'User-Agent': f'LoadTest-User-{user_id}',
            'X-Request-ID': request_id
        }
        if scenario.headers:
            headers.update(scenario.headers)
        
        start_time = time.time()
        error_message = None
        status_code = 0
        response_size = 0
        
        try:
            url = f"{self.base_url}{endpoint}"
            
            async with session.request(
                method=scenario.method,
                url=url,
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                status_code = response.status
                response_text = await response.text()
                response_size = len(response_text.encode('utf-8'))
                
                end_time = time.time()
                response_time_ms = int((end_time - start_time) * 1000)
                
                success = 200 <= status_code < 300
                if not success:
                    error_message = f"HTTP {status_code}: {response_text[:200]}"
                
        except asyncio.TimeoutError:
            end_time = time.time()
            response_time_ms = int((end_time - start_time) * 1000)
            success = False
            error_message = "Request timeout"
            status_code = 408
            
        except Exception as e:
            end_time = time.time()
            response_time_ms = int((end_time - start_time) * 1000)
            success = False
            error_message = str(e)
            status_code = 500
        
        # Get current system metrics (approximate)
        try:
            cpu_usage = psutil.cpu_percent()
            memory_usage = psutil.virtual_memory().used / (1024 * 1024)  # MB
        except:
            cpu_usage = 0.0
            memory_usage = 0.0
        
        return LoadTestResult(
            scenario_name=scenario.name,
            user_id=user_id,
            request_id=request_id,
            endpoint=endpoint,
            start_time=start_time,
            end_time=end_time,
            response_time_ms=response_time_ms,
            status_code=status_code,
            success=success,
            error_message=error_message,
            response_size_bytes=response_size,
            cpu_usage_percent=cpu_usage,
            memory_usage_mb=memory_usage
        )
    
    async def _simulate_user(self, session: aiohttp.ClientSession, scenario: LoadTestScenario, 
                           user_id: int) -> List[LoadTestResult]:
        """Simulate a single user's behavior for the duration of the test."""
        user_results = []
        start_time = time.time()
        
        # Stagger user start times for ramp-up
        ramp_delay = (user_id / scenario.concurrent_users) * scenario.ramp_up_time
        await asyncio.sleep(ramp_delay)
        
        request_num = 0
        while (time.time() - start_time) < scenario.test_duration and request_num < scenario.requests_per_user:
            try:
                # Make request
                result = await self._make_request(session, scenario, user_id, request_num)
                user_results.append(result)
                
                # Think time between requests
                think_time = random.uniform(scenario.think_time_min, scenario.think_time_max)
                await asyncio.sleep(think_time)
                
                request_num += 1
                
            except Exception as e:
                logger.error(f"User {user_id} request {request_num} failed: {e}")
                request_num += 1
        
        logger.info(f"User {user_id} completed {len(user_results)} requests")
        return user_results
    
    async def run_scenario(self, scenario: LoadTestScenario) -> List[LoadTestResult]:
        """Run a single load testing scenario."""
        logger.info(f"Starting load test scenario: {scenario.name}")
        logger.info(f"Configuration: {scenario.concurrent_users} users, {scenario.requests_per_user} requests each, {scenario.test_duration}s duration")
        
        # Start system monitoring
        self._start_system_monitoring()
        
        # Create HTTP session with connection pooling
        connector = aiohttp.TCPConnector(
            limit=scenario.concurrent_users * 2,
            limit_per_host=scenario.concurrent_users * 2
        )
        
        scenario_results = []
        
        async with aiohttp.ClientSession(connector=connector) as session:
            # Create tasks for all users
            user_tasks = [
                self._simulate_user(session, scenario, user_id)
                for user_id in range(scenario.concurrent_users)
            ]
            
            # Run all users concurrently
            user_results_lists = await asyncio.gather(*user_tasks, return_exceptions=True)
            
            # Collect all results
            for user_results in user_results_lists:
                if isinstance(user_results, Exception):
                    logger.error(f"User simulation failed: {user_results}")
                else:
                    scenario_results.extend(user_results)
        
        # Stop system monitoring
        self._stop_system_monitoring()
        
        # Store results in database
        self._store_results(scenario_results)
        
        logger.info(f"Completed scenario {scenario.name}: {len(scenario_results)} total requests")
        return scenario_results
    
    def _store_results(self, results: List[LoadTestResult]):
        """Store test results in database."""
        if not results:
            return
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Store load test results
        for result in results:
            cursor.execute('''
                INSERT INTO load_test_results (
                    scenario_name, user_id, request_id, endpoint, start_time, end_time,
                    response_time_ms, status_code, success, error_message, response_size_bytes,
                    cpu_usage_percent, memory_usage_mb, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                result.scenario_name, result.user_id, result.request_id, result.endpoint,
                result.start_time, result.end_time, result.response_time_ms, result.status_code,
                result.success, result.error_message, result.response_size_bytes,
                result.cpu_usage_percent, result.memory_usage_mb, result.timestamp
            ))
        
        # Store system metrics
        for metrics in self.system_metrics:
            cursor.execute('''
                INSERT INTO system_metrics (
                    timestamp, cpu_percent, memory_percent, memory_available_mb,
                    disk_io_read_mb, disk_io_write_mb, network_bytes_sent, network_bytes_recv,
                    active_connections
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                metrics.timestamp, metrics.cpu_percent, metrics.memory_percent,
                metrics.memory_available_mb, metrics.disk_io_read_mb, metrics.disk_io_write_mb,
                metrics.network_bytes_sent, metrics.network_bytes_recv, metrics.active_connections
            ))
        
        conn.commit()
        conn.close()
        
        self.results.extend(results)
        logger.info(f"Stored {len(results)} test results and {len(self.system_metrics)} system metrics")
    
    def analyze_results(self, scenario_name: str = None) -> Dict[str, Any]:
        """Analyze load test results and identify performance bottlenecks."""
        # Filter results by scenario if specified
        if scenario_name:
            results = [r for r in self.results if r.scenario_name == scenario_name]
        else:
            results = self.results
        
        if not results:
            return {"error": "No results to analyze"}
        
        # Basic statistics
        response_times = [r.response_time_ms for r in results]
        success_count = sum(1 for r in results if r.success)
        total_requests = len(results)
        success_rate = success_count / total_requests if total_requests > 0 else 0
        
        # Performance metrics
        avg_response_time = statistics.mean(response_times)
        median_response_time = statistics.median(response_times)
        p95_response_time = np.percentile(response_times, 95)
        p99_response_time = np.percentile(response_times, 99)
        max_response_time = max(response_times)
        min_response_time = min(response_times)
        
        # Throughput calculation
        if results:
            test_duration = max(r.end_time for r in results) - min(r.start_time for r in results)
            throughput_rps = total_requests / test_duration if test_duration > 0 else 0
        else:
            throughput_rps = 0
        
        # Error analysis
        errors_by_type = defaultdict(int)
        for result in results:
            if not result.success:
                error_key = f"{result.status_code}: {result.error_message[:50] if result.error_message else 'Unknown'}"
                errors_by_type[error_key] += 1
        
        # System resource analysis
        if self.system_metrics:
            cpu_usage = [m.cpu_percent for m in self.system_metrics]
            memory_usage = [m.memory_percent for m in self.system_metrics]
            
            resource_analysis = {
                "avg_cpu_percent": statistics.mean(cpu_usage),
                "max_cpu_percent": max(cpu_usage),
                "avg_memory_percent": statistics.mean(memory_usage),
                "max_memory_percent": max(memory_usage),
                "peak_connections": max(m.active_connections for m in self.system_metrics)
            }
        else:
            resource_analysis = {}
        
        # Performance bottleneck identification
        bottlenecks = []
        
        if avg_response_time > 2000:
            bottlenecks.append("High average response time indicates processing bottleneck")
        
        if p95_response_time > 5000:
            bottlenecks.append("95th percentile response time too high - potential capacity issue")
        
        if success_rate < 0.95:
            bottlenecks.append(f"Low success rate ({success_rate:.2%}) indicates reliability issues")
        
        if resource_analysis.get("max_cpu_percent", 0) > 80:
            bottlenecks.append("High CPU usage indicates compute bottleneck")
        
        if resource_analysis.get("max_memory_percent", 0) > 85:
            bottlenecks.append("High memory usage indicates memory bottleneck")
        
        if throughput_rps < 10:
            bottlenecks.append("Low throughput indicates system capacity limitations")
        
        # Response time distribution
        response_time_distribution = {
            "0-500ms": sum(1 for rt in response_times if rt <= 500),
            "500-1000ms": sum(1 for rt in response_times if 500 < rt <= 1000),
            "1000-2000ms": sum(1 for rt in response_times if 1000 < rt <= 2000),
            "2000-5000ms": sum(1 for rt in response_times if 2000 < rt <= 5000),
            "5000ms+": sum(1 for rt in response_times if rt > 5000)
        }
        
        analysis = {
            "scenario_name": scenario_name or "All scenarios",
            "test_summary": {
                "total_requests": total_requests,
                "successful_requests": success_count,
                "failed_requests": total_requests - success_count,
                "success_rate": success_rate,
                "test_duration_seconds": test_duration if results else 0,
                "throughput_rps": throughput_rps
            },
            "response_time_metrics": {
                "average_ms": round(avg_response_time, 2),
                "median_ms": round(median_response_time, 2),
                "p95_ms": round(p95_response_time, 2),
                "p99_ms": round(p99_response_time, 2),
                "min_ms": min_response_time,
                "max_ms": max_response_time
            },
            "response_time_distribution": response_time_distribution,
            "resource_utilization": resource_analysis,
            "error_breakdown": dict(errors_by_type),
            "performance_bottlenecks": bottlenecks,
            "recommendations": self._generate_recommendations(bottlenecks, resource_analysis, success_rate, avg_response_time)
        }
        
        return analysis
    
    def _generate_recommendations(self, bottlenecks: List[str], resource_analysis: Dict, 
                                success_rate: float, avg_response_time: float) -> List[str]:
        """Generate performance optimization recommendations."""
        recommendations = []
        
        if avg_response_time > 3000:
            recommendations.append("Consider optimizing AI model inference time or implementing result caching")
        
        if success_rate < 0.9:
            recommendations.append("Investigate error patterns and implement better error handling/retry logic")
        
        if resource_analysis.get("max_cpu_percent", 0) > 80:
            recommendations.append("Scale horizontally or upgrade CPU capacity for AI processing")
        
        if resource_analysis.get("max_memory_percent", 0) > 85:
            recommendations.append("Optimize AI model memory usage or increase available memory")
        
        if "High average response time" in bottlenecks:
            recommendations.append("Implement async processing for heavy AI operations")
        
        if "Low throughput" in bottlenecks:
            recommendations.append("Consider implementing connection pooling and request queuing")
        
        # AI-specific recommendations
        recommendations.extend([
            "Implement AI model result caching for frequently requested predictions",
            "Consider using GPU acceleration for computationally intensive AI operations",
            "Implement intelligent request routing to distribute AI workload efficiently",
            "Use batch processing for multiple AI requests to improve throughput"
        ])
        
        return recommendations
    
    def generate_report(self, output_file: str = None) -> Dict[str, Any]:
        """Generate comprehensive load testing report."""
        # Analyze results for each scenario
        scenario_analyses = {}
        scenario_names = list(set(r.scenario_name for r in self.results))
        
        for scenario_name in scenario_names:
            scenario_analyses[scenario_name] = self.analyze_results(scenario_name)
        
        # Overall analysis
        overall_analysis = self.analyze_results()
        
        # Generate report
        report = {
            "test_execution": {
                "timestamp": datetime.now().isoformat(),
                "total_scenarios": len(scenario_names),
                "total_requests": len(self.results),
                "test_configuration": {
                    "base_url": self.base_url,
                    "database_path": self.db_path
                }
            },
            "overall_performance": overall_analysis,
            "scenario_breakdown": scenario_analyses,
            "system_metrics_summary": self._summarize_system_metrics(),
            "pass_fail_criteria": self._evaluate_pass_fail_criteria()
        }
        
        # Save report to file if specified
        if output_file:
            with open(output_file, 'w') as f:
                json.dump(report, f, indent=2)
            logger.info(f"Load test report saved to {output_file}")
        
        return report
    
    def _summarize_system_metrics(self) -> Dict[str, Any]:
        """Summarize system metrics collected during testing."""
        if not self.system_metrics:
            return {"message": "No system metrics collected"}
        
        cpu_values = [m.cpu_percent for m in self.system_metrics]
        memory_values = [m.memory_percent for m in self.system_metrics]
        
        return {
            "cpu_utilization": {
                "average_percent": round(statistics.mean(cpu_values), 2),
                "peak_percent": round(max(cpu_values), 2),
                "minimum_percent": round(min(cpu_values), 2)
            },
            "memory_utilization": {
                "average_percent": round(statistics.mean(memory_values), 2),
                "peak_percent": round(max(memory_values), 2),
                "minimum_percent": round(min(memory_values), 2)
            },
            "network_activity": {
                "peak_connections": max(m.active_connections for m in self.system_metrics),
                "total_bytes_sent": sum(m.network_bytes_sent for m in self.system_metrics),
                "total_bytes_received": sum(m.network_bytes_recv for m in self.system_metrics)
            }
        }
    
    def _evaluate_pass_fail_criteria(self) -> Dict[str, Any]:
        """Evaluate pass/fail criteria for the load test."""
        overall_analysis = self.analyze_results()
        
        criteria_results = {}
        
        # Response time criteria
        avg_response_time = overall_analysis["response_time_metrics"]["average_ms"]
        criteria_results["average_response_time"] = {
            "threshold_ms": 2000,
            "actual_ms": avg_response_time,
            "passed": avg_response_time <= 2000
        }
        
        # Success rate criteria
        success_rate = overall_analysis["test_summary"]["success_rate"]
        criteria_results["success_rate"] = {
            "threshold": 0.95,
            "actual": success_rate,
            "passed": success_rate >= 0.95
        }
        
        # Throughput criteria
        throughput = overall_analysis["test_summary"]["throughput_rps"]
        criteria_results["throughput"] = {
            "threshold_rps": 10,
            "actual_rps": throughput,
            "passed": throughput >= 10
        }
        
        # P95 response time criteria
        p95_response_time = overall_analysis["response_time_metrics"]["p95_ms"]
        criteria_results["p95_response_time"] = {
            "threshold_ms": 5000,
            "actual_ms": p95_response_time,
            "passed": p95_response_time <= 5000
        }
        
        # Overall pass/fail
        all_passed = all(result["passed"] for result in criteria_results.values())
        
        return {
            "overall_result": "PASSED" if all_passed else "FAILED",
            "individual_criteria": criteria_results,
            "performance_bottlenecks_found": len(overall_analysis["performance_bottlenecks"]) > 0,
            "recommendations_count": len(overall_analysis["recommendations"])
        }
    
    async def run_all_scenarios(self) -> Dict[str, Any]:
        """Run all configured load testing scenarios."""
        logger.info(f"Starting load testing with {len(self.scenarios)} scenarios")
        
        session_id = f"load_test_{int(time.time())}"
        session_start = datetime.now()
        
        # Store test session info
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO test_sessions (session_id, start_time, config)
            VALUES (?, ?, ?)
        ''', (session_id, session_start, json.dumps([asdict(s) for s in self.scenarios])))
        conn.commit()
        conn.close()
        
        try:
            # Run each scenario
            for i, scenario in enumerate(self.scenarios, 1):
                logger.info(f"Running scenario {i}/{len(self.scenarios)}: {scenario.name}")
                
                scenario_results = await self.run_scenario(scenario)
                
                # Brief pause between scenarios
                if i < len(self.scenarios):
                    logger.info("Pausing 30 seconds between scenarios...")
                    await asyncio.sleep(30)
            
            # Generate final report
            report = self.generate_report(f"load_test_report_{session_id}.json")
            
            # Update test session with results
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            overall_analysis = self.analyze_results()
            cursor.execute('''
                UPDATE test_sessions SET 
                    end_time = ?,
                    total_requests = ?,
                    successful_requests = ?,
                    failed_requests = ?,
                    avg_response_time_ms = ?,
                    throughput_rps = ?,
                    status = ?
                WHERE session_id = ?
            ''', (
                datetime.now(),
                overall_analysis["test_summary"]["total_requests"],
                overall_analysis["test_summary"]["successful_requests"],
                overall_analysis["test_summary"]["failed_requests"],
                overall_analysis["response_time_metrics"]["average_ms"],
                overall_analysis["test_summary"]["throughput_rps"],
                "completed",
                session_id
            ))
            conn.commit()
            conn.close()
            
            logger.info(f"Load testing completed. Report saved to load_test_report_{session_id}.json")
            return report
            
        except Exception as e:
            # Update session as failed
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE test_sessions SET end_time = ?, status = ?
                WHERE session_id = ?
            ''', (datetime.now(), "failed", session_id))
            conn.commit()
            conn.close()
            
            logger.error(f"Load testing failed: {e}")
            raise

def main():
    """Main function for running load tests from command line."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Auriel AI Load Testing Framework")
    parser.add_argument("--base-url", default="http://localhost:54321", 
                       help="Base URL for Supabase Edge Functions")
    parser.add_argument("--config", help="Path to configuration YAML file")
    parser.add_argument("--scenario", help="Run specific scenario by name")
    parser.add_argument("--output", help="Output file for test report")
    
    args = parser.parse_args()
    
    # Initialize framework
    framework = AILoadTestingFramework(base_url=args.base_url, config_path=args.config)
    
    async def run_tests():
        if args.scenario:
            # Run specific scenario
            scenario = next((s for s in framework.scenarios if s.name == args.scenario), None)
            if not scenario:
                logger.error(f"Scenario '{args.scenario}' not found")
                return
            
            results = await framework.run_scenario(scenario)
            analysis = framework.analyze_results(args.scenario)
            
            if args.output:
                with open(args.output, 'w') as f:
                    json.dump(analysis, f, indent=2)
            else:
                print(json.dumps(analysis, indent=2))
        else:
            # Run all scenarios
            report = await framework.run_all_scenarios()
            
            if args.output:
                with open(args.output, 'w') as f:
                    json.dump(report, f, indent=2)
            else:
                print(json.dumps(report, indent=2))
    
    # Run the load tests
    asyncio.run(run_tests())

if __name__ == "__main__":
    main()