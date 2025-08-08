-- AI Models and Processing Enhancement Schema
-- Extends the base schema with AI model configurations and processing optimizations

-- AI Model Configuration Table
CREATE TABLE IF NOT EXISTS ai_model_configs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_name VARCHAR(255) NOT NULL UNIQUE,
    model_type VARCHAR(100) NOT NULL, -- 'clip_selection', 'emotion_detection', 'transcription', 'viral_prediction'
    model_version VARCHAR(50) NOT NULL,
    configuration JSONB NOT NULL DEFAULT '{}'::jsonb,
    performance_metrics JSONB DEFAULT '{}'::jsonb,
    is_active BOOLEAN DEFAULT true,
    is_default BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Processing Pipeline Configurations
CREATE TABLE IF NOT EXISTS processing_pipelines (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    stages JSONB NOT NULL DEFAULT '[]'::jsonb, -- Array of processing stages
    ai_models JSONB NOT NULL DEFAULT '{}'::jsonb, -- Model assignments per stage
    performance_profile VARCHAR(50) DEFAULT 'balanced', -- 'fast', 'balanced', 'quality'
    target_platforms TEXT[] DEFAULT ARRAY['all'],
    is_active BOOLEAN DEFAULT true,
    success_rate DECIMAL(5,4) DEFAULT 0.0,
    avg_processing_time_ms INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced Viral Patterns with ML Features
ALTER TABLE viral_patterns ADD COLUMN IF NOT EXISTS ml_features JSONB DEFAULT '{}'::jsonb;
ALTER TABLE viral_patterns ADD COLUMN IF NOT EXISTS training_data_count INTEGER DEFAULT 0;
ALTER TABLE viral_patterns ADD COLUMN IF NOT EXISTS last_trained_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE viral_patterns ADD COLUMN IF NOT EXISTS model_accuracy DECIMAL(5,4);

-- Content Analysis Cache
CREATE TABLE IF NOT EXISTS content_analysis_cache (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    content_hash VARCHAR(64) NOT NULL UNIQUE,
    file_path VARCHAR(500),
    analysis_type VARCHAR(100) NOT NULL,
    analysis_results JSONB NOT NULL DEFAULT '{}'::jsonb,
    confidence_scores JSONB DEFAULT '{}'::jsonb,
    processing_time_ms INTEGER,
    model_version VARCHAR(50),
    expires_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Platform Performance Metrics
CREATE TABLE IF NOT EXISTS platform_performance (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    platform_name VARCHAR(100) NOT NULL,
    content_category VARCHAR(100),
    viral_score_threshold DECIMAL(4,3),
    engagement_metrics JSONB DEFAULT '{}'::jsonb,
    trending_patterns JSONB DEFAULT '{}'::jsonb,
    optimal_duration_range JSONB DEFAULT '{}'::jsonb,
    best_posting_times JSONB DEFAULT '{}'::jsonb,
    data_updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Model Performance Tracking
CREATE TABLE IF NOT EXISTS model_performance_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_name VARCHAR(255) NOT NULL,
    video_project_id UUID REFERENCES video_projects(id) ON DELETE CASCADE,
    processing_stage VARCHAR(100),
    input_size_mb DECIMAL(10,4),
    processing_time_ms INTEGER,
    memory_usage_mb INTEGER,
    gpu_utilization_percent INTEGER,
    accuracy_score DECIMAL(5,4),
    confidence_score DECIMAL(5,4),
    error_message TEXT,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Insert Default AI Model Configurations
INSERT INTO ai_model_configs (model_name, model_type, model_version, configuration, performance_metrics, is_active, is_default) VALUES
('intelligent_clip_selector_v1', 'clip_selection', '1.0.0', 
 '{"max_clips": 5, "min_duration": 10, "max_duration": 60, "viral_threshold": 0.7, "platform_weights": {"tiktok": 1.0, "youtube": 0.9, "instagram": 0.95}}',
 '{"avg_accuracy": 0.87, "processing_speed_fps": 24, "memory_usage_mb": 512}', 
 true, true),

('face_emotion_detector_v1', 'emotion_detection', '1.0.0',
 '{"emotion_classes": ["joy", "surprise", "anger", "fear", "sadness", "neutral"], "confidence_threshold": 0.6, "frame_sampling_rate": 2}',
 '{"avg_accuracy": 0.82, "processing_speed_fps": 15, "memory_usage_mb": 256}',
 true, true),

('viral_potential_predictor_v1', 'viral_prediction', '1.0.0',
 '{"features": ["visual_appeal", "audio_sync", "pacing", "emotion_peaks", "trend_alignment"], "ensemble_models": 3, "prediction_horizon_hours": 24}',
 '{"avg_accuracy": 0.79, "precision": 0.73, "recall": 0.81, "processing_time_ms": 150}',
 true, true),

('audio_transcription_v1', 'transcription', '1.0.0',
 '{"language": "auto", "speaker_diarization": true, "punctuation": true, "profanity_filter": false, "chunk_length_ms": 30000}',
 '{"word_error_rate": 0.08, "processing_speed_ratio": 4.2, "memory_usage_mb": 128}',
 true, true);

-- Insert Default Processing Pipeline
INSERT INTO processing_pipelines (pipeline_name, description, stages, ai_models, performance_profile, target_platforms) VALUES
('standard_viral_optimization', 'Standard pipeline for viral content optimization across all platforms',
 '[
   {"name": "intake_analysis", "order": 1, "required": true, "timeout_ms": 10000},
   {"name": "video_analysis", "order": 2, "required": true, "timeout_ms": 30000},
   {"name": "clip_selection", "order": 3, "required": true, "timeout_ms": 45000},
   {"name": "emotion_analysis", "order": 4, "required": false, "timeout_ms": 20000},
   {"name": "viral_prediction", "order": 5, "required": true, "timeout_ms": 15000},
   {"name": "platform_optimization", "order": 6, "required": true, "timeout_ms": 10000}
 ]',
 '{
   "intake_analysis": "intelligent_clip_selector_v1",
   "video_analysis": "intelligent_clip_selector_v1", 
   "clip_selection": "intelligent_clip_selector_v1",
   "emotion_analysis": "face_emotion_detector_v1",
   "viral_prediction": "viral_potential_predictor_v1",
   "platform_optimization": "viral_potential_predictor_v1"
 }',
 'balanced', 
 ARRAY['tiktok', 'youtube_shorts', 'instagram_reels']),

('fast_preview_pipeline', 'Fast processing pipeline for quick previews and demos',
 '[
   {"name": "quick_analysis", "order": 1, "required": true, "timeout_ms": 5000},
   {"name": "fast_clip_selection", "order": 2, "required": true, "timeout_ms": 15000},
   {"name": "basic_scoring", "order": 3, "required": true, "timeout_ms": 5000}
 ]',
 '{
   "quick_analysis": "intelligent_clip_selector_v1",
   "fast_clip_selection": "intelligent_clip_selector_v1",
   "basic_scoring": "viral_potential_predictor_v1"
 }',
 'fast',
 ARRAY['all']);

