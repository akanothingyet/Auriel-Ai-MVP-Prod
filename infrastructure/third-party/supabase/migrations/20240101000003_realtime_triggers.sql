-- Real-time triggers for Auriel AI Platform
-- Migration: 20240101000003_realtime_triggers.sql

-- Enable realtime for key tables
ALTER PUBLICATION supabase_realtime ADD TABLE videos;
ALTER PUBLICATION supabase_realtime ADD TABLE processing_queue;
ALTER PUBLICATION supabase_realtime ADD TABLE analysis_results;
ALTER PUBLICATION supabase_realtime ADD TABLE video_clips;
ALTER PUBLICATION supabase_realtime ADD TABLE export_jobs;
ALTER PUBLICATION supabase_realtime ADD TABLE video_comments;
ALTER PUBLICATION supabase_realtime ADD TABLE system_metrics;

-- Function to notify processing status changes
CREATE OR REPLACE FUNCTION notify_processing_status_change()
RETURNS TRIGGER AS $$
DECLARE
    payload JSON;
BEGIN
    -- Create notification payload
    payload = json_build_object(
        'event_type', 'processing_status_change',
        'video_id', NEW.video_id,
        'task_type', NEW.task_type,
        'old_status', OLD.status,
        'new_status', NEW.status,
        'progress', CASE 
            WHEN NEW.status = 'completed' THEN 100
            WHEN NEW.status = 'in_progress' THEN 50
            WHEN NEW.status = 'failed' THEN 0
            ELSE 0
        END,
        'error_message', NEW.error_message,
        'processing_time_ms', NEW.processing_time_ms,
        'timestamp', NOW()
    );

    -- Send notification
    PERFORM pg_notify('processing_updates', payload::text);
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for processing queue status changes
CREATE TRIGGER processing_status_change_trigger
    AFTER UPDATE OF status ON processing_queue
    FOR EACH ROW
    WHEN (OLD.status IS DISTINCT FROM NEW.status)
    EXECUTE FUNCTION notify_processing_status_change();

-- Function to notify video upload completion
CREATE OR REPLACE FUNCTION notify_video_upload_complete()
RETURNS TRIGGER AS $$
DECLARE
    payload JSON;
BEGIN
    IF NEW.processing_status = 'completed' AND OLD.processing_status != 'completed' THEN
        payload = json_build_object(
            'event_type', 'video_processing_complete',
            'video_id', NEW.id,
            'title', NEW.title,
            'team_id', NEW.team_id,
            'duration', NEW.duration,
            'uploaded_by', NEW.uploaded_by,
            'timestamp', NOW()
        );

        PERFORM pg_notify('video_updates', payload::text);
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for video processing completion
CREATE TRIGGER video_processing_complete_trigger
    AFTER UPDATE OF processing_status ON videos
    FOR EACH ROW
    EXECUTE FUNCTION notify_video_upload_complete();

-- Function to notify new analysis results
CREATE OR REPLACE FUNCTION notify_analysis_complete()
RETURNS TRIGGER AS $$
DECLARE
    payload JSON;
    video_info RECORD;
BEGIN
    -- Get video information
    SELECT team_id, title, uploaded_by 
    INTO video_info 
    FROM videos 
    WHERE id = NEW.video_id;

    payload = json_build_object(
        'event_type', 'analysis_complete',
        'video_id', NEW.video_id,
        'analysis_type', NEW.analysis_type,
        'model_version', NEW.model_version,
        'confidence_score', NEW.confidence_score,
        'team_id', video_info.team_id,
        'video_title', video_info.title,
        'uploaded_by', video_info.uploaded_by,
        'processing_time_ms', NEW.processing_time_ms,
        'timestamp', NOW()
    );

    PERFORM pg_notify('analysis_updates', payload::text);
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for new analysis results
CREATE TRIGGER analysis_complete_trigger
    AFTER INSERT ON analysis_results
    FOR EACH ROW
    EXECUTE FUNCTION notify_analysis_complete();

-- Function to notify clip generation
CREATE OR REPLACE FUNCTION notify_clip_generated()
RETURNS TRIGGER AS $$
DECLARE
    payload JSON;
BEGIN
    payload = json_build_object(
        'event_type', 'clip_generated',
        'clip_id', NEW.id,
        'video_id', NEW.video_id,
        'title', NEW.title,
        'start_time', NEW.start_time,
        'end_time', NEW.end_time,
        'ai_generated', NEW.ai_generated,
        'viral_score', NEW.viral_score,
        'team_id', NEW.team_id,
        'created_by', NEW.created_by,
        'timestamp', NOW()
    );

    PERFORM pg_notify('clip_updates', payload::text);
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for new clips
CREATE TRIGGER clip_generated_trigger
    AFTER INSERT ON video_clips
    FOR EACH ROW
    EXECUTE FUNCTION notify_clip_generated();

