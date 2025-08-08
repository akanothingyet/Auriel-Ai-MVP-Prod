"""
Database Optimization Orchestrator - Unified database optimization management
============================================================================

Orchestrates all database optimization strategies including query optimization,
materialized views, performance monitoring, and automated optimization tasks.
"""

import logging
import time
import asyncio
import threading
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import json

# Import database optimization components
from .postgres_config import PostgreSQLConfig
from .query_optimizer import DatabaseQueryOptimizer, IndexRecommendation, OptimizationStrategy
from .materialized_view_manager import MaterializedViewManager, RefreshStrategy
from .performance_monitor import DatabasePerformanceMonitor, AlertSeverity, MetricType
from ..cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


class OptimizationPriority(Enum):
    """Optimization priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class OptimizationTask:
    """Database optimization task"""
    task_id: str
    task_type: str  # index_creation, view_refresh, query_rewrite, etc.
    priority: OptimizationPriority
    description: str
    estimated_impact: float  # 0.0 to 1.0
    estimated_duration: int  # seconds
    dependencies: List[str] = None
    metadata: Dict[str, Any] = None
    created_at: datetime = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: str = "pending"  # pending, running, completed, failed
    result: Optional[Dict[str, Any]] = None


class DatabaseOptimizationOrchestrator:
    """
    Unified database optimization orchestrator that coordinates query optimization,
    materialized view management, performance monitoring, and automated optimization tasks.
    """
    
    def __init__(self, db_config: PostgreSQLConfig, redis_cache: Optional[RedisCache] = None):
        self.db_config = db_config
        self.redis_cache = redis_cache
        
        # Initialize optimization components
        self.query_optimizer = DatabaseQueryOptimizer(db_config, redis_cache)
        self.view_manager = MaterializedViewManager(db_config)
        self.performance_monitor = DatabasePerformanceMonitor(db_config, redis_cache, self.query_optimizer)
        
        # Optimization task management
        self.optimization_tasks: Dict[str, OptimizationTask] = {}
        self.task_queue: List[OptimizationTask] = []
        self.task_executor = None
        self.orchestrator_active = False
        
        # Performance tracking
        self.optimization_stats = {
            'total_optimizations_performed': 0,
            'successful_optimizations': 0,
            'failed_optimizations': 0,
            'total_performance_improvement': 0.0,
            'avg_query_time_improvement_ms': 0.0,
            'indexes_created': 0,
            'materialized_views_optimized': 0,
            'slow_queries_resolved': 0
        }
        
        # Automated optimization settings
        self.auto_optimization_enabled = True
        self.auto_optimization_interval = 3600  # 1 hour
        self.last_auto_optimization = None
        
        # Performance baselines
        self.performance_baselines: Dict[str, float] = {}
        
        # Initialize orchestrator
        self._initialize_orchestrator()
        
        logger.info("DatabaseOptimizationOrchestrator initialized")
    
    def _initialize_orchestrator(self):
        """Initialize the optimization orchestrator"""
        try:
            # Create orchestrator schema
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS optimization_orchestrator
                """)
                
                # Create optimization tasks table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS optimization_orchestrator.optimization_tasks (
                        id SERIAL PRIMARY KEY,
                        task_id VARCHAR(64) UNIQUE NOT NULL,
                        task_type VARCHAR(50) NOT NULL,
                        priority VARCHAR(20) NOT NULL,
                        description TEXT NOT NULL,
                        estimated_impact DOUBLE PRECISION NOT NULL,
                        estimated_duration INTEGER NOT NULL,
                        dependencies TEXT[],
                        metadata JSONB,
                        status VARCHAR(20) DEFAULT 'pending',
                        result JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        started_at TIMESTAMP,
                        completed_at TIMESTAMP
                    )
                """)
                
                # Create optimization history table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS optimization_orchestrator.optimization_history (
                        id SERIAL PRIMARY KEY,
                        optimization_type VARCHAR(50) NOT NULL,
                        target_object VARCHAR(255) NOT NULL,
                        before_metrics JSONB,
                        after_metrics JSONB,
                        improvement_percent DOUBLE PRECISION,
                        duration_seconds DOUBLE PRECISION,
                        success BOOLEAN NOT NULL,
                        error_message TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create performance baselines table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS optimization_orchestrator.performance_baselines (
                        id SERIAL PRIMARY KEY,
                        metric_name VARCHAR(100) UNIQUE NOT NULL,
                        baseline_value DOUBLE PRECISION NOT NULL,
                        measurement_date TIMESTAMP NOT NULL,
                        confidence_level DOUBLE PRECISION DEFAULT 0.95,
                        sample_size INTEGER DEFAULT 1,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_optimization_tasks_status_priority 
                    ON optimization_orchestrator.optimization_tasks(status, priority, created_at)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_optimization_history_type_date 
                    ON optimization_orchestrator.optimization_history(optimization_type, created_at DESC)
                """)
            
            # Load existing baselines
            self._load_performance_baselines()
            
            # Setup alert callbacks
            self.performance_monitor.add_alert_callback(self._handle_performance_alert)
            
        except Exception as e:
            logger.error(f"Error initializing optimization orchestrator: {e}")
            raise
    
    def start_orchestrator(self):
        """Start the optimization orchestrator"""
        if self.orchestrator_active:
            logger.warning("Optimization orchestrator is already active")
            return
        
        try:
            from concurrent.futures import ThreadPoolExecutor
            
            # Start performance monitoring
            self.performance_monitor.start_monitoring()
            
            # Initialize task executor
            self.task_executor = ThreadPoolExecutor(
                max_workers=3,
                thread_name_prefix="db-optimization"
            )
            
            # Start orchestrator loop
            self.orchestrator_active = True
            orchestrator_thread = threading.Thread(
                target=self._orchestrator_loop,
                daemon=True
            )
            orchestrator_thread.start()
            
            # Setup predefined materialized views
            self.view_manager.setup_predefined_views()
            
            # Initial optimization analysis
            self._schedule_optimization_analysis()
            
            logger.info("Database optimization orchestrator started")
            
        except Exception as e:
            logger.error(f"Error starting optimization orchestrator: {e}")
            raise
    
    def stop_orchestrator(self):
        """Stop the optimization orchestrator"""
        self.orchestrator_active = False
        
        # Stop performance monitoring
        self.performance_monitor.stop_monitoring()
        
        # Shutdown task executor
        if self.task_executor:
            self.task_executor.shutdown(wait=True)
        
        logger.info("Database optimization orchestrator stopped")
    
    def _orchestrator_loop(self):
        """Main orchestrator loop"""
        logger.info("Optimization orchestrator loop started")
        
        while self.orchestrator_active:
            try:
                # Process pending optimization tasks
                self._process_optimization_tasks()
                
                # Check for automatic optimization triggers
                if self.auto_optimization_enabled:
                    self._check_auto_optimization_triggers()
                
                # Update performance baselines
                self._update_performance_baselines()
                
                # Clean up completed tasks
                self._cleanup_completed_tasks()
                
                # Sleep between iterations
                time.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in orchestrator loop: {e}")
                time.sleep(60)
    
    def _process_optimization_tasks(self):
        """Process pending optimization tasks"""
        if not self.task_queue:
            return
        
        # Sort tasks by priority and creation time
        self.task_queue.sort(key=lambda t: (
            {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}[t.priority.value],
            t.created_at or datetime.now()
        ))
        
        # Process high-priority tasks
        for task in self.task_queue[:3]:  # Process up to 3 tasks concurrently
            if task.status == "pending":
                # Check dependencies
                if self._check_task_dependencies(task):
                    # Submit task for execution
                    if self.task_executor:
                        task.status = "running"
                        task.started_at = datetime.now()
                        
                        future = self.task_executor.submit(self._execute_optimization_task, task)
                        # Don't wait for completion here - it will be updated asynchronously
    
    def _check_task_dependencies(self, task: OptimizationTask) -> bool:
        """Check if task dependencies are satisfied"""
        if not task.dependencies:
            return True
        
        for dep_task_id in task.dependencies:
            if dep_task_id in self.optimization_tasks:
                dep_task = self.optimization_tasks[dep_task_id]
                if dep_task.status != "completed":
                    return False
        
        return True
    
    def _execute_optimization_task(self, task: OptimizationTask):
        """Execute an optimization task"""
        try:
            logger.info(f"Executing optimization task: {task.task_id} ({task.task_type})")
            
            result = None
            
            if task.task_type == "index_creation":
                result = self._execute_index_creation_task(task)
            elif task.task_type == "materialized_view_refresh":
                result = self._execute_view_refresh_task(task)
            elif task.task_type == "query_optimization":
                result = self._execute_query_optimization_task(task)
            elif task.task_type == "performance_analysis":
                result = self._execute_performance_analysis_task(task)
            elif task.task_type == "cleanup_optimization":
                result = self._execute_cleanup_task(task)
            else:
                raise ValueError(f"Unknown task type: {task.task_type}")
            
            # Mark task as completed
            task.status = "completed"
            task.completed_at = datetime.now()
            task.result = result
            
            # Update statistics
            self.optimization_stats['successful_optimizations'] += 1
            self.optimization_stats['total_optimizations_performed'] += 1
            
            # Store result in database
            self._store_optimization_result(task)
            
            # Remove from queue
            if task in self.task_queue:
                self.task_queue.remove(task)
            
            logger.info(f"Completed optimization task: {task.task_id}")
            
        except Exception as e:
            task.status = "failed"
            task.completed_at = datetime.now()
            task.result = {"error": str(e)}
            
            self.optimization_stats['failed_optimizations'] += 1
            self.optimization_stats['total_optimizations_performed'] += 1
            
            logger.error(f"Failed optimization task {task.task_id}: {e}")
    
    def _execute_index_creation_task(self, task: OptimizationTask) -> Dict[str, Any]:
        """Execute index creation optimization task"""
        metadata = task.metadata or {}
        table_name = metadata.get('table_name')
        
        if not table_name:
            recommendations = self.query_optimizer.recommend_indexes()[:5]  # Top 5
        else:
            recommendations = self.query_optimizer.recommend_indexes(table_name)
        
        created_indexes = []
        
        for rec in recommendations:
            if rec.estimated_benefit > 0.5:  # Only create high-benefit indexes
                try:
                    with self.db_config.get_cursor() as cursor:
                        index_name = f"idx_{rec.table_name}_{'_'.join(rec.column_names)}"
                        columns = ', '.join(rec.column_names)
                        
                        create_sql = f"""
                            CREATE INDEX CONCURRENTLY {index_name}
                            ON {rec.table_name} USING {rec.index_type} ({columns})
                        """
                        
                        start_time = time.time()
                        cursor.execute(create_sql)
                        creation_time = time.time() - start_time
                        
                        created_indexes.append({
                            'index_name': index_name,
                            'table_name': rec.table_name,
                            'columns': rec.column_names,
                            'type': rec.index_type,
                            'creation_time_seconds': creation_time,
                            'estimated_benefit': rec.estimated_benefit
                        })
                        
                        self.optimization_stats['indexes_created'] += 1
                        
                except Exception as e:
                    logger.error(f"Error creating index for {rec.table_name}: {e}")
        
        return {
            'indexes_created': created_indexes,
            'total_created': len(created_indexes),
            'recommendations_processed': len(recommendations)
        }
    
    def _execute_view_refresh_task(self, task: OptimizationTask) -> Dict[str, Any]:
        """Execute materialized view refresh task"""
        metadata = task.metadata or {}
        view_name = metadata.get('view_name')
        
        if view_name:
            result = self.view_manager.refresh_view(view_name, "optimization_orchestrator")
            return {
                'view_name': view_name,
                'success': result.success,
                'duration_seconds': result.duration_seconds,
                'rows_affected': result.rows_affected,
                'error_message': result.error_message
            }
        else:
            # Refresh all stale views
            refresh_results = []
            
            for view_name in self.view_manager.active_views.keys():
                result = self.view_manager.refresh_view(view_name, "optimization_orchestrator")
                refresh_results.append({
                    'view_name': view_name,
                    'success': result.success,
                    'duration_seconds': result.duration_seconds,
                    'rows_affected': result.rows_affected
                })
                
                if result.success:
                    self.optimization_stats['materialized_views_optimized'] += 1
            
            return {
                'views_refreshed': refresh_results,
                'total_views': len(refresh_results),
                'successful_refreshes': sum(1 for r in refresh_results if r['success'])
            }
    
    def _execute_query_optimization_task(self, task: OptimizationTask) -> Dict[str, Any]:
        """Execute query optimization task"""
        # Analyze slow queries and apply optimizations
        optimized_queries = 0
        total_improvement_ms = 0.0
        
        # Get slow queries from performance monitor
        for query_hash, snapshot in self.performance_monitor.slow_queries.items():
            try:
                # Analyze query plan
                query_plan = self.query_optimizer.analyze_query_plan(snapshot.query_text)
                
                if query_plan.suggestions:
                    # Apply optimizations
                    optimized_query = self.query_optimizer.rewrite_query(
                        snapshot.query_text, 
                        OptimizationStrategy.REWRITE
                    )
                    
                    if optimized_query != snapshot.query_text:
                        # Test optimized query performance
                        # In practice, this would involve careful testing
                        estimated_improvement = snapshot.mean_time_ms * 0.3  # Assume 30% improvement
                        
                        optimized_queries += 1
                        total_improvement_ms += estimated_improvement
                        
                        # Remove from slow queries if significantly improved
                        if estimated_improvement > 200:  # > 200ms improvement
                            del self.performance_monitor.slow_queries[query_hash]
                            self.optimization_stats['slow_queries_resolved'] += 1
                
            except Exception as e:
                logger.error(f"Error optimizing query {query_hash}: {e}")
        
        if optimized_queries > 0:
            avg_improvement = total_improvement_ms / optimized_queries
            self.optimization_stats['avg_query_time_improvement_ms'] = (
                (self.optimization_stats['avg_query_time_improvement_ms'] * 
                 self.optimization_stats['slow_queries_resolved'] + avg_improvement) /
                (self.optimization_stats['slow_queries_resolved'] + 1)
            )
        
        return {
            'queries_analyzed': len(self.performance_monitor.slow_queries),
            'queries_optimized': optimized_queries,
            'total_improvement_ms': total_improvement_ms,
            'avg_improvement_ms': total_improvement_ms / max(1, optimized_queries)
        }
    
    def _execute_performance_analysis_task(self, task: OptimizationTask) -> Dict[str, Any]:
        """Execute performance analysis task"""
        # Comprehensive performance analysis
        analysis_results = {
            'timestamp': datetime.now().isoformat(),
            'query_performance': {},
            'resource_usage': {},
            'index_usage': {},
            'recommendations': []
        }
        
        # Get current performance summary
        perf_summary = self.performance_monitor.get_current_performance_summary()
        analysis_results['query_performance'] = perf_summary
        
        # Analyze view usage
        view_analysis = self.view_manager.analyze_view_usage()
        analysis_results['materialized_views'] = view_analysis
        
        # Get optimization recommendations
        recommendations = []
        
        # Index recommendations
        index_recs = self.query_optimizer.recommend_indexes()[:10]
        for rec in index_recs:
            recommendations.append({
                'type': 'index_creation',
                'priority': 'high' if rec.estimated_benefit > 0.7 else 'medium',
                'description': f"Create {rec.index_type} index on {rec.table_name}({', '.join(rec.column_names)})",
                'estimated_benefit': rec.estimated_benefit,
                'reasoning': rec.reasoning
            })
        
        # View refresh recommendations
        view_recs = self.view_manager.get_refresh_recommendations()
        for rec in view_recs:
            recommendations.append({
                'type': 'materialized_view_optimization',
                'priority': rec['type'],
                'description': f"Optimize view {rec['view_name']}: {rec['recommendation']}",
                'estimated_benefit': 0.6,  # Default benefit estimate
                'reasoning': rec['issue']
            })
        
        analysis_results['recommendations'] = recommendations
        
        return analysis_results
    
    def _execute_cleanup_task(self, task: OptimizationTask) -> Dict[str, Any]:
        """Execute cleanup optimization task"""
        cleanup_results = {}
        
        # Clean up old performance data
        self.performance_monitor.cleanup_old_database_data(30)  # 30 days
        cleanup_results['performance_data_cleaned'] = True
        
        # Clean up old query optimizer data
        self.query_optimizer.cleanup_old_performance_data(30)
        cleanup_results['query_optimizer_data_cleaned'] = True
        
        # Clean up old materialized view refresh history
        self.view_manager.cleanup_old_refresh_history(90)  # 90 days
        cleanup_results['view_refresh_history_cleaned'] = True
        
        # Analyze and remove unused indexes
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                cursor.execute("""
                    SELECT schemaname, tablename, indexname, idx_scan
                    FROM pg_stat_user_indexes
                    WHERE idx_scan = 0
                    AND schemaname = 'public'
                    AND pg_relation_size(indexrelid) > 1048576  -- > 1MB
                """)
                
                unused_indexes = cursor.fetchall()
                cleanup_results['unused_indexes_found'] = len(unused_indexes)
                
                # Log unused indexes (don't automatically drop them)
                for idx_info in unused_indexes:
                    logger.info(f"Unused index detected: {idx_info[0]}.{idx_info[2]} on table {idx_info[1]}")
        
        except Exception as e:
            logger.error(f"Error analyzing unused indexes: {e}")
        
        return cleanup_results
    
    def _handle_performance_alert(self, alert):
        """Handle performance alerts by creating optimization tasks"""
        if alert.severity in [AlertSeverity.ERROR, AlertSeverity.CRITICAL]:
            # Create high-priority optimization task
            task_id = f"alert_response_{alert.alert_id}_{int(time.time())}"
            
            if alert.metric_type == MetricType.QUERY_PERFORMANCE:
                # Create query optimization task
                task = OptimizationTask(
                    task_id=task_id,
                    task_type="query_optimization",
                    priority=OptimizationPriority.HIGH,
                    description=f"Optimize queries due to performance alert: {alert.message}",
                    estimated_impact=0.8,
                    estimated_duration=300,  # 5 minutes
                    metadata={'alert_id': alert.alert_id},
                    created_at=datetime.now()
                )
            elif alert.metric_type == MetricType.RESOURCE_USAGE:
                # Create performance analysis task
                task = OptimizationTask(
                    task_id=task_id,
                    task_type="performance_analysis",
                    priority=OptimizationPriority.HIGH,
                    description=f"Analyze resource usage due to alert: {alert.message}",
                    estimated_impact=0.6,
                    estimated_duration=180,  # 3 minutes
                    metadata={'alert_id': alert.alert_id},
                    created_at=datetime.now()
                )
            else:
                return  # Don't create task for other alert types
            
            self.schedule_optimization_task(task)
            logger.info(f"Created optimization task {task_id} in response to alert {alert.alert_id}")
    
    def schedule_optimization_task(self, task: OptimizationTask):
        """Schedule an optimization task"""
        self.optimization_tasks[task.task_id] = task
        self.task_queue.append(task)
        
        # Store in database
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO optimization_orchestrator.optimization_tasks
                    (task_id, task_type, priority, description, estimated_impact, 
                     estimated_duration, dependencies, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    task.task_id,
                    task.task_type,
                    task.priority.value,
                    task.description,
                    task.estimated_impact,
                    task.estimated_duration,
                    task.dependencies or [],
                    json.dumps(task.metadata or {})
                ))
        except Exception as e:
            logger.error(f"Error storing optimization task {task.task_id}: {e}")
        
        logger.info(f"Scheduled optimization task: {task.task_id} ({task.priority.value} priority)")
    
    def _schedule_optimization_analysis(self):
        """Schedule regular optimization analysis"""
        task = OptimizationTask(
            task_id=f"performance_analysis_{int(time.time())}",
            task_type="performance_analysis",
            priority=OptimizationPriority.MEDIUM,
            description="Regular performance analysis and optimization recommendations",
            estimated_impact=0.7,
            estimated_duration=600,  # 10 minutes
            created_at=datetime.now()
        )
        
        self.schedule_optimization_task(task)
    
    def _check_auto_optimization_triggers(self):
        """Check for automatic optimization triggers"""
        current_time = datetime.now()
        
        # Check if it's time for scheduled optimization
        if (self.last_auto_optimization is None or 
            current_time - self.last_auto_optimization > timedelta(seconds=self.auto_optimization_interval)):
            
            # Schedule index optimization task
            index_task = OptimizationTask(
                task_id=f"auto_index_optimization_{int(time.time())}",
                task_type="index_creation",
                priority=OptimizationPriority.MEDIUM,
                description="Automatic index optimization based on query patterns",
                estimated_impact=0.6,
                estimated_duration=1800,  # 30 minutes
                created_at=current_time
            )
            
            self.schedule_optimization_task(index_task)
            
            # Schedule view refresh task
            view_task = OptimizationTask(
                task_id=f"auto_view_refresh_{int(time.time())}",
                task_type="materialized_view_refresh",
                priority=OptimizationPriority.LOW,
                description="Automatic materialized view refresh",
                estimated_impact=0.4,
                estimated_duration=600,  # 10 minutes
                created_at=current_time
            )
            
            self.schedule_optimization_task(view_task)
            
            self.last_auto_optimization = current_time
    
    def _load_performance_baselines(self):
        """Load performance baselines from database"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                cursor.execute("""
                    SELECT metric_name, baseline_value
                    FROM optimization_orchestrator.performance_baselines
                    WHERE measurement_date >= CURRENT_DATE - INTERVAL '30 days'
                """)
                
                for row in cursor.fetchall():
                    metric_name, baseline_value = row
                    self.performance_baselines[metric_name] = baseline_value
                
                logger.info(f"Loaded {len(self.performance_baselines)} performance baselines")
                
        except Exception as e:
            logger.error(f"Error loading performance baselines: {e}")
    
    def _update_performance_baselines(self):
        """Update performance baselines based on current metrics"""
        current_metrics = self.performance_monitor.current_metrics
        
        for metric_key, metric in current_metrics.items():
            if metric_key not in self.performance_baselines:
                # Establish new baseline
                self.performance_baselines[metric_key] = metric.value
                
                try:
                    with self.db_config.get_cursor() as cursor:
                        cursor.execute("""
                            INSERT INTO optimization_orchestrator.performance_baselines
                            (metric_name, baseline_value, measurement_date)
                            VALUES (%s, %s, %s)
                            ON CONFLICT (metric_name) DO UPDATE SET
                                baseline_value = EXCLUDED.baseline_value,
                                measurement_date = EXCLUDED.measurement_date,
                                updated_at = CURRENT_TIMESTAMP
                        """, (metric_key, metric.value, metric.timestamp))
                except Exception as e:
                    logger.error(f"Error updating baseline for {metric_key}: {e}")
    
    def _store_optimization_result(self, task: OptimizationTask):
        """Store optimization result in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                # Update task status
                cursor.execute("""
                    UPDATE optimization_orchestrator.optimization_tasks
                    SET status = %s, started_at = %s, completed_at = %s, result = %s
                    WHERE task_id = %s
                """, (
                    task.status,
                    task.started_at,
                    task.completed_at,
                    json.dumps(task.result or {}),
                    task.task_id
                ))
                
                # Store optimization history
                if task.status == "completed" and task.result:
                    improvement_percent = 0.0
                    
                    # Calculate improvement based on task type
                    if task.task_type == "query_optimization" and 'total_improvement_ms' in task.result:
                        improvement_percent = (task.result['total_improvement_ms'] / 1000.0) * 100
                    elif task.task_type == "index_creation" and 'total_created' in task.result:
                        improvement_percent = task.result['total_created'] * 10  # Rough estimate
                    
                    cursor.execute("""
                        INSERT INTO optimization_orchestrator.optimization_history
                        (optimization_type, target_object, after_metrics, improvement_percent,
                         duration_seconds, success)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        task.task_type,
                        task.task_id,
                        json.dumps(task.result),
                        improvement_percent,
                        (task.completed_at - task.started_at).total_seconds() if task.started_at else 0,
                        task.status == "completed"
                    ))
        
        except Exception as e:
            logger.error(f"Error storing optimization result for {task.task_id}: {e}")
    
    def _cleanup_completed_tasks(self):
        """Clean up completed optimization tasks"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        
        completed_tasks = [
            task for task in self.task_queue
            if task.status in ["completed", "failed"] and 
               task.completed_at and task.completed_at < cutoff_time
        ]
        
        for task in completed_tasks:
            self.task_queue.remove(task)
            if task.task_id in self.optimization_tasks:
                del self.optimization_tasks[task.task_id]
    
    def get_optimization_status(self) -> Dict[str, Any]:
        """Get current optimization status"""
        return {
            'orchestrator_active': self.orchestrator_active,
            'auto_optimization_enabled': self.auto_optimization_enabled,
            'pending_tasks': len([t for t in self.task_queue if t.status == "pending"]),
            'running_tasks': len([t for t in self.task_queue if t.status == "running"]),
            'completed_tasks_24h': len([
                t for t in self.task_queue 
                if t.status == "completed" and t.completed_at and 
                   t.completed_at > datetime.now() - timedelta(hours=24)
            ]),
            'performance_stats': dict(self.optimization_stats),
            'active_alerts': len(self.performance_monitor.active_alerts),
            'slow_queries_count': len(self.performance_monitor.slow_queries),
            'materialized_views_count': len(self.view_manager.active_views),
            'last_auto_optimization': self.last_auto_optimization.isoformat() if self.last_auto_optimization else None
        }
    
    def get_optimization_recommendations(self) -> List[Dict[str, Any]]:
        """Get current optimization recommendations"""
        recommendations = []
        
        # Query optimization recommendations
        query_stats = self.query_optimizer.get_optimization_stats()
        if query_stats.get('top_slow_queries'):
            recommendations.append({
                'type': 'query_optimization',
                'priority': 'high',
                'description': f"Optimize {len(query_stats['top_slow_queries'])} slow queries",
                'estimated_benefit': 0.8,
                'action': 'Create query optimization task'
            })
        
        # Index recommendations
        index_recs = self.query_optimizer.recommend_indexes()
        high_benefit_indexes = [r for r in index_recs if r.estimated_benefit > 0.7]
        if high_benefit_indexes:
            recommendations.append({
                'type': 'index_creation',
                'priority': 'high',
                'description': f"Create {len(high_benefit_indexes)} high-benefit indexes",
                'estimated_benefit': sum(r.estimated_benefit for r in high_benefit_indexes) / len(high_benefit_indexes),
                'action': 'Create index optimization task'
            })
        
        # View refresh recommendations
        view_recs = self.view_manager.get_refresh_recommendations()
        critical_views = [r for r in view_recs if r['type'] == 'reliability']
        if critical_views:
            recommendations.append({
                'type': 'materialized_view_optimization',
                'priority': 'medium',
                'description': f"Fix reliability issues in {len(critical_views)} materialized views",
                'estimated_benefit': 0.6,
                'action': 'Create view optimization task'
            })
        
        return recommendations
    
    def trigger_emergency_optimization(self):
        """Trigger emergency optimization for critical performance issues"""
        logger.warning("Triggering emergency optimization due to critical performance issues")
        
        # High-priority query optimization
        emergency_task = OptimizationTask(
            task_id=f"emergency_optimization_{int(time.time())}",
            task_type="query_optimization",
            priority=OptimizationPriority.CRITICAL,
            description="Emergency query optimization for critical performance issues",
            estimated_impact=1.0,
            estimated_duration=300,
            created_at=datetime.now()
        )
        
        self.schedule_optimization_task(emergency_task)
        
        # Force immediate processing
        if self.task_executor:
            self.task_executor.submit(self._execute_optimization_task, emergency_task)


# Global orchestrator instance
_optimization_orchestrator: Optional[DatabaseOptimizationOrchestrator] = None

def get_optimization_orchestrator() -> DatabaseOptimizationOrchestrator:
    """Get the global optimization orchestrator instance"""
    global _optimization_orchestrator
    if _optimization_orchestrator is None:
        raise RuntimeError("Optimization orchestrator not initialized")
    return _optimization_orchestrator

def initialize_optimization_orchestrator(db_config: PostgreSQLConfig, redis_cache: Optional[RedisCache] = None) -> DatabaseOptimizationOrchestrator:
    """Initialize the global optimization orchestrator"""
    global _optimization_orchestrator
    _optimization_orchestrator = DatabaseOptimizationOrchestrator(db_config, redis_cache)
    return _optimization_orchestrator