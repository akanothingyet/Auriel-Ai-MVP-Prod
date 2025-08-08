-- Additional Schema Updates for 52 AI Implementations
-- Run this AFTER the main schema creation

-- 1. Expand pattern types to match your AI modules
ALTER TABLE learned_patterns DROP CONSTRAINT IF EXISTS valid_pattern_type;
ALTER TABLE learned_patterns ADD CONSTRAINT valid_pattern_type 
CHECK (pattern_type IN (
    -- Original patterns
    'hook', 'transition', 'audio', 'visual', 'text',
    'duration', 'color', 'emotion', 'pacing', 'style',
    'engagement', 'viral', 'platform_specific', 'timing',
    -- Additional patterns from your AI modules
    'visual_hook', 'color_scheme', 'composition', 'movement',
    'music_hook', 'voice_style', 'sound_effect', 'beat_pattern',
    'emotional_arc', 'peak_emotion', 'sentiment_flow',
    'hook_pattern', 'retention_pattern', 'viral_moment',
    'music_movement_sync', 'speech_emotion', 'temporal',
    'failure_pattern', 'success_pattern', 'trend_alignment'
));

-- 2. Add performance tracking table for your analytics engine
CREATE TABLE IF NOT EXISTS performance_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    clip_id UUID REFERENCES clips(id) ON DELETE CASCADE,
    tracked_at TIMESTAMP DEFAULT NOW(),
    processing_time FLOAT,
    viral_score FLOAT,
    pattern_correlation FLOAT,
    platform_optimization JSONB,
    engagement_prediction JSONB,
    quality_measurements JSONB,
    success_factors JSONB,
    improvement_potential FLOAT,
    confidence_score FLOAT,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- 3. Add system performance tracking
CREATE TABLE IF NOT EXISTS system_performance (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    timestamp TIMESTAMP DEFAULT NOW(),
    total_clips_processed INTEGER,
    avg_processing_time FLOAT,
    success_rate FLOAT,
    error_rate FLOAT,
    throughput FLOAT,
    resource_utilization JSONB,
    queue_size INTEGER,
    active_analyses INTEGER
);

-- 4. Add viral predictions table for your viral intelligence engine
CREATE TABLE IF NOT EXISTS viral_predictions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    clip_id UUID REFERENCES clips(id) ON DELETE CASCADE,
    predicted_at TIMESTAMP DEFAULT NOW(),
    overall_score FLOAT,
    confidence TEXT CHECK (confidence IN ('very_low', 'low', 'medium', 'high', 'very_high')),
    viral_probability FLOAT,
    predicted_reach INTEGER,
    predicted_engagement FLOAT,
    time_to_viral FLOAT,
    peak_viral_window JSONB,
    platform_scores JSONB,
    risk_assessment JSONB,
    optimization_opportunities TEXT[],
    improvement_suggestions TEXT[]
);

-- 5. Add feature store for your ML models
CREATE TABLE IF NOT EXISTS feature_store (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES videos(id) ON DELETE CASCADE,
    feature_type TEXT NOT NULL,
    feature_name TEXT NOT NULL,
    feature_data JSONB NOT NULL,
    extracted_at TIMESTAMP DEFAULT NOW(),
    extractor_version TEXT,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- 6. Add model versions table for continuous learning
CREATE TABLE IF NOT EXISTS model_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_name TEXT NOT NULL,
    version TEXT NOT NULL,
    model_type TEXT,
    accuracy FLOAT,
    trained_at TIMESTAMP DEFAULT NOW(),
    training_data_count INTEGER,
    performance_metrics JSONB,
    is_active BOOLEAN DEFAULT false,
    metadata JSONB DEFAULT '{}'::jsonb,
    UNIQUE(model_name, version)
);

-- 7. Add AB testing results
CREATE TABLE IF NOT EXISTS ab_test_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    test_id TEXT NOT NULL,
    clip_a_id UUID REFERENCES clips(id),
    clip_b_id UUID REFERENCES clips(id),
    test_type TEXT,
    metrics JSONB,
    winner TEXT,
    confidence FLOAT,
    test_duration_hours INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 8. Expand analyzer types to match all your AI modules
ALTER TABLE analysis_results DROP CONSTRAINT IF EXISTS valid_analyzer;
ALTER TABLE analysis_results ADD CONSTRAINT valid_analyzer 
CHECK (analyzer_type IN (
    -- Original analyzers
    'scene_detector', 'face_recognition', 'audio_analyzer',
    'motion_tracker', 'emotion_detector', 'text_extractor',
    'color_analyzer', 'object_detector', 'trend_analyzer',
    'music_matcher', 'speech_analyzer', 'action_detector',
    'viral_predictor', 'edit_suggester', 'quality_scorer',
    'export_optimizer',
    -- Additional from your AI modules
    'audio_intelligence', 'audio_source_separation', 'brand_consistency',
    'caption_generation', 'color_grading_intelligence', 'contextual_transcription',
    'duration_intelligence', 'face_emotion_intelligence', 'hashtag_intelligence',
    'intelligent_effects', 'loop_optimization', 'multi_modal_understanding',
    'object_tracking', 'platform_intelligence', 'quality_prediction',
    'scene_motion_intelligence', 'thumbnail_intelligence', 'transcription_intelligence',
    'trend_forecasting', 'visual_learning'
));

-- Create indexes for performance
CREATE INDEX idx_performance_metrics_clip_id ON performance_metrics(clip_id);
CREATE INDEX idx_viral_predictions_clip_id ON viral_predictions(clip_id);
CREATE INDEX idx_feature_store_video_id ON feature_store(video_id);
CREATE INDEX idx_model_versions_active ON model_versions(is_active);
CREATE INDEX idx_ab_test_results_test_id ON ab_test_results(test_id);

-- Enable RLS on new tables
ALTER TABLE performance_metrics ENABLE ROW LEVEL SECURITY;
ALTER TABLE system_performance ENABLE ROW LEVEL SECURITY;
ALTER TABLE viral_predictions ENABLE ROW LEVEL SECURITY;
ALTER TABLE feature_store ENABLE ROW LEVEL SECURITY;
ALTER TABLE model_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE ab_test_results ENABLE ROW LEVEL SECURITY;

-- Add RLS policies for new tables
CREATE POLICY "Users can view performance metrics for their clips"
ON performance_metrics FOR SELECT
USING (EXISTS (
    SELECT 1 FROM clips 
    JOIN videos ON videos.id = clips.video_id
    WHERE clips.id = performance_metrics.clip_id 
    AND videos.user_id = auth.uid()
));

CREATE POLICY "Users can view viral predictions for their clips"
ON viral_predictions FOR SELECT
USING (EXISTS (
    SELECT 1 FROM clips 
    JOIN videos ON videos.id = clips.video_id
    WHERE clips.id = viral_predictions.clip_id 
    AND videos.user_id = auth.uid()
));

CREATE POLICY "Users can view features for their videos"
ON feature_store FOR SELECT
USING (EXISTS (
    SELECT 1 FROM videos 
    WHERE videos.id = feature_store.video_id 
    AND videos.user_id = auth.uid()
));

-- System tables might need admin-only access
CREATE POLICY "System performance is read-only"
ON system_performance FOR SELECT
USING (true);

CREATE POLICY "Model versions are read-only"
ON model_versions FOR SELECT
USING (true);
