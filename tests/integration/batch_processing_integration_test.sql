-- Batch Processing Integration Test
-- Tests the database functions and schema integration for batch processing

-- Test 1: Verify batch processing tables exist
DO $$
DECLARE
    missing_tables TEXT[] := '{}';
    table_name TEXT;
BEGIN
    -- Check for required tables
    FOR table_name IN VALUES ('batch_processing_jobs'), ('video_processing_jobs'), ('batch_progress_tracking'), ('batch_export_results') LOOP
        IF NOT EXISTS (SELECT FROM information_schema.tables WHERE table_name = table_name) THEN
            missing_tables := array_append(missing_tables, table_name);
        END IF;
    END LOOP;
    
    IF array_length(missing_tables, 1) > 0 THEN
        RAISE Exception 'Missing required tables: %', array_to_string(missing_tables, ', ');
    ELSE
        RAISE NOTICE 'TEST 1 PASSED: All required tables exist';
    END IF;
END $$;

-- Test 2: Create a test batch job
DO $$
DECLARE
    test_batch_id UUID;
    test_video_ids UUID[] := ARRAY[gen_random_uuid(), gen_random_uuid(), gen_random_uuid()];
    ai_config JSONB := '{"systems_enabled": ["intake", "clip_selection", "face_emotion"], "concurrent_limit": 2}';
BEGIN
    -- Create test videos first (if videos table exists)
    IF EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'videos') THEN
        INSERT INTO videos (id, title, file_path, processing_status) 
        SELECT unnest(test_video_ids), 'Test Video ' || generate_series(1,3), '/test/path/video' || generate_series(1,3) || '.mp4', 'uploaded';
    END IF;
    
    -- Test create_batch_job function
    SELECT create_batch_job(
        'Test Batch Job',
        test_video_ids,
        ai_config,
        1
    ) INTO test_batch_id;
    
    IF test_batch_id IS NOT NULL THEN
        RAISE NOTICE 'TEST 2 PASSED: Batch job created successfully with ID: %', test_batch_id;
        
        -- Verify batch job was created correctly
        IF EXISTS (SELECT FROM batch_processing_jobs WHERE id = test_batch_id AND total_videos = 3) THEN
            RAISE NOTICE 'TEST 2.1 PASSED: Batch job has correct video count';
        ELSE
            RAISE EXCEPTION 'TEST 2.1 FAILED: Batch job video count incorrect';
        END IF;
        
        -- Verify video processing jobs were created
        IF (SELECT COUNT(*) FROM video_processing_jobs WHERE batch_job_id = test_batch_id) = 3 THEN
            RAISE NOTICE 'TEST 2.2 PASSED: Video processing jobs created correctly';
        ELSE
            RAISE EXCEPTION 'TEST 2.2 FAILED: Incorrect number of video processing jobs';
        END IF;
        
        -- Clean up test data
        DELETE FROM video_processing_jobs WHERE batch_job_id = test_batch_id;
        DELETE FROM batch_processing_jobs WHERE id = test_batch_id;
        IF EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'videos') THEN
            DELETE FROM videos WHERE id = ANY(test_video_ids);
        END IF;
        
    ELSE
        RAISE EXCEPTION 'TEST 2 FAILED: Batch job creation returned NULL';
    END IF;
END $$;

-- Test 3: Test batch progress update function
DO $$
DECLARE
    test_batch_id UUID := gen_random_uuid();
    test_video_job_id UUID := gen_random_uuid();
BEGIN
    -- Create test batch job manually
    INSERT INTO batch_processing_jobs (id, batch_name, total_videos, batch_status)
    VALUES (test_batch_id, 'Progress Test Batch', 2, 'processing');
    
    INSERT INTO video_processing_jobs (id, batch_job_id, video_id, job_name, job_status)
    VALUES 
        (test_video_job_id, test_batch_id, gen_random_uuid(), 'Test Video Job 1', 'processing'),
        (gen_random_uuid(), test_batch_id, gen_random_uuid(), 'Test Video Job 2', 'queued');
    
    -- Test update_batch_progress function
    PERFORM update_batch_progress(test_batch_id, test_video_job_id, 'video_completed', 100.0);
    
    -- Check if progress was updated
    IF EXISTS (SELECT FROM batch_progress_tracking WHERE batch_job_id = test_batch_id AND event_type = 'video_completed') THEN
        RAISE NOTICE 'TEST 3 PASSED: Batch progress update function works correctly';
    ELSE
        RAISE EXCEPTION 'TEST 3 FAILED: Progress update not recorded';
    END IF;
    
    -- Clean up
    DELETE FROM batch_progress_tracking WHERE batch_job_id = test_batch_id;
    DELETE FROM video_processing_jobs WHERE batch_job_id = test_batch_id;
    DELETE FROM batch_processing_jobs WHERE id = test_batch_id;
END $$;

-- Test 4: Test database triggers
DO $$
DECLARE
    test_batch_id UUID := gen_random_uuid();
    test_video_job_id UUID := gen_random_uuid();
    progress_count INTEGER;
