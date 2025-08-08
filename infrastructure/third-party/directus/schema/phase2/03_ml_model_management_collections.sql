-- Phase 2.1: ML Model Management Collections (6 collections)
-- These collections manage the lifecycle of all 52 AI intelligence systems

-- 1. ml_models: Registry of all ML models in the system
CREATE TABLE IF NOT EXISTS ml_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_code VARCHAR(100) UNIQUE NOT NULL, -- e.g., 'VISION_ANALYZER_V2', 'AUDIO_EMOTION_V1'
    model_name VARCHAR(255) NOT NULL,
    intelligence_system VARCHAR(100) NOT NULL, -- which of the 52 systems this belongs to
    model_type VARCHAR(50) NOT NULL, -- 'classification', 'regression', 'generation', 'embedding'
    architecture VARCHAR(100), -- 'transformer', 'cnn', 'rnn', 'ensemble', etc.
    framework VARCHAR(50), -- 'pytorch', 'tensorflow', 'sklearn', 'custom'
    version VARCHAR(20) NOT NULL,
    release_date DATE DEFAULT CURRENT_DATE,
    status VARCHAR(20) DEFAULT 'development', -- 'development', 'testing', 'staging', 'production', 'deprecated'
    model_size_mb DECIMAL(10,2),
    parameters_count BIGINT,
    input_schema JSONB NOT NULL DEFAULT '{}', -- expected input format
    output_schema JSONB NOT NULL DEFAULT '{}', -- output format
    preprocessing_steps JSONB DEFAULT '[]', -- required preprocessing
    postprocessing_steps JSONB DEFAULT '[]', -- required postprocessing
    performance_metrics JSONB DEFAULT '{}', -- accuracy, latency, throughput
    hardware_requirements JSONB DEFAULT '{}', -- GPU, RAM, CPU requirements
    dependencies JSONB DEFAULT '[]', -- other models or services required
    training_dataset_id UUID, -- reference to training data
    validation_metrics JSONB DEFAULT '{}',
    deployment_config JSONB DEFAULT '{}', -- deployment-specific settings
    api_endpoint VARCHAR(500),
    documentation_url VARCHAR(500),
    created_by VARCHAR(100),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ml_models_code ON ml_models(model_code);
CREATE INDEX idx_ml_models_system ON ml_models(intelligence_system);
CREATE INDEX idx_ml_models_status ON ml_models(status);
CREATE INDEX idx_ml_models_type ON ml_models(model_type);
CREATE INDEX idx_ml_models_active ON ml_models(is_active);

-- 2. model_versions: Track all versions of each model
CREATE TABLE IF NOT EXISTS model_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id UUID NOT NULL REFERENCES ml_models(id) ON DELETE CASCADE,
    version_number VARCHAR(20) NOT NULL,
    version_tag VARCHAR(50), -- 'alpha', 'beta', 'rc', 'stable'
    release_notes TEXT,
    changelog JSONB DEFAULT '[]', -- array of changes
    file_path VARCHAR(500), -- model file location
    checksum VARCHAR(64), -- SHA-256 hash of model file
    training_started_at TIMESTAMPTZ,
    training_completed_at TIMESTAMPTZ,
    training_duration_hours DECIMAL(10,2),
    training_cost_usd DECIMAL(10,2),
    training_config JSONB DEFAULT '{}', -- hyperparameters, settings
    dataset_version VARCHAR(50),
    performance_improvement JSONB DEFAULT '{}', -- metrics vs previous version
    backward_compatible BOOLEAN DEFAULT true,
    breaking_changes JSONB DEFAULT '[]',
    deployment_notes TEXT,
    rollback_instructions TEXT,
    is_current BOOLEAN DEFAULT false,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_model_version UNIQUE (model_id, version_number)
);

CREATE INDEX idx_model_versions_model ON model_versions(model_id);
CREATE INDEX idx_model_versions_current ON model_versions(is_current) WHERE is_current = true;
CREATE INDEX idx_model_versions_tag ON model_versions(version_tag);
CREATE INDEX idx_model_versions_created ON model_versions(created_at);

-- 3. model_deployments: Track model deployments and their status
CREATE TABLE IF NOT EXISTS model_deployments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version_id UUID NOT NULL REFERENCES model_versions(id),
    deployment_name VARCHAR(255) NOT NULL,
    environment VARCHAR(50) NOT NULL, -- 'development', 'staging', 'production'
    deployment_type VARCHAR(50), -- 'api', 'batch', 'streaming', 'edge'
    infrastructure VARCHAR(50), -- 'kubernetes', 'lambda', 'ec2', 'local'
    region VARCHAR(50),
    replicas INTEGER DEFAULT 1,
    auto_scaling_enabled BOOLEAN DEFAULT false,
    auto_scaling_config JSONB DEFAULT '{}',
    resource_allocation JSONB DEFAULT '{}', -- CPU, memory, GPU allocation
    deployment_status VARCHAR(50) DEFAULT 'pending', -- 'pending', 'deploying', 'active', 'failed', 'stopped'
    health_status VARCHAR(50) DEFAULT 'unknown', -- 'healthy', 'degraded', 'unhealthy', 'unknown'
    endpoint_url VARCHAR(500),
    load_balancer_config JSONB DEFAULT '{}',
    monitoring_config JSONB DEFAULT '{}', -- metrics, logs, alerts setup
    deployment_started_at TIMESTAMPTZ,
    deployment_completed_at TIMESTAMPTZ,
    last_health_check TIMESTAMPTZ,
    uptime_seconds BIGINT DEFAULT 0,
    request_count BIGINT DEFAULT 0,
    error_rate DECIMAL(5,2) DEFAULT 0,
    average_latency_ms DECIMAL(10,2),
    deployment_metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_model_deployments_version ON model_deployments(model_version_id);
CREATE INDEX idx_model_deployments_env ON model_deployments(environment);
CREATE INDEX idx_model_deployments_status ON model_deployments(deployment_status);
CREATE INDEX idx_model_deployments_health ON model_deployments(health_status);

-- 4. model_experiments: Track ML experiments and hyperparameter tuning
CREATE TABLE IF NOT EXISTS model_experiments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    experiment_name VARCHAR(255) NOT NULL,
    model_id UUID NOT NULL REFERENCES ml_models(id),
    experiment_type VARCHAR(50), -- 'hyperparameter_tuning', 'architecture_search', 'feature_engineering'
    hypothesis TEXT,
    experiment_config JSONB NOT NULL DEFAULT '{}', -- all experiment parameters
    hyperparameters JSONB DEFAULT '{}',
    feature_set JSONB DEFAULT '[]', -- features used in this experiment
    training_data_config JSONB DEFAULT '{}', -- data splits, augmentation, etc.
    validation_strategy VARCHAR(50), -- 'holdout', 'k-fold', 'time-series-split'
    metrics_tracked JSONB DEFAULT '[]', -- which metrics to optimize
    primary_metric VARCHAR(100), -- main metric to optimize
    experiment_status VARCHAR(50) DEFAULT 'created', -- 'created', 'running', 'completed', 'failed', 'aborted'
    start_time TIMESTAMPTZ,
    end_time TIMESTAMPTZ,
    duration_minutes INTEGER,
    results JSONB DEFAULT '{}', -- experiment results
    best_score DECIMAL(10,6),
    baseline_score DECIMAL(10,6),
    improvement_percentage DECIMAL(5,2),
    resource_usage JSONB DEFAULT '{}', -- compute resources used
    cost_usd DECIMAL(10,2),
    artifacts_path VARCHAR(500), -- location of experiment artifacts
    conclusions TEXT,
    next_steps TEXT,
    created_by VARCHAR(100),
    tags JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_model_experiments_model ON model_experiments(model_id);
CREATE INDEX idx_model_experiments_status ON model_experiments(experiment_status);
CREATE INDEX idx_model_experiments_type ON model_experiments(experiment_type);
CREATE INDEX idx_model_experiments_metric ON model_experiments(primary_metric);
CREATE INDEX idx_model_experiments_score ON model_experiments(best_score);

-- 5. model_inference_logs: Track model predictions and performance
CREATE TABLE IF NOT EXISTS model_inference_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deployment_id UUID NOT NULL REFERENCES model_deployments(id),
    request_id UUID NOT NULL,
    inference_timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    input_data_hash VARCHAR(64), -- hash of input for privacy
    input_size_bytes INTEGER,
    output_data_hash VARCHAR(64), -- hash of output
    output_size_bytes INTEGER,
    preprocessing_time_ms INTEGER,
    inference_time_ms INTEGER,
    postprocessing_time_ms INTEGER,
    total_time_ms INTEGER,
    confidence_scores JSONB DEFAULT '{}', -- model confidence in predictions
    model_version VARCHAR(20),
    status VARCHAR(20), -- 'success', 'failed', 'timeout'
    error_message TEXT,
    error_type VARCHAR(50),
    gpu_utilization_percent DECIMAL(5,2),
    memory_used_mb DECIMAL(10,2),
    batch_size INTEGER DEFAULT 1,
    cache_hit BOOLEAN DEFAULT false,
    client_info JSONB DEFAULT '{}', -- anonymized client information
    feature_flags JSONB DEFAULT '{}', -- active feature flags
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Partitioned by day for efficient querying and maintenance
CREATE INDEX idx_inference_logs_deployment ON model_inference_logs(deployment_id);
CREATE INDEX idx_inference_logs_timestamp ON model_inference_logs(inference_timestamp);
CREATE INDEX idx_inference_logs_status ON model_inference_logs(status);
CREATE INDEX idx_inference_logs_request ON model_inference_logs(request_id);

-- 6. model_feedback: Collect feedback on model predictions
CREATE TABLE IF NOT EXISTS model_feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id UUID NOT NULL REFERENCES ml_models(id),
    deployment_id UUID REFERENCES model_deployments(id),
    inference_log_id UUID REFERENCES model_inference_logs(id),
    feedback_type VARCHAR(50) NOT NULL, -- 'accuracy', 'quality', 'relevance', 'safety'
    feedback_source VARCHAR(50), -- 'user', 'automated', 'expert', 'system'
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    is_correct BOOLEAN, -- for accuracy feedback
    expected_output JSONB, -- what the output should have been
    actual_output JSONB, -- what the model produced
    feedback_details JSONB DEFAULT '{}', -- structured feedback data
    comments TEXT,
    severity VARCHAR(20), -- 'low', 'medium', 'high', 'critical'
    action_taken VARCHAR(50), -- 'none', 'retrained', 'rule_added', 'escalated'
    resolution_notes TEXT,
    impact_assessment JSONB DEFAULT '{}', -- business impact of the issue
    pattern_detected BOOLEAN DEFAULT false, -- is this part of a pattern
    pattern_id UUID, -- reference to detected pattern
    used_for_training BOOLEAN DEFAULT false,
    anonymized BOOLEAN DEFAULT true,
    created_by VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_model_feedback_model ON model_feedback(model_id);
CREATE INDEX idx_model_feedback_deployment ON model_feedback(deployment_id);
CREATE INDEX idx_model_feedback_type ON model_feedback(feedback_type);
CREATE INDEX idx_model_feedback_source ON model_feedback(feedback_source);
CREATE INDEX idx_model_feedback_severity ON model_feedback(severity);
CREATE INDEX idx_model_feedback_pattern ON model_feedback(pattern_detected);

-- Create a model performance summary table
CREATE TABLE IF NOT EXISTS model_performance_summary (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id UUID NOT NULL REFERENCES ml_models(id),
    deployment_id UUID REFERENCES model_deployments(id),
    summary_date DATE NOT NULL,
    total_inferences BIGINT DEFAULT 0,
    successful_inferences BIGINT DEFAULT 0,
    failed_inferences BIGINT DEFAULT 0,
    average_latency_ms DECIMAL(10,2),
    p50_latency_ms DECIMAL(10,2),
    p90_latency_ms DECIMAL(10,2),
    p99_latency_ms DECIMAL(10,2),
    error_rate DECIMAL(5,2),
    accuracy_score DECIMAL(5,2),
    feedback_score DECIMAL(3,2),
    resource_efficiency DECIMAL(5,2),
    cost_per_inference DECIMAL(10,6),
    daily_cost_usd DECIMAL(10,2),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_daily_summary UNIQUE (model_id, deployment_id, summary_date)
);

CREATE INDEX idx_performance_summary_model ON model_performance_summary(model_id);
CREATE INDEX idx_performance_summary_date ON model_performance_summary(summary_date);
CREATE INDEX idx_performance_summary_deployment ON model_performance_summary(deployment_id);

-- Triggers
CREATE TRIGGER update_ml_models_updated_at BEFORE UPDATE ON ml_models
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_model_versions_updated_at BEFORE UPDATE ON model_versions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_model_deployments_updated_at BEFORE UPDATE ON model_deployments
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_model_experiments_updated_at BEFORE UPDATE ON model_experiments
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_model_feedback_updated_at BEFORE UPDATE ON model_feedback
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Comments
COMMENT ON TABLE ml_models IS 'Registry of all ML models in the Auriel AI system';
COMMENT ON TABLE model_versions IS 'Track all versions of each model with their performance metrics';
COMMENT ON TABLE model_deployments IS 'Track model deployments across different environments';
COMMENT ON TABLE model_experiments IS 'Track ML experiments and hyperparameter tuning results';
COMMENT ON TABLE model_inference_logs IS 'Log all model predictions for monitoring and debugging';
COMMENT ON TABLE model_feedback IS 'Collect feedback on model predictions for continuous improvement';
COMMENT ON TABLE model_performance_summary IS 'Daily aggregated performance metrics for each model';