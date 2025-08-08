-- Advanced Indexing Strategy for Auriel AI
-- Optimized for video processing, pattern recognition, and real-time analytics

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS btree_gin;
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS bloom;

-- 1. CORE VIDEO PROCESSING INDEXES

-- Composite indexes for video clips table
CREATE INDEX CONCURRENTLY idx_video_clips_status_created 
ON video_clips(processing_status, created_at DESC) 
WHERE processing_status IN ('pending', 'processing');

CREATE INDEX CONCURRENTLY idx_video_clips_user_status 
ON video_clips(user_id, processing_status, created_at DESC);

-- Partial indexes for active videos
CREATE INDEX CONCURRENTLY idx_video_clips_active 
ON video_clips(video_id, created_at DESC) 
WHERE deleted_at IS NULL AND processing_status = 'completed';

-- JSONB GIN indexes for metadata
CREATE INDEX CONCURRENTLY idx_video_clips_metadata_gin 
ON video_clips USING GIN (metadata);

CREATE INDEX CONCURRENTLY idx_video_clips_tags_gin 
ON video_clips USING GIN ((metadata->'tags'));

-- 2. PATTERN RECOGNITION INDEXES

-- Pattern library optimized indexes
CREATE INDEX CONCURRENTLY idx_pattern_library_type_confidence 
ON pattern_library(pattern_type, confidence_threshold DESC, is_active) 
WHERE is_active = true;

CREATE INDEX CONCURRENTLY idx_pattern_library_category_performance 
ON pattern_library(category, avg_performance DESC NULLS LAST) 
INCLUDE (pattern_name, pattern_data);

-- Pattern matching composite index
CREATE INDEX CONCURRENTLY idx_pattern_instance_video_pattern 
ON pattern_instances(video_id, pattern_id, confidence DESC) 
INCLUDE (timestamp_start, timestamp_end);

-- Bloom filter for pattern matching (space-efficient for large datasets)
CREATE INDEX CONCURRENTLY idx_pattern_bloom 
ON pattern_instances USING bloom (video_id, pattern_id, clip_id);

-- 3. PERFORMANCE ANALYTICS INDEXES

-- Multi-column index for platform analytics
CREATE INDEX CONCURRENTLY idx_clip_performance_analytics 
ON clip_performance(platform, clip_id, timestamp DESC) 
INCLUDE (views, engagement_rate, virality_score);

-- Partial index for viral content
CREATE INDEX CONCURRENTLY idx_clip_performance_viral 
ON clip_performance(virality_score DESC, platform, timestamp DESC) 
WHERE virality_score > 0.7;

-- BRIN index for time-series data (space-efficient for large tables)
CREATE INDEX CONCURRENTLY idx_clip_performance_time_brin 
ON clip_performance USING BRIN (timestamp) WITH (pages_per_range = 128);

-- 4. MACHINE LEARNING MODEL INDEXES

-- ML model versioning indexes
CREATE INDEX CONCURRENTLY idx_ml_models_active_version 
ON model_versions(model_id, version DESC, status) 
WHERE status = 'active';

CREATE INDEX CONCURRENTLY idx_ml_models_performance 
ON model_versions(model_id, accuracy DESC, created_at DESC) 
INCLUDE (training_metrics);

-- Training dataset indexes
CREATE INDEX CONCURRENTLY idx_training_datasets_model_status 
ON training_datasets(model_id, status, created_at DESC) 
WHERE status IN ('ready', 'in_use');

-- 5. USER AND SESSION INDEXES

-- User activity composite indexes
CREATE INDEX CONCURRENTLY idx_users_email_active 
ON users(LOWER(email)) 
WHERE is_active = true AND deleted_at IS NULL;

CREATE INDEX CONCURRENTLY idx_user_sessions_active 
ON user_sessions(user_id, expires_at DESC) 
WHERE expires_at > CURRENT_TIMESTAMP;

-- 6. FULL-TEXT SEARCH INDEXES