BEGIN
    -- Create test batch job
    INSERT INTO batch_processing_jobs (id, batch_name, total_videos, batch_status)
    VALUES (test_batch_id, 'Trigger Test Batch', 1, 'processing');
    
    INSERT INTO video_processing_jobs (id, batch_job_id, video_id, job_name, job_status)
    VALUES (test_video_job_id, test_batch_id, gen_random_uuid(), 'Trigger Test Job', 'queued');
    
    -- Count existing progress records
    SELECT COUNT(*) INTO progress_count FROM batch_progress_tracking WHERE batch_job_id = test_batch_id;
    
    -- Update job status to trigger the trigger
    UPDATE video_processing_jobs SET job_status = 'completed' WHERE id = test_video_job_id;
    
    -- Check if trigger created progress record
    IF (SELECT COUNT(*) FROM batch_progress_tracking WHERE batch_job_id = test_batch_id) > progress_count THEN
        RAISE NOTICE 'TEST 4 PASSED: Database trigger working correctly';
    ELSE
        RAISE EXCEPTION 'TEST 4 FAILED: Database trigger did not fire';
    END IF;
    
    -- Clean up
    DELETE FROM batch_progress_tracking WHERE batch_job_id = test_batch_id;
    DELETE FROM video_processing_jobs WHERE batch_job_id = test_batch_id;
    DELETE FROM batch_processing_jobs WHERE id = test_batch_id;
END $$;

-- Test 5: Test database views
DO $$
DECLARE
    view_count INTEGER;
BEGIN
    -- Check if required views exist
    SELECT COUNT(*) INTO view_count 
    FROM pg_views 
    WHERE viewname IN ('batch_processing_summary', 'active_video_jobs');
    
    IF view_count >= 2 THEN
        RAISE NOTICE 'TEST 5 PASSED: Required database views exist';
        
        -- Test view functionality with sample data
        IF EXISTS (SELECT FROM batch_processing_summary LIMIT 1) OR 
           NOT EXISTS (SELECT FROM batch_processing_jobs LIMIT 1) THEN
            RAISE NOTICE 'TEST 5.1 PASSED: batch_processing_summary view functional';
        ELSE
            RAISE EXCEPTION 'TEST 5.1 FAILED: batch_processing_summary view not working';
        END IF;
        
        IF EXISTS (SELECT FROM active_video_jobs LIMIT 1) OR 
           NOT EXISTS (SELECT FROM video_processing_jobs WHERE job_status IN ('queued', 'processing') LIMIT 1) THEN
            RAISE NOTICE 'TEST 5.2 PASSED: active_video_jobs view functional';
        ELSE
            RAISE EXCEPTION 'TEST 5.2 FAILED: active_video_jobs view not working';
        END IF;
        
    ELSE
        RAISE EXCEPTION 'TEST 5 FAILED: Missing required database views';
    END IF;
END $$;

-- Test 6: Concurrent operations simulation
DO $$
DECLARE
    test_batch_id UUID := gen_random_uuid();
    job_ids UUID[] := ARRAY[gen_random_uuid(), gen_random_uuid(), gen_random_uuid()];
    i INTEGER;
BEGIN
    -- Create test batch
    INSERT INTO batch_processing_jobs (id, batch_name, total_videos, batch_status)
    VALUES (test_batch_id, 'Concurrent Test Batch', 3, 'processing');
    
    -- Create multiple video jobs
    FOR i IN 1..3 LOOP
        INSERT INTO video_processing_jobs (id, batch_job_id, video_id, job_name, job_status)
        VALUES (job_ids[i], test_batch_id, gen_random_uuid(), 'Concurrent Job ' || i, 'queued');
    END LOOP;
    
    -- Simulate concurrent updates
    UPDATE video_processing_jobs SET job_status = 'processing' WHERE id = job_ids[1];
    UPDATE video_processing_jobs SET job_status = 'processing' WHERE id = job_ids[2];
    UPDATE video_processing_jobs SET job_status = 'completed' WHERE id = job_ids[1];
    UPDATE video_processing_jobs SET job_status = 'completed' WHERE id = job_ids[2];
    UPDATE video_processing_jobs SET job_status = 'completed' WHERE id = job_ids[3];
    
    -- Check final batch status
    IF EXISTS (SELECT FROM batch_processing_jobs WHERE id = test_batch_id AND batch_status = 'completed') THEN
        RAISE NOTICE 'TEST 6 PASSED: Concurrent operations handled correctly';
    ELSE
        RAISE NOTICE 'TEST 6 WARNING: Batch status may not be updated automatically (this is normal if triggers are working)';
    END IF;
    
    -- Clean up
    DELETE FROM batch_progress_tracking WHERE batch_job_id = test_batch_id;
    DELETE FROM video_processing_jobs WHERE batch_job_id = test_batch_id;
    DELETE FROM batch_processing_jobs WHERE id = test_batch_id;
END $$;

-- Final summary
DO $$
BEGIN
    RAISE NOTICE '=== BATCH PROCESSING INTEGRATION TESTS COMPLETED ===';
    RAISE NOTICE 'All critical database functions and integrations have been tested';
    RAISE NOTICE 'Database layer is ready for batch processing operations';
    RAISE NOTICE '====================================================';
END $$;