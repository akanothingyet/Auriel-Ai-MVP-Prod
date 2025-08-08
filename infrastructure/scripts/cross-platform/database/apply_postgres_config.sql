-- Apply PostgreSQL configuration optimizations for Auriel AI
-- Run as superuser (postgres)

\echo 'Applying PostgreSQL configuration optimizations...'

-- Memory Settings (optimized for AI workloads)
ALTER SYSTEM SET shared_buffers = '4GB';    -- Increased for production AI workload
ALTER SYSTEM SET effective_cache_size = '12GB';  -- Optimized for 16GB system
ALTER SYSTEM SET maintenance_work_mem = '1GB';   -- Increased for AI data maintenance
ALTER SYSTEM SET work_mem = '256MB';             -- Increased for complex AI queries
ALTER SYSTEM SET wal_buffers = '64MB';           -- Increased for write-heavy AI workloads

-- Checkpoint Settings
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET checkpoint_timeout = '15min';
ALTER SYSTEM SET max_wal_size = '2GB';
ALTER SYSTEM SET min_wal_size = '512MB';

-- Query Planner
ALTER SYSTEM SET random_page_cost = 1.1;
ALTER SYSTEM SET effective_io_concurrency = 200;
ALTER SYSTEM SET default_statistics_target = 100;

-- Parallel Query Execution
ALTER SYSTEM SET max_parallel_workers_per_gather = 4;
ALTER SYSTEM SET max_parallel_workers = 8;
ALTER SYSTEM SET max_parallel_maintenance_workers = 4;

-- Write Performance
ALTER SYSTEM SET synchronous_commit = 'off';
ALTER SYSTEM SET wal_compression = 'on';

-- Connection Settings (optimized for 52 AI systems + users)
ALTER SYSTEM SET max_connections = 400;

-- Autovacuum Settings
ALTER SYSTEM SET autovacuum_max_workers = 4;
ALTER SYSTEM SET autovacuum_naptime = '30s';
ALTER SYSTEM SET autovacuum_vacuum_scale_factor = 0.1;
ALTER SYSTEM SET autovacuum_analyze_scale_factor = 0.05;

-- Lock Management
ALTER SYSTEM SET deadlock_timeout = '1s';
ALTER SYSTEM SET max_locks_per_transaction = 128;

\echo 'Configuration changes applied. A restart is required for all changes to take effect.'
\echo 'Some settings will be applied immediately, others require restart.'

-- Show current settings that will change
\echo ''
\echo 'Current vs New Settings:'
SELECT name, setting as current_value, 
       CASE 
         WHEN name = 'shared_buffers' THEN '512MB'
         WHEN name = 'effective_cache_size' THEN '2GB'
         WHEN name = 'maintenance_work_mem' THEN '256MB'
         WHEN name = 'work_mem' THEN '50MB'
         WHEN name = 'wal_compression' THEN 'on'
         WHEN name = 'synchronous_commit' THEN 'off'
         WHEN name = 'max_connections' THEN '200'
         WHEN name = 'effective_io_concurrency' THEN '200'
         ELSE setting
       END as new_value,
       context
FROM pg_settings 
WHERE name IN (
    'shared_buffers', 'effective_cache_size', 'maintenance_work_mem',
    'work_mem', 'wal_compression', 'synchronous_commit', 'max_connections',
    'effective_io_concurrency'
)
ORDER BY name;