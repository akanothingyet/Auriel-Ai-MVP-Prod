-- Install Video Workflow Collections and Features
-- Run this script to add the SOP workflow components to your existing Directus setup

\echo 'Installing Video Workflow Collections...'

-- First apply the clips workflow collections
\i 'C:/Users/Tony/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp/directus/schema/phase2/07_clips_workflow_collections.sql'

-- Create additional helpful views and functions
CREATE OR REPLACE VIEW clips_dashboard AS
SELECT 
    vc.id,
    vc.video_id,
    v.title as video_title,
    v.original_filename,
    vc.title as clip_title,
    vc.start_time,
    vc.end_time,
    vc.duration,
    vc.viral_score,
    vc.tiktok_score,
    vc.youtube_score,
    vc.instagram_score,
    vc.status,
    vc.user_rating,
    vc.created_at
FROM video_clips vc
JOIN videos v ON vc.video_id = v.id
ORDER BY vc.viral_score DESC, vc.created_at DESC;

-- Create a function to get processing statistics
CREATE OR REPLACE FUNCTION get_processing_stats()
RETURNS TABLE (
    total_videos INTEGER,
    videos_processing INTEGER,
    videos_completed INTEGER,
    total_clips_generated INTEGER,
    avg_viral_score DECIMAL(5,3),
    top_viral_score DECIMAL(5,3)
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        (SELECT COUNT(*)::INTEGER FROM videos) as total_videos,
        (SELECT COUNT(*)::INTEGER FROM video_processing_jobs WHERE status = 'processing') as videos_processing,
        (SELECT COUNT(*)::INTEGER FROM video_processing_jobs WHERE status = 'completed') as videos_completed,
        (SELECT COUNT(*)::INTEGER FROM video_clips) as total_clips_generated,
        (SELECT AVG(viral_score) FROM video_clips WHERE viral_score IS NOT NULL) as avg_viral_score,
        (SELECT MAX(viral_score) FROM video_clips WHERE viral_score IS NOT NULL) as top_viral_score;
END;
$$ LANGUAGE plpgsql;

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_videos_created_at ON videos(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_video_clips_viral_score_desc ON video_clips(viral_score DESC);
CREATE INDEX IF NOT EXISTS idx_video_clips_platform_scores ON video_clips(tiktok_score, youtube_score, instagram_score);
CREATE INDEX IF NOT EXISTS idx_video_processing_jobs_status_created ON video_processing_jobs(status, created_at DESC);

-- Insert sample data for testing (optional)
-- Uncomment the following lines if you want sample data

/*
-- Insert a sample video for testing
INSERT INTO videos (title, description, original_filename, storage_path, file_size_mb, upload_status, status)
VALUES 
    ('Sample Video 1', 'Test video for workflow', 'sample1.mp4', '/uploads/sample1.mp4', 15.5, 'uploaded', 'uploaded'),
    ('Sample Video 2', 'Another test video', 'sample2.mp4', '/uploads/sample2.mp4', 22.3, 'uploaded', 'processing_complete')
ON CONFLICT DO NOTHING;

-- Insert sample clips
INSERT INTO video_clips (video_id, title, start_time, end_time, duration, viral_score, tiktok_score, youtube_score, instagram_score, status)
SELECT 
    v.id,
    'Clip ' || generate_series(1, 3),
    (generate_series(1, 3) - 1) * 30.0,
    generate_series(1, 3) * 30.0,
    30.0,
    0.7 + random() * 0.3,
    0.6 + random() * 0.4,
    0.5 + random() * 0.5,
    0.6 + random() * 0.4,
    'generated'
FROM videos v
WHERE v.title = 'Sample Video 2'
ON CONFLICT DO NOTHING;
*/

-- Grant necessary permissions
-- Note: Adjust these based on your Directus role setup
-- GRANT ALL PRIVILEGES ON video_clips TO directus_user;
-- GRANT ALL PRIVILEGES ON video_processing_jobs TO directus_user;
-- GRANT ALL PRIVILEGES ON ai_systems_registry TO directus_user;
-- GRANT ALL PRIVILEGES ON system_processing_logs TO directus_user;

\echo 'Video Workflow Collections installed successfully!'
\echo 'Next steps:'
\echo '1. Restart Directus to load new extensions'
\echo '2. Go to Settings > Roles & Permissions to configure access'
\echo '3. Navigate to the Video Workflow module to start using the SOP'