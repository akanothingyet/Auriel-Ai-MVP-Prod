-- PostgreSQL Performance Monitoring Queries for 4GB Optimization
-- ================================================================
-- Comprehensive monitoring queries for tracking performance after 4GB optimization
-- Use these queries to validate optimization success and ongoing monitoring

\echo '=== PostgreSQL Performance Monitoring Dashboard ==='
\echo 'Run date: ' :current_timestamp
\echo ''

-- =============================================================================
-- 1. MEMORY UTILIZATION MONITORING
-- =============================================================================

\echo '1. MEMORY UTILIZATION STATUS'
\echo '=============================='

-- Memory configuration overview
SELECT 
    'Memory Configuration' as category,
    name,
    setting,
    unit,
    CASE 
        WHEN unit = 'kB' THEN pg_size_pretty(setting::bigint * 1024)
        WHEN unit = '8kB' THEN pg_size_pretty(setting::bigint * 8192)
        ELSE setting || COALESCE(' ' || unit, '')
    END as human_readable,
    CASE 
        WHEN name = 'shared_buffers' AND setting::bigint >= 1048576 THEN '✓ OPTIMAL'
        WHEN name = 'effective_cache_size' AND setting::bigint >= 3145728 THEN '✓ OPTIMAL'
        WHEN name = 'work_mem' AND setting::bigint >= 131072 THEN '✓ OPTIMAL'
        WHEN name = 'wal_buffers' AND setting::bigint >= 4096 THEN '✓ OPTIMAL'
        ELSE '⚠ CHECK'
    END as status
FROM pg_settings
WHERE name IN ('shared_buffers', 'effective_cache_size', 'work_mem', 'maintenance_work_mem', 'wal_buffers', 'temp_buffers')
ORDER BY name;

\echo ''

-- =============================================================================
-- 2. CACHE HIT RATIO ANALYSIS
-- =============================================================================

\echo '2. CACHE HIT RATIO ANALYSIS'
\echo '============================'

-- Database-level cache hit ratio
SELECT 
    'Database Cache Hit Ratio' as metric,
    datname as database,
    ROUND(100.0 * blks_hit / (blks_hit + blks_read), 2) as hit_ratio_percent,
    CASE 
        WHEN ROUND(100.0 * blks_hit / (blks_hit + blks_read), 2) >= 95 THEN '✓ EXCELLENT'
        WHEN ROUND(100.0 * blks_hit / (blks_hit + blks_read), 2) >= 90 THEN '⚠ GOOD'
        ELSE '✗ NEEDS ATTENTION'
    END as status,
    blks_hit as cache_hits,
    blks_read as disk_reads,
    blks_hit + blks_read as total_reads
FROM pg_stat_database 
WHERE datname = current_database();

-- Index cache hit ratio
SELECT 
    'Index Cache Hit Ratio' as metric,
    'N/A' as database,
    ROUND(100.0 * idx_blks_hit / (idx_blks_hit + idx_blks_read), 2) as hit_ratio_percent,
    CASE 
        WHEN ROUND(100.0 * idx_blks_hit / (idx_blks_hit + idx_blks_read), 2) >= 95 THEN '✓ EXCELLENT'
        WHEN ROUND(100.0 * idx_blks_hit / (idx_blks_hit + idx_blks_read), 2) >= 90 THEN '⚠ GOOD'
        ELSE '✗ NEEDS ATTENTION'
    END as status,
    idx_blks_hit as cache_hits,
    idx_blks_read as disk_reads,
    idx_blks_hit + idx_blks_read as total_reads
FROM pg_stat_database 
WHERE datname = current_database();

\echo ''

-- =============================================================================
-- 3. QUERY PERFORMANCE ANALYSIS
-- =============================================================================

\echo '3. QUERY PERFORMANCE ANALYSIS'
\echo '=============================='

-- Top slow queries (requires pg_stat_statements)
\echo 'Top 10 Slowest Queries:'
SELECT 
    row_number() OVER (ORDER BY mean_time DESC) as rank,
    ROUND(mean_time::numeric, 2) as avg_time_ms,
    calls,
    ROUND(total_time::numeric, 2) as total_time_ms,
    ROUND(100.0 * shared_blks_hit / (shared_blks_hit + shared_blks_read), 2) as hit_ratio,
    LEFT(query, 80) || '...' as query_sample
