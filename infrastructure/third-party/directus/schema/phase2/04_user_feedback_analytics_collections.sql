-- Phase 2.1: User Feedback and Analytics Collections (4 collections)
-- These collections capture user interactions, feedback, and analytics

-- 1. user_analytics: Comprehensive user behavior analytics
CREATE TABLE IF NOT EXISTS user_analytics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id UUID NOT NULL,
    event_type VARCHAR(100) NOT NULL, -- 'page_view', 'video_upload', 'clip_generation', 'export', etc.
    event_category VARCHAR(50), -- 'navigation', 'creation', 'analysis', 'export', 'settings'
    event_action VARCHAR(100), -- specific action taken
    event_label VARCHAR(255), -- additional context
    event_value JSONB DEFAULT '{}', -- flexible event data
    timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    -- Session information
    session_start TIMESTAMPTZ,
    session_duration_seconds INTEGER,
    page_views_in_session INTEGER DEFAULT 1,
    is_bounce BOOLEAN DEFAULT false,
    
    -- User context
    user_agent TEXT,
    ip_hash VARCHAR(64), -- hashed for privacy
    country_code VARCHAR(2),
    region VARCHAR(100),
    city VARCHAR(100),
    device_type VARCHAR(50), -- 'desktop', 'mobile', 'tablet'
    device_brand VARCHAR(50),
    os_name VARCHAR(50),
    os_version VARCHAR(20),
    browser_name VARCHAR(50),
    browser_version VARCHAR(20),
    screen_resolution VARCHAR(20),
    viewport_size VARCHAR(20),
    
    -- Engagement metrics
    time_on_page_seconds INTEGER,
    scroll_depth_percent INTEGER,
    clicks_count INTEGER DEFAULT 0,
    interactions_count INTEGER DEFAULT 0,
    
    -- Feature usage
    features_used JSONB DEFAULT '[]', -- array of feature names used
    tools_accessed JSONB DEFAULT '[]', -- array of tools accessed
    ai_systems_invoked JSONB DEFAULT '[]', -- which AI systems were used
    
    -- Performance metrics
    page_load_time_ms INTEGER,
    api_response_times JSONB DEFAULT '{}', -- API call response times
    client_errors JSONB DEFAULT '[]', -- any client-side errors
    
    -- Referral information
    referrer_url TEXT,
    referrer_type VARCHAR(50), -- 'direct', 'search', 'social', 'email', 'other'
    utm_source VARCHAR(100),
    utm_medium VARCHAR(100),
    utm_campaign VARCHAR(100),
    utm_term VARCHAR(100),
    utm_content VARCHAR(100),
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Partitioned by month for efficient storage
CREATE INDEX idx_user_analytics_user ON user_analytics(user_id);
CREATE INDEX idx_user_analytics_session ON user_analytics(session_id);
CREATE INDEX idx_user_analytics_timestamp ON user_analytics(timestamp);
CREATE INDEX idx_user_analytics_event ON user_analytics(event_type, event_category);
CREATE INDEX idx_user_analytics_device ON user_analytics(device_type);
CREATE INDEX idx_user_analytics_location ON user_analytics(country_code);

