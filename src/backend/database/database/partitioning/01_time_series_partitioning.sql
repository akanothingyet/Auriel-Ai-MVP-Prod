-- Time-Series Partitioning Setup for Auriel AI
-- Optimized for video processing metrics, analytics, and performance data

-- Enable partitioning extension
CREATE EXTENSION IF NOT EXISTS pg_partman;

-- 1. Convert existing tables to partitioned tables for time-series data

-- System Metrics Partitioning (Monthly partitions)
-- First, rename the existing table
ALTER TABLE IF EXISTS system_metrics RENAME TO system_metrics_old;

-- Create new partitioned table
CREATE TABLE system_metrics (
    id BIGSERIAL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    metric_type VARCHAR(50) NOT NULL,
    metric_value NUMERIC(10,2) NOT NULL,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id, timestamp)
) PARTITION BY RANGE (timestamp);

-- Create index on partition key
CREATE INDEX idx_system_metrics_timestamp ON system_metrics (timestamp);
CREATE INDEX idx_system_metrics_type_timestamp ON system_metrics (metric_type, timestamp);

-- Create partitions for the next 12 months
SELECT partman.create_parent(
    p_parent_table => 'public.system_metrics',
    p_control => 'timestamp',
    p_type => 'range',
    p_interval => 'monthly',
    p_premake => 12
);

-- 2. Video Processing Jobs Partitioning (Weekly partitions for high volume)
ALTER TABLE IF EXISTS jobs RENAME TO jobs_old;

