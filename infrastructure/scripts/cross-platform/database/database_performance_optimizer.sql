-- Auriel AI Database Performance Optimizer for 52 AI Systems
-- Production-scale optimization for high-throughput video processing
-- Target: Support millions of concurrent AI analyses with 4GB+ memory

\echo '🚀 AURIEL AI DATABASE PERFORMANCE OPTIMIZER'
\echo '=============================================='
\echo 'Optimizing for 52 AI systems + real-time video processing'
\echo ''

-- 1. ADVANCED INDEXING STRATEGY FOR AI WORKLOADS
\echo '1. CREATING ADVANCED AI-OPTIMIZED INDEXES'
\echo '------------------------------------------'

-- Composite indexes for AI system queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_results_system_video_confidence 
ON ai_analysis_results(ai_system_name, video_id, confidence_score DESC) 
WHERE confidence_score > 0.5;

-- Specialized indexes for video processing pipeline
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_processing_priority 
ON videos(processing_status, created_at) 
WHERE processing_status IN ('pending', 'processing', 'queued');

-- Partial indexes for high-value clips
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clips_high_viral_score 
ON video_clips(viral_prediction_score DESC, video_id) 
WHERE viral_prediction_score > 0.8;

-- Time-based partitioning support indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_results_created_system 
ON ai_analysis_results(created_at DESC, ai_system_name) 
WHERE created_at > CURRENT_DATE - INTERVAL '30 days';

-- Multi-column GIN indexes for complex JSON queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_results_complex_gin 
ON ai_analysis_results USING GIN(
    (results_data -> 'features'), 
    (results_data -> 'tags')
);

-- Expression indexes for calculated fields
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clips_duration_calculated 
ON video_clips((end_time - start_time)) 
WHERE (end_time - start_time) BETWEEN 15 AND 120;

\echo 'Advanced AI-optimized indexes created'

-- 2. QUERY PERFORMANCE OPTIMIZATIONS
\echo ''
\echo '2. APPLYING QUERY PERFORMANCE OPTIMIZATIONS'
\echo '--------------------------------------------'

-- Update planner statistics for better query optimization
ALTER SYSTEM SET default_statistics_target = 1000;  -- Higher for AI workloads
ALTER SYSTEM SET constraint_exclusion = 'partition';
ALTER SYSTEM SET enable_partitionwise_join = on;
ALTER SYSTEM SET enable_partitionwise_aggregate = on;

-- Cost-based optimizer tuning for SSD + AI workloads
ALTER SYSTEM SET random_page_cost = 1.0;  -- SSD optimization
ALTER SYSTEM SET seq_page_cost = 1.0;
ALTER SYSTEM SET cpu_tuple_cost = 0.005;  -- Lower for fast CPU processing
ALTER SYSTEM SET cpu_index_tuple_cost = 0.0025;
ALTER SYSTEM SET cpu_operator_cost = 0.001;

\echo 'Query planner optimized for AI workloads'

-- 3. CONNECTION POOLING OPTIMIZATION
\echo ''
\echo '3. OPTIMIZING CONNECTION POOLING FOR 52 AI SYSTEMS'
\echo '---------------------------------------------------'

-- Calculate optimal connection settings
-- 52 AI systems * 2 connections each + 20 user connections + 30 background = 154 total
-- With safety margin: 200 connections (current setting is good)

-- Verify current connection limits
SELECT 
    'Max Connections' as setting,
    setting as current_value,
    '200 (optimal for 52 AI systems)' as recommended
FROM pg_settings WHERE name = 'max_connections'

UNION ALL

SELECT 
    'Current Active',
    count(*)::text,
    'Should be < 150'
FROM pg_stat_activity WHERE state = 'active';

\echo 'Connection pooling analysis complete'

-- 4. MEMORY ALLOCATION OPTIMIZATION
\echo ''
\echo '4. OPTIMIZING MEMORY FOR 4GB+ WORKLOADS'
\echo '----------------------------------------'

-- Verify current memory settings
SELECT 
    name,
    setting,
    unit,
    CASE 
        WHEN name = 'shared_buffers' AND setting::int * 8192 < 1073741824 
        THEN 'INCREASE TO 1GB'
        WHEN name = 'work_mem' AND setting::int < 32768 
        THEN 'INCREASE TO 32MB'
        WHEN name = 'maintenance_work_mem' AND setting::int < 262144 
        THEN 'INCREASE TO 256MB'
        ELSE 'OPTIMAL'
    END as status
FROM pg_settings 
WHERE name IN ('shared_buffers', 'work_mem', 'maintenance_work_mem', 'effective_cache_size');

-- Apply memory optimizations if needed
ALTER SYSTEM SET shared_buffers = '1GB';
ALTER SYSTEM SET work_mem = '32MB';
ALTER SYSTEM SET maintenance_work_mem = '256MB';
ALTER SYSTEM SET effective_cache_size = '3GB';

