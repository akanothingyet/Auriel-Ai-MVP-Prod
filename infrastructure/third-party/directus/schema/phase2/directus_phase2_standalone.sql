-- Directus Phase 2 Standalone Collections
-- Creates all Phase 2 collections without dependencies on main schema

-- Ensure we have the update_updated_at_column function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create sequences for IDs
CREATE SEQUENCE IF NOT EXISTS video_id_seq;
CREATE SEQUENCE IF NOT EXISTS user_id_seq;
CREATE SEQUENCE IF NOT EXISTS job_id_seq;

-- Core dependency tables for Directus Phase 2
CREATE TABLE IF NOT EXISTS videos (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255),
    description TEXT,
    file_path VARCHAR(500),
    duration INTEGER,
    file_size BIGINT,
    status VARCHAR(50) DEFAULT 'uploaded',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE,
    name VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS jobs (
    id SERIAL PRIMARY KEY,
    video_id INTEGER,
    job_type VARCHAR(100),
    status VARCHAR(50) DEFAULT 'pending',
    priority INTEGER DEFAULT 5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Video Analysis Collections (5 collections)
CREATE TABLE video_segments (
    id SERIAL PRIMARY KEY,
    video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    start_time DECIMAL(10,3) NOT NULL,
    end_time DECIMAL(10,3) NOT NULL,
    segment_type VARCHAR(50),
    engagement_score DECIMAL(5,3),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER update_video_segments_updated_at BEFORE UPDATE ON video_segments
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TABLE scene_analysis (
    id SERIAL PRIMARY KEY,
    video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    timestamp DECIMAL(10,3) NOT NULL,
    scene_type VARCHAR(100),
    objects_detected JSONB,
    confidence_score DECIMAL(5,3),
    visual_complexity DECIMAL(5,3),
    color_palette JSONB,
    lighting_conditions VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER update_scene_analysis_updated_at BEFORE UPDATE ON scene_analysis
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TABLE audio_analysis (
    id SERIAL PRIMARY KEY,
    video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    timestamp DECIMAL(10,3) NOT NULL,
    audio_type VARCHAR(50),
    volume_level DECIMAL(5,3),
    frequency_analysis JSONB,
    speech_detected BOOLEAN DEFAULT FALSE,
    music_detected BOOLEAN DEFAULT FALSE,
    emotion_tone VARCHAR(50),
    background_noise_level DECIMAL(5,3),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER update_audio_analysis_updated_at BEFORE UPDATE ON audio_analysis
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TABLE motion_analysis (
    id SERIAL PRIMARY KEY,
    video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    timestamp DECIMAL(10,3) NOT NULL,
    motion_type VARCHAR(50),
    motion_intensity DECIMAL(5,3),
    camera_movement VARCHAR(50),
    object_tracking JSONB,
    scene_transitions JSONB,
    stabilization_score DECIMAL(5,3),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER update_motion_analysis_updated_at BEFORE UPDATE ON motion_analysis
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TABLE content_moderation (
    id SERIAL PRIMARY KEY,
    video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    moderation_type VARCHAR(50),
    flagged_content JSONB,
    severity_level INTEGER CHECK (severity_level BETWEEN 1 AND 10),
    auto_flagged BOOLEAN DEFAULT FALSE,
    review_status VARCHAR(50) DEFAULT 'pending',
    reviewer_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER update_content_moderation_updated_at BEFORE UPDATE ON content_moderation
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Pattern Recognition Collections (4 + 1 relationship table)
CREATE TABLE pattern_library (
    id SERIAL PRIMARY KEY,
    pattern_name VARCHAR(255) NOT NULL,
    pattern_type VARCHAR(100),
    description TEXT,
    viral_score DECIMAL(5,3),
    usage_count INTEGER DEFAULT 0,
    success_rate DECIMAL(5,3),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE pattern_detections (
    id SERIAL PRIMARY KEY,
    video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    pattern_id INTEGER REFERENCES pattern_library(id) ON DELETE CASCADE,
    timestamp DECIMAL(10,3),
    confidence_score DECIMAL(5,3),
    context_data JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE pattern_combinations (
    id SERIAL PRIMARY KEY,
    combination_name VARCHAR(255),
    pattern_ids INTEGER[],
    synergy_score DECIMAL(5,3),
    effectiveness_rating DECIMAL(5,3),
    use_cases JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE pattern_learning (
    id SERIAL PRIMARY KEY,
    pattern_id INTEGER REFERENCES pattern_library(id) ON DELETE CASCADE,
    learning_session_id UUID,
    improvement_metrics JSONB,
    adaptation_data JSONB,
    performance_delta DECIMAL(5,3),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE pattern_relationships (
    id SERIAL PRIMARY KEY,
    parent_pattern_id INTEGER REFERENCES pattern_library(id) ON DELETE CASCADE,
    child_pattern_id INTEGER REFERENCES pattern_library(id) ON DELETE CASCADE,
    relationship_type VARCHAR(50),
    strength DECIMAL(5,3),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ML Model Management Collections (6 + 1 summary table)
CREATE TABLE ml_models (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    model_type VARCHAR(100),
    description TEXT,
    framework VARCHAR(50),
    version VARCHAR(50),
    status VARCHAR(50) DEFAULT 'development',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE model_versions (
    id SERIAL PRIMARY KEY,
    model_id INTEGER REFERENCES ml_models(id) ON DELETE CASCADE,
    version_number VARCHAR(50),
    model_path VARCHAR(500),
    performance_metrics JSONB,
    training_data_hash VARCHAR(64),
    hyperparameters JSONB,
    status VARCHAR(50) DEFAULT 'training',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE model_deployments (
    id SERIAL PRIMARY KEY,
    model_version_id INTEGER REFERENCES model_versions(id) ON DELETE CASCADE,
    deployment_environment VARCHAR(50),
    deployment_config JSONB,
    resource_allocation JSONB,
    status VARCHAR(50) DEFAULT 'deploying',
    endpoint_url VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE model_experiments (
    id SERIAL PRIMARY KEY,
    model_id INTEGER REFERENCES ml_models(id) ON DELETE CASCADE,
    experiment_name VARCHAR(255),
    parameters JSONB,
    results JSONB,
    metrics JSONB,
    duration INTEGER,
    status VARCHAR(50) DEFAULT 'running',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE model_inference_logs (
    id SERIAL PRIMARY KEY,
    model_version_id INTEGER REFERENCES model_versions(id) ON DELETE CASCADE,
    input_data_hash VARCHAR(64),
    output_data JSONB,
    inference_time_ms INTEGER,
    confidence_score DECIMAL(5,3),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE model_feedback (
    id SERIAL PRIMARY KEY,
    model_version_id INTEGER REFERENCES model_versions(id) ON DELETE CASCADE,
    feedback_type VARCHAR(50),
    feedback_data JSONB,
    rating INTEGER CHECK (rating BETWEEN 1 AND 5),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE model_performance_summary (
    id SERIAL PRIMARY KEY,
    model_version_id INTEGER REFERENCES model_versions(id) ON DELETE CASCADE,
    metric_name VARCHAR(100),
    metric_value DECIMAL(10,6),
    measurement_date DATE,
    context JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- User Feedback & Analytics Collections (4 collections)
CREATE TABLE user_analytics (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    session_id UUID,
    action_type VARCHAR(100),
    target_object_type VARCHAR(50),
    target_object_id INTEGER,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE content_performance (
    id SERIAL PRIMARY KEY,
    video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    platform VARCHAR(50),
    views INTEGER DEFAULT 0,
    likes INTEGER DEFAULT 0,
    shares INTEGER DEFAULT 0,
    comments INTEGER DEFAULT 0,
    engagement_rate DECIMAL(5,3),
    viral_coefficient DECIMAL(8,4),
    performance_tier VARCHAR(20),
    measured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE user_preferences (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    preference_category VARCHAR(100),
    preference_data JSONB,
    confidence_level DECIMAL(5,3),
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE feedback_surveys (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    survey_type VARCHAR(100),
    responses JSONB,
    completion_status VARCHAR(50) DEFAULT 'in_progress',
    satisfaction_score INTEGER CHECK (satisfaction_score BETWEEN 1 AND 10),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Platform Optimization Collections (3 + 2 tracking tables)
CREATE TABLE resource_optimization (
    id SERIAL PRIMARY KEY,
    resource_type VARCHAR(100),
    optimization_strategy JSONB,
    baseline_metrics JSONB,
    optimized_metrics JSONB,
    improvement_percentage DECIMAL(5,2),
    implementation_status VARCHAR(50) DEFAULT 'planned',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE platform_health_metrics (
    id SERIAL PRIMARY KEY,
    metric_category VARCHAR(100),
    metric_name VARCHAR(100),
    metric_value DECIMAL(15,6),
    unit VARCHAR(20),
    threshold_warning DECIMAL(15,6),
    threshold_critical DECIMAL(15,6),
    status VARCHAR(20) DEFAULT 'normal',
    measured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE performance_benchmarks (
    id SERIAL PRIMARY KEY,
    benchmark_name VARCHAR(255),
    component VARCHAR(100),
    test_configuration JSONB,
    results JSONB,
    baseline_comparison DECIMAL(5,2),
    performance_tier VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE optimization_history (
    id SERIAL PRIMARY KEY,
    resource_optimization_id INTEGER REFERENCES resource_optimization(id) ON DELETE CASCADE,
    change_description TEXT,
    performance_impact JSONB,
    rollback_plan JSONB,
    status VARCHAR(50),
    implemented_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE platform_sla_tracking (
    id SERIAL PRIMARY KEY,
    sla_metric VARCHAR(100),
    target_value DECIMAL(10,4),
    actual_value DECIMAL(10,4),
    compliance_status VARCHAR(20),
    time_period_start TIMESTAMP,
    time_period_end TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX idx_video_segments_video_id ON video_segments(video_id);
CREATE INDEX idx_scene_analysis_video_id ON scene_analysis(video_id);
CREATE INDEX idx_audio_analysis_video_id ON audio_analysis(video_id);
CREATE INDEX idx_motion_analysis_video_id ON motion_analysis(video_id);
CREATE INDEX idx_content_moderation_video_id ON content_moderation(video_id);
CREATE INDEX idx_pattern_detections_video_id ON pattern_detections(video_id);
CREATE INDEX idx_pattern_detections_pattern_id ON pattern_detections(pattern_id);
CREATE INDEX idx_user_analytics_user_id ON user_analytics(user_id);
CREATE INDEX idx_content_performance_video_id ON content_performance(video_id);
CREATE INDEX idx_user_preferences_user_id ON user_preferences(user_id);
CREATE INDEX idx_platform_health_metrics_measured_at ON platform_health_metrics(measured_at);

-- Grant permissions to directus user
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO directus;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO directus;

-- Create summary view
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

-- Verification query
SELECT 'Phase 2 Directus Collections Deployed Successfully' as status,
       COUNT(*) as total_collections,
       pg_size_pretty(SUM(pg_total_relation_size(schemaname||'.'||tablename))) as total_size
FROM pg_tables
WHERE schemaname = 'public'
AND tablename IN (
    'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation',
    'pattern_library', 'pattern_detections', 'pattern_combinations', 'pattern_learning', 'pattern_relationships',
    'ml_models', 'model_versions', 'model_deployments', 'model_experiments', 'model_inference_logs', 
    'model_feedback', 'model_performance_summary',
    'user_analytics', 'content_performance', 'user_preferences', 'feedback_surveys',
    'resource_optimization', 'platform_health_metrics', 'performance_benchmarks', 
    'optimization_history', 'platform_sla_tracking'
);