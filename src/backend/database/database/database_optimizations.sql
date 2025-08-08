-- Auriel AI Database Performance Optimizations
-- Apply these settings after the schema is created for optimal performance

-- PostgreSQL Configuration Optimizations
-- These should be applied to postgresql.conf or via ALTER SYSTEM

-- Memory Settings (for 8GB RAM server, adjust proportionally)
ALTER SYSTEM SET shared_buffers = '2GB';
ALTER SYSTEM SET work_mem = '32MB';
ALTER SYSTEM SET maintenance_work_mem = '512MB';
ALTER SYSTEM SET effective_cache_size = '6GB';

-- Connection Settings
ALTER SYSTEM SET max_connections = 200;
ALTER SYSTEM SET max_prepared_transactions = 100;

-- Query Planner Settings
ALTER SYSTEM SET random_page_cost = 1.1;  -- For SSD storage
ALTER SYSTEM SET effective_io_concurrency = 200;  -- For SSD storage
ALTER SYSTEM SET default_statistics_target = 100;

-- Parallel Query Execution
ALTER SYSTEM SET max_parallel_workers_per_gather = 4;
ALTER SYSTEM SET max_parallel_workers = 8;
ALTER SYSTEM SET max_parallel_maintenance_workers = 4;
ALTER SYSTEM SET parallel_leader_participation = on;

-- Write Performance
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET checkpoint_timeout = '15min';

-- Autovacuum Tuning
ALTER SYSTEM SET autovacuum_max_workers = 4;
ALTER SYSTEM SET autovacuum_naptime = '30s';
ALTER SYSTEM SET autovacuum_vacuum_scale_factor = 0.05;
ALTER SYSTEM SET autovacuum_analyze_scale_factor = 0.02;

-- JIT Compilation
ALTER SYSTEM SET jit = on;
ALTER SYSTEM SET jit_above_cost = 100000;

-- Statement Timeout (30 seconds for web requests)
ALTER SYSTEM SET statement_timeout = '30s';

-- Lock Timeout (5 seconds)
ALTER SYSTEM SET lock_timeout = '5s';

-- Apply configuration changes (requires restart)
SELECT pg_reload_conf();

-- Create additional indexes for common query patterns

-- Covering index for video listing queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_listing 
ON video_projects(user_id, created_at DESC) 
INCLUDE (title, thumbnail_url, duration_seconds, processing_status);

-- Index for finding videos ready for AI processing
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_ready_for_ai 
ON video_projects(id, file_path) 
WHERE processing_status = 'completed' 
AND NOT EXISTS (
    SELECT 1 FROM ai_analysis_results 
    WHERE video_id = video_projects.id
);

-- Composite index for clip selection workflow
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clips_selection 
ON video_clips(video_id, status, ai_confidence DESC) 
INCLUDE (start_time, end_time, title);

-- Index for export queue processing
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_export_queue 
ON export_jobs(status, created_at) 
WHERE status IN ('pending', 'processing');

-- Create monitoring and maintenance functions

