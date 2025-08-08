-- Video Processing Database Triggers for Real-time Updates and AI System Integration
-- This migration creates comprehensive triggers for the Auriel AI video processing workflow

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- =============================================
-- TABLES FOR VIDEO PROCESSING WORKFLOW
-- =============================================

-- Video Processing Status Table
CREATE TABLE IF NOT EXISTS video_processing_status (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('queued', 'processing', 'completed', 'failed', 'partial')),
    progress_percentage INTEGER DEFAULT 0 CHECK (progress_percentage >= 0 AND progress_percentage <= 100),
    current_stage TEXT DEFAULT 'intake',
    processing_stages JSONB DEFAULT '[]'::jsonb,
    total_processing_time_ms BIGINT DEFAULT 0,
    queue_wait_time_ms BIGINT DEFAULT 0,
    memory_usage_mb INTEGER DEFAULT 0,
    gpu_utilization_percent INTEGER DEFAULT 0,
    error_messages TEXT[],
    estimated_completion_time TIMESTAMP WITH TIME ZONE,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(video_id)
);

-- AI Systems Status Table (52 AI Systems)
CREATE TABLE IF NOT EXISTS ai_systems_status (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID NOT NULL,
    system_id TEXT NOT NULL,
    system_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('idle', 'processing', 'completed', 'failed', 'skipped')),
    progress INTEGER DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
    confidence_score NUMERIC(5,4),
    processing_time_ms BIGINT,
    error_message TEXT,
    results_preview JSONB,
    memory_usage NUMERIC(10,2),
    gpu_utilization NUMERIC(5,2),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(video_id, system_id)
);

-- Processing Stages Table
CREATE TABLE IF NOT EXISTS processing_stages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID NOT NULL,
    stage_id TEXT NOT NULL,
    stage_name TEXT NOT NULL,
    stage_order INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    progress INTEGER DEFAULT 0,
    ai_systems_involved TEXT[],
    dependencies TEXT[],
    start_time TIMESTAMP WITH TIME ZONE,
    completion_time TIMESTAMP WITH TIME ZONE,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(video_id, stage_id)
);

-- AI Systems Health Monitoring
CREATE TABLE IF NOT EXISTS ai_systems_health (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    system_id TEXT NOT NULL,
    system_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('healthy', 'degraded', 'unhealthy', 'maintenance')),
    response_time_ms INTEGER,
    error_rate NUMERIC(5,4) DEFAULT 0,
    cpu_usage NUMERIC(5,2),
    memory_usage NUMERIC(5,2),
    gpu_usage NUMERIC(5,2),
    queue_size INTEGER DEFAULT 0,
    last_heartbeat TIMESTAMP WITH TIME ZONE,
    last_check TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(system_id)
);

-- Real-time Events Table
CREATE TABLE IF NOT EXISTS realtime_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID,
    event_type TEXT NOT NULL,
    payload JSONB NOT NULL,
    user_id UUID,
    team_id UUID,
    processed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Upload Progress Tracking
CREATE TABLE IF NOT EXISTS upload_tracking (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tracking_id UUID NOT NULL UNIQUE,
    video_id UUID NOT NULL,
    user_id UUID NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('initiated', 'uploading', 'completed', 'failed')),
    progress_percentage INTEGER DEFAULT 0,
    bytes_uploaded BIGINT DEFAULT 0,
    total_bytes BIGINT,
    upload_speed_bps BIGINT DEFAULT 0,
    estimated_completion TIMESTAMP WITH TIME ZONE,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_update TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Processing Queue Table
