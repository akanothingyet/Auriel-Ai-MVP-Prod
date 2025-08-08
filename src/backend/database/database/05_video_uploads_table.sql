-- Create video_uploads table for tracking upload progress
CREATE TABLE IF NOT EXISTS video_uploads (
    upload_id VARCHAR(255) PRIMARY KEY,
    filename VARCHAR(500) NOT NULL,
    file_size BIGINT NOT NULL,
    file_path TEXT,
    chunk_size INTEGER DEFAULT 0,
    total_chunks INTEGER DEFAULT 1,
    chunks_received INTEGER DEFAULT 0,
    uploaded_size BIGINT DEFAULT 0,
    progress DECIMAL(5,2) DEFAULT 0.0,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    file_hash VARCHAR(255),
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Create indexes for performance
CREATE INDEX idx_video_uploads_status ON video_uploads(status);
CREATE INDEX idx_video_uploads_created_at ON video_uploads(created_at DESC);
CREATE INDEX idx_video_uploads_upload_id_status ON video_uploads(upload_id, status);

-- Create trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_video_uploads_updated_at BEFORE UPDATE
    ON video_uploads FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Grant permissions
GRANT ALL PRIVILEGES ON video_uploads TO postgres;