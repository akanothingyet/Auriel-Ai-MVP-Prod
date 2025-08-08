-- Auriel AI Database Production Optimizations
-- Apply critical fixes and optimizations for production deployment

\echo '🚀 Applying Auriel AI Database Production Optimizations...'
\echo '============================================================'

-- 1. Enable missing critical extensions
\echo '\n1. ENABLING CRITICAL EXTENSIONS'
\echo '-------------------------------'

CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";
CREATE EXTENSION IF NOT EXISTS "btree_gist";

\echo 'Extensions enabled: pg_stat_statements, pg_trgm, btree_gin, btree_gist'

-- 2. Apply core Auriel AI video processing schema
\echo '\n2. CREATING CORE AURIEL AI SCHEMA'
\echo '---------------------------------'

-- Core video processing tables
CREATE TABLE IF NOT EXISTS videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(255) NOT NULL,
    description TEXT,
    file_path VARCHAR(500) NOT NULL,
    file_size BIGINT,
    duration DECIMAL(10,3),
    resolution VARCHAR(20),
    fps DECIMAL(5,2),
    format VARCHAR(20),
    user_id UUID NOT NULL,
    team_id UUID,
    processing_status VARCHAR(50) DEFAULT 'pending',
    processing_stage VARCHAR(100),
    processing_progress DECIMAL(5,2) DEFAULT 0,
    upload_completed_at TIMESTAMP,
    processing_started_at TIMESTAMP,
    processing_completed_at TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    ai_analysis_summary JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) WITH (fillfactor = 80);

CREATE TABLE IF NOT EXISTS video_clips (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    start_time DECIMAL(10,3) NOT NULL,
    end_time DECIMAL(10,3) NOT NULL,
    duration DECIMAL(10,3) GENERATED ALWAYS AS (end_time - start_time) STORED,
    file_path VARCHAR(500),
    thumbnail_path VARCHAR(500),
    processing_status VARCHAR(50) DEFAULT 'pending',
    ai_confidence_score DECIMAL(5,4),
    viral_prediction_score DECIMAL(5,4),
    platform_optimizations JSONB DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) WITH (fillfactor = 75);

CREATE TABLE IF NOT EXISTS ai_analysis_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    clip_id UUID REFERENCES video_clips(id) ON DELETE CASCADE,
    ai_system_name VARCHAR(100) NOT NULL,
    ai_system_version VARCHAR(50),
    analysis_type VARCHAR(100) NOT NULL,
    results_data JSONB NOT NULL,
    confidence_score DECIMAL(5,4),
    processing_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) WITH (fillfactor = 70);

CREATE TABLE IF NOT EXISTS processing_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_type VARCHAR(100) NOT NULL,
    priority INTEGER DEFAULT 5,
    status VARCHAR(50) DEFAULT 'pending',
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    clip_id UUID REFERENCES video_clips(id) ON DELETE CASCADE,
    input_data JSONB NOT NULL,
    output_data JSONB,
    progress_percent INTEGER DEFAULT 0,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    assigned_worker VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    expires_at TIMESTAMP DEFAULT (CURRENT_TIMESTAMP + INTERVAL '24 hours')
);

\echo 'Core tables created: videos, video_clips, ai_analysis_results, processing_jobs'

-- 3. Create optimized indexes for AI workloads
\echo '\n3. CREATING PERFORMANCE INDEXES'
\echo '-------------------------------'

-- Core performance indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_user_status_created 
ON videos(user_id, processing_status, created_at DESC);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_processing_status 
ON videos(processing_status) WHERE processing_status IN ('pending', 'processing');

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_metadata_gin 
ON videos USING GIN(metadata);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_video_clips_video_id_duration 
ON video_clips(video_id, duration DESC);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_video_clips_viral_score 
ON video_clips(viral_prediction_score DESC) WHERE viral_prediction_score IS NOT NULL;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_analysis_system_type_created 
ON ai_analysis_results(ai_system_name, analysis_type, created_at DESC);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_analysis_results_gin 
ON ai_analysis_results USING GIN(results_data);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_analysis_confidence 
ON ai_analysis_results(confidence_score DESC) WHERE confidence_score > 0.7;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_processing_jobs_status_priority 
ON processing_jobs(status, priority DESC, created_at);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_processing_jobs_expires 
ON processing_jobs(expires_at) WHERE status IN ('pending', 'processing');

-- Full-text search indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_title_trgm 
ON videos USING GIN(title gin_trgm_ops);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_description_trgm 
ON videos USING GIN(description gin_trgm_ops);

-- Composite indexes for complex AI queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_results_composite 
ON ai_analysis_results(video_id, ai_system_name, analysis_type, confidence_score DESC);

\echo 'Performance indexes created for AI workload optimization'