FROM pg_stat_statements 
WHERE query NOT LIKE '%pg_stat_statements%'
AND query NOT LIKE '%MONITORING%'
ORDER BY mean_time DESC 
LIMIT 10;

\echo ''
\echo 'Query Performance Summary:'
WITH query_stats AS (
    SELECT 
        COUNT(*) as total_queries,
        COUNT(*) FILTER (WHERE mean_time > 1000) as slow_queries,
        COUNT(*) FILTER (WHERE mean_time > 5000) as very_slow_queries,
        ROUND(AVG(mean_time)::numeric, 2) as avg_query_time
    FROM pg_stat_statements
    WHERE query NOT LIKE '%pg_stat_statements%'
)
SELECT 
    total_queries,
    slow_queries || ' (' || ROUND(100.0 * slow_queries / total_queries, 1) || '%)' as slow_queries_1s,
    very_slow_queries || ' (' || ROUND(100.0 * very_slow_queries / total_queries, 1) || '%)' as very_slow_queries_5s,
    avg_query_time || ' ms' as average_query_time,
    CASE 
        WHEN slow_queries::float / total_queries < 0.05 THEN '✓ EXCELLENT'
        WHEN slow_queries::float / total_queries < 0.10 THEN '⚠ GOOD'
        ELSE '✗ NEEDS OPTIMIZATION'
    END as performance_status
FROM query_stats;

\echo ''

-- =============================================================================
-- 4. CONNECTION ANALYSIS
-- =============================================================================

\echo '4. CONNECTION ANALYSIS'
\echo '======================'

-- Connection status overview
SELECT 
    'Connection Status' as category,
    state,
    COUNT(*) as connection_count,
    ROUND(AVG(EXTRACT(EPOCH FROM (NOW() - state_change))), 2) as avg_duration_seconds
FROM pg_stat_activity 
WHERE datname = current_database()
GROUP BY state
ORDER BY connection_count DESC;

-- Connection utilization
WITH connection_stats AS (
    SELECT 
        COUNT(*) as current_connections,
        (SELECT setting::int FROM pg_settings WHERE name = 'max_connections') as max_connections
    FROM pg_stat_activity 
    WHERE datname = current_database()
)
SELECT 
    'Connection Utilization' as metric,
    current_connections,
    max_connections,
    ROUND(100.0 * current_connections / max_connections, 1) as utilization_percent,
    CASE 
        WHEN 100.0 * current_connections / max_connections < 70 THEN '✓ OPTIMAL'
        WHEN 100.0 * current_connections / max_connections < 85 THEN '⚠ MONITOR'
        ELSE '✗ HIGH USAGE'
    END as status
FROM connection_stats;

\echo ''

-- =============================================================================
-- 5. AI WORKLOAD PERFORMANCE
-- =============================================================================

\echo '5. AI WORKLOAD PERFORMANCE'
\echo '=========================='

-- AI analysis results performance (assuming table exists)
\echo 'AI Analysis Results Performance:'
SELECT 
    'AI Results Storage' as component,
    COUNT(*) as total_records,
    COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '1 hour') as records_last_hour,
    COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '1 day') as records_last_day,
    pg_size_pretty(pg_total_relation_size('ai_analysis_results')) as table_size,
    CASE 
        WHEN COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '1 hour') > 100 THEN '✓ HIGH ACTIVITY'
        WHEN COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '1 hour') > 10 THEN '⚠ MODERATE ACTIVITY'
        ELSE '○ LOW ACTIVITY'
    END as activity_level
FROM ai_analysis_results
WHERE EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'ai_analysis_results');

-- Video processing performance (assuming table exists)
\echo ''
\echo 'Video Processing Performance:'
SELECT 
    'Video Processing' as component,
    COUNT(*) as total_videos,
    COUNT(*) FILTER (WHERE processing_status = 'completed' AND processing_completed_at >= NOW() - INTERVAL '1 hour') as completed_last_hour,
    COUNT(*) FILTER (WHERE processing_status = 'processing') as currently_processing,
    COUNT(*) FILTER (WHERE processing_status = 'pending') as pending_queue,
    CASE 
        WHEN COUNT(*) FILTER (WHERE processing_status = 'processing') > 5 THEN '✓ HIGH THROUGHPUT'
        WHEN COUNT(*) FILTER (WHERE processing_status = 'processing') > 0 THEN '⚠ ACTIVE'
        ELSE '○ IDLE'
    END as status
