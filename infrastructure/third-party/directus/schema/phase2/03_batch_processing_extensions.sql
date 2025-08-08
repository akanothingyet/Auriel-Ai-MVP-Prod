-- Phase 2.5: Batch Processing Extensions
-- Extends existing Phase 2 schema with batch processing capabilities for multi-video workflows
-- Compatible with existing video_projects, videos, and all Phase 2 collections

-- 1. batch_processing_jobs: Master collection for tracking batch operations
CREATE TABLE IF NOT EXISTS batch_processing_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_name VARCHAR(255) NOT NULL,
    batch_description TEXT,
    created_by_user INTEGER, -- Reference to users table
    total_videos INTEGER NOT NULL DEFAULT 0,
    processed_videos INTEGER NOT NULL DEFAULT 0,
    failed_videos INTEGER NOT NULL DEFAULT 0,
    batch_status VARCHAR(50) NOT NULL DEFAULT 'queued', -- 'queued', 'processing', 'completed', 'failed', 'cancelled'
    batch_priority INTEGER NOT NULL DEFAULT 5, -- 1-10, higher = more priority
    
    -- AI Processing Configuration
    ai_systems_enabled JSONB DEFAULT '{}', -- {face_detection: true, viral_analysis: true, etc.}
    processing_config JSONB DEFAULT '{}', -- comprehensive AI system settings
    platform_targets JSONB DEFAULT '["youtube", "tiktok", "instagram"]', -- target platforms
    
    -- Batch Settings
    concurrent_limit INTEGER NOT NULL DEFAULT 3, -- max videos processed simultaneously
    enable_realtime_updates BOOLEAN DEFAULT true,
    enable_progress_tracking BOOLEAN DEFAULT true,
    auto_export BOOLEAN DEFAULT false,
    export_format VARCHAR(50) DEFAULT 'mp4',
    
    -- Progress Tracking
    current_progress_percent DECIMAL(5,2) DEFAULT 0.00,
    estimated_completion_time TIMESTAMPTZ,
    actual_start_time TIMESTAMPTZ,
    actual_completion_time TIMESTAMPTZ,
    
    -- Results Summary
    total_clips_generated INTEGER DEFAULT 0,
    total_processing_time_ms BIGINT DEFAULT 0,
    average_viral_score DECIMAL(3,2),
    batch_quality_score DECIMAL(3,2),
    
    -- Error Handling
    error_count INTEGER DEFAULT 0,
    error_log JSONB DEFAULT '[]', -- array of {video_id, error_type, message, timestamp}
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    
    -- Storage Paths
    batch_output_directory VARCHAR(500),
    batch_thumbnail_directory VARCHAR(500),
    batch_export_path VARCHAR(500),
    
    -- Metadata
    batch_metadata JSONB DEFAULT '{}',
    processing_notes TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT valid_progress CHECK (current_progress_percent >= 0 AND current_progress_percent <= 100),
    CONSTRAINT valid_priority CHECK (batch_priority >= 1 AND batch_priority <= 10),
    CONSTRAINT valid_concurrent_limit CHECK (concurrent_limit >= 1 AND concurrent_limit <= 10)
);

-- Indexes for batch_processing_jobs
CREATE INDEX idx_batch_jobs_status ON batch_processing_jobs(batch_status);
CREATE INDEX idx_batch_jobs_created_by ON batch_processing_jobs(created_by_user);
CREATE INDEX idx_batch_jobs_priority ON batch_processing_jobs(batch_priority);
CREATE INDEX idx_batch_jobs_created_at ON batch_processing_jobs(created_at);
CREATE INDEX idx_batch_jobs_progress ON batch_processing_jobs(current_progress_percent);

