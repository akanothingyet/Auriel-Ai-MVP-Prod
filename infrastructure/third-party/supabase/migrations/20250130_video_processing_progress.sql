-- Video Processing Progress Tracking Schema
-- =========================================

-- Table: video_processing_progress
-- Tracks real-time progress of video processing stages
CREATE TABLE IF NOT EXISTS video_processing_progress (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    upload_id VARCHAR(255) NOT NULL,
    job_id VARCHAR(255),
    user_id VARCHAR(255) NOT NULL,
    
    -- Current stage information
    current_stage VARCHAR(50) NOT NULL DEFAULT 'initializing',
    stage_progress FLOAT DEFAULT 0.0 CHECK (stage_progress >= 0 AND stage_progress <= 100),
    overall_progress FLOAT DEFAULT 0.0 CHECK (overall_progress >= 0 AND overall_progress <= 100),
    
    -- Stage timing
    stage_started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    stage_elapsed_seconds FLOAT DEFAULT 0.0,
    
    -- Time estimates
    estimated_time_remaining_seconds FLOAT,
    estimated_completion_at TIMESTAMP WITH TIME ZONE,
    
    -- Stage history
    stage_history JSONB DEFAULT '[]',
    
    -- Metadata
    video_duration_seconds FLOAT,
    video_file_size_bytes BIGINT,
    processing_params JSONB DEFAULT '{}',
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_progress_upload_id (upload_id),
    INDEX idx_progress_job_id (job_id),
    INDEX idx_progress_user_id (user_id),
    INDEX idx_progress_current_stage (current_stage),
    INDEX idx_progress_updated_at (updated_at DESC)
);

-- Table: processing_stage_metrics
-- Historical data for estimating processing times
CREATE TABLE IF NOT EXISTS processing_stage_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    stage_name VARCHAR(50) NOT NULL,
    
    -- Video characteristics
    video_duration_seconds FLOAT,
    video_file_size_bytes BIGINT,
    video_resolution VARCHAR(20),
    video_codec VARCHAR(50),
    
    -- Processing metrics
    actual_duration_seconds FLOAT NOT NULL,
    cpu_usage_percent FLOAT,
    memory_usage_mb FLOAT,
    
    -- Context
    platform VARCHAR(50),
    processing_params JSONB DEFAULT '{}',
    success BOOLEAN DEFAULT true,
    
    -- Timestamps
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes for efficient queries
    INDEX idx_metrics_stage_name (stage_name),
    INDEX idx_metrics_duration (video_duration_seconds),
    INDEX idx_metrics_recorded_at (recorded_at DESC)
);

-- Table: processing_stages_config
-- Configuration for processing stages
CREATE TABLE IF NOT EXISTS processing_stages_config (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    stage_name VARCHAR(50) UNIQUE NOT NULL,
    stage_order INTEGER NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    description TEXT,
    
    -- Weight for overall progress calculation (0-1)
    progress_weight FLOAT DEFAULT 0.25 CHECK (progress_weight >= 0 AND progress_weight <= 1),
    
    -- Estimation parameters
    base_duration_seconds FLOAT DEFAULT 10.0,
    duration_per_minute_video FLOAT DEFAULT 5.0,
    duration_per_gb_size FLOAT DEFAULT 2.0,
    
    -- UI configuration
    icon VARCHAR(50),
    color VARCHAR(7),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Insert default processing stages
INSERT INTO processing_stages_config (stage_name, stage_order, display_name, description, progress_weight, icon, color) VALUES
    ('upload', 1, 'Uploading', 'Uploading video to storage', 0.15, 'upload', '#3B82F6'),
    ('analyze', 2, 'Analyzing', 'Analyzing video content and metadata', 0.25, 'analytics', '#8B5CF6'),
    ('generate', 3, 'Generating Clips', 'AI generating clip suggestions', 0.40, 'auto_awesome', '#10B981'),
    ('export', 4, 'Exporting', 'Preparing clips for download', 0.20, 'download', '#F59E0B')
ON CONFLICT (stage_name) DO NOTHING;

-- Function: update_progress_timestamp
CREATE OR REPLACE FUNCTION update_progress_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    
    -- Calculate stage elapsed time
    IF NEW.stage_started_at IS NOT NULL THEN
        NEW.stage_elapsed_seconds = EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - NEW.stage_started_at));
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for automatic timestamp updates
CREATE TRIGGER update_video_processing_progress_timestamp
    BEFORE UPDATE ON video_processing_progress
    FOR EACH ROW
    EXECUTE FUNCTION update_progress_timestamp();