CREATE TABLE IF NOT EXISTS processing_queue (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID NOT NULL,
    task_type TEXT NOT NULL,
    priority INTEGER DEFAULT 5 CHECK (priority >= 1 AND priority <= 10),
    status TEXT NOT NULL CHECK (status IN ('pending', 'processing', 'completed', 'failed', 'cancelled')),
    assigned_worker TEXT,
    parameters JSONB DEFAULT '{}'::jsonb,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- =============================================
-- TRIGGER FUNCTIONS
-- =============================================

-- Function to update video processing status based on AI systems
CREATE OR REPLACE FUNCTION update_video_processing_status()
RETURNS TRIGGER AS $$
DECLARE
    total_systems INTEGER;
    completed_systems INTEGER;
    failed_systems INTEGER;
    processing_systems INTEGER;
    overall_status TEXT;
    overall_progress INTEGER;
    avg_confidence NUMERIC;
    total_memory NUMERIC;
    max_gpu NUMERIC;
    current_stage_name TEXT;
BEGIN
    -- Count system statuses for this video
    SELECT 
        COUNT(*),
        COUNT(*) FILTER (WHERE status = 'completed'),
        COUNT(*) FILTER (WHERE status = 'failed'),
        COUNT(*) FILTER (WHERE status = 'processing')
    INTO total_systems, completed_systems, failed_systems, processing_systems
    FROM ai_systems_status 
    WHERE video_id = COALESCE(NEW.video_id, OLD.video_id);

    -- Determine overall status
    IF total_systems = 0 THEN
        overall_status := 'queued';
        overall_progress := 0;
    ELSIF completed_systems = total_systems THEN
        overall_status := 'completed';
        overall_progress := 100;
    ELSIF failed_systems > 0 AND processing_systems = 0 THEN
        IF failed_systems = total_systems THEN
            overall_status := 'failed';
        ELSE
            overall_status := 'partial';
        END IF;
        overall_progress := ROUND((completed_systems::NUMERIC / total_systems) * 100);
    ELSIF processing_systems > 0 THEN
        overall_status := 'processing';
        overall_progress := ROUND((completed_systems::NUMERIC / total_systems) * 100);
    ELSE
        overall_status := 'queued';
        overall_progress := 0;
    END IF;

    -- Calculate average confidence score
    SELECT AVG(confidence_score) INTO avg_confidence
    FROM ai_systems_status 
    WHERE video_id = COALESCE(NEW.video_id, OLD.video_id) 
    AND confidence_score IS NOT NULL;

    -- Calculate total memory usage and max GPU utilization
    SELECT 
        COALESCE(SUM(memory_usage), 0),
        COALESCE(MAX(gpu_utilization), 0)
    INTO total_memory, max_gpu
    FROM ai_systems_status 
    WHERE video_id = COALESCE(NEW.video_id, OLD.video_id);

    -- Get current stage name
    SELECT system_name INTO current_stage_name
    FROM ai_systems_status 
    WHERE video_id = COALESCE(NEW.video_id, OLD.video_id) 
    AND status = 'processing'
    LIMIT 1;

    IF current_stage_name IS NULL THEN
        current_stage_name := CASE 
            WHEN overall_status = 'completed' THEN 'completed'
            WHEN overall_status = 'failed' THEN 'failed'
            ELSE 'queued'
        END;
    END IF;

    -- Update or insert video processing status
    INSERT INTO video_processing_status (
        video_id, 
        status, 
        progress_percentage, 
        current_stage,
        memory_usage_mb,
        gpu_utilization_percent,
        updated_at
    ) VALUES (
        COALESCE(NEW.video_id, OLD.video_id),
        overall_status,
        overall_progress,
        current_stage_name,
        ROUND(total_memory),
        ROUND(max_gpu),
        NOW()
    )
    ON CONFLICT (video_id) DO UPDATE SET
        status = EXCLUDED.status,
        progress_percentage = EXCLUDED.progress_percentage,
        current_stage = EXCLUDED.current_stage,
        memory_usage_mb = EXCLUDED.memory_usage_mb,
        gpu_utilization_percent = EXCLUDED.gpu_utilization_percent,
        updated_at = EXCLUDED.updated_at,
        completed_at = CASE 
            WHEN EXCLUDED.status = 'completed' AND video_processing_status.completed_at IS NULL 
            THEN NOW() 
            ELSE video_processing_status.completed_at 
        END;

    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

-- Function to trigger real-time notifications
CREATE OR REPLACE FUNCTION trigger_realtime_notification()
RETURNS TRIGGER AS $$
DECLARE
    event_payload JSONB;
    notification_type TEXT;
BEGIN
    -- Determine notification type based on table
    notification_type := CASE TG_TABLE_NAME
        WHEN 'ai_systems_status' THEN 'ai_system_update'
        WHEN 'video_processing_status' THEN 'processing_status_update'
        WHEN 'processing_stages' THEN 'stage_update'
        WHEN 'upload_tracking' THEN 'upload_progress'
        ELSE 'generic_update'
    END;

    -- Create event payload
    event_payload := jsonb_build_object(
        'table', TG_TABLE_NAME,
        'operation', TG_OP,
        'old_record', CASE WHEN TG_OP IN ('UPDATE', 'DELETE') THEN row_to_json(OLD) ELSE NULL END,
        'new_record', CASE WHEN TG_OP IN ('INSERT', 'UPDATE') THEN row_to_json(NEW) ELSE NULL END,
        'timestamp', NOW()
    );

    -- Insert real-time event
    INSERT INTO realtime_events (
        video_id,
        event_type,
        payload,
        user_id,
        created_at
    ) VALUES (
        COALESCE(
            (NEW.video_id)::UUID,
            (OLD.video_id)::UUID,
            (NEW.id)::UUID,
            (OLD.id)::UUID
        ),
        notification_type,
        event_payload,
        COALESCE(
            (NEW.user_id)::UUID,
            (OLD.user_id)::UUID
        ),
        NOW()
    );

    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

-- Function to handle AI system milestones
CREATE OR REPLACE FUNCTION handle_ai_system_milestone()
RETURNS TRIGGER AS $$
DECLARE
    milestone_type TEXT;
    milestone_payload JSONB;
BEGIN
    -- Determine milestone type
    IF OLD.status != 'completed' AND NEW.status = 'completed' THEN
        milestone_type := 'system_completed';
    ELSIF OLD.status != 'failed' AND NEW.status = 'failed' THEN
        milestone_type := 'system_failed';
    ELSIF OLD.status != 'processing' AND NEW.status = 'processing' THEN
        milestone_type := 'system_started';
    ELSE
        RETURN NEW; -- No milestone to handle
    END IF;

    -- Create milestone payload
    milestone_payload := jsonb_build_object(
        'system_id', NEW.system_id,
        'system_name', NEW.system_name,
        'video_id', NEW.video_id,
        'status', NEW.status,
        'progress', NEW.progress,
        'confidence_score', NEW.confidence_score,
        'processing_time_ms', NEW.processing_time_ms,
        'error_message', NEW.error_message,
        'milestone_type', milestone_type,
        'timestamp', NOW()
    );

    -- Log milestone achievement
    INSERT INTO realtime_events (
        video_id,
        event_type,
        payload,
        created_at
    ) VALUES (
        NEW.video_id,
        'ai_milestone',
        milestone_payload,
        NOW()
    );

    -- Update system completion timestamp
    IF milestone_type = 'system_completed' THEN
        NEW.completed_at := NOW();
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Function to manage processing queue
CREATE OR REPLACE FUNCTION manage_processing_queue()
RETURNS TRIGGER AS $$
BEGIN
    -- Auto-assign priority based on user subscription or team settings
    IF NEW.priority IS NULL THEN
        NEW.priority := 5; -- Default medium priority
    END IF;

    -- Set retry count
    IF NEW.retry_count IS NULL THEN
        NEW.retry_count := 0;
    END IF;

    -- Update timestamps
    IF NEW.status = 'processing' AND OLD.status != 'processing' THEN
        NEW.started_at := NOW();
    ELSIF NEW.status IN ('completed', 'failed', 'cancelled') AND OLD.status = 'processing' THEN
        NEW.completed_at := NOW();
    END IF;

    NEW.updated_at := NOW();

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Function to handle video upload completion
CREATE OR REPLACE FUNCTION handle_upload_completion()
RETURNS TRIGGER AS $$
BEGIN
    -- When upload is completed, automatically queue for processing
    IF OLD.status != 'completed' AND NEW.status = 'completed' THEN
        INSERT INTO processing_queue (
            video_id,
            task_type,
            priority,
            status,
            parameters,
            created_at
        ) VALUES (
            NEW.video_id,
            'full_analysis',
            5, -- Medium priority
            'pending',
            jsonb_build_object(
                'auto_triggered', true,
                'trigger_source', 'upload_completion',
                'upload_tracking_id', NEW.tracking_id
            ),
            NOW()
        );

        -- Create initial AI systems status records
        INSERT INTO ai_systems_status (
            video_id,
            system_id,
            system_name,
            status,
            progress,
            created_at
        )
        SELECT 
            NEW.video_id,
            system_config.system_id,
            system_config.system_name,
            'idle',
            0,
            NOW()
        FROM (VALUES
            ('intake', 'Intelligent Video Intake System'),
            ('clip_selection', 'Intelligent Clip Selector'),
            ('face_emotion', 'Face Emotion Intelligence System'),
            ('pattern_recognition', 'Synchronized Pattern Recognition'),
            ('audio_intelligence', 'Audio Intelligence System'),
            ('visual_learning', 'Visual Learning AI System'),
            ('quality_prediction', 'Quality Prediction System'),
            ('platform_intelligence', 'Platform Intelligence System'),
            ('viral_intelligence', 'Viral Intelligence System'),
            ('transcription', 'Contextual Transcription System'),
            ('sound_effect_impact', 'Sound Effect Impact Analyzer'),
            ('music_sync', 'Music Movement Sync System'),
            ('voice_pattern', 'Voice Pattern Analyzer'),
            ('audio_trend', 'Audio Trend Detection'),
            ('loop_point', 'Loop Point Detector'),
            ('brand_consistency', 'Brand Consistency Checker'),
            ('visual_appeal', 'Visual Appeal Optimizer'),
            ('color_analysis', 'Color Harmony Analyzer'),
            ('composition', 'Composition Analysis System'),
            ('lighting', 'Lighting Quality Assessor'),
            ('engagement_predictor', 'Engagement Prediction Engine'),
            ('emotion_matcher', 'Speech Emotion Matcher'),
            ('hook_detector', 'Hook Effectiveness Detector'),
            ('retention_analyzer', 'Retention Point Analyzer'),
            ('call_to_action', 'Call-to-Action Optimizer'),
            ('tiktok_optimizer', 'TikTok Format Optimizer'),
            ('youtube_optimizer', 'YouTube SEO Optimizer'),
            ('instagram_optimizer', 'Instagram Story Optimizer'),
            ('twitter_optimizer', 'Twitter Video Optimizer'),
            ('linkedin_optimizer', 'LinkedIn Professional Optimizer'),
            ('story_arc', 'Story Arc Detection System'),
            ('pacing_analyzer', 'Content Pacing Analyzer'),
            ('theme_detector', 'Theme & Topic Detector'),
            ('trend_alignment', 'Trend Alignment Checker'),
            ('authenticity', 'Authenticity Assessment'),
            ('video_quality', 'Video Quality Assessor'),
            ('compression', 'Compression Optimizer'),
            ('resolution', 'Resolution Enhancement'),
            ('frame_rate', 'Frame Rate Optimizer'),
            ('bitrate', 'Bitrate Analysis System'),
            ('sentiment_analysis', 'Sentiment Analysis Engine'),
            ('context_understanding', 'Context Understanding AI'),
            ('cultural_analysis', 'Cultural Relevance Analyzer'),
            ('demographic_targeting', 'Demographic Targeting AI'),
            ('competitor_analysis', 'Competitor Content Analyzer'),
            ('batch_coordinator', 'Batch Processing Coordinator'),
            ('resource_allocator', 'Resource Allocation Manager'),
            ('gpu_accelerator', 'GPU Video Accelerator'),
            ('cache_optimizer', 'Cache Optimization System'),
            ('load_balancer', 'AI Load Balancing System'),
            ('export_engine', 'Platform Export Engine'),
            ('thumbnail_generator', 'Thumbnail Generation AI')
        ) AS system_config(system_id, system_name);
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- =============================================
-- CREATE TRIGGERS
-- =============================================

-- Trigger for AI systems status changes
DROP TRIGGER IF EXISTS trigger_ai_system_status_update ON ai_systems_status;
CREATE TRIGGER trigger_ai_system_status_update
    AFTER INSERT OR UPDATE OR DELETE ON ai_systems_status
    FOR EACH ROW
    EXECUTE FUNCTION update_video_processing_status();

-- Trigger for AI system milestones
DROP TRIGGER IF EXISTS trigger_ai_system_milestone ON ai_systems_status;
CREATE TRIGGER trigger_ai_system_milestone
    BEFORE UPDATE ON ai_systems_status
    FOR EACH ROW
    EXECUTE FUNCTION handle_ai_system_milestone();

-- Trigger for real-time notifications
DROP TRIGGER IF EXISTS trigger_realtime_ai_systems ON ai_systems_status;
CREATE TRIGGER trigger_realtime_ai_systems
    AFTER INSERT OR UPDATE OR DELETE ON ai_systems_status
    FOR EACH ROW
    EXECUTE FUNCTION trigger_realtime_notification();

DROP TRIGGER IF EXISTS trigger_realtime_processing_status ON video_processing_status;
CREATE TRIGGER trigger_realtime_processing_status
    AFTER INSERT OR UPDATE OR DELETE ON video_processing_status
    FOR EACH ROW
    EXECUTE FUNCTION trigger_realtime_notification();

DROP TRIGGER IF EXISTS trigger_realtime_stages ON processing_stages;
CREATE TRIGGER trigger_realtime_stages
    AFTER INSERT OR UPDATE OR DELETE ON processing_stages
    FOR EACH ROW
    EXECUTE FUNCTION trigger_realtime_notification();

DROP TRIGGER IF EXISTS trigger_realtime_upload ON upload_tracking;
CREATE TRIGGER trigger_realtime_upload
    AFTER INSERT OR UPDATE OR DELETE ON upload_tracking
    FOR EACH ROW
    EXECUTE FUNCTION trigger_realtime_notification();

-- Trigger for processing queue management
DROP TRIGGER IF EXISTS trigger_processing_queue_management ON processing_queue;
CREATE TRIGGER trigger_processing_queue_management
    BEFORE INSERT OR UPDATE ON processing_queue
    FOR EACH ROW
    EXECUTE FUNCTION manage_processing_queue();

-- Trigger for upload completion
DROP TRIGGER IF EXISTS trigger_upload_completion ON upload_tracking;
CREATE TRIGGER trigger_upload_completion
    AFTER UPDATE ON upload_tracking
    FOR EACH ROW
    EXECUTE FUNCTION handle_upload_completion();

-- =============================================
-- INDEXES FOR PERFORMANCE
-- =============================================

-- Indexes for video_processing_status
CREATE INDEX IF NOT EXISTS idx_video_processing_status_video_id ON video_processing_status(video_id);
CREATE INDEX IF NOT EXISTS idx_video_processing_status_status ON video_processing_status(status);
CREATE INDEX IF NOT EXISTS idx_video_processing_status_updated_at ON video_processing_status(updated_at DESC);

-- Indexes for ai_systems_status
CREATE INDEX IF NOT EXISTS idx_ai_systems_status_video_id ON ai_systems_status(video_id);
CREATE INDEX IF NOT EXISTS idx_ai_systems_status_system_id ON ai_systems_status(system_id);
CREATE INDEX IF NOT EXISTS idx_ai_systems_status_status ON ai_systems_status(status);
CREATE INDEX IF NOT EXISTS idx_ai_systems_status_video_system ON ai_systems_status(video_id, system_id);
CREATE INDEX IF NOT EXISTS idx_ai_systems_status_last_updated ON ai_systems_status(last_updated DESC);

-- Indexes for processing_stages
CREATE INDEX IF NOT EXISTS idx_processing_stages_video_id ON processing_stages(video_id);
CREATE INDEX IF NOT EXISTS idx_processing_stages_stage_id ON processing_stages(stage_id);
CREATE INDEX IF NOT EXISTS idx_processing_stages_status ON processing_stages(status);
CREATE INDEX IF NOT EXISTS idx_processing_stages_order ON processing_stages(video_id, stage_order);

-- Indexes for realtime_events
CREATE INDEX IF NOT EXISTS idx_realtime_events_video_id ON realtime_events(video_id);
CREATE INDEX IF NOT EXISTS idx_realtime_events_event_type ON realtime_events(event_type);
CREATE INDEX IF NOT EXISTS idx_realtime_events_created_at ON realtime_events(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_realtime_events_processed ON realtime_events(processed) WHERE NOT processed;

-- Indexes for upload_tracking
CREATE INDEX IF NOT EXISTS idx_upload_tracking_video_id ON upload_tracking(video_id);
CREATE INDEX IF NOT EXISTS idx_upload_tracking_user_id ON upload_tracking(user_id);
CREATE INDEX IF NOT EXISTS idx_upload_tracking_status ON upload_tracking(status);
CREATE INDEX IF NOT EXISTS idx_upload_tracking_tracking_id ON upload_tracking(tracking_id);

-- Indexes for processing_queue
CREATE INDEX IF NOT EXISTS idx_processing_queue_video_id ON processing_queue(video_id);
CREATE INDEX IF NOT EXISTS idx_processing_queue_status ON processing_queue(status);
CREATE INDEX IF NOT EXISTS idx_processing_queue_priority ON processing_queue(priority DESC, created_at);
CREATE INDEX IF NOT EXISTS idx_processing_queue_created_at ON processing_queue(created_at);

-- Indexes for ai_systems_health
CREATE INDEX IF NOT EXISTS idx_ai_systems_health_system_id ON ai_systems_health(system_id);
CREATE INDEX IF NOT EXISTS idx_ai_systems_health_status ON ai_systems_health(status);
CREATE INDEX IF NOT EXISTS idx_ai_systems_health_last_check ON ai_systems_health(last_check DESC);

-- =============================================
-- ROW LEVEL SECURITY (RLS) POLICIES
-- =============================================

-- Enable RLS on all tables
ALTER TABLE video_processing_status ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_systems_status ENABLE ROW LEVEL SECURITY;
ALTER TABLE processing_stages ENABLE ROW LEVEL SECURITY;
ALTER TABLE realtime_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE upload_tracking ENABLE ROW LEVEL SECURITY;
ALTER TABLE processing_queue ENABLE ROW LEVEL SECURITY;

-- RLS Policies for video_processing_status
CREATE POLICY "Users can view their own video processing status" ON video_processing_status
    FOR SELECT USING (
        video_id IN (
            SELECT id FROM videos WHERE user_id = auth.uid()
            UNION
            SELECT v.id FROM videos v
            JOIN team_members tm ON v.team_id = tm.team_id
            WHERE tm.user_id = auth.uid()
        )
    );

-- RLS Policies for ai_systems_status
CREATE POLICY "Users can view AI status for their videos" ON ai_systems_status
    FOR SELECT USING (
        video_id IN (
            SELECT id FROM videos WHERE user_id = auth.uid()
            UNION
            SELECT v.id FROM videos v
            JOIN team_members tm ON v.team_id = tm.team_id
            WHERE tm.user_id = auth.uid()
        )
    );

-- RLS Policies for upload_tracking
CREATE POLICY "Users can view their own upload tracking" ON upload_tracking
    FOR ALL USING (user_id = auth.uid());

-- Service role bypass (for system operations)
CREATE POLICY "Service role has full access to processing status" ON video_processing_status
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role has full access to AI systems status" ON ai_systems_status
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role has full access to processing stages" ON processing_stages
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role has full access to realtime events" ON realtime_events
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role has full access to upload tracking" ON upload_tracking
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Service role has full access to processing queue" ON processing_queue
    FOR ALL USING (auth.role() = 'service_role');

-- =============================================
-- HELPER FUNCTIONS FOR REPORTING
-- =============================================

-- Function to get processing statistics
CREATE OR REPLACE FUNCTION get_processing_statistics(
    time_range INTERVAL DEFAULT '24 hours'::INTERVAL
)
RETURNS TABLE (
    total_videos_processed INTEGER,
    average_processing_time_ms BIGINT,
    success_rate NUMERIC,
    system_performance JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(*)::INTEGER as total_videos_processed,
        AVG(total_processing_time_ms)::BIGINT as average_processing_time_ms,
        (COUNT(*) FILTER (WHERE status = 'completed')::NUMERIC / COUNT(*)) * 100 as success_rate,
        jsonb_agg(
            jsonb_build_object(
                'stage', current_stage,
                'count', stage_count
            )
        ) as system_performance
    FROM (
        SELECT 
            status,
            current_stage,
            total_processing_time_ms,
            COUNT(*) OVER (PARTITION BY current_stage) as stage_count
        FROM video_processing_status 
        WHERE updated_at >= NOW() - time_range
    ) t;
END;
$$ LANGUAGE plpgsql;

-- Function to get AI system health summary
CREATE OR REPLACE FUNCTION get_ai_systems_health_summary()
RETURNS TABLE (
    total_systems INTEGER,
    healthy_systems INTEGER,
    degraded_systems INTEGER,
    unhealthy_systems INTEGER,
    average_response_time_ms NUMERIC,
    systems_needing_attention JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(*)::INTEGER as total_systems,
        COUNT(*) FILTER (WHERE status = 'healthy')::INTEGER as healthy_systems,
        COUNT(*) FILTER (WHERE status = 'degraded')::INTEGER as degraded_systems,
        COUNT(*) FILTER (WHERE status = 'unhealthy')::INTEGER as unhealthy_systems,
        AVG(response_time_ms) as average_response_time_ms,
        jsonb_agg(
            jsonb_build_object(
                'system_id', system_id,
                'system_name', system_name,
                'status', status,
                'last_check', last_check
            )
        ) FILTER (WHERE status != 'healthy') as systems_needing_attention
    FROM ai_systems_health;
END;
$$ LANGUAGE plpgsql;

-- =============================================
-- INITIAL DATA SETUP
-- =============================================

-- Insert initial AI system health records
INSERT INTO ai_systems_health (system_id, system_name, status, last_check)
VALUES
    ('intake', 'Intelligent Video Intake System', 'healthy', NOW()),
    ('clip_selection', 'Intelligent Clip Selector', 'healthy', NOW()),
    ('face_emotion', 'Face Emotion Intelligence System', 'healthy', NOW()),
    ('pattern_recognition', 'Synchronized Pattern Recognition', 'healthy', NOW()),
    ('audio_intelligence', 'Audio Intelligence System', 'healthy', NOW()),
    ('visual_learning', 'Visual Learning AI System', 'healthy', NOW()),
    ('quality_prediction', 'Quality Prediction System', 'healthy', NOW()),
    ('platform_intelligence', 'Platform Intelligence System', 'healthy', NOW()),
    ('viral_intelligence', 'Viral Intelligence System', 'healthy', NOW()),
    ('transcription', 'Contextual Transcription System', 'healthy', NOW()),
    ('sound_effect_impact', 'Sound Effect Impact Analyzer', 'healthy', NOW()),
    ('music_sync', 'Music Movement Sync System', 'healthy', NOW()),
    ('voice_pattern', 'Voice Pattern Analyzer', 'healthy', NOW()),
    ('audio_trend', 'Audio Trend Detection', 'healthy', NOW()),
    ('loop_point', 'Loop Point Detector', 'healthy', NOW()),
    ('brand_consistency', 'Brand Consistency Checker', 'healthy', NOW()),
    ('visual_appeal', 'Visual Appeal Optimizer', 'healthy', NOW()),
    ('color_analysis', 'Color Harmony Analyzer', 'healthy', NOW()),
    ('composition', 'Composition Analysis System', 'healthy', NOW()),
    ('lighting', 'Lighting Quality Assessor', 'healthy', NOW()),
    ('engagement_predictor', 'Engagement Prediction Engine', 'healthy', NOW()),
    ('emotion_matcher', 'Speech Emotion Matcher', 'healthy', NOW()),
    ('hook_detector', 'Hook Effectiveness Detector', 'healthy', NOW()),
    ('retention_analyzer', 'Retention Point Analyzer', 'healthy', NOW()),
    ('call_to_action', 'Call-to-Action Optimizer', 'healthy', NOW()),
    ('tiktok_optimizer', 'TikTok Format Optimizer', 'healthy', NOW()),
    ('youtube_optimizer', 'YouTube SEO Optimizer', 'healthy', NOW()),
    ('instagram_optimizer', 'Instagram Story Optimizer', 'healthy', NOW()),
    ('twitter_optimizer', 'Twitter Video Optimizer', 'healthy', NOW()),
    ('linkedin_optimizer', 'LinkedIn Professional Optimizer', 'healthy', NOW()),
    ('story_arc', 'Story Arc Detection System', 'healthy', NOW()),
    ('pacing_analyzer', 'Content Pacing Analyzer', 'healthy', NOW()),
    ('theme_detector', 'Theme & Topic Detector', 'healthy', NOW()),
    ('trend_alignment', 'Trend Alignment Checker', 'healthy', NOW()),
    ('authenticity', 'Authenticity Assessment', 'healthy', NOW()),
    ('video_quality', 'Video Quality Assessor', 'healthy', NOW()),
    ('compression', 'Compression Optimizer', 'healthy', NOW()),
    ('resolution', 'Resolution Enhancement', 'healthy', NOW()),
    ('frame_rate', 'Frame Rate Optimizer', 'healthy', NOW()),
    ('bitrate', 'Bitrate Analysis System', 'healthy', NOW()),
    ('sentiment_analysis', 'Sentiment Analysis Engine', 'healthy', NOW()),
    ('context_understanding', 'Context Understanding AI', 'healthy', NOW()),
    ('cultural_analysis', 'Cultural Relevance Analyzer', 'healthy', NOW()),
    ('demographic_targeting', 'Demographic Targeting AI', 'healthy', NOW()),
    ('competitor_analysis', 'Competitor Content Analyzer', 'healthy', NOW()),
    ('batch_coordinator', 'Batch Processing Coordinator', 'healthy', NOW()),
    ('resource_allocator', 'Resource Allocation Manager', 'healthy', NOW()),
    ('gpu_accelerator', 'GPU Video Accelerator', 'healthy', NOW()),
    ('cache_optimizer', 'Cache Optimization System', 'healthy', NOW()),
    ('load_balancer', 'AI Load Balancing System', 'healthy', NOW()),
    ('export_engine', 'Platform Export Engine', 'healthy', NOW()),
    ('thumbnail_generator', 'Thumbnail Generation AI', 'healthy', NOW())
ON CONFLICT (system_id) DO NOTHING;

-- Enable realtime for relevant tables
ALTER PUBLICATION supabase_realtime ADD TABLE video_processing_status;
ALTER PUBLICATION supabase_realtime ADD TABLE ai_systems_status;
ALTER PUBLICATION supabase_realtime ADD TABLE processing_stages;
ALTER PUBLICATION supabase_realtime ADD TABLE realtime_events;
ALTER PUBLICATION supabase_realtime ADD TABLE upload_tracking;