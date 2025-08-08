-- Comprehensive Audit Trail Tables and Functions for Auriel AI
-- Provides complete tracking of all database operations and security events

-- Create audit schema
CREATE SCHEMA IF NOT EXISTS audit;

-- Main audit log table (partitioned by month)
CREATE TABLE IF NOT EXISTS audit.audit_logs (
    id BIGSERIAL,
    event_id UUID DEFAULT gen_random_uuid(),
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    event_type VARCHAR(100) NOT NULL,
    severity VARCHAR(20) DEFAULT 'INFO',
    user_id UUID,
    session_id UUID,
    ip_address INET,
    user_agent TEXT,
    resource_type VARCHAR(100),
    resource_id UUID,
    action VARCHAR(100) NOT NULL,
    result VARCHAR(20) NOT NULL, -- success, failure, error
    details JSONB,
    metadata JSONB,
    duration_ms INTEGER,
    error_message TEXT,
    stack_trace TEXT,
    PRIMARY KEY (id, timestamp)
) PARTITION BY RANGE (timestamp);

-- Create initial partitions
CREATE TABLE audit.audit_logs_2025_01 PARTITION OF audit.audit_logs
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

CREATE TABLE audit.audit_logs_2025_02 PARTITION OF audit.audit_logs
    FOR VALUES FROM ('2025-02-01') TO ('2025-03-01');

CREATE TABLE audit.audit_logs_2025_03 PARTITION OF audit.audit_logs
    FOR VALUES FROM ('2025-03-01') TO ('2025-04-01');

-- Indexes for efficient querying
CREATE INDEX idx_audit_logs_timestamp ON audit.audit_logs (timestamp DESC);
CREATE INDEX idx_audit_logs_user_timestamp ON audit.audit_logs (user_id, timestamp DESC);
CREATE INDEX idx_audit_logs_event_type ON audit.audit_logs (event_type, timestamp DESC);
CREATE INDEX idx_audit_logs_resource ON audit.audit_logs (resource_type, resource_id, timestamp DESC);
CREATE INDEX idx_audit_logs_session ON audit.audit_logs (session_id, timestamp DESC);
CREATE INDEX idx_audit_logs_severity ON audit.audit_logs (severity, timestamp DESC) WHERE severity IN ('ERROR', 'CRITICAL');

-- Data change audit table
CREATE TABLE IF NOT EXISTS audit.data_changes (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    table_name VARCHAR(100) NOT NULL,
    operation VARCHAR(20) NOT NULL, -- INSERT, UPDATE, DELETE
    record_id UUID NOT NULL,
    user_id UUID,
    old_data JSONB,
    new_data JSONB,
    changed_fields TEXT[],
    change_reason TEXT,
    application_context JSONB
);

CREATE INDEX idx_data_changes_table_record ON audit.data_changes (table_name, record_id, timestamp DESC);
CREATE INDEX idx_data_changes_user ON audit.data_changes (user_id, timestamp DESC);

-- Security events table
CREATE TABLE IF NOT EXISTS audit.security_events (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    event_type VARCHAR(100) NOT NULL,
    threat_level VARCHAR(20) NOT NULL, -- LOW, MEDIUM, HIGH, CRITICAL
    user_id UUID,
    ip_address INET,
    description TEXT NOT NULL,
    indicators JSONB,
    action_taken VARCHAR(100),
    resolved BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMPTZ,
    resolved_by UUID
);

CREATE INDEX idx_security_events_unresolved ON audit.security_events (timestamp DESC) WHERE resolved = FALSE;
CREATE INDEX idx_security_events_threat ON audit.security_events (threat_level, timestamp DESC);

