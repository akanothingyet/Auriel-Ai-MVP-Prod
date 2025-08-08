-- Comprehensive Database Health Check for Auriel AI Production
-- Run this inside the PostgreSQL container

\echo '\n=== AURIEL AI DATABASE HEALTH CHECK ==='
\echo '========================================\n'

-- 1. Basic System Information
\echo '1. DATABASE SYSTEM INFORMATION'
\echo '------------------------------'
SELECT 
    current_database() as database_name,
    version() as postgresql_version,
    current_timestamp as check_time;

-- 2. Connection and Activity Status
\echo '\n2. CONNECTION STATUS'
\echo '--------------------'
SELECT 
    count(*) as total_connections,
    count(*) FILTER (WHERE state = 'active') as active_connections,
    count(*) FILTER (WHERE state = 'idle') as idle_connections,
    count(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction,
    max(backend_start) as oldest_connection
FROM pg_stat_activity;

-- 3. Memory and Performance Configuration
\echo '\n3. MEMORY CONFIGURATION (4GB OPTIMIZATION)'
\echo '-------------------------------------------'
SELECT 
    name,
    setting,
    unit,
    CASE 
        WHEN unit = '8kB' THEN (setting::bigint * 8 / 1024)::text || ' MB'
        WHEN unit = 'kB' THEN (setting::bigint / 1024)::text || ' MB'
        WHEN unit = 'MB' THEN setting || ' MB'
        ELSE setting || COALESCE(' ' || unit, '')
    END as formatted_value
FROM pg_settings 
WHERE name IN (
    'max_connections',
    'shared_buffers', 
    'effective_cache_size',
    'work_mem',
    'maintenance_work_mem',
    'wal_buffers',
    'checkpoint_completion_target',
    'random_page_cost',
    'effective_io_concurrency'
)
ORDER BY name;

-- 4. Essential Extensions Check
\echo '\n4. CRITICAL EXTENSIONS STATUS'
\echo '------------------------------'
SELECT 
    extname as extension_name,
    extversion as version,
    CASE 
        WHEN extname IN ('uuid-ossp', 'pg_stat_statements', 'pg_trgm', 'btree_gin', 'btree_gist') 
        THEN '✓ CRITICAL'
        ELSE '  Optional'
    END as importance
FROM pg_extension
ORDER BY 
    CASE WHEN extname IN ('uuid-ossp', 'pg_stat_statements', 'pg_trgm', 'btree_gin', 'btree_gist') THEN 1 ELSE 2 END,
    extname;

-- 5. Core Table Structure Check
\echo '\n5. CORE TABLES STATUS'
\echo '---------------------'
SELECT 
    t.table_name,
    COALESCE(s.n_tup_ins, 0) as rows_inserted,
    COALESCE(s.n_tup_upd, 0) as rows_updated,
    COALESCE(s.n_tup_del, 0) as rows_deleted,
    COALESCE(s.n_live_tup, 0) as current_rows,
    pg_size_pretty(pg_total_relation_size(t.table_name::regclass)) as total_size
FROM information_schema.tables t
LEFT JOIN pg_stat_user_tables s ON s.relname = t.table_name
WHERE t.table_schema = 'public' 
    AND t.table_name IN ('videos', 'video_clips', 'ai_analysis_results', 'processing_jobs', 'ai_systems_status')
ORDER BY pg_total_relation_size(t.table_name::regclass) DESC;

-- 6. Index Performance Analysis
\echo '\n6. INDEX UTILIZATION (AI WORKLOAD OPTIMIZATION)'
\echo '------------------------------------------------'
SELECT 
    schemaname,
    relname as table_name,
    indexrelname as index_name,
    idx_scan as times_used,
    idx_tup_read as tuples_read,
    idx_tup_fetch as tuples_fetched,
    pg_size_pretty(pg_relation_size(indexrelname::regclass)) as index_size,
    CASE 
        WHEN idx_scan = 0 THEN '⚠ UNUSED'
        WHEN idx_scan < 10 THEN '△ LOW USAGE'
        ELSE '✓ ACTIVE'
    END as usage_status
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC, relname;

-- 7. Cache Performance Analysis
\echo '\n7. CACHE PERFORMANCE'
\echo '--------------------'
SELECT 
    'Buffer Cache Hit Ratio' as metric,
    round(
        sum(heap_blks_hit) * 100.0 / 
        nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0), 
        2
    )::text || '%' as value,
    CASE 
        WHEN round(sum(heap_blks_hit) * 100.0 / nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0), 2) > 99 
        THEN '✓ EXCELLENT'
        WHEN round(sum(heap_blks_hit) * 100.0 / nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0), 2) > 95 
        THEN '✓ GOOD'
        ELSE '⚠ NEEDS TUNING'
    END as status
FROM pg_statio_user_tables

UNION ALL

SELECT 
    'Index Cache Hit Ratio' as metric,
    round(
        sum(idx_blks_hit) * 100.0 / 
        nullif(sum(idx_blks_hit) + sum(idx_blks_read), 0), 
        2
    )::text || '%' as value,
    CASE 
        WHEN round(sum(idx_blks_hit) * 100.0 / nullif(sum(idx_blks_hit) + sum(idx_blks_read), 0), 2) > 99 
        THEN '✓ EXCELLENT'
        WHEN round(sum(idx_blks_hit) * 100.0 / nullif(sum(idx_blks_hit) + sum(idx_blks_read), 0), 2) > 95 
        THEN '✓ GOOD'
        ELSE '⚠ NEEDS TUNING'
    END as status
