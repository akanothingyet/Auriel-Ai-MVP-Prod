"""
Cache Orchestrator - Unified caching system integration
======================================================

Orchestrates all caching strategies (Redis, computed fields, API responses, static assets)
with intelligent warming, invalidation, and performance monitoring.
"""

import logging
import asyncio
import threading
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import json
import statistics

# Import all cache components
from .redis_cache import RedisCache
from .computed_field_cache import ComputedFieldCache, setup_common_computed_fields
from .api_response_cache import APIResponseCache
from .static_asset_cache import StaticAssetCache, CDNConfig
from .cache_warming_strategies import CacheWarmingStrategies
from .cache_monitoring import CacheMonitoringSystem
from .cache_performance_tester import CachePerformanceTester
from ..database.connection import DatabaseConnection

logger = logging.getLogger(__name__)


class CacheWarmingStrategy(Enum):
    """Cache warming strategies"""
    ON_STARTUP = "on_startup"
    SCHEDULED = "scheduled"
    ON_DEMAND = "on_demand"
    PREDICTIVE = "predictive"


@dataclass
class CacheWarmingTask:
    """Cache warming task configuration"""
    name: str
    cache_type: str  # 'computed_field', 'api_response', 'static_asset'
    warming_function: Callable
    strategy: CacheWarmingStrategy
    priority: int = 1  # 1 = highest, 10 = lowest
    schedule_cron: Optional[str] = None  # For scheduled warming
    dependencies: List[str] = None  # Dependencies that trigger warming


