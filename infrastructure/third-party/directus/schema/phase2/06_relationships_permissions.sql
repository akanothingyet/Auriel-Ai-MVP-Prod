-- Phase 2.2: Configure Directus relationships and permissions
-- This script establishes all relationships and permissions for Phase 2 collections

-- =====================================================
-- FOREIGN KEY RELATIONSHIPS (Many already defined inline)
-- =====================================================

-- Additional relationships not defined in table creation
-- These create the many-to-many and complex relationships

-- 1. Pattern to Video Project relationships (which videos use which patterns)
CREATE TABLE IF NOT EXISTS video_project_patterns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_project_id UUID NOT NULL REFERENCES video_projects(id) ON DELETE CASCADE,
    pattern_id UUID NOT NULL REFERENCES pattern_library(id) ON DELETE CASCADE,
    applied_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    effectiveness_score DECIMAL(3,2),
    UNIQUE(video_project_id, pattern_id)
);

CREATE INDEX idx_video_project_patterns_video ON video_project_patterns(video_project_id);
CREATE INDEX idx_video_project_patterns_pattern ON video_project_patterns(pattern_id);

-- 2. Model to Intelligence System mapping
CREATE TABLE IF NOT EXISTS intelligence_system_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    intelligence_system VARCHAR(100) NOT NULL,
    model_id UUID NOT NULL REFERENCES ml_models(id) ON DELETE CASCADE,
    is_primary BOOLEAN DEFAULT false,
    priority INTEGER DEFAULT 0,
    UNIQUE(intelligence_system, model_id)
);

CREATE INDEX idx_intelligence_system_models_system ON intelligence_system_models(intelligence_system);
CREATE INDEX idx_intelligence_system_models_model ON intelligence_system_models(model_id);

