-- Phase 2.1: Pattern Recognition Collections (4 collections) - Fixed version without vector type
-- These collections manage pattern detection, learning, and optimization

-- 1. pattern_library: Master library of all discovered patterns
CREATE TABLE IF NOT EXISTS pattern_library (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_code VARCHAR(100) UNIQUE NOT NULL,
    pattern_name VARCHAR(255) NOT NULL,
    pattern_category VARCHAR(50) NOT NULL,
    pattern_subcategory VARCHAR(50),
    description TEXT,
    discovery_date DATE DEFAULT CURRENT_DATE,
    discovered_by VARCHAR(50),
    pattern_rules JSONB NOT NULL DEFAULT '{}',
    -- feature_vector would go here if pgvector was installed
    feature_vector_placeholder JSONB DEFAULT '[]', -- Store as JSON array for now
    confidence_threshold DECIMAL(3,2) DEFAULT 0.75,
    minimum_duration_ms INTEGER,
    maximum_duration_ms INTEGER,
    platform_effectiveness JSONB DEFAULT '{}',
    usage_count INTEGER DEFAULT 0,
    success_rate DECIMAL(3,2),
    last_updated TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT true,
    version INTEGER DEFAULT 1,
    parent_pattern_id UUID REFERENCES pattern_library(id),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_pattern_library_code ON pattern_library(pattern_code);
CREATE INDEX IF NOT EXISTS idx_pattern_library_category ON pattern_library(pattern_category, pattern_subcategory);
CREATE INDEX IF NOT EXISTS idx_pattern_library_active ON pattern_library(is_active);
CREATE INDEX IF NOT EXISTS idx_pattern_library_success ON pattern_library(success_rate) WHERE is_active = true;

-- 2. pattern_detections: Records of patterns detected in content
CREATE TABLE IF NOT EXISTS pattern_detections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_id UUID NOT NULL REFERENCES pattern_library(id),
    video_project_id UUID NOT NULL REFERENCES video_projects(id) ON DELETE CASCADE,
    segment_id UUID REFERENCES video_segments(id) ON DELETE CASCADE,
    detection_timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    start_time_ms INTEGER NOT NULL,
    end_time_ms INTEGER NOT NULL,
    confidence_score DECIMAL(3,2) NOT NULL CHECK (confidence_score >= 0 AND confidence_score <= 1),
    detection_method VARCHAR(50),
    ai_model_version VARCHAR(50),
    pattern_strength DECIMAL(3,2) CHECK (pattern_strength >= 0 AND pattern_strength <= 1),
    context_data JSONB DEFAULT '{}',
    feature_matches JSONB DEFAULT '{}',
    false_positive BOOLEAN DEFAULT false,
    verified_by VARCHAR(50),
    verification_timestamp TIMESTAMPTZ,
    impact_metrics JSONB DEFAULT '{}',
    variations JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_pattern_detections_pattern ON pattern_detections(pattern_id);
CREATE INDEX IF NOT EXISTS idx_pattern_detections_video ON pattern_detections(video_project_id);
CREATE INDEX IF NOT EXISTS idx_pattern_detections_segment ON pattern_detections(segment_id);
CREATE INDEX IF NOT EXISTS idx_pattern_detections_confidence ON pattern_detections(confidence_score);
CREATE INDEX IF NOT EXISTS idx_pattern_detections_time ON pattern_detections(detection_timestamp);
CREATE INDEX IF NOT EXISTS idx_pattern_detections_verified ON pattern_detections(false_positive, verified_by);

-- 3. pattern_learning: Machine learning feedback loop for pattern improvement
CREATE TABLE IF NOT EXISTS pattern_learning (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_id UUID REFERENCES pattern_library(id),
    combination_id UUID REFERENCES pattern_combinations(id),
    learning_type VARCHAR(50) NOT NULL,
    training_date DATE DEFAULT CURRENT_DATE,
    data_source VARCHAR(50),
    sample_size INTEGER NOT NULL,
    performance_metrics JSONB NOT NULL DEFAULT '{}',
    feature_importance JSONB DEFAULT '{}',
    learned_adjustments JSONB DEFAULT '{}',
    confidence_interval JSONB DEFAULT '{}',
    cross_validation_score DECIMAL(3,2),
    model_parameters JSONB DEFAULT '{}',
    training_duration_seconds INTEGER,
    improvement_percentage DECIMAL(5,2),
    new_pattern_variations JSONB DEFAULT '[]',
    negative_examples JSONB DEFAULT '[]',
    platform_specific_learning JSONB DEFAULT '{}',
    audience_segment_learning JSONB DEFAULT '{}',
    temporal_patterns JSONB DEFAULT '{}',
    recommendation_engine_updates JSONB DEFAULT '{}',
    next_experiment_suggestions JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT learning_type_check CHECK (
        (pattern_id IS NOT NULL AND combination_id IS NULL) OR 
        (pattern_id IS NULL AND combination_id IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_pattern_learning_pattern ON pattern_learning(pattern_id);
CREATE INDEX IF NOT EXISTS idx_pattern_learning_combination ON pattern_learning(combination_id);
CREATE INDEX IF NOT EXISTS idx_pattern_learning_type ON pattern_learning(learning_type);
CREATE INDEX IF NOT EXISTS idx_pattern_learning_date ON pattern_learning(training_date);
CREATE INDEX IF NOT EXISTS idx_pattern_learning_improvement ON pattern_learning(improvement_percentage);

-- Create pattern relationship tracking
CREATE TABLE IF NOT EXISTS pattern_relationships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_a_id UUID NOT NULL REFERENCES pattern_library(id),
    pattern_b_id UUID NOT NULL REFERENCES pattern_library(id),
    relationship_type VARCHAR(50) NOT NULL,
    strength DECIMAL(3,2) CHECK (strength >= -1 AND strength <= 1),
    bidirectional BOOLEAN DEFAULT false,
    conditions JSONB DEFAULT '{}',
    discovered_date DATE DEFAULT CURRENT_DATE,
    evidence_count INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT different_patterns CHECK (pattern_a_id != pattern_b_id),
    CONSTRAINT unique_relationship UNIQUE (pattern_a_id, pattern_b_id, relationship_type)
);

CREATE INDEX IF NOT EXISTS idx_pattern_relationships_a ON pattern_relationships(pattern_a_id);
CREATE INDEX IF NOT EXISTS idx_pattern_relationships_b ON pattern_relationships(pattern_b_id);
CREATE INDEX IF NOT EXISTS idx_pattern_relationships_type ON pattern_relationships(relationship_type);

-- Function to increment pattern usage (only create if doesn't exist)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_proc WHERE proname = 'increment_pattern_usage') THEN
        CREATE FUNCTION increment_pattern_usage()
        RETURNS TRIGGER AS $func$
        BEGIN
            UPDATE pattern_library 
            SET usage_count = usage_count + 1,
                last_updated = CURRENT_TIMESTAMP
            WHERE id = NEW.pattern_id;
            RETURN NEW;
        END;
        $func$ LANGUAGE plpgsql;
    END IF;
END
$$;

-- Create trigger only if it doesn't exist
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'increment_usage_on_detection') THEN
        CREATE TRIGGER increment_usage_on_detection
        AFTER INSERT ON pattern_detections
        FOR EACH ROW EXECUTE FUNCTION increment_pattern_usage();
    END IF;
END
$$;

-- Triggers for updated_at (only create if they don't exist)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'update_pattern_library_updated_at') THEN
        CREATE TRIGGER update_pattern_library_updated_at BEFORE UPDATE ON pattern_library
            FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'update_pattern_detections_updated_at') THEN
        CREATE TRIGGER update_pattern_detections_updated_at BEFORE UPDATE ON pattern_detections
            FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'update_pattern_learning_updated_at') THEN
        CREATE TRIGGER update_pattern_learning_updated_at BEFORE UPDATE ON pattern_learning
            FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'update_pattern_relationships_updated_at') THEN
        CREATE TRIGGER update_pattern_relationships_updated_at BEFORE UPDATE ON pattern_relationships
            FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    END IF;
END
$$;

-- Comments for documentation
COMMENT ON TABLE pattern_library IS 'Master library of all discovered viral content patterns';
COMMENT ON TABLE pattern_detections IS 'Records of patterns detected in video content';
COMMENT ON TABLE pattern_learning IS 'Machine learning feedback loop for pattern improvement';
COMMENT ON TABLE pattern_relationships IS 'Relationships between different patterns';