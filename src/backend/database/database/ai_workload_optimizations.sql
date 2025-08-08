-- Auriel AI Database Optimizations for AI Workloads
-- Production-grade optimizations for 52+ AI systems processing video data

-- Enable timing to measure optimization impact
\timing on

-- Create advanced indexes for AI query patterns
BEGIN;

-- AI Analysis Results - Critical for real-time AI system queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_results_system_type_time
ON ai_analysis_results(ai_system_name, analysis_type, created_at DESC)
WHERE confidence_score > 0.5;

-- Video processing optimization indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_processing_compound
ON videos(processing_status, user_id, created_at DESC)
WHERE processing_status IN ('pending', 'processing', 'failed');

-- Clip selection optimization
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clips_selection_optimization
ON video_clips(video_id, ai_confidence_score DESC, viral_prediction_score DESC)
WHERE ai_confidence_score > 0.7;

-- Processing jobs queue optimization
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_processing_jobs_queue
ON processing_jobs(status, priority DESC, created_at)
WHERE status IN ('pending', 'processing')
AND expires_at > CURRENT_TIMESTAMP;

-- AI systems health monitoring
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_systems_health_monitoring
ON ai_systems_status(system_name, status, health_score DESC, last_heartbeat DESC);

-- Viral predictions platform-specific optimization
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_viral_predictions_platform_optimization
ON viral_predictions(platform, viral_score DESC, confidence_level DESC, created_at DESC);

COMMIT;

-- Materialized views for performance-critical queries
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_ai_system_performance AS
SELECT 
    ai_system_name,
    COUNT(*) as total_analyses,
    AVG(confidence_score) as avg_confidence,
    AVG(processing_time_ms) as avg_processing_time,
    COUNT(CASE WHEN confidence_score > 0.8 THEN 1 END) as high_confidence_count,
    MAX(created_at) as last_analysis
FROM ai_analysis_results
WHERE created_at > CURRENT_TIMESTAMP - INTERVAL '7 days'
GROUP BY ai_system_name;

CREATE UNIQUE INDEX ON mv_ai_system_performance(ai_system_name);

-- Materialized view for clip performance metrics
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_clip_performance_summary AS
SELECT 
    c.id as clip_id,
    c.video_id,
    c.duration,
    c.ai_confidence_score,
    c.viral_prediction_score,
    COUNT(ar.id) as analysis_count,
    AVG(ar.confidence_score) as avg_analysis_confidence,
    MAX(ar.created_at) as last_analyzed
FROM video_clips c
LEFT JOIN ai_analysis_results ar ON ar.clip_id = c.id
WHERE c.created_at > CURRENT_TIMESTAMP - INTERVAL '30 days'
GROUP BY c.id, c.video_id, c.duration, c.ai_confidence_score, c.viral_prediction_score;

CREATE UNIQUE INDEX ON mv_clip_performance_summary(clip_id);

-- Function to refresh materialized views
CREATE OR REPLACE FUNCTION refresh_ai_performance_views()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_ai_system_performance;
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_clip_performance_summary;
    
    -- Log refresh
    INSERT INTO performance_monitoring.metrics (metric_type, metric_name, metric_value, metric_unit)
    VALUES ('maintenance', 'materialized_views_refreshed', 1, 'count');
END;
$$ LANGUAGE plpgsql;

-- Advanced query optimization settings
ALTER SYSTEM SET random_page_cost = 1.1;  -- SSD optimization
ALTER SYSTEM SET seq_page_cost = 1.0;
ALTER SYSTEM SET cpu_tuple_cost = 0.01;
ALTER SYSTEM SET cpu_index_tuple_cost = 0.005;
ALTER SYSTEM SET cpu_operator_cost = 0.0025;

-- Parallel query optimization for AI workloads
ALTER SYSTEM SET force_parallel_mode = off;
ALTER SYSTEM SET parallel_leader_participation = on;
ALTER SYSTEM SET min_parallel_table_scan_size = '8MB';
ALTER SYSTEM SET min_parallel_index_scan_size = '512kB';

-- Memory optimization for AI queries
ALTER SYSTEM SET temp_buffers = '32MB';
ALTER SYSTEM SET max_prepared_transactions = 0;

-- Vacuum and analyze optimization
ALTER SYSTEM SET autovacuum_vacuum_scale_factor = 0.05;
ALTER SYSTEM SET autovacuum_analyze_scale_factor = 0.025;
ALTER SYSTEM SET autovacuum_vacuum_cost_delay = 2;
ALTER SYSTEM SET autovacuum_vacuum_cost_limit = 400;