-- API request logs
CREATE TABLE IF NOT EXISTS audit.api_requests (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    request_id UUID DEFAULT gen_random_uuid(),
    method VARCHAR(10) NOT NULL,
    endpoint VARCHAR(255) NOT NULL,
    user_id UUID,
    ip_address INET,
    user_agent TEXT,
    request_headers JSONB,
    request_body JSONB,
    response_status INTEGER,
    response_time_ms INTEGER,
    response_size_bytes INTEGER,
    error_details JSONB
);

CREATE INDEX idx_api_requests_timestamp ON audit.api_requests (timestamp DESC);
CREATE INDEX idx_api_requests_user ON audit.api_requests (user_id, timestamp DESC);
CREATE INDEX idx_api_requests_endpoint ON audit.api_requests (endpoint, timestamp DESC);

-- Function to log audit events
CREATE OR REPLACE FUNCTION audit.log_event(
    p_event_type VARCHAR,
    p_action VARCHAR,
    p_result VARCHAR DEFAULT 'success',
    p_user_id UUID DEFAULT NULL,
    p_resource_type VARCHAR DEFAULT NULL,
    p_resource_id UUID DEFAULT NULL,
    p_details JSONB DEFAULT NULL,
    p_severity VARCHAR DEFAULT 'INFO'
) RETURNS UUID AS $$
DECLARE
    v_event_id UUID;
    v_session_id UUID;
    v_ip_address INET;
BEGIN
    -- Get session context
    v_session_id := current_setting('app.session_id', true)::UUID;
    v_ip_address := inet_client_addr();
    
    -- Insert audit event
    INSERT INTO audit.audit_logs (
        event_type, action, result, user_id, session_id,
        ip_address, resource_type, resource_id, details, severity
    ) VALUES (
        p_event_type, p_action, p_result, p_user_id, v_session_id,
        v_ip_address, p_resource_type, p_resource_id, p_details, p_severity
    ) RETURNING event_id INTO v_event_id;
    
    RETURN v_event_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Generic trigger function for data change auditing
CREATE OR REPLACE FUNCTION audit.track_data_changes() 
RETURNS TRIGGER AS $$
DECLARE
    v_old_data JSONB;
    v_new_data JSONB;
    v_changed_fields TEXT[];
    v_user_id UUID;
BEGIN
    -- Get user context
    v_user_id := auth.user_id();
    
    -- Determine operation and data
    IF TG_OP = 'DELETE' THEN
        v_old_data := row_to_json(OLD)::JSONB;
        v_new_data := NULL;
        
        INSERT INTO audit.data_changes (
            table_name, operation, record_id, user_id,
            old_data, new_data
        ) VALUES (
            TG_TABLE_NAME, TG_OP, OLD.id, v_user_id,
            v_old_data, v_new_data
        );
        
        RETURN OLD;
    ELSIF TG_OP = 'UPDATE' THEN
        v_old_data := row_to_json(OLD)::JSONB;
        v_new_data := row_to_json(NEW)::JSONB;
        
        -- Find changed fields
        SELECT ARRAY_AGG(key) INTO v_changed_fields
        FROM jsonb_each(v_old_data) o
        FULL JOIN jsonb_each(v_new_data) n USING (key)
        WHERE o.value IS DISTINCT FROM n.value;
        
        INSERT INTO audit.data_changes (
            table_name, operation, record_id, user_id,
            old_data, new_data, changed_fields
        ) VALUES (
            TG_TABLE_NAME, TG_OP, NEW.id, v_user_id,
            v_old_data, v_new_data, v_changed_fields
        );
        
        RETURN NEW;
    ELSIF TG_OP = 'INSERT' THEN
        v_new_data := row_to_json(NEW)::JSONB;
        
        INSERT INTO audit.data_changes (
            table_name, operation, record_id, user_id,
            old_data, new_data
        ) VALUES (
            TG_TABLE_NAME, TG_OP, NEW.id, v_user_id,
            NULL, v_new_data
        );
        
        RETURN NEW;
    END IF;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Apply audit triggers to critical tables