-- GIN indexes for full-text search
CREATE INDEX CONCURRENTLY idx_videos_search_gin 
ON videos USING GIN (to_tsvector('english', 
    COALESCE(title, '') || ' ' || 
    COALESCE(description, '') || ' ' || 
    COALESCE(tags::text, '')));

CREATE INDEX CONCURRENTLY idx_pattern_search_gin 
ON pattern_library USING GIN (to_tsvector('english', 
    pattern_name || ' ' || COALESCE(description, '')));

-- Trigram indexes for fuzzy search
CREATE INDEX CONCURRENTLY idx_videos_title_trgm 
ON videos USING GIN (title gin_trgm_ops);

CREATE INDEX CONCURRENTLY idx_users_name_trgm 
ON users USING GIN ((first_name || ' ' || last_name) gin_trgm_ops);

-- 7. GEOSPATIAL INDEXES (if needed for location-based features)

-- GiST index for location data
CREATE INDEX CONCURRENTLY idx_user_locations_gist 
ON user_locations USING GIST (location);

-- 8. SPECIALIZED INDEXES FOR COMPLEX QUERIES

-- Expression indexes for computed values
CREATE INDEX CONCURRENTLY idx_clips_duration_category 
ON video_clips((CASE 
    WHEN duration < 15 THEN 'short'
    WHEN duration < 60 THEN 'medium'
    ELSE 'long'
END));

CREATE INDEX CONCURRENTLY idx_performance_engagement_tier 
ON clip_performance((CASE 
    WHEN engagement_rate >= 10 THEN 'viral'
    WHEN engagement_rate >= 5 THEN 'high'
    WHEN engagement_rate >= 2 THEN 'medium'
    ELSE 'low'
END), platform, timestamp DESC);

-- 9. COVERING INDEXES FOR COMMON QUERIES

-- Index-only scans for dashboard queries
CREATE INDEX CONCURRENTLY idx_jobs_dashboard_covering 
ON jobs(user_id, status, created_at DESC) 
INCLUDE (video_id, completed_at, processing_stats);

CREATE INDEX CONCURRENTLY idx_videos_list_covering 
ON videos(user_id, created_at DESC) 
INCLUDE (title, thumbnail_url, duration, processing_status)
WHERE deleted_at IS NULL;

-- 10. MAINTENANCE FUNCTIONS