-- Function: record_stage_transition
CREATE OR REPLACE FUNCTION record_stage_transition(
    p_upload_id VARCHAR,
    p_new_stage VARCHAR,
    p_stage_progress FLOAT DEFAULT 0.0,
    p_overall_progress FLOAT DEFAULT NULL
)
RETURNS UUID AS $$
DECLARE
    v_progress_id UUID;
    v_previous_stage VARCHAR;
    v_stage_history JSONB;
BEGIN
    -- Get current progress record
    SELECT id, current_stage, stage_history
    INTO v_progress_id, v_previous_stage, v_stage_history
    FROM video_processing_progress
    WHERE upload_id = p_upload_id
    ORDER BY created_at DESC
    LIMIT 1;
    
    -- If previous stage exists, add it to history
    IF v_previous_stage IS NOT NULL AND v_previous_stage != p_new_stage THEN
        v_stage_history = v_stage_history || jsonb_build_object(
            'stage', v_previous_stage,
            'completed_at', CURRENT_TIMESTAMP,
            'duration_seconds', EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - 
                (SELECT stage_started_at FROM video_processing_progress WHERE id = v_progress_id)))
        );
    END IF;
    
    -- Update progress record
    UPDATE video_processing_progress
    SET 
        current_stage = p_new_stage,
        stage_progress = p_stage_progress,
        overall_progress = COALESCE(p_overall_progress, overall_progress),
        stage_started_at = CURRENT_TIMESTAMP,
        stage_elapsed_seconds = 0,
        stage_history = v_stage_history
    WHERE id = v_progress_id;
    
    RETURN v_progress_id;
END;
$$ LANGUAGE plpgsql;

-- Function: estimate_processing_time
CREATE OR REPLACE FUNCTION estimate_processing_time(
    p_stage_name VARCHAR,
    p_video_duration_seconds FLOAT,
    p_video_file_size_bytes BIGINT
)
RETURNS FLOAT AS $$
DECLARE
    v_base_duration FLOAT;
    v_duration_per_minute FLOAT;
    v_duration_per_gb FLOAT;
    v_estimated_seconds FLOAT;
    v_historical_avg FLOAT;
BEGIN
    -- Get stage configuration
    SELECT base_duration_seconds, duration_per_minute_video, duration_per_gb_size
    INTO v_base_duration, v_duration_per_minute, v_duration_per_gb
    FROM processing_stages_config
    WHERE stage_name = p_stage_name;
    
    -- Calculate base estimate
    v_estimated_seconds = v_base_duration;
    
    IF p_video_duration_seconds IS NOT NULL THEN
        v_estimated_seconds = v_estimated_seconds + (p_video_duration_seconds / 60.0 * v_duration_per_minute);
    END IF;
    
    IF p_video_file_size_bytes IS NOT NULL THEN
        v_estimated_seconds = v_estimated_seconds + (p_video_file_size_bytes / 1073741824.0 * v_duration_per_gb);
    END IF;
    
    -- Get historical average for similar videos
    SELECT AVG(actual_duration_seconds)
    INTO v_historical_avg
    FROM processing_stage_metrics
    WHERE stage_name = p_stage_name
        AND video_duration_seconds BETWEEN p_video_duration_seconds * 0.8 AND p_video_duration_seconds * 1.2
        AND success = true
        AND recorded_at > CURRENT_TIMESTAMP - INTERVAL '30 days';
    
    -- Blend estimate with historical data if available
    IF v_historical_avg IS NOT NULL THEN
        v_estimated_seconds = (v_estimated_seconds * 0.3) + (v_historical_avg * 0.7);
    END IF;
    
    RETURN v_estimated_seconds;
END;
$$ LANGUAGE plpgsql;