\echo 'Memory allocation optimized for 4GB+ systems'

-- 5. AI-SPECIFIC TABLE PARTITIONING
\echo ''
\echo '5. IMPLEMENTING AI RESULTS PARTITIONING'
\echo '----------------------------------------'

-- Create partitioned table for AI results (if not exists)
DO $$
BEGIN
    -- Check if we need to convert existing table to partitioned
    IF NOT EXISTS (
        SELECT 1 FROM pg_partitioned_table 
        WHERE partrelid = 'ai_analysis_results'::regclass
    ) THEN
        \echo 'Converting ai_analysis_results to partitioned table...';
        
        -- Create new partitioned table structure
        CREATE TABLE ai_analysis_results_partitioned (
            LIKE ai_analysis_results INCLUDING ALL
        ) PARTITION BY RANGE (created_at);
        
        -- Create monthly partitions for last 3 months and next 3 months
        FOR i IN -3..3 LOOP
            EXECUTE format(
                'CREATE TABLE ai_analysis_results_%s PARTITION OF ai_analysis_results_partitioned
                FOR VALUES FROM (%L) TO (%L)',
                to_char(CURRENT_DATE + (i || ' months')::interval, 'YYYY_MM'),
                CURRENT_DATE + (i || ' months')::interval,
                CURRENT_DATE + ((i+1) || ' months')::interval
            );
        END LOOP;
        
        \echo 'Partitioned table structure created';
    END IF;
END
$$;

-- Create indexes on partitioned tables
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_results_part_system_confidence 
ON ai_analysis_results_partitioned(ai_system_name, confidence_score DESC);

\echo 'AI results partitioning implemented'

-- 6. MATERIALIZED VIEWS FOR DASHBOARD PERFORMANCE
\echo ''
\echo '6. CREATING HIGH-PERFORMANCE MATERIALIZED VIEWS'
\echo '------------------------------------------------'

-- Real-time AI system performance dashboard
CREATE MATERIALIZED VIEW IF NOT EXISTS ai_system_realtime_stats AS
SELECT 
    ai_system_name,
    COUNT(*) as total_analyses_today,
    AVG(confidence_score) as avg_confidence,
    AVG(processing_time_ms) as avg_processing_time_ms,
    COUNT(*) FILTER (WHERE confidence_score > 0.8) as high_confidence_count,
    COUNT(*) FILTER (WHERE processing_time_ms > 5000) as slow_queries_count,
    MAX(created_at) as last_analysis_time,
    COUNT(DISTINCT video_id) as unique_videos_processed
FROM ai_analysis_results 
WHERE created_at > CURRENT_DATE
GROUP BY ai_system_name;

CREATE UNIQUE INDEX ON ai_system_realtime_stats (ai_system_name);

-- Video processing pipeline performance
CREATE MATERIALIZED VIEW IF NOT EXISTS video_processing_pipeline_stats AS
SELECT 
    processing_status,
    COUNT(*) as video_count,
    AVG(EXTRACT(EPOCH FROM (processing_completed_at - processing_started_at))) as avg_processing_time_seconds,
    AVG(file_size) as avg_file_size_bytes,
    AVG(duration) as avg_duration_seconds,
    COUNT(*) FILTER (WHERE processing_progress = 100) as completed_count,
    COUNT(*) FILTER (WHERE processing_progress < 100) as in_progress_count
FROM videos 
WHERE created_at > CURRENT_DATE - INTERVAL '24 hours'
GROUP BY processing_status;

CREATE UNIQUE INDEX ON video_processing_pipeline_stats (processing_status);

-- Viral clips performance summary
CREATE MATERIALIZED VIEW IF NOT EXISTS viral_clips_performance AS
SELECT 
    v.id as video_id,
    v.title,
    v.user_id,
    COUNT(vc.id) as total_clips,
    MAX(vc.viral_prediction_score) as max_viral_score,
    AVG(vc.viral_prediction_score) as avg_viral_score,
    COUNT(*) FILTER (WHERE vc.viral_prediction_score > 0.8) as high_potential_clips,
    COUNT(DISTINCT ar.ai_system_name) as ai_systems_analyzed,
    AVG(ar.confidence_score) as avg_ai_confidence,
    v.created_at
FROM videos v
LEFT JOIN video_clips vc ON vc.video_id = v.id
LEFT JOIN ai_analysis_results ar ON ar.video_id = v.id
WHERE v.created_at > CURRENT_DATE - INTERVAL '7 days'
GROUP BY v.id, v.title, v.user_id, v.created_at
HAVING COUNT(vc.id) > 0;

CREATE UNIQUE INDEX ON viral_clips_performance (video_id);