-- Function to analyze index usage
CREATE OR REPLACE FUNCTION analyze_index_usage() 
RETURNS TABLE (
    schemaname text,
    tablename text,
    indexname text,
    index_size text,
    idx_scan bigint,
    idx_tup_read bigint,
    idx_tup_fetch bigint,
    unused boolean
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        s.schemaname::text,
        s.tablename::text,
        s.indexname::text,
        pg_size_pretty(pg_relation_size(s.indexrelid))::text as index_size,
        s.idx_scan,
        s.idx_tup_read,
        s.idx_tup_fetch,
        s.idx_scan = 0 as unused
    FROM pg_stat_user_indexes s
    JOIN pg_index i ON s.indexrelid = i.indexrelid
    WHERE s.schemaname NOT IN ('pg_catalog', 'information_schema')
    ORDER BY s.idx_scan ASC, pg_relation_size(s.indexrelid) DESC;
END;
$$ LANGUAGE plpgsql;

-- Function to identify missing indexes
CREATE OR REPLACE FUNCTION suggest_missing_indexes()
RETURNS TABLE (
    table_name text,
    column_name text,
    times_seq_scanned bigint,
    percent_of_times numeric
) AS $$
BEGIN
    RETURN QUERY
    WITH table_scans AS (
        SELECT 
            schemaname,
            tablename,
            seq_scan,
            idx_scan,
            seq_scan + idx_scan as total_scans
        FROM pg_stat_user_tables
        WHERE (seq_scan + idx_scan) > 100
    )
    SELECT 
        schemaname || '.' || tablename as table_name,
        'Consider indexing frequently filtered columns' as column_name,
        seq_scan as times_seq_scanned,
        ROUND(100.0 * seq_scan / total_scans, 1) as percent_of_times
    FROM table_scans
    WHERE seq_scan > idx_scan
    AND schemaname NOT IN ('pg_catalog', 'information_schema')
    ORDER BY seq_scan DESC
    LIMIT 20;
END;
$$ LANGUAGE plpgsql;

-- 11. INDEX MAINTENANCE SETTINGS

-- Update table statistics for better query planning
ANALYZE videos;
ANALYZE video_clips;
ANALYZE clip_performance;
ANALYZE pattern_library;
ANALYZE pattern_instances;
ANALYZE jobs;
ANALYZE users;

-- Set up automatic index maintenance
ALTER SYSTEM SET autovacuum_analyze_scale_factor = 0.05;
ALTER SYSTEM SET autovacuum_vacuum_scale_factor = 0.1;

-- Configure parallel index creation
ALTER SYSTEM SET maintenance_work_mem = '1GB';
ALTER SYSTEM SET max_parallel_maintenance_workers = 4;

-- 12. MONITORING QUERIES

-- View to monitor index bloat
CREATE OR REPLACE VIEW index_bloat_check AS
WITH btree_index_atts AS (
    SELECT 
        nspname,
        indexclass.relname as index_name,
        indexclass.reltuples,
        indexclass.relpages,
        tableclass.relname as tablename,
        regexp_split_to_table(indkey::text, ' ')::smallint AS attnum,
        indexrelid as index_oid
    FROM pg_index
    JOIN pg_class AS indexclass ON pg_index.indexrelid = indexclass.oid
    JOIN pg_class AS tableclass ON pg_index.indrelid = tableclass.oid
    JOIN pg_namespace ON pg_namespace.oid = indexclass.relnamespace
    WHERE indexclass.relkind = 'i'
    AND nspname NOT IN ('pg_catalog', 'information_schema')
)
SELECT 
    schemaname,
    tablename,
    indexname,
    pg_size_pretty(real_size) as index_size,
    pg_size_pretty(extra_size) as bloat_size,
    ROUND(100 * (extra_size::numeric / NULLIF(real_size, 0)), 2) as bloat_percentage
FROM (
    SELECT 
        schemaname,
        tablename,
        indexname,
        bs,
        real_size,
        (real_size - estimated_size) as extra_size
    FROM (
        SELECT 
            schemaname,
            tablename,
            indexname,
            bs,
            index_size as real_size,
            CEIL(index_pages * bs) as estimated_size
        FROM (
            SELECT 
                schemaname,
                tablename,
                indexname,
                current_setting('block_size')::numeric AS bs,
                pg_relation_size(schemaname||'.'||indexname) as index_size,
                CEIL(reltuples * avg_width / bs) as index_pages,
                reltuples,
                avg_width
            FROM (
                SELECT 
                    schemaname,
                    tablename,
                    indexname,
                    reltuples,
                    8 as avg_width
                FROM pg_stat_user_indexes
                JOIN pg_class ON pg_stat_user_indexes.indexrelid = pg_class.oid
            ) AS sub1
        ) AS sub2
    ) AS sub3
) AS sub4
WHERE bloat_percentage > 20
ORDER BY real_size DESC;

-- Create alert for unused indexes
CREATE OR REPLACE FUNCTION alert_unused_indexes()
RETURNS TABLE (
    alert_message text
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        'Unused index detected: ' || schemaname || '.' || indexname || 
        ' (Size: ' || pg_size_pretty(pg_relation_size(indexrelid)) || ')' as alert_message
    FROM pg_stat_user_indexes
    WHERE idx_scan = 0
    AND schemaname NOT IN ('pg_catalog', 'information_schema')
    AND pg_relation_size(indexrelid) > 1048576; -- > 1MB
END;
$$ LANGUAGE plpgsql;