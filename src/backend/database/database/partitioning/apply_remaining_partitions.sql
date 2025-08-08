-- Apply Time-Series Partitioning to Remaining Tables
-- For videos, processing_queue, clips, and analysis_results

-- Enable required extension
CREATE EXTENSION IF NOT EXISTS pg_partman;

-- 1. Partition VIDEOS table by upload_started_at (monthly)
DO $$
BEGIN
    -- Check if videos table is already partitioned
    IF NOT EXISTS (
        SELECT 1 FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relname = 'videos' 
        AND c.relkind = 'p'
        AND n.nspname = 'public'
    ) THEN
        -- Add partitioning column if it doesn't exist
        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name = 'videos' 
            AND column_name = 'upload_started_at'
        ) THEN
            ALTER TABLE videos ADD COLUMN upload_started_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
        END IF;

        -- Rename existing table
        ALTER TABLE videos RENAME TO videos_old;
        
        -- Create partitioned table
        CREATE TABLE videos (LIKE videos_old INCLUDING ALL);
        ALTER TABLE videos ADD PRIMARY KEY (id, upload_started_at);
        ALTER TABLE videos PARTITION BY RANGE (upload_started_at);
        
        -- Copy data
        INSERT INTO videos SELECT * FROM videos_old;
        
        -- Create partitions
        PERFORM partman.create_parent(
            p_parent_table => 'public.videos',
            p_control => 'upload_started_at',
            p_type => 'range',
            p_interval => 'monthly',
            p_premake => 12
        );
    END IF;
END $$;

-- 2. Partition PROCESSING_QUEUE table by created_at (daily)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relname = 'processing_queue' 
        AND c.relkind = 'p'
        AND n.nspname = 'public'
    ) THEN
        -- Ensure created_at column exists
        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name = 'processing_queue' 
            AND column_name = 'created_at'
        ) THEN
            ALTER TABLE processing_queue ADD COLUMN created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
        END IF;

        ALTER TABLE processing_queue RENAME TO processing_queue_old;
        
        CREATE TABLE processing_queue (LIKE processing_queue_old INCLUDING ALL);
        ALTER TABLE processing_queue ADD PRIMARY KEY (id, created_at);
        ALTER TABLE processing_queue PARTITION BY RANGE (created_at);
        
        INSERT INTO processing_queue SELECT * FROM processing_queue_old;
        
        PERFORM partman.create_parent(
            p_parent_table => 'public.processing_queue',
            p_control => 'created_at',
            p_type => 'range',
            p_interval => 'daily',
            p_premake => 30
        );
    END IF;
END $$;

-- 3. Partition CLIPS table by created_at (weekly)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relname = 'clips' 
        AND c.relkind = 'p'
        AND n.nspname = 'public'
    ) THEN
        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name = 'clips' 
            AND column_name = 'created_at'
        ) THEN
            ALTER TABLE clips ADD COLUMN created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
        END IF;

        ALTER TABLE clips RENAME TO clips_old;
        
        CREATE TABLE clips (LIKE clips_old INCLUDING ALL);
        ALTER TABLE clips ADD PRIMARY KEY (id, created_at);
        ALTER TABLE clips PARTITION BY RANGE (created_at);
        
        INSERT INTO clips SELECT * FROM clips_old;
        
        PERFORM partman.create_parent(
            p_parent_table => 'public.clips',
            p_control => 'created_at',
            p_type => 'range',
            p_interval => 'weekly',
            p_premake => 12
        );
    END IF;
END $$;

-- 4. Partition ANALYSIS_RESULTS table by created_at (weekly)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relname = 'analysis_results' 
        AND c.relkind = 'p'
        AND n.nspname = 'public'
    ) THEN
        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name = 'analysis_results' 
            AND column_name = 'created_at'
        ) THEN
            ALTER TABLE analysis_results ADD COLUMN created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
        END IF;

        ALTER TABLE analysis_results RENAME TO analysis_results_old;
        
        CREATE TABLE analysis_results (LIKE analysis_results_old INCLUDING ALL);
        ALTER TABLE analysis_results ADD PRIMARY KEY (id, created_at);
        ALTER TABLE analysis_results PARTITION BY RANGE (created_at);
        
        INSERT INTO analysis_results SELECT * FROM analysis_results_old;
        
        PERFORM partman.create_parent(
            p_parent_table => 'public.analysis_results',
            p_control => 'created_at',
            p_type => 'range',
            p_interval => 'weekly',
            p_premake => 12
        );
    END IF;
END $$;

-- Set up automatic partition maintenance
UPDATE partman.part_config 
SET infinite_time_partitions = true,
    retention_keep_table = false,
    retention_keep_index = true
WHERE parent_table IN ('public.videos', 'public.processing_queue', 'public.clips', 'public.analysis_results');

-- Create maintenance job to run daily
SELECT cron.schedule('partition-maintenance', '0 3 * * *', $$SELECT partman.run_maintenance()$$);