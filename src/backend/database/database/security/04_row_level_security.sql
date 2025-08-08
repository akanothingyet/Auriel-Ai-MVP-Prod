-- Row Level Security (RLS) Implementation for Auriel AI
-- Comprehensive security policies for all tables

-- Enable RLS on all tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE video_clips ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE pattern_library ENABLE ROW LEVEL SECURITY;
ALTER TABLE pattern_instances ENABLE ROW LEVEL SECURITY;
ALTER TABLE clip_performance ENABLE ROW LEVEL SECURITY;
ALTER TABLE ml_models ENABLE ROW LEVEL SECURITY;
ALTER TABLE model_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE training_datasets ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE ab_test_variants ENABLE ROW LEVEL SECURITY;
ALTER TABLE ab_test_results ENABLE ROW LEVEL SECURITY;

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

-- 1. USERS TABLE POLICIES

-- Users can only view their own profile (except admins)
CREATE POLICY users_select_policy ON users
    FOR SELECT
    USING (
        id = auth.user_id() 
        OR auth.is_admin()
        OR (is_public = true AND auth.user_id() IS NOT NULL)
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
        OR (is_public = true AND deleted_at IS NULL)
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

-- Users can only soft-delete their own videos
CREATE POLICY videos_delete_policy ON videos
    FOR DELETE
    USING (user_id = auth.user_id() OR auth.is_admin());

-- 3. VIDEO CLIPS TABLE POLICIES

-- Inherit access from parent video
CREATE POLICY clips_select_policy ON video_clips
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM videos v
            WHERE v.id = video_clips.video_id
            AND (
                v.user_id = auth.user_id()
                OR auth.is_admin()
                OR auth.is_analyst()
                OR (v.is_public = true AND v.deleted_at IS NULL)
            )
        )
    );

-- Only video owner can create clips
CREATE POLICY clips_insert_policy ON video_clips
    FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM videos v
            WHERE v.id = video_clips.video_id
            AND v.user_id = auth.user_id()
        )
    );

-- Only video owner can update clips
CREATE POLICY clips_update_policy ON video_clips
    FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM videos v
            WHERE v.id = video_clips.video_id
            AND (v.user_id = auth.user_id() OR auth.is_admin())
        )
    );

-- 4. JOBS TABLE POLICIES

-- Users can only see their own jobs
CREATE POLICY jobs_select_policy ON jobs
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM videos v
            WHERE v.id = jobs.video_id
            AND (v.user_id = auth.user_id() OR auth.is_admin() OR auth.is_analyst())
        )
    );

-- System creates jobs (through service account)
CREATE POLICY jobs_insert_policy ON jobs
    FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM videos v
            WHERE v.id = jobs.video_id
            AND v.user_id = auth.user_id()
        )
    );

-- 5. PATTERN LIBRARY POLICIES

-- Everyone can view active public patterns
CREATE POLICY patterns_select_public ON pattern_library
    FOR SELECT
    USING (
        is_active = true 
        AND is_public = true
        AND auth.user_id() IS NOT NULL
    );

-- Users can view their private patterns
CREATE POLICY patterns_select_private ON pattern_library
    FOR SELECT
    USING (
        created_by = auth.user_id()
        OR auth.is_admin()
        OR auth.is_analyst()
    );

-- Users can create patterns
CREATE POLICY patterns_insert_policy ON pattern_library
    FOR INSERT
    WITH CHECK (
        created_by = auth.user_id()
        OR auth.is_admin()
    );

-- Users can update their own patterns
CREATE POLICY patterns_update_policy ON pattern_library
    FOR UPDATE
    USING (created_by = auth.user_id() OR auth.is_admin())
    WITH CHECK (created_by = auth.user_id() OR auth.is_admin());

-- 6. PATTERN INSTANCES POLICIES

-- Access based on video access
CREATE POLICY pattern_instances_select ON pattern_instances
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM videos v
            WHERE v.id = pattern_instances.video_id
            AND (
                v.user_id = auth.user_id()
                OR auth.is_admin()
                OR auth.is_analyst()
                OR (v.is_public = true AND v.deleted_at IS NULL)
            )
        )
    );

-- 7. PERFORMANCE METRICS POLICIES

-- Users can see performance of their own content
CREATE POLICY performance_select_policy ON clip_performance
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM video_clips vc
            JOIN videos v ON v.id = vc.video_id
            WHERE vc.id = clip_performance.clip_id
            AND (
                v.user_id = auth.user_id()
                OR auth.is_admin()
                OR auth.is_analyst()
                OR (v.is_public = true AND v.deleted_at IS NULL)
            )
        )
    );

-- 8. ML MODEL POLICIES

-- Public models visible to all authenticated users
CREATE POLICY ml_models_select_public ON ml_models
    FOR SELECT
    USING (
        is_public = true
        AND auth.user_id() IS NOT NULL
    );

-- Private models visible to owners and admins
CREATE POLICY ml_models_select_private ON ml_models
    FOR SELECT
    USING (
        created_by = auth.user_id()
        OR auth.is_admin()
        OR auth.is_analyst()
    );

-- Only admins and model owners can modify
CREATE POLICY ml_models_modify ON ml_models
    FOR ALL
    USING (
        created_by = auth.user_id()
        OR auth.is_admin()
    );

-- 9. USER SETTINGS POLICIES

-- Users can only access their own settings
CREATE POLICY settings_all_policy ON user_settings
    FOR ALL
    USING (user_id = auth.user_id())
    WITH CHECK (user_id = auth.user_id());

