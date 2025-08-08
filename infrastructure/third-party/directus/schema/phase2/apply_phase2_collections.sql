-- Apply all Phase 2.1 Collections
-- This script creates all 22 new collections for Phase 2

-- Ensure we have the update_updated_at_column function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Include all collection creation scripts
\i 01_video_analysis_collections.sql
\i 02_pattern_recognition_collections.sql
\i 03_ml_model_management_collections.sql
\i 04_user_feedback_analytics_collections.sql
\i 05_platform_optimization_collections.sql

-- Verify all tables were created
DO $$
DECLARE
    expected_tables TEXT[] := ARRAY[
        -- Video Analysis (5)
        'video_segments',
        'scene_analysis',
        'audio_analysis',
        'motion_analysis',
        'content_moderation',
        -- Pattern Recognition (4 + 1 relationship table)
        'pattern_library',
        'pattern_detections',
        'pattern_combinations',
        'pattern_learning',
        'pattern_relationships',
        -- ML Model Management (6 + 1 summary table)
        'ml_models',
        'model_versions',
        'model_deployments',
        'model_experiments',
        'model_inference_logs',
        'model_feedback',
        'model_performance_summary',
        -- User Feedback & Analytics (4)
        'user_analytics',
        'content_performance',
        'user_preferences',
        'feedback_surveys',
        -- Platform Optimization (3 + 2 tracking tables)
        'resource_optimization',
        'platform_health_metrics',
        'performance_benchmarks',
        'optimization_history',
        'platform_sla_tracking'
    ];
    missing_tables TEXT[];
    table_name TEXT;
BEGIN
    -- Check for missing tables
    FOR table_name IN SELECT unnest(expected_tables)
    LOOP
        IF NOT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name = table_name
        ) THEN
            missing_tables := array_append(missing_tables, table_name);
        END IF;
    END LOOP;
    
    -- Report results
    IF array_length(missing_tables, 1) > 0 THEN
        RAISE WARNING 'Missing tables: %', missing_tables;
    ELSE
        RAISE NOTICE 'All % tables created successfully!', array_length(expected_tables, 1);
    END IF;
END $$;

-- Create summary view of all collections
CREATE OR REPLACE VIEW phase2_collections_summary AS
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as total_size,
    (SELECT COUNT(*) FROM information_schema.columns 
     WHERE table_schema = t.schemaname AND table_name = t.tablename) as column_count,
    (SELECT COUNT(*) FROM pg_indexes 
     WHERE schemaname = t.schemaname AND tablename = t.tablename) as index_count
FROM pg_tables t
WHERE schemaname = 'public'
AND tablename IN (
    'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation',
    'pattern_library', 'pattern_detections', 'pattern_combinations', 'pattern_learning', 'pattern_relationships',
    'ml_models', 'model_versions', 'model_deployments', 'model_experiments', 'model_inference_logs', 
    'model_feedback', 'model_performance_summary',
    'user_analytics', 'content_performance', 'user_preferences', 'feedback_surveys',
    'resource_optimization', 'platform_health_metrics', 'performance_benchmarks', 
    'optimization_history', 'platform_sla_tracking'
)
ORDER BY tablename;

-- Grant appropriate permissions (adjust based on your user roles)
DO $$
DECLARE
    table_name TEXT;
BEGIN
    FOR table_name IN 
        SELECT tablename FROM pg_tables 
        WHERE schemaname = 'public' 
        AND tablename LIKE ANY(ARRAY[
            'video_%', 'scene_%', 'audio_%', 'motion_%', 'content_%',
            'pattern_%', 'ml_%', 'model_%', 'user_%', 'feedback_%',
            'resource_%', 'platform_%', 'performance_%', 'optimization_%'
        ])
    LOOP
        EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON %I TO directus', table_name);
    END LOOP;
END $$;

-- Create notification for completion
SELECT 'Phase 2.1 Collections Created Successfully' as status,
       COUNT(*) as total_tables,
       SUM(pg_total_relation_size(schemaname||'.'||tablename)) as total_size_bytes
FROM pg_tables
WHERE schemaname = 'public'
AND tablename IN (
    SELECT unnest(ARRAY[
        'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation',
        'pattern_library', 'pattern_detections', 'pattern_combinations', 'pattern_learning', 'pattern_relationships',
        'ml_models', 'model_versions', 'model_deployments', 'model_experiments', 'model_inference_logs', 
        'model_feedback', 'model_performance_summary',
        'user_analytics', 'content_performance', 'user_preferences', 'feedback_surveys',
        'resource_optimization', 'platform_health_metrics', 'performance_benchmarks', 
        'optimization_history', 'platform_sla_tracking'
    ])
);