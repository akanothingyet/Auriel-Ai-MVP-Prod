-- Directus MCP Integration Database Fixes
-- This script creates the missing tables and constraints required for MCP server functionality

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector" SCHEMA public;

-- Create training_videos table if it doesn't exist
CREATE TABLE IF NOT EXISTS training_videos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_url TEXT NOT NULL,
    title VARCHAR(255),
    description TEXT,
    duration_seconds INTEGER,
    upload_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) DEFAULT 'active' CHECK (status IN ('active', 'processing', 'archived', 'deleted')),
    file_size BIGINT,
    format VARCHAR(10),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create analysis_results table if it doesn't exist  
CREATE TABLE IF NOT EXISTS analysis_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    video_id UUID REFERENCES training_videos(id) ON DELETE CASCADE,
    analyzer_type VARCHAR(50) NOT NULL,
    results JSONB NOT NULL DEFAULT '{}'::jsonb,
    confidence_score DECIMAL(5,3) CHECK (confidence_score >= 0 AND confidence_score <= 1),
    processing_time_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create learned_patterns table if it doesn't exist
CREATE TABLE IF NOT EXISTS learned_patterns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pattern_name VARCHAR(255) NOT NULL,
    pattern_type VARCHAR(100) NOT NULL,
    pattern_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    success_rate DECIMAL(5,3) DEFAULT 0.0 CHECK (success_rate >= 0 AND success_rate <= 1),
    usage_count INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    embedding vector(1536) -- Add vector embedding column for AI patterns
);

-- Fix MCP Authentication Issues

-- 1. Fix analyzer types constraint for analysis_results
ALTER TABLE analysis_results DROP CONSTRAINT IF EXISTS valid_analyzer;
ALTER TABLE analysis_results ADD CONSTRAINT valid_analyzer
CHECK (analyzer_type IN ('pose_estimation', 'motion_analysis', 'scene_understanding', 'object_detection'));

-- 2. Ensure embedding column exists in learned_patterns (already added above)
-- Note: vector extension must be installed for this to work

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_training_videos_status ON training_videos(status);
CREATE INDEX IF NOT EXISTS idx_training_videos_created_at ON training_videos(created_at);
CREATE INDEX IF NOT EXISTS idx_training_videos_video_url ON training_videos(video_url);

CREATE INDEX IF NOT EXISTS idx_analysis_results_video_id ON analysis_results(video_id);
CREATE INDEX IF NOT EXISTS idx_analysis_results_analyzer_type ON analysis_results(analyzer_type);
CREATE INDEX IF NOT EXISTS idx_analysis_results_created_at ON analysis_results(created_at);

CREATE INDEX IF NOT EXISTS idx_learned_patterns_pattern_type ON learned_patterns(pattern_type);
CREATE INDEX IF NOT EXISTS idx_learned_patterns_is_active ON learned_patterns(is_active);
CREATE INDEX IF NOT EXISTS idx_learned_patterns_success_rate ON learned_patterns(success_rate);
CREATE INDEX IF NOT EXISTS idx_learned_patterns_created_at ON learned_patterns(created_at);

-- HNSW index for vector similarity search on embeddings
CREATE INDEX IF NOT EXISTS idx_learned_patterns_embedding ON learned_patterns 
USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

-- Create update triggers
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply triggers to ensure updated_at is maintained
CREATE TRIGGER update_training_videos_updated_at 
    BEFORE UPDATE ON training_videos 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_analysis_results_updated_at 
    BEFORE UPDATE ON analysis_results 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_learned_patterns_updated_at 
    BEFORE UPDATE ON learned_patterns 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert sample data for testing
INSERT INTO training_videos (video_url, title, description, duration_seconds, status) VALUES
('https://example.com/sample1.mp4', 'Sample Training Video 1', 'Test video for MCP integration', 120, 'active'),
('https://example.com/sample2.mp4', 'Sample Training Video 2', 'Another test video', 180, 'active')
ON CONFLICT DO NOTHING;

-- Insert sample patterns
INSERT INTO learned_patterns (pattern_name, pattern_type, pattern_data, success_rate, usage_count, is_active) VALUES
('Quick Cut Transition', 'transition', '{"timing": "fast", "effect": "cut", "duration_ms": 100}', 0.85, 150, true),
('Emotional Peak Detection', 'emotion', '{"peak_type": "joy", "threshold": 0.8, "context_window": 3}', 0.78, 89, true),
('Viral Hook Pattern', 'engagement', '{"position": "start", "duration": 3000, "elements": ["surprise", "question"]}', 0.91, 234, true)
ON CONFLICT DO NOTHING;

-- Grant permissions for Directus and MCP
GRANT ALL PRIVILEGES ON training_videos TO postgres;
GRANT ALL PRIVILEGES ON analysis_results TO postgres;  
GRANT ALL PRIVILEGES ON learned_patterns TO postgres;

-- Create Directus-compatible views for better integration
CREATE OR REPLACE VIEW mcp_training_videos_view AS
SELECT 
    id,
    video_url,
    title,
    description,
    duration_seconds,
    status,
    file_size,
    format,
    metadata,
    created_at,
    updated_at
FROM training_videos
WHERE status != 'deleted';

CREATE OR REPLACE VIEW mcp_analysis_summary AS
SELECT 
    tv.id as video_id,
    tv.title,
    tv.video_url,
    COUNT(ar.id) as analysis_count,
    AVG(ar.confidence_score) as avg_confidence,
    MAX(ar.created_at) as last_analysis,
    json_agg(DISTINCT ar.analyzer_type) as analyzer_types
FROM training_videos tv
LEFT JOIN analysis_results ar ON tv.id = ar.video_id
WHERE tv.status = 'active'
GROUP BY tv.id, tv.title, tv.video_url;

CREATE OR REPLACE VIEW mcp_pattern_library AS
SELECT 
    id,
    pattern_name,
    pattern_type,
    pattern_data,
    success_rate,
    usage_count,
    is_active,
    created_at,
    updated_at,
    CASE 
        WHEN embedding IS NOT NULL THEN true 
        ELSE false 
    END as has_embedding
FROM learned_patterns
WHERE is_active = true
ORDER BY success_rate DESC, usage_count DESC;

-- Grant view permissions
GRANT SELECT ON mcp_training_videos_view TO postgres;
GRANT SELECT ON mcp_analysis_summary TO postgres;
GRANT SELECT ON mcp_pattern_library TO postgres;

-- Log completion
DO $$
BEGIN
    RAISE NOTICE 'MCP Integration database fixes applied successfully at %', NOW();
    RAISE NOTICE 'Tables created: training_videos, analysis_results, learned_patterns';
    RAISE NOTICE 'Constraints fixed: analyzer_type validation, vector embeddings added';
    RAISE NOTICE 'Views created: mcp_training_videos_view, mcp_analysis_summary, mcp_pattern_library';
END $$;