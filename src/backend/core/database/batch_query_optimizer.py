"""
Batch Query Optimizer for PostgreSQL
====================================

Advanced database query optimization system specifically designed for concurrent
batch video processing with intelligent query planning and performance monitoring.
"""

import asyncio
import asyncpg
import logging
import time
import yaml
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import threading
from datetime import datetime, timedelta
import json

from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AISystemType


logger = logging.getLogger(__name__)


@dataclass
class QueryMetrics:
    """Query performance metrics."""
    query_name: str
    execution_count: int = 0
    total_execution_time: float = 0.0
    average_execution_time: float = 0.0
    min_execution_time: float = float('inf')
    max_execution_time: float = 0.0
    error_count: int = 0
    last_execution: Optional[datetime] = None
    
    def update(self, execution_time: float, error: bool = False):
        """Update metrics with new execution data."""
        self.execution_count += 1
        self.total_execution_time += execution_time
        self.average_execution_time = self.total_execution_time / self.execution_count
        self.min_execution_time = min(self.min_execution_time, execution_time)
        self.max_execution_time = max(self.max_execution_time, execution_time)
        self.last_execution = datetime.now()
        
        if error:
            self.error_count += 1


class ConnectionPoolManager:
    """Advanced connection pool management for batch processing."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.connection_pools: Dict[str, asyncpg.Pool] = {}
        self.pool_stats = defaultdict(lambda: {
            'active_connections': 0,
            'total_queries': 0,
            'failed_queries': 0,
            'average_response_time': 0.0
        })
        
    async def initialize_pools(self, database_url: str):
        """Initialize connection pools for different operation types."""
        pool_config = self.config.get('connection', {}).get('pooling', {})
        
        # Main pool for general operations
        self.connection_pools['main'] = await asyncpg.create_pool(
            database_url,
            min_size=pool_config.get('pool_size', 20),
            max_size=pool_config.get('pool_size', 20) + pool_config.get('max_overflow', 10),
            command_timeout=pool_config.get('pool_timeout', 30),
            max_inactive_connection_lifetime=pool_config.get('pool_recycle', 3600)
        )
        
        # Dedicated pool for high-frequency operations (progress updates)
        self.connection_pools['high_frequency'] = await asyncpg.create_pool(
            database_url,
            min_size=10,
            max_size=20,
            command_timeout=10  # Shorter timeout for frequent operations
        )
        
        # Dedicated pool for long-running operations (analysis queries)
        self.connection_pools['long_running'] = await asyncpg.create_pool(
            database_url,
            min_size=5,
            max_size=15,
            command_timeout=300  # 5 minutes for complex queries
        )
        
        logger.info("Database connection pools initialized")
    
    @asynccontextmanager
    async def get_connection(self, pool_type: str = 'main'):
        """Get a connection from the specified pool."""
        if pool_type not in self.connection_pools:
            pool_type = 'main'
        
        pool = self.connection_pools[pool_type]
        
        async with pool.acquire() as connection:
            self.pool_stats[pool_type]['active_connections'] += 1
            try:
                yield connection
            finally:
                self.pool_stats[pool_type]['active_connections'] -= 1
    
    async def close_pools(self):
        """Close all connection pools."""
        for pool in self.connection_pools.values():
            await pool.close()
        logger.info("Database connection pools closed")


class PreparedStatementManager:
    """Manages prepared statements for optimal query performance."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.prepared_statements: Dict[str, str] = {}
        self.statement_cache = {}
        self._load_prepared_statements()
    
    def _load_prepared_statements(self):
        """Load prepared statements from configuration."""
        prep_config = self.config.get('query_optimization', {}).get('prepared_statements', {})
        
        if not prep_config.get('enabled', True):
            return
        
        # Load batch processing queries
        batch_queries = prep_config.get('batch_queries', {})
        for query_name, query_sql in batch_queries.items():
            self.prepared_statements[f"batch_{query_name}"] = query_sql.strip()
        
        # Load AI analysis queries
        ai_queries = prep_config.get('ai_analysis_queries', {})
        for query_name, query_sql in ai_queries.items():
            self.prepared_statements[f"ai_{query_name}"] = query_sql.strip()
        
        # Load monitoring queries
        monitoring_queries = prep_config.get('monitoring_queries', {})
        for query_name, query_sql in monitoring_queries.items():
            self.prepared_statements[f"monitoring_{query_name}"] = query_sql.strip()
        
        logger.info(f"Loaded {len(self.prepared_statements)} prepared statements")
    
    async def prepare_statements(self, connection: asyncpg.Connection):
        """Prepare statements on a connection."""
        for stmt_name, stmt_sql in self.prepared_statements.items():
            try:
                await connection.prepare(stmt_sql)
                logger.debug(f"Prepared statement: {stmt_name}")
            except Exception as e:
                logger.error(f"Failed to prepare statement {stmt_name}: {e}")
    
    def get_statement(self, statement_name: str) -> Optional[str]:
        """Get a prepared statement by name."""
        return self.prepared_statements.get(statement_name)


