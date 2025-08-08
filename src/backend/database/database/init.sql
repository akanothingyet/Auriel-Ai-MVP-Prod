-- Auriel AI Database Initialization Script
-- This script sets up the core database schema for the Auriel AI MVP

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create enum types
CREATE TYPE processing_status AS ENUM ('pending', 'processing', 'completed', 'failed');
CREATE TYPE platform_type AS ENUM ('tiktok', 'youtube_shorts', 'instagram_reels', 'all');
CREATE TYPE content_type AS ENUM ('entertainment', 'educational', 'promotional', 'news', 'lifestyle');

-- Core Tables

-- Users table (for Directus integration)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT true,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Video projects table
CREATE TABLE IF NOT EXISTS video_projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    original_filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_size BIGINT NOT NULL,
    duration_seconds INTEGER,
    format VARCHAR(10),
    upload_timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    processing_status processing_status DEFAULT 'pending',
    target_platform platform_type DEFAULT 'all',
    content_type content_type,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Processing jobs table
CREATE TABLE IF NOT EXISTS processing_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_project_id UUID REFERENCES video_projects(id) ON DELETE CASCADE,
    status processing_status DEFAULT 'pending',
    progress INTEGER DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
    current_stage TEXT,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    error_message TEXT,
    results JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Generated clips table
