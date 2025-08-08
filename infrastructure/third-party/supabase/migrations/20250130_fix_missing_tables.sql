-- Fix missing tables for Supabase Auth Service
-- This migration adds the missing user_settings and user_roles tables

-- Create user_settings table (from original schema)
CREATE TABLE IF NOT EXISTS user_settings (
    user_id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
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

-- Create user_roles table with is_banned column
CREATE TABLE IF NOT EXISTS user_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    is_banned BOOLEAN DEFAULT FALSE,
    banned_at TIMESTAMP,
    banned_reason TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT unique_user_role UNIQUE (user_id, role)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_user_settings_user_id ON user_settings(user_id);
CREATE INDEX IF NOT EXISTS idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX IF NOT EXISTS idx_user_roles_is_banned ON user_roles(is_banned);

-- Create updated_at trigger function if it doesn't exist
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

-- Create RLS policies for user_settings
ALTER TABLE user_settings ENABLE ROW LEVEL SECURITY;

-- Users can only view and update their own settings
CREATE POLICY "Users can view own settings" ON user_settings
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can update own settings" ON user_settings
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own settings" ON user_settings
    FOR INSERT WITH CHECK (auth.uid() = user_id);

-- Create RLS policies for user_roles
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;

-- Users can view their own roles
CREATE POLICY "Users can view own roles" ON user_roles
    FOR SELECT USING (auth.uid() = user_id);

-- Only admins can manage roles
CREATE POLICY "Admins can manage all roles" ON user_roles
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM user_roles 
            WHERE user_id = auth.uid() 
            AND role = 'admin'
            AND NOT is_banned
        )
    );

-- Insert default admin role for the first user (if any users exist)
DO $$
BEGIN
    -- Check if any users exist in auth.users
    IF EXISTS (SELECT 1 FROM auth.users LIMIT 1) THEN
        -- Insert admin role for the first user if they don't have one
        INSERT INTO user_roles (user_id, role)
        SELECT id, 'admin'
        FROM auth.users
        ORDER BY created_at
        LIMIT 1
        ON CONFLICT (user_id, role) DO NOTHING;
    END IF;
END $$;

-- Add comment for documentation
COMMENT ON TABLE user_settings IS 'Stores user preferences and settings for video processing';
COMMENT ON TABLE user_roles IS 'Manages user roles and permissions, including ban status';
COMMENT ON COLUMN user_roles.is_banned IS 'Whether the user is banned from the system';