-- Clips Workflow Collections for Team Video Upload SOP
-- Adds collections to support the complete video processing workflow

-- Video Clips Collection - Core collection for storing generated clips
CREATE TABLE IF NOT EXISTS video_clips (
    id SERIAL PRIMARY KEY,
    video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    title VARCHAR(255),
    description TEXT,
    start_time DECIMAL(10,3) NOT NULL, -- Start timestamp in seconds
    end_time DECIMAL(10,3) NOT NULL,   -- End timestamp in seconds
    duration DECIMAL(10,3), -- Duration in seconds (calculated)
    
    -- Viral and engagement metrics
    viral_score DECIMAL(5,3), -- Overall viral potential (0.0 - 1.0)
    engagement_score DECIMAL(5,3), -- Engagement potential
    confidence_score DECIMAL(5,3), -- AI confidence in the clip selection
    
    -- Platform-specific scores
    tiktok_score DECIMAL(5,3),
    youtube_score DECIMAL(5,3), 
    instagram_score DECIMAL(5,3),
    twitter_score DECIMAL(5,3),
    
    -- Clip status and processing
    status VARCHAR(50) DEFAULT 'generated', -- generated, reviewed, approved, exported
    processing_status VARCHAR(50) DEFAULT 'complete', -- processing, complete, failed
    
    -- File information
    clip_file_path VARCHAR(500), -- Path to the generated clip file
    thumbnail_path VARCHAR(500), -- Path to thumbnail image
    file_size BIGINT, -- Size in bytes
    
    -- AI analysis metadata
    detected_patterns JSONB, -- Patterns detected in this clip
    emotion_analysis JSONB, -- Emotional content analysis
    audio_features JSONB, -- Audio characteristics
    visual_features JSONB, -- Visual characteristics
    
    -- Export information
    exported_platforms JSONB, -- Array of platforms this was exported to
    export_count INTEGER DEFAULT 0,
    last_exported_at TIMESTAMP,
    
    -- User interaction
    user_rating INTEGER CHECK (user_rating BETWEEN 1 AND 5),
    user_feedback TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Trigger for updated_at
CREATE TRIGGER update_video_clips_updated_at BEFORE UPDATE ON video_clips
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Add indexes for performance
CREATE INDEX idx_video_clips_video_id ON video_clips(video_id);
CREATE INDEX idx_video_clips_viral_score ON video_clips(viral_score DESC);
CREATE INDEX idx_video_clips_status ON video_clips(status);
CREATE INDEX idx_video_clips_timestamps ON video_clips(start_time, end_time);

-- Video Processing Jobs - Enhanced to track 52 AI model processing
CREATE TABLE IF NOT EXISTS video_processing_jobs (
    id SERIAL PRIMARY KEY,
    video_id INTEGER REFERENCES videos(id) ON DELETE CASCADE,
    job_type VARCHAR(100) DEFAULT 'full_analysis', -- full_analysis, clip_generation, pattern_detection
    
    -- Processing configuration
    systems_requested JSONB, -- Array of AI systems to run
    platforms_target JSONB, -- Target platforms for optimization
    processing_config JSONB, -- Configuration parameters
    
    -- Status tracking
    status VARCHAR(50) DEFAULT 'pending', -- pending, processing, completed, failed
    progress_percentage INTEGER DEFAULT 0,
    current_step VARCHAR(100),
    
    -- AI Systems Progress (52 systems)
    systems_completed JSONB DEFAULT '[]'::jsonb, -- Array of completed system names
    systems_failed JSONB DEFAULT '[]'::jsonb, -- Array of failed system names
    systems_progress JSONB DEFAULT '{}'::jsonb, -- Object with system_name: progress_percentage
    
    -- Results and metrics
    total_clips_generated INTEGER DEFAULT 0,
    best_viral_score DECIMAL(5,3),
    processing_time_seconds INTEGER,
    
    -- Error handling
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    
    -- Timestamps
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Trigger for updated_at
CREATE TRIGGER update_video_processing_jobs_updated_at BEFORE UPDATE ON video_processing_jobs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Add indexes
CREATE INDEX idx_video_processing_jobs_video_id ON video_processing_jobs(video_id);
CREATE INDEX idx_video_processing_jobs_status ON video_processing_jobs(status);
CREATE INDEX idx_video_processing_jobs_created_at ON video_processing_jobs(created_at DESC);

-- AI System Registry - Track the 52 AI systems
CREATE TABLE IF NOT EXISTS ai_systems_registry (
    id SERIAL PRIMARY KEY,
    system_name VARCHAR(100) UNIQUE NOT NULL,
    display_name VARCHAR(255),
    description TEXT,
    category VARCHAR(50), -- clip_selection, face_emotion, pattern_recognition, etc.
    
    -- System configuration
    processing_order INTEGER, -- Order in which systems should run
    dependencies JSONB, -- Array of system names this depends on
    estimated_processing_time INTEGER, -- Estimated time in seconds
    
    -- System status
    is_active BOOLEAN DEFAULT true,
    is_required BOOLEAN DEFAULT false, -- If true, jobs fail if this system fails
    
    -- Performance metrics
    success_rate DECIMAL(5,3),
    average_processing_time INTEGER,
    last_health_check TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert the 52 AI systems
INSERT INTO ai_systems_registry (system_name, display_name, category, processing_order, is_required) VALUES
-- Core Analysis Systems (1-15)
('video_intake_analyzer', 'Video Intake Analyzer', 'intake', 1, true),
('scene_segmentation', 'Scene Segmentation', 'analysis', 2, true),
('object_detection', 'Object Detection', 'analysis', 3, true),
('face_detection', 'Face Detection', 'analysis', 4, true),
('emotion_recognition', 'Emotion Recognition', 'emotion', 5, true),
('audio_extraction', 'Audio Extraction', 'audio', 6, true),
('speech_recognition', 'Speech Recognition', 'audio', 7, false),
('music_detection', 'Music Detection', 'audio', 8, false),
('motion_analysis', 'Motion Analysis', 'motion', 9, true),
('camera_movement', 'Camera Movement Detection', 'motion', 10, false),
('color_analysis', 'Color Analysis', 'visual', 11, false),
('lighting_analysis', 'Lighting Analysis', 'visual', 12, false),
('composition_analysis', 'Composition Analysis', 'visual', 13, false),
('text_detection', 'Text Detection', 'visual', 14, false),
('logo_detection', 'Logo Detection', 'visual', 15, false),

-- Pattern Recognition Systems (16-30)
('viral_pattern_detector', 'Viral Pattern Detector', 'pattern', 16, true),
('engagement_predictor', 'Engagement Predictor', 'pattern', 17, true),
('trending_audio_detector', 'Trending Audio Detector', 'pattern', 18, false),
('hook_analyzer', 'Hook Analyzer', 'pattern', 19, true),
('retention_predictor', 'Retention Predictor', 'pattern', 20, true),
('platform_optimizer_tiktok', 'TikTok Optimizer', 'platform', 21, false),
('platform_optimizer_youtube', 'YouTube Optimizer', 'platform', 22, false),
('platform_optimizer_instagram', 'Instagram Optimizer', 'platform', 23, false),
('platform_optimizer_twitter', 'Twitter Optimizer', 'platform', 24, false),
('hashtag_generator', 'Hashtag Generator', 'content', 25, false),
('caption_generator', 'Caption Generator', 'content', 26, false),
('thumbnail_generator', 'Thumbnail Generator', 'content', 27, false),
('trend_alignment', 'Trend Alignment', 'pattern', 28, false),
('audience_targeting', 'Audience Targeting', 'pattern', 29, false),
('virality_scoring', 'Virality Scoring', 'scoring', 30, true),

-- Advanced Analysis Systems (31-45)
('sentiment_analysis', 'Sentiment Analysis', 'analysis', 31, false),
('brand_safety', 'Brand Safety Analysis', 'safety', 32, true),
('content_moderation', 'Content Moderation', 'safety', 33, true),
('age_appropriateness', 'Age Appropriateness', 'safety', 34, false),
('cultural_sensitivity', 'Cultural Sensitivity', 'safety', 35, false),
('accessibility_checker', 'Accessibility Checker', 'quality', 36, false),
('quality_assessment', 'Quality Assessment', 'quality', 37, true),
('technical_analysis', 'Technical Analysis', 'quality', 38, false),
('compression_optimizer', 'Compression Optimizer', 'optimization', 39, false),
('format_converter', 'Format Converter', 'optimization', 40, false),
('noise_reduction', 'Noise Reduction', 'enhancement', 41, false),
('stabilization', 'Video Stabilization', 'enhancement', 42, false),
('color_correction', 'Color Correction', 'enhancement', 43, false),
('audio_enhancement', 'Audio Enhancement', 'enhancement', 44, false),
('subtitle_generator', 'Subtitle Generator', 'content', 45, false),

-- Clip Generation Systems (46-52)
('intelligent_clip_selector', 'Intelligent Clip Selector', 'clip_generation', 46, true),
('timing_optimizer', 'Timing Optimizer', 'clip_generation', 47, true),
('transition_detector', 'Transition Detector', 'clip_generation', 48, false),
('highlight_extractor', 'Highlight Extractor', 'clip_generation', 49, true),
('story_arc_analyzer', 'Story Arc Analyzer', 'clip_generation', 50, false),
('pacing_analyzer', 'Pacing Analyzer', 'clip_generation', 51, false),
('final_clip_validator', 'Final Clip Validator', 'validation', 52, true)

ON CONFLICT (system_name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    category = EXCLUDED.category,
    processing_order = EXCLUDED.processing_order,
    is_required = EXCLUDED.is_required,
    updated_at = CURRENT_TIMESTAMP;

-- System Processing Logs - Track each system's processing for each video
CREATE TABLE IF NOT EXISTS system_processing_logs (
    id SERIAL PRIMARY KEY,
    job_id INTEGER REFERENCES video_processing_jobs(id) ON DELETE CASCADE,
    system_name VARCHAR(100) REFERENCES ai_systems_registry(system_name),
    
    -- Processing details
    status VARCHAR(50) DEFAULT 'pending', -- pending, processing, completed, failed, skipped
    progress_percentage INTEGER DEFAULT 0,
    
    -- Results
    output_data JSONB, -- System-specific output data
    confidence_score DECIMAL(5,3),
    processing_time_ms INTEGER,
    
    -- Error handling
    error_message TEXT,
    stack_trace TEXT,
    
    -- Timestamps
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Add indexes
CREATE INDEX idx_system_processing_logs_job_id ON system_processing_logs(job_id);
CREATE INDEX idx_system_processing_logs_system_name ON system_processing_logs(system_name);
CREATE INDEX idx_system_processing_logs_status ON system_processing_logs(status);

-- Update the existing videos table to add fields needed for the SOP workflow
ALTER TABLE videos ADD COLUMN IF NOT EXISTS original_filename VARCHAR(255);
ALTER TABLE videos ADD COLUMN IF NOT EXISTS storage_path VARCHAR(500);
ALTER TABLE videos ADD COLUMN IF NOT EXISTS file_size_mb DECIMAL(10,2);
ALTER TABLE videos ADD COLUMN IF NOT EXISTS upload_status VARCHAR(50) DEFAULT 'uploaded';
ALTER TABLE videos ADD COLUMN IF NOT EXISTS processing_triggered_at TIMESTAMP;
ALTER TABLE videos ADD COLUMN IF NOT EXISTS processing_completed_at TIMESTAMP;
ALTER TABLE videos ADD COLUMN IF NOT EXISTS total_clips_generated INTEGER DEFAULT 0;
ALTER TABLE videos ADD COLUMN IF NOT EXISTS best_viral_score DECIMAL(5,3);

-- Add indexes to enhanced videos table
CREATE INDEX IF NOT EXISTS idx_videos_upload_status ON videos(upload_status);
CREATE INDEX IF NOT EXISTS idx_videos_processing_completed ON videos(processing_completed_at DESC);

-- Create a view for easy SOP workflow status checking
CREATE OR REPLACE VIEW video_workflow_status AS
SELECT 
    v.id as video_id,
    v.title,
    v.original_filename,
    v.storage_path,
    v.file_size_mb,
    v.upload_status,
    v.status as processing_status,
    v.processing_triggered_at,
    v.processing_completed_at,
    v.total_clips_generated,
    v.best_viral_score,
    
    -- Current job status
    vpj.id as current_job_id,
    vpj.status as job_status,
    vpj.progress_percentage,
    vpj.current_step,
    vpj.systems_completed,
    vpj.total_clips_generated as job_clips_generated,
    
    -- Clips summary
    COUNT(vc.id) as clips_available,
    MAX(vc.viral_score) as highest_clip_viral_score,
    
    v.created_at,
    v.updated_at
FROM videos v
LEFT JOIN video_processing_jobs vpj ON v.id = vpj.video_id AND vpj.status != 'completed'
LEFT JOIN video_clips vc ON v.id = vc.video_id
GROUP BY v.id, vpj.id
ORDER BY v.created_at DESC;

-- Grant permissions (assuming standard Directus roles)
-- Note: These will need to be applied through Directus admin or via the API
COMMENT ON TABLE video_clips IS 'Generated video clips with viral scores and platform optimization';
COMMENT ON TABLE video_processing_jobs IS 'Tracks processing jobs through all 52 AI systems';
COMMENT ON TABLE ai_systems_registry IS 'Registry of all 52 AI systems with their configuration';
COMMENT ON TABLE system_processing_logs IS 'Detailed logs of each AI system processing step';
COMMENT ON VIEW video_workflow_status IS 'Complete workflow status view for SOP dashboard';