class BatchQueryOptimizer:
    """
    Advanced query optimizer for batch video processing operations.
    
    Features:
    - Connection pool management with specialized pools
    - Prepared statement optimization
    - Query performance monitoring and analysis
    - Intelligent query routing based on operation type
    - Concurrent query execution with proper isolation
    - Automatic query plan optimization
    """
    
    def __init__(self, config_path: Optional[str] = None, database_url: Optional[str] = None):
        # Load configuration
        if config_path:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        self.database_url = database_url or "postgresql://user:pass@localhost/auriel_ai"
        
        # Initialize components
        self.pool_manager = ConnectionPoolManager(self.config)
        self.statement_manager = PreparedStatementManager(self.config)
        
        # Performance monitoring
        self.query_metrics: Dict[str, QueryMetrics] = {}
        self.performance_history = deque(maxlen=1000)
        self.slow_queries = deque(maxlen=100)
        
        # Query execution tracking
        self.active_queries = {}
        self.query_lock = asyncio.Lock()
        
        # Background monitoring
        self.monitoring_active = False
        self.monitor_task = None
        
        logger.info("Batch Query Optimizer initialized")
    
    def _get_default_config(self) -> Dict:
        """Get default configuration."""
        return {
            'connection': {
                'pooling': {
                    'pool_size': 20,
                    'max_overflow': 10,
                    'pool_timeout': 30
                }
            },
            'query_optimization': {
                'prepared_statements': {'enabled': True}
            },
            'concurrency': {
                'isolation_levels': {
                    'batch_creation': 'read_committed',
                    'progress_updates': 'read_committed',
                    'analysis_results': 'read_committed'
                }
            }
        }
    
    async def initialize(self):
        """Initialize the query optimizer."""
        await self.pool_manager.initialize_pools(self.database_url)
        await self._prepare_all_statements()
        
        # Start monitoring
        self.monitoring_active = True
        self.monitor_task = asyncio.create_task(self._monitoring_loop())
        
        logger.info("Batch Query Optimizer initialization completed")
    
    async def _prepare_all_statements(self):
        """Prepare statements on all connection pools."""
        for pool_name, pool in self.pool_manager.connection_pools.items():
            async with pool.acquire() as connection:
                await self.statement_manager.prepare_statements(connection)
    
    async def _monitoring_loop(self):
        """Background monitoring loop for query performance."""
        while self.monitoring_active:
            try:
                await self._collect_performance_metrics()
                await self._analyze_slow_queries()
                await self._optimize_connection_pools()
                await asyncio.sleep(60)  # Monitor every minute
            except Exception as e:
                logger.error(f"Query monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def create_batch_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create a new batch processing job with optimized query."""
        start_time = time.time()
        
        try:
            async with self.pool_manager.get_connection('main') as connection:
                # Use prepared statement for batch creation
                query = self.statement_manager.get_statement('batch_create_batch_job')
                
                if query:
                    result = await connection.fetchrow(
                        query,
                        job_data['id'],
                        job_data['created_by'],
                        job_data['video_ids'],
                        job_data['ai_systems'],
                        job_data['configuration'],
                        job_data['status'],
                        job_data['created_at'],
                        job_data['updated_at']
                    )
                else:
                    # Fallback to direct query
                    result = await connection.fetchrow("""
                        INSERT INTO batch_processing_jobs (
                            id, created_by, video_ids, ai_systems, configuration,
                            status, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        RETURNING *
                    """, *job_data.values())
                
                execution_time = time.time() - start_time
                self._record_query_metrics('create_batch_job', execution_time)
                
                return dict(result) if result else None
                
        except Exception as e:
            execution_time = time.time() - start_time
            self._record_query_metrics('create_batch_job', execution_time, error=True)
            logger.error(f"Error creating batch job: {e}")
            return None
    
    async def update_batch_progress(self, job_id: str, progress_data: Dict[str, Any]) -> bool:
        """Update batch progress with high-frequency optimized query."""
        start_time = time.time()
        
        try:
            async with self.pool_manager.get_connection('high_frequency') as connection:
                # Use prepared statement for progress updates
                query = self.statement_manager.get_statement('batch_update_batch_progress')
                
                if query:
                    await connection.execute(
                        query,
                        job_id,
                        progress_data.get('progress', 0),
                        progress_data.get('updated_at', datetime.now()),
                        progress_data.get('current_stage', ''),
                        progress_data.get('processed_videos', 0)
                    )
                else:
                    await connection.execute("""
                        UPDATE batch_processing_jobs 
                        SET progress = $2, updated_at = $3, 
                            current_stage = $4, processed_videos = $5
                        WHERE id = $1
                    """, job_id, progress_data['progress'], progress_data['updated_at'],
                        progress_data.get('current_stage', ''), progress_data.get('processed_videos', 0))
                
                execution_time = time.time() - start_time
                self._record_query_metrics('update_batch_progress', execution_time)
                
                return True
                
        except Exception as e:
            execution_time = time.time() - start_time
            self._record_query_metrics('update_batch_progress', execution_time, error=True)
            logger.error(f"Error updating batch progress: {e}")
            return False
    
    async def get_batch_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive batch status with optimized joins."""
        start_time = time.time()
        
        try:
            async with self.pool_manager.get_connection('main') as connection:
                query = self.statement_manager.get_statement('batch_get_batch_status')
                
                if query:
                    result = await connection.fetchrow(query, job_id)
                else:
                    result = await connection.fetchrow("""
                        SELECT bpj.*, 
                               COUNT(vpj.id) as total_videos,
                               COUNT(CASE WHEN vpj.status = 'completed' THEN 1 END) as completed_videos,
                               COUNT(CASE WHEN vpj.status = 'failed' THEN 1 END) as failed_videos
                        FROM batch_processing_jobs bpj
                        LEFT JOIN video_processing_jobs vpj ON vpj.batch_id = bpj.id
                        WHERE bpj.id = $1
                        GROUP BY bpj.id
                    """, job_id)
                
                execution_time = time.time() - start_time
                self._record_query_metrics('get_batch_status', execution_time)
                
                return dict(result) if result else None
                
        except Exception as e:
            execution_time = time.time() - start_time
            self._record_query_metrics('get_batch_status', execution_time, error=True)
            logger.error(f"Error getting batch status: {e}")
            return None
    
    async def get_video_processing_queue(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get video processing queue with priority ordering."""
        start_time = time.time()
        
        try:
            async with self.pool_manager.get_connection('main') as connection:
                query = self.statement_manager.get_statement('batch_get_video_processing_queue')
                
                if query:
                    results = await connection.fetch(query, limit)
                else:
                    results = await connection.fetch("""
                        SELECT vpj.*, bpj.priority
                        FROM video_processing_jobs vpj
                        JOIN batch_processing_jobs bpj ON bpj.id = vpj.batch_id
                        WHERE vpj.status = 'pending'
                        ORDER BY bpj.priority DESC, vpj.created_at ASC
                        LIMIT $1
                    """, limit)
                
                execution_time = time.time() - start_time
                self._record_query_metrics('get_video_processing_queue', execution_time)
                
                return [dict(row) for row in results]
                
        except Exception as e:
            execution_time = time.time() - start_time
            self._record_query_metrics('get_video_processing_queue', execution_time, error=True)
            logger.error(f"Error getting video processing queue: {e}")
            return []
    
    async def batch_insert_analysis_results(self, analysis_batch: List[Dict[str, Any]]) -> bool:
        """Bulk insert analysis results with conflict resolution."""
        start_time = time.time()
        
        try:
            async with self.pool_manager.get_connection('main') as connection:
                # Use transaction for bulk insert
                async with connection.transaction():
                    query = self.statement_manager.get_statement('ai_batch_insert_analysis')
                    
                    if query:
                        # Prepare data for bulk insert
                        for analysis in analysis_batch:
                            await connection.execute(
                                query,
                                analysis['video_id'],
                                analysis['ai_system'],
                                analysis['analysis_results'],
                                analysis['confidence_score'],
                                analysis['processing_time'],
                                analysis['batch_id'],
                                analysis['created_at']
                            )
                    else:
                        # Fallback bulk insert
                        await connection.executemany("""
                            INSERT INTO video_analysis_results (
                                video_id, ai_system, analysis_results, confidence_score,
                                processing_time, batch_id, created_at
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                            ON CONFLICT (video_id, ai_system) 
                            DO UPDATE SET 
                                analysis_results = EXCLUDED.analysis_results,
                                confidence_score = EXCLUDED.confidence_score,
                                processing_time = EXCLUDED.processing_time,
                                updated_at = EXCLUDED.created_at
                        """, [(a['video_id'], a['ai_system'], a['analysis_results'],
                              a['confidence_score'], a['processing_time'], 
                              a['batch_id'], a['created_at']) for a in analysis_batch])
                
                execution_time = time.time() - start_time
                self._record_query_metrics('batch_insert_analysis_results', execution_time)
                
                logger.info(f"Bulk inserted {len(analysis_batch)} analysis results")
                return True
                
        except Exception as e:
            execution_time = time.time() - start_time
            self._record_query_metrics('batch_insert_analysis_results', execution_time, error=True)
            logger.error(f"Error bulk inserting analysis results: {e}")
            return False
    
    async def get_batch_analysis_summary(self, batch_id: str) -> List[Dict[str, Any]]:
        """Get comprehensive analysis summary for a batch."""
        start_time = time.time()
        
        try:
            async with self.pool_manager.get_connection('long_running') as connection:
                query = self.statement_manager.get_statement('ai_get_batch_analysis_summary')
                
                if query:
                    results = await connection.fetch(query, batch_id)
                else:
                    results = await connection.fetch("""
                        SELECT 
                            ai_system,
                            COUNT(*) as total_analyses,
                            AVG(confidence_score) as avg_confidence,
                            AVG(processing_time) as avg_processing_time,
                            COUNT(CASE WHEN confidence_score >= 0.8 THEN 1 END) as high_confidence_count
                        FROM video_analysis_results
                        WHERE batch_id = $1
                        GROUP BY ai_system
                    """, batch_id)
                
                execution_time = time.time() - start_time
                self._record_query_metrics('get_batch_analysis_summary', execution_time)
                
                return [dict(row) for row in results]
                
        except Exception as e:
            execution_time = time.time() - start_time
            self._record_query_metrics('get_batch_analysis_summary', execution_time, error=True)
            logger.error(f"Error getting batch analysis summary: {e}")
            return []
    
    async def get_system_performance_metrics(self, since: datetime) -> Dict[str, Any]:
        """Get system performance metrics for monitoring."""
        start_time = time.time()
        
        try:
            async with self.pool_manager.get_connection('long_running') as connection:
                query = self.statement_manager.get_statement('monitoring_get_system_performance')
                
                if query:
                    results = await connection.fetch(query, since)
                else:
                    results = await connection.fetch("""
                        SELECT 
                            DATE_TRUNC('minute', created_at) as time_bucket,
                            COUNT(*) as jobs_completed,
                            AVG(EXTRACT(EPOCH FROM (completed_at - created_at))) as avg_duration,
                            COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed_jobs
                        FROM video_processing_jobs
                        WHERE created_at >= $1
                        GROUP BY time_bucket
                        ORDER BY time_bucket DESC
                    """, since)
                
                execution_time = time.time() - start_time
                self._record_query_metrics('get_system_performance_metrics', execution_time)
                
                return {
                    'performance_data': [dict(row) for row in results],
                    'query_metrics': {name: asdict(metrics) for name, metrics in self.query_metrics.items()}
                }
                
        except Exception as e:
            execution_time = time.time() - start_time
            self._record_query_metrics('get_system_performance_metrics', execution_time, error=True)
            logger.error(f"Error getting performance metrics: {e}")
            return {}
    
    async def execute_concurrent_batch_operations(self, operations: List[Dict[str, Any]]) -> List[Any]:
        """Execute multiple database operations concurrently."""
        start_time = time.time()
        
        try:
            # Group operations by type for optimal connection pool usage
            operation_groups = defaultdict(list)
            for i, op in enumerate(operations):
                pool_type = self._determine_pool_type(op['operation_type'])
                operation_groups[pool_type].append((i, op))
            
            # Execute operations concurrently by pool type
            tasks = []
            result_mapping = {}
            
            for pool_type, ops in operation_groups.items():
                task = asyncio.create_task(
                    self._execute_operation_group(pool_type, ops)
                )
                tasks.append(task)
                
                # Map results back to original order
                for orig_index, _ in ops:
                    result_mapping[orig_index] = len(tasks) - 1
            
            # Wait for all operations to complete
            group_results = await asyncio.gather(*tasks)
            
            # Reconstruct results in original order
            final_results = [None] * len(operations)
            for orig_index, group_index in result_mapping.items():
                group_result = group_results[group_index]
                # Find the specific result for this operation
                for i, (op_index, _) in enumerate(operation_groups[list(operation_groups.keys())[group_index]]):
                    if op_index == orig_index:
                        final_results[orig_index] = group_result[i]
                        break
            
            execution_time = time.time() - start_time
            self._record_query_metrics('execute_concurrent_batch_operations', execution_time)
            
            return final_results
            
        except Exception as e:
            execution_time = time.time() - start_time
            self._record_query_metrics('execute_concurrent_batch_operations', execution_time, error=True)
            logger.error(f"Error in concurrent batch operations: {e}")
            return [None] * len(operations)
    
    async def _execute_operation_group(self, pool_type: str, operations: List[Tuple[int, Dict[str, Any]]]) -> List[Any]:
        """Execute a group of operations using the same connection pool."""
        results = []
        
        async with self.pool_manager.get_connection(pool_type) as connection:
            for _, operation in operations:
                try:
                    if operation['operation_type'] == 'query':
                        result = await connection.fetch(operation['sql'], *operation.get('params', []))
                        results.append([dict(row) for row in result])
                    elif operation['operation_type'] == 'execute':
                        result = await connection.execute(operation['sql'], *operation.get('params', []))
                        results.append(result)
                    elif operation['operation_type'] == 'fetchrow':
                        result = await connection.fetchrow(operation['sql'], *operation.get('params', []))
                        results.append(dict(result) if result else None)
                    else:
                        results.append(None)
                except Exception as e:
                    logger.error(f"Error in operation group execution: {e}")
                    results.append(None)
        
        return results
    
    def _determine_pool_type(self, operation_type: str) -> str:
        """Determine the optimal connection pool for an operation type."""
        if operation_type in ['progress_update', 'status_update']:
            return 'high_frequency'
        elif operation_type in ['complex_analysis', 'batch_summary']:
            return 'long_running'
        else:
            return 'main'
    
    def _record_query_metrics(self, query_name: str, execution_time: float, error: bool = False):
        """Record query performance metrics."""
        if query_name not in self.query_metrics:
            self.query_metrics[query_name] = QueryMetrics(query_name)
        
        self.query_metrics[query_name].update(execution_time, error)
        
        # Record slow queries
        if execution_time > 5.0:  # Queries taking more than 5 seconds
            self.slow_queries.append({
                'query_name': query_name,
                'execution_time': execution_time,
                'timestamp': datetime.now(),
                'error': error
            })
    
    async def _collect_performance_metrics(self):
        """Collect performance metrics from connection pools."""
        try:
            total_active = sum(
                stats['active_connections'] 
                for stats in self.pool_manager.pool_stats.values()
            )
            
            self.performance_history.append({
                'timestamp': datetime.now(),
                'total_active_connections': total_active,
                'pool_stats': dict(self.pool_manager.pool_stats),
                'query_count': len(self.query_metrics),
                'slow_query_count': len([q for q in self.slow_queries if 
                                       datetime.now() - q['timestamp'] < timedelta(minutes=5)])
            })
            
        except Exception as e:
            logger.debug(f"Error collecting performance metrics: {e}")
    
    async def _analyze_slow_queries(self):
        """Analyze slow queries and log recommendations."""
        recent_slow = [q for q in self.slow_queries if 
                      datetime.now() - q['timestamp'] < timedelta(minutes=10)]
        
        if len(recent_slow) > 5:  # More than 5 slow queries in 10 minutes
            query_counts = defaultdict(int)
            for query in recent_slow:
                query_counts[query['query_name']] += 1
            
            # Log most problematic queries
            for query_name, count in sorted(query_counts.items(), key=lambda x: x[1], reverse=True)[:3]:
                logger.warning(f"Frequent slow query detected: {query_name} ({count} times in 10 minutes)")
    
    async def _optimize_connection_pools(self):
        """Dynamically optimize connection pool sizes based on usage."""
        try:
            for pool_name, stats in self.pool_manager.pool_stats.items():
                if stats['active_connections'] > 0:
                    # Simple optimization: if utilization is consistently high, log recommendation
                    utilization = stats['active_connections'] / 20  # Assuming base pool size of 20
                    if utilization > 0.8:
                        logger.info(f"High utilization on {pool_name} pool: {utilization:.2f}")
                        
        except Exception as e:
            logger.debug(f"Error optimizing connection pools: {e}")
    
    def get_performance_statistics(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics."""
        return {
            'query_metrics': {name: asdict(metrics) for name, metrics in self.query_metrics.items()},
            'slow_queries': list(self.slow_queries)[-20:],  # Last 20 slow queries
            'performance_history': list(self.performance_history)[-20:],  # Last 20 metrics
            'pool_statistics': dict(self.pool_manager.pool_stats),
            'total_prepared_statements': len(self.statement_manager.prepared_statements)
        }
    
    async def cleanup(self):
        """Cleanup query optimizer resources."""
        logger.info("Cleaning up Batch Query Optimizer...")
        
        # Stop monitoring
        self.monitoring_active = False
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        
        # Close connection pools
        await self.pool_manager.close_pools()
        
        logger.info("Batch Query Optimizer cleanup completed")


# Singleton instance for global access
_batch_query_optimizer_instance = None

def get_batch_query_optimizer(config_path: Optional[str] = None, 
                             database_url: Optional[str] = None) -> BatchQueryOptimizer:
    """Get or create the global batch query optimizer instance."""
    global _batch_query_optimizer_instance
    if _batch_query_optimizer_instance is None:
        _batch_query_optimizer_instance = BatchQueryOptimizer(config_path, database_url)
    return _batch_query_optimizer_instance