-- 4. Create materialized views for common queries
\echo '\n4. CREATING MATERIALIZED VIEWS'
\echo '------------------------------'

-- Viral clips summary for fast dashboard queries
CREATE MATERIALIZED VIEW IF NOT EXISTS viral_clips_summary AS
SELECT 
    v.id as video_id,
    v.title,
    v.user_id,
    MAX(vc.viral_prediction_score) as max_viral_score,
    COUNT(vc.id) as clip_count,
    AVG(ar.confidence_score) as avg_confidence,
    v.created_at
FROM videos v
LEFT JOIN video_clips vc ON vc.video_id = v.id
LEFT JOIN ai_analysis_results ar ON ar.video_id = v.id
GROUP BY v.id, v.title, v.user_id, v.created_at;

CREATE UNIQUE INDEX ON viral_clips_summary (video_id);

-- AI system performance summary
CREATE MATERIALIZED VIEW IF NOT EXISTS ai_system_performance AS
SELECT 
    ai_system_name,
    analysis_type,
    COUNT(*) as total_analyses,
    AVG(confidence_score) as avg_confidence,
    AVG(processing_time_ms) as avg_processing_time,
    MAX(created_at) as last_analysis,
    COUNT(*) FILTER (WHERE confidence_score > 0.8) as high_confidence_count
FROM ai_analysis_results
GROUP BY ai_system_name, analysis_type;

CREATE UNIQUE INDEX ON ai_system_performance (ai_system_name, analysis_type);

\echo 'Materialized views created for fast dashboard queries'

-- 5. Create update triggers for timestamp maintenance
\echo '\n5. CREATING UPDATE TRIGGERS'
\echo '---------------------------'

-- Update function for maintaining updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at maintenance
DROP TRIGGER IF EXISTS update_videos_updated_at ON videos;
CREATE TRIGGER update_videos_updated_at BEFORE UPDATE ON videos
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_video_clips_updated_at ON video_clips;
CREATE TRIGGER update_video_clips_updated_at BEFORE UPDATE ON video_clips
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

\echo 'Update triggers created for automatic timestamp maintenance'

-- 6. Optimize PostgreSQL settings for AI workloads
\echo '\n6. OPTIMIZING POSTGRESQL SETTINGS'
\echo '---------------------------------'

-- Statistics and query planning
ALTER SYSTEM SET default_statistics_target = 100;
ALTER SYSTEM SET random_page_cost = 1.1;
ALTER SYSTEM SET seq_page_cost = 1.0;
ALTER SYSTEM SET cpu_tuple_cost = 0.01;
ALTER SYSTEM SET cpu_index_tuple_cost = 0.005;
ALTER SYSTEM SET cpu_operator_cost = 0.0025;

-- Memory settings for AI workloads (already optimized in postgresql.conf)
-- ALTER SYSTEM SET work_mem = '32MB';          -- Handled in config
-- ALTER SYSTEM SET shared_buffers = '1GB';     -- Handled in config

-- Parallel query settings for AI analysis
ALTER SYSTEM SET max_parallel_workers_per_gather = 2;
ALTER SYSTEM SET max_parallel_workers = 4;
ALTER SYSTEM SET parallel_tuple_cost = 0.01;
ALTER SYSTEM SET parallel_setup_cost = 100.0;

-- Enable query performance tracking
ALTER SYSTEM SET track_activities = on;
ALTER SYSTEM SET track_counts = on;
ALTER SYSTEM SET track_io_timing = on;
ALTER SYSTEM SET track_functions = 'all';

-- Log configuration for production monitoring
ALTER SYSTEM SET log_min_duration_statement = '1000ms';  -- Log slow queries (>1s)
ALTER SYSTEM SET log_checkpoints = on;
ALTER SYSTEM SET log_connections = on;
ALTER SYSTEM SET log_disconnections = on;
ALTER SYSTEM SET log_lock_waits = on;

\echo 'PostgreSQL settings optimized for AI workloads'

-- 7. Set up Row Level Security for multi-tenant access
\echo '\n7. CONFIGURING ROW LEVEL SECURITY'
\echo '---------------------------------'

-- Enable RLS on core tables
ALTER TABLE videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE video_clips ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_analysis_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE processing_jobs ENABLE ROW LEVEL SECURITY;

-- Create policies for authenticated users
CREATE POLICY videos_user_policy ON videos FOR ALL
    USING (auth.uid()::text = user_id::text);

CREATE POLICY clips_user_policy ON video_clips FOR ALL
    USING (video_id IN (SELECT id FROM videos WHERE user_id::text = auth.uid()::text));

CREATE POLICY ai_results_user_policy ON ai_analysis_results FOR ALL
    USING (video_id IN (SELECT id FROM videos WHERE user_id::text = auth.uid()::text));

