-- Simple Time-Series Partitioning for Remaining Tables
-- Manual partitioning without pg_partman

-- 1. Check and add timestamp columns if needed
ALTER TABLE videos ADD COLUMN IF NOT EXISTS upload_started_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE processing_queue ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE clips ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;

-- 2. Create indexes on timestamp columns for better performance
CREATE INDEX IF NOT EXISTS idx_videos_upload_started_at ON videos(upload_started_at);
CREATE INDEX IF NOT EXISTS idx_processing_queue_created_at ON processing_queue(created_at);
CREATE INDEX IF NOT EXISTS idx_clips_created_at ON clips(created_at);
CREATE INDEX IF NOT EXISTS idx_analysis_results_created_at ON analysis_results(created_at);

-- 3. Create partial indexes for common queries (last 30 days)
CREATE INDEX IF NOT EXISTS idx_videos_recent ON videos(upload_started_at) 
WHERE upload_started_at > CURRENT_DATE - INTERVAL '30 days';

CREATE INDEX IF NOT EXISTS idx_processing_queue_recent ON processing_queue(created_at) 
WHERE created_at > CURRENT_DATE - INTERVAL '30 days';

CREATE INDEX IF NOT EXISTS idx_clips_recent ON clips(created_at) 
WHERE created_at > CURRENT_DATE - INTERVAL '30 days';

CREATE INDEX IF NOT EXISTS idx_analysis_results_recent ON analysis_results(created_at) 
WHERE created_at > CURRENT_DATE - INTERVAL '30 days';

-- 4. Create a simple partition example for future implementation
-- This shows how to manually create monthly partitions for videos table

-- Example: Create a partition for current month
DO $$
DECLARE
    current_month_start DATE := date_trunc('month', CURRENT_DATE);
    current_month_end DATE := date_trunc('month', CURRENT_DATE) + INTERVAL '1 month';
    partition_name TEXT := 'videos_' || to_char(current_month_start, 'YYYY_MM');
BEGIN
    -- Check if we can create partitions (requires table to be partitioned)
    IF EXISTS (
        SELECT 1 FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relname = 'videos' 
        AND c.relkind = 'r'  -- regular table, not partitioned
        AND n.nspname = 'public'
    ) THEN
        RAISE NOTICE 'Table videos is not partitioned. Skipping partition creation.';
        RAISE NOTICE 'To enable partitioning, the table needs to be recreated as a partitioned table.';
    END IF;
END $$;

-- 5. Create a view for recent data (performance optimization)
CREATE OR REPLACE VIEW recent_videos AS
SELECT * FROM videos 
WHERE upload_started_at > CURRENT_DATE - INTERVAL '30 days';

CREATE OR REPLACE VIEW recent_processing_queue AS
SELECT * FROM processing_queue 
WHERE created_at > CURRENT_DATE - INTERVAL '7 days';

CREATE OR REPLACE VIEW recent_clips AS
SELECT * FROM clips 
WHERE created_at > CURRENT_DATE - INTERVAL '30 days';

CREATE OR REPLACE VIEW recent_analysis_results AS
SELECT * FROM analysis_results 
WHERE created_at > CURRENT_DATE - INTERVAL '30 days';

-- 6. Update table statistics for query planner
ANALYZE videos;
ANALYZE processing_queue;
ANALYZE clips;
ANALYZE analysis_results;

-- Report completion
DO $$
BEGIN
    RAISE NOTICE 'Partitioning preparation completed:';
    RAISE NOTICE '- Added timestamp columns where needed';
    RAISE NOTICE '- Created performance indexes';
    RAISE NOTICE '- Created partial indexes for recent data';
    RAISE NOTICE '- Created views for recent data access';
    RAISE NOTICE '- Updated table statistics';
    RAISE NOTICE '';
    RAISE NOTICE 'Note: Full table partitioning requires recreating tables.';
    RAISE NOTICE 'Current setup provides good performance through strategic indexing.';
END $$;