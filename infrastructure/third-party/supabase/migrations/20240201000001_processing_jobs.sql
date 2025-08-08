-- Create processing_jobs table for tracking video processing jobs
CREATE TABLE IF NOT EXISTS processing_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    upload_id VARCHAR(255) UNIQUE NOT NULL,
    job_id VARCHAR(255) UNIQUE NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    storage_path TEXT NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    stage VARCHAR(50),
    progress FLOAT DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE,
    metadata JSONB DEFAULT '{}',
    results JSONB,
    error_message TEXT,
    processing_time_seconds FLOAT,
    
    -- Indexes for performance
    INDEX idx_processing_jobs_upload_id (upload_id),
    INDEX idx_processing_jobs_job_id (job_id),
    INDEX idx_processing_jobs_user_id (user_id),
    INDEX idx_processing_jobs_status (status),
    INDEX idx_processing_jobs_created_at (created_at DESC)
);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger for automatic updated_at
CREATE TRIGGER update_processing_jobs_updated_at 
    BEFORE UPDATE ON processing_jobs 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Create RLS policies
ALTER TABLE processing_jobs ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see their own processing jobs
CREATE POLICY "Users can view own processing jobs" ON processing_jobs
    FOR SELECT USING (auth.uid()::text = user_id);

-- Policy: Service role can do everything
CREATE POLICY "Service role has full access" ON processing_jobs
    FOR ALL USING (auth.role() = 'service_role');

-- Create view for active jobs
CREATE OR REPLACE VIEW active_processing_jobs AS
SELECT 
    id,
    upload_id,
    job_id,
    user_id,
    storage_path,
    status,
    stage,
    progress,
    created_at,
    metadata,
    EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - created_at)) as processing_seconds
FROM processing_jobs
WHERE status NOT IN ('completed', 'failed', 'cancelled')
ORDER BY created_at DESC;

-- Create function to get job statistics
CREATE OR REPLACE FUNCTION get_processing_stats(p_user_id VARCHAR DEFAULT NULL)
RETURNS JSON AS $$
DECLARE
    result JSON;
BEGIN
    SELECT json_build_object(
        'total_jobs', COUNT(*),
        'completed_jobs', COUNT(*) FILTER (WHERE status = 'completed'),
        'failed_jobs', COUNT(*) FILTER (WHERE status = 'failed'),
        'active_jobs', COUNT(*) FILTER (WHERE status NOT IN ('completed', 'failed', 'cancelled')),
        'average_processing_time', AVG(processing_time_seconds) FILTER (WHERE processing_time_seconds IS NOT NULL),
        'success_rate', 
            CASE 
                WHEN COUNT(*) FILTER (WHERE status IN ('completed', 'failed')) > 0 
                THEN COUNT(*) FILTER (WHERE status = 'completed')::FLOAT / COUNT(*) FILTER (WHERE status IN ('completed', 'failed'))
                ELSE 0
            END
    ) INTO result
    FROM processing_jobs
    WHERE (p_user_id IS NULL OR user_id = p_user_id);
    
    RETURN result;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Grant permissions
GRANT SELECT ON processing_jobs TO anon;
GRANT SELECT ON processing_jobs TO authenticated;
GRANT ALL ON processing_jobs TO service_role;
GRANT SELECT ON active_processing_jobs TO anon;
GRANT SELECT ON active_processing_jobs TO authenticated;
GRANT EXECUTE ON FUNCTION get_processing_stats TO anon;
GRANT EXECUTE ON FUNCTION get_processing_stats TO authenticated;