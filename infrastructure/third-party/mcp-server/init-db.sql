-- Auriel AI Database Schema
-- Initialize PostgreSQL database for MCP Server

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Videos table
CREATE TABLE IF NOT EXISTS videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    storage_path VARCHAR(500) NOT NULL,
    file_size_mb DECIMAL(10,2),
    duration_seconds INTEGER,
    platforms TEXT[],
    status VARCHAR(50) DEFAULT 'pending',
    processing_started_at TIMESTAMP,
    processing_completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Training videos table
CREATE TABLE IF NOT EXISTS training_videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL,
    storage_path VARCHAR(500) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    platform VARCHAR(50) NOT NULL,
    views INTEGER DEFAULT 0,
    likes INTEGER DEFAULT 0,
    shares INTEGER DEFAULT 0,
    engagement_rate DECIMAL(5,2) DEFAULT 0,
    viral_score DECIMAL(5,2) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Analysis results table
CREATE TABLE IF NOT EXISTS analysis_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID NOT NULL REFERENCES videos(id),
    analyzer_type VARCHAR(100) NOT NULL,
    results JSONB NOT NULL,
    confidence DECIMAL(5,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Learned patterns table
CREATE TABLE IF NOT EXISTS learned_patterns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL,
    video_id UUID REFERENCES videos(id),
    pattern_type VARCHAR(100) NOT NULL,
    pattern_embedding FLOAT[],
    success_metrics JSONB,
    metadata JSONB,
    success_rate DECIMAL(5,2) DEFAULT 0,
    sample_count INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_videos_user_id ON videos(user_id);
CREATE INDEX idx_videos_status ON videos(status);
CREATE INDEX idx_training_videos_user_id ON training_videos(user_id);
CREATE INDEX idx_training_videos_engagement ON training_videos(engagement_rate DESC);
CREATE INDEX idx_analysis_results_video_id ON analysis_results(video_id);
CREATE INDEX idx_learned_patterns_user_id ON learned_patterns(user_id);

-- Create update trigger for updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_videos_updated_at BEFORE UPDATE ON videos
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert sample data
INSERT INTO videos (user_id, original_filename, storage_path, file_size_mb, duration_seconds, platforms, status)
VALUES 
    ('11111111-1111-1111-1111-111111111111'::uuid, 'sample-video.mp4', '/storage/sample-video.mp4', 25.5, 120, ARRAY['tiktok', 'instagram'], 'completed');

INSERT INTO training_videos (user_id, storage_path, original_filename, platform, views, likes, shares, engagement_rate, viral_score)
VALUES 
    ('11111111-1111-1111-1111-111111111111'::uuid, '/storage/viral-video.mp4', 'viral-video.mp4', 'tiktok', 1000000, 250000, 50000, 30.0, 95.5);

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO CURRENT_USER;