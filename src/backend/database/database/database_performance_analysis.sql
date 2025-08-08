-- Auriel AI PostgreSQL Performance Analysis Script
-- ================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- 1. DATABASE OVERVIEW
-- --------------------
\echo '=== DATABASE OVERVIEW ==='
SELECT 
    datname as database_name,
    pg_size_pretty(pg_database_size(datname)) as size,
    numbackends as active_connections
FROM pg_stat_database
WHERE datname NOT IN ('template0', 'template1')
ORDER BY pg_database_size(datname) DESC;

-- 2. CONNECTION STATISTICS
-- ------------------------
\echo '\n=== CONNECTION STATISTICS ==='
SELECT 
    count(*) as total_connections,
    state,
    count(*) FILTER (WHERE wait_event_type IS NOT NULL) as waiting_connections,
    usename as user_name
FROM pg_stat_activity
WHERE datname = current_database()
GROUP BY state, usename
ORDER BY total_connections DESC;

-- Connection pool efficiency
SELECT 
    max_conn.setting::int as max_connections,
    count(distinct pid) as current_connections,
    round(100.0 * count(distinct pid) / max_conn.setting::int, 2) as connection_usage_percent
FROM pg_stat_activity, 
     (SELECT setting FROM pg_settings WHERE name = 'max_connections') max_conn
GROUP BY max_conn.setting;

-- 3. CACHE HIT RATIO
-- ------------------
\echo '\n=== CACHE HIT RATIO ==='
SELECT 
    'Overall' as cache_type,
    sum(heap_blks_hit) as cache_hits,
    sum(heap_blks_read) as disk_reads,
    CASE 
        WHEN sum(heap_blks_hit) + sum(heap_blks_read) = 0 THEN 0
        ELSE round(100.0 * sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)), 2)
    END as cache_hit_ratio_percent
FROM pg_statio_user_tables

UNION ALL

SELECT 
    'Indexes' as cache_type,
    sum(idx_blks_hit) as cache_hits,
    sum(idx_blks_read) as disk_reads,
    CASE 
        WHEN sum(idx_blks_hit) + sum(idx_blks_read) = 0 THEN 0
        ELSE round(100.0 * sum(idx_blks_hit) / (sum(idx_blks_hit) + sum(idx_blks_read)), 2)
    END as cache_hit_ratio_percent
FROM pg_statio_user_indexes;

-- 4. TABLE SIZES AND BLOAT
-- ------------------------
\echo '\n=== TABLE SIZES AND STATISTICS ==='
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as total_size,
    pg_size_pretty(pg_relation_size(schemaname||'.'||tablename)) as table_size,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename) - pg_relation_size(schemaname||'.'||tablename)) as indexes_size,
    n_live_tup as live_rows,
    n_dead_tup as dead_rows,
    CASE 
        WHEN n_live_tup = 0 THEN 0
        ELSE round(100.0 * n_dead_tup / n_live_tup, 2)
    END as dead_rows_percent,
    last_vacuum,
    last_autovacuum
FROM pg_stat_user_tables
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
LIMIT 20;

-- 5. INDEX USAGE AND EFFICIENCY
-- -----------------------------
\echo '\n=== INDEX USAGE AND EFFICIENCY ==='
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan as index_scans,
    idx_tup_read as tuples_read,
    idx_tup_fetch as tuples_fetched,
    pg_size_pretty(pg_relation_size(schemaname||'.'||indexname)) as index_size,
    CASE 
        WHEN idx_scan = 0 THEN 'UNUSED'
        WHEN idx_scan < 100 THEN 'RARELY USED'
        ELSE 'ACTIVE'
    END as usage_status
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC
LIMIT 30;

-- Unused indexes (candidates for removal)
\echo '\n=== UNUSED INDEXES ==='
SELECT 
    schemaname,
    tablename,
    indexname,
    pg_size_pretty(pg_relation_size(schemaname||'.'||indexname)) as index_size
FROM pg_stat_user_indexes
WHERE idx_scan = 0
    AND indexname NOT LIKE '%_pkey'
    AND schemaname NOT IN ('pg_catalog', 'information_schema')
ORDER BY pg_relation_size(schemaname||'.'||indexname) DESC;

-- 6. SLOW QUERIES (if pg_stat_statements is available)
-- ----------------------------------------------------
\echo '\n=== SLOW QUERIES ==='
SELECT 
    substring(query, 1, 100) as query_preview,
    calls,
    round(total_exec_time::numeric, 2) as total_time_ms,
    round(mean_exec_time::numeric, 2) as avg_time_ms,
    round(max_exec_time::numeric, 2) as max_time_ms,
    round(stddev_exec_time::numeric, 2) as stddev_time_ms,
    rows as total_rows_returned
