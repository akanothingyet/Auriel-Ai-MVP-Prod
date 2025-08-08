-- Complete Supabase Schema Fix for Auriel AI
-- This script fixes all missing tables and schema issues

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Fix auth schema issues first
CREATE SCHEMA IF NOT EXISTS auth;

-- Remove NOT NULL constraint from provider_id if it exists
DO $$ 
BEGIN
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_schema = 'auth' 
        AND table_name = 'identities' 
        AND column_name = 'provider_id'
        AND is_nullable = 'NO'
    ) THEN
        ALTER TABLE auth.identities ALTER COLUMN provider_id DROP NOT NULL;
    END IF;
END $$;

-- Create function to automatically populate provider_id
CREATE OR REPLACE FUNCTION auth.set_provider_id_if_null()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.provider_id IS NULL AND NEW.provider = 'email' THEN
        NEW.provider_id := NEW.identity_data->>'email';
    END IF;
    
    IF NEW.provider_id IS NULL THEN
        NEW.provider_id := gen_random_uuid()::text;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Drop and recreate trigger
DROP TRIGGER IF EXISTS set_provider_id_trigger ON auth.identities;
CREATE TRIGGER set_provider_id_trigger
    BEFORE INSERT ON auth.identities
    FOR EACH ROW
    EXECUTE FUNCTION auth.set_provider_id_if_null();

-- Create users table if not exists (for non-auth schema references)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Create user_settings table (required by auth service)
CREATE TABLE IF NOT EXISTS user_settings (
    user_id UUID PRIMARY KEY,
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

-- Create user_roles table with is_banned column (required by auth service)
CREATE TABLE IF NOT EXISTS user_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    role TEXT NOT NULL,
    is_banned BOOLEAN DEFAULT FALSE,
    banned_at TIMESTAMP,
    banned_reason TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT unique_user_role UNIQUE (user_id, role)
);