\echo 'High-performance materialized views created'

-- 7. AUTOMATED MAINTENANCE PROCEDURES
\echo ''
\echo '7. SETTING UP AUTOMATED MAINTENANCE'
\echo '------------------------------------'

-- Function to refresh materialized views
CREATE OR REPLACE FUNCTION refresh_performance_views()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY ai_system_realtime_stats;
    REFRESH MATERIALIZED VIEW CONCURRENTLY video_processing_pipeline_stats;
    REFRESH MATERIALIZED VIEW CONCURRENTLY viral_clips_performance;
    
    -- Log refresh completion
    INSERT INTO maintenance_log (operation, completed_at, status)
    VALUES ('refresh_performance_views', CURRENT_TIMESTAMP, 'SUCCESS');
EXCEPTION
    WHEN OTHERS THEN
        INSERT INTO maintenance_log (operation, completed_at, status, error_message)
        VALUES ('refresh_performance_views', CURRENT_TIMESTAMP, 'ERROR', SQLERRM);
END;
$$ LANGUAGE plpgsql;

-- Create maintenance log table
CREATE TABLE IF NOT EXISTS maintenance_log (
    id SERIAL PRIMARY KEY,
    operation VARCHAR(100) NOT NULL,
    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL,
    error_message TEXT,
    duration_ms INTEGER
);

-- Function to analyze table performance
CREATE OR REPLACE FUNCTION analyze_ai_tables()
RETURNS TABLE(
    table_name TEXT,
    total_size TEXT,
    index_size TEXT,
    estimated_rows BIGINT,
    last_analyze TIMESTAMP
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        t.tablename::TEXT,
        pg_size_pretty(pg_total_relation_size(t.schemaname||'.'||t.tablename)) as total_size,
        pg_size_pretty(pg_indexes_size(t.schemaname||'.'||t.tablename)) as index_size,
        pg_stat_get_live_tuples(c.oid) as estimated_rows,
        s.last_analyze
    FROM pg_tables t
    LEFT JOIN pg_class c ON c.relname = t.tablename
    LEFT JOIN pg_stat_user_tables s ON s.relname = t.tablename
    WHERE t.schemaname = 'public' 
        AND t.tablename IN ('videos', 'video_clips', 'ai_analysis_results', 'processing_jobs')
    ORDER BY pg_total_relation_size(t.schemaname||'.'||t.tablename) DESC;
END;
$$ LANGUAGE plpgsql;

\echo 'Automated maintenance procedures created'

-- 8. PERFORMANCE MONITORING QUERIES
\echo ''
\echo '8. CREATING PERFORMANCE MONITORING FUNCTIONS'
\echo '---------------------------------------------'

-- AI system load balancing metrics
CREATE OR REPLACE FUNCTION get_ai_system_load_balance()
RETURNS TABLE(
    ai_system_name TEXT,
    requests_per_minute NUMERIC,
    avg_response_time_ms NUMERIC,
    error_rate_percent NUMERIC,
    load_status TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        ar.ai_system_name::TEXT,
        COUNT(*) * 60.0 / EXTRACT(EPOCH FROM (MAX(ar.created_at) - MIN(ar.created_at))) as requests_per_minute,
        AVG(ar.processing_time_ms) as avg_response_time_ms,
        COUNT(*) FILTER (WHERE ar.results_data->>'error' IS NOT NULL) * 100.0 / COUNT(*) as error_rate_percent,
        CASE 
            WHEN COUNT(*) * 60.0 / EXTRACT(EPOCH FROM (MAX(ar.created_at) - MIN(ar.created_at))) > 100 
            THEN 'HIGH LOAD'
            WHEN COUNT(*) * 60.0 / EXTRACT(EPOCH FROM (MAX(ar.created_at) - MIN(ar.created_at))) > 50 
            THEN 'MEDIUM LOAD'
            ELSE 'NORMAL'
        END::TEXT as load_status
    FROM ai_analysis_results ar
    WHERE ar.created_at > CURRENT_TIMESTAMP - INTERVAL '5 minutes'
    GROUP BY ar.ai_system_name
    HAVING COUNT(*) > 5;
END;
$$ LANGUAGE plpgsql;

-- Connection pool efficiency
CREATE OR REPLACE FUNCTION get_connection_pool_stats()
RETURNS TABLE(
    metric TEXT,
    current_value TEXT,
    status TEXT,
    recommendation TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        'Active Connections'::TEXT,
        COUNT(*)::TEXT || '/' || (SELECT setting FROM pg_settings WHERE name = 'max_connections'),
        CASE 
            WHEN COUNT(*) < 150 THEN 'HEALTHY'
            WHEN COUNT(*) < 180 THEN 'WATCH'
            ELSE 'CRITICAL'
        END::TEXT,
        CASE 
            WHEN COUNT(*) > 180 THEN 'Scale horizontally or increase connection limits'
            ELSE 'Connection usage is optimal'
        END::TEXT
    FROM pg_stat_activity WHERE state = 'active'
    
    UNION ALL
    
    SELECT 
        'Idle Connections',
        COUNT(*)::TEXT,
        CASE 
            WHEN COUNT(*) > 50 THEN 'HIGH'
            ELSE 'NORMAL'
        END,
        CASE 
            WHEN COUNT(*) > 50 THEN 'Consider reducing connection pool size'
            ELSE 'Idle connection count is acceptable'
        END
    FROM pg_stat_activity WHERE state = 'idle';
END;
$$ LANGUAGE plpgsql;

\echo 'Performance monitoring functions created'

-- 9. FINAL OPTIMIZATIONS AND ANALYSIS
\echo ''
\echo '9. APPLYING FINAL OPTIMIZATIONS'
\echo '-------------------------------'

-- Reload configuration to apply all changes
SELECT pg_reload_conf();

-- Update all table statistics
ANALYZE;

-- Refresh all materialized views
SELECT refresh_performance_views();

-- Clean up old statistics
SELECT pg_stat_reset();

\echo 'Final optimizations applied'

-- 10. PRODUCTION READINESS REPORT
\echo ''
\echo '10. PRODUCTION READINESS ASSESSMENT'
\echo '===================================='

-- Database performance summary
\echo ''
\echo '📊 DATABASE PERFORMANCE METRICS:'
SELECT * FROM (
    SELECT 
        'Cache Hit Ratio' as metric,
        round(
            sum(heap_blks_hit) * 100.0 / 
            nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0), 
            2
        )::TEXT || '%' as value,
        CASE 
            WHEN round(sum(heap_blks_hit) * 100.0 / nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0), 2) > 95 
            THEN '✅ EXCELLENT'
            WHEN round(sum(heap_blks_hit) * 100.0 / nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0), 2) > 90 
            THEN '✅ GOOD'
            ELSE '⚠️ NEEDS TUNING'
        END as status
    FROM pg_statio_user_tables
    
    UNION ALL
    
    SELECT 
        'Connection Efficiency',
        COUNT(*)::TEXT || ' active / ' || (SELECT setting FROM pg_settings WHERE name = 'max_connections') || ' max',
        CASE 
            WHEN COUNT(*) < 150 THEN '✅ OPTIMAL'
            WHEN COUNT(*) < 180 THEN '⚠️ WATCH'
            ELSE '🔴 CRITICAL'
        END
    FROM pg_stat_activity WHERE state = 'active'
    
    UNION ALL
    
    SELECT 
        'Database Size',
        pg_size_pretty(pg_database_size(current_database())),
        '✅ NORMAL'
    
    UNION ALL
    
    SELECT 
        'Index Usage',
        round(AVG(idx_scan * 100.0 / NULLIF(seq_scan + idx_scan, 0)), 2)::TEXT || '%',
        CASE 
            WHEN AVG(idx_scan * 100.0 / NULLIF(seq_scan + idx_scan, 0)) > 80 THEN '✅ EXCELLENT'
            WHEN AVG(idx_scan * 100.0 / NULLIF(seq_scan + idx_scan, 0)) > 60 THEN '✅ GOOD'
            ELSE '⚠️ REVIEW QUERIES'
        END
    FROM pg_stat_user_tables
) performance_metrics;

