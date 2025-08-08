-- Phase 2.1: Pattern Recognition Collections (4 collections)
-- These collections manage pattern detection, learning, and optimization

-- 1. pattern_library: Master library of all discovered patterns
CREATE TABLE IF NOT EXISTS pattern_library (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_code VARCHAR(100) UNIQUE NOT NULL, -- e.g., 'VIRAL_HOOK_001', 'EMOTION_SPIKE_002'
    pattern_name VARCHAR(255) NOT NULL,
    pattern_category VARCHAR(50) NOT NULL, -- 'visual', 'audio', 'narrative', 'engagement', 'composite'
    pattern_subcategory VARCHAR(50), -- more specific classification
    description TEXT,
    discovery_date DATE DEFAULT CURRENT_DATE,
    discovered_by VARCHAR(50), -- 'ai_system', 'manual', 'user_feedback'
    pattern_rules JSONB NOT NULL DEFAULT '{}', -- detailed pattern detection rules
    feature_vector VECTOR(1536), -- embedding for similarity search
    confidence_threshold DECIMAL(3,2) DEFAULT 0.75,
    minimum_duration_ms INTEGER, -- minimum duration for pattern to be valid
    maximum_duration_ms INTEGER, -- maximum duration for pattern
    platform_effectiveness JSONB DEFAULT '{}', -- {platform: effectiveness_score}
    usage_count INTEGER DEFAULT 0,
    success_rate DECIMAL(3,2), -- historical success rate
    last_updated TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT true,
    version INTEGER DEFAULT 1,
    parent_pattern_id UUID REFERENCES pattern_library(id), -- for pattern evolution
    metadata JSONB DEFAULT '{}', -- additional flexible data
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_pattern_library_code ON pattern_library(pattern_code);
CREATE INDEX idx_pattern_library_category ON pattern_library(pattern_category, pattern_subcategory);
CREATE INDEX idx_pattern_library_active ON pattern_library(is_active);
CREATE INDEX idx_pattern_library_embedding ON pattern_library USING ivfflat (feature_vector vector_cosine_ops);
CREATE INDEX idx_pattern_library_success ON pattern_library(success_rate) WHERE is_active = true;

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
    detection_method VARCHAR(50), -- 'ai_model', 'rule_based', 'hybrid'
    ai_model_version VARCHAR(50),
    pattern_strength DECIMAL(3,2) CHECK (pattern_strength >= 0 AND pattern_strength <= 1),
    context_data JSONB DEFAULT '{}', -- surrounding context that triggered detection
    feature_matches JSONB DEFAULT '{}', -- which features matched and how strongly
    false_positive BOOLEAN DEFAULT false, -- marked if detection was incorrect
    verified_by VARCHAR(50), -- 'ai', 'human', null if unverified
    verification_timestamp TIMESTAMPTZ,
    impact_metrics JSONB DEFAULT '{}', -- measured impact of this pattern instance
    variations JSONB DEFAULT '[]', -- variations from the base pattern
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_pattern_detections_pattern ON pattern_detections(pattern_id);
CREATE INDEX idx_pattern_detections_video ON pattern_detections(video_project_id);
CREATE INDEX idx_pattern_detections_segment ON pattern_detections(segment_id);
CREATE INDEX idx_pattern_detections_confidence ON pattern_detections(confidence_score);
CREATE INDEX idx_pattern_detections_time ON pattern_detections(detection_timestamp);
CREATE INDEX idx_pattern_detections_verified ON pattern_detections(false_positive, verified_by);

-- 3. pattern_combinations: Effective combinations of patterns
CREATE TABLE IF NOT EXISTS pattern_combinations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    combination_name VARCHAR(255) NOT NULL,
    combination_code VARCHAR(100) UNIQUE NOT NULL,
    pattern_sequence JSONB NOT NULL, -- ordered array of {pattern_id, timing, transition}
    total_patterns INTEGER NOT NULL,
    combination_type VARCHAR(50), -- 'sequential', 'parallel', 'nested', 'conditional'
    target_platform VARCHAR(50), -- optimized for specific platform
    target_audience JSONB DEFAULT '{}', -- demographic/psychographic targets
    effectiveness_score DECIMAL(3,2) CHECK (effectiveness_score >= 0 AND effectiveness_score <= 1),
    synergy_bonus DECIMAL(3,2), -- additional effectiveness from combination
    usage_contexts JSONB DEFAULT '[]', -- when to use this combination
    constraints JSONB DEFAULT '{}', -- timing, ordering, or other constraints
    success_examples JSONB DEFAULT '[]', -- video IDs that used this successfully
    failure_examples JSONB DEFAULT '[]', -- video IDs where this didn't work
    optimization_notes TEXT,
    discovered_date DATE DEFAULT CURRENT_DATE,
    last_validated DATE,
    is_validated BOOLEAN DEFAULT false,
    created_by VARCHAR(50),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_pattern_combinations_code ON pattern_combinations(combination_code);
CREATE INDEX idx_pattern_combinations_platform ON pattern_combinations(target_platform);
CREATE INDEX idx_pattern_combinations_effectiveness ON pattern_combinations(effectiveness_score);
CREATE INDEX idx_pattern_combinations_validated ON pattern_combinations(is_validated);

-- 4. pattern_learning: Machine learning feedback loop for pattern improvement
CREATE TABLE IF NOT EXISTS pattern_learning (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_id UUID REFERENCES pattern_library(id),
    combination_id UUID REFERENCES pattern_combinations(id),
    learning_type VARCHAR(50) NOT NULL, -- 'reinforcement', 'supervised', 'unsupervised', 'transfer'
    training_date DATE DEFAULT CURRENT_DATE,
    data_source VARCHAR(50), -- 'production', 'experiment', 'simulation', 'user_feedback'
    sample_size INTEGER NOT NULL,
    performance_metrics JSONB NOT NULL DEFAULT '{}', -- various ML metrics
    feature_importance JSONB DEFAULT '{}', -- which features matter most
    learned_adjustments JSONB DEFAULT '{}', -- adjustments to pattern rules
    confidence_interval JSONB DEFAULT '{}', -- statistical confidence
    cross_validation_score DECIMAL(3,2),
    model_parameters JSONB DEFAULT '{}', -- hyperparameters used
    training_duration_seconds INTEGER,
    improvement_percentage DECIMAL(5,2), -- improvement over baseline
    new_pattern_variations JSONB DEFAULT '[]', -- discovered variations
    negative_examples JSONB DEFAULT '[]', -- what doesn't work
    platform_specific_learning JSONB DEFAULT '{}', -- platform-specific insights
    audience_segment_learning JSONB DEFAULT '{}', -- audience-specific insights
    temporal_patterns JSONB DEFAULT '{}', -- time-based effectiveness
    recommendation_engine_updates JSONB DEFAULT '{}', -- updates for recommendation system
    next_experiment_suggestions JSONB DEFAULT '[]', -- what to test next
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT learning_type_check CHECK (
        (pattern_id IS NOT NULL AND combination_id IS NULL) OR 
        (pattern_id IS NULL AND combination_id IS NOT NULL)
    )
);

CREATE INDEX idx_pattern_learning_pattern ON pattern_learning(pattern_id);
CREATE INDEX idx_pattern_learning_combination ON pattern_learning(combination_id);
CREATE INDEX idx_pattern_learning_type ON pattern_learning(learning_type);
CREATE INDEX idx_pattern_learning_date ON pattern_learning(training_date);
CREATE INDEX idx_pattern_learning_improvement ON pattern_learning(improvement_percentage);

-- Create pattern relationship tracking
CREATE TABLE IF NOT EXISTS pattern_relationships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_a_id UUID NOT NULL REFERENCES pattern_library(id),
    pattern_b_id UUID NOT NULL REFERENCES pattern_library(id),
    relationship_type VARCHAR(50) NOT NULL, -- 'enhances', 'conflicts', 'requires', 'excludes'
    strength DECIMAL(3,2) CHECK (strength >= -1 AND strength <= 1), -- -1 to 1, negative for conflicts
    bidirectional BOOLEAN DEFAULT false,
    conditions JSONB DEFAULT '{}', -- when this relationship applies
    discovered_date DATE DEFAULT CURRENT_DATE,
    evidence_count INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT different_patterns CHECK (pattern_a_id != pattern_b_id),
    CONSTRAINT unique_relationship UNIQUE (pattern_a_id, pattern_b_id, relationship_type)
);