-- WAL optimization for write-heavy AI workloads
ALTER SYSTEM SET wal_writer_delay = '100ms';
ALTER SYSTEM SET wal_writer_flush_after = '1MB';
ALTER SYSTEM SET commit_siblings = 5;

-- Checkpoint optimization
ALTER SYSTEM SET checkpoint_warning = '5min';
ALTER SYSTEM SET checkpoint_flush_after = '256kB';

-- Table-specific optimizations
-- Set fillfactor for frequently updated tables
ALTER TABLE videos SET (fillfactor = 80);
ALTER TABLE video_clips SET (fillfactor = 75);
ALTER TABLE ai_analysis_results SET (fillfactor = 95);  -- Mostly INSERT
ALTER TABLE processing_jobs SET (fillfactor = 70);  -- Frequent updates

-- Partition setup for high-volume tables (time-based partitioning)
-- AI analysis results partitioning by month
DO $$
DECLARE
    start_date date;
    end_date date;
    partition_name text;
BEGIN
    -- Create partitioned table if not exists
    IF NOT EXISTS (
        SELECT 1 FROM pg_class c 
        JOIN pg_namespace n ON n.oid = c.relnamespace 
        WHERE n.nspname = 'public' AND c.relname = 'ai_analysis_results_partitioned'
    ) THEN
        -- Create partitioned version
        CREATE TABLE ai_analysis_results_partitioned (
            LIKE ai_analysis_results INCLUDING ALL
        ) PARTITION BY RANGE (created_at);
        
        -- Create monthly partitions for current year
        FOR i IN 1..12 LOOP
            start_date := date_trunc('month', CURRENT_DATE - INTERVAL '6 months') + (i-1) * INTERVAL '1 month';
            end_date := start_date + INTERVAL '1 month';
            partition_name := 'ai_analysis_results_' || to_char(start_date, 'YYYY_MM');
            
            EXECUTE format('CREATE TABLE %I PARTITION OF ai_analysis_results_partitioned
                           FOR VALUES FROM (%L) TO (%L)', 
                           partition_name, start_date, end_date);
        END LOOP;
    END IF;
END $$;