-- Insert Platform Performance Data
INSERT INTO platform_performance (platform_name, content_category, viral_score_threshold, engagement_metrics, trending_patterns, optimal_duration_range, best_posting_times) VALUES
('tiktok', 'entertainment', 0.75,
 '{"avg_completion_rate": 0.68, "avg_share_rate": 0.045, "avg_comment_rate": 0.032}',
 '{"trending_sounds": true, "quick_cuts": true, "vertical_format": true, "captions": true}',
 '{"min_seconds": 15, "max_seconds": 60, "optimal_seconds": 30}',
 '{"weekdays": ["18:00", "21:00"], "weekends": ["10:00", "19:00"]}'),

('youtube_shorts', 'entertainment', 0.70,
 '{"avg_completion_rate": 0.72, "avg_like_rate": 0.058, "avg_subscribe_rate": 0.012}',
 '{"strong_hooks": true, "clear_audio": true, "high_retention": true, "end_screens": true}',
 '{"min_seconds": 15, "max_seconds": 60, "optimal_seconds": 45}',
 '{"weekdays": ["15:00", "20:00"], "weekends": ["14:00", "18:00"]}'),

('instagram_reels', 'entertainment', 0.72,
 '{"avg_completion_rate": 0.65, "avg_save_rate": 0.038, "avg_share_rate": 0.028}',
 '{"trending_audio": true, "visual_effects": true, "story_format": true, "hashtags": true}',
 '{"min_seconds": 15, "max_seconds": 30, "optimal_seconds": 22}',
 '{"weekdays": ["11:00", "17:00"], "weekends": ["13:00", "16:00"]}');

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_ai_model_configs_type ON ai_model_configs(model_type);
CREATE INDEX IF NOT EXISTS idx_ai_model_configs_active ON ai_model_configs(is_active);
CREATE INDEX IF NOT EXISTS idx_processing_pipelines_active ON processing_pipelines(is_active);
CREATE INDEX IF NOT EXISTS idx_content_analysis_cache_hash ON content_analysis_cache(content_hash);
CREATE INDEX IF NOT EXISTS idx_content_analysis_cache_type ON content_analysis_cache(analysis_type);
CREATE INDEX IF NOT EXISTS idx_platform_performance_platform ON platform_performance(platform_name);
CREATE INDEX IF NOT EXISTS idx_model_performance_logs_model ON model_performance_logs(model_name);
CREATE INDEX IF NOT EXISTS idx_model_performance_logs_created_at ON model_performance_logs(created_at);

-- Create triggers for updated_at
CREATE TRIGGER update_ai_model_configs_updated_at BEFORE UPDATE ON ai_model_configs FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_processing_pipelines_updated_at BEFORE UPDATE ON processing_pipelines FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Grant permissions
GRANT ALL PRIVILEGES ON ai_model_configs TO auriel_admin;
GRANT ALL PRIVILEGES ON processing_pipelines TO auriel_admin;
GRANT ALL PRIVILEGES ON content_analysis_cache TO auriel_admin;
GRANT ALL PRIVILEGES ON platform_performance TO auriel_admin;
GRANT ALL PRIVILEGES ON model_performance_logs TO auriel_admin;