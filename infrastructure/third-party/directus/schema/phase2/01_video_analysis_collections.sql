-- Phase 2.1: Video Analysis Collections (5 collections)
-- These collections extend the control plane capabilities for comprehensive video analysis

-- 1. video_segments: Temporal segmentation of videos for granular analysis
CREATE TABLE IF NOT EXISTS video_segments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_project_id UUID NOT NULL REFERENCES video_projects(id) ON DELETE CASCADE,
    segment_number INTEGER NOT NULL,
    start_time_ms INTEGER NOT NULL,
    end_time_ms INTEGER NOT NULL,
    duration_ms INTEGER GENERATED ALWAYS AS (end_time_ms - start_time_ms) STORED,
    segment_type VARCHAR(50) NOT NULL, -- 'intro', 'main_content', 'outro', 'transition', 'highlight'
    content_classification JSONB DEFAULT '{}', -- detailed content tags
    visual_features JSONB DEFAULT '{}', -- color, motion, objects detected
    audio_features JSONB DEFAULT '{}', -- volume, music, speech patterns
    engagement_score DECIMAL(3,2) CHECK (engagement_score >= 0 AND engagement_score <= 1),
    thumbnail_path VARCHAR(500),
    keyframe_paths JSONB DEFAULT '[]', -- array of representative frames
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT valid_segment_times CHECK (start_time_ms >= 0 AND end_time_ms > start_time_ms)
);

CREATE INDEX idx_video_segments_project ON video_segments(video_project_id);
CREATE INDEX idx_video_segments_type ON video_segments(segment_type);
CREATE INDEX idx_video_segments_time_range ON video_segments(start_time_ms, end_time_ms);
CREATE INDEX idx_video_segments_engagement ON video_segments(engagement_score);