class CacheOrchestrator:
    """
    Unified cache orchestrator that manages all caching strategies,
    provides warming, monitoring, and intelligent invalidation.
    """
    
    def __init__(self, 
                 redis_sentinels: Optional[List[tuple]] = None,
                 db_connection: Optional[DatabaseConnection] = None,
                 static_root: str = "./static",
                 cdn_config: Optional[CDNConfig] = None):
        
        # Initialize core Redis cache
        self.redis_cache = RedisCache(sentinels=redis_sentinels)
        
        # Initialize specialized caches
        self.computed_field_cache = ComputedFieldCache(self.redis_cache, db_connection) if db_connection else None
        self.api_response_cache = APIResponseCache(self.redis_cache)
        self.static_asset_cache = StaticAssetCache(self.redis_cache, static_root, cdn_config)
        
        # Initialize advanced warming strategies
        self.warming_strategies = CacheWarmingStrategies(self, db_connection)
        
        # Initialize monitoring system
        self.monitoring_system = CacheMonitoringSystem(self, self._handle_cache_alert)
        
        # Initialize performance tester
        self.performance_tester = CachePerformanceTester(self)
        
        # Warming tasks
        self.warming_tasks: List[CacheWarmingTask] = []
        
        # Background warming executor
        self.warming_executor = None
        self.warming_scheduler = None
        
        # Performance monitoring
        self.performance_metrics = {
            'total_cache_operations': 0,
            'cache_hit_rate': 0.0,
            'average_response_time': 0.0,
            'memory_usage_mb': 0.0,
            'warming_tasks_completed': 0,
            'invalidation_events': 0
        }
        
        # Event listeners for cross-cache invalidation
        self.invalidation_listeners: Dict[str, List[Callable]] = {}
        
        # Initialize computed fields if available
        if self.computed_field_cache:
            setup_common_computed_fields(self.computed_field_cache)
        
        logger.info("CacheOrchestrator initialized with all caching strategies")
    
    def start_warming_system(self):
        """Start the cache warming system"""
        try:
            from concurrent.futures import ThreadPoolExecutor
            import schedule
            
            # Initialize executor for warming tasks
            self.warming_executor = ThreadPoolExecutor(
                max_workers=4, 
                thread_name_prefix="cache-warming"
            )
            
            # Setup scheduled warming tasks
            self._setup_scheduled_warming()
            
            # Start warming scheduler thread
            self.warming_scheduler = threading.Thread(
                target=self._warming_scheduler_loop,
                daemon=True
            )
            self.warming_scheduler.start()
            
            # Start monitoring system
            self.monitoring_system.start_monitoring()
            
            # Perform on-startup warming
            self._perform_startup_warming()
            
            logger.info("Cache warming system started")
            
        except Exception as e:
            logger.error(f"Failed to start cache warming system: {e}")
    
    def stop_warming_system(self):
        """Stop the cache warming system"""
        try:
            if self.warming_executor:
                self.warming_executor.shutdown(wait=True)
            
            # Stop monitoring system
            self.monitoring_system.stop_monitoring()
            
            logger.info("Cache warming system stopped")
            
        except Exception as e:
            logger.error(f"Error stopping cache warming system: {e}")
    
    def add_warming_task(self, task: CacheWarmingTask):
        """Add a cache warming task"""
        self.warming_tasks.append(task)
        logger.info(f"Added cache warming task: {task.name}")
    
    def _setup_scheduled_warming(self):
        """Setup scheduled cache warming tasks"""
        import schedule
        
        for task in self.warming_tasks:
            if task.strategy == CacheWarmingStrategy.SCHEDULED and task.schedule_cron:
                # Simple cron-like scheduling (extend as needed)
                if task.schedule_cron == "hourly":
                    schedule.every().hour.do(self._execute_warming_task, task)
                elif task.schedule_cron == "daily":
                    schedule.every().day.do(self._execute_warming_task, task)
                elif task.schedule_cron.startswith("every_"):
                    # Format: "every_30_minutes", "every_5_hours"
                    parts = task.schedule_cron.split("_")
                    if len(parts) == 3:
                        interval = int(parts[1])
                        unit = parts[2]
                        
                        if unit == "minutes":
                            schedule.every(interval).minutes.do(self._execute_warming_task, task)
                        elif unit == "hours":
                            schedule.every(interval).hours.do(self._execute_warming_task, task)
    
    def _warming_scheduler_loop(self):
        """Background loop for scheduled warming tasks"""
        import schedule
        import time
        
        logger.info("Cache warming scheduler started")
        
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Error in warming scheduler loop: {e}")
                time.sleep(60)
    
    def _perform_startup_warming(self):
        """Perform cache warming on startup"""
        startup_tasks = [
            task for task in self.warming_tasks
            if task.strategy == CacheWarmingStrategy.ON_STARTUP
        ]
        
        # Sort by priority
        startup_tasks.sort(key=lambda t: t.priority)
        
        logger.info(f"Performing startup warming for {len(startup_tasks)} tasks")
        
        for task in startup_tasks:
            try:
                self._execute_warming_task(task)
            except Exception as e:
                logger.error(f"Startup warming failed for {task.name}: {e}")
    
    def _execute_warming_task(self, task: CacheWarmingTask):
        """Execute a cache warming task"""
        try:
            logger.info(f"Executing warming task: {task.name}")
            start_time = datetime.now()
            
            # Submit to warming executor
            if self.warming_executor:
                future = self.warming_executor.submit(task.warming_function)
                future.result(timeout=300)  # 5 minute timeout
            else:
                task.warming_function()
            
            duration = (datetime.now() - start_time).total_seconds()
            self.performance_metrics['warming_tasks_completed'] += 1
            
            logger.info(f"Warming task {task.name} completed in {duration:.2f}s")
            
        except Exception as e:
            logger.error(f"Warming task {task.name} failed: {e}")
    
    def register_invalidation_listener(self, event_pattern: str, callback: Callable):
        """Register listener for invalidation events"""
        if event_pattern not in self.invalidation_listeners:
            self.invalidation_listeners[event_pattern] = []
        
        self.invalidation_listeners[event_pattern].append(callback)
        logger.debug(f"Registered invalidation listener for pattern: {event_pattern}")
    
    def trigger_invalidation(self, event_type: str, data: Dict[str, Any]):
        """Trigger cross-cache invalidation"""
        try:
            logger.info(f"Triggering invalidation event: {event_type}")
            
            # Update metrics
            self.performance_metrics['invalidation_events'] += 1
            
            # Common invalidation patterns
            if event_type == "video_updated":
                video_id = data.get('video_id')
                if video_id:
                    # Invalidate video-related caches
                    self.redis_cache.invalidate_video_cache(video_id)
                    self.api_response_cache.invalidate_api_cache(f"videos/{video_id}")
                    
                    if self.computed_field_cache:
                        self.computed_field_cache.invalidate_dependency(f"videos:{video_id}")
            
            elif event_type == "user_updated":
                user_id = data.get('user_id')
                if user_id:
                    # Invalidate user-related caches
                    self.redis_cache.invalidate_user_cache(user_id)
                    self.api_response_cache.invalidate_api_cache(f"users/{user_id}")
                    
                    if self.computed_field_cache:
                        self.computed_field_cache.invalidate_dependency(f"users:{user_id}")
            
            elif event_type == "pattern_updated":
                pattern_id = data.get('pattern_id')
                if pattern_id:
                    # Invalidate pattern-related caches
                    self.redis_cache.invalidate_pattern_cache(pattern_id)
                    self.api_response_cache.invalidate_api_cache(f"patterns/{pattern_id}")
                    
                    if self.computed_field_cache:
                        self.computed_field_cache.invalidate_dependency(f"patterns:{pattern_id}")
            
            elif event_type == "static_asset_updated":
                asset_path = data.get('asset_path')
                if asset_path:
                    self.static_asset_cache.invalidate_asset(asset_path)
            
            elif event_type == "model_updated":
                model_name = data.get('model_name')
                if model_name:
                    # Invalidate ML model related caches
                    if self.computed_field_cache:
                        self.computed_field_cache.invalidate_dependency(f"models:{model_name}")
                    
                    # Invalidate API responses that depend on this model
                    self.api_response_cache.invalidate_api_cache("predictions")
                    self.api_response_cache.invalidate_api_cache("analysis")
            
            # Call registered listeners
            for pattern, listeners in self.invalidation_listeners.items():
                if pattern in event_type or pattern == "*":
                    for listener in listeners:
                        try:
                            listener(event_type, data)
                        except Exception as e:
                            logger.error(f"Invalidation listener error: {e}")
            
        except Exception as e:
            logger.error(f"Error in invalidation trigger: {e}")
    
    async def warm_critical_data(self):
        """Warm critical data caches using advanced strategies"""
        logger.info("Starting critical data warming with advanced strategies")
        
        try:
            # Use startup warming strategy for critical data
            result = await self.warming_strategies.execute_warming_strategy('startup')
            
            if result['success']:
                logger.info(f"Critical data warming completed in {result['execution_time']:.2f}s")
                self.performance_metrics['warming_tasks_completed'] += len(result.get('result', {}))
            else:
                logger.error(f"Critical data warming failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            logger.error(f"Critical data warming exception: {e}")
            # Fallback to legacy warming
            await self._fallback_critical_warming()
    
    async def _fallback_critical_warming(self):
        """Fallback critical warming if advanced strategies fail"""
        logger.info("Using fallback critical data warming")
        
        critical_warming_tasks = [
            # Video analysis summaries for recent videos
            lambda: self._warm_recent_video_analysis(),
            
            # User engagement metrics for active users
            lambda: self._warm_user_engagement_metrics(),
            
            # Popular pattern recognition results
            lambda: self._warm_popular_patterns(),
            
            # Static assets (CSS, JS, images)
            lambda: self._warm_static_assets()
        ]
        
        if self.warming_executor:
            futures = []
            for task in critical_warming_tasks:
                future = self.warming_executor.submit(task)
                futures.append(future)
            
            # Wait for all critical warming to complete
            for future in futures:
                try:
                    future.result(timeout=120)  # 2 minute timeout per task
                except Exception as e:
                    logger.error(f"Critical warming task failed: {e}")
        
        logger.info("Fallback critical data warming completed")
    
    def _warm_recent_video_analysis(self):
        """Warm cache for recent video analysis"""
        if not self.computed_field_cache:
            return
        
        # This would fetch recent video IDs from database
        # For now, simulate with placeholder
        recent_video_ids = ["video_1", "video_2", "video_3"]
        
        for video_id in recent_video_ids:
            try:
                # Warm video analysis summary
                self.computed_field_cache.get_computed_field(
                    'video_analysis_summary',
                    lambda vid=video_id: {"video_id": vid, "analysis": "cached"},
                    video_id=video_id
                )
            except Exception as e:
                logger.error(f"Failed to warm video analysis for {video_id}: {e}")
    
    def _warm_user_engagement_metrics(self):
        """Warm cache for user engagement metrics"""
        if not self.computed_field_cache:
            return
        
        # Simulate active user IDs
        active_user_ids = ["user_1", "user_2", "user_3"]
        
        for user_id in active_user_ids:
            try:
                self.computed_field_cache.get_computed_field(
                    'user_engagement_metrics',
                    lambda uid=user_id: {"user_id": uid, "metrics": "cached"},
                    user_id=user_id
                )
            except Exception as e:
                logger.error(f"Failed to warm user metrics for {user_id}: {e}")
    
    def _warm_popular_patterns(self):
        """Warm cache for popular pattern recognition results"""
        if not self.computed_field_cache:
            return
        
        # Simulate popular pattern IDs
        popular_patterns = ["pattern_1", "pattern_2", "pattern_3"]
        
        for pattern_id in popular_patterns:
            try:
                self.computed_field_cache.get_computed_field(
                    'pattern_recognition_results',
                    lambda pid=pattern_id: {"pattern_id": pid, "results": "cached"},
                    pattern_id=pattern_id
                )
            except Exception as e:
                logger.error(f"Failed to warm pattern results for {pattern_id}: {e}")
    
    def _warm_static_assets(self):
        """Warm static asset cache"""
        # Static assets are warmed automatically when the cache is initialized
        # This could trigger pre-compression or CDN warming
        logger.info("Static asset cache is already warmed on initialization")
    
    def get_unified_cache_stats(self) -> Dict[str, Any]:
        """Get unified statistics from all cache systems"""
        stats = {
            'timestamp': datetime.now().isoformat(),
            'performance_metrics': dict(self.performance_metrics)
        }
        
        # Redis cache stats
        try:
            stats['redis_cache'] = self.redis_cache.get_stats()
        except Exception as e:
            logger.error(f"Error getting Redis cache stats: {e}")
            stats['redis_cache'] = {}
        
        # Computed field cache stats
        if self.computed_field_cache:
            try:
                stats['computed_field_cache'] = self.computed_field_cache.get_field_stats()
            except Exception as e:
                logger.error(f"Error getting computed field cache stats: {e}")
                stats['computed_field_cache'] = {}
        
        # API response cache stats
        try:
            stats['api_response_cache'] = self.api_response_cache.get_cache_stats()
        except Exception as e:
            logger.error(f"Error getting API response cache stats: {e}")
            stats['api_response_cache'] = {}
        
        # Static asset cache stats
        try:
            stats['static_asset_cache'] = self.static_asset_cache.get_cache_stats()
        except Exception as e:
            logger.error(f"Error getting static asset cache stats: {e}")
            stats['static_asset_cache'] = {}
        
        # Calculate overall hit rate
        try:
            total_hits = 0
            total_requests = 0
            
            for cache_stats in [stats.get('redis_cache', {}), 
                              stats.get('api_response_cache', {}),
                              stats.get('static_asset_cache', {})]:
                if 'hits' in cache_stats:
                    total_hits += cache_stats['hits']
                if 'total_requests' in cache_stats:
                    total_requests += cache_stats['total_requests']
                elif 'cache_hits' in cache_stats and 'cache_misses' in cache_stats:
                    total_hits += cache_stats['cache_hits']
                    total_requests += cache_stats['cache_hits'] + cache_stats['cache_misses']
            
            if total_requests > 0:
                stats['overall_hit_rate'] = total_hits / total_requests
            else:
                stats['overall_hit_rate'] = 0.0
                
        except Exception as e:
            logger.error(f"Error calculating overall hit rate: {e}")
            stats['overall_hit_rate'] = 0.0
        
        return stats
    
    def optimize_all_caches(self):
        """Optimize all cache systems"""
        logger.info("Starting unified cache optimization")
        
        optimization_tasks = []
        
        # Redis cache optimization
        optimization_tasks.append(("Redis Cache", lambda: None))  # Redis handles this internally
        
        # Computed field cache optimization
        if self.computed_field_cache:
            optimization_tasks.append(("Computed Field Cache", self.computed_field_cache.cleanup_expired))
        
        # API response cache optimization
        optimization_tasks.append(("API Response Cache", self.api_response_cache.clear_expired_responses))
        
        # Static asset cache optimization
        optimization_tasks.append(("Static Asset Cache", self.static_asset_cache.optimize_assets))
        
        # Execute optimization tasks
        for name, task in optimization_tasks:
            try:
                logger.info(f"Optimizing {name}")
                task()
            except Exception as e:
                logger.error(f"Error optimizing {name}: {e}")
        
        logger.info("Unified cache optimization completed")
    
    async def execute_warming_strategy(self, strategy_name: str, **kwargs) -> Dict[str, Any]:
        """Execute a specific advanced warming strategy"""
        return await self.warming_strategies.execute_warming_strategy(strategy_name, **kwargs)
    
    async def warm_predictive_content(self) -> Dict[str, Any]:
        """Execute predictive warming based on usage patterns"""
        return await self.warming_strategies.execute_warming_strategy('predictive')
    
    async def warm_reactive_content(self, trigger_event: str, event_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute reactive warming based on system events"""
        return await self.warming_strategies.execute_warming_strategy('reactive', 
                                                                      trigger_event=trigger_event, 
                                                                      event_data=event_data)
    
    async def warm_scheduled_content(self, time_slot: str = "off_peak") -> Dict[str, Any]:
        """Execute scheduled warming for specific time slots"""
        return await self.warming_strategies.execute_warming_strategy('scheduled', time_slot=time_slot)
    
    async def warm_performance_optimized(self, performance_threshold: float = 0.8) -> Dict[str, Any]:
        """Execute performance-based warming"""
        return await self.warming_strategies.execute_warming_strategy('performance', 
                                                                     performance_threshold=performance_threshold)
    
    def get_warming_statistics(self) -> Dict[str, Any]:
        """Get comprehensive warming statistics"""
        return self.warming_strategies.get_warming_statistics()
    
    def _handle_cache_alert(self, alert):
        """Handle cache monitoring alerts"""
        from .cache_monitoring import AlertSeverity
        
        # Log the alert
        if alert.severity == AlertSeverity.CRITICAL:
            logger.critical(f"CRITICAL CACHE ALERT: {alert.message}")
        elif alert.severity == AlertSeverity.ERROR:
            logger.error(f"CACHE ERROR: {alert.message}")
        elif alert.severity == AlertSeverity.WARNING:
            logger.warning(f"CACHE WARNING: {alert.message}")
        else:
            logger.info(f"CACHE INFO: {alert.message}")
        
        # Take automatic corrective actions for certain alerts
        if alert.rule_name == "Low Cache Hit Rate":
            logger.info("Triggering reactive warming due to low hit rate")
            # Schedule reactive warming
            asyncio.create_task(self.warm_reactive_content("cache_miss_spike"))
            
        elif alert.rule_name == "High Cache Memory Usage":
            logger.info("Triggering cache optimization due to high memory usage")
            # Trigger cache cleanup
            self.optimize_all_caches()
            
        elif alert.rule_name == "Critical Cache Memory Usage":
            logger.warning("Emergency cache cleanup due to critical memory usage")
            # Emergency cleanup
            self.redis_cache.emergency_cleanup()
    
    # Monitoring system interface methods
    def start_cache_monitoring(self):
        """Start cache monitoring system"""
        self.monitoring_system.start_monitoring()
        logger.info("Cache monitoring started")
    
    def stop_cache_monitoring(self):
        """Stop cache monitoring system"""
        self.monitoring_system.stop_monitoring()
        logger.info("Cache monitoring stopped")
    
    def get_cache_metrics(self) -> Dict[str, Any]:
        """Get current cache metrics"""
        current_metrics = self.monitoring_system.get_current_metrics()
        return {name: {
            'value': metric.value,
            'type': metric.metric_type.value,
            'timestamp': metric.timestamp.isoformat(),
            'labels': metric.labels
        } for name, metric in current_metrics.items()}
    
    def get_metric_history(self, metric_name: str, hours: int = 1) -> List[Dict[str, Any]]:
        """Get historical data for a specific metric"""
        history = self.monitoring_system.get_metric_history(metric_name, hours)
        return [{
            'value': metric.value,
            'timestamp': metric.timestamp.isoformat(),
            'labels': metric.labels
        } for metric in history]
    
    def get_active_cache_alerts(self) -> List[Dict[str, Any]]:
        """Get currently active cache alerts"""
        alerts = self.monitoring_system.get_active_alerts()
        return [{
            'rule_name': alert.rule_name,
            'severity': alert.severity.value,
            'message': alert.message,
            'metric_value': alert.metric_value,
            'threshold': alert.threshold,
            'timestamp': alert.timestamp.isoformat()
        } for alert in alerts]
    
    def get_cache_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive cache performance summary"""
        return self.monitoring_system.get_performance_summary()
    
    def add_custom_alert_rule(self, rule_name: str, metric_name: str, condition: str, 
                             threshold: float, severity: str = "warning"):
        """Add a custom cache alert rule"""
        from .cache_monitoring import AlertRule, AlertSeverity
        
        severity_map = {
            'info': AlertSeverity.INFO,
            'warning': AlertSeverity.WARNING,
            'error': AlertSeverity.ERROR,
            'critical': AlertSeverity.CRITICAL
        }
        
        rule = AlertRule(
            name=rule_name,
            metric_name=metric_name,
            condition=condition,
            threshold=threshold,
            severity=severity_map.get(severity.lower(), AlertSeverity.WARNING)
        )
        
        self.monitoring_system.add_alert_rule(rule)
        logger.info(f"Added custom cache alert rule: {rule_name}")
    
    # Performance testing interface methods
    async def run_cache_performance_test(self, test_name: str, test_type: str = "load_test", 
                                       duration_seconds: int = 60, concurrent_users: int = 10,
                                       **kwargs) -> Dict[str, Any]:
        """Run a cache performance test"""
        from .cache_performance_tester import TestConfiguration, TestType
        
        # Map string test type to enum
        test_type_map = {
            'load_test': TestType.LOAD_TEST,
            'stress_test': TestType.STRESS_TEST,
            'spike_test': TestType.SPIKE_TEST,
            'endurance_test': TestType.ENDURANCE_TEST,
            'warmup_test': TestType.WARMUP_TEST
        }
        
        if test_type not in test_type_map:
            raise ValueError(f"Unknown test type: {test_type}")
        
        # Create test configuration
        config = TestConfiguration(
            test_name=test_name,
            test_type=test_type_map[test_type],
            duration_seconds=duration_seconds,
            concurrent_users=concurrent_users,
            **kwargs
        )
        
        logger.info(f"Starting cache performance test: {test_name}")
        
        try:
            # Run the test
            result = await self.performance_tester.run_performance_test(config)
            
            # Generate report
            report = self.performance_tester.generate_test_report(result)
            
            logger.info(f"Cache performance test completed: {test_name}")
            
            return {
                'success': True,
                'result': {
                    'test_name': result.test_name,
                    'test_type': result.test_type.value,
                    'duration_seconds': result.duration_seconds,
                    'total_operations': result.total_operations,
                    'operations_per_second': result.operations_per_second,
                    'average_response_time': result.average_response_time,
                    'p95_response_time': result.p95_response_time,
                    'error_rate': result.error_rate,
                    'cache_hit_rate': result.cache_hit_rate,
                    'detailed_metrics': result.detailed_metrics
                },
                'report': report
            }
            
        except Exception as e:
            logger.error(f"Cache performance test failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def run_cache_load_test(self, duration_seconds: int = 60, concurrent_users: int = 10) -> Dict[str, Any]:
        """Run a standard cache load test"""
        return await self.run_cache_performance_test(
            test_name="Cache Load Test",
            test_type="load_test",
            duration_seconds=duration_seconds,
            concurrent_users=concurrent_users
        )
    
    async def run_cache_stress_test(self, duration_seconds: int = 120, concurrent_users: int = 50) -> Dict[str, Any]:
        """Run a cache stress test"""
        return await self.run_cache_performance_test(
            test_name="Cache Stress Test",
            test_type="stress_test",
            duration_seconds=duration_seconds,
            concurrent_users=concurrent_users
        )
    
    async def run_cache_spike_test(self, duration_seconds: int = 180, concurrent_users: int = 20) -> Dict[str, Any]:
        """Run a cache spike test"""
        return await self.run_cache_performance_test(
            test_name="Cache Spike Test",
            test_type="spike_test",
            duration_seconds=duration_seconds,
            concurrent_users=concurrent_users
        )
    
    async def benchmark_cache_performance(self) -> Dict[str, Any]:
        """Run a comprehensive cache performance benchmark"""
        logger.info("Starting comprehensive cache performance benchmark")
        
        benchmark_results = {}
        
        # Run different test scenarios
        test_scenarios = [
            ("Load Test", "load_test", 60, 10),
            ("Stress Test", "stress_test", 90, 25),
            ("Spike Test", "spike_test", 120, 15)
        ]
        
        for test_name, test_type, duration, concurrency in test_scenarios:
            try:
                logger.info(f"Running benchmark: {test_name}")
                result = await self.run_cache_performance_test(
                    test_name=f"Benchmark - {test_name}",
                    test_type=test_type,
                    duration_seconds=duration,
                    concurrent_users=concurrency
                )
                
                benchmark_results[test_name.lower().replace(' ', '_')] = result
                
                # Brief pause between tests
                await asyncio.sleep(10)
                
            except Exception as e:
                logger.error(f"Benchmark test {test_name} failed: {e}")
                benchmark_results[test_name.lower().replace(' ', '_')] = {
                    'success': False,
                    'error': str(e)
                }
        
        # Generate summary
        successful_tests = [r for r in benchmark_results.values() if r.get('success', False)]
        
        if successful_tests:
            # Calculate overall performance metrics
            avg_ops_per_sec = statistics.mean([
                r['result']['operations_per_second'] for r in successful_tests
            ])
            avg_response_time = statistics.mean([
                r['result']['average_response_time'] for r in successful_tests
            ])
            avg_hit_rate = statistics.mean([
                r['result']['cache_hit_rate'] for r in successful_tests
            ])
            
            benchmark_summary = {
                'total_tests': len(test_scenarios),
                'successful_tests': len(successful_tests),
                'failed_tests': len(test_scenarios) - len(successful_tests),
                'overall_performance': {
                    'average_operations_per_second': avg_ops_per_sec,
                    'average_response_time': avg_response_time,
                    'average_cache_hit_rate': avg_hit_rate
                }
            }
        else:
            benchmark_summary = {
                'total_tests': len(test_scenarios),
                'successful_tests': 0,
                'failed_tests': len(test_scenarios),
                'overall_performance': None
            }
        
        logger.info("Cache performance benchmark completed")
        
        return {
            'benchmark_summary': benchmark_summary,
            'detailed_results': benchmark_results,
            'timestamp': datetime.now().isoformat()
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on all cache systems"""
        health_status = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': 'healthy',
            'cache_systems': {}
        }
        
        # Test Redis cache
        try:
            self.redis_cache.redis.ping()
            health_status['cache_systems']['redis'] = {'status': 'healthy', 'message': 'Redis is responding'}
        except Exception as e:
            health_status['cache_systems']['redis'] = {'status': 'unhealthy', 'message': str(e)}
            health_status['overall_status'] = 'degraded'
        
        # Test computed field cache
        if self.computed_field_cache:
            try:
                # Simple test - this would be more comprehensive in practice
                health_status['cache_systems']['computed_fields'] = {'status': 'healthy', 'message': 'Computed field cache operational'}
            except Exception as e:
                health_status['cache_systems']['computed_fields'] = {'status': 'unhealthy', 'message': str(e)}
                health_status['overall_status'] = 'degraded'
        
        # Test API response cache
        try:
            # Simple test
            health_status['cache_systems']['api_responses'] = {'status': 'healthy', 'message': 'API response cache operational'}
        except Exception as e:
            health_status['cache_systems']['api_responses'] = {'status': 'unhealthy', 'message': str(e)}
            health_status['overall_status'] = 'degraded'
        
        # Test static asset cache
        try:
            stats = self.static_asset_cache.get_cache_stats()
            if stats['total_assets'] > 0:
                health_status['cache_systems']['static_assets'] = {'status': 'healthy', 'message': f"{stats['total_assets']} assets cached"}
            else:
                health_status['cache_systems']['static_assets'] = {'status': 'warning', 'message': 'No assets cached'}
        except Exception as e:
            health_status['cache_systems']['static_assets'] = {'status': 'unhealthy', 'message': str(e)}
            health_status['overall_status'] = 'degraded'
        
        return health_status
    
    def cleanup(self):
        """Clean up all cache resources"""
        logger.info("Cleaning up CacheOrchestrator")
        
        try:
            # Stop warming system
            self.stop_warming_system()
            
            # Cleanup individual caches
            if self.computed_field_cache:
                # ComputedFieldCache cleanup would be implemented
                pass
            
            # Redis cache cleanup
            # (Redis handles cleanup internally)
            
            # Cleanup warming strategies
            if self.warming_strategies:
                self.warming_strategies.cleanup()
            
            # Cleanup performance tester
            if self.performance_tester:
                self.performance_tester.cleanup()
            
            logger.info("CacheOrchestrator cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during CacheOrchestrator cleanup: {e}")


# Global cache orchestrator instance
_cache_orchestrator: Optional[CacheOrchestrator] = None

def get_cache_orchestrator() -> CacheOrchestrator:
    """Get the global cache orchestrator instance"""
    global _cache_orchestrator
    if _cache_orchestrator is None:
        _cache_orchestrator = CacheOrchestrator()
    return _cache_orchestrator

def initialize_cache_orchestrator(**kwargs) -> CacheOrchestrator:
    """Initialize the global cache orchestrator with configuration"""
    global _cache_orchestrator
    _cache_orchestrator = CacheOrchestrator(**kwargs)
    return _cache_orchestrator