-- 3. User to Team relationships (for collaborative features)
CREATE TABLE IF NOT EXISTS user_teams (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_name VARCHAR(255) NOT NULL,
    team_code VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    created_by UUID NOT NULL REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_team_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL REFERENCES user_teams(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL DEFAULT 'member', -- 'owner', 'admin', 'member', 'viewer'
    joined_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(team_id, user_id)
);

CREATE INDEX idx_user_team_members_team ON user_team_members(team_id);
CREATE INDEX idx_user_team_members_user ON user_team_members(user_id);

-- =====================================================
-- ROW LEVEL SECURITY POLICIES
-- =====================================================

-- Enable RLS on all tables
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOR tbl IN 
        SELECT tablename FROM pg_tables 
        WHERE schemaname = 'public' 
        AND tablename IN (
            'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation',
            'pattern_library', 'pattern_detections', 'pattern_combinations', 'pattern_learning',
            'ml_models', 'model_versions', 'model_deployments', 'model_experiments',
            'model_inference_logs', 'model_feedback', 'user_analytics', 'content_performance',
            'user_preferences', 'feedback_surveys', 'resource_optimization',
            'platform_health_metrics', 'performance_benchmarks'
        )
    LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', tbl);
    END LOOP;
END $$;

-- Video Analysis Collections Policies
-- Users can only see their own video analysis data
CREATE POLICY video_segments_user_policy ON video_segments
    FOR ALL USING (
        video_project_id IN (
            SELECT id FROM video_projects WHERE user_id = current_user_id()
        )
    );

CREATE POLICY scene_analysis_user_policy ON scene_analysis
    FOR ALL USING (
        segment_id IN (
            SELECT s.id FROM video_segments s
            JOIN video_projects p ON s.video_project_id = p.id
            WHERE p.user_id = current_user_id()
        )
    );

CREATE POLICY audio_analysis_user_policy ON audio_analysis
    FOR ALL USING (
        video_project_id IN (
            SELECT id FROM video_projects WHERE user_id = current_user_id()
        )
    );

CREATE POLICY motion_analysis_user_policy ON motion_analysis
    FOR ALL USING (
        video_project_id IN (
            SELECT id FROM video_projects WHERE user_id = current_user_id()
        )
    );

CREATE POLICY content_moderation_user_policy ON content_moderation
    FOR ALL USING (
        video_project_id IN (
            SELECT id FROM video_projects WHERE user_id = current_user_id()
        )
    );

-- Pattern Collections Policies
-- Patterns are public read, but only admins can modify
CREATE POLICY pattern_library_read_policy ON pattern_library
    FOR SELECT USING (true);

CREATE POLICY pattern_library_write_policy ON pattern_library
    FOR INSERT, UPDATE, DELETE USING (
        current_user_role() IN ('admin', 'pattern_manager')
    );

CREATE POLICY pattern_detections_user_policy ON pattern_detections
    FOR ALL USING (
        video_project_id IN (
            SELECT id FROM video_projects WHERE user_id = current_user_id()
        )
    );

-- ML Model Policies
-- Models are public read for active models
CREATE POLICY ml_models_read_policy ON ml_models
    FOR SELECT USING (is_active = true OR current_user_role() IN ('admin', 'ml_engineer'));

CREATE POLICY ml_models_write_policy ON ml_models
    FOR INSERT, UPDATE, DELETE USING (
        current_user_role() IN ('admin', 'ml_engineer')
    );

-- User Analytics Policies
-- Users can only see their own analytics
CREATE POLICY user_analytics_policy ON user_analytics
    FOR ALL USING (user_id = current_user_id());

CREATE POLICY content_performance_policy ON content_performance
    FOR ALL USING (user_id = current_user_id());

CREATE POLICY user_preferences_policy ON user_preferences
    FOR ALL USING (user_id = current_user_id());

CREATE POLICY feedback_surveys_policy ON feedback_surveys
    FOR ALL USING (
        user_id = current_user_id() OR 
        current_user_role() IN ('admin', 'support')
    );

-- Platform Optimization Policies
-- Only admins and system roles can access
CREATE POLICY resource_optimization_policy ON resource_optimization
    FOR ALL USING (current_user_role() IN ('admin', 'system', 'devops'));

CREATE POLICY platform_health_policy ON platform_health_metrics
    FOR SELECT USING (
        current_user_role() IN ('admin', 'system', 'devops', 'viewer')
    );

CREATE POLICY platform_health_write_policy ON platform_health_metrics
    FOR INSERT, UPDATE, DELETE USING (
        current_user_role() IN ('admin', 'system')
    );

-- =====================================================
-- DIRECTUS PERMISSIONS CONFIGURATION
-- =====================================================

-- Create custom roles if they don't exist
INSERT INTO directus_roles (name, icon, description) VALUES
    ('viewer', 'visibility', 'Can view content but not modify'),
    ('creator', 'create', 'Can create and modify own content'),
    ('pattern_manager', 'pattern', 'Can manage viral patterns'),
    ('ml_engineer', 'psychology', 'Can manage ML models'),
    ('devops', 'settings_system_daydream', 'Can view system metrics'),
    ('support', 'support_agent', 'Can view user feedback and help users')
ON CONFLICT (name) DO NOTHING;

-- Grant collection access to roles
DO $$
DECLARE
    collection_name TEXT;
    role_name TEXT;
BEGIN
    -- Grant read access to all collections for viewers
    FOR collection_name IN 
        SELECT unnest(ARRAY[
            'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis',
            'pattern_library', 'ml_models', 'model_versions'
        ])
    LOOP
        INSERT INTO directus_permissions (role, collection, action, permissions, fields)
        SELECT 
            r.id,
            collection_name,
            'read',
            '{}',
            '*'
        FROM directus_roles r
        WHERE r.name = 'viewer'
        ON CONFLICT DO NOTHING;
    END LOOP;
    
    -- Grant full access to creators for their own content
    FOR collection_name IN 
        SELECT unnest(ARRAY[
            'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis',
            'content_moderation', 'pattern_detections', 'user_analytics',
            'content_performance', 'user_preferences'
        ])
    LOOP
        INSERT INTO directus_permissions (role, collection, action, permissions, fields)
        SELECT 
            r.id,
            collection_name,
            action,
            CASE 
                WHEN action IN ('create', 'update', 'delete') THEN 
                    '{"_and":[{"_or":[{"user_id":{"_eq":"$CURRENT_USER"}},{"video_project_id":{"user_id":{"_eq":"$CURRENT_USER"}}}]}]}'
                ELSE '{}'
            END,
            '*'
        FROM directus_roles r
        CROSS JOIN (VALUES ('create'), ('read'), ('update'), ('delete')) AS a(action)
        WHERE r.name = 'creator'
        ON CONFLICT DO NOTHING;
    END LOOP;
END $$;

-- =====================================================
-- FIELD-LEVEL PERMISSIONS
-- =====================================================

-- Function to set field-level permissions
CREATE OR REPLACE FUNCTION set_field_permissions(
    p_role_name TEXT,
    p_collection TEXT,
    p_action TEXT,
    p_allowed_fields TEXT[],
    p_conditions JSONB DEFAULT '{}'
) RETURNS VOID AS $$
DECLARE
    v_role_id UUID;
BEGIN
    SELECT id INTO v_role_id FROM directus_roles WHERE name = p_role_name;
    
    INSERT INTO directus_permissions (role, collection, action, permissions, fields)
    VALUES (
        v_role_id,
        p_collection,
        p_action,
        p_conditions,
        array_to_string(p_allowed_fields, ',')
    )
    ON CONFLICT (role, collection, action) 
    DO UPDATE SET 
        fields = array_to_string(p_allowed_fields, ','),
        permissions = p_conditions;
END;
$$ LANGUAGE plpgsql;

-- Example: Viewers can only see non-sensitive fields in user_analytics
SELECT set_field_permissions(
    'viewer',
    'user_analytics',
    'read',
    ARRAY['id', 'event_type', 'event_category', 'timestamp', 'country_code', 'device_type'],
    '{}'::jsonb
);

-- =====================================================
-- WORKFLOW HOOKS
-- =====================================================

-- Create hooks for data validation and enrichment
CREATE TABLE IF NOT EXISTS directus_hooks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    icon VARCHAR(30),
    color VARCHAR(30),
    description TEXT,
    status VARCHAR(20) DEFAULT 'active',
    trigger_type VARCHAR(50) NOT NULL, -- 'filter', 'action', 'init', 'schedule'
    trigger_operation VARCHAR(50), -- 'create', 'update', 'delete'
    trigger_collection VARCHAR(255),
    custom_code TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Example hook: Auto-generate pattern embeddings
INSERT INTO directus_hooks (name, trigger_type, trigger_operation, trigger_collection, custom_code)
VALUES (
    'Generate Pattern Embeddings',
    'action',
    'create',
    'pattern_library',
    '
    // Generate embedding for new pattern
    const patternData = input.payload;
    const embedding = await generateEmbedding(patternData.description + " " + patternData.pattern_rules);
    
    await database("pattern_library")
        .where("id", input.key)
        .update({ feature_vector: embedding });
    '
);

-- =====================================================
-- VALIDATION RULES
-- =====================================================

-- Add check constraints for data quality
ALTER TABLE video_segments 
    ADD CONSTRAINT valid_engagement_score 
    CHECK (engagement_score IS NULL OR (engagement_score >= 0 AND engagement_score <= 1));

ALTER TABLE pattern_library
    ADD CONSTRAINT valid_confidence_threshold
    CHECK (confidence_threshold >= 0.5 AND confidence_threshold <= 1);

ALTER TABLE ml_models
    ADD CONSTRAINT valid_model_status
    CHECK (status IN ('development', 'testing', 'staging', 'production', 'deprecated'));

-- =====================================================
-- AUDIT FUNCTIONS
-- =====================================================

-- Function to track collection access
CREATE OR REPLACE FUNCTION log_collection_access()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO directus_activity (
        action,
        user,
        timestamp,
        ip,
        user_agent,
        collection,
        item,
        comment
    ) VALUES (
        TG_OP,
        current_user_id(),
        CURRENT_TIMESTAMP,
        inet_client_addr(),
        current_setting('application_name', true),
        TG_TABLE_NAME,
        CASE 
            WHEN TG_OP = 'DELETE' THEN OLD.id::text
            ELSE NEW.id::text
        END,
        json_build_object(
            'operation', TG_OP,
            'table', TG_TABLE_NAME,
            'user', current_user
        )::text
    );
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Apply audit logging to sensitive collections
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOR tbl IN 
        SELECT unnest(ARRAY[
            'ml_models', 'model_deployments', 'user_preferences',
            'pattern_library', 'resource_optimization'
        ])
    LOOP
        EXECUTE format('
            CREATE TRIGGER audit_%I_access
            AFTER INSERT OR UPDATE OR DELETE ON %I
            FOR EACH ROW EXECUTE FUNCTION log_collection_access()
        ', tbl, tbl);
    END LOOP;
END $$;

-- =====================================================
-- HELPER FUNCTIONS
-- =====================================================

-- Function to get current user ID (mock implementation)
CREATE OR REPLACE FUNCTION current_user_id()
RETURNS UUID AS $$
BEGIN
    -- In production, this would get the actual Directus user ID from context
    RETURN COALESCE(
        current_setting('directus.current_user', true)::uuid,
        '00000000-0000-0000-0000-000000000000'::uuid
    );
END;
$$ LANGUAGE plpgsql;

-- Function to get current user role
CREATE OR REPLACE FUNCTION current_user_role()
RETURNS TEXT AS $$
BEGIN
    -- In production, this would get the actual role from Directus context
    RETURN COALESCE(
        current_setting('directus.current_role', true),
        'public'
    );
END;
$$ LANGUAGE plpgsql;

-- Grant execute permissions on functions
GRANT EXECUTE ON FUNCTION current_user_id() TO PUBLIC;
GRANT EXECUTE ON FUNCTION current_user_role() TO PUBLIC;

COMMENT ON FUNCTION current_user_id() IS 'Returns the current Directus user ID';
COMMENT ON FUNCTION current_user_role() IS 'Returns the current Directus user role';