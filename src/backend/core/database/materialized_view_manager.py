"""
Materialized View Manager - Advanced materialized view optimization
=================================================================

Manages materialized views for complex analytical queries with intelligent
refresh strategies, dependency tracking, and performance optimization.
"""

import logging
import time
import json
from typing import Dict, List, Optional, Any, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import threading
import schedule

# Import existing database infrastructure
from .postgres_config import PostgreSQLConfig
from .query_optimizer import MaterializedViewSpec, QueryComplexity

logger = logging.getLogger(__name__)


class RefreshStrategy(Enum):
    """Materialized view refresh strategies"""
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    INCREMENTAL = "incremental"
    ON_DEMAND = "on_demand"
    TRIGGER_BASED = "trigger_based"


class ViewStatus(Enum):
    """Materialized view status"""
    ACTIVE = "active"
    STALE = "stale"
    REFRESHING = "refreshing"
    ERROR = "error"
    DISABLED = "disabled"


@dataclass
class ViewDependency:
    """Dependency between materialized views and source tables"""
    view_name: str
    table_name: str
    dependency_type: str  # direct, indirect, computed
    last_modified: datetime


@dataclass
class RefreshResult:
    """Result of materialized view refresh operation"""
    view_name: str
    success: bool
    duration_seconds: float
    rows_affected: int
    error_message: Optional[str] = None
    refresh_strategy: RefreshStrategy = RefreshStrategy.MANUAL


