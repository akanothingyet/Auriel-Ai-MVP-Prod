-- Row Level Security (RLS) Implementation for Auriel AI
-- Modified to work with existing tables

-- Create auth schema if it doesn't exist
CREATE SCHEMA IF NOT EXISTS auth;

-- Create security-related functions
CREATE OR REPLACE FUNCTION auth.user_id() RETURNS UUID AS $$
BEGIN
    RETURN NULLIF(current_setting('app.current_user_id', true), '')::UUID;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE OR REPLACE FUNCTION auth.user_role() RETURNS TEXT AS $$
BEGIN
    RETURN COALESCE(current_setting('app.current_user_role', true), 'anonymous');
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE OR REPLACE FUNCTION auth.is_admin() RETURNS BOOLEAN AS $$
BEGIN
    RETURN auth.user_role() = 'auriel_admin';
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE OR REPLACE FUNCTION auth.is_analyst() RETURNS BOOLEAN AS $$
BEGIN
    RETURN auth.user_role() IN ('auriel_admin', 'auriel_analyst');
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Enable RLS on existing tables
DO $$
DECLARE
    tbl RECORD;
BEGIN
    FOR tbl IN 
        SELECT tablename 
        FROM pg_tables 
        WHERE schemaname = 'public' 
        AND tablename IN ('users', 'videos', 'clips', 'analysis_results', 
                         'learned_patterns', 'training_videos', 'processing_queue',
                         'user_settings', 'clip_performance', 'ml_models',
                         'model_versions', 'pattern_library', 'user_analytics',
                         'content_performance', 'feedback_surveys')
    LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', tbl.tablename);
        RAISE NOTICE 'Enabled RLS on table: %', tbl.tablename;
    END LOOP;
END
$$;

-- 1. USERS TABLE POLICIES
-- Users can only view their own profile (except admins)
CREATE POLICY users_select_policy ON users
    FOR SELECT
    USING (
        id = auth.user_id() 
        OR auth.is_admin()
        OR (metadata->>'is_public' = 'true' AND auth.user_id() IS NOT NULL)
    );

-- Users can only update their own profile
CREATE POLICY users_update_policy ON users
    FOR UPDATE
    USING (id = auth.user_id())
    WITH CHECK (id = auth.user_id());

-- Only admins can insert new users
CREATE POLICY users_insert_policy ON users
    FOR INSERT
    WITH CHECK (auth.is_admin());

-- Only admins can delete users
CREATE POLICY users_delete_policy ON users
    FOR DELETE
    USING (auth.is_admin());

-- 2. VIDEOS TABLE POLICIES
-- Users can view their own videos and public videos
CREATE POLICY videos_select_policy ON videos
    FOR SELECT
    USING (
        user_id = auth.user_id()
        OR auth.is_admin()
        OR auth.is_analyst()
        OR (metadata->>'is_public' = 'true')
    );

-- Users can only insert their own videos
CREATE POLICY videos_insert_policy ON videos
    FOR INSERT
    WITH CHECK (user_id = auth.user_id());

-- Users can only update their own videos
CREATE POLICY videos_update_policy ON videos
    FOR UPDATE
    USING (user_id = auth.user_id() OR auth.is_admin())
    WITH CHECK (user_id = auth.user_id() OR auth.is_admin());

-- Users can only delete their own videos
CREATE POLICY videos_delete_policy ON videos
    FOR DELETE
    USING (user_id = auth.user_id() OR auth.is_admin());

-- 3. CLIPS TABLE POLICIES
-- Similar policies for clips
CREATE POLICY clips_select_policy ON clips
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM videos v 
            WHERE v.id = clips.video_id 
            AND (v.user_id = auth.user_id() OR auth.is_admin() OR auth.is_analyst())
        )
    );

CREATE POLICY clips_insert_policy ON clips
    FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM videos v 
            WHERE v.id = clips.video_id 
            AND v.user_id = auth.user_id()
        )
    );

CREATE POLICY clips_update_policy ON clips
    FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM videos v 
            WHERE v.id = clips.video_id 
            AND (v.user_id = auth.user_id() OR auth.is_admin())
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM videos v 
            WHERE v.id = clips.video_id 
            AND (v.user_id = auth.user_id() OR auth.is_admin())
        )
    );

-- 4. ANALYSIS RESULTS POLICIES
-- Users can view analysis results for their videos
CREATE POLICY analysis_results_select_policy ON analysis_results
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM videos v 
            WHERE v.id = analysis_results.video_id 
            AND (v.user_id = auth.user_id() OR auth.is_admin() OR auth.is_analyst())
        )
    );

-- Only system can insert analysis results
CREATE POLICY analysis_results_insert_policy ON analysis_results
    FOR INSERT
    WITH CHECK (auth.is_admin());

-- 5. ML MODELS POLICIES (if table exists)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'ml_models') THEN
        -- Admin and analyst can view all models
        EXECUTE 'CREATE POLICY ml_models_select_policy ON ml_models
            FOR SELECT
            USING (auth.is_analyst())';
        
        -- Only admin can manage models
        EXECUTE 'CREATE POLICY ml_models_insert_policy ON ml_models
            FOR INSERT
            WITH CHECK (auth.is_admin())';
        
        EXECUTE 'CREATE POLICY ml_models_update_policy ON ml_models
            FOR UPDATE
            USING (auth.is_admin())
            WITH CHECK (auth.is_admin())';
        
        EXECUTE 'CREATE POLICY ml_models_delete_policy ON ml_models
            FOR DELETE
            USING (auth.is_admin())';
    END IF;
END
$$;

-- 6. PATTERN LIBRARY POLICIES (if table exists)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'pattern_library') THEN
        -- Everyone can view public patterns, users can view their own
        EXECUTE 'CREATE POLICY pattern_library_select_policy ON pattern_library
            FOR SELECT
            USING (
                is_public = true 
                OR created_by = auth.user_id() 
                OR auth.is_analyst()
            )';
        
        -- Users can create patterns
        EXECUTE 'CREATE POLICY pattern_library_insert_policy ON pattern_library
            FOR INSERT
            WITH CHECK (created_by = auth.user_id())';
        
        -- Users can update their own patterns
        EXECUTE 'CREATE POLICY pattern_library_update_policy ON pattern_library
            FOR UPDATE
            USING (created_by = auth.user_id() OR auth.is_admin())
            WITH CHECK (created_by = auth.user_id() OR auth.is_admin())';
    END IF;
END
$$;

-- Grant necessary permissions to roles
GRANT USAGE ON SCHEMA auth TO authenticated;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA auth TO authenticated;

-- Create default roles if they don't exist
INSERT INTO directus_roles (id, name, description, admin_access, app_access)
VALUES 
    (gen_random_uuid(), 'auriel_admin', 'Auriel AI Administrator', true, true),
    (gen_random_uuid(), 'auriel_analyst', 'Auriel AI Analyst', false, true),
    (gen_random_uuid(), 'auriel_creator', 'Content Creator', false, true)
ON CONFLICT (name) DO NOTHING;

\echo 'Row Level Security policies applied successfully!'