-- AI-specific performance metrics
\echo ''
\echo '🤖 AI SYSTEMS PERFORMANCE:'
SELECT 
    'AI Systems Ready' as metric,
    COUNT(DISTINCT ai_system_name)::TEXT || '/52 expected' as value,
    CASE 
        WHEN COUNT(DISTINCT ai_system_name) >= 45 THEN '✅ READY'
        WHEN COUNT(DISTINCT ai_system_name) >= 30 THEN '⚠️ PARTIAL'
        ELSE '🔴 NOT READY'
    END as status
FROM ai_analysis_results 
WHERE created_at > CURRENT_DATE - INTERVAL '1 hour';

-- Table analysis
\echo ''
\echo '📈 TABLE PERFORMANCE ANALYSIS:'
SELECT * FROM analyze_ai_tables();

\echo ''
\echo '🎯 OPTIMIZATION COMPLETE!'
\echo '=========================='
\echo 'Database optimized for 52 AI systems with 4GB+ memory support'
\echo 'Ready for production-scale video processing workloads'
\echo ''
\echo 'Next steps:'
\echo '1. Monitor performance metrics hourly'
\echo '2. Refresh materialized views every 15 minutes'
\echo '3. Scale horizontally when connection usage > 80%'
\echo '4. Consider partitioning when ai_analysis_results > 10M rows'
\echo ''