-- Function: calculate_overall_progress
CREATE OR REPLACE FUNCTION calculate_overall_progress(
    p_current_stage VARCHAR,
    p_stage_progress FLOAT,
    p_stage_history JSONB
)
RETURNS FLOAT AS $$
DECLARE
    v_total_weight FLOAT := 0;
    v_completed_weight FLOAT := 0;
    v_current_weight FLOAT;
    v_stage RECORD;
BEGIN
    -- Calculate completed stages weight
    FOR v_stage IN 
        SELECT jsonb_array_elements(p_stage_history) AS stage_data
    LOOP
        SELECT progress_weight INTO v_current_weight
        FROM processing_stages_config
        WHERE stage_name = v_stage.stage_data->>'stage';
        
        v_completed_weight = v_completed_weight + COALESCE(v_current_weight, 0.25);
    END LOOP;
    
    -- Add current stage progress
    SELECT progress_weight INTO v_current_weight
    FROM processing_stages_config
    WHERE stage_name = p_current_stage;
    
    v_completed_weight = v_completed_weight + (COALESCE(v_current_weight, 0.25) * p_stage_progress / 100.0);
    
    -- Get total weight
    SELECT SUM(progress_weight) INTO v_total_weight
    FROM processing_stages_config;
    
    -- Calculate percentage
    RETURN LEAST(100.0, (v_completed_weight / v_total_weight) * 100.0);
END;
$$ LANGUAGE plpgsql;

-- View: current_processing_status
CREATE OR REPLACE VIEW current_processing_status AS
SELECT 
    p.upload_id,
    p.job_id,
    p.user_id,
    p.current_stage,
    s.display_name as stage_display_name,
    s.icon as stage_icon,
    s.color as stage_color,
    p.stage_progress,
    p.overall_progress,
    p.stage_elapsed_seconds,
    p.estimated_time_remaining_seconds,
    p.estimated_completion_at,
    p.video_duration_seconds,
    p.video_file_size_bytes,
    p.created_at,
    p.updated_at,
    j.status as job_status,
    j.storage_path,
    j.metadata as job_metadata
FROM video_processing_progress p
LEFT JOIN processing_stages_config s ON p.current_stage = s.stage_name
LEFT JOIN processing_jobs j ON p.job_id = j.job_id
WHERE p.id IN (
    SELECT DISTINCT ON (upload_id) id
    FROM video_processing_progress
    ORDER BY upload_id, created_at DESC
);

-- RLS Policies
ALTER TABLE video_processing_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE processing_stage_metrics ENABLE ROW LEVEL SECURITY;
ALTER TABLE processing_stages_config ENABLE ROW LEVEL SECURITY;

-- Users can view their own progress
CREATE POLICY "Users can view own progress" ON video_processing_progress
    FOR SELECT USING (auth.uid()::text = user_id);

-- Service role has full access
CREATE POLICY "Service role full access progress" ON video_processing_progress
    FOR ALL USING (auth.role() = 'service_role');

-- Everyone can read stage metrics (for estimates)
CREATE POLICY "Public read stage metrics" ON processing_stage_metrics
    FOR SELECT USING (true);

-- Only service role can write metrics
CREATE POLICY "Service role write metrics" ON processing_stage_metrics
    FOR INSERT USING (auth.role() = 'service_role');

-- Everyone can read stage config
CREATE POLICY "Public read stage config" ON processing_stages_config
    FOR SELECT USING (true);

-- Only service role can modify config
CREATE POLICY "Service role modify config" ON processing_stages_config
    FOR ALL USING (auth.role() = 'service_role');

-- Grant permissions
GRANT SELECT ON video_processing_progress TO anon, authenticated;
GRANT ALL ON video_processing_progress TO service_role;
GRANT SELECT ON processing_stage_metrics TO anon, authenticated;
GRANT ALL ON processing_stage_metrics TO service_role;
GRANT SELECT ON processing_stages_config TO anon, authenticated;
GRANT ALL ON processing_stages_config TO service_role;
GRANT SELECT ON current_processing_status TO anon, authenticated;

-- Grant function execution
GRANT EXECUTE ON FUNCTION record_stage_transition TO authenticated, service_role;
GRANT EXECUTE ON FUNCTION estimate_processing_time TO anon, authenticated, service_role;
GRANT EXECUTE ON FUNCTION calculate_overall_progress TO anon, authenticated, service_role;