CREATE TRIGGER audit_users_changes
    AFTER INSERT OR UPDATE OR DELETE ON users
    FOR EACH ROW EXECUTE FUNCTION audit.track_data_changes();

CREATE TRIGGER audit_videos_changes
    AFTER INSERT OR UPDATE OR DELETE ON videos
    FOR EACH ROW EXECUTE FUNCTION audit.track_data_changes();

CREATE TRIGGER audit_ml_models_changes
    AFTER INSERT OR UPDATE OR DELETE ON ml_models
    FOR EACH ROW EXECUTE FUNCTION audit.track_data_changes();

CREATE TRIGGER audit_pattern_library_changes
    AFTER INSERT OR UPDATE OR DELETE ON pattern_library
    FOR EACH ROW EXECUTE FUNCTION audit.track_data_changes();

-- Function to log API requests
CREATE OR REPLACE FUNCTION audit.log_api_request(
    p_method VARCHAR,
    p_endpoint VARCHAR,
    p_user_id UUID DEFAULT NULL,
    p_request_headers JSONB DEFAULT NULL,
    p_request_body JSONB DEFAULT NULL
) RETURNS UUID AS $$
DECLARE
    v_request_id UUID;
BEGIN
    INSERT INTO audit.api_requests (
        method, endpoint, user_id, ip_address,
        user_agent, request_headers, request_body
    ) VALUES (
        p_method, p_endpoint, p_user_id, inet_client_addr(),
        current_setting('app.user_agent', true),
        p_request_headers, p_request_body
    ) RETURNING request_id INTO v_request_id;
    
    RETURN v_request_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to update API response
CREATE OR REPLACE FUNCTION audit.update_api_response(
    p_request_id UUID,
    p_status INTEGER,
    p_response_time_ms INTEGER,
    p_response_size INTEGER DEFAULT NULL,
    p_error_details JSONB DEFAULT NULL
) RETURNS VOID AS $$
BEGIN
    UPDATE audit.api_requests
    SET response_status = p_status,
        response_time_ms = p_response_time_ms,
        response_size_bytes = p_response_size,
        error_details = p_error_details
    WHERE request_id = p_request_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to log security events
CREATE OR REPLACE FUNCTION audit.log_security_event(
    p_event_type VARCHAR,
    p_threat_level VARCHAR,
    p_description TEXT,
    p_indicators JSONB DEFAULT NULL,
    p_user_id UUID DEFAULT NULL
) RETURNS BIGINT AS $$
DECLARE
    v_event_id BIGINT;
BEGIN
    INSERT INTO audit.security_events (
        event_type, threat_level, description,
        indicators, user_id, ip_address
    ) VALUES (
        p_event_type, p_threat_level, p_description,
        p_indicators, p_user_id, inet_client_addr()
    ) RETURNING id INTO v_event_id;
    
    -- Also log to main audit log
    PERFORM audit.log_event(
        'security.' || p_event_type,
        'security_event',
        'detected',
        p_user_id,
        'security_event',
        v_event_id::UUID,
        jsonb_build_object(
            'threat_level', p_threat_level,
            'description', p_description
        ),
        CASE 
            WHEN p_threat_level IN ('HIGH', 'CRITICAL') THEN 'ERROR'
            WHEN p_threat_level = 'MEDIUM' THEN 'WARNING'
            ELSE 'INFO'
        END
    );
    
    RETURN v_event_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Views for audit analysis
CREATE OR REPLACE VIEW audit.recent_events AS
SELECT * FROM audit.audit_logs
WHERE timestamp > CURRENT_TIMESTAMP - INTERVAL '24 hours'
ORDER BY timestamp DESC;

CREATE OR REPLACE VIEW audit.failed_authentications AS
SELECT * FROM audit.audit_logs
WHERE event_type = 'auth.login.failed'
AND timestamp > CURRENT_TIMESTAMP - INTERVAL '1 hour'
ORDER BY timestamp DESC;