-- 2. content_performance: Track performance of generated content
CREATE TABLE IF NOT EXISTS content_performance (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content_id UUID NOT NULL, -- can reference generated_clips or video_projects
    content_type VARCHAR(50) NOT NULL, -- 'generated_clip', 'full_video', 'thumbnail', 'caption'
    user_id UUID NOT NULL REFERENCES users(id),
    platform VARCHAR(50) NOT NULL, -- 'youtube', 'tiktok', 'instagram', 'twitter', etc.
    
    -- Publishing information
    published_at TIMESTAMPTZ,
    publish_status VARCHAR(50), -- 'draft', 'scheduled', 'published', 'removed'
    platform_post_id VARCHAR(255), -- external platform ID
    platform_url TEXT,
    
    -- Performance metrics (updated periodically)
    views_count BIGINT DEFAULT 0,
    likes_count BIGINT DEFAULT 0,
    comments_count BIGINT DEFAULT 0,
    shares_count BIGINT DEFAULT 0,
    saves_count BIGINT DEFAULT 0,
    
    -- Engagement rates
    engagement_rate DECIMAL(5,2), -- (likes + comments + shares) / views
    view_duration_avg_seconds DECIMAL(10,2),
    completion_rate DECIMAL(5,2), -- percentage who watched to end
    click_through_rate DECIMAL(5,2),
    
    -- Virality metrics
    viral_velocity DECIMAL(10,2), -- views per hour in first 24h
    share_ratio DECIMAL(5,2), -- shares per 100 views
    comment_sentiment_score DECIMAL(3,2), -- -1 to 1
    virality_score DECIMAL(3,2), -- 0 to 1 composite score
    
    -- Audience metrics
    audience_demographics JSONB DEFAULT '{}', -- age, gender, location breakdown
    peak_viewing_hours JSONB DEFAULT '[]', -- when most views occur
    traffic_sources JSONB DEFAULT '{}', -- where views come from
    audience_retention_curve JSONB DEFAULT '[]', -- retention at each timestamp
    
    -- Revenue metrics (if applicable)
    revenue_generated DECIMAL(10,2) DEFAULT 0,
    revenue_currency VARCHAR(3) DEFAULT 'USD',
    monetization_type VARCHAR(50), -- 'ads', 'sponsorship', 'product_placement'
    cpm_rate DECIMAL(10,2), -- cost per thousand impressions
    
    -- Pattern analysis
    successful_patterns JSONB DEFAULT '[]', -- patterns that worked well
    failed_patterns JSONB DEFAULT '[]', -- patterns that didn't work
    optimization_suggestions JSONB DEFAULT '[]', -- AI-generated suggestions
    
    -- Tracking
    last_metrics_update TIMESTAMPTZ,
    metrics_update_frequency_hours INTEGER DEFAULT 24,
    data_quality_score DECIMAL(3,2), -- confidence in metrics accuracy
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_content_performance_content ON content_performance(content_id);
CREATE INDEX idx_content_performance_user ON content_performance(user_id);
CREATE INDEX idx_content_performance_platform ON content_performance(platform);
CREATE INDEX idx_content_performance_viral ON content_performance(virality_score);
CREATE INDEX idx_content_performance_published ON content_performance(published_at);

-- 3. user_preferences: Store user preferences and settings
CREATE TABLE IF NOT EXISTS user_preferences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    preference_category VARCHAR(50) NOT NULL, -- 'ui', 'processing', 'export', 'notifications', 'ai'
    
    -- UI Preferences
    theme VARCHAR(20) DEFAULT 'light', -- 'light', 'dark', 'auto'
    language VARCHAR(10) DEFAULT 'en',
    timezone VARCHAR(50) DEFAULT 'UTC',
    date_format VARCHAR(20) DEFAULT 'YYYY-MM-DD',
    time_format VARCHAR(20) DEFAULT '24h',
    
    -- Processing Preferences
    default_video_quality VARCHAR(20) DEFAULT '1080p',
    default_export_format VARCHAR(20) DEFAULT 'mp4',
    auto_process_uploads BOOLEAN DEFAULT false,
    preferred_processing_speed VARCHAR(20) DEFAULT 'balanced', -- 'fast', 'balanced', 'quality'
    
    -- AI Preferences
    ai_creativity_level INTEGER DEFAULT 5, -- 1-10 scale
    content_style_preferences JSONB DEFAULT '[]', -- preferred styles
    avoid_content_types JSONB DEFAULT '[]', -- content to avoid
    target_platforms JSONB DEFAULT '[]', -- preferred platforms
    target_audience JSONB DEFAULT '{}', -- audience preferences
    
    -- Pattern Preferences
    favorite_patterns JSONB DEFAULT '[]', -- manually selected patterns
    blocked_patterns JSONB DEFAULT '[]', -- patterns to avoid
    pattern_sensitivity VARCHAR(20) DEFAULT 'medium', -- 'low', 'medium', 'high'
    
    -- Export Preferences
    watermark_enabled BOOLEAN DEFAULT true,
    watermark_position VARCHAR(20) DEFAULT 'bottom-right',
    default_thumbnail_style VARCHAR(50),
    auto_generate_captions BOOLEAN DEFAULT true,
    caption_style JSONB DEFAULT '{}',
    
    -- Notification Preferences
    email_notifications BOOLEAN DEFAULT true,
    push_notifications BOOLEAN DEFAULT false,
    notification_frequency VARCHAR(20) DEFAULT 'daily', -- 'instant', 'hourly', 'daily', 'weekly'
    notification_types JSONB DEFAULT '{}', -- which notifications to receive
    
    -- Privacy Preferences
    analytics_enabled BOOLEAN DEFAULT true,
    share_usage_data BOOLEAN DEFAULT false,
    public_profile BOOLEAN DEFAULT false,
    show_in_leaderboard BOOLEAN DEFAULT true,
    
    -- Workspace Preferences
    default_project_template VARCHAR(100),
    auto_save_interval_seconds INTEGER DEFAULT 300,
    keyboard_shortcuts JSONB DEFAULT '{}', -- custom shortcuts
    recently_used JSONB DEFAULT '{}', -- recently used items
    pinned_items JSONB DEFAULT '[]', -- pinned projects/clips
    
    -- Advanced Preferences
    api_access_enabled BOOLEAN DEFAULT false,
    developer_mode BOOLEAN DEFAULT false,
    experimental_features BOOLEAN DEFAULT false,
    custom_integrations JSONB DEFAULT '{}',
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_user_preferences_user ON user_preferences(user_id);
CREATE INDEX idx_user_preferences_category ON user_preferences(preference_category);

-- 4. feedback_surveys: Structured feedback collection
CREATE TABLE IF NOT EXISTS feedback_surveys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    survey_type VARCHAR(50) NOT NULL, -- 'nps', 'feature', 'usability', 'satisfaction'
    survey_version VARCHAR(20) DEFAULT '1.0',
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    session_id UUID,
    
    -- Survey metadata
    trigger_event VARCHAR(100), -- what triggered this survey
    trigger_context JSONB DEFAULT '{}', -- context when triggered
    presented_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    time_to_complete_seconds INTEGER,
    completion_rate DECIMAL(5,2), -- percentage of survey completed
    
    -- Core metrics
    nps_score INTEGER CHECK (nps_score >= 0 AND nps_score <= 10),
    satisfaction_score INTEGER CHECK (satisfaction_score >= 1 AND satisfaction_score <= 5),
    ease_of_use_score INTEGER CHECK (ease_of_use_score >= 1 AND ease_of_use_score <= 5),
    value_score INTEGER CHECK (value_score >= 1 AND value_score <= 5),
    likelihood_to_continue INTEGER CHECK (likelihood_to_continue >= 1 AND likelihood_to_continue <= 5),
    
    -- Feature-specific feedback
    feature_ratings JSONB DEFAULT '{}', -- {feature_name: rating}
    most_valuable_features JSONB DEFAULT '[]', -- array of feature names
    least_valuable_features JSONB DEFAULT '[]', -- array of feature names
    missing_features TEXT, -- free text for feature requests
    
    -- Usability feedback
    biggest_pain_points TEXT,
    improvement_suggestions TEXT,
    confusing_areas JSONB DEFAULT '[]', -- areas user found confusing
    
    -- Open feedback
    general_comments TEXT,
    testimonial TEXT, -- if user provides testimonial
    can_contact BOOLEAN DEFAULT false, -- can we follow up
    can_use_testimonial BOOLEAN DEFAULT false,
    
    -- Categorization
    sentiment_score DECIMAL(3,2), -- -1 to 1 from text analysis
    feedback_categories JSONB DEFAULT '[]', -- auto-categorized topics
    priority_level VARCHAR(20), -- 'low', 'medium', 'high', 'critical'
    requires_followup BOOLEAN DEFAULT false,
    followup_completed BOOLEAN DEFAULT false,
    followup_notes TEXT,
    
    -- Response metadata
    device_type VARCHAR(50),
    browser_info JSONB DEFAULT '{}',
    location_country VARCHAR(2),
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_feedback_surveys_user ON feedback_surveys(user_id);
CREATE INDEX idx_feedback_surveys_type ON feedback_surveys(survey_type);
CREATE INDEX idx_feedback_surveys_completed ON feedback_surveys(completed_at);
CREATE INDEX idx_feedback_surveys_nps ON feedback_surveys(nps_score);
CREATE INDEX idx_feedback_surveys_sentiment ON feedback_surveys(sentiment_score);
CREATE INDEX idx_feedback_surveys_priority ON feedback_surveys(priority_level);

-- Create aggregated analytics views
CREATE MATERIALIZED VIEW user_engagement_summary AS
SELECT 
    user_id,
    DATE(timestamp) as date,
    COUNT(DISTINCT session_id) as sessions,
    COUNT(*) as total_events,
    COUNT(DISTINCT event_type) as unique_events,
    AVG(time_on_page_seconds) as avg_time_on_page,
    MAX(session_duration_seconds) as longest_session,
    COUNT(DISTINCT CASE WHEN event_category = 'creation' THEN event_action END) as creation_actions,
    COUNT(DISTINCT CASE WHEN ai_systems_invoked::text != '[]' THEN session_id END) as ai_sessions
FROM user_analytics
GROUP BY user_id, DATE(timestamp);

CREATE INDEX idx_engagement_summary_user_date ON user_engagement_summary(user_id, date);

-- Triggers
CREATE TRIGGER update_user_analytics_updated_at BEFORE UPDATE ON user_analytics
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_content_performance_updated_at BEFORE UPDATE ON content_performance
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_user_preferences_updated_at BEFORE UPDATE ON user_preferences
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_feedback_surveys_updated_at BEFORE UPDATE ON feedback_surveys
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Comments
COMMENT ON TABLE user_analytics IS 'Comprehensive user behavior analytics and event tracking';
COMMENT ON TABLE content_performance IS 'Track performance metrics of content across platforms';
COMMENT ON TABLE user_preferences IS 'Store user preferences and personalized settings';
COMMENT ON TABLE feedback_surveys IS 'Structured feedback collection from users';
COMMENT ON MATERIALIZED VIEW user_engagement_summary IS 'Daily aggregated user engagement metrics';