"""
AI Cache Optimization Orchestrator - Checkpoint 15.4.1 Integration
===================================================================

Comprehensive orchestrator that integrates optimized model loading, cache policies,
and performance monitoring into a unified AI cache optimization system.
"""

import asyncio
import logging
import time
import threading
from typing import Dict, Any, Optional, List, Callable, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path

# Import our cache optimization components
try:
    from .optimized_model_loader import OptimizedModelLoader, ModelPriority, PreloadingStrategy
    from .cache_policies import CachePolicyEngine, PolicyRule, PolicyType, TriggerType
    from .cache_performance_monitor import CachePerformanceMonitor, MetricType, AlertSeverity
except ImportError:
    # For running as main module
    from optimized_model_loader import OptimizedModelLoader, ModelPriority, PreloadingStrategy
    from cache_policies import CachePolicyEngine, PolicyRule, PolicyType, TriggerType
    from cache_performance_monitor import CachePerformanceMonitor, MetricType, AlertSeverity

logger = logging.getLogger(__name__)


class OptimizationLevel(Enum):
    """Cache optimization levels."""
    BASIC = "basic"           # Basic caching with simple policies
    STANDARD = "standard"     # Standard optimization with monitoring
    ADVANCED = "advanced"     # Advanced optimization with ML predictions
    ENTERPRISE = "enterprise" # Full enterprise-grade optimization


@dataclass
class CacheOptimizationConfig:
    """Cache optimization configuration."""
    optimization_level: OptimizationLevel = OptimizationLevel.STANDARD
    max_memory_mb: int = 4096
    max_gpu_memory_mb: int = 8192
    preload_enabled: bool = True
    monitoring_enabled: bool = True
    policy_engine_enabled: bool = True
    performance_analysis_interval: int = 300  # 5 minutes
    cache_cleanup_interval: int = 3600        # 1 hour
    metrics_retention_days: int = 30


class CacheOptimizationOrchestrator:
    """
    Master orchestrator for AI cache optimization that integrates model loading,
    policy management, and performance monitoring into a unified system.
    """
    
    def __init__(self, 
                 config: Optional[CacheOptimizationConfig] = None,
                 cache_root: str = "./cache/optimization"):
        
        self.config = config or CacheOptimizationConfig()
        self.cache_root = Path(cache_root)
        self.cache_root.mkdir(parents=True, exist_ok=True)
        
        # Initialize components
        self.model_loader: Optional[OptimizedModelLoader] = None
        self.policy_engine: Optional[CachePolicyEngine] = None
        self.performance_monitor: Optional[CachePerformanceMonitor] = None
        
        # Orchestration state
        self.is_running = False
        self.orchestration_tasks: List[asyncio.Task] = []
        
        # Performance tracking
        self.orchestration_metrics = {
            'start_time': None,
            'uptime_seconds': 0,
            'optimizations_performed': 0,
            'policies_executed': 0,
            'alerts_handled': 0,
            'recommendations_generated': 0
        }
        
        # Event coordination
        self.event_handlers: Dict[str, List[Callable]] = {}
        
        # Status tracking
        self.component_status = {
            'model_loader': 'not_initialized',
            'policy_engine': 'not_initialized',
            'performance_monitor': 'not_initialized'
        }
        
        logger.info(f"Initialized Cache Optimization Orchestrator with {self.config.optimization_level.value} level")
    
    async def initialize(self) -> bool:
        """Initialize all optimization components."""
        try:
            logger.info("Initializing cache optimization components...")
            
            # Initialize model loader
            if await self._initialize_model_loader():
                self.component_status['model_loader'] = 'initialized'
                logger.info("✓ Model loader initialized")
            else:
                logger.error("✗ Failed to initialize model loader")
                return False
            
            # Initialize policy engine
            if self.config.policy_engine_enabled:
                if await self._initialize_policy_engine():
                    self.component_status['policy_engine'] = 'initialized'
                    logger.info("✓ Policy engine initialized")
                else:
                    logger.error("✗ Failed to initialize policy engine")
                    return False
            
            # Initialize performance monitor
            if self.config.monitoring_enabled:
                if await self._initialize_performance_monitor():
                    self.component_status['performance_monitor'] = 'initialized'
                    logger.info("✓ Performance monitor initialized")
                else:
                    logger.error("✗ Failed to initialize performance monitor")
                    return False
            
            # Connect components
            await self._connect_components()
            
            logger.info("🚀 Cache optimization orchestrator initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize cache optimization orchestrator: {e}")
            return False
    
    async def _initialize_model_loader(self) -> bool:
        """Initialize the optimized model loader."""
        try:
            self.model_loader = OptimizedModelLoader(
                cache_root=str(self.cache_root / "models"),
                max_memory_mb=self.config.max_memory_mb,
                max_gpu_memory_mb=self.config.max_gpu_memory_mb,
                preload_enabled=self.config.preload_enabled
            )
            
            # Register default AI models based on our system
            await self._register_default_models()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize model loader: {e}")
            return False
    
    async def _initialize_policy_engine(self) -> bool:
        """Initialize the cache policy engine."""
        try:
            self.policy_engine = CachePolicyEngine(
                policy_db_path=str(self.cache_root / "policies.db"),
                monitoring_interval=60
            )
            
            # Create default policies
            default_policies = self.policy_engine.create_default_policies()
            logger.info(f"Created {len(default_policies)} default cache policies")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize policy engine: {e}")
            return False
    
    async def _initialize_performance_monitor(self) -> bool:
        """Initialize the performance monitor."""
        try:
            self.performance_monitor = CachePerformanceMonitor(
                monitoring_db_path=str(self.cache_root / "performance.db"),
                collection_interval=30
            )
            
            # Add alert handler
            self.performance_monitor.add_alert_callback(self._handle_performance_alert)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize performance monitor: {e}")
            return False
    
    async def _register_default_models(self):
        """Register default AI models with the model loader."""
        try:
            # Core AI models for Edge Functions
            default_models = [
                # High priority models (always loaded)
                {
                    'model_id': 'content_moderation_model',
                    'model_class': 'NSFWDetector',
                    'priority': ModelPriority.CRITICAL,
                    'preload_strategy': PreloadingStrategy.STARTUP,
                    'memory_estimate_mb': 200
                },
                {
                    'model_id': 'viral_prediction_model',
                    'model_class': 'ViralityScorer',
                    'priority': ModelPriority.HIGH,
                    'preload_strategy': PreloadingStrategy.PREDICTIVE,
                    'memory_estimate_mb': 250
                },
                
                # Medium priority models
                {
                    'model_id': 'pattern_recognition_model',
                    'model_class': 'PatternRecognizer',
                    'priority': ModelPriority.MEDIUM,
                    'dependencies': ['viral_prediction_model'],
                    'preload_strategy': PreloadingStrategy.DEMAND_BASED,
                    'memory_estimate_mb': 300
                },
                {
                    'model_id': 'face_emotion_model',
                    'model_class': 'FaceEmotionSystem',
                    'priority': ModelPriority.MEDIUM,
                    'preload_strategy': PreloadingStrategy.PATTERN_BASED,
                    'memory_estimate_mb': 180
                },
                
                # Lower priority models
                {
                    'model_id': 'audio_intelligence_model',
                    'model_class': 'AudioIntelligenceSystem',
                    'priority': ModelPriority.LOW,
                    'dependencies': ['pattern_recognition_model'],
                    'preload_strategy': PreloadingStrategy.DEMAND_BASED,
                    'memory_estimate_mb': 400
                },
                {
                    'model_id': 'clip_selection_model',
                    'model_class': 'ClipSelector',
                    'priority': ModelPriority.LOW,
                    'dependencies': ['viral_prediction_model', 'pattern_recognition_model'],
                    'preload_strategy': PreloadingStrategy.TIME_BASED,
                    'memory_estimate_mb': 220
                }
            ]
            
            for model_config in default_models:
                success = self.model_loader.register_model(
                    model_id=model_config['model_id'],
                    model_class=model_config['model_class'],
                    priority=model_config['priority'],
                    dependencies=model_config.get('dependencies'),
                    preload_strategy=model_config['preload_strategy'],
                    memory_estimate_mb=model_config['memory_estimate_mb']
                )
                
                if success:
                    logger.debug(f"Registered model: {model_config['model_id']}")
                else:
                    logger.warning(f"Failed to register model: {model_config['model_id']}")
            
            logger.info(f"Registered {len(default_models)} default AI models")
            
        except Exception as e:
            logger.error(f"Failed to register default models: {e}")
    
    async def _connect_components(self):
        """Connect components for coordinated operation."""
        try:
            # Connect model loader events to policy engine
            if self.model_loader and self.policy_engine:
                # Subscribe to model loading events
                self.policy_engine.subscribe_to_event('model_loaded', self._on_model_loaded)
                self.policy_engine.subscribe_to_event('model_evicted', self._on_model_evicted)
                self.policy_engine.subscribe_to_event('memory_pressure', self._on_memory_pressure)
            
            # Connect performance monitor to policy engine
            if self.performance_monitor and self.policy_engine:
                # Subscribe to performance events
                self.policy_engine.subscribe_to_event('performance_degraded', self._on_performance_degraded)
                self.policy_engine.subscribe_to_event('cache_hit_rate_low', self._on_cache_hit_rate_low)
            
            # Connect model loader metrics to performance monitor
            if self.model_loader and self.performance_monitor:
                # This would be implemented to feed model loader metrics to the monitor
                # For now, we'll simulate this in the monitoring loop
                pass
            
            logger.info("✓ Components connected successfully")
            
        except Exception as e:
            logger.error(f"Failed to connect components: {e}")
    
    async def start(self) -> bool:
        """Start the cache optimization orchestrator."""
        try:
            if self.is_running:
                logger.warning("Orchestrator is already running")
                return True
            
            # Initialize if not already done
            if not all(status == 'initialized' for status in self.component_status.values() 
                      if status != 'not_initialized'):
                if not await self.initialize():
                    return False
            
            self.is_running = True
            self.orchestration_metrics['start_time'] = datetime.now()
            
            # Start monitoring components
            if self.performance_monitor:
                self.performance_monitor.start_monitoring()
                self.component_status['performance_monitor'] = 'running'
            
            if self.policy_engine:
                self.policy_engine.start_monitoring()
                self.component_status['policy_engine'] = 'running'
            
            # Start orchestration tasks
            self.orchestration_tasks = [
                asyncio.create_task(self._orchestration_loop()),
                asyncio.create_task(self._metrics_collection_loop()),
                asyncio.create_task(self._optimization_loop()),
                asyncio.create_task(self._cleanup_loop())
            ]
            
            logger.info("🚀 Cache optimization orchestrator started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start cache optimization orchestrator: {e}")
            return False
    
    async def stop(self):
        """Stop the cache optimization orchestrator."""
        try:
            if not self.is_running:
                return
            
            self.is_running = False
            
            # Cancel orchestration tasks
            for task in self.orchestration_tasks:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            
            # Stop monitoring components
            if self.performance_monitor:
                self.performance_monitor.stop_monitoring()
                self.component_status['performance_monitor'] = 'stopped'
            
            if self.policy_engine:
                self.policy_engine.stop_monitoring()
                self.component_status['policy_engine'] = 'stopped'
            
            # Shutdown model loader
            if self.model_loader:
                await self.model_loader.shutdown()
                self.component_status['model_loader'] = 'stopped'
            
            logger.info("✓ Cache optimization orchestrator stopped")
            
        except Exception as e:
            logger.error(f"Error stopping cache optimization orchestrator: {e}")
    
    async def _orchestration_loop(self):
        """Main orchestration loop."""
        while self.is_running:
            try:
                # Update uptime
                if self.orchestration_metrics['start_time']:
                    self.orchestration_metrics['uptime_seconds'] = (
                        datetime.now() - self.orchestration_metrics['start_time']
                    ).total_seconds()
                
                # Coordinate component activities
                await self._coordinate_components()
                
                # Sleep for orchestration interval
                await asyncio.sleep(60)  # Run every minute
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in orchestration loop: {e}")
                await asyncio.sleep(10)
    
    async def _metrics_collection_loop(self):
        """Metrics collection and reporting loop."""
        while self.is_running:
            try:
                # Collect metrics from model loader
                if self.model_loader:
                    loader_stats = self.model_loader.get_cache_statistics()
                    await self._process_loader_metrics(loader_stats)
                
                # Collect metrics from policy engine
                if self.policy_engine:
                    policy_stats = self.policy_engine.get_policy_statistics()
                    await self._process_policy_metrics(policy_stats)
                
                # Update performance monitor with current metrics
                if self.performance_monitor:
                    await self._update_performance_metrics()
                
                # Sleep for metrics collection interval
                await asyncio.sleep(30)  # Collect every 30 seconds
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in metrics collection loop: {e}")
                await asyncio.sleep(10)
    
    async def _optimization_loop(self):
        """Optimization analysis and execution loop."""
        while self.is_running:
            try:
                # Perform periodic optimization analysis
                await self._perform_optimization_analysis()
                
                # Execute optimization recommendations
                await self._execute_optimization_recommendations()
                
                # Sleep for optimization interval
                await asyncio.sleep(self.config.performance_analysis_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in optimization loop: {e}")
                await asyncio.sleep(60)
    
    async def _cleanup_loop(self):
        """Cleanup and maintenance loop."""
        while self.is_running:
            try:
                # Perform cache cleanup
                await self._perform_cache_cleanup()
                
                # Clean up old metrics
                await self._cleanup_old_metrics()
                
                # Sleep for cleanup interval
                await asyncio.sleep(self.config.cache_cleanup_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes before retrying
    
    async def _coordinate_components(self):
        """Coordinate activities between components."""
        try:
            # Ensure components are healthy
            await self._health_check_components()
            
            # Synchronize cache policies with performance metrics
            await self._sync_policies_with_performance()
            
            # Coordinate model preloading based on predictions
            await self._coordinate_model_preloading()
            
        except Exception as e:
            logger.error(f"Error coordinating components: {e}")
    
    async def _process_loader_metrics(self, stats: Dict[str, Any]):
        """Process metrics from model loader."""
        try:
            if not self.performance_monitor or 'cache_statistics' not in stats:
                return
            
            cache_stats = stats['cache_statistics']
            memory_stats = stats['memory_usage']
            
            # Record performance metrics
            if 'hit_rate_percent' in cache_stats:
                self.performance_monitor.record_metric(
                    MetricType.HIT_RATE, 
                    cache_stats['hit_rate_percent']
                )
            
            if 'total_memory_mb' in memory_stats:
                memory_usage_percent = (memory_stats['total_memory_mb'] / self.config.max_memory_mb) * 100
                self.performance_monitor.record_metric(
                    MetricType.MEMORY_USAGE,
                    memory_usage_percent
                )
            
            # Update policy engine with cache metrics
            if self.policy_engine:
                self.policy_engine.update_cache_metrics({
                    'hit_rate_percent': cache_stats.get('hit_rate_percent', 0),
                    'memory_usage_percent': memory_usage_percent,
                    'total_models_cached': sum(cache_stats['cache_levels_count'].values()),
                    'l1_cache_count': cache_stats['cache_levels_count'].get('l1', 0),
                    'evictions': cache_stats.get('evictions', 0)
                })
            
        except Exception as e:
            logger.error(f"Error processing loader metrics: {e}")
    
    async def _process_policy_metrics(self, stats: Dict[str, Any]):
        """Process metrics from policy engine."""
        try:
            if not stats or 'execution_statistics' not in stats:
                return
            
            exec_stats = stats['execution_statistics']
            
            # Update orchestration metrics
            self.orchestration_metrics['policies_executed'] += exec_stats.get('total_executions', 0)
            
            # Record policy performance
            if self.performance_monitor and exec_stats.get('success_rate_percent'):
                self.performance_monitor.record_metric(
                    MetricType.CACHE_EFFICIENCY,
                    exec_stats['success_rate_percent']
                )
            
        except Exception as e:
            logger.error(f"Error processing policy metrics: {e}")
    
    async def _update_performance_metrics(self):
        """Update performance monitor with current system metrics."""
        try:
            if not self.performance_monitor:
                return
            
            # Record system-level metrics (CPU, memory, etc.)
            # This would typically integrate with actual system monitoring
            
            # Simulate some metrics for demonstration
            current_time = datetime.now()
            hour = current_time.hour
            
            # Simulate load patterns throughout the day
            if 8 <= hour <= 18:  # Business hours
                base_latency = 120
                base_throughput = 95
            else:  # Off hours
                base_latency = 80
                base_throughput = 60
            
            # Add some realistic variance
            import random
            latency = base_latency + random.gauss(0, 20)
            throughput = base_throughput + random.gauss(0, 10)
            
            self.performance_monitor.record_metric(MetricType.LATENCY, max(0, latency))
            self.performance_monitor.record_metric(MetricType.THROUGHPUT, max(0, throughput))
            
        except Exception as e:
            logger.error(f"Error updating performance metrics: {e}")
    
    async def _perform_optimization_analysis(self):
        """Perform comprehensive optimization analysis."""
        try:
            if not self.performance_monitor:
                return
            
            # Analyze performance
            analysis = self.performance_monitor.analyze_performance()
            
            # Generate recommendations
            if analysis and 'recommendations' in analysis:
                self.orchestration_metrics['recommendations_generated'] += len(analysis['recommendations'])
                
                # Log significant findings
                overall_health = analysis.get('overall_health_score', 5.0)
                if overall_health < 6.0:
                    logger.warning(f"Performance health score is {overall_health:.2f}, generating optimization recommendations")
                
                # Trigger policy evaluation based on analysis
                if self.policy_engine and overall_health < 4.0:
                    await self.policy_engine.evaluate_policies(
                        trigger_type=TriggerType.THRESHOLD_BASED,
                        context={'overall_health_score': overall_health}
                    )
            
            self.orchestration_metrics['optimizations_performed'] += 1
            
        except Exception as e:
            logger.error(f"Error performing optimization analysis: {e}")
    
    async def _execute_optimization_recommendations(self):
        """Execute high-priority optimization recommendations."""
        try:
            if not self.performance_monitor:
                return
            
            # Get current analysis
            with self.performance_monitor.analysis_lock:
                analysis = self.performance_monitor.analysis_results
            
            if not analysis or 'recommendations' not in analysis:
                return
            
            recommendations = analysis['recommendations']
            
            # Execute critical and high priority recommendations
            for rec in recommendations:
                if rec.get('priority') in ['CRITICAL', 'HIGH']:
                    await self._execute_recommendation(rec)
            
        except Exception as e:
            logger.error(f"Error executing optimization recommendations: {e}")
    
    async def _execute_recommendation(self, recommendation: Dict[str, Any]):
        """Execute a specific optimization recommendation."""
        try:
            category = recommendation.get('category', '')
            actions = recommendation.get('actions', [])
            
            logger.info(f"Executing recommendation: {recommendation.get('title', 'Unknown')}")
            
            for action in actions:
                if 'cache' in action.lower() and self.model_loader:
                    # Cache-related actions
                    if 'invalidate' in action.lower():
                        # Trigger cache invalidation
                        if self.policy_engine:
                            await self.policy_engine.evaluate_policies(
                                trigger_type=TriggerType.MANUAL,
                                context={'action': 'invalidate_expired'}
                            )
                    
                    elif 'optimize' in action.lower():
                        # Trigger cache optimization
                        if self.policy_engine:
                            await self.policy_engine.evaluate_policies(
                                trigger_type=TriggerType.MANUAL,
                                context={'action': 'optimize_memory'}
                            )
                
                elif 'preload' in action.lower() and self.model_loader:
                    # Preload frequently used models
                    critical_models = ['content_moderation_model', 'viral_prediction_model']
                    await self.model_loader.preload_models(critical_models, priority='high')
            
        except Exception as e:
            logger.error(f"Error executing recommendation: {e}")
    
    async def _sync_policies_with_performance(self):
        """Synchronize cache policies with current performance metrics."""
        try:
            if not (self.policy_engine and self.performance_monitor):
                return
            
            # Get current performance status
            dashboard_data = self.performance_monitor.get_monitoring_dashboard_data()
            
            if 'real_time_metrics' in dashboard_data:
                metrics = dashboard_data['real_time_metrics']
                
                # Update policy engine with latest metrics
                policy_context = {}
                for metric_name, metric_data in metrics.items():
                    policy_context[f"{metric_name}_current"] = metric_data.get('current_value', 0)
                    policy_context[f"{metric_name}_status"] = metric_data.get('status', 'unknown')
                
                self.policy_engine.update_cache_metrics(policy_context)
                
                # Trigger policy evaluation if needed
                if any(data.get('status') == 'poor' for data in metrics.values()):
                    await self.policy_engine.evaluate_policies(TriggerType.THRESHOLD_BASED)
            
        except Exception as e:
            logger.error(f"Error syncing policies with performance: {e}")
    
    async def _coordinate_model_preloading(self):
        """Coordinate model preloading based on usage patterns and predictions."""
        try:
            if not self.model_loader:
                return
            
            current_hour = datetime.now().hour
            
            # Preload models based on time of day
            if 8 <= current_hour <= 10:  # Morning peak
                morning_models = ['viral_prediction_model', 'pattern_recognition_model']
                await self.model_loader.preload_models(morning_models, priority='medium')
            
            elif 14 <= current_hour <= 16:  # Afternoon peak
                afternoon_models = ['content_moderation_model', 'face_emotion_model']
                await self.model_loader.preload_models(afternoon_models, priority='medium')
            
            elif 20 <= current_hour <= 22:  # Evening peak
                evening_models = ['audio_intelligence_model', 'clip_selection_model']
                await self.model_loader.preload_models(evening_models, priority='low')
            
        except Exception as e:
            logger.error(f"Error coordinating model preloading: {e}")
    
    async def _health_check_components(self):
        """Perform health checks on all components."""
        try:
            # Check model loader health
            if self.model_loader:
                loader_stats = self.model_loader.get_cache_statistics()
                if 'error' in loader_stats:
                    logger.warning(f"Model loader health issue: {loader_stats['error']}")
                    self.component_status['model_loader'] = 'unhealthy'
                else:
                    self.component_status['model_loader'] = 'healthy'
            
            # Check policy engine health
            if self.policy_engine:
                policy_stats = self.policy_engine.get_policy_statistics()
                if 'error' in policy_stats:
                    logger.warning(f"Policy engine health issue: {policy_stats['error']}")
                    self.component_status['policy_engine'] = 'unhealthy'
                else:
                    self.component_status['policy_engine'] = 'healthy'
            
            # Check performance monitor health
            if self.performance_monitor:
                dashboard_data = self.performance_monitor.get_monitoring_dashboard_data()
                if 'error' in dashboard_data:
                    logger.warning(f"Performance monitor health issue: {dashboard_data['error']}")
                    self.component_status['performance_monitor'] = 'unhealthy'
                else:
                    self.component_status['performance_monitor'] = 'healthy'
            
        except Exception as e:
            logger.error(f"Error in health check: {e}")
    
    async def _perform_cache_cleanup(self):
        """Perform cache cleanup operations."""
        try:
            logger.debug("Performing cache cleanup...")
            
            # Trigger cleanup policies
            if self.policy_engine:
                await self.policy_engine.evaluate_policies(
                    trigger_type=TriggerType.TIME_BASED,
                    context={'cleanup_trigger': True}
                )
            
            # Clean up model loader caches
            if self.model_loader:
                # This would trigger internal cleanup in the model loader
                pass
            
        except Exception as e:
            logger.error(f"Error performing cache cleanup: {e}")
    
    async def _cleanup_old_metrics(self):
        """Clean up old metrics data."""
        try:
            if not self.performance_monitor:
                return
            
            cutoff_date = datetime.now() - timedelta(days=self.config.metrics_retention_days)
            
            # This would clean up old metrics from the database
            # Implementation would depend on the specific database schema
            logger.debug(f"Cleaning up metrics older than {cutoff_date}")
            
        except Exception as e:
            logger.error(f"Error cleaning up old metrics: {e}")
    
    # Event handlers
    
    async def _on_model_loaded(self, event_data: Dict[str, Any]):
        """Handle model loaded event."""
        model_id = event_data.get('model_id', 'unknown')
        logger.debug(f"Model loaded event: {model_id}")
        
        # Update metrics
        if self.performance_monitor:
            self.performance_monitor.record_metric(
                MetricType.CACHE_EFFICIENCY,
                85.0,  # Assume good efficiency for successful load
                context={'event': 'model_loaded', 'model_id': model_id}
            )
    
    async def _on_model_evicted(self, event_data: Dict[str, Any]):
        """Handle model evicted event."""
        model_id = event_data.get('model_id', 'unknown')
        logger.debug(f"Model evicted event: {model_id}")
        
        # This could trigger preloading of the model based on usage patterns
        if self.model_loader:
            # Check if model should be reloaded
            pass
    
    async def _on_memory_pressure(self, event_data: Dict[str, Any]):
        """Handle memory pressure event."""
        logger.warning("Memory pressure detected, triggering optimization")
        
        # Trigger immediate optimization
        if self.policy_engine:
            await self.policy_engine.evaluate_policies(
                trigger_type=TriggerType.THRESHOLD_BASED,
                context={'memory_pressure': True, 'severity': 'high'}
            )
    
    async def _on_performance_degraded(self, event_data: Dict[str, Any]):
        """Handle performance degraded event."""
        logger.warning("Performance degradation detected")
        
        # Trigger performance optimization policies
        if self.policy_engine:
            await self.policy_engine.evaluate_policies(
                trigger_type=TriggerType.EVENT_BASED,
                context={'performance_degraded': True}
            )
    
    async def _on_cache_hit_rate_low(self, event_data: Dict[str, Any]):
        """Handle low cache hit rate event."""
        hit_rate = event_data.get('hit_rate', 0)
        logger.warning(f"Low cache hit rate detected: {hit_rate}%")
        
        # Trigger cache warming policies
        if self.policy_engine:
            await self.policy_engine.evaluate_policies(
                trigger_type=TriggerType.THRESHOLD_BASED,
                context={'low_hit_rate': True, 'hit_rate': hit_rate}
            )
    
    def _handle_performance_alert(self, alert):
        """Handle performance alert from monitor."""
        logger.warning(f"Performance alert: {alert.message}")
        
        self.orchestration_metrics['alerts_handled'] += 1
        
        # Handle critical alerts immediately
        if alert.severity == AlertSeverity.CRITICAL:
            asyncio.create_task(self._handle_critical_alert(alert))
    
    async def _handle_critical_alert(self, alert):
        """Handle critical performance alert."""
        try:
            logger.error(f"CRITICAL ALERT: {alert.message}")
            
            # Take immediate action based on alert type
            if alert.metric_type == MetricType.MEMORY_USAGE:
                # Trigger aggressive memory cleanup
                if self.policy_engine:
                    await self.policy_engine.evaluate_policies(
                        trigger_type=TriggerType.MANUAL,
                        context={'critical_memory_alert': True}
                    )
            
            elif alert.metric_type == MetricType.LATENCY:
                # Trigger latency optimization
                if self.model_loader:
                    # Preload critical models to faster cache levels
                    critical_models = ['content_moderation_model', 'viral_prediction_model']
                    await self.model_loader.preload_models(critical_models, priority='critical')
            
        except Exception as e:
            logger.error(f"Error handling critical alert: {e}")
    
    # Public API methods
    
    async def load_model(self, model_id: str, **kwargs) -> Optional[Any]:
        """Load a model through the orchestrated system."""
        if not self.model_loader:
            raise RuntimeError("Model loader not initialized")
        
        # Record request
        if self.performance_monitor:
            self.performance_monitor.record_metric(
                MetricType.THROUGHPUT, 
                1.0,
                context={'operation': 'model_load_request', 'model_id': model_id}
            )
        
        # Load model
        start_time = time.time()
        model = await self.model_loader.load_model(model_id, **kwargs)
        load_time = (time.time() - start_time) * 1000  # Convert to ms
        
        # Record latency
        if self.performance_monitor:
            self.performance_monitor.record_metric(
                MetricType.LATENCY,
                load_time,
                context={'operation': 'model_load', 'model_id': model_id}
            )
        
        return model
    
    def get_orchestration_status(self) -> Dict[str, Any]:
        """Get comprehensive orchestration status."""
        try:
            status = {
                'orchestrator': {
                    'is_running': self.is_running,
                    'uptime_seconds': self.orchestration_metrics['uptime_seconds'],
                    'optimization_level': self.config.optimization_level.value,
                    'optimizations_performed': self.orchestration_metrics['optimizations_performed'],
                    'policies_executed': self.orchestration_metrics['policies_executed'],
                    'alerts_handled': self.orchestration_metrics['alerts_handled']
                },
                'components': self.component_status.copy(),
                'configuration': {
                    'max_memory_mb': self.config.max_memory_mb,
                    'max_gpu_memory_mb': self.config.max_gpu_memory_mb,
                    'preload_enabled': self.config.preload_enabled,
                    'monitoring_enabled': self.config.monitoring_enabled,
                    'policy_engine_enabled': self.config.policy_engine_enabled
                }
            }
            
            # Add component-specific status
            if self.model_loader:
                status['model_loader'] = self.model_loader.get_cache_statistics()
            
            if self.policy_engine:
                status['policy_engine'] = self.policy_engine.get_policy_statistics()
            
            if self.performance_monitor:
                status['performance_monitor'] = self.performance_monitor.get_monitoring_dashboard_data()
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting orchestration status: {e}")
            return {'error': str(e)}
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report."""
        if not self.performance_monitor:
            return {'error': 'Performance monitor not available'}
        
        return self.performance_monitor.generate_performance_report()


# Example usage and testing
if __name__ == "__main__":
    async def main():
        # Create configuration
        config = CacheOptimizationConfig(
            optimization_level=OptimizationLevel.ADVANCED,
            max_memory_mb=2048,
            max_gpu_memory_mb=4096,
            preload_enabled=True,
            monitoring_enabled=True,
            policy_engine_enabled=True
        )
        
        # Initialize orchestrator
        orchestrator = CacheOptimizationOrchestrator(
            config=config,
            cache_root="./cache/test_orchestration"
        )
        
        # Start orchestrator
        print("Starting cache optimization orchestrator...")
        if await orchestrator.start():
            print("+ Orchestrator started successfully")
            
            # Test model loading
            print("Testing model loading...")
            model1 = await orchestrator.load_model("viral_prediction_model")
            model2 = await orchestrator.load_model("content_moderation_model")
            print(f"Models loaded: {model1 is not None}, {model2 is not None}")
            
            # Get status
            status = orchestrator.get_orchestration_status()
            print(f"Orchestration status: {status['orchestrator']['is_running']}")
            print(f"Components healthy: {all(s == 'healthy' for s in status['components'].values() if s in ['healthy', 'unhealthy'])}")
            
            # Let it run for a bit
            print("Running optimization for 10 seconds...")
            await asyncio.sleep(10)
            
            # Get performance report
            report = orchestrator.get_performance_report()
            if 'error' not in report:
                print(f"Performance report generated: {report['summary']['overall_health_score']:.2f} health score")
            
            # Stop orchestrator
            print("Stopping orchestrator...")
            await orchestrator.stop()
            print("+ Orchestrator stopped")
            
        else:
            print("x Failed to start orchestrator")
    
    # Run the test
    asyncio.run(main())