CREATE OR REPLACE VIEW audit.active_security_threats AS
SELECT * FROM audit.security_events
WHERE resolved = FALSE
AND threat_level IN ('HIGH', 'CRITICAL')
ORDER BY timestamp DESC;

-- Function to generate audit report
CREATE OR REPLACE FUNCTION audit.generate_report(
    p_start_date TIMESTAMPTZ,
    p_end_date TIMESTAMPTZ,
    p_report_type VARCHAR DEFAULT 'summary'
) RETURNS JSONB AS $$
DECLARE
    v_report JSONB;
BEGIN
    IF p_report_type = 'summary' THEN
        SELECT jsonb_build_object(
            'period', jsonb_build_object(
                'start', p_start_date,
                'end', p_end_date
            ),
            'total_events', COUNT(*),
            'events_by_type', (
                SELECT jsonb_object_agg(event_type, count)
                FROM (
                    SELECT event_type, COUNT(*) as count
                    FROM audit.audit_logs
                    WHERE timestamp BETWEEN p_start_date AND p_end_date
                    GROUP BY event_type
                ) t
            ),
            'events_by_severity', (
                SELECT jsonb_object_agg(severity, count)
                FROM (
                    SELECT severity, COUNT(*) as count
                    FROM audit.audit_logs
                    WHERE timestamp BETWEEN p_start_date AND p_end_date
                    GROUP BY severity
                ) t
            ),
            'unique_users', COUNT(DISTINCT user_id),
            'failed_auth_attempts', (
                SELECT COUNT(*)
                FROM audit.audit_logs
                WHERE event_type = 'auth.login.failed'
                AND timestamp BETWEEN p_start_date AND p_end_date
            ),
            'security_events', (
                SELECT COUNT(*)
                FROM audit.security_events
                WHERE timestamp BETWEEN p_start_date AND p_end_date
            )
        ) INTO v_report
        FROM audit.audit_logs
        WHERE timestamp BETWEEN p_start_date AND p_end_date;
    END IF;
    
    RETURN v_report;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Cleanup function for old audit data
CREATE OR REPLACE FUNCTION audit.cleanup_old_logs(
    p_retention_days INTEGER DEFAULT 90
) RETURNS INTEGER AS $$
DECLARE
    v_cutoff_date TIMESTAMPTZ;
    v_deleted_count INTEGER := 0;
BEGIN
    v_cutoff_date := CURRENT_TIMESTAMP - (p_retention_days || ' days')::INTERVAL;
    
    -- Delete old audit logs
    DELETE FROM audit.audit_logs
    WHERE timestamp < v_cutoff_date;
    GET DIAGNOSTICS v_deleted_count = ROW_COUNT;
    
    -- Delete old data changes
    DELETE FROM audit.data_changes
    WHERE timestamp < v_cutoff_date;
    
    -- Delete old API requests
    DELETE FROM audit.api_requests
    WHERE timestamp < v_cutoff_date;
    
    -- Delete resolved security events older than retention
    DELETE FROM audit.security_events
    WHERE resolved = TRUE
    AND resolved_at < v_cutoff_date;
    
    RETURN v_deleted_count;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Schedule cleanup (requires pg_cron)
-- SELECT cron.schedule('audit-cleanup', '0 2 * * *', 'SELECT audit.cleanup_old_logs();');

-- Grant permissions
GRANT USAGE ON SCHEMA audit TO auriel_admin;
GRANT SELECT ON ALL TABLES IN SCHEMA audit TO auriel_admin;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA audit TO auriel_admin;

-- Read-only access for analysts
GRANT USAGE ON SCHEMA audit TO auriel_analyst;
GRANT SELECT ON audit.recent_events TO auriel_analyst;
GRANT SELECT ON audit.failed_authentications TO auriel_analyst;
GRANT EXECUTE ON FUNCTION audit.generate_report TO auriel_analyst;