-- 2. video_processing_jobs: Individual video processing jobs within batches
CREATE TABLE IF NOT EXISTS video_processing_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_job_id UUID NOT NULL REFERENCES batch_processing_jobs(id) ON DELETE CASCADE,
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE, -- Reference to existing videos table
    
    -- Job Details
    job_name VARCHAR(255),
    job_description TEXT,
    processing_order INTEGER NOT NULL, -- order within batch
    job_status VARCHAR(50) NOT NULL DEFAULT 'queued', -- 'queued', 'processing', 'completed', 'failed', 'skipped'
    job_priority INTEGER NOT NULL DEFAULT 5,
    
    -- Video Information (cached from videos table for performance)
    original_filename VARCHAR(255),
    original_file_path VARCHAR(500),
    original_file_size BIGINT,
    original_duration_ms INTEGER,
    video_format VARCHAR(20),
    video_resolution VARCHAR(20), -- '1920x1080', '1280x720', etc.
    
    -- AI Processing Configuration (inherits from batch, can override)
    ai_systems_config JSONB DEFAULT '{}', -- specific AI system settings for this video
    processing_overrides JSONB DEFAULT '{}', -- override batch settings
    platform_specific_config JSONB DEFAULT '{}', -- platform-specific processing
    
    -- Processing Progress
    current_step VARCHAR(100), -- current AI system being processed
    steps_completed INTEGER DEFAULT 0,
    total_steps INTEGER DEFAULT 52, -- total AI systems to process
    step_progress_percent DECIMAL(5,2) DEFAULT 0.00,
    
    -- Timing Information
    queue_time TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    start_processing_time TIMESTAMPTZ,
    completion_time TIMESTAMPTZ,
    total_processing_time_ms BIGINT,
    
    -- Results
    clips_generated INTEGER DEFAULT 0,
    viral_score DECIMAL(3,2),
    quality_score DECIMAL(3,2),
    engagement_prediction DECIMAL(3,2),
    content_safety_score DECIMAL(3,2),
    
    -- AI System Results (references to existing Phase 2 tables)
    video_segments_count INTEGER DEFAULT 0, -- count from video_segments table
    scene_analysis_count INTEGER DEFAULT 0, -- count from scene_analysis table
    audio_analysis_id UUID, -- reference to audio_analysis table
    motion_analysis_count INTEGER DEFAULT 0, -- count from motion_analysis table
    content_moderation_id UUID, -- reference to content_moderation table
    
    -- Output Files
    output_directory VARCHAR(500),
    thumbnail_path VARCHAR(500),
    preview_path VARCHAR(500),
    clips_directory VARCHAR(500),
    export_paths JSONB DEFAULT '[]', -- array of generated file paths
    
    -- Error Handling
    error_message TEXT,
    error_code VARCHAR(50),
    error_timestamp TIMESTAMPTZ,
    retry_count INTEGER DEFAULT 0,
    last_retry_time TIMESTAMPTZ,
    
    -- Performance Metrics
    cpu_usage_peak DECIMAL(5,2),
    memory_usage_peak_mb INTEGER,
    gpu_usage_peak DECIMAL(5,2),
    disk_io_mb INTEGER,
    
    -- Metadata
    job_metadata JSONB DEFAULT '{}',
    processing_notes TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT valid_job_progress CHECK (step_progress_percent >= 0 AND step_progress_percent <= 100),
    CONSTRAINT valid_job_priority CHECK (job_priority >= 1 AND job_priority <= 10),
    CONSTRAINT valid_processing_order CHECK (processing_order > 0)
);

-- Indexes for video_processing_jobs
CREATE INDEX idx_video_jobs_batch ON video_processing_jobs(batch_job_id);
CREATE INDEX idx_video_jobs_video ON video_processing_jobs(video_id);
CREATE INDEX idx_video_jobs_status ON video_processing_jobs(job_status);
CREATE INDEX idx_video_jobs_order ON video_processing_jobs(batch_job_id, processing_order);
CREATE INDEX idx_video_jobs_priority ON video_processing_jobs(job_priority);
CREATE INDEX idx_video_jobs_queue_time ON video_processing_jobs(queue_time);
CREATE INDEX idx_video_jobs_current_step ON video_processing_jobs(current_step);

