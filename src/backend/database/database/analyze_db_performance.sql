-- Auriel AI Database Performance Analysis
-- ========================================

-- Switch to auriel_ai_db
\c auriel_ai_db

-- 1. Check if required extensions exist
SELECT * FROM pg_extension WHERE extname IN ('pg_stat_statements', 'pg_trgm', 'uuid-ossp');

-- 2. Connection Statistics
SELECT 
    count(*) as total_connections,
    state,
    count(*) FILTER (WHERE wait_event_type IS NOT NULL) as waiting
FROM pg_stat_activity
WHERE datname = 'auriel_ai_db'
GROUP BY state;

-- 3. Cache Hit Ratio
SELECT 
    sum(heap_blks_hit)::numeric / NULLIF(sum(heap_blks_hit) + sum(heap_blks_read), 0) * 100 as heap_cache_hit_ratio,
    sum(idx_blks_hit)::numeric / NULLIF(sum(idx_blks_hit) + sum(idx_blks_read), 0) * 100 as index_cache_hit_ratio
FROM pg_statio_user_tables;

-- 4. Table Sizes
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as total_size,
    n_live_tup as rows,
    n_dead_tup as dead_rows,
    last_vacuum,
    last_autovacuum
FROM pg_stat_user_tables
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- 5. Index Usage
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan,
    pg_size_pretty(pg_relation_size(indexrelid)) as size
FROM pg_stat_user_indexes
ORDER BY idx_scan;

-- 6. Missing Indexes (high seq scan tables)
SELECT 
    schemaname,
    tablename,
    seq_scan,
    idx_scan,
    n_live_tup,
    seq_scan::numeric / NULLIF(seq_scan + idx_scan, 0) * 100 as seq_scan_pct
FROM pg_stat_user_tables
WHERE n_live_tup > 100
ORDER BY seq_scan_pct DESC NULLS LAST;

-- 7. Configuration
SELECT name, setting, unit 
FROM pg_settings 
WHERE name IN ('shared_buffers', 'effective_cache_size', 'work_mem', 'maintenance_work_mem', 'max_connections');

-- 8. Database Stats
SELECT 
    datname,
    numbackends,
    xact_commit,
    xact_rollback,
    blks_read,
    blks_hit,
    tup_returned,
    tup_fetched,
    tup_inserted,
    tup_updated,
    tup_deleted
FROM pg_stat_database
WHERE datname = 'auriel_ai_db';

-- 9. Check for missing Auriel AI specific tables
SELECT 'Missing Core Tables:' as check_type;
SELECT 
    unnest(ARRAY[
        'videos', 'clips', 'ai_analysis_results', 'video_processing_status',
        'users', 'teams', 'exports', 'platform_presets', 'ai_systems'
    ]) AS expected_table
EXCEPT
SELECT tablename FROM pg_tables WHERE schemaname = 'public';