class MaterializedViewManager:
    """
    Advanced materialized view manager with intelligent refresh scheduling,
    dependency tracking, and performance optimization.
    """
    
    # Predefined materialized views for common analytical queries
    PREDEFINED_VIEWS = {
        'video_analytics_summary': MaterializedViewSpec(
            view_name='mv_video_analytics_summary',
            base_query="""
                SELECT 
                    v.id as video_id,
                    v.title,
                    v.duration,
                    v.user_id,
                    COUNT(DISTINCT va.id) as analysis_count,
                    AVG(va.confidence_score) as avg_confidence,
                    COUNT(DISTINCT vp.id) as prediction_count,
                    AVG(vp.viral_score) as avg_viral_score,
                    MAX(va.created_at) as last_analysis_date,
                    v.created_at,
                    v.updated_at
                FROM videos v
                LEFT JOIN video_analysis va ON v.id = va.video_id
                LEFT JOIN viral_predictions vp ON v.id = vp.video_id
                WHERE v.deleted_at IS NULL
                GROUP BY v.id, v.title, v.duration, v.user_id, v.created_at, v.updated_at
            """,
            refresh_strategy='scheduled',
            refresh_interval='0 */6 * * *',  # Every 6 hours
            dependencies=['videos', 'video_analysis', 'viral_predictions'],
            estimated_size='50MB',
            access_patterns=['dashboard', 'analytics', 'reporting']
        ),
        
        'pattern_performance_metrics': MaterializedViewSpec(
            view_name='mv_pattern_performance_metrics',
            base_query="""
                SELECT 
                    p.id as pattern_id,
                    p.pattern_name,
                    p.category,
                    COUNT(pi.id) as usage_count,
                    AVG(pi.confidence) as avg_confidence,
                    STDDEV(pi.confidence) as confidence_stddev,
                    COUNT(DISTINCT pi.video_id) as unique_videos,
                    COUNT(DISTINCT v.user_id) as unique_users,
                    AVG(vp.viral_score) as avg_viral_correlation,
                    DATE_TRUNC('day', pi.created_at) as usage_date
                FROM patterns p
                JOIN pattern_instances pi ON p.id = pi.pattern_id
                LEFT JOIN videos v ON pi.video_id = v.id
                LEFT JOIN viral_predictions vp ON v.id = vp.video_id
                WHERE pi.created_at >= CURRENT_DATE - INTERVAL '90 days'
                GROUP BY p.id, p.pattern_name, p.category, DATE_TRUNC('day', pi.created_at)
                HAVING COUNT(pi.id) >= 5
            """,
            refresh_strategy='scheduled',
            refresh_interval='0 2 * * *',  # Daily at 2 AM
            dependencies=['patterns', 'pattern_instances', 'videos', 'viral_predictions'],
            estimated_size='100MB',
            access_patterns=['pattern_analysis', 'performance_dashboard', 'ml_training']
        ),
        
        'user_engagement_summary': MaterializedViewSpec(
            view_name='mv_user_engagement_summary',
            base_query="""
                SELECT 
                    u.id as user_id,
                    u.username,
                    u.subscription_tier,
                    COUNT(DISTINCT v.id) as total_videos,
                    COUNT(DISTINCT va.id) as total_analyses,
                    AVG(vp.viral_score) as avg_viral_score,
                    SUM(cp.views) as total_views,
                    AVG(cp.engagement_rate) as avg_engagement_rate,
                    MAX(v.created_at) as last_video_date,
                    EXTRACT(days FROM CURRENT_DATE - MAX(v.created_at)) as days_since_last_video,
                    DATE_TRUNC('month', u.created_at) as signup_month
                FROM users u
                LEFT JOIN videos v ON u.id = v.user_id AND v.deleted_at IS NULL
                LEFT JOIN video_analysis va ON v.id = va.video_id
                LEFT JOIN viral_predictions vp ON v.id = vp.video_id
                LEFT JOIN clip_performance cp ON v.id = cp.video_id
                WHERE u.is_active = true
                GROUP BY u.id, u.username, u.subscription_tier, u.created_at
            """,
            refresh_strategy='scheduled',
            refresh_interval='0 4 * * *',  # Daily at 4 AM
            dependencies=['users', 'videos', 'video_analysis', 'viral_predictions', 'clip_performance'],
            estimated_size='20MB',
            access_patterns=['user_dashboard', 'admin_analytics', 'billing']
        ),
        
        'platform_performance_trends': MaterializedViewSpec(
            view_name='mv_platform_performance_trends',
            base_query="""
                SELECT 
                    cp.platform,
                    DATE_TRUNC('day', cp.timestamp) as performance_date,
                    COUNT(DISTINCT cp.video_id) as videos_analyzed,
                    AVG(cp.views) as avg_views,
                    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY cp.views) as median_views,
                    AVG(cp.engagement_rate) as avg_engagement_rate,
                    AVG(cp.virality_score) as avg_virality_score,
                    COUNT(CASE WHEN cp.virality_score > 0.7 THEN 1 END) as viral_videos,
                    AVG(CASE WHEN cp.virality_score > 0.7 THEN cp.views END) as avg_viral_views,
                    SUM(cp.views) as total_views,
                    COUNT(DISTINCT v.user_id) as unique_creators
                FROM clip_performance cp
                JOIN videos v ON cp.video_id = v.id
                WHERE cp.timestamp >= CURRENT_DATE - INTERVAL '30 days'
                GROUP BY cp.platform, DATE_TRUNC('day', cp.timestamp)
            """,
            refresh_strategy='incremental',
            refresh_interval='0 */4 * * *',  # Every 4 hours
            dependencies=['clip_performance', 'videos'],
            estimated_size='30MB',
            access_patterns=['platform_analytics', 'trending_analysis', 'reporting']
        ),
        
        'ml_model_performance_history': MaterializedViewSpec(
            view_name='mv_ml_model_performance_history',
            base_query="""
                SELECT 
                    mv.model_id,
                    m.model_name,
                    mv.version,
                    mv.accuracy,
                    mv.precision_score,
                    mv.recall_score,
                    mv.f1_score,
                    mv.training_duration,
                    mv.training_samples,
                    mv.validation_samples,
                    json_extract_path_text(mv.training_metrics, 'loss') as final_loss,
                    json_extract_path_text(mv.training_metrics, 'val_loss') as final_val_loss,
                    mv.status,
                    mv.is_active,
                    mv.created_at as training_date,
                    ROW_NUMBER() OVER (PARTITION BY mv.model_id ORDER BY mv.created_at DESC) as version_rank
                FROM model_versions mv
                JOIN ml_models m ON mv.model_id = m.id
                WHERE mv.status IN ('completed', 'active')
                ORDER BY mv.model_id, mv.created_at DESC
            """,
            refresh_strategy='trigger_based',
            refresh_interval='0 6 * * *',  # Daily at 6 AM
            dependencies=['model_versions', 'ml_models'],
            estimated_size='10MB',
            access_patterns=['ml_dashboard', 'model_comparison', 'training_history']
        )
    }
    
    def __init__(self, db_config: PostgreSQLConfig):
        self.db_config = db_config
        
        # View management
        self.active_views: Dict[str, MaterializedViewSpec] = {}
        self.view_dependencies: Dict[str, List[ViewDependency]] = {}
        self.refresh_schedules: Dict[str, Any] = {}
        
        # Refresh management
        self.refresh_locks: Dict[str, threading.Lock] = {}
        self.refresh_executor = None
        
        # Performance tracking
        self.refresh_history: List[RefreshResult] = []
        self.performance_stats = {
            'total_views_managed': 0,
            'successful_refreshes': 0,
            'failed_refreshes': 0,
            'avg_refresh_time': 0.0,
            'total_data_processed_gb': 0.0
        }
        
        # Initialize manager
        self._initialize_manager()
        
        logger.info("MaterializedViewManager initialized")
    
    def _initialize_manager(self):
        """Initialize the materialized view manager"""
        try:
            # Create manager schema
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS mv_manager
                """)
                
                # Create view metadata table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS mv_manager.view_metadata (
                        id SERIAL PRIMARY KEY,
                        view_name VARCHAR(255) UNIQUE NOT NULL,
                        base_query TEXT NOT NULL,
                        refresh_strategy VARCHAR(50) NOT NULL,
                        refresh_interval VARCHAR(100),
                        dependencies TEXT[] NOT NULL,
                        access_patterns TEXT[],
                        estimated_size VARCHAR(20),
                        actual_size BIGINT,
                        row_count BIGINT,
                        last_refresh TIMESTAMP,
                        last_refresh_duration FLOAT,
                        status VARCHAR(20) DEFAULT 'active',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create refresh history table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS mv_manager.refresh_history (
                        id SERIAL PRIMARY KEY,
                        view_name VARCHAR(255) NOT NULL,
                        refresh_strategy VARCHAR(50) NOT NULL,
                        start_time TIMESTAMP NOT NULL,
                        end_time TIMESTAMP,
                        duration_seconds FLOAT,
                        rows_affected BIGINT,
                        success BOOLEAN NOT NULL,
                        error_message TEXT,
                        trigger_reason VARCHAR(100),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create dependency tracking table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS mv_manager.view_dependencies (
                        id SERIAL PRIMARY KEY,
                        view_name VARCHAR(255) NOT NULL,
                        table_name VARCHAR(255) NOT NULL,
                        dependency_type VARCHAR(50) NOT NULL,
                        last_table_modification TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(view_name, table_name)
                    )
                """)
                
                # Create indexes
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_refresh_history_view_time 
                    ON mv_manager.refresh_history(view_name, start_time DESC)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_view_dependencies_table 
                    ON mv_manager.view_dependencies(table_name, view_name)
                """)
            
            # Load existing views
            self._load_existing_views()
            
            # Setup refresh scheduler
            self._setup_refresh_scheduler()
            
        except Exception as e:
            logger.error(f"Error initializing materialized view manager: {e}")
            raise
    
    def _load_existing_views(self):
        """Load existing materialized views from database"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                cursor.execute("""
                    SELECT view_name, base_query, refresh_strategy, refresh_interval,
                           dependencies, access_patterns, estimated_size
                    FROM mv_manager.view_metadata
                    WHERE status = 'active'
                """)
                
                for row in cursor.fetchall():
                    spec = MaterializedViewSpec(
                        view_name=row[0],
                        base_query=row[1],
                        refresh_strategy=row[2],
                        refresh_interval=row[3],
                        dependencies=row[4],
                        estimated_size=row[6],
                        access_patterns=row[5] or []
                    )
                    
                    self.active_views[spec.view_name] = spec
                    self.refresh_locks[spec.view_name] = threading.Lock()
                
                logger.info(f"Loaded {len(self.active_views)} existing materialized views")
                
        except Exception as e:
            logger.error(f"Error loading existing views: {e}")
    
    def _setup_refresh_scheduler(self):
        """Setup automatic refresh scheduler"""
        try:
            from concurrent.futures import ThreadPoolExecutor
            
            # Initialize refresh executor
            self.refresh_executor = ThreadPoolExecutor(
                max_workers=3,
                thread_name_prefix="mv-refresh"
            )
            
            # Schedule automatic refreshes
            for view_name, spec in self.active_views.items():
                if spec.refresh_strategy == 'scheduled' and spec.refresh_interval:
                    self._schedule_view_refresh(view_name, spec.refresh_interval)
            
            # Start scheduler thread
            scheduler_thread = threading.Thread(
                target=self._scheduler_loop,
                daemon=True
            )
            scheduler_thread.start()
            
            logger.info("Materialized view refresh scheduler started")
            
        except Exception as e:
            logger.error(f"Error setting up refresh scheduler: {e}")
    
    def _scheduler_loop(self):
        """Background scheduler loop"""
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                time.sleep(60)
    
    def _schedule_view_refresh(self, view_name: str, cron_expression: str):
        """Schedule view refresh based on cron expression"""
        try:
            # Parse simple cron expressions
            # Format: "minute hour day month weekday"
            parts = cron_expression.split()
            
            if len(parts) >= 2:
                minute, hour = parts[0], parts[1]
                
                if minute == '0' and hour.startswith('*/'):
                    # Every N hours
                    hours = int(hour[2:])
                    schedule.every(hours).hours.do(self._scheduled_refresh, view_name)
                elif minute == '0' and hour.isdigit():
                    # Daily at specific hour
                    schedule.every().day.at(f"{hour}:00").do(self._scheduled_refresh, view_name)
                else:
                    # Default to every 6 hours
                    schedule.every(6).hours.do(self._scheduled_refresh, view_name)
            
            self.refresh_schedules[view_name] = cron_expression
            logger.debug(f"Scheduled refresh for {view_name}: {cron_expression}")
            
        except Exception as e:
            logger.error(f"Error scheduling refresh for {view_name}: {e}")
    
    def _scheduled_refresh(self, view_name: str):
        """Execute scheduled refresh"""
        if self.refresh_executor:
            self.refresh_executor.submit(
                self.refresh_view, view_name, trigger_reason="scheduled"
            )
    
    def create_materialized_view(self, spec: MaterializedViewSpec, force_recreate: bool = False) -> bool:
        """
        Create a new materialized view
        
        Args:
            spec: MaterializedViewSpec defining the view
            force_recreate: Whether to recreate if view already exists
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.db_config.get_cursor() as cursor:
                # Check if view already exists
                cursor.execute("""
                    SELECT COUNT(*) FROM information_schema.views 
                    WHERE table_name = %s AND table_schema = 'public'
                """, (spec.view_name,))
                
                view_exists = cursor.fetchone()[0] > 0
                
                if view_exists and not force_recreate:
                    logger.warning(f"Materialized view {spec.view_name} already exists")
                    return False
                
                if view_exists and force_recreate:
                    cursor.execute(f"DROP MATERIALIZED VIEW IF EXISTS {spec.view_name}")
                
                # Create the materialized view
                create_sql = f"""
                    CREATE MATERIALIZED VIEW {spec.view_name} AS
                    {spec.base_query}
                    WITH DATA
                """
                
                start_time = time.time()
                cursor.execute(create_sql)
                creation_time = time.time() - start_time
                
                # Create unique index for concurrent refresh
                cursor.execute(f"""
                    CREATE UNIQUE INDEX IF NOT EXISTS {spec.view_name}_pkey
                    ON {spec.view_name} (
                        CASE 
                            WHEN EXISTS (SELECT 1 FROM information_schema.columns 
                                       WHERE table_name = '{spec.view_name}' 
                                       AND column_name = 'id') 
                            THEN id::text
                            ELSE row_number() OVER ()::text
                        END
                    )
                """)
                
                # Get view statistics
                cursor.execute(f"""
                    SELECT pg_size_pretty(pg_total_relation_size('{spec.view_name}')),
                           pg_total_relation_size('{spec.view_name}'),
                           (SELECT COUNT(*) FROM {spec.view_name})
                """)
                
                size_pretty, size_bytes, row_count = cursor.fetchone()
                
                # Store metadata
                cursor.execute("""
                    INSERT INTO mv_manager.view_metadata 
                    (view_name, base_query, refresh_strategy, refresh_interval, 
                     dependencies, access_patterns, estimated_size, actual_size, row_count, last_refresh)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                    ON CONFLICT (view_name) DO UPDATE SET
                        base_query = EXCLUDED.base_query,
                        refresh_strategy = EXCLUDED.refresh_strategy,
                        refresh_interval = EXCLUDED.refresh_interval,
                        dependencies = EXCLUDED.dependencies,
                        access_patterns = EXCLUDED.access_patterns,
                        actual_size = EXCLUDED.actual_size,
                        row_count = EXCLUDED.row_count,
                        last_refresh = CURRENT_TIMESTAMP,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    spec.view_name,
                    spec.base_query,
                    spec.refresh_strategy,
                    spec.refresh_interval,
                    spec.dependencies,
                    spec.access_patterns,
                    spec.estimated_size,
                    size_bytes,
                    row_count
                ))
                
                # Store dependencies
                for table_name in spec.dependencies:
                    cursor.execute("""
                        INSERT INTO mv_manager.view_dependencies 
                        (view_name, table_name, dependency_type)
                        VALUES (%s, %s, 'direct')
                        ON CONFLICT (view_name, table_name) DO NOTHING
                    """, (spec.view_name, table_name))
                
                # Add to active views
                self.active_views[spec.view_name] = spec
                self.refresh_locks[spec.view_name] = threading.Lock()
                
                # Schedule refresh if needed
                if spec.refresh_strategy == 'scheduled' and spec.refresh_interval:
                    self._schedule_view_refresh(spec.view_name, spec.refresh_interval)
                
                # Update statistics
                self.performance_stats['total_views_managed'] += 1
                
                logger.info(f"Created materialized view {spec.view_name} with {row_count} rows ({size_pretty}) in {creation_time:.2f}s")
                
                return True
                
        except Exception as e:
            logger.error(f"Error creating materialized view {spec.view_name}: {e}")
            return False
    
    def refresh_view(self, view_name: str, trigger_reason: str = "manual") -> RefreshResult:
        """
        Refresh a materialized view
        
        Args:
            view_name: Name of the view to refresh
            trigger_reason: Reason for the refresh
            
        Returns:
            RefreshResult with operation details
        """
        if view_name not in self.active_views:
            return RefreshResult(
                view_name=view_name,
                success=False,
                duration_seconds=0,
                rows_affected=0,
                error_message=f"View {view_name} not found in active views"
            )
        
        # Acquire refresh lock
        refresh_lock = self.refresh_locks.get(view_name)
        if not refresh_lock:
            return RefreshResult(
                view_name=view_name,
                success=False,
                duration_seconds=0,
                rows_affected=0,
                error_message="Refresh lock not available"
            )
        
        if not refresh_lock.acquire(blocking=False):
            return RefreshResult(
                view_name=view_name,
                success=False,
                duration_seconds=0,
                rows_affected=0,
                error_message="View is already being refreshed"
            )
        
        try:
            spec = self.active_views[view_name]
            start_time = time.time()
            
            with self.db_config.get_cursor() as cursor:
                # Update status to refreshing
                cursor.execute("""
                    UPDATE mv_manager.view_metadata 
                    SET status = 'refreshing' 
                    WHERE view_name = %s
                """, (view_name,))
                
                # Perform refresh based on strategy
                if spec.refresh_strategy == 'incremental':
                    rows_affected = self._incremental_refresh(cursor, view_name)
                else:
                    # Full refresh
                    cursor.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {view_name}")
                    
                    # Get row count
                    cursor.execute(f"SELECT COUNT(*) FROM {view_name}")
                    rows_affected = cursor.fetchone()[0]
                
                duration = time.time() - start_time
                
                # Update metadata
                cursor.execute("""
                    UPDATE mv_manager.view_metadata 
                    SET last_refresh = CURRENT_TIMESTAMP,
                        last_refresh_duration = %s,
                        row_count = %s,
                        status = 'active'
                    WHERE view_name = %s
                """, (duration, rows_affected, view_name))
                
                # Record refresh history
                cursor.execute("""
                    INSERT INTO mv_manager.refresh_history 
                    (view_name, refresh_strategy, start_time, end_time, 
                     duration_seconds, rows_affected, success, trigger_reason)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    view_name,
                    spec.refresh_strategy,
                    datetime.fromtimestamp(start_time),
                    datetime.fromtimestamp(time.time()),
                    duration,
                    rows_affected,
                    True,
                    trigger_reason
                ))
                
                # Update performance stats
                self.performance_stats['successful_refreshes'] += 1
                self.performance_stats['avg_refresh_time'] = (
                    (self.performance_stats['avg_refresh_time'] * 
                     (self.performance_stats['successful_refreshes'] - 1) + duration) /
                    self.performance_stats['successful_refreshes']
                )
                
                result = RefreshResult(
                    view_name=view_name,
                    success=True,
                    duration_seconds=duration,
                    rows_affected=rows_affected,
                    refresh_strategy=RefreshStrategy(spec.refresh_strategy)
                )
                
                self.refresh_history.append(result)
                
                logger.info(f"Refreshed materialized view {view_name} - {rows_affected} rows in {duration:.2f}s")
                
                return result
                
        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            
            # Record failed refresh
            try:
                with self.db_config.get_cursor() as cursor:
                    cursor.execute("""
                        UPDATE mv_manager.view_metadata 
                        SET status = 'error' 
                        WHERE view_name = %s
                    """, (view_name,))
                    
                    cursor.execute("""
                        INSERT INTO mv_manager.refresh_history 
                        (view_name, refresh_strategy, start_time, end_time, 
                         duration_seconds, rows_affected, success, error_message, trigger_reason)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        view_name,
                        spec.refresh_strategy,
                        datetime.fromtimestamp(start_time),
                        datetime.fromtimestamp(time.time()),
                        duration,
                        0,
                        False,
                        error_msg,
                        trigger_reason
                    ))
            except:
                pass  # Don't fail on logging errors
            
            self.performance_stats['failed_refreshes'] += 1
            
            result = RefreshResult(
                view_name=view_name,
                success=False,
                duration_seconds=duration,
                rows_affected=0,
                error_message=error_msg
            )
            
            self.refresh_history.append(result)
            
            logger.error(f"Failed to refresh materialized view {view_name}: {error_msg}")
            
            return result
            
        finally:
            refresh_lock.release()
    
    def _incremental_refresh(self, cursor, view_name: str) -> int:
        """Perform incremental refresh of materialized view"""
        # This is a simplified implementation
        # In practice, this would track changes using triggers, timestamps, or logs
        
        spec = self.active_views[view_name]
        
        # Get last refresh time
        cursor.execute("""
            SELECT last_refresh FROM mv_manager.view_metadata 
            WHERE view_name = %s
        """, (view_name,))
        
        last_refresh = cursor.fetchone()
        if last_refresh and last_refresh[0]:
            last_refresh_time = last_refresh[0]
            
            
            # Placeholder implementation - full refresh for now
            cursor.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {view_name}")
            
            cursor.execute(f"SELECT COUNT(*) FROM {view_name}")
            return cursor.fetchone()[0]
        else:
            # First refresh - full refresh
            cursor.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {view_name}")
            cursor.execute(f"SELECT COUNT(*) FROM {view_name}")
            return cursor.fetchone()[0]
    
    def setup_predefined_views(self) -> Dict[str, bool]:
        """Setup all predefined materialized views"""
        results = {}
        
        for view_name, spec in self.PREDEFINED_VIEWS.items():
            try:
                success = self.create_materialized_view(spec, force_recreate=False)
                results[view_name] = success
                
                if success:
                    logger.info(f"Successfully set up predefined view: {view_name}")
                else:
                    logger.warning(f"Failed to set up predefined view: {view_name}")
                    
            except Exception as e:
                logger.error(f"Error setting up predefined view {view_name}: {e}")
                results[view_name] = False
        
        return results
    
    def analyze_view_usage(self) -> Dict[str, Any]:
        """Analyze materialized view usage patterns and performance"""
        usage_analysis = {}
        
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                for view_name in self.active_views.keys():
                    # Get view statistics
                    cursor.execute(f"""
                        SELECT 
                            pg_size_pretty(pg_total_relation_size('{view_name}')) as size,
                            pg_total_relation_size('{view_name}') as size_bytes,
                            (SELECT COUNT(*) FROM {view_name}) as row_count
                    """)
                    
                    stats = cursor.fetchone()
                    if stats:
                        size_pretty, size_bytes, row_count = stats
                        
                        # Get refresh history
                        cursor.execute("""
                            SELECT 
                                COUNT(*) as total_refreshes,
                                AVG(duration_seconds) as avg_duration,
                                COUNT(CASE WHEN success THEN 1 END) as successful_refreshes,
                                MAX(end_time) as last_refresh
                            FROM mv_manager.refresh_history
                            WHERE view_name = %s
                            AND start_time >= CURRENT_DATE - INTERVAL '30 days'
                        """, (view_name,))
                        
                        refresh_stats = cursor.fetchone()
                        
                        usage_analysis[view_name] = {
                            'size_pretty': size_pretty,
                            'size_bytes': size_bytes,
                            'row_count': row_count,
                            'total_refreshes': refresh_stats[0] if refresh_stats else 0,
                            'avg_refresh_duration': refresh_stats[1] if refresh_stats else 0,
                            'successful_refreshes': refresh_stats[2] if refresh_stats else 0,
                            'last_refresh': refresh_stats[3] if refresh_stats else None,
                            'success_rate': (refresh_stats[2] / max(1, refresh_stats[0])) if refresh_stats else 0
                        }
        
        except Exception as e:
            logger.error(f"Error analyzing view usage: {e}")
        
        return usage_analysis
    
    def get_refresh_recommendations(self) -> List[Dict[str, Any]]:
        """Get recommendations for view refresh optimization"""
        recommendations = []
        
        usage_analysis = self.analyze_view_usage()
        
        for view_name, stats in usage_analysis.items():
            spec = self.active_views.get(view_name)
            if not spec:
                continue
            
            # Analyze refresh patterns
            if stats['success_rate'] < 0.9:
                recommendations.append({
                    'view_name': view_name,
                    'type': 'reliability',
                    'issue': f"Low success rate ({stats['success_rate']:.1%})",
                    'recommendation': 'Review base query complexity and dependencies'
                })
            
            if stats['avg_refresh_duration'] > 300:  # 5 minutes
                recommendations.append({
                    'view_name': view_name,
                    'type': 'performance',
                    'issue': f"Long refresh time ({stats['avg_refresh_duration']:.1f}s)",
                    'recommendation': 'Consider incremental refresh or query optimization'
                })
            
            if stats['size_bytes'] > 1e9:  # 1GB
                recommendations.append({
                    'view_name': view_name,
                    'type': 'storage',
                    'issue': f"Large view size ({stats['size_pretty']})",
                    'recommendation': 'Consider data archiving or view partitioning'
                })
            
            # Check refresh frequency vs data change rate
            if spec.refresh_strategy == 'scheduled':
                recommendations.append({
                    'view_name': view_name,
                    'type': 'optimization',
                    'issue': 'Scheduled refresh strategy',
                    'recommendation': 'Consider trigger-based or incremental refresh for better efficiency'
                })
        
        return recommendations
    
    def cleanup_old_refresh_history(self, days_to_keep: int = 90):
        """Clean up old refresh history records"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    DELETE FROM mv_manager.refresh_history
                    WHERE start_time < CURRENT_DATE - INTERVAL '%s days'
                """, (days_to_keep,))
                
                deleted_count = cursor.rowcount
                logger.info(f"Cleaned up {deleted_count} old refresh history records")
                
        except Exception as e:
            logger.error(f"Error cleaning up refresh history: {e}")
    
    def get_manager_stats(self) -> Dict[str, Any]:
        """Get materialized view manager statistics"""
        stats = dict(self.performance_stats)
        
        # Add current view statistics
        stats['active_views_count'] = len(self.active_views)
        stats['scheduled_views_count'] = len([
            v for v in self.active_views.values() 
            if v.refresh_strategy == 'scheduled'
        ])
        
        # Add recent refresh statistics
        recent_refreshes = [r for r in self.refresh_history if r.success][-10:]
        if recent_refreshes:
            stats['recent_avg_refresh_time'] = sum(r.duration_seconds for r in recent_refreshes) / len(recent_refreshes)
            stats['recent_total_rows_processed'] = sum(r.rows_affected for r in recent_refreshes)
        
        return stats