FROM video_clips
WHERE EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'video_clips');

\echo ''

-- =============================================================================
-- 6. INDEX USAGE ANALYSIS
-- =============================================================================

\echo '6. INDEX USAGE ANALYSIS'
\echo '======================='

-- Index hit ratio
SELECT 
    'Index Performance' as category,
    schemaname,
    tablename,
    indexname,
    idx_scan as index_scans,
    idx_tup_read as tuples_read,
    idx_tup_fetch as tuples_fetched,
    pg_size_pretty(pg_relation_size(indexrelid)) as index_size,
    CASE 
        WHEN idx_scan = 0 THEN '✗ UNUSED'
        WHEN idx_scan < 100 THEN '⚠ LOW USAGE'
        ELSE '✓ ACTIVE'
    END as usage_status
FROM pg_stat_user_indexes 
WHERE schemaname = 'public'
ORDER BY idx_scan DESC, pg_relation_size(indexrelid) DESC
LIMIT 10;

-- Unused indexes (potential for removal)
\echo ''
\echo 'Unused Indexes (candidates for removal):'
SELECT 
    schemaname,
    tablename,
    indexname,
    pg_size_pretty(pg_relation_size(indexrelid)) as wasted_space
FROM pg_stat_user_indexes 
WHERE idx_scan = 0 
AND schemaname = 'public'
AND pg_relation_size(indexrelid) > 1024*1024  -- > 1MB
ORDER BY pg_relation_size(indexrelid) DESC;

\echo ''

-- =============================================================================
-- 7. BACKGROUND WRITER PERFORMANCE
-- =============================================================================

\echo '7. BACKGROUND WRITER PERFORMANCE'
\echo '================================='

-- Background writer statistics
SELECT 
    'Background Writer Stats' as component,
    checkpoints_timed as scheduled_checkpoints,
    checkpoints_req as requested_checkpoints,
    checkpoint_write_time as checkpoint_write_ms,
    checkpoint_sync_time as checkpoint_sync_ms,
    buffers_checkpoint,
    buffers_clean,
    buffers_backend,
    buffers_alloc,
    CASE 
        WHEN checkpoints_req::float / (checkpoints_timed + checkpoints_req) < 0.1 THEN '✓ OPTIMAL'
        WHEN checkpoints_req::float / (checkpoints_timed + checkpoints_req) < 0.3 THEN '⚠ ACCEPTABLE'
        ELSE '✗ TOO MANY FORCED CHECKPOINTS'
    END as checkpoint_health
FROM pg_stat_bgwriter;

\echo ''

-- =============================================================================
-- 8. LOCK ANALYSIS
-- =============================================================================

\echo '8. LOCK ANALYSIS'
\echo '================'

-- Current locks
SELECT 
    'Lock Analysis' as category,
    mode,
    COUNT(*) as lock_count
FROM pg_locks l
JOIN pg_stat_activity a ON l.pid = a.pid
WHERE a.datname = current_database()
GROUP BY mode
ORDER BY lock_count DESC;

-- Blocked queries
\echo ''
\echo 'Blocked Queries:'
WITH blocked_queries AS (
    SELECT COUNT(*) as blocked_count
    FROM pg_stat_activity
    WHERE wait_event_type = 'Lock'
    AND datname = current_database()
)
SELECT 
    blocked_count,
    CASE 
        WHEN blocked_count = 0 THEN '✓ NO BLOCKING'
        WHEN blocked_count <= 2 THEN '⚠ MINOR BLOCKING'
        ELSE '✗ SIGNIFICANT BLOCKING'
    END as status
FROM blocked_queries;

\echo ''

-- =============================================================================
-- 9. TABLE STATISTICS
-- =============================================================================

\echo '9. TABLE STATISTICS'
\echo '=================='