FROM pg_statio_user_indexes;

-- 8. Query Performance Statistics (if pg_stat_statements is available)
\echo '\n8. QUERY PERFORMANCE ANALYSIS'
\echo '------------------------------'
SELECT 
    calls as total_executions,
    round(mean_exec_time::numeric, 2) as avg_time_ms,
    round(max_exec_time::numeric, 2) as max_time_ms,
    round((total_exec_time/1000)::numeric, 2) as total_time_seconds,
    left(query, 80) || '...' as query_sample
FROM pg_stat_statements 
WHERE calls > 0
ORDER BY mean_exec_time DESC 
LIMIT 10;

-- 9. Database Size and Growth Analysis
\echo '\n9. DATABASE SIZE ANALYSIS'
\echo '-------------------------'
SELECT 
    'Total Database Size' as metric,
    pg_size_pretty(pg_database_size(current_database())) as size;

SELECT 
    'Largest Tables' as category,
    '' as details;

SELECT 
    '  ' || schemaname || '.' || tablename as table_name,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as total_size,
    pg_size_pretty(pg_relation_size(schemaname||'.'||tablename)) as table_size,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename) - pg_relation_size(schemaname||'.'||tablename)) as index_size
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC 
LIMIT 10;

-- 10. WAL and Backup Configuration
\echo '\n10. BACKUP & RECOVERY CONFIGURATION'
\echo '------------------------------------'
SELECT 
    name,
    setting,
    CASE name
        WHEN 'wal_level' THEN 
            CASE setting 
                WHEN 'replica' THEN '✓ Backup Ready'
                WHEN 'logical' THEN '✓ Advanced Replication'
                ELSE '⚠ Limited Backup Options'
            END
        WHEN 'archive_mode' THEN
            CASE setting
                WHEN 'on' THEN '✓ Archiving Enabled'
                ELSE '⚠ No WAL Archiving'
            END
        WHEN 'max_wal_senders' THEN
            CASE 
                WHEN setting::int > 0 THEN '✓ Replication Ready'
                ELSE '⚠ No Replication Slots'
            END
        ELSE setting
    END as status
FROM pg_settings 
WHERE name IN ('wal_level', 'archive_mode', 'max_wal_senders', 'checkpoint_timeout', 'max_wal_size')
ORDER BY name;

-- 11. Lock Analysis (Current)
\echo '\n11. CURRENT LOCK STATUS'
\echo '-----------------------'
SELECT 
    count(*) as total_locks,
    count(*) FILTER (WHERE NOT granted) as waiting_locks,
    count(DISTINCT pid) as processes_with_locks,
    array_agg(DISTINCT locktype) as lock_types
FROM pg_locks;

-- 12. Autovacuum and Maintenance Status  
\echo '\n12. MAINTENANCE STATUS'
\echo '----------------------'
SELECT 
    schemaname,
    relname as table_name,
    last_vacuum,
    last_autovacuum,
    last_analyze,
    last_autoanalyze,
    CASE 
        WHEN last_autovacuum IS NOT NULL OR last_vacuum IS NOT NULL THEN '✓ Maintained'
        ELSE '⚠ Needs Maintenance'
    END as vacuum_status,
    CASE 
        WHEN last_autoanalyze IS NOT NULL OR last_analyze IS NOT NULL THEN '✓ Current Stats'
        ELSE '⚠ Needs Analysis' 
    END as analyze_status
FROM pg_stat_user_tables
WHERE schemaname = 'public'
ORDER BY relname;

-- 13. Final Health Summary
\echo '\n13. PRODUCTION READINESS SUMMARY'
\echo '==================================='

WITH health_metrics AS (
    SELECT 
        CASE WHEN count(*) > 0 THEN 1 ELSE 0 END as extensions_ok
    FROM pg_extension 
    WHERE extname IN ('uuid-ossp', 'pg_stat_statements')
    
    UNION ALL
    
    SELECT 
        CASE WHEN count(*) >= 4 THEN 1 ELSE 0 END as tables_ok
    FROM information_schema.tables 
    WHERE table_schema = 'public' 
        AND table_name IN ('videos', 'video_clips', 'ai_analysis_results', 'processing_jobs')
    
    UNION ALL
    
    SELECT 
        CASE WHEN 
            round(sum(heap_blks_hit) * 100.0 / nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0), 2) > 95 
        THEN 1 ELSE 0 END as cache_ok
    FROM pg_statio_user_tables
    
    UNION ALL
    
    SELECT 
        CASE WHEN setting::int <= 150 THEN 1 ELSE 0 END as connections_ok
    FROM pg_settings WHERE name = 'max_connections'
)

SELECT 
    CASE 
        WHEN sum(extensions_ok + tables_ok + cache_ok + connections_ok) = 4 
        THEN '🎉 PRODUCTION READY - All systems optimal!'
        WHEN sum(extensions_ok + tables_ok + cache_ok + connections_ok) >= 3 
        THEN '✅ MOSTLY READY - Minor optimizations needed'
        ELSE '⚠️ NEEDS ATTENTION - Critical issues found'
    END as overall_status,
    sum(extensions_ok + tables_ok + cache_ok + connections_ok) || '/4' as checks_passed
FROM health_metrics;

\echo '\n=== END OF HEALTH CHECK ==='