CREATE POLICY processing_jobs_user_policy ON processing_jobs FOR ALL
    USING (video_id IN (SELECT id FROM videos WHERE user_id::text = auth.uid()::text));

-- Service role can access all data
CREATE POLICY videos_service_role_policy ON videos FOR ALL TO service_role USING (true);
CREATE POLICY clips_service_role_policy ON video_clips FOR ALL TO service_role USING (true);
CREATE POLICY ai_results_service_role_policy ON ai_analysis_results FOR ALL TO service_role USING (true);
CREATE POLICY processing_jobs_service_role_policy ON processing_jobs FOR ALL TO service_role USING (true);

\echo 'Row Level Security configured for multi-tenant access'

-- 8. Create performance monitoring functions
\echo '\n8. CREATING MONITORING FUNCTIONS'
\echo '--------------------------------'

-- Function to get database performance metrics
CREATE OR REPLACE FUNCTION get_database_performance_metrics()
RETURNS TABLE(
    metric_name TEXT,
    metric_value TEXT,
    status TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        'Cache Hit Ratio'::TEXT as metric_name,
        round(
            sum(heap_blks_hit) * 100.0 / 
            nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0), 
            2
        )::TEXT || '%' as metric_value,
        CASE 
            WHEN round(sum(heap_blks_hit) * 100.0 / nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0), 2) > 95 
            THEN '✓ EXCELLENT'::TEXT
            ELSE '⚠ NEEDS TUNING'::TEXT
        END as status
    FROM pg_statio_user_tables
    
    UNION ALL
    
    SELECT 
        'Active Connections'::TEXT,
        count(*)::TEXT || '/' || (SELECT setting FROM pg_settings WHERE name = 'max_connections') as metric_value,
        CASE 
            WHEN count(*) < 150 THEN '✓ HEALTHY'::TEXT
            ELSE '⚠ HIGH USAGE'::TEXT
        END
    FROM pg_stat_activity WHERE state = 'active'
    
    UNION ALL
    
    SELECT 
        'Database Size'::TEXT,
        pg_size_pretty(pg_database_size(current_database())),
        '✓ NORMAL'::TEXT;
END;
$$ LANGUAGE plpgsql;

-- Function to get slow queries (requires pg_stat_statements)
CREATE OR REPLACE FUNCTION get_slow_queries(limit_count INT DEFAULT 10)
RETURNS TABLE(
    query_text TEXT,
    calls BIGINT,
    avg_time_ms NUMERIC,
    total_time_seconds NUMERIC
) AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements') THEN
        RETURN QUERY
        SELECT 
            left(query, 100) || '...' as query_text,
            pg_stat_statements.calls,
            round(mean_exec_time::numeric, 2) as avg_time_ms,
            round((total_exec_time/1000)::numeric, 2) as total_time_seconds
        FROM pg_stat_statements 
        WHERE calls > 0
        ORDER BY mean_exec_time DESC 
        LIMIT limit_count;
    ELSE
        RETURN QUERY
        SELECT 
            'pg_stat_statements extension not enabled'::TEXT,
            0::BIGINT,
            0::NUMERIC,
            0::NUMERIC;
    END IF;
END;
$$ LANGUAGE plpgsql;

\echo 'Performance monitoring functions created'

-- 9. Reload configuration and analyze tables
\echo '\n9. FINALIZING OPTIMIZATIONS'
\echo '---------------------------'

-- Reload PostgreSQL configuration
SELECT pg_reload_conf();

-- Update table statistics for optimal query planning
ANALYZE;

-- Refresh materialized views
REFRESH MATERIALIZED VIEW CONCURRENTLY viral_clips_summary;
REFRESH MATERIALIZED VIEW CONCURRENTLY ai_system_performance;

\echo 'Configuration reloaded and statistics updated'

-- 10. Final verification
\echo '\n10. PRODUCTION READINESS VERIFICATION'
\echo '=====================================\n'

-- Show performance metrics
SELECT * FROM get_database_performance_metrics();

\echo '\n📊 Database Size Analysis:'
SELECT 
    'Total Database Size' as metric,
    pg_size_pretty(pg_database_size(current_database())) as size;

\echo '\n📈 Table Statistics:'
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size,
    pg_stat_get_live_tuples(c.oid) as estimated_rows
FROM pg_tables t
JOIN pg_class c ON c.relname = t.tablename  
WHERE schemaname = 'public' 
    AND tablename IN ('videos', 'video_clips', 'ai_analysis_results', 'processing_jobs')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

\echo '\n🎯 OPTIMIZATION COMPLETE!'
\echo 'Database is now optimized for production AI workloads'
\echo '======================================================'