-- Largest tables
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as total_size,
    pg_size_pretty(pg_relation_size(schemaname||'.'||tablename)) as table_size,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename) - pg_relation_size(schemaname||'.'||tablename)) as index_size,
    ROUND(100.0 * (pg_total_relation_size(schemaname||'.'||tablename) - pg_relation_size(schemaname||'.'||tablename)) / pg_total_relation_size(schemaname||'.'||tablename), 1) as index_ratio_percent
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC 
LIMIT 10;

\echo ''

-- =============================================================================
-- 10. AUTOVACUUM MONITORING
-- =============================================================================

\echo '10. AUTOVACUUM MONITORING'
\echo '========================='

-- Autovacuum activity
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
    autoanalyze_count,
    CASE 
        WHEN last_autovacuum IS NULL THEN '⚠ NEVER VACUUMED'
        WHEN last_autovacuum < NOW() - INTERVAL '1 week' THEN '⚠ VACUUM OVERDUE'
        ELSE '✓ RECENT VACUUM'
    END as vacuum_status
FROM pg_stat_user_tables 
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
LIMIT 10;

\echo ''

-- =============================================================================
-- 11. PERFORMANCE SUMMARY DASHBOARD
-- =============================================================================

\echo '11. PERFORMANCE SUMMARY DASHBOARD'
\echo '=================================='

-- Overall system health
WITH performance_metrics AS (
    SELECT 
        -- Cache hit ratio
        (SELECT ROUND(100.0 * blks_hit / (blks_hit + blks_read), 2) 
         FROM pg_stat_database WHERE datname = current_database()) as cache_hit_ratio,
        
        -- Connection usage
        (SELECT ROUND(100.0 * COUNT(*) / (SELECT setting::int FROM pg_settings WHERE name = 'max_connections'), 1)
         FROM pg_stat_activity WHERE datname = current_database()) as connection_usage,
         
        -- Slow query count
        (SELECT COUNT(*) FROM pg_stat_statements WHERE mean_time > 1000) as slow_queries,
        
        -- Blocked queries
        (SELECT COUNT(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' AND datname = current_database()) as blocked_queries
)
SELECT 
    'PERFORMANCE DASHBOARD' as summary,
    cache_hit_ratio || '%' as cache_hit_ratio,
    connection_usage || '%' as connection_usage,
    slow_queries as slow_queries_count,
    blocked_queries as blocked_queries_count,
    CASE 
        WHEN cache_hit_ratio >= 95 AND connection_usage < 80 AND slow_queries < 10 AND blocked_queries = 0 THEN '✓ EXCELLENT'
        WHEN cache_hit_ratio >= 90 AND connection_usage < 90 AND slow_queries < 25 AND blocked_queries <= 2 THEN '⚠ GOOD'
        ELSE '✗ NEEDS ATTENTION'
    END as overall_health
FROM performance_metrics;

\echo ''
\echo '=== OPTIMIZATION VALIDATION ==='

-- Compare with baseline expectations
SELECT 
    'Optimization Success Validation' as validation_category,
    CASE 
        WHEN (SELECT ROUND(100.0 * blks_hit / (blks_hit + blks_read), 2) FROM pg_stat_database WHERE datname = current_database()) >= 95 
        THEN '✓ Cache hit ratio target achieved (>95%)'
        ELSE '✗ Cache hit ratio below target (<95%)'
    END as cache_validation,
    CASE 
        WHEN (SELECT COUNT(*) FROM pg_stat_statements WHERE mean_time > 1000) < 10 
        THEN '✓ Slow query target achieved (<10 queries >1s)'
        ELSE '✗ Too many slow queries (>10 queries >1s)'
    END as query_validation,
    CASE 
        WHEN (SELECT setting::bigint FROM pg_settings WHERE name = 'shared_buffers') >= 1048576 
        THEN '✓ Memory optimization applied (shared_buffers >= 1GB)'
        ELSE '✗ Memory optimization not applied'
    END as memory_validation;

\echo ''
\echo '=== MONITORING COMPLETE ==='
\echo 'Monitoring completed at: ' :current_timestamp
\echo ''
\echo 'RECOMMENDED ACTIONS:'
\echo '- Review any items marked with ✗ or ⚠'
\echo '- Monitor cache hit ratio daily (target: >95%)'
\echo '- Investigate slow queries (target: <1 second average)'
\echo '- Ensure connection usage stays below 80%'
\echo '- Schedule weekly ANALYZE for critical tables'
\echo ''