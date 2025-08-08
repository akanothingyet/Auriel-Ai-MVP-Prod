-- Auriel AI Database Schema Setup
-- This script creates all necessary tables, indexes, and relationships for the video processing platform

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create custom types
DO $$ BEGIN
    CREATE TYPE processing_status AS ENUM ('pending', 'processing', 'completed', 'failed', 'cancelled');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE export_status AS ENUM ('pending', 'processing', 'completed', 'failed');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE clip_status AS ENUM ('suggested', 'selected', 'rejected', 'exported');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Users and authentication (integrates with Supabase Auth)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    auth_id UUID UNIQUE NOT NULL, -- Supabase auth.users.id
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE,
    full_name VARCHAR(255),
    avatar_url TEXT,
    preferences JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Teams for collaboration
CREATE TABLE IF NOT EXISTS teams (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    settings JSONB DEFAULT '{}',
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Team membership
CREATE TABLE IF NOT EXISTS team_members (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL DEFAULT 'member',
    permissions JSONB DEFAULT '{}',
    joined_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(team_id, user_id)
);

-- Video projects (main video table)
CREATE TABLE IF NOT EXISTS video_projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    team_id UUID REFERENCES teams(id) ON DELETE SET NULL,
    title VARCHAR(500) NOT NULL,
    description TEXT,
    original_filename VARCHAR(500),
    file_path TEXT NOT NULL,
    file_size BIGINT,
    duration_seconds DECIMAL(10,2),
    width INTEGER,
    height INTEGER,
    fps DECIMAL(5,2),
    codec VARCHAR(50),
    thumbnail_url TEXT,
    processing_status processing_status DEFAULT 'pending',
    processing_stage VARCHAR(100),
    processing_progress DECIMAL(5,2) DEFAULT 0,
    error_message TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    processed_at TIMESTAMP WITH TIME ZONE
) PARTITION BY RANGE (created_at);

-- Create monthly partitions for video_projects
CREATE TABLE IF NOT EXISTS video_projects_2025_01 PARTITION OF video_projects
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');
CREATE TABLE IF NOT EXISTS video_projects_2025_02 PARTITION OF video_projects
    FOR VALUES FROM ('2025-02-01') TO ('2025-03-01');
CREATE TABLE IF NOT EXISTS video_projects_2025_03 PARTITION OF video_projects
    FOR VALUES FROM ('2025-03-01') TO ('2025-04-01');

-- Video clips/segments
CREATE TABLE IF NOT EXISTS video_clips (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID NOT NULL,
    user_id UUID REFERENCES users(id),
    title VARCHAR(500),
    description TEXT,
    start_time DECIMAL(10,3) NOT NULL,
    end_time DECIMAL(10,3) NOT NULL,
    duration DECIMAL(10,3) GENERATED ALWAYS AS (end_time - start_time) STORED,
    thumbnail_url TEXT,
    preview_url TEXT,
    status clip_status DEFAULT 'suggested',
    ai_confidence DECIMAL(3,2),
    ai_reasons JSONB DEFAULT '[]',
    tags TEXT[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT valid_clip_times CHECK (end_time > start_time)
);

-- AI analysis results (stores output from 52 AI systems)
CREATE TABLE IF NOT EXISTS ai_analysis_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID NOT NULL,
    ai_system VARCHAR(100) NOT NULL,
    ai_version VARCHAR(50),
    results_data JSONB NOT NULL,
    confidence DECIMAL(3,2),
    processing_time_ms INTEGER,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(video_id, ai_system, ai_version)
) PARTITION BY LIST (ai_system);

-- Create partitions for major AI systems
CREATE TABLE IF NOT EXISTS ai_results_viral PARTITION OF ai_analysis_results
    FOR VALUES IN ('viral_prediction', 'trend_analysis', 'audience_targeting');
CREATE TABLE IF NOT EXISTS ai_results_content PARTITION OF ai_analysis_results
    FOR VALUES IN ('scene_detection', 'object_recognition', 'face_detection');
CREATE TABLE IF NOT EXISTS ai_results_audio PARTITION OF ai_analysis_results
    FOR VALUES IN ('speech_to_text', 'music_detection', 'audio_quality');
CREATE TABLE IF NOT EXISTS ai_results_other PARTITION OF ai_analysis_results
    DEFAULT;

-- Processing queue for background jobs
CREATE TABLE IF NOT EXISTS processing_queue (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID NOT NULL,
    job_type VARCHAR(100) NOT NULL,
    priority INTEGER DEFAULT 50,
    status processing_status DEFAULT 'pending',
    attempts INTEGER DEFAULT 0,
    max_attempts INTEGER DEFAULT 3,
    payload JSONB DEFAULT '{}',
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Export jobs and history
CREATE TABLE IF NOT EXISTS export_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    video_id UUID NOT NULL,
    clip_ids UUID[] NOT NULL,
    platform VARCHAR(50) NOT NULL,
    preset_id UUID,
    export_settings JSONB NOT NULL,
    status export_status DEFAULT 'pending',
    progress DECIMAL(5,2) DEFAULT 0,
    output_path TEXT,
    file_size BIGINT,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Platform export presets
CREATE TABLE IF NOT EXISTS export_presets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    platform VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    settings JSONB NOT NULL,
    is_default BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(platform, name)
);

-- User activity tracking
CREATE TABLE IF NOT EXISTS user_activity (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50),
    resource_id UUID,
    metadata JSONB DEFAULT '{}',
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
) PARTITION BY RANGE (created_at);

-- Create monthly partitions for user_activity
CREATE TABLE IF NOT EXISTS user_activity_2025_01 PARTITION OF user_activity
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');
CREATE TABLE IF NOT EXISTS user_activity_2025_02 PARTITION OF user_activity
    FOR VALUES FROM ('2025-02-01') TO ('2025-03-01');

-- System metrics for monitoring
CREATE TABLE IF NOT EXISTS system_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL,
    tags JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
) PARTITION BY RANGE (created_at);

-- Create daily partitions for metrics
CREATE TABLE IF NOT EXISTS system_metrics_2025_01_30 PARTITION OF system_metrics
    FOR VALUES FROM ('2025-01-30') TO ('2025-01-31');

-- Create optimized indexes

-- Users and teams
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_auth_id ON users(auth_id);
CREATE INDEX idx_teams_slug ON teams(slug);
CREATE INDEX idx_team_members_user ON team_members(user_id);
CREATE INDEX idx_team_members_team ON team_members(team_id);

-- Video projects (most important indexes)
CREATE INDEX idx_videos_user_status ON video_projects(user_id, processing_status, created_at DESC);
CREATE INDEX idx_videos_team_status ON video_projects(team_id, processing_status, created_at DESC);
CREATE INDEX idx_videos_status ON video_projects(processing_status) WHERE processing_status IN ('pending', 'processing');
CREATE INDEX idx_videos_created ON video_projects(created_at DESC);

-- Video clips
CREATE INDEX idx_clips_video ON video_clips(video_id);
CREATE INDEX idx_clips_video_status ON video_clips(video_id, status);
CREATE INDEX idx_clips_user ON video_clips(user_id);
CREATE INDEX idx_clips_status ON video_clips(status) WHERE status = 'selected';
CREATE INDEX idx_clips_tags ON video_clips USING GIN(tags);

-- AI analysis results
CREATE INDEX idx_ai_results_video ON ai_analysis_results(video_id);
CREATE INDEX idx_ai_results_video_system ON ai_analysis_results(video_id, ai_system);
CREATE INDEX idx_ai_results_data ON ai_analysis_results USING GIN(results_data);
CREATE INDEX idx_ai_results_created ON ai_analysis_results(created_at DESC);

-- Processing queue
CREATE INDEX idx_queue_status_priority ON processing_queue(status, priority DESC) WHERE status = 'pending';
CREATE INDEX idx_queue_video ON processing_queue(video_id);
CREATE INDEX idx_queue_created ON processing_queue(created_at);

-- Export jobs
CREATE INDEX idx_exports_user ON export_jobs(user_id);
CREATE INDEX idx_exports_video ON export_jobs(video_id);
CREATE INDEX idx_exports_status ON export_jobs(status) WHERE status IN ('pending', 'processing');
CREATE INDEX idx_exports_created ON export_jobs(created_at DESC);

-- User activity
CREATE INDEX idx_activity_user ON user_activity(user_id);
CREATE INDEX idx_activity_resource ON user_activity(resource_type, resource_id);
CREATE INDEX idx_activity_created ON user_activity(created_at DESC);

-- Create update timestamp trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply update trigger to relevant tables
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_teams_updated_at BEFORE UPDATE ON teams
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_video_projects_updated_at BEFORE UPDATE ON video_projects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_video_clips_updated_at BEFORE UPDATE ON video_clips
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Row Level Security (RLS) policies
ALTER TABLE video_projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE video_clips ENABLE ROW LEVEL SECURITY;
ALTER TABLE export_jobs ENABLE ROW LEVEL SECURITY;

-- Users can see their own videos and team videos
CREATE POLICY "Users can view own videos" ON video_projects
    FOR SELECT USING (
        user_id = auth.uid() OR 
        team_id IN (SELECT team_id FROM team_members WHERE user_id = auth.uid())
    );

-- Users can update their own videos
CREATE POLICY "Users can update own videos" ON video_projects
    FOR UPDATE USING (user_id = auth.uid());

-- Users can delete their own videos
CREATE POLICY "Users can delete own videos" ON video_projects
    FOR DELETE USING (user_id = auth.uid());

-- Insert sample platform presets
INSERT INTO export_presets (platform, name, settings, is_default) VALUES
('youtube', 'YouTube Shorts', '{"width": 1080, "height": 1920, "fps": 30, "bitrate": "8M", "format": "mp4"}', true),
('youtube', 'YouTube Standard', '{"width": 1920, "height": 1080, "fps": 30, "bitrate": "10M", "format": "mp4"}', false),
('tiktok', 'TikTok Vertical', '{"width": 1080, "height": 1920, "fps": 30, "bitrate": "6M", "format": "mp4"}', true),
('instagram', 'Instagram Reels', '{"width": 1080, "height": 1920, "fps": 30, "bitrate": "8M", "format": "mp4"}', true),
('instagram', 'Instagram Square', '{"width": 1080, "height": 1080, "fps": 30, "bitrate": "8M", "format": "mp4"}', false),
('twitter', 'Twitter Video', '{"width": 1280, "height": 720, "fps": 30, "bitrate": "5M", "format": "mp4"}', true)
ON CONFLICT (platform, name) DO NOTHING;

-- Create materialized views for performance

-- Top performing clips by AI confidence
CREATE MATERIALIZED VIEW IF NOT EXISTS top_clips_by_confidence AS
SELECT 
    vc.id,
    vc.video_id,
    vc.title,
    vc.start_time,
    vc.end_time,
    vc.ai_confidence,
    vp.title as video_title,
    vp.user_id,
    vp.team_id
FROM video_clips vc
JOIN video_projects vp ON vc.video_id = vp.id
WHERE vc.status = 'selected' AND vc.ai_confidence > 0.8
ORDER BY vc.ai_confidence DESC;

CREATE INDEX idx_top_clips_confidence ON top_clips_by_confidence(ai_confidence DESC);
CREATE INDEX idx_top_clips_user ON top_clips_by_confidence(user_id);

-- Video processing statistics
CREATE MATERIALIZED VIEW IF NOT EXISTS video_processing_stats AS
SELECT 
    DATE_TRUNC('hour', created_at) as hour,
    COUNT(*) as total_videos,
    COUNT(*) FILTER (WHERE processing_status = 'completed') as completed,
    COUNT(*) FILTER (WHERE processing_status = 'failed') as failed,
    AVG(EXTRACT(EPOCH FROM (processed_at - created_at))) as avg_processing_time_seconds
FROM video_projects
WHERE created_at > NOW() - INTERVAL '7 days'
GROUP BY DATE_TRUNC('hour', created_at);

-- Grant necessary permissions
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT ALL ON ALL TABLES IN SCHEMA public TO authenticated;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO authenticated;

-- Comments for documentation
COMMENT ON TABLE video_projects IS 'Main table for uploaded videos with processing status and metadata';
COMMENT ON TABLE video_clips IS 'Individual clips/segments extracted from videos by AI or users';
COMMENT ON TABLE ai_analysis_results IS 'Stores results from all 52 AI systems analyzing videos';
COMMENT ON TABLE processing_queue IS 'Background job queue for video processing tasks';
COMMENT ON TABLE export_jobs IS 'Tracks video export jobs to various platforms';

-- Verification query
SELECT 
    'Tables created' as status,
    COUNT(*) as table_count 
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_name IN ('video_projects', 'video_clips', 'ai_analysis_results', 'users', 'teams');