-- 3. batch_progress_tracking: Real-time progress updates for WebSocket integration
CREATE TABLE IF NOT EXISTS batch_progress_tracking (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_job_id UUID NOT NULL REFERENCES batch_processing_jobs(id) ON DELETE CASCADE,
    video_job_id UUID REFERENCES video_processing_jobs(id) ON DELETE CASCADE,
    
    -- Progress Event Details
    event_type VARCHAR(50) NOT NULL, -- 'batch_started', 'video_started', 'step_completed', 'video_completed', etc.
    event_message TEXT,
    progress_percent DECIMAL(5,2) NOT NULL,
    
    -- Current Processing Information
    current_video_name VARCHAR(255),
    current_ai_system VARCHAR(100),
    videos_remaining INTEGER,
    estimated_time_remaining_ms BIGINT,
    
    -- Performance Metrics
    processing_speed_fps DECIMAL(8,3), -- frames per second being processed
    throughput_videos_per_hour DECIMAL(8,3),
    system_load DECIMAL(5,2),
    
    -- WebSocket Integration
    websocket_broadcast BOOLEAN DEFAULT true,
    notification_sent BOOLEAN DEFAULT false,
    client_session_ids JSONB DEFAULT '[]', -- array of connected client IDs
    
    -- Metadata
    event_metadata JSONB DEFAULT '{}',
    timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for batch_progress_tracking
CREATE INDEX idx_progress_batch ON batch_progress_tracking(batch_job_id);
CREATE INDEX idx_progress_video_job ON batch_progress_tracking(video_job_id);
CREATE INDEX idx_progress_event_type ON batch_progress_tracking(event_type);
CREATE INDEX idx_progress_timestamp ON batch_progress_tracking(timestamp);
CREATE INDEX idx_progress_websocket ON batch_progress_tracking(websocket_broadcast);

-- 4. batch_export_results: Track exported results from batch processing
CREATE TABLE IF NOT EXISTS batch_export_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_job_id UUID NOT NULL REFERENCES batch_processing_jobs(id) ON DELETE CASCADE,
    
    -- Export Details
    export_type VARCHAR(50) NOT NULL, -- 'individual_clips', 'batch_package', 'platform_optimized'
    export_format VARCHAR(20) NOT NULL, -- 'mp4', 'mov', 'webm', 'zip'
    platform_target VARCHAR(50), -- 'youtube', 'tiktok', 'instagram', 'all'
    
    -- Export Configuration
    quality_preset VARCHAR(50), -- 'high', 'medium', 'low', 'custom'
    resolution VARCHAR(20), -- output resolution
    bitrate_kbps INTEGER,
    frame_rate DECIMAL(5,2),
    audio_bitrate_kbps INTEGER,
    
    -- File Information
    export_filename VARCHAR(255),
    export_file_path VARCHAR(500),
    export_file_size BIGINT,
    export_duration_ms INTEGER,
    thumbnail_path VARCHAR(500),
    
    -- Content Summary
    total_clips_included INTEGER,
    video_sources_count INTEGER,
    average_clip_length_ms INTEGER,
    total_export_duration_ms INTEGER,
    
    -- Quality Metrics
    overall_quality_score DECIMAL(3,2),
    compression_ratio DECIMAL(8,3),
    visual_quality_score DECIMAL(3,2),
    audio_quality_score DECIMAL(3,2),
    
    -- Platform Compliance
    platform_guidelines_met BOOLEAN DEFAULT true,
    content_warnings JSONB DEFAULT '[]',
    age_rating VARCHAR(20),
    copyright_cleared BOOLEAN DEFAULT true,
    
    -- Download/Access Information
    download_url VARCHAR(500),
    download_expires_at TIMESTAMPTZ,
    download_count INTEGER DEFAULT 0,
    last_downloaded_at TIMESTAMPTZ,
    
    -- Metadata
    export_metadata JSONB DEFAULT '{}',
    export_notes TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for batch_export_results
CREATE INDEX idx_export_batch ON batch_export_results(batch_job_id);
CREATE INDEX idx_export_type ON batch_export_results(export_type);
CREATE INDEX idx_export_platform ON batch_export_results(platform_target);
CREATE INDEX idx_export_created_at ON batch_export_results(created_at);
CREATE INDEX idx_export_downloads ON batch_export_results(download_count);

-- Create updated_at triggers for all new tables
CREATE TRIGGER update_batch_processing_jobs_updated_at BEFORE UPDATE ON batch_processing_jobs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_video_processing_jobs_updated_at BEFORE UPDATE ON video_processing_jobs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_batch_export_results_updated_at BEFORE UPDATE ON batch_export_results
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Create views for common queries
CREATE OR REPLACE VIEW batch_processing_summary AS
SELECT 
    bpj.id,
    bpj.batch_name,
    bpj.batch_status,
    bpj.total_videos,
    bpj.processed_videos,
    bpj.failed_videos,
    bpj.current_progress_percent,
    bpj.created_at,
    bpj.estimated_completion_time,
    COUNT(vpj.id) as active_jobs,
    AVG(vpj.viral_score) as avg_viral_score,
    SUM(vpj.clips_generated) as total_clips
FROM batch_processing_jobs bpj
LEFT JOIN video_processing_jobs vpj ON bpj.id = vpj.batch_job_id
GROUP BY bpj.id, bpj.batch_name, bpj.batch_status, bpj.total_videos, 
         bpj.processed_videos, bpj.failed_videos, bpj.current_progress_percent,
         bpj.created_at, bpj.estimated_completion_time;

CREATE OR REPLACE VIEW active_video_jobs AS
SELECT 
    vpj.id,
    vpj.batch_job_id,
    vpj.video_id,
    vpj.job_name,
    vpj.job_status,
    vpj.current_step,
    vpj.step_progress_percent,
    vpj.start_processing_time,
    v.title as video_title,
    v.duration_seconds as video_duration,
    bpj.batch_name
FROM video_processing_jobs vpj
JOIN videos v ON vpj.video_id = v.id
JOIN batch_processing_jobs bpj ON vpj.batch_job_id = bpj.id
WHERE vpj.job_status IN ('queued', 'processing');

-- Add comments for documentation
COMMENT ON TABLE batch_processing_jobs IS 'Master tracking for batch video processing operations with AI integration';
COMMENT ON TABLE video_processing_jobs IS 'Individual video processing jobs within batch operations';
COMMENT ON TABLE batch_progress_tracking IS 'Real-time progress tracking for WebSocket updates';
COMMENT ON TABLE batch_export_results IS 'Results and files from batch processing exports';

COMMENT ON VIEW batch_processing_summary IS 'Summary view of batch processing status and metrics';
COMMENT ON VIEW active_video_jobs IS 'Currently active video processing jobs with batch context';