CREATE INDEX idx_pattern_relationships_a ON pattern_relationships(pattern_a_id);
CREATE INDEX idx_pattern_relationships_b ON pattern_relationships(pattern_b_id);
CREATE INDEX idx_pattern_relationships_type ON pattern_relationships(relationship_type);

-- Triggers for updated_at
CREATE TRIGGER update_pattern_library_updated_at BEFORE UPDATE ON pattern_library
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_pattern_detections_updated_at BEFORE UPDATE ON pattern_detections
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_pattern_combinations_updated_at BEFORE UPDATE ON pattern_combinations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_pattern_learning_updated_at BEFORE UPDATE ON pattern_learning
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_pattern_relationships_updated_at BEFORE UPDATE ON pattern_relationships
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Function to increment pattern usage
CREATE OR REPLACE FUNCTION increment_pattern_usage()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE pattern_library 
    SET usage_count = usage_count + 1,
        last_updated = CURRENT_TIMESTAMP
    WHERE id = NEW.pattern_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER increment_usage_on_detection
AFTER INSERT ON pattern_detections
FOR EACH ROW EXECUTE FUNCTION increment_pattern_usage();

-- Comments for documentation
COMMENT ON TABLE pattern_library IS 'Master library of all discovered viral content patterns';
COMMENT ON TABLE pattern_detections IS 'Records of patterns detected in video content';
COMMENT ON TABLE pattern_combinations IS 'Effective combinations of multiple patterns';
COMMENT ON TABLE pattern_learning IS 'Machine learning feedback loop for pattern improvement';
COMMENT ON TABLE pattern_relationships IS 'Relationships between different patterns';