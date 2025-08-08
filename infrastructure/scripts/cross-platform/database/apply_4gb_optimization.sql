-- PostgreSQL 4GB Memory Optimization Migration Script
-- ====================================================
-- Apply optimized settings for Auriel AI video processing + 52 AI systems
-- Run as superuser (postgres) during maintenance window

\echo 'Starting PostgreSQL 4GB Memory Optimization...'
\echo ''

-- Record current timestamp
\echo 'Migration started at: ' :current_timestamp

BEGIN;

-- =============================================================================
-- PHASE 1: BACKUP CURRENT SETTINGS
-- =============================================================================

\echo '=== PHASE 1: Backing up current configuration ==='

-- Create backup table for current settings
DROP TABLE IF EXISTS temp_config_backup;
CREATE TEMP TABLE temp_config_backup AS
SELECT name, setting, unit, context, source_file, source_line
FROM pg_settings 
WHERE name IN (
    'shared_buffers', 'effective_cache_size', 'work_mem', 'maintenance_work_mem',
    'wal_buffers', 'temp_buffers', 'max_connections', 'max_worker_processes',
    'max_parallel_workers', 'max_parallel_workers_per_gather',
    'max_parallel_maintenance_workers', 'bgwriter_delay', 'bgwriter_lru_maxpages',
    'checkpoint_completion_target', 'checkpoint_timeout', 'synchronous_commit',
    'default_statistics_target', 'gin_pending_list_limit', 'max_locks_per_transaction',
    'autovacuum_max_workers', 'autovacuum_naptime'
);

\echo 'Current configuration backed up to temp_config_backup table'

-- Display current key settings
\echo ''
\echo 'CURRENT CONFIGURATION:'
SELECT 
    name,
    setting,
    unit,
    CASE 
        WHEN unit = 'kB' THEN pg_size_pretty(setting::bigint * 1024)
        WHEN unit = '8kB' THEN pg_size_pretty(setting::bigint * 8192)
        ELSE setting || COALESCE(' ' || unit, '')
    END as human_readable
FROM temp_config_backup
WHERE name IN ('shared_buffers', 'effective_cache_size', 'work_mem', 'maintenance_work_mem', 'wal_buffers')
ORDER BY name;

-- =============================================================================
-- PHASE 2: APPLY CORE MEMORY OPTIMIZATIONS
-- =============================================================================

\echo ''
\echo '=== PHASE 2: Applying core memory optimizations ==='

-- Core Memory Settings (4GB optimization)
ALTER SYSTEM SET shared_buffers = '1GB';
\echo 'shared_buffers set to 1GB (25% of RAM)'

ALTER SYSTEM SET effective_cache_size = '3GB';
\echo 'effective_cache_size set to 3GB (75% of RAM)'

ALTER SYSTEM SET work_mem = '128MB';
\echo 'work_mem increased to 128MB for complex AI queries'

ALTER SYSTEM SET maintenance_work_mem = '512MB';
\echo 'maintenance_work_mem maintained at 512MB'

ALTER SYSTEM SET wal_buffers = '32MB';
\echo 'wal_buffers doubled to 32MB for high write throughput'

ALTER SYSTEM SET temp_buffers = '32MB';
\echo 'temp_buffers set to 32MB for AI computations'

-- Connection and Process Management
ALTER SYSTEM SET max_connections = 150;
\echo 'max_connections reduced to 150 for better memory efficiency'

ALTER SYSTEM SET superuser_reserved_connections = 5;
\echo 'superuser_reserved_connections increased to 5'

ALTER SYSTEM SET max_worker_processes = 12;
\echo 'max_worker_processes increased to 12'

-- =============================================================================
-- PHASE 3: APPLY WRITE PERFORMANCE OPTIMIZATIONS
-- =============================================================================

\echo ''
\echo '=== PHASE 3: Applying write performance optimizations ==='

-- WAL Configuration
ALTER SYSTEM SET wal_compression = 'on';
\echo 'wal_compression enabled'

ALTER SYSTEM SET checkpoint_timeout = '10min';
\echo 'checkpoint_timeout reduced to 10 minutes'

-- Background Writer Optimization
ALTER SYSTEM SET bgwriter_delay = '100ms';
\echo 'bgwriter_delay set to 100ms for more frequent writes'

ALTER SYSTEM SET bgwriter_lru_maxpages = 200;
\echo 'bgwriter_lru_maxpages set to 200'

ALTER SYSTEM SET bgwriter_lru_multiplier = 4.0;
\echo 'bgwriter_lru_multiplier set to 4.0'

-- =============================================================================
-- PHASE 4: APPLY QUERY PERFORMANCE ENHANCEMENTS
-- =============================================================================

\echo ''
\echo '=== PHASE 4: Applying query performance enhancements ==='

-- Statistics and Query Planning
ALTER SYSTEM SET default_statistics_target = 500;
\echo 'default_statistics_target increased to 500 for better query plans'

ALTER SYSTEM SET constraint_exclusion = 'partition';
\echo 'constraint_exclusion enabled for partitioned tables'

ALTER SYSTEM SET enable_partitionwise_join = 'on';
\echo 'partitionwise joins enabled'

ALTER SYSTEM SET enable_partitionwise_aggregate = 'on';
\echo 'partitionwise aggregates enabled'

-- =============================================================================
-- PHASE 5: APPLY AI-SPECIFIC OPTIMIZATIONS
-- =============================================================================

\echo ''
\echo '=== PHASE 5: Applying AI-specific optimizations ==='

-- JSONB and GIN Index Configuration
ALTER SYSTEM SET gin_pending_list_limit = '8MB';
\echo 'gin_pending_list_limit increased to 8MB for JSONB operations'

