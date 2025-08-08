-- Complete Database Schema for Auriel AI MVP Migration
-- Run this in your new Supabase SQL Editor

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Create users table (if not exists)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Main videos table
CREATE TABLE videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    title TEXT,
    original_filename TEXT NOT NULL,
    original_url TEXT,
    storage_path TEXT NOT NULL,
    duration_seconds INTEGER,
    file_size_mb FLOAT,
    status TEXT DEFAULT 'uploading',
    upload_started_at TIMESTAMP DEFAULT NOW(),
    processing_started_at TIMESTAMP,
    processing_completed_at TIMESTAMP,
    platforms TEXT[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}'::jsonb,
    error_message TEXT,
    CONSTRAINT valid_status CHECK (status IN ('uploading', 'queued', 'processing', 'completed', 'failed'))
);

-- AI analysis results
CREATE TABLE analysis_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    analyzer_type TEXT NOT NULL,
    version TEXT DEFAULT '1.0',
    results JSONB NOT NULL,
    confidence FLOAT CHECK (confidence >= 0 AND confidence <= 1),
    processing_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT valid_analyzer CHECK (analyzer_type IN (
        'scene_detector', 'face_recognition', 'audio_analyzer',
        'motion_tracker', 'emotion_detector', 'text_extractor',
        'color_analyzer', 'object_detector', 'trend_analyzer',
        'music_matcher', 'speech_analyzer', 'action_detector',
        'viral_predictor', 'edit_suggester', 'quality_scorer',
        'export_optimizer'
    ))
);

-- Generated clips
CREATE TABLE clips (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    platform TEXT NOT NULL,
    clip_number INTEGER NOT NULL,
    start_time FLOAT NOT NULL,
    end_time FLOAT NOT NULL,
    duration_seconds FLOAT GENERATED ALWAYS AS (end_time - start_time) STORED,
    storage_url TEXT,
    thumbnail_url TEXT,
    viral_score FLOAT CHECK (viral_score >= 0 AND viral_score <= 1),
    title TEXT,
    description TEXT,
    hashtags TEXT[],
    export_settings JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT valid_platform CHECK (platform IN ('tiktok', 'instagram', 'youtube', 'twitter', 'linkedin'))
);

-- Training videos for learning (with all required columns)
CREATE TABLE training_videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    video_url TEXT NOT NULL,
    platform TEXT NOT NULL,
    engagement_rate FLOAT DEFAULT 0,
    viral_score FLOAT DEFAULT 0,
    views INTEGER DEFAULT 0,
    likes INTEGER DEFAULT 0,
    shares INTEGER DEFAULT 0,
    storage_path TEXT,
    original_filename TEXT,
    performance_data JSONB NOT NULL DEFAULT '{
        "views": 0,
        "likes": 0,
        "shares": 0,
        "comments": 0,
        "completion_rate": 0
    }'::jsonb,
    success_factors TEXT[],
    extracted_patterns JSONB,
    video_metadata JSONB,
    uploaded_at TIMESTAMP DEFAULT NOW(),
    analyzed_at TIMESTAMP,
    CONSTRAINT valid_training_platform CHECK (platform IN ('tiktok', 'instagram', 'youtube', 'twitter', 'linkedin'))
);

-- Learned patterns database
CREATE TABLE learned_patterns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    pattern_type TEXT NOT NULL,
    pattern_data JSONB NOT NULL,
    success_rate FLOAT,
    sample_count INTEGER DEFAULT 1,
    platforms TEXT[],
    last_updated TIMESTAMP DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb,
    CONSTRAINT valid_pattern_type CHECK (pattern_type IN (
        'hook', 'transition', 'audio', 'visual', 'text',
        'duration', 'color', 'emotion', 'pacing', 'style',
        'engagement', 'viral', 'platform_specific', 'timing'
    ))
);

-- Processing queue
CREATE TABLE processing_queue (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    priority INTEGER DEFAULT 5 CHECK (priority >= 1 AND priority <= 10),
    status TEXT DEFAULT 'pending',
    assigned_worker TEXT,
    attempts INTEGER DEFAULT 0,
    max_attempts INTEGER DEFAULT 3,
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    error_log JSONB DEFAULT '[]'::jsonb,
    CONSTRAINT valid_queue_status CHECK (status IN ('pending', 'processing', 'completed', 'failed', 'cancelled'))
);

-- User preferences and settings
CREATE TABLE user_settings (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    default_platforms TEXT[] DEFAULT '{tiktok,instagram}'::text[],
    style_preferences JSONB DEFAULT '{
        "hook_style": "question",
        "transition_type": "cut",
        "text_position": "center",
        "color_scheme": "vibrant",
        "music_preference": "trending"
    }'::jsonb,
    export_settings JSONB DEFAULT '{
        "quality": "high",
        "format": "mp4",
        "compression": "balanced"
    }'::jsonb,
    notification_preferences JSONB DEFAULT '{
        "email_on_complete": true,
        "email_on_failure": true
    }'::jsonb,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Performance metrics for learning
CREATE TABLE clip_performance (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    clip_id UUID REFERENCES clips(id) ON DELETE CASCADE,
    measured_at TIMESTAMP DEFAULT NOW(),
    views INTEGER DEFAULT 0,
    likes INTEGER DEFAULT 0,
    shares INTEGER DEFAULT 0,
    comments INTEGER DEFAULT 0,
    completion_rate FLOAT,
    avg_watch_time FLOAT,
    click_through_rate FLOAT,
    platform_data JSONB
);

-- Create indexes for performance
CREATE INDEX idx_videos_user_id ON videos(user_id);
CREATE INDEX idx_videos_status ON videos(status);
CREATE INDEX idx_analysis_video_id ON analysis_results(video_id);
CREATE INDEX idx_clips_video_id ON clips(video_id);
CREATE INDEX idx_clips_platform ON clips(platform);
CREATE INDEX idx_training_videos_user_id ON training_videos(user_id);
CREATE INDEX idx_learned_patterns_user_id ON learned_patterns(user_id);
CREATE INDEX idx_queue_status ON processing_queue(status);
CREATE INDEX idx_queue_priority ON processing_queue(priority DESC);

-- Create updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Add updated_at trigger to user_settings
CREATE TRIGGER update_user_settings_updated_at BEFORE UPDATE ON user_settings
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