-- Function to notify export status changes
CREATE OR REPLACE FUNCTION notify_export_status_change()
RETURNS TRIGGER AS $$
DECLARE
    payload JSON;
    video_info RECORD;
BEGIN
    -- Get video information
    SELECT team_id, title 
    INTO video_info 
    FROM videos 
    WHERE id = NEW.video_id;

    payload = json_build_object(
        'event_type', 'export_status_change',
        'export_id', NEW.id,
        'video_id', NEW.video_id,
        'clip_id', NEW.clip_id,
        'platform', NEW.platform,
        'old_status', OLD.status,
        'new_status', NEW.status,
        'published_url', NEW.published_url,
        'team_id', video_info.team_id,
        'video_title', video_info.title,
        'created_by', NEW.created_by,
        'error_message', NEW.error_message,
        'timestamp', NOW()
    );

    PERFORM pg_notify('export_updates', payload::text);
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for export status changes
CREATE TRIGGER export_status_change_trigger
    AFTER UPDATE OF status ON export_jobs
    FOR EACH ROW
    WHEN (OLD.status IS DISTINCT FROM NEW.status)
    EXECUTE FUNCTION notify_export_status_change();

-- Function to notify new comments
CREATE OR REPLACE FUNCTION notify_new_comment()
RETURNS TRIGGER AS $$
DECLARE
    payload JSON;
BEGIN
    payload = json_build_object(
        'event_type', 'new_comment',
        'comment_id', NEW.id,
        'video_id', NEW.video_id,
        'clip_id', NEW.clip_id,
        'parent_id', NEW.parent_id,
        'content', NEW.content,
        'timestamp_reference', NEW.timestamp_reference,
        'team_id', NEW.team_id,
        'created_by', NEW.created_by,
        'timestamp', NOW()
    );

    PERFORM pg_notify('comment_updates', payload::text);
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for new comments
CREATE TRIGGER new_comment_trigger
    AFTER INSERT ON video_comments
    FOR EACH ROW
    EXECUTE FUNCTION notify_new_comment();

-- Function to notify system metrics updates
CREATE OR REPLACE FUNCTION notify_system_metrics()
RETURNS TRIGGER AS $$
DECLARE
    payload JSON;
BEGIN
    -- Only notify for critical metrics
    IF NEW.metric_type IN ('error', 'performance_degradation', 'capacity_warning') THEN
        payload = json_build_object(
            'event_type', 'system_alert',
            'metric_type', NEW.metric_type,
            'metric_name', NEW.metric_name,
            'metric_value', NEW.metric_value,
            'service_name', NEW.service_name,
            'metadata', NEW.metadata,
            'timestamp', NOW()
        );

        PERFORM pg_notify('system_alerts', payload::text);
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for critical system metrics
CREATE TRIGGER system_metrics_trigger
    AFTER INSERT ON system_metrics
    FOR EACH ROW
    EXECUTE FUNCTION notify_system_metrics();

-- Function to calculate and update AI processing progress
CREATE OR REPLACE FUNCTION calculate_ai_processing_progress(video_uuid UUID)
RETURNS INTEGER AS $$
DECLARE
    total_ai_systems INTEGER := 52;
    completed_analyses INTEGER;
    progress_percentage INTEGER;
BEGIN
    -- Count completed analysis results for this video
    SELECT COUNT(DISTINCT analysis_type)
    INTO completed_analyses
    FROM analysis_results
    WHERE video_id = video_uuid;

    -- Calculate progress percentage
    progress_percentage := ROUND((completed_analyses::FLOAT / total_ai_systems::FLOAT) * 100);
    
    RETURN LEAST(progress_percentage, 100);
END;
$$ LANGUAGE plpgsql;

-- Function to update video processing status based on AI completion
CREATE OR REPLACE FUNCTION update_video_ai_progress()
RETURNS TRIGGER AS $$
DECLARE
    current_progress INTEGER;
    video_record RECORD;
BEGIN
    -- Calculate current AI processing progress
    current_progress := calculate_ai_processing_progress(NEW.video_id);
    
    -- Get video info
    SELECT * INTO video_record FROM videos WHERE id = NEW.video_id;
    
    -- Update video metadata with progress
    UPDATE videos 
    SET metadata = COALESCE(metadata, '{}'::jsonb) || jsonb_build_object(
        'ai_processing_progress', current_progress,
        'last_analysis_update', NOW()
    )
    WHERE id = NEW.video_id;
    
    -- If all AI systems have completed, mark video as completed
    IF current_progress >= 100 AND video_record.processing_status = 'processing' THEN
        UPDATE videos 
        SET processing_status = 'completed'
        WHERE id = NEW.video_id;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update video AI progress
CREATE TRIGGER update_ai_progress_trigger
    AFTER INSERT ON analysis_results
    FOR EACH ROW
    EXECUTE FUNCTION update_video_ai_progress();