-- 2. scene_analysis: Deep scene-level analysis for each video segment
CREATE TABLE IF NOT EXISTS scene_analysis (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    segment_id UUID NOT NULL REFERENCES video_segments(id) ON DELETE CASCADE,
    scene_number INTEGER NOT NULL,
    scene_type VARCHAR(100) NOT NULL, -- 'action', 'dialogue', 'montage', 'establishing', etc.
    dominant_colors JSONB DEFAULT '[]', -- array of hex colors with percentages
    lighting_conditions VARCHAR(50), -- 'bright', 'dark', 'natural', 'artificial', 'mixed'
    camera_movement VARCHAR(50), -- 'static', 'pan', 'zoom', 'tracking', 'handheld'
    shot_type VARCHAR(50), -- 'wide', 'medium', 'close-up', 'extreme close-up'
    detected_objects JSONB DEFAULT '[]', -- array of {object, confidence, bbox}
    detected_faces INTEGER DEFAULT 0,
    emotion_analysis JSONB DEFAULT '{}', -- aggregate emotions detected
    text_overlays JSONB DEFAULT '[]', -- detected text with positions
    scene_transitions JSONB DEFAULT '{}', -- transition in/out types
    quality_metrics JSONB DEFAULT '{}', -- sharpness, stability, composition scores
    viral_potential_score DECIMAL(3,2) CHECK (viral_potential_score >= 0 AND viral_potential_score <= 1),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_scene_analysis_segment ON scene_analysis(segment_id);
CREATE INDEX idx_scene_analysis_type ON scene_analysis(scene_type);
CREATE INDEX idx_scene_analysis_viral_potential ON scene_analysis(viral_potential_score);
CREATE INDEX idx_scene_analysis_lighting ON scene_analysis(lighting_conditions);

-- 3. audio_analysis: Comprehensive audio analysis for video content
CREATE TABLE IF NOT EXISTS audio_analysis (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_project_id UUID NOT NULL REFERENCES video_projects(id) ON DELETE CASCADE,
    segment_id UUID REFERENCES video_segments(id) ON DELETE CASCADE,
    analysis_type VARCHAR(50) NOT NULL, -- 'full_video', 'segment', 'clip'
    audio_format VARCHAR(20),
    sample_rate INTEGER,
    bit_depth INTEGER,
    channels INTEGER,
    duration_ms INTEGER NOT NULL,
    volume_analysis JSONB DEFAULT '{}', -- min, max, avg, peaks
    speech_segments JSONB DEFAULT '[]', -- array of {start, end, confidence, speaker_id}
    music_segments JSONB DEFAULT '[]', -- array of {start, end, genre, mood, tempo}
    silence_segments JSONB DEFAULT '[]', -- array of {start, end, duration}
    sound_effects JSONB DEFAULT '[]', -- detected sound effects with timestamps
    audio_quality_score DECIMAL(3,2) CHECK (audio_quality_score >= 0 AND audio_quality_score <= 1),
    speech_clarity_score DECIMAL(3,2) CHECK (speech_clarity_score >= 0 AND speech_clarity_score <= 1),
    music_match_score DECIMAL(3,2) CHECK (music_match_score >= 0 AND music_match_score <= 1),
    transcription_data JSONB DEFAULT '{}', -- full transcription with timestamps
    language_detected VARCHAR(10),
    sentiment_timeline JSONB DEFAULT '[]', -- sentiment changes over time
    keywords_extracted JSONB DEFAULT '[]', -- important words/phrases
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audio_analysis_project ON audio_analysis(video_project_id);
CREATE INDEX idx_audio_analysis_segment ON audio_analysis(segment_id);
CREATE INDEX idx_audio_analysis_type ON audio_analysis(analysis_type);
CREATE INDEX idx_audio_analysis_language ON audio_analysis(language_detected);
CREATE INDEX idx_audio_analysis_quality ON audio_analysis(audio_quality_score);

-- 4. motion_analysis: Track motion patterns and dynamics in videos
CREATE TABLE IF NOT EXISTS motion_analysis (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_project_id UUID NOT NULL REFERENCES video_projects(id) ON DELETE CASCADE,
    segment_id UUID REFERENCES video_segments(id) ON DELETE CASCADE,
    frame_start INTEGER NOT NULL,
    frame_end INTEGER NOT NULL,
    fps DECIMAL(5,2) NOT NULL,
    motion_type VARCHAR(50) NOT NULL, -- 'camera', 'object', 'scene', 'composite'
    motion_intensity DECIMAL(3,2) CHECK (motion_intensity >= 0 AND motion_intensity <= 1),
    motion_vectors JSONB DEFAULT '{}', -- detailed motion vector data
    optical_flow_data JSONB DEFAULT '{}', -- optical flow analysis
    camera_shake_score DECIMAL(3,2) CHECK (camera_shake_score >= 0 AND camera_shake_score <= 1),
    object_tracking JSONB DEFAULT '[]', -- tracked objects with paths
    speed_ramping JSONB DEFAULT '[]', -- slow-mo/fast-mo segments
    stabilization_needed BOOLEAN DEFAULT false,
    motion_blur_regions JSONB DEFAULT '[]', -- areas with motion blur
    dynamic_range JSONB DEFAULT '{}', -- motion range statistics
    engagement_correlation DECIMAL(3,2), -- correlation with viewer engagement
    recommended_edits JSONB DEFAULT '[]', -- suggested motion-based edits
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_motion_analysis_project ON motion_analysis(video_project_id);
CREATE INDEX idx_motion_analysis_segment ON motion_analysis(segment_id);
CREATE INDEX idx_motion_analysis_type ON motion_analysis(motion_type);
CREATE INDEX idx_motion_analysis_intensity ON motion_analysis(motion_intensity);
CREATE INDEX idx_motion_analysis_frames ON motion_analysis(frame_start, frame_end);

-- 5. content_moderation: Ensure content safety and platform compliance
CREATE TABLE IF NOT EXISTS content_moderation (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_project_id UUID NOT NULL REFERENCES video_projects(id) ON DELETE CASCADE,
    moderation_type VARCHAR(50) NOT NULL, -- 'automated', 'manual', 'platform_specific'
    platform VARCHAR(50), -- 'youtube', 'tiktok', 'instagram', 'general'
    safety_score DECIMAL(3,2) CHECK (safety_score >= 0 AND safety_score <= 1),
    age_rating VARCHAR(20), -- 'G', 'PG', 'PG-13', 'R', 'NC-17'
    detected_issues JSONB DEFAULT '[]', -- array of {issue_type, severity, timestamp, description}
    violence_score DECIMAL(3,2) CHECK (violence_score >= 0 AND violence_score <= 1),
    adult_content_score DECIMAL(3,2) CHECK (adult_content_score >= 0 AND adult_content_score <= 1),
    hate_speech_score DECIMAL(3,2) CHECK (hate_speech_score >= 0 AND hate_speech_score <= 1),
    misinformation_score DECIMAL(3,2) CHECK (misinformation_score >= 0 AND misinformation_score <= 1),
    copyright_issues JSONB DEFAULT '[]', -- detected copyright concerns
    brand_safety JSONB DEFAULT '{}', -- brand safety metrics
    platform_guidelines JSONB DEFAULT '{}', -- platform-specific compliance
    required_edits JSONB DEFAULT '[]', -- edits needed for compliance
    moderation_status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'approved', 'rejected', 'needs_edit'
    reviewer_notes TEXT,
    auto_blur_regions JSONB DEFAULT '[]', -- regions to blur automatically
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMPTZ
);

CREATE INDEX idx_content_moderation_project ON content_moderation(video_project_id);
CREATE INDEX idx_content_moderation_platform ON content_moderation(platform);
CREATE INDEX idx_content_moderation_status ON content_moderation(moderation_status);
CREATE INDEX idx_content_moderation_safety ON content_moderation(safety_score);
CREATE INDEX idx_content_moderation_age ON content_moderation(age_rating);

-- Trigger for updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_video_segments_updated_at BEFORE UPDATE ON video_segments
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_scene_analysis_updated_at BEFORE UPDATE ON scene_analysis
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_audio_analysis_updated_at BEFORE UPDATE ON audio_analysis
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_motion_analysis_updated_at BEFORE UPDATE ON motion_analysis
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_content_moderation_updated_at BEFORE UPDATE ON content_moderation
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Add comments for documentation
COMMENT ON TABLE video_segments IS 'Temporal segmentation of videos for granular analysis';
COMMENT ON TABLE scene_analysis IS 'Deep scene-level analysis for each video segment';
COMMENT ON TABLE audio_analysis IS 'Comprehensive audio analysis for video content';
COMMENT ON TABLE motion_analysis IS 'Track motion patterns and dynamics in videos';
COMMENT ON TABLE content_moderation IS 'Ensure content safety and platform compliance';