CREATE TABLE jobs (
    id UUID DEFAULT gen_random_uuid(),
    video_id UUID NOT NULL,
    status job_status NOT NULL DEFAULT 'pending',
    priority INTEGER DEFAULT 5,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT,
    metadata JSONB,
    processing_stats JSONB,
    PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (created_at);

CREATE INDEX idx_jobs_created_at ON jobs (created_at);
CREATE INDEX idx_jobs_status_created ON jobs (status, created_at);
CREATE INDEX idx_jobs_video_id ON jobs (video_id);

SELECT partman.create_parent(
    p_parent_table => 'public.jobs',
    p_control => 'created_at',
    p_type => 'range',
    p_interval => 'weekly',
    p_premake => 8
);

-- 3. Clip Performance Metrics (Daily partitions for detailed analytics)
ALTER TABLE IF EXISTS clip_performance RENAME TO clip_performance_old;

CREATE TABLE clip_performance (
    id BIGSERIAL,
    clip_id UUID NOT NULL,
    platform platform_type NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    views INTEGER DEFAULT 0,
    likes INTEGER DEFAULT 0,
    comments INTEGER DEFAULT 0,
    shares INTEGER DEFAULT 0,
    watch_time_seconds INTEGER DEFAULT 0,
    engagement_rate NUMERIC(5,2),
    virality_score NUMERIC(5,2),
    metadata JSONB,
    PRIMARY KEY (id, timestamp)
) PARTITION BY RANGE (timestamp);

CREATE INDEX idx_clip_performance_timestamp ON clip_performance (timestamp);
CREATE INDEX idx_clip_performance_clip_timestamp ON clip_performance (clip_id, timestamp);
CREATE INDEX idx_clip_performance_platform_timestamp ON clip_performance (platform, timestamp);

SELECT partman.create_parent(
    p_parent_table => 'public.clip_performance',
    p_control => 'timestamp',
    p_type => 'range',
    p_interval => 'daily',
    p_premake => 30
);

-- 4. User Activity Logs (Monthly partitions)
CREATE TABLE IF NOT EXISTS user_activity_logs (
    id BIGSERIAL,
    user_id UUID NOT NULL,
    activity_type VARCHAR(50) NOT NULL,
    activity_data JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (created_at);

CREATE INDEX idx_user_activity_created ON user_activity_logs (created_at);
CREATE INDEX idx_user_activity_user_created ON user_activity_logs (user_id, created_at);
CREATE INDEX idx_user_activity_type_created ON user_activity_logs (activity_type, created_at);

SELECT partman.create_parent(
    p_parent_table => 'public.user_activity_logs',
    p_control => 'created_at',
    p_type => 'range',
    p_interval => 'monthly',
    p_premake => 6
);

-- 5. API Request Logs (Daily partitions for high volume)
CREATE TABLE IF NOT EXISTS api_request_logs (
    id BIGSERIAL,
    request_id UUID DEFAULT gen_random_uuid(),
    endpoint VARCHAR(255) NOT NULL,
    method VARCHAR(10) NOT NULL,
    status_code INTEGER,
    response_time_ms INTEGER,
    user_id UUID,
    ip_address INET,
    request_data JSONB,
    response_data JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (created_at);

CREATE INDEX idx_api_logs_created ON api_request_logs (created_at);
CREATE INDEX idx_api_logs_endpoint_created ON api_request_logs (endpoint, created_at);
CREATE INDEX idx_api_logs_user_created ON api_request_logs (user_id, created_at) WHERE user_id IS NOT NULL;

SELECT partman.create_parent(
    p_parent_table => 'public.api_request_logs',
    p_control => 'created_at',
    p_type => 'range',
    p_interval => 'daily',
    p_premake => 14
);

-- 6. Video Analytics Events (Hourly partitions for real-time analytics)
CREATE TABLE IF NOT EXISTS video_analytics_events (
    id BIGSERIAL,
    event_id UUID DEFAULT gen_random_uuid(),
    video_id UUID NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    event_data JSONB,
    user_id UUID,
    session_id UUID,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id, timestamp)
) PARTITION BY RANGE (timestamp);

CREATE INDEX idx_video_events_timestamp ON video_analytics_events (timestamp);
CREATE INDEX idx_video_events_video_timestamp ON video_analytics_events (video_id, timestamp);
CREATE INDEX idx_video_events_type_timestamp ON video_analytics_events (event_type, timestamp);

SELECT partman.create_parent(
    p_parent_table => 'public.video_analytics_events',
    p_control => 'timestamp',
    p_type => 'range',
    p_interval => 'hourly',
    p_premake => 168  -- 7 days of hourly partitions
);

-- 7. Create partition maintenance function
CREATE OR REPLACE FUNCTION maintain_partitions() RETURNS void AS $$
BEGIN
    -- Run maintenance on all partitioned tables
    PERFORM partman.run_maintenance(p_analyze := true, p_jobmon := false);
    
    -- Drop old partitions based on retention policy
    PERFORM partman.drop_partition_time('public.api_request_logs', INTERVAL '30 days');
    PERFORM partman.drop_partition_time('public.video_analytics_events', INTERVAL '7 days');
    PERFORM partman.drop_partition_time('public.clip_performance', INTERVAL '90 days');
    PERFORM partman.drop_partition_time('public.user_activity_logs', INTERVAL '180 days');
    PERFORM partman.drop_partition_time('public.system_metrics', INTERVAL '365 days');
    PERFORM partman.drop_partition_time('public.jobs', INTERVAL '90 days');
END;
$$ LANGUAGE plpgsql;

-- 8. Schedule partition maintenance (requires pg_cron extension)
CREATE EXTENSION IF NOT EXISTS pg_cron;

-- Schedule maintenance to run daily at 2 AM
SELECT cron.schedule('partition-maintenance', '0 2 * * *', 'SELECT maintain_partitions();');

-- 9. Create views for easy querying of recent data
CREATE OR REPLACE VIEW recent_system_metrics AS
SELECT * FROM system_metrics 
WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '7 days';

CREATE OR REPLACE VIEW recent_clip_performance AS
SELECT * FROM clip_performance 
WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '24 hours';

CREATE OR REPLACE VIEW active_jobs AS
SELECT * FROM jobs 
WHERE created_at >= CURRENT_TIMESTAMP - INTERVAL '7 days'
AND status IN ('pending', 'processing');

-- 10. Data migration function (to be run after creating partitions)
CREATE OR REPLACE FUNCTION migrate_to_partitioned_tables() RETURNS void AS $$
BEGIN
    -- Migrate system_metrics
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'system_metrics_old') THEN
        INSERT INTO system_metrics SELECT * FROM system_metrics_old;
        DROP TABLE system_metrics_old;
    END IF;
    
    -- Migrate jobs
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'jobs_old') THEN
        INSERT INTO jobs SELECT * FROM jobs_old;
        DROP TABLE jobs_old;
    END IF;
    
    -- Migrate clip_performance
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'clip_performance_old') THEN
        INSERT INTO clip_performance SELECT * FROM clip_performance_old;
        DROP TABLE clip_performance_old;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Run migration
SELECT migrate_to_partitioned_tables();