-- Performance monitoring queries
CREATE OR REPLACE FUNCTION get_ai_performance_summary()
RETURNS TABLE (
    metric_name text,
    current_value numeric,
    status text,
    recommendation text
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        'Cache Hit Ratio'::text,
        ROUND((blks_hit::numeric / NULLIF(blks_hit + blks_read, 0)) * 100, 2),
        CASE 
            WHEN (blks_hit::numeric / NULLIF(blks_hit + blks_read, 0)) * 100 > 95 THEN 'GOOD'
            WHEN (blks_hit::numeric / NULLIF(blks_hit + blks_read, 0)) * 100 > 90 THEN 'WARNING'
            ELSE 'CRITICAL'
        END,
        CASE 
            WHEN (blks_hit::numeric / NULLIF(blks_hit + blks_read, 0)) * 100 <= 90 THEN 'Increase shared_buffers'
            ELSE 'Cache performance is good'
        END
    FROM pg_stat_database 
    WHERE datname = current_database()
    
    UNION ALL
    
    SELECT 
        'Index Hit Ratio'::text,
        ROUND((idx_blks_hit::numeric / NULLIF(idx_blks_hit + idx_blks_read, 0)) * 100, 2),
        CASE 
            WHEN (idx_blks_hit::numeric / NULLIF(idx_blks_hit + idx_blks_read, 0)) * 100 > 95 THEN 'GOOD'
            WHEN (idx_blks_hit::numeric / NULLIF(idx_blks_hit + idx_blks_read, 0)) * 100 > 90 THEN 'WARNING'
            ELSE 'CRITICAL'
        END,
        CASE 
            WHEN (idx_blks_hit::numeric / NULLIF(idx_blks_hit + idx_blks_read, 0)) * 100 <= 90 THEN 'Review index usage and query patterns'
            ELSE 'Index performance is good'
        END
    FROM pg_stat_database 
    WHERE datname = current_database()
    
    UNION ALL
    
    SELECT 
        'Active AI Systems'::text,
        COUNT(*)::numeric,
        CASE 
            WHEN COUNT(*) >= 50 THEN 'GOOD'
            WHEN COUNT(*) >= 40 THEN 'WARNING'
            ELSE 'CRITICAL'
        END,
        CASE 
            WHEN COUNT(*) < 40 THEN 'Check AI system connectivity and health'
            ELSE 'AI systems are running normally'
        END
    FROM ai_systems_status 
    WHERE status = 'active' 
    AND last_heartbeat > now() - interval '5 minutes'
    
    UNION ALL
    
    SELECT 
        'Pending Processing Jobs'::text,
        COUNT(*)::numeric,
        CASE 
            WHEN COUNT(*) < 50 THEN 'GOOD'
            WHEN COUNT(*) < 200 THEN 'WARNING'
            ELSE 'CRITICAL'
        END,
        CASE 
            WHEN COUNT(*) >= 200 THEN 'Scale up processing workers'
            WHEN COUNT(*) >= 50 THEN 'Monitor processing queue'
            ELSE 'Processing queue is healthy'
        END
    FROM processing_jobs 
    WHERE status = 'pending' 
    AND expires_at > now();
END;
$$ LANGUAGE plpgsql;

-- Query to identify slow queries for optimization
CREATE OR REPLACE FUNCTION get_slow_queries_report()
RETURNS TABLE (
    query_text text,
    calls bigint,
    total_time_minutes numeric,
    mean_time_ms numeric,
    rows_per_call numeric
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        substring(query for 200) as query_text,
        calls,
        ROUND(total_time / 60000, 2) as total_time_minutes,
        ROUND(mean_time, 2) as mean_time_ms,
        ROUND(rows::numeric / NULLIF(calls, 0), 0) as rows_per_call
    FROM pg_stat_statements
    WHERE query NOT LIKE '%pg_stat_statements%'
    AND mean_time > 100  -- Focus on queries > 100ms
    ORDER BY mean_time DESC
    LIMIT 20;
END;
$$ LANGUAGE plpgsql;

-- Maintenance procedures
CREATE OR REPLACE FUNCTION maintenance_ai_database()
RETURNS text AS $$
DECLARE
    result text := '';
    rec record;
BEGIN
    -- Refresh materialized views
    PERFORM refresh_ai_performance_views();
    result := result || 'Materialized views refreshed. ';
    
    -- Update table statistics for AI-critical tables
    ANALYZE videos, video_clips, ai_analysis_results, processing_jobs, ai_systems_status;
    result := result || 'Statistics updated for critical tables. ';
    
    -- Clean up old performance monitoring data
    DELETE FROM performance_monitoring.metrics 
    WHERE timestamp < CURRENT_TIMESTAMP - INTERVAL '30 days';
    
    GET DIAGNOSTICS rec = ROW_COUNT;
    result := result || format('Cleaned up %s old performance metrics. ', rec);
    
    -- Clean up completed processing jobs older than 7 days
    DELETE FROM processing_jobs 
    WHERE status IN ('completed', 'failed')
    AND completed_at < CURRENT_TIMESTAMP - INTERVAL '7 days';
    
    GET DIAGNOSTICS rec = ROW_COUNT;
    result := result || format('Cleaned up %s old processing jobs. ', rec);
    
    -- Reset pg_stat_statements if it's getting too full
    IF (SELECT COUNT(*) FROM pg_stat_statements) > 5000 THEN
        SELECT pg_stat_statements_reset();
        result := result || 'Reset pg_stat_statements due to size. ';
    END IF;
    
    RETURN result;
END;
$$ LANGUAGE plpgsql;

-- Schedule periodic maintenance (requires pg_cron extension)
-- SELECT cron.schedule('ai-database-maintenance', '0 2 * * *', 'SELECT maintenance_ai_database();');

-- Final optimization: reload configuration
SELECT pg_reload_conf();

-- Performance test queries
\echo 'Running performance validation queries...'

-- Test AI analysis query performance
EXPLAIN (ANALYZE, BUFFERS) 
SELECT 
    ar.ai_system_name,
    ar.analysis_type,
    AVG(ar.confidence_score) as avg_confidence,
    COUNT(*) as analysis_count
FROM ai_analysis_results ar
JOIN video_clips c ON c.id = ar.clip_id
WHERE ar.created_at > CURRENT_TIMESTAMP - INTERVAL '1 day'
AND ar.confidence_score > 0.7
GROUP BY ar.ai_system_name, ar.analysis_type
ORDER BY avg_confidence DESC;

-- Test video processing queue query performance
EXPLAIN (ANALYZE, BUFFERS)
SELECT 
    pj.job_type,
    pj.status,
    pj.priority,
    v.title,
    pj.created_at
FROM processing_jobs pj
JOIN videos v ON v.id = pj.video_id
WHERE pj.status IN ('pending', 'processing')
AND pj.expires_at > CURRENT_TIMESTAMP
ORDER BY pj.priority DESC, pj.created_at
LIMIT 50;

\timing off

-- Display optimization summary
SELECT 'PostgreSQL AI Workload Optimizations Applied Successfully' as status;

-- Show current performance summary
SELECT * FROM get_ai_performance_summary();

\echo 'Database optimization complete. Monitor performance and adjust as needed.'