-- 10. SENSITIVE DATA POLICIES

-- Create view for public user data
CREATE OR REPLACE VIEW public_users AS
SELECT 
    id,
    username,
    first_name,
    last_name,
    avatar_url,
    bio,
    created_at
FROM users
WHERE is_public = true AND is_active = true;

-- Grant access to view
GRANT SELECT ON public_users TO auriel_user;

-- 11. AUDIT AND COMPLIANCE

-- Audit table for sensitive operations
CREATE TABLE IF NOT EXISTS security_audit_log (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID,
    action VARCHAR(50) NOT NULL,
    table_name VARCHAR(50) NOT NULL,
    record_id UUID,
    old_data JSONB,
    new_data JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Only admins can view audit logs
ALTER TABLE security_audit_log ENABLE ROW LEVEL SECURITY;

CREATE POLICY audit_admin_only ON security_audit_log
    FOR SELECT
    USING (auth.is_admin());

-- Function to log security events
CREATE OR REPLACE FUNCTION log_security_event()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') AND TG_TABLE_NAME IN ('users', 'ml_models', 'pattern_library') THEN
        INSERT INTO security_audit_log (
            user_id,
            action,
            table_name,
            record_id,
            old_data,
            new_data,
            ip_address,
            user_agent
        ) VALUES (
            auth.user_id(),
            TG_OP,
            TG_TABLE_NAME,
            CASE 
                WHEN TG_OP = 'DELETE' THEN OLD.id
                ELSE NEW.id
            END,
            CASE 
                WHEN TG_OP IN ('UPDATE', 'DELETE') THEN row_to_json(OLD)
                ELSE NULL
            END,
            CASE 
                WHEN TG_OP IN ('INSERT', 'UPDATE') THEN row_to_json(NEW)
                ELSE NULL
            END,
            inet_client_addr(),
            current_setting('app.user_agent', true)
        );
    END IF;
    
    RETURN CASE
        WHEN TG_OP = 'DELETE' THEN OLD
        ELSE NEW
    END;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create triggers for audit logging
CREATE TRIGGER users_audit_trigger
    AFTER INSERT OR UPDATE OR DELETE ON users
    FOR EACH ROW EXECUTE FUNCTION log_security_event();

CREATE TRIGGER ml_models_audit_trigger
    AFTER INSERT OR UPDATE OR DELETE ON ml_models
    FOR EACH ROW EXECUTE FUNCTION log_security_event();

-- 12. HELPER FUNCTIONS FOR RLS

-- Check if user has access to video
CREATE OR REPLACE FUNCTION has_video_access(video_id UUID) RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1 FROM videos v
        WHERE v.id = video_id
        AND (
            v.user_id = auth.user_id()
            OR auth.is_admin()
            OR auth.is_analyst()
            OR (v.is_public = true AND v.deleted_at IS NULL)
        )
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Check if user owns video
CREATE OR REPLACE FUNCTION owns_video(video_id UUID) RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1 FROM videos v
        WHERE v.id = video_id
        AND v.user_id = auth.user_id()
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 13. GRANT PERMISSIONS

-- Grant necessary permissions to roles
GRANT USAGE ON SCHEMA public TO auriel_user, auriel_analyst, auriel_readonly;

-- User role permissions
GRANT SELECT, INSERT, UPDATE ON videos TO auriel_user;
GRANT SELECT, INSERT, UPDATE ON video_clips TO auriel_user;
GRANT SELECT ON pattern_library TO auriel_user;
GRANT SELECT ON pattern_instances TO auriel_user;
GRANT SELECT ON clip_performance TO auriel_user;
GRANT SELECT, INSERT, UPDATE ON user_settings TO auriel_user;
GRANT SELECT, INSERT ON user_feedback TO auriel_user;

-- Analyst role permissions (read-only on user data)
GRANT SELECT ON ALL TABLES IN SCHEMA public TO auriel_analyst;

-- Read-only role
GRANT SELECT ON ALL TABLES IN SCHEMA public TO auriel_readonly;

-- Admin has all permissions (granted separately)

-- 14. TEST RLS POLICIES

-- Function to test RLS as different users
CREATE OR REPLACE FUNCTION test_rls_policies(test_user_id UUID, test_role TEXT)
RETURNS TABLE (
    test_name TEXT,
    can_access BOOLEAN,
    details TEXT
) AS $$
BEGIN
    -- Set session variables
    PERFORM set_config('app.current_user_id', test_user_id::TEXT, true);
    PERFORM set_config('app.current_user_role', test_role, true);
    
    -- Test various operations
    RETURN QUERY
    SELECT 
        'Can view own videos'::TEXT,
        EXISTS(SELECT 1 FROM videos WHERE user_id = test_user_id),
        'User should see their own videos'::TEXT
    
    UNION ALL
    
    SELECT 
        'Cannot view other private videos'::TEXT,
        NOT EXISTS(SELECT 1 FROM videos WHERE user_id != test_user_id AND is_public = false),
        'User should not see private videos of others'::TEXT
    
    UNION ALL
    
    SELECT 
        'Can view public videos'::TEXT,
        EXISTS(SELECT 1 FROM videos WHERE is_public = true),
        'User should see public videos'::TEXT;
    
    -- Reset session
    PERFORM set_config('app.current_user_id', '', true);
    PERFORM set_config('app.current_user_role', '', true);
END;
$$ LANGUAGE plpgsql;