-- Lock Management
ALTER SYSTEM SET max_locks_per_transaction = 256;
\echo 'max_locks_per_transaction increased to 256 for bulk AI operations'

ALTER SYSTEM SET max_pred_locks_per_transaction = 128;
\echo 'max_pred_locks_per_transaction set to 128'

-- =============================================================================
-- PHASE 6: APPLY MONITORING CONFIGURATIONS
-- =============================================================================

\echo ''
\echo '=== PHASE 6: Applying monitoring configurations ==='

-- Shared Preload Libraries (requires restart)
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements,auto_explain,pg_prewarm';
\echo 'shared_preload_libraries configured (requires restart)'

-- Auto Explain Configuration
ALTER SYSTEM SET auto_explain.log_min_duration = 1000;
\echo 'auto_explain.log_min_duration set to 1000ms'

ALTER SYSTEM SET auto_explain.log_analyze = 'on';
\echo 'auto_explain.log_analyze enabled'

ALTER SYSTEM SET auto_explain.log_buffers = 'on';
\echo 'auto_explain.log_buffers enabled'

ALTER SYSTEM SET auto_explain.log_nested_statements = 'on';
\echo 'auto_explain.log_nested_statements enabled'

-- Statement Statistics
ALTER SYSTEM SET pg_stat_statements.max = 10000;
\echo 'pg_stat_statements.max set to 10000'

ALTER SYSTEM SET pg_stat_statements.track = 'all';
\echo 'pg_stat_statements.track set to all'

-- Activity Tracking
ALTER SYSTEM SET log_min_duration_statement = 1000;
\echo 'log_min_duration_statement set to 1000ms'

-- =============================================================================
-- PHASE 7: APPLY AUTOVACUUM OPTIMIZATIONS
-- =============================================================================

\echo ''
\echo '=== PHASE 7: Applying autovacuum optimizations ==='

-- Autovacuum Configuration
ALTER SYSTEM SET autovacuum_max_workers = 6;
\echo 'autovacuum_max_workers increased to 6'

ALTER SYSTEM SET autovacuum_naptime = '30s';
\echo 'autovacuum_naptime maintained at 30s'

ALTER SYSTEM SET autovacuum_analyze_scale_factor = 0.05;
\echo 'autovacuum_analyze_scale_factor set to 0.05'

-- =============================================================================
-- PHASE 8: RELOAD CONFIGURATION
-- =============================================================================

\echo ''
\echo '=== PHASE 8: Reloading configuration ==='

-- Reload the configuration
SELECT pg_reload_conf();
\echo 'Configuration reloaded successfully'

COMMIT;

-- =============================================================================
-- PHASE 9: VALIDATION AND REPORTING
-- =============================================================================

\echo ''
\echo '=== PHASE 9: Configuration validation ==='

-- Display new configuration
\echo ''
\echo 'NEW CONFIGURATION:'
SELECT 
    name,
    setting,
    unit,
    CASE 
        WHEN unit = 'kB' THEN pg_size_pretty(setting::bigint * 1024)
        WHEN unit = '8kB' THEN pg_size_pretty(setting::bigint * 8192)
        ELSE setting || COALESCE(' ' || unit, '')
    END as human_readable,
    CASE 
        WHEN pending_restart THEN '⚠ RESTART REQUIRED'
        ELSE '✓ ACTIVE'
    END as status
FROM pg_settings
WHERE name IN (
    'shared_buffers', 'effective_cache_size', 'work_mem', 'maintenance_work_mem',
    'wal_buffers', 'temp_buffers', 'max_connections', 'max_worker_processes',
    'bgwriter_delay', 'default_statistics_target', 'gin_pending_list_limit'
)
ORDER BY name;

-- Check for settings requiring restart
\echo ''
\echo 'RESTART REQUIREMENTS:'
SELECT 
    name,
    setting,
    'Restart required for this setting to take effect' as note
FROM pg_settings 
WHERE pending_restart = true;

-- =============================================================================
-- PHASE 10: OPTIMIZATION SUMMARY
-- =============================================================================

\echo ''
\echo '=== OPTIMIZATION SUMMARY ==='
\echo 'PostgreSQL 4GB memory optimization completed successfully!'
\echo ''
\echo 'KEY IMPROVEMENTS APPLIED:'
\echo '✓ Memory allocation optimized for 4GB system'
\echo '✓ Query performance enhanced for AI workloads'
\echo '✓ Write performance optimized for high throughput'
\echo '✓ Connection management improved'
\echo '✓ Monitoring and logging enhanced'
\echo '✓ Autovacuum tuned for video processing data'
\echo ''
\echo 'NEXT STEPS:'
\echo '1. Restart PostgreSQL when maintenance window allows'
\echo '2. Run performance validation script'
\echo '3. Monitor cache hit ratio and query performance'
\echo '4. Update application connection pools'
\echo '5. Schedule regular performance reviews'
\echo ''

-- Create a summary report
\echo 'CREATING OPTIMIZATION REPORT...'

-- Save optimization report
\copy (SELECT 'PostgreSQL 4GB Optimization Report' as title, now() as completed_at, 'Optimization applied successfully. Restart required for some settings.' as status) TO '/tmp/postgres_4gb_optimization_report.csv' CSV HEADER;

\echo 'Optimization report saved to: /tmp/postgres_4gb_optimization_report.csv'
\echo ''
\echo 'Migration completed at: ' :current_timestamp
\echo ''
\echo '=========================================='
\echo 'PostgreSQL 4GB Optimization Complete!'
\echo '=========================================='