-- Main videos table from the original schema
CREATE TABLE IF NOT EXISTS videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID,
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
CREATE TABLE IF NOT EXISTS analysis_results (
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
CREATE TABLE IF NOT EXISTS clips (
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

-- Training videos for learning
CREATE TABLE IF NOT EXISTS training_videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID,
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
CREATE TABLE IF NOT EXISTS learned_patterns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID,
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
CREATE TABLE IF NOT EXISTS processing_queue (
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

-- Performance metrics for learning
CREATE TABLE IF NOT EXISTS clip_performance (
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

-- Create all necessary indexes
CREATE INDEX IF NOT EXISTS idx_videos_user_id ON videos(user_id);
CREATE INDEX IF NOT EXISTS idx_videos_status ON videos(status);
CREATE INDEX IF NOT EXISTS idx_analysis_video_id ON analysis_results(video_id);
CREATE INDEX IF NOT EXISTS idx_clips_video_id ON clips(video_id);
CREATE INDEX IF NOT EXISTS idx_clips_platform ON clips(platform);
CREATE INDEX IF NOT EXISTS idx_training_videos_user_id ON training_videos(user_id);
CREATE INDEX IF NOT EXISTS idx_learned_patterns_user_id ON learned_patterns(user_id);
CREATE INDEX IF NOT EXISTS idx_queue_status ON processing_queue(status);
CREATE INDEX IF NOT EXISTS idx_queue_priority ON processing_queue(priority DESC);
CREATE INDEX IF NOT EXISTS idx_user_settings_user_id ON user_settings(user_id);
CREATE INDEX IF NOT EXISTS idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX IF NOT EXISTS idx_user_roles_is_banned ON user_roles(is_banned);

-- Create updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Add updated_at triggers
DROP TRIGGER IF EXISTS update_user_settings_updated_at ON user_settings;
CREATE TRIGGER update_user_settings_updated_at 
    BEFORE UPDATE ON user_settings
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_user_roles_updated_at ON user_roles;
CREATE TRIGGER update_user_roles_updated_at 
    BEFORE UPDATE ON user_roles
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Enable RLS for security
ALTER TABLE user_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE clips ENABLE ROW LEVEL SECURITY;
ALTER TABLE training_videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE learned_patterns ENABLE ROW LEVEL SECURITY;

-- Create RLS policies for user_settings
CREATE POLICY IF NOT EXISTS "Users can view own settings" ON user_settings
    FOR SELECT USING (
        user_id IN (
            SELECT id FROM auth.users WHERE auth.uid() = id
            UNION ALL
            SELECT user_id FROM users WHERE user_id = auth.uid()
        )
    );

CREATE POLICY IF NOT EXISTS "Users can update own settings" ON user_settings
    FOR UPDATE USING (
        user_id IN (
            SELECT id FROM auth.users WHERE auth.uid() = id
            UNION ALL
            SELECT user_id FROM users WHERE user_id = auth.uid()
        )
    );

CREATE POLICY IF NOT EXISTS "Users can insert own settings" ON user_settings
    FOR INSERT WITH CHECK (
        user_id IN (
            SELECT id FROM auth.users WHERE auth.uid() = id
            UNION ALL
            SELECT user_id FROM users WHERE user_id = auth.uid()
        )
    );

-- Create RLS policies for user_roles
CREATE POLICY IF NOT EXISTS "Users can view own roles" ON user_roles
    FOR SELECT USING (
        user_id IN (
            SELECT id FROM auth.users WHERE auth.uid() = id
            UNION ALL
            SELECT user_id FROM users WHERE user_id = auth.uid()
        )
    );

-- Only admins can manage roles
CREATE POLICY IF NOT EXISTS "Admins can manage all roles" ON user_roles
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM user_roles 
            WHERE user_id = auth.uid() 
            AND role = 'admin'
            AND NOT is_banned
        )
    );

-- Basic RLS for videos (users can see their own)
CREATE POLICY IF NOT EXISTS "Users can view own videos" ON videos
    FOR SELECT USING (
        user_id IN (
            SELECT id FROM auth.users WHERE auth.uid() = id
            UNION ALL
            SELECT user_id FROM users WHERE user_id = auth.uid()
        )
    );

CREATE POLICY IF NOT EXISTS "Users can insert own videos" ON videos
    FOR INSERT WITH CHECK (
        user_id IN (
            SELECT id FROM auth.users WHERE auth.uid() = id
            UNION ALL
            SELECT user_id FROM users WHERE user_id = auth.uid()
        )
    );

-- Grant necessary permissions
GRANT USAGE ON SCHEMA public TO anon, authenticated;
GRANT ALL ON ALL TABLES IN SCHEMA public TO anon, authenticated;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO anon, authenticated;
GRANT ALL ON ALL ROUTINES IN SCHEMA public TO anon, authenticated;

-- Add comments for documentation
COMMENT ON TABLE user_settings IS 'Stores user preferences and settings for video processing';
COMMENT ON TABLE user_roles IS 'Manages user roles and permissions, including ban status';
COMMENT ON COLUMN user_roles.is_banned IS 'Whether the user is banned from the system';

-- Final verification query to check all tables exist
DO $$
BEGIN
    RAISE NOTICE 'Schema fix completed. Verifying tables...';
    
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'user_settings') THEN
        RAISE NOTICE '✓ user_settings table exists';
    ELSE
        RAISE WARNING '✗ user_settings table missing';
    END IF;
    
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'user_roles') THEN
        RAISE NOTICE '✓ user_roles table exists';
    ELSE
        RAISE WARNING '✗ user_roles table missing';
    END IF;
    
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'user_roles' AND column_name = 'is_banned') THEN
        RAISE NOTICE '✓ user_roles.is_banned column exists';
    ELSE
        RAISE WARNING '✗ user_roles.is_banned column missing';
    END IF;
END $$;