-- Function to analyze query performance
CREATE OR REPLACE FUNCTION query_performance_stats()
RETURNS TABLE(
    query_pattern TEXT,
    calls BIGINT,
    total_time NUMERIC,
    mean_time NUMERIC,
    max_time NUMERIC,
    rows_returned BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        regexp_replace(query, '\d+', 'N', 'g') as query_pattern,
        sum(calls)::BIGINT as calls,
        round(sum(total_time)::NUMERIC, 2) as total_time,
        round((sum(total_time) / sum(calls))::NUMERIC, 2) as mean_time,
        round(max(max_time)::NUMERIC, 2) as max_time,
        sum(rows)::BIGINT as rows_returned
    FROM pg_stat_statements
    WHERE query NOT LIKE '%pg_stat_statements%'
    GROUP BY regexp_replace(query, '\d+', 'N', 'g')
    HAVING sum(calls) > 10
    ORDER BY sum(total_time) DESC
    LIMIT 20;
END;
$$ LANGUAGE plpgsql;

-- Function to check table cache performance
CREATE OR REPLACE FUNCTION table_cache_performance()
RETURNS TABLE(
    schemaname NAME,
    tablename NAME,
    heap_cache_hit_ratio NUMERIC,
    index_cache_hit_ratio NUMERIC,
    table_size TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        t.schemaname,
        t.tablename,
        CASE 
            WHEN (heap_blks_hit + heap_blks_read) = 0 THEN 0
            ELSE round((heap_blks_hit::NUMERIC / (heap_blks_hit + heap_blks_read)) * 100, 2)
        END as heap_cache_hit_ratio,
        CASE 
            WHEN (idx_blks_hit + idx_blks_read) = 0 THEN 0
            ELSE round((idx_blks_hit::NUMERIC / (idx_blks_hit + idx_blks_read)) * 100, 2)
        END as index_cache_hit_ratio,
        pg_size_pretty(pg_total_relation_size(t.schemaname||'.'||t.tablename)) as table_size
    FROM pg_statio_user_tables t
    WHERE t.schemaname = 'public'
    ORDER BY (heap_blks_read + idx_blks_read) DESC;
END;
$$ LANGUAGE plpgsql;

-- Function to find unused indexes
CREATE OR REPLACE FUNCTION index_usage_stats()
RETURNS TABLE(
    schemaname NAME,
    tablename NAME,
    indexname NAME,
    index_size TEXT,
    usage_ratio NUMERIC
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        s.schemaname,
        s.tablename,
        s.indexname,
        pg_size_pretty(pg_relation_size(s.indexrelid)) as index_size,
        CASE 
            WHEN (s.idx_scan + s.idx_tup_read + s.idx_tup_fetch) = 0 THEN 0
            ELSE round((s.idx_scan::NUMERIC / (s.idx_scan + seq_scan)) * 100, 2)
        END as usage_ratio
    FROM pg_stat_user_indexes s
    JOIN pg_stat_user_tables t ON s.tablename = t.tablename AND s.schemaname = t.schemaname
    WHERE s.schemaname = 'public'
    ORDER BY usage_ratio ASC, pg_relation_size(s.indexrelid) DESC;
END;
$$ LANGUAGE plpgsql;

-- Function to monitor connection pool efficiency
CREATE OR REPLACE FUNCTION connection_pool_stats()
RETURNS TABLE(
    metric TEXT,
    value BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 'total_connections'::TEXT, count(*)::BIGINT FROM pg_stat_activity
    UNION ALL
    SELECT 'active_connections'::TEXT, count(*)::BIGINT FROM pg_stat_activity WHERE state = 'active'
    UNION ALL
    SELECT 'idle_connections'::TEXT, count(*)::BIGINT FROM pg_stat_activity WHERE state = 'idle'
    UNION ALL
    SELECT 'idle_in_transaction'::TEXT, count(*)::BIGINT FROM pg_stat_activity WHERE state = 'idle in transaction'
    UNION ALL
    SELECT 'waiting_connections'::TEXT, count(*)::BIGINT FROM pg_stat_activity WHERE wait_event IS NOT NULL;
END;
$$ LANGUAGE plpgsql;

-- Create maintenance procedures

-- Procedure to update table statistics
CREATE OR REPLACE PROCEDURE update_table_statistics()
LANGUAGE plpgsql
AS $$
DECLARE
    r RECORD;
BEGIN
    FOR r IN 
        SELECT schemaname, tablename 
        FROM pg_tables 
        WHERE schemaname = 'public'
    LOOP
        EXECUTE format('ANALYZE %I.%I', r.schemaname, r.tablename);
    END LOOP;
END;
$$;

-- Procedure to refresh materialized views
CREATE OR REPLACE PROCEDURE refresh_materialized_views()
LANGUAGE plpgsql
AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY top_clips_by_confidence;
    REFRESH MATERIALIZED VIEW CONCURRENTLY video_processing_stats;
END;
$$;

-- Create scheduled maintenance job (using pg_cron if available)
-- This would be executed outside this script in production
-- SELECT cron.schedule('refresh-views', '*/15 * * * *', 'CALL refresh_materialized_views()');
-- SELECT cron.schedule('update-stats', '0 */4 * * *', 'CALL update_table_statistics()');

-- Create monitoring views

-- Real-time query monitoring
CREATE OR REPLACE VIEW active_queries AS
SELECT 
    pid,
    usename,
    application_name,
    client_addr,
    query_start,
    state_change,
    wait_event_type,
    wait_event,
    state,
    query
FROM pg_stat_activity
WHERE state != 'idle'
ORDER BY query_start;

-- Table bloat monitoring
CREATE OR REPLACE VIEW table_bloat AS
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS total_size,
    pg_size_pretty(pg_relation_size(schemaname||'.'||tablename)) AS table_size,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename) - pg_relation_size(schemaname||'.'||tablename)) AS indexes_size,
    round(100 * pg_total_relation_size(schemaname||'.'||tablename) / NULLIF(sum(pg_total_relation_size(schemaname||'.'||tablename)) OVER (), 0), 2) AS percent_of_total
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Long running queries view
CREATE OR REPLACE VIEW long_running_queries AS
SELECT 
    pid,
    usename,
    application_name,
    now() - query_start AS duration,
    wait_event_type,
    wait_event,
    state,
    query
FROM pg_stat_activity
WHERE state != 'idle'
    AND query_start < now() - interval '5 minutes'
ORDER BY duration DESC;

-- Create helper functions for application

-- Function to get video processing metrics
CREATE OR REPLACE FUNCTION get_processing_metrics(
    p_time_range INTERVAL DEFAULT '1 hour'
)
RETURNS TABLE(
    total_videos BIGINT,
    completed_videos BIGINT,
    failed_videos BIGINT,
    avg_processing_time INTERVAL,
    success_rate NUMERIC
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(*)::BIGINT as total_videos,
        COUNT(*) FILTER (WHERE processing_status = 'completed')::BIGINT as completed_videos,
        COUNT(*) FILTER (WHERE processing_status = 'failed')::BIGINT as failed_videos,
        AVG(processed_at - created_at) as avg_processing_time,
        ROUND(COUNT(*) FILTER (WHERE processing_status = 'completed')::NUMERIC / NULLIF(COUNT(*), 0) * 100, 2) as success_rate
    FROM video_projects
    WHERE created_at > NOW() - p_time_range;
END;
$$ LANGUAGE plpgsql;

-- Function to get AI system performance
CREATE OR REPLACE FUNCTION get_ai_system_performance()
RETURNS TABLE(
    ai_system VARCHAR(100),
    total_analyses BIGINT,
    avg_processing_time_ms NUMERIC,
    avg_confidence NUMERIC,
    error_rate NUMERIC
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        a.ai_system,
        COUNT(*)::BIGINT as total_analyses,
        ROUND(AVG(processing_time_ms)::NUMERIC, 2) as avg_processing_time_ms,
        ROUND(AVG(confidence)::NUMERIC, 2) as avg_confidence,
        ROUND(COUNT(*) FILTER (WHERE error_message IS NOT NULL)::NUMERIC / COUNT(*) * 100, 2) as error_rate
    FROM ai_analysis_results a
    GROUP BY a.ai_system
    ORDER BY total_analyses DESC;
END;
$$ LANGUAGE plpgsql;

-- Optimize existing queries with prepared statements

-- Prepare common queries
PREPARE get_user_videos (UUID) AS
SELECT 
    id, title, thumbnail_url, duration_seconds, 
    processing_status, created_at
FROM video_projects
WHERE user_id = $1
ORDER BY created_at DESC
LIMIT 50;

PREPARE get_video_clips (UUID) AS
SELECT 
    id, title, start_time, end_time, 
    ai_confidence, status, tags
FROM video_clips
WHERE video_id = $1
ORDER BY ai_confidence DESC, start_time ASC;

PREPARE get_pending_jobs AS
SELECT 
    id, video_id, job_type, priority, payload
FROM processing_queue
WHERE status = 'pending'
ORDER BY priority DESC, created_at ASC
LIMIT 10;

-- Create database maintenance alerts

-- Function to check for issues
CREATE OR REPLACE FUNCTION check_database_health()
RETURNS TABLE(
    check_name TEXT,
    status TEXT,
    details TEXT
) AS $$
BEGIN
    RETURN QUERY
    -- Check cache hit ratio
    SELECT 
        'Cache Hit Ratio'::TEXT,
        CASE 
            WHEN ratio > 0.95 THEN 'OK'
            WHEN ratio > 0.90 THEN 'WARNING'
            ELSE 'CRITICAL'
        END,
        format('Current ratio: %s%%', round(ratio * 100, 2))::TEXT
    FROM (
        SELECT sum(heap_blks_hit)::NUMERIC / NULLIF(sum(heap_blks_hit) + sum(heap_blks_read), 0) as ratio
        FROM pg_statio_user_tables
    ) t
    
    UNION ALL
    
    -- Check connection usage
    SELECT 
        'Connection Usage'::TEXT,
        CASE 
            WHEN conn_pct < 0.5 THEN 'OK'
            WHEN conn_pct < 0.8 THEN 'WARNING'
            ELSE 'CRITICAL'
        END,
        format('%s of %s connections used', current_connections, max_connections)::TEXT
    FROM (
        SELECT 
            count(*) as current_connections,
            current_setting('max_connections')::INT as max_connections,
            count(*)::NUMERIC / current_setting('max_connections')::NUMERIC as conn_pct
        FROM pg_stat_activity
    ) t
    
    UNION ALL
    
    -- Check for long running queries
    SELECT 
        'Long Running Queries'::TEXT,
        CASE 
            WHEN count(*) = 0 THEN 'OK'
            WHEN count(*) < 5 THEN 'WARNING'
            ELSE 'CRITICAL'
        END,
        format('%s queries running > 5 minutes', count(*))::TEXT
    FROM pg_stat_activity
    WHERE state = 'active' 
    AND query_start < now() - interval '5 minutes';
END;
$$ LANGUAGE plpgsql;

-- Performance baseline measurements
DO $$
BEGIN
    RAISE NOTICE 'Database optimizations applied successfully';
    RAISE NOTICE 'Run SELECT * FROM check_database_health() to verify';
    RAISE NOTICE 'Restart PostgreSQL to apply all configuration changes';
END
$$;