FROM pg_stat_statements
WHERE query NOT LIKE '%pg_stat%'
    AND mean_exec_time > 100  -- Queries averaging over 100ms
ORDER BY mean_exec_time DESC
LIMIT 20;

-- 7. LOCK ANALYSIS
-- ----------------
\echo '\n=== CURRENT LOCKS ==='
SELECT 
    locktype,
    relation::regclass as table_name,
    mode,
    granted,
    pid,
    query
FROM pg_locks
JOIN pg_stat_activity ON pg_locks.pid = pg_stat_activity.pid
WHERE relation IS NOT NULL
    AND query NOT LIKE '%pg_locks%'
ORDER BY granted, relation;

-- 8. DATABASE CONFIGURATION
-- -------------------------
\echo '\n=== KEY CONFIGURATION PARAMETERS ==='
SELECT 
    name,
    setting,
    unit,
    short_desc
FROM pg_settings
WHERE name IN (
    'shared_buffers',
    'effective_cache_size',
    'work_mem',
    'maintenance_work_mem',
    'max_connections',
    'checkpoint_segments',
    'checkpoint_completion_target',
    'wal_buffers',
    'max_wal_size',
    'random_page_cost',
    'effective_io_concurrency',
    'max_worker_processes',
    'max_parallel_workers_per_gather'
)
ORDER BY name;

-- 9. MISSING INDEXES ANALYSIS
-- ---------------------------
\echo '\n=== POTENTIAL MISSING INDEXES ==='
-- Tables with high sequential scan ratio
SELECT 
    schemaname,
    tablename,
    seq_scan,
    idx_scan,
    CASE 
        WHEN seq_scan + idx_scan = 0 THEN 0
        ELSE round(100.0 * seq_scan / (seq_scan + idx_scan), 2)
    END as seq_scan_ratio_percent,
    n_live_tup as table_rows
FROM pg_stat_user_tables
WHERE n_live_tup > 1000  -- Only consider tables with significant data
    AND seq_scan > idx_scan  -- More sequential scans than index scans
ORDER BY seq_scan_ratio_percent DESC, seq_scan DESC
LIMIT 15;

-- 10. VACUUM AND MAINTENANCE STATUS
-- ---------------------------------
\echo '\n=== VACUUM AND MAINTENANCE STATUS ==='
SELECT 
    schemaname,
    tablename,
    last_vacuum,
    last_autovacuum,
    last_analyze,
    last_autoanalyze,
    vacuum_count,
    autovacuum_count,
    analyze_count,
    autoanalyze_count
FROM pg_stat_user_tables
WHERE n_live_tup > 0
ORDER BY 
    COALESCE(last_autovacuum, last_vacuum, '1900-01-01'::timestamp) ASC
LIMIT 20;

-- 11. SCHEMA INFORMATION
-- ----------------------
\echo '\n=== SCHEMA AND TABLE STRUCTURE ==='
SELECT 
    table_schema,
    table_name,
    column_name,
    data_type,
    is_nullable,
    column_default
FROM information_schema.columns
WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name, ordinal_position;

-- 12. FOREIGN KEY RELATIONSHIPS
-- -----------------------------
\echo '\n=== FOREIGN KEY RELATIONSHIPS ==='
SELECT
    tc.table_schema,
    tc.table_name,
    kcu.column_name,
    ccu.table_schema AS foreign_table_schema,
    ccu.table_name AS foreign_table_name,
    ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
    ON tc.constraint_name = kcu.constraint_name
    AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage AS ccu
    ON ccu.constraint_name = tc.constraint_name
    AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
ORDER BY tc.table_schema, tc.table_name;

-- 13. PERFORMANCE SUMMARY
-- -----------------------
\echo '\n=== PERFORMANCE SUMMARY ==='
SELECT 
    'Database Uptime' as metric,
    date_trunc('second', current_timestamp - pg_postmaster_start_time()) as value
FROM pg_postmaster_start_time()
UNION ALL
SELECT 
    'Total Connections' as metric,
    count(*)::text as value
FROM pg_stat_activity
UNION ALL
SELECT 
    'Active Queries' as metric,
    count(*)::text as value
FROM pg_stat_activity
WHERE state = 'active' AND query NOT LIKE '%pg_stat%'
UNION ALL
SELECT 
    'Transactions per Second' as metric,
    round((xact_commit + xact_rollback) / 
        EXTRACT(EPOCH FROM (current_timestamp - stats_reset)), 2)::text as value
FROM pg_stat_database
WHERE datname = current_database();