CREATE TABLE IF NOT EXISTS generated_clips (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_project_id UUID REFERENCES video_projects(id) ON DELETE CASCADE,
    processing_job_id UUID REFERENCES processing_jobs(id) ON DELETE CASCADE,
    clip_name VARCHAR(255) NOT NULL,
    start_time_seconds INTEGER NOT NULL,
    end_time_seconds INTEGER NOT NULL,
    duration_seconds INTEGER NOT NULL,
    viral_score DECIMAL(4,3) CHECK (viral_score >= 0 AND viral_score <= 1),
    file_path VARCHAR(500),
    detected_patterns TEXT[],
    viral_phrases TEXT[],
    platform_scores JSONB DEFAULT '{}'::jsonb,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- AI analysis results table
CREATE TABLE IF NOT EXISTS ai_analysis (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_project_id UUID REFERENCES video_projects(id) ON DELETE CASCADE,
    analysis_type VARCHAR(50) NOT NULL, -- 'intake', 'emotion', 'transcription', 'visual', etc.
    results JSONB NOT NULL DEFAULT '{}'::jsonb,
    confidence_score DECIMAL(4,3) CHECK (confidence_score >= 0 AND confidence_score <= 1),
    processing_time_ms INTEGER,
    model_version VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Pattern library table
CREATE TABLE IF NOT EXISTS viral_patterns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    type VARCHAR(100) NOT NULL, -- 'hook', 'emotional_peak', 'transition', etc.
    description TEXT,
    success_rate DECIMAL(4,3) CHECK (success_rate >= 0 AND success_rate <= 1),
    usage_count INTEGER DEFAULT 0,
    pattern_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- System metrics table
CREATE TABLE IF NOT EXISTS system_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(10,4),
    metric_metadata JSONB DEFAULT '{}'::jsonb,
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- User feedback table
CREATE TABLE IF NOT EXISTS user_feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    video_project_id UUID REFERENCES video_projects(id) ON DELETE CASCADE,
    clip_id UUID REFERENCES generated_clips(id) ON DELETE CASCADE,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    feedback_text TEXT,
    feedback_type VARCHAR(50), -- 'clip_quality', 'viral_accuracy', 'platform_optimization'
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_video_projects_user_id ON video_projects(user_id);
CREATE INDEX IF NOT EXISTS idx_video_projects_status ON video_projects(processing_status);
CREATE INDEX IF NOT EXISTS idx_video_projects_created_at ON video_projects(created_at);

CREATE INDEX IF NOT EXISTS idx_processing_jobs_video_project_id ON processing_jobs(video_project_id);
CREATE INDEX IF NOT EXISTS idx_processing_jobs_status ON processing_jobs(status);
CREATE INDEX IF NOT EXISTS idx_processing_jobs_created_at ON processing_jobs(created_at);

CREATE INDEX IF NOT EXISTS idx_generated_clips_video_project_id ON generated_clips(video_project_id);
CREATE INDEX IF NOT EXISTS idx_generated_clips_viral_score ON generated_clips(viral_score);
CREATE INDEX IF NOT EXISTS idx_generated_clips_created_at ON generated_clips(created_at);

CREATE INDEX IF NOT EXISTS idx_ai_analysis_video_project_id ON ai_analysis(video_project_id);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_type ON ai_analysis(analysis_type);
CREATE INDEX IF NOT EXISTS idx_ai_analysis_created_at ON ai_analysis(created_at);

CREATE INDEX IF NOT EXISTS idx_viral_patterns_type ON viral_patterns(type);
CREATE INDEX IF NOT EXISTS idx_viral_patterns_success_rate ON viral_patterns(success_rate);
CREATE INDEX IF NOT EXISTS idx_viral_patterns_is_active ON viral_patterns(is_active);

CREATE INDEX IF NOT EXISTS idx_system_metrics_name ON system_metrics(metric_name);
CREATE INDEX IF NOT EXISTS idx_system_metrics_recorded_at ON system_metrics(recorded_at);

CREATE INDEX IF NOT EXISTS idx_user_feedback_user_id ON user_feedback(user_id);
CREATE INDEX IF NOT EXISTS idx_user_feedback_video_project_id ON user_feedback(video_project_id);
CREATE INDEX IF NOT EXISTS idx_user_feedback_created_at ON user_feedback(created_at);

-- Insert sample data
INSERT INTO users (email, username, first_name, last_name, metadata) VALUES 
('admin@aurielai.com', 'admin', 'Auriel', 'Admin', '{"role": "admin", "permissions": ["all"]}'),
('demo@aurielai.com', 'demo', 'Demo', 'User', '{"role": "user", "permissions": ["basic"]}')
ON CONFLICT (email) DO NOTHING;

-- Insert sample viral patterns
INSERT INTO viral_patterns (name, type, description, success_rate, pattern_data) VALUES
('Strong Hook Opening', 'hook', 'Attention-grabbing first 3 seconds that immediately capture viewer interest', 0.89, '{"duration": 3, "elements": ["surprise", "question", "bold_statement"]}'),
('Emotional Peak Moment', 'engagement', 'High emotional intensity moment that drives engagement', 0.76, '{"emotions": ["joy", "surprise", "excitement"], "timing": "mid_video"}'),
('Perfect Loop Ending', 'retention', 'Seamless ending that encourages rewatching', 0.82, '{"loop_type": "visual", "transition_smooth": true}'),
('Trending Audio Match', 'audio', 'Audio that aligns with current platform trends', 0.71, '{"platforms": ["tiktok", "instagram"], "trend_alignment": true}'),
('Quick Cuts Pacing', 'visual', 'Fast-paced editing that maintains attention', 0.68, '{"cut_frequency": "high", "attention_retention": 0.85}')
ON CONFLICT DO NOTHING;

-- Create updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply updated_at triggers
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_video_projects_updated_at BEFORE UPDATE ON video_projects FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_processing_jobs_updated_at BEFORE UPDATE ON processing_jobs FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_generated_clips_updated_at BEFORE UPDATE ON generated_clips FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_viral_patterns_updated_at BEFORE UPDATE ON viral_patterns FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Grant permissions for Directus
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO auriel_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO auriel_admin;

-- Create views for analytics
CREATE VIEW IF NOT EXISTS analytics_overview AS
SELECT 
    COUNT(DISTINCT vp.id) as total_videos,
    COUNT(DISTINCT gc.id) as total_clips,
    AVG(gc.viral_score) as avg_viral_score,
    COUNT(DISTINCT u.id) as active_users,
    COUNT(DISTINCT CASE WHEN pj.status = 'completed' THEN pj.id END) as completed_jobs,
    COUNT(DISTINCT CASE WHEN pj.status = 'failed' THEN pj.id END) as failed_jobs
FROM video_projects vp
LEFT JOIN users u ON vp.user_id = u.id
LEFT JOIN processing_jobs pj ON vp.id = pj.video_project_id
LEFT JOIN generated_clips gc ON vp.id = gc.video_project_id;

-- Grant view permissions
GRANT SELECT ON analytics_overview TO auriel_admin;

-- AI Models and Processing Schema will be loaded by 02-ai_models_schema.sql