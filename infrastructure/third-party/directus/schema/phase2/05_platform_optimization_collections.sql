-- Phase 2.1: Platform Optimization Collections (3 collections)
-- These collections optimize platform performance and resource utilization

-- 1. resource_optimization: Track and optimize resource usage
CREATE TABLE IF NOT EXISTS resource_optimization (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    optimization_type VARCHAR(50) NOT NULL, -- 'compute', 'storage', 'network', 'cost', 'performance'
    resource_category VARCHAR(50) NOT NULL, -- 'cpu', 'gpu', 'memory', 'disk', 'bandwidth', 'api_calls'
    measurement_period VARCHAR(20) NOT NULL, -- 'minute', 'hour', 'day', 'week', 'month'
    measurement_timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    -- Resource metrics
    resource_utilization JSONB NOT NULL DEFAULT '{}', -- detailed utilization metrics
    peak_usage DECIMAL(10,2),
    average_usage DECIMAL(10,2),
    minimum_usage DECIMAL(10,2),
    usage_pattern JSONB DEFAULT '[]', -- time-series data
    
    -- Cost metrics
    cost_per_unit DECIMAL(10,4),
    total_cost DECIMAL(10,2),
    cost_breakdown JSONB DEFAULT '{}', -- detailed cost breakdown
    cost_optimization_potential DECIMAL(10,2), -- potential savings
    
    -- Performance metrics
    performance_score DECIMAL(3,2) CHECK (performance_score >= 0 AND performance_score <= 1),
    bottlenecks_identified JSONB DEFAULT '[]', -- identified bottlenecks
    optimization_opportunities JSONB DEFAULT '[]', -- suggested optimizations
    
    -- Capacity planning
    capacity_threshold DECIMAL(5,2), -- percentage before scaling needed
    projected_growth_rate DECIMAL(5,2), -- percentage growth rate
    scaling_recommendation VARCHAR(50), -- 'none', 'vertical', 'horizontal', 'both'
    time_to_capacity_days INTEGER, -- days until capacity reached
    
    -- Efficiency metrics
    efficiency_ratio DECIMAL(5,2), -- output per unit of resource
    waste_percentage DECIMAL(5,2), -- unused allocated resources
    optimization_impact JSONB DEFAULT '{}', -- impact of optimizations
    
    -- Service-specific metrics
    service_name VARCHAR(100),
    service_type VARCHAR(50), -- 'ml_inference', 'video_processing', 'storage', 'api'
    service_tier VARCHAR(50), -- 'basic', 'standard', 'premium'
    sla_compliance DECIMAL(5,2), -- percentage SLA compliance
    
    -- Recommendations
    immediate_actions JSONB DEFAULT '[]', -- actions to take now
    short_term_actions JSONB DEFAULT '[]', -- 1-7 days
    long_term_actions JSONB DEFAULT '[]', -- 7+ days
    estimated_savings DECIMAL(10,2), -- if recommendations implemented
    
    -- Implementation tracking
    optimizations_applied JSONB DEFAULT '[]', -- what was actually done
    implementation_date TIMESTAMPTZ,
    measured_impact JSONB DEFAULT '{}', -- actual impact vs projected
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_resource_optimization_type ON resource_optimization(optimization_type);
CREATE INDEX idx_resource_optimization_category ON resource_optimization(resource_category);
CREATE INDEX idx_resource_optimization_timestamp ON resource_optimization(measurement_timestamp);
CREATE INDEX idx_resource_optimization_service ON resource_optimization(service_name);
CREATE INDEX idx_resource_optimization_cost ON resource_optimization(total_cost);

-- 2. platform_health_metrics: Real-time platform health monitoring
CREATE TABLE IF NOT EXISTS platform_health_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    metric_name VARCHAR(255) NOT NULL,
    metric_category VARCHAR(50) NOT NULL, -- 'availability', 'performance', 'error_rate', 'throughput'
    service_name VARCHAR(100) NOT NULL,
    component_name VARCHAR(100), -- specific component within service
    
    -- Metric values
    current_value DECIMAL(20,6) NOT NULL,
    unit VARCHAR(50) NOT NULL, -- 'percentage', 'ms', 'requests/sec', 'bytes', etc.
    threshold_warning DECIMAL(20,6),
    threshold_critical DECIMAL(20,6),
    
    -- Status and health
    health_status VARCHAR(20) NOT NULL, -- 'healthy', 'warning', 'critical', 'unknown'
    status_duration_seconds INTEGER, -- how long in current status
    last_healthy_timestamp TIMESTAMPTZ,
    consecutive_failures INTEGER DEFAULT 0,
    
    -- Trending
    value_1h_ago DECIMAL(20,6),
    value_24h_ago DECIMAL(20,6),
    value_7d_ago DECIMAL(20,6),
    trend_direction VARCHAR(20), -- 'improving', 'stable', 'degrading'
    trend_velocity DECIMAL(10,2), -- rate of change
    
    -- Statistical analysis
    rolling_average_1h DECIMAL(20,6),
    rolling_average_24h DECIMAL(20,6),
    standard_deviation DECIMAL(20,6),
    percentile_95 DECIMAL(20,6),
    percentile_99 DECIMAL(20,6),
    
    -- Anomaly detection
    is_anomaly BOOLEAN DEFAULT false,
    anomaly_score DECIMAL(5,2), -- 0-1 score
    anomaly_type VARCHAR(50), -- 'spike', 'drop', 'pattern_change', 'threshold_breach'
    baseline_value DECIMAL(20,6), -- expected normal value
    deviation_percentage DECIMAL(10,2),
    
    -- Dependencies and impact
    dependent_services JSONB DEFAULT '[]', -- services that depend on this
    impact_score DECIMAL(3,2), -- 0-1 impact on overall system
    affected_users_estimate INTEGER,
    business_impact VARCHAR(50), -- 'none', 'low', 'medium', 'high', 'critical'
    
    -- Response and remediation
    auto_remediation_enabled BOOLEAN DEFAULT false,
    remediation_actions JSONB DEFAULT '[]', -- actions taken or to be taken
    alert_sent BOOLEAN DEFAULT false,
    alert_channels JSONB DEFAULT '[]', -- where alerts were sent
    incident_id UUID, -- link to incident if created
    
    -- Metadata
    data_source VARCHAR(100), -- where metric comes from
    collection_method VARCHAR(50), -- 'push', 'pull', 'calculated'
    reliability_score DECIMAL(3,2), -- confidence in metric accuracy
    last_updated TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_platform_health_service ON platform_health_metrics(service_name);
CREATE INDEX idx_platform_health_category ON platform_health_metrics(metric_category);
CREATE INDEX idx_platform_health_status ON platform_health_metrics(health_status);
CREATE INDEX idx_platform_health_anomaly ON platform_health_metrics(is_anomaly) WHERE is_anomaly = true;
CREATE INDEX idx_platform_health_updated ON platform_health_metrics(last_updated);

-- 3. performance_benchmarks: Track and compare performance benchmarks
CREATE TABLE IF NOT EXISTS performance_benchmarks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    benchmark_name VARCHAR(255) NOT NULL,
    benchmark_category VARCHAR(50) NOT NULL, -- 'ai_model', 'api_endpoint', 'database', 'video_processing'
    benchmark_version VARCHAR(20) NOT NULL,
    
    -- Test configuration
    test_configuration JSONB NOT NULL DEFAULT '{}', -- detailed test setup
    hardware_config JSONB DEFAULT '{}', -- hardware used for test
    software_config JSONB DEFAULT '{}', -- software versions
    test_data_description TEXT,
    test_iterations INTEGER NOT NULL DEFAULT 1,
    
    -- Performance results
    execution_time_ms DECIMAL(20,3),
    throughput_value DECIMAL(20,3),
    throughput_unit VARCHAR(50), -- 'requests/sec', 'frames/sec', 'tokens/sec'
    latency_p50_ms DECIMAL(10,3),
    latency_p90_ms DECIMAL(10,3),
    latency_p95_ms DECIMAL(10,3),
    latency_p99_ms DECIMAL(10,3),
    
    -- Resource utilization during test
    cpu_utilization_avg DECIMAL(5,2),
    cpu_utilization_peak DECIMAL(5,2),
    memory_usage_avg_mb DECIMAL(10,2),
    memory_usage_peak_mb DECIMAL(10,2),
    gpu_utilization_avg DECIMAL(5,2),
    gpu_memory_usage_mb DECIMAL(10,2),
    network_bandwidth_mbps DECIMAL(10,2),
    
    -- Quality metrics (where applicable)
    accuracy_score DECIMAL(5,2),
    quality_score DECIMAL(5,2),
    error_rate DECIMAL(5,2),
    success_rate DECIMAL(5,2),
    
    -- Comparison with baseline
    baseline_benchmark_id UUID REFERENCES performance_benchmarks(id),
    improvement_percentage DECIMAL(10,2), -- vs baseline
    regression_detected BOOLEAN DEFAULT false,
    
    -- Cost analysis
    cost_per_operation DECIMAL(10,6),
    total_test_cost DECIMAL(10,2),
    efficiency_score DECIMAL(5,2), -- performance per dollar
    
    -- Environmental conditions
    concurrent_users INTEGER,
    load_pattern VARCHAR(50), -- 'constant', 'spike', 'gradual', 'random'
    test_duration_seconds INTEGER,
    warm_up_time_seconds INTEGER,
    
    -- Analysis and insights
    bottlenecks JSONB DEFAULT '[]', -- identified bottlenecks
    optimization_suggestions JSONB DEFAULT '[]', -- suggested improvements
    notable_findings TEXT,
    
    -- Tracking
    tested_by VARCHAR(100),
    test_environment VARCHAR(50), -- 'dev', 'staging', 'production'
    git_commit_hash VARCHAR(40),
    build_number VARCHAR(50),
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_performance_benchmarks_name ON performance_benchmarks(benchmark_name);
CREATE INDEX idx_performance_benchmarks_category ON performance_benchmarks(benchmark_category);
CREATE INDEX idx_performance_benchmarks_version ON performance_benchmarks(benchmark_version);
CREATE INDEX idx_performance_benchmarks_created ON performance_benchmarks(created_at);
CREATE INDEX idx_performance_benchmarks_regression ON performance_benchmarks(regression_detected) WHERE regression_detected = true;

-- Create optimization history table
CREATE TABLE IF NOT EXISTS optimization_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    optimization_id UUID NOT NULL REFERENCES resource_optimization(id),
    action_taken VARCHAR(255) NOT NULL,
    action_category VARCHAR(50) NOT NULL, -- 'configuration', 'scaling', 'code', 'infrastructure'
    
    -- Before and after metrics
    metrics_before JSONB NOT NULL DEFAULT '{}',
    metrics_after JSONB NOT NULL DEFAULT '{}',
    improvement_percentage DECIMAL(10,2),
    
    -- Implementation details
    implementation_steps JSONB DEFAULT '[]', -- step-by-step what was done
    configuration_changes JSONB DEFAULT '{}', -- specific config changes
    code_changes JSONB DEFAULT '{}', -- code change references
    
    -- Results
    expected_impact JSONB DEFAULT '{}',
    actual_impact JSONB DEFAULT '{}',
    impact_deviation_percentage DECIMAL(10,2),
    success_criteria_met BOOLEAN,
    
    -- Cost impact
    cost_before DECIMAL(10,2),
    cost_after DECIMAL(10,2),
    monthly_savings DECIMAL(10,2),
    roi_percentage DECIMAL(10,2),
    payback_period_days INTEGER,
    
    -- Timeline
    planned_date DATE,
    implementation_started TIMESTAMPTZ,
    implementation_completed TIMESTAMPTZ,
    time_to_implement_hours DECIMAL(10,2),
    
    -- Validation
    validated_by VARCHAR(100),
    validation_date TIMESTAMPTZ,
    rollback_required BOOLEAN DEFAULT false,
    rollback_reason TEXT,
    
    -- Lessons learned
    challenges_faced TEXT,
    lessons_learned TEXT,
    recommendations TEXT,
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_optimization_history_optimization ON optimization_history(optimization_id);
CREATE INDEX idx_optimization_history_category ON optimization_history(action_category);
CREATE INDEX idx_optimization_history_success ON optimization_history(success_criteria_met);
CREATE INDEX idx_optimization_history_savings ON optimization_history(monthly_savings);

-- Create platform SLA tracking
CREATE TABLE IF NOT EXISTS platform_sla_tracking (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_name VARCHAR(100) NOT NULL,
    sla_metric VARCHAR(100) NOT NULL, -- 'uptime', 'response_time', 'error_rate'
    sla_target DECIMAL(10,4) NOT NULL,
    sla_unit VARCHAR(50) NOT NULL,
    measurement_period_start TIMESTAMPTZ NOT NULL,
    measurement_period_end TIMESTAMPTZ NOT NULL,
    
    -- Actual performance
    actual_value DECIMAL(10,4) NOT NULL,
    sla_met BOOLEAN NOT NULL,
    breach_duration_minutes INTEGER DEFAULT 0,
    breach_severity VARCHAR(20), -- 'minor', 'major', 'critical'
    
    -- Impact
    affected_users INTEGER,
    affected_operations INTEGER,
    revenue_impact DECIMAL(10,2),
    
    -- Root cause (if SLA breached)
    root_cause_category VARCHAR(50),
    root_cause_details TEXT,
    contributing_factors JSONB DEFAULT '[]',
    
    -- Response
    incident_created BOOLEAN DEFAULT false,
    response_time_minutes INTEGER,
    resolution_time_minutes INTEGER,
    preventive_measures JSONB DEFAULT '[]',
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_sla_tracking_service ON platform_sla_tracking(service_name);
CREATE INDEX idx_sla_tracking_metric ON platform_sla_tracking(sla_metric);
CREATE INDEX idx_sla_tracking_period ON platform_sla_tracking(measurement_period_start, measurement_period_end);
CREATE INDEX idx_sla_tracking_breach ON platform_sla_tracking(sla_met) WHERE sla_met = false;

-- Triggers
CREATE TRIGGER update_resource_optimization_updated_at BEFORE UPDATE ON resource_optimization
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_optimization_history_updated_at BEFORE UPDATE ON optimization_history
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Comments
COMMENT ON TABLE resource_optimization IS 'Track and optimize platform resource usage and costs';
COMMENT ON TABLE platform_health_metrics IS 'Real-time platform health and performance monitoring';
COMMENT ON TABLE performance_benchmarks IS 'Track and compare performance benchmarks across versions';
COMMENT ON TABLE optimization_history IS 'History of optimization actions and their impacts';
COMMENT ON TABLE platform_sla_tracking IS 'Track SLA compliance for platform services';