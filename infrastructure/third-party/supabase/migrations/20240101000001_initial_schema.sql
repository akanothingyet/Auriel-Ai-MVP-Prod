-- Auriel AI Initial Database Schema for Video Processing
-- Migration: 20240101000001_initial_schema.sql

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create custom types
CREATE TYPE video_status AS ENUM ('pending', 'processing', 'completed', 'failed', 'cancelled');
CREATE TYPE processing_status AS ENUM ('pending', 'in_progress', 'completed', 'failed', 'retrying');
CREATE TYPE export_status AS ENUM ('pending', 'processing', 'completed', 'failed', 'published');
CREATE TYPE platform_type AS ENUM ('tiktok', 'youtube', 'instagram', 'twitter', 'facebook');

-- Teams and user management
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    plan VARCHAR(50) DEFAULT 'free',
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE team_members (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE,
    user_id UUID NOT NULL, -- References auth.users
    role VARCHAR(50) DEFAULT 'member',
    permissions JSONB DEFAULT '{}',
    joined_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Video management
CREATE TABLE videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    file_path VARCHAR(1000) NOT NULL,
    file_size BIGINT NOT NULL,
    duration FLOAT,
    format VARCHAR(50) NOT NULL,
    resolution VARCHAR(20),
    fps FLOAT,
    bitrate INTEGER,
    codec VARCHAR(50),
    upload_date TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    processing_status video_status DEFAULT 'pending',
    metadata JSONB DEFAULT '{}',
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE,
    uploaded_by UUID NOT NULL, -- References auth.users
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- AI processing queue with priority support
CREATE TABLE processing_queue (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    task_type VARCHAR(100) NOT NULL,
    priority INTEGER DEFAULT 5, -- 1 = highest, 10 = lowest
    status processing_status DEFAULT 'pending',
    assigned_worker VARCHAR(100),
    parameters JSONB DEFAULT '{}',
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    error_message TEXT,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    processing_time_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- AI analysis results for all 52 systems
CREATE TABLE analysis_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    analysis_type VARCHAR(100) NOT NULL, -- 'face_detection', 'sentiment', 'viral_score', etc.
    model_id INTEGER,
    model_version VARCHAR(50),
    confidence_score FLOAT,
    results JSONB NOT NULL,
    processing_time_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID -- References auth.users
);

-- Video clips with AI recommendations
CREATE TABLE video_clips (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    start_time FLOAT NOT NULL, -- Start time in seconds
    end_time FLOAT NOT NULL,   -- End time in seconds
    title VARCHAR(500),
    description TEXT,
    ai_generated BOOLEAN DEFAULT TRUE,
    ai_confidence_score FLOAT,
    viral_score FLOAT,
    engagement_prediction JSONB,
    tags TEXT[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID, -- References auth.users
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE
);

-- Export jobs for different platforms
CREATE TABLE export_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    clip_id UUID REFERENCES video_clips(id) ON DELETE CASCADE,
    platform platform_type NOT NULL,
    export_settings JSONB NOT NULL,
    output_path VARCHAR(1000),
    status export_status DEFAULT 'pending',
    platform_response JSONB,
    published_url VARCHAR(1000),
    published_at TIMESTAMP WITH TIME ZONE,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID NOT NULL -- References auth.users
);

-- Real-time collaboration and comments
CREATE TABLE video_comments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    clip_id UUID REFERENCES video_clips(id) ON DELETE CASCADE,
    parent_id UUID REFERENCES video_comments(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    timestamp_reference FLOAT, -- Specific moment in video
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID NOT NULL, -- References auth.users
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE
);

-- System metrics and monitoring
CREATE TABLE system_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    metric_type VARCHAR(100) NOT NULL,
    metric_name VARCHAR(200) NOT NULL,
    metric_value FLOAT NOT NULL,
    metadata JSONB DEFAULT '{}',
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    service_name VARCHAR(100)
);

-- AI model configurations
CREATE TABLE ai_models (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    type VARCHAR(100) NOT NULL, -- 'face_detection', 'sentiment', etc.
    version VARCHAR(50) NOT NULL,
    configuration JSONB DEFAULT '{}',
    performance_metrics JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Webhook configurations for platform integrations
CREATE TABLE webhook_configs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    team_id UUID REFERENCES teams(id) ON DELETE CASCADE,
    platform platform_type NOT NULL,
    webhook_url VARCHAR(1000) NOT NULL,
    secret_key VARCHAR(500),
    configuration JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_videos_team_id ON videos(team_id);
CREATE INDEX idx_videos_processing_status ON videos(processing_status);
CREATE INDEX idx_videos_uploaded_by ON videos(uploaded_by);
CREATE INDEX idx_videos_created_at ON videos(created_at DESC);

CREATE INDEX idx_processing_queue_status ON processing_queue(status);
CREATE INDEX idx_processing_queue_priority ON processing_queue(priority);
CREATE INDEX idx_processing_queue_video_id ON processing_queue(video_id);
CREATE INDEX idx_processing_queue_created_at ON processing_queue(created_at);

CREATE INDEX idx_analysis_results_video_id ON analysis_results(video_id);
CREATE INDEX idx_analysis_results_analysis_type ON analysis_results(analysis_type);
CREATE INDEX idx_analysis_results_created_at ON analysis_results(created_at DESC);

CREATE INDEX idx_video_clips_video_id ON video_clips(video_id);
CREATE INDEX idx_video_clips_team_id ON video_clips(team_id);
CREATE INDEX idx_video_clips_viral_score ON video_clips(viral_score DESC);

CREATE INDEX idx_export_jobs_status ON export_jobs(status);
CREATE INDEX idx_export_jobs_platform ON export_jobs(platform);
CREATE INDEX idx_export_jobs_created_at ON export_jobs(created_at DESC);

CREATE INDEX idx_video_comments_video_id ON video_comments(video_id);
CREATE INDEX idx_video_comments_clip_id ON video_comments(clip_id);
CREATE INDEX idx_video_comments_team_id ON video_comments(team_id);

CREATE INDEX idx_system_metrics_metric_type ON system_metrics(metric_type);
CREATE INDEX idx_system_metrics_recorded_at ON system_metrics(recorded_at DESC);

-- Create functions for automatic timestamp updates
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply automatic timestamp updates
CREATE TRIGGER update_teams_updated_at BEFORE UPDATE ON teams FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_team_members_updated_at BEFORE UPDATE ON team_members FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_videos_updated_at BEFORE UPDATE ON videos FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_processing_queue_updated_at BEFORE UPDATE ON processing_queue FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_export_jobs_updated_at BEFORE UPDATE ON export_jobs FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_video_comments_updated_at BEFORE UPDATE ON video_comments FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_ai_models_updated_at BEFORE UPDATE ON ai_models FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_webhook_configs_updated_at BEFORE UPDATE ON webhook_configs FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();