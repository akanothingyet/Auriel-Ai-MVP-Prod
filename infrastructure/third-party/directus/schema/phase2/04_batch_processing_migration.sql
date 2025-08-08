-- Phase 2.5: Batch Processing Migration Script
-- Safe migration that adds batch processing capabilities without breaking existing data
-- Compatible with existing Phase 2 collections and Directus configuration

-- Check if we're running on the correct database
DO $$
BEGIN
    -- Verify we have required Phase 2 tables
    IF NOT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'videos') THEN
        RAISE EXCEPTION 'Required table "videos" not found. Please run Phase 2 migrations first.';
    END IF;
    
    RAISE NOTICE 'Starting Batch Processing Extensions Migration...';
END $$;

-- Step 1: Create new collections from batch processing extensions
-- This will run the main batch processing schema
\i 03_batch_processing_extensions.sql

-- Step 2: Add batch processing fields to existing videos table (non-breaking)
DO $$
BEGIN
    -- Add batch-related fields to existing videos table if they don't exist
    IF NOT EXISTS (SELECT FROM information_schema.columns 
                   WHERE table_name = 'videos' AND column_name = 'batch_job_id') THEN
        ALTER TABLE videos ADD COLUMN batch_job_id UUID REFERENCES batch_processing_jobs(id) ON DELETE SET NULL;
        CREATE INDEX idx_videos_batch_job ON videos(batch_job_id);
        RAISE NOTICE 'Added batch_job_id to videos table';
    END IF;
    
    IF NOT EXISTS (SELECT FROM information_schema.columns 
                   WHERE table_name = 'videos' AND column_name = 'batch_processing_status') THEN
        ALTER TABLE videos ADD COLUMN batch_processing_status VARCHAR(50) DEFAULT 'not_batched';
        CREATE INDEX idx_videos_batch_status ON videos(batch_processing_status);
        RAISE NOTICE 'Added batch_processing_status to videos table';
    END IF;
    
    IF NOT EXISTS (SELECT FROM information_schema.columns 
                   WHERE table_name = 'videos' AND column_name = 'batch_processing_order') THEN
        ALTER TABLE videos ADD COLUMN batch_processing_order INTEGER;
        RAISE NOTICE 'Added batch_processing_order to videos table';
    END IF;
    
    IF NOT EXISTS (SELECT FROM information_schema.columns 
                   WHERE table_name = 'videos' AND column_name = 'viral_score') THEN
        ALTER TABLE videos ADD COLUMN viral_score DECIMAL(3,2);
        CREATE INDEX idx_videos_viral_score ON videos(viral_score);
        RAISE NOTICE 'Added viral_score to videos table';
    END IF;
    
    IF NOT EXISTS (SELECT FROM information_schema.columns 
                   WHERE table_name = 'videos' AND column_name = 'clips_generated') THEN
        ALTER TABLE videos ADD COLUMN clips_generated INTEGER DEFAULT 0;
        RAISE NOTICE 'Added clips_generated to videos table';
    END IF;
END $$;

-- Step 3: Extend existing jobs table for batch compatibility (if it exists)
DO $$
BEGIN
    IF EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'jobs') THEN
        -- Add batch processing fields to existing jobs table
        IF NOT EXISTS (SELECT FROM information_schema.columns 
                       WHERE table_name = 'jobs' AND column_name = 'batch_job_id') THEN
            ALTER TABLE jobs ADD COLUMN batch_job_id UUID REFERENCES batch_processing_jobs(id) ON DELETE CASCADE;
            CREATE INDEX idx_jobs_batch_job ON jobs(batch_job_id);
            RAISE NOTICE 'Added batch_job_id to jobs table';
        END IF;
        
        IF NOT EXISTS (SELECT FROM information_schema.columns 
                       WHERE table_name = 'jobs' AND column_name = 'is_batch_job') THEN
            ALTER TABLE jobs ADD COLUMN is_batch_job BOOLEAN DEFAULT false;
            CREATE INDEX idx_jobs_is_batch ON jobs(is_batch_job);
            RAISE NOTICE 'Added is_batch_job to jobs table';
        END IF;
        
        IF NOT EXISTS (SELECT FROM information_schema.columns 
                       WHERE table_name = 'jobs' AND column_name = 'concurrent_processing') THEN
            ALTER TABLE jobs ADD COLUMN concurrent_processing BOOLEAN DEFAULT false;
            RAISE NOTICE 'Added concurrent_processing to jobs table';
        END IF;
    END IF;
END $$;

-- Step 4: Create helper functions for batch operations
CREATE OR REPLACE FUNCTION create_batch_job(
    p_batch_name VARCHAR(255),
    p_video_ids UUID[],
    p_ai_systems_config JSONB DEFAULT '{}',
    p_created_by_user INTEGER DEFAULT NULL
) RETURNS UUID AS $$
DECLARE
    v_batch_id UUID;
    v_video_id UUID;
    v_order_counter INTEGER := 1;
    v_video_job_id UUID;
BEGIN
    -- Create the batch job
    INSERT INTO batch_processing_jobs (
        batch_name,
        total_videos,
        ai_systems_enabled,
        created_by_user,
        batch_status
    ) VALUES (
        p_batch_name,
        array_length(p_video_ids, 1),
        p_ai_systems_config,
        p_created_by_user,
        'queued'
    ) RETURNING id INTO v_batch_id;
    
    -- Create individual video processing jobs
    FOREACH v_video_id IN ARRAY p_video_ids LOOP
        INSERT INTO video_processing_jobs (
            batch_job_id,
            video_id,
            processing_order,
            job_name,
            ai_systems_config,
            job_status
        ) 
        SELECT 
            v_batch_id,
            v_video_id,
            v_order_counter,
            'Batch Process: ' || COALESCE(v.title, 'Video ' || v_video_id),
            p_ai_systems_config,
            'queued'
        FROM videos v WHERE v.id = v_video_id
        RETURNING id INTO v_video_job_id;
        
        -- Update video table with batch information
        UPDATE videos 
        SET 
            batch_job_id = v_batch_id,
            batch_processing_status = 'queued',
            batch_processing_order = v_order_counter
        WHERE id = v_video_id;
        
        v_order_counter := v_order_counter + 1;
    END LOOP;
    
    RETURN v_batch_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION update_batch_progress(
    p_batch_id UUID,
    p_video_job_id UUID DEFAULT NULL,
    p_event_type VARCHAR(50) DEFAULT 'progress_update',
    p_progress_percent DECIMAL(5,2) DEFAULT NULL
) RETURNS VOID AS $$
DECLARE
    v_total_videos INTEGER;
    v_completed_videos INTEGER;
    v_failed_videos INTEGER;
    v_batch_progress DECIMAL(5,2);
BEGIN
    -- Calculate batch progress
    SELECT 
        bpj.total_videos,
        COUNT(CASE WHEN vpj.job_status = 'completed' THEN 1 END),
        COUNT(CASE WHEN vpj.job_status = 'failed' THEN 1 END)
    INTO v_total_videos, v_completed_videos, v_failed_videos
    FROM batch_processing_jobs bpj
    LEFT JOIN video_processing_jobs vpj ON bpj.id = vpj.batch_job_id
    WHERE bpj.id = p_batch_id
    GROUP BY bpj.total_videos;
    
    -- Calculate overall progress
    v_batch_progress := CASE 
        WHEN v_total_videos = 0 THEN 0
        ELSE (v_completed_videos::DECIMAL / v_total_videos::DECIMAL) * 100
    END;
    
    -- Update batch job
    UPDATE batch_processing_jobs 
    SET 
        processed_videos = v_completed_videos,
        failed_videos = v_failed_videos,
        current_progress_percent = v_batch_progress,
        batch_status = CASE 
            WHEN v_completed_videos + v_failed_videos = v_total_videos THEN 'completed'
            WHEN v_completed_videos + v_failed_videos > 0 THEN 'processing'
            ELSE batch_status
        END,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = p_batch_id;
    
    -- Insert progress tracking record
    INSERT INTO batch_progress_tracking (
        batch_job_id,
        video_job_id,
        event_type,
        progress_percent,
        videos_remaining,
        event_message
    ) VALUES (
        p_batch_id,
        p_video_job_id,
        p_event_type,
        COALESCE(p_progress_percent, v_batch_progress),
        v_total_videos - v_completed_videos - v_failed_videos,
        format('Batch progress: %s/%s videos completed', v_completed_videos, v_total_videos)
    );
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION get_next_batch_video_job(
    p_concurrent_limit INTEGER DEFAULT 3
) RETURNS TABLE (
    job_id UUID,
    batch_id UUID,
    video_id UUID,
    job_name VARCHAR(255)
) AS $$
BEGIN
    RETURN QUERY
    WITH running_jobs AS (
        SELECT vpj.batch_job_id, COUNT(*) as running_count
        FROM video_processing_jobs vpj
        WHERE vpj.job_status = 'processing'
        GROUP BY vpj.batch_job_id
    )
    SELECT 
        vpj.id,
        vpj.batch_job_id,
        vpj.video_id,
        vpj.job_name
    FROM video_processing_jobs vpj
    JOIN batch_processing_jobs bpj ON vpj.batch_job_id = bpj.id
    LEFT JOIN running_jobs rj ON vpj.batch_job_id = rj.batch_id
    WHERE 
        vpj.job_status = 'queued'
        AND bpj.batch_status IN ('queued', 'processing')
        AND COALESCE(rj.running_count, 0) < LEAST(p_concurrent_limit, bpj.concurrent_limit)
    ORDER BY 
        bpj.batch_priority DESC,
        vpj.processing_order ASC
    LIMIT 1;
END;
$$ LANGUAGE plpgsql;

-- Step 5: Create trigger for automatic progress updates
CREATE OR REPLACE FUNCTION trigger_update_batch_progress()
RETURNS TRIGGER AS $$
BEGIN
    -- Update batch progress when video job status changes
    IF OLD.job_status IS DISTINCT FROM NEW.job_status THEN
        PERFORM update_batch_progress(
            NEW.batch_job_id,
            NEW.id,
            CASE NEW.job_status
                WHEN 'processing' THEN 'video_started'
                WHEN 'completed' THEN 'video_completed'
                WHEN 'failed' THEN 'video_failed'
                ELSE 'status_changed'
            END
        );
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER video_processing_jobs_progress_trigger
    AFTER UPDATE ON video_processing_jobs
    FOR EACH ROW
    EXECUTE FUNCTION trigger_update_batch_progress();

-- Step 6: Insert sample data for testing (optional)
DO $$
BEGIN
    -- Only insert sample data if tables are empty
    IF NOT EXISTS (SELECT 1 FROM batch_processing_jobs LIMIT 1) THEN
        INSERT INTO batch_processing_jobs (
            batch_name,
            batch_description,
            total_videos,
            ai_systems_enabled,
            batch_status
        ) VALUES (
            'Sample Batch Job',
            'Example batch processing job for testing',
            0,
            '{"face_detection": true, "viral_analysis": true, "audio_intelligence": true}',
            'queued'
        );
        
        RAISE NOTICE 'Inserted sample batch processing job';
    END IF;
END $$;

-- Step 7: Create migration verification
CREATE OR REPLACE FUNCTION verify_batch_processing_migration()
RETURNS TABLE (
    check_name TEXT,
    status TEXT,
    details TEXT
) AS $$
BEGIN
    -- Check if all tables exist
    RETURN QUERY
    SELECT 
        'Table Existence'::TEXT,
        CASE WHEN COUNT(*) = 4 THEN 'PASS' ELSE 'FAIL' END::TEXT,
        format('Found %s/4 required tables', COUNT(*))::TEXT
    FROM information_schema.tables 
    WHERE table_name IN ('batch_processing_jobs', 'video_processing_jobs', 'batch_progress_tracking', 'batch_export_results');
    
    -- Check if indexes exist
    RETURN QUERY
    SELECT 
        'Index Creation'::TEXT,
        CASE WHEN COUNT(*) >= 10 THEN 'PASS' ELSE 'FAIL' END::TEXT,
        format('Found %s indexes on batch processing tables', COUNT(*))::TEXT
    FROM pg_indexes 
    WHERE tablename LIKE '%batch%' OR tablename LIKE '%video_processing_jobs%';
    
    -- Check if functions exist
    RETURN QUERY
    SELECT 
        'Helper Functions'::TEXT,
        CASE WHEN COUNT(*) >= 3 THEN 'PASS' ELSE 'FAIL' END::TEXT,
        format('Found %s/3 required functions', COUNT(*))::TEXT
    FROM pg_proc 
    WHERE proname IN ('create_batch_job', 'update_batch_progress', 'get_next_batch_video_job');
    
    -- Check if triggers exist
    RETURN QUERY
    SELECT 
        'Triggers'::TEXT,
        CASE WHEN COUNT(*) >= 1 THEN 'PASS' ELSE 'FAIL' END::TEXT,
        format('Found %s batch processing triggers', COUNT(*))::TEXT
    FROM pg_trigger 
    WHERE tgname LIKE '%batch%progress%';
    
    -- Check if views exist
    RETURN QUERY
    SELECT 
        'Views'::TEXT,
        CASE WHEN COUNT(*) >= 2 THEN 'PASS' ELSE 'FAIL' END::TEXT,
        format('Found %s/2 required views', COUNT(*))::TEXT
    FROM pg_views 
    WHERE viewname IN ('batch_processing_summary', 'active_video_jobs');
END;
$$ LANGUAGE plpgsql;

-- Final notification
DO $$
BEGIN
    RAISE NOTICE '=== Batch Processing Migration Complete ===';
    RAISE NOTICE 'Run "SELECT * FROM verify_batch_processing_migration();" to verify installation';
    RAISE NOTICE 'New collections available:';
    RAISE NOTICE '  - batch_processing_jobs: Master batch tracking';
    RAISE NOTICE '  - video_processing_jobs: Individual video jobs';
    RAISE NOTICE '  - batch_progress_tracking: Real-time progress';
    RAISE NOTICE '  - batch_export_results: Export tracking';
    RAISE NOTICE 'Helper functions available:';
    RAISE NOTICE '  - create_batch_job(): Create new batch operations';
    RAISE NOTICE '  - update_batch_progress(): Update progress tracking';
    RAISE NOTICE '  - get_next_batch_video_job(): Get next job to process';
    RAISE NOTICE '==============================================';
END $$;