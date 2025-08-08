"""
Startup Orchestrator

Main orchestration system that coordinates all startup components:
- Initializes configuration
- Loads models
- Warms pattern cache
- Restores learning state
- Starts process management
- Initiates health monitoring
"""

import os
import sys
import time
import logging
from typing import Dict, Optional, Any, List
from pathlib import Path
import asyncio
from datetime import datetime
import secrets

from .model_loader import ModelLoader
from .pattern_cache import PatternCache, CacheWarmer
from .state_manager import StateManager, LearningStateRestorer
from .config_manager import ConfigurationManager, StartupConfig
from .process_manager import ProcessManager, ProcessMonitor
from .health_check import HealthChecker, HealthStatus

from ..platform.platform_manager import PlatformManager
from ..gpu.gpu_manager import GPUManager
from ...database.connection import DatabaseConnection
from backend.python.core.security.access_control import AccessControl
from backend.python.core.security.rate_limiter import RateLimiter
from ..cache.cache_orchestrator import CacheOrchestrator, initialize_cache_orchestrator

logger = logging.getLogger(__name__)


class StartupOrchestrator:
    """Orchestrates the entire startup process"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path
        self.start_time = None
        self.startup_complete = False
        self.components_initialized = {}
        
        # Security components
        self.access_control = AccessControl()
        self.startup_token = secrets.token_urlsafe(32)  # Unique token for this session
        self.rate_limiter = RateLimiter(max_calls=10, time_window=60)  # Limit startup attempts
        
        # Core components (will be initialized during startup)
        self.config_manager: Optional[ConfigurationManager] = None
        self.config: Optional[StartupConfig] = None
        self.model_loader: Optional[ModelLoader] = None
        self.pattern_cache: Optional[PatternCache] = None
        self.cache_warmer: Optional[CacheWarmer] = None
        self.state_manager: Optional[StateManager] = None
        self.state_restorer: Optional[LearningStateRestorer] = None
        self.process_manager: Optional[ProcessManager] = None
        self.process_monitor: Optional[ProcessMonitor] = None
        self.health_checker: Optional[HealthChecker] = None
        
        # Platform components
        self.platform_manager: Optional[PlatformManager] = None
        self.gpu_manager: Optional[GPUManager] = None
        self.db_connection: Optional[DatabaseConnection] = None
        
        # Cache components
        self.cache_orchestrator: Optional[CacheOrchestrator] = None
    
    async def startup(self) -> bool:
        """Execute full startup sequence with security checks"""
        # Check rate limit for startup attempts
        client_id = f"startup_{os.getpid()}"
        if not self.rate_limiter.check_rate_limit(client_id, "startup"):
            logger.error("Too many startup attempts. Please wait before trying again.")
            return False
        
        # Check access control
        if not self.access_control.has_permission("system.startup"):
            logger.error("Insufficient permissions to start system")
            return False
        
        self.start_time = datetime.now()
        logger.info("=" * 60)
        logger.info("Starting Auriel AI - Intelligent Viral Creation Engine")
        logger.info(f"Session ID: {self.startup_token[:8]}...")  # Show partial token for debugging
        logger.info("=" * 60)
        
        try:
            # Phase 1: Initialize configuration
            await self._initialize_configuration()
            
            # Phase 2: Initialize platform components
            await self._initialize_platform_components()
            
            # Phase 3: Initialize database
            await self._initialize_database()
            
            # Phase 3.5: Initialize cache orchestrator
            await self._initialize_cache_orchestrator()
            
            # Phase 4: Initialize process management
            await self._initialize_process_management()
            
            # Phase 5: Initialize ML components
            await self._initialize_ml_components()
            
            # Phase 6: Restore system state
            await self._restore_system_state()
            
            # Phase 7: Warm caches
            await self._warm_caches()
            
            # Phase 8: Start monitoring
            await self._start_monitoring()
            
            # Phase 9: Final validation
            await self._validate_startup()
            
            self.startup_complete = True
            startup_duration = (datetime.now() - self.start_time).total_seconds()
            
            logger.info("=" * 60)
            logger.info(f"Startup completed successfully in {startup_duration:.2f} seconds")
            logger.info("=" * 60)
            
            # Display startup summary
            self._display_startup_summary()
            
            return True
            
        except Exception as e:
            logger.error(f"Startup failed: {e}")
            logger.error("Rolling back initialization...")
            await self._rollback_startup()
            return False
    
    async def _initialize_configuration(self):
        """Initialize configuration system"""
        logger.info("Phase 1: Initializing configuration...")
        
        self.config_manager = ConfigurationManager()
        self.config = self.config_manager.load_config(self.config_path)
        
        # Apply debug settings
        if self.config.debug_mode:
            logging.getLogger().setLevel(logging.DEBUG)
        
        self.components_initialized['configuration'] = True
        logger.info("✓ Configuration initialized")
    
    async def _initialize_platform_components(self):
        """Initialize platform-specific components"""
        logger.info("Phase 2: Initializing platform components...")
        
        # Initialize platform manager
        self.platform_manager = PlatformManager()
        platform_info = self.platform_manager.get_platform_info()
        logger.info(f"  Platform: {platform_info['system']} {platform_info['version']}")
        
        # Initialize GPU manager
        self.gpu_manager = GPUManager()
        gpu_info = self.gpu_manager.get_gpu_info()
        if gpu_info:
            logger.info(f"  GPUs detected: {len(gpu_info)}")
            for gpu in gpu_info:
                logger.info(f"    - {gpu['name']}: {gpu['memory_total']}MB")
        else:
            logger.warning("  No GPUs detected, using CPU mode")
        
        self.components_initialized['platform'] = True
        logger.info("✓ Platform components initialized")
    
    async def _initialize_database(self):
        """Initialize database connection"""
        logger.info("Phase 3: Initializing database...")
        
        try:
            self.db_connection = DatabaseConnection()
            
            # Test connection
            with self.db_connection.get_session() as session:
                from sqlalchemy import text
                result = session.execute(text("SELECT 1"))
                result.scalar()
            
            self.components_initialized['database'] = True
            logger.info("✓ Database connection established")
            
        except Exception as e:
            logger.warning(f"Database initialization failed: {e}")
            logger.warning("Some features may be limited without database access")
            self.components_initialized['database'] = False
    
    async def _initialize_cache_orchestrator(self):
        """Initialize unified cache orchestrator"""
        logger.info("Phase 3.5: Initializing cache orchestrator...")
        
        try:
            # Initialize cache orchestrator with database connection if available
            self.cache_orchestrator = initialize_cache_orchestrator(
                db_connection=self.db_connection,
                static_root="./static"
            )
            
            # Start cache warming system
            self.cache_orchestrator.start_warming_system()
            
            # Perform initial cache warming for critical data
            await asyncio.to_thread(self.cache_orchestrator.warm_critical_data)
            
            # Get initial cache stats
            cache_stats = self.cache_orchestrator.get_unified_cache_stats()
            logger.info(f"  ✓ Cache hit rate: {cache_stats.get('overall_hit_rate', 0):.2%}")
            
            self.components_initialized['cache_orchestrator'] = True
            logger.info("✓ Cache orchestrator initialized and warmed")
            
        except Exception as e:
            logger.error(f"Cache orchestrator initialization failed: {e}")
            logger.warning("Running without unified caching")
            self.components_initialized['cache_orchestrator'] = False
    
    async def _initialize_process_management(self):
        """Initialize process management system"""
        logger.info("Phase 4: Initializing process management...")
        
        # Initialize process manager
        max_workers = self.config.performance.max_concurrent_processes
        self.process_manager = ProcessManager(
            max_workers=max_workers,
            enable_gpu=self.config.learning.use_gpu
        )
        
        # Initialize process monitor
        self.process_monitor = ProcessMonitor(self.process_manager)
        
        # Set up alert handlers
        self.process_monitor.add_alert_handler(self._handle_process_alert)
        
        self.components_initialized['process_management'] = True
        logger.info("✓ Process management initialized")
    
    async def _initialize_ml_components(self):
        """Initialize ML and learning components"""
        logger.info("Phase 5: Initializing ML components...")
        
        # Initialize model loader
        self.model_loader = ModelLoader(self.config.model_selection)
        
        if self.config.preload_models:
            logger.info("  Loading ML models...")
            models = await asyncio.to_thread(self.model_loader.load_all_models)
            logger.info(f"  ✓ Loaded {len(models)} models")
        
        # Initialize pattern cache
        cache_size = int(self.config.model_selection.cache_size_gb * 1000)  # Convert GB to approximate pattern count
        self.pattern_cache = PatternCache(max_size=cache_size)
        
        # Initialize cache warmer
        self.cache_warmer = CacheWarmer(self.pattern_cache, self.db_connection)
        
        # Initialize state manager
        self.state_manager = StateManager()
        self.state_restorer = LearningStateRestorer(self.state_manager)
        
        self.components_initialized['ml_components'] = True
        logger.info("✓ ML components initialized")
    
    async def _restore_system_state(self):
        """Restore previous system state"""
        logger.info("Phase 6: Restoring system state...")
        
        if self.config.auto_restore_state:
            restored = await asyncio.to_thread(self.state_restorer.restore_system)
            if restored:
                stats = self.state_restorer.get_restoration_stats()
                logger.info(f"  ✓ Restored {stats['models_restored']} models")
                logger.info(f"  ✓ Loaded {stats['checkpoints_loaded']} checkpoints")
            else:
                logger.info("  No previous state to restore, starting fresh")
                self.state_manager.initialize_state()
        else:
            logger.info("  State restoration disabled, starting fresh")
            self.state_manager.initialize_state()
        
        # Start autosave if enabled
        if self.config.enable_autosave:
            self.state_manager._autosave_interval = self.config.autosave_interval_minutes * 60
            self.state_manager.start_autosave()
            logger.info(f"  ✓ Autosave enabled (interval: {self.config.autosave_interval_minutes} minutes)")
        
        self.components_initialized['state_restoration'] = True
        logger.info("✓ System state restored")
    
    async def _warm_caches(self):
        """Warm up pattern caches"""
        logger.info("Phase 7: Warming caches...")
        
        if self.config.warm_pattern_cache and self.cache_warmer:
            await asyncio.to_thread(self.cache_warmer.warm_cache)
            stats = self.cache_warmer.get_warming_stats()
            logger.info(f"  ✓ Loaded {stats['patterns_loaded']} patterns")
            logger.info(f"  ✓ Cache warming took {stats['load_time']:.2f} seconds")
        else:
            logger.info("  Cache warming disabled")
        
        self.components_initialized['cache_warming'] = True
        logger.info("✓ Caches warmed")
    
    async def _start_monitoring(self):
        """Start system monitoring"""
        logger.info("Phase 8: Starting monitoring...")
        
        # Initialize health checker
        self.health_checker = HealthChecker(
            check_interval=self.config.performance.health_check_interval_seconds
        )
        
        # Add custom health checks
        if self.model_loader:
            self.health_checker.register_component(
                "model_loader",
                lambda: self._check_model_loader_health()
            )
        
        if self.cache_orchestrator:
            self.health_checker.register_component(
                "cache_orchestrator",
                lambda: self._check_cache_orchestrator_health()
            )
        
        # Start monitoring if enabled
        if self.config.start_health_monitoring:
            self.health_checker.start_monitoring()
            logger.info("  ✓ Health monitoring started")
            
            self.process_manager.start_monitoring()
            logger.info("  ✓ Process monitoring started")
            
            self.process_monitor.start()
            logger.info("  ✓ Process alerts enabled")
        else:
            logger.info("  Monitoring disabled")
        
        self.components_initialized['monitoring'] = True
        logger.info("✓ Monitoring systems active")
    
    async def _validate_startup(self):
        """Validate startup completion"""
        logger.info("Phase 9: Validating startup...")
        
        # Perform health check
        health = self.health_checker.check_health()
        
        if health.status == HealthStatus.HEALTHY:
            logger.info("  ✓ All systems healthy")
        elif health.status == HealthStatus.DEGRADED:
            logger.warning("  ⚠ System degraded:")
            for component in health.get_unhealthy_components():
                logger.warning(f"    - {component}: {health.components[component].status.value}")
        else:
            logger.error("  ✗ System unhealthy:")
            for component in health.get_unhealthy_components():
                logger.error(f"    - {component}: {health.components[component].error}")
        
        self.components_initialized['validation'] = True
        logger.info("✓ Startup validation complete")
    
    def _display_startup_summary(self):
        """Display startup summary"""
        logger.info("\nStartup Summary:")
        logger.info("-" * 40)
        
        # Component status
        logger.info("Components:")
        for component, initialized in self.components_initialized.items():
            status = "✓" if initialized else "✗"
            logger.info(f"  {status} {component}")
        
        # Configuration summary
        if self.config:
            logger.info("\nConfiguration:")
            summary = self.config_manager.get_config_summary()
            for key, value in summary.items():
                logger.info(f"  {key}: {value}")
        
        # Resource summary
        if self.process_manager:
            resources = self.process_manager.get_resource_usage()
            logger.info("\nResources:")
            logger.info(f"  CPU Usage: {resources['system_cpu_percent']:.1f}%")
            logger.info(f"  Memory Usage: {resources['system_memory_percent']:.1f}%")
            if resources.get('gpu_usage'):
                for gpu_id, gpu_info in resources['gpu_usage'].items():
                    logger.info(f"  {gpu_id}: {gpu_info['utilization']}% ({gpu_info['memory_used']}/{gpu_info['memory_total']}MB)")
        
        logger.info("-" * 40)
    
    async def _rollback_startup(self):
        """Rollback initialization on failure"""
        logger.info("Rolling back startup...")
        
        # Stop monitoring
        if self.health_checker:
            self.health_checker.stop_monitoring()
        if self.process_monitor:
            self.process_monitor.stop()
        if self.process_manager:
            self.process_manager.stop_monitoring()
        
        # Stop autosave
        if self.state_manager:
            self.state_manager.stop_autosave()
        
        # Stop cache orchestrator
        if self.cache_orchestrator:
            self.cache_orchestrator.stop_warming_system()
            self.cache_orchestrator.cleanup()
        
        # Clean up resources
        if self.process_manager:
            self.process_manager.cleanup()
        if self.model_loader:
            self.model_loader.cleanup()
        
        logger.info("Rollback completed")
    
    def _handle_process_alert(self, alert: Dict[str, Any]):
        """Handle process alerts"""
        alert_type = alert['type']
        data = alert['data']
        
        if alert_type == 'high_cpu':
            logger.warning(f"High CPU usage: {data['cpu_percent']:.1f}%")
        elif alert_type == 'high_memory':
            logger.warning(f"High memory usage: {data['memory_percent']:.1f}%")
        elif alert_type == 'process_died':
            logger.error(f"Process died: {data['process_id']} ({data['process_type']})")
        elif alert_type == 'process_timeout':
            logger.error(f"Process timeout: {data['process_id']} (runtime: {data['runtime_seconds']}s)")
    
    def _check_model_loader_health(self):
        """Custom health check for model loader"""
        from .health_check import ComponentHealth, HealthStatus
        
        try:
            loaded_models = self.model_loader.get_loaded_models()
            expected_models = len(self.config.model_selection.enabled_models)
            
            if len(loaded_models) == expected_models:
                status = HealthStatus.HEALTHY
            elif len(loaded_models) > 0:
                status = HealthStatus.DEGRADED
            else:
                status = HealthStatus.UNHEALTHY
            
            return ComponentHealth(
                component_name="model_loader",
                status=status,
                last_check=datetime.now(),
                details={
                    'loaded_models': len(loaded_models),
                    'expected_models': expected_models,
                    'models': list(loaded_models.keys())
                }
            )
        except Exception as e:
            return ComponentHealth(
                component_name="model_loader",
                status=HealthStatus.UNKNOWN,
                last_check=datetime.now(),
                error=str(e)
            )
    
    def _check_cache_orchestrator_health(self):
        """Custom health check for cache orchestrator"""
        from .health_check import ComponentHealth, HealthStatus
        
        try:
            health_status = self.cache_orchestrator.health_check()
            overall_status = health_status.get('overall_status', 'unknown')
            
            if overall_status == 'healthy':
                status = HealthStatus.HEALTHY
            elif overall_status == 'degraded':
                status = HealthStatus.DEGRADED
            else:
                status = HealthStatus.UNHEALTHY
            
            # Get cache stats for details
            cache_stats = self.cache_orchestrator.get_unified_cache_stats()
            
            return ComponentHealth(
                component_name="cache_orchestrator",
                status=status,
                last_check=datetime.now(),
                details={
                    'overall_hit_rate': cache_stats.get('overall_hit_rate', 0),
                    'cache_systems': len(health_status.get('cache_systems', {})),
                    'warming_tasks_completed': cache_stats.get('performance_metrics', {}).get('warming_tasks_completed', 0)
                }
            )
        except Exception as e:
            return ComponentHealth(
                component_name="cache_orchestrator",
                status=HealthStatus.UNKNOWN,
                last_check=datetime.now(),
                error=str(e)
            )
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("Shutting down Auriel AI...")
        
        # Save state
        if self.state_manager:
            self.state_manager.save_state()
        
        # Stop monitoring
        if self.health_checker:
            self.health_checker.stop_monitoring()
        if self.process_monitor:
            self.process_monitor.stop()
        if self.process_manager:
            self.process_manager.stop_monitoring()
        
        # Stop autosave
        if self.state_manager:
            self.state_manager.stop_autosave()
        
        # Save pattern cache
        if self.pattern_cache:
            self.pattern_cache.save_persistent_cache()
        
        # Stop cache orchestrator
        if self.cache_orchestrator:
            self.cache_orchestrator.stop_warming_system()
            self.cache_orchestrator.cleanup()
        
        # Clean up resources
        if self.process_manager:
            self.process_manager.cleanup()
        if self.model_loader:
            self.model_loader.cleanup()
        
        logger.info("Shutdown complete")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current system status"""
        status = {
            'startup_complete': self.startup_complete,
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds() if self.start_time else 0,
            'components': self.components_initialized,
            'health': None,
            'resources': None
        }
        
        if self.health_checker:
            health = self.health_checker.get_health_report()
            if health:
                status['health'] = health.to_dict()
        
        if self.process_manager:
            status['resources'] = self.process_manager.get_resource_usage()
        
        return status


async def main():
    """Main entry point for standalone startup"""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create and run orchestrator
    orchestrator = StartupOrchestrator()
    
    try:
        # Execute startup
        success = await orchestrator.startup()
        
        if success:
            logger.info("\nAuriel AI is ready!")
            logger.info("Press Ctrl+C to shutdown...")
            
            # Keep running until interrupted
            try:
                while True:
                    await asyncio.sleep(1)
            except KeyboardInterrupt:
                logger.info("\nShutdown requested...")
        else:
            logger.error("Startup failed!")
            sys.exit(1)
            
    finally:
        # Ensure clean shutdown
        await orchestrator.shutdown()


if __name__ == "__main__":
    asyncio.run(main())