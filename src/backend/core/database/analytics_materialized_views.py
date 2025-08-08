"""
Analytics Materialized Views Implementation
==========================================

Implements comprehensive materialized views for analytics based on the current
database schema including video analysis, user engagement, and performance metrics.
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import timedelta

from .materialized_view_manager import MaterializedViewManager, MaterializedViewSpec
from .postgres_config import PostgreSQLConfig

logger = logging.getLogger(__name__)


@dataclass
class AnalyticsViewDefinition:
    """Definition for analytics-specific materialized views"""
    name: str
    description: str
    refresh_interval_hours: int
    estimated_rows: int
    business_value: str


class AnalyticsMaterializedViews:
    """
    Comprehensive analytics materialized views implementation
    
    Creates and manages materialized views optimized for:
    - Video performance analytics
    - User engagement metrics
    - Content analysis aggregations
    - Platform-specific insights
    - Real-time dashboards
    """
    
    # Analytics view definitions
    ANALYTICS_VIEW_DEFINITIONS = {
        'video_performance_dashboard': AnalyticsViewDefinition(
            name='mv_video_performance_dashboard',
            description='Comprehensive video performance metrics for dashboards',
            refresh_interval_hours=1,
            estimated_rows=50000,
            business_value='Real-time video performance tracking and optimization'
        ),
        
        'user_engagement_analytics': AnalyticsViewDefinition(
            name='mv_user_engagement_analytics',
            description='Detailed user engagement patterns and behavior analytics',
            refresh_interval_hours=2,
            estimated_rows=10000,
            business_value='User behavior insights and retention optimization'
        ),
        
        'content_analysis_summary': AnalyticsViewDefinition(
            name='mv_content_analysis_summary',
            description='Aggregated content analysis results for pattern identification',
            refresh_interval_hours=4,
            estimated_rows=25000,
            business_value='Content pattern identification and optimization recommendations'
        ),
        
        'platform_performance_trends': AnalyticsViewDefinition(
            name='mv_platform_performance_trends',
            description='Platform-specific performance trends and benchmarks',
            refresh_interval_hours=6,
            estimated_rows=15000,
            business_value='Platform optimization and content strategy insights'
        ),
        
        'viral_content_analysis': AnalyticsViewDefinition(
            name='mv_viral_content_analysis',
            description='Analysis of viral content patterns and characteristics',
            refresh_interval_hours=12,
            estimated_rows=5000,
            business_value='Viral content pattern identification and prediction'
        ),
        
        'content_moderation_insights': AnalyticsViewDefinition(
            name='mv_content_moderation_insights',
            description='Content safety and moderation analytics',
            refresh_interval_hours=2,
            estimated_rows=20000,
            business_value='Content safety monitoring and compliance tracking'
        ),
        
        'audio_visual_analytics': AnalyticsViewDefinition(
            name='mv_audio_visual_analytics',
            description='Comprehensive audio and visual content analysis metrics',
            refresh_interval_hours=8,
            estimated_rows=30000,
            business_value='Content quality optimization and technical insights'
        ),
        
        'user_feedback_intelligence': AnalyticsViewDefinition(
            name='mv_user_feedback_intelligence',
            description='Aggregated user feedback and satisfaction analytics',
            refresh_interval_hours=6,
            estimated_rows=8000,
            business_value='Product improvement insights and user satisfaction tracking'
        )
    }
    
    def __init__(self, db_config: PostgreSQLConfig, view_manager: MaterializedViewManager):
        self.db_config = db_config
        self.view_manager = view_manager
        
        # Analytics view specifications
        self.analytics_views: Dict[str, MaterializedViewSpec] = {}
        
        # Initialize analytics views
        self._initialize_analytics_views()
        
        logger.info("AnalyticsMaterializedViews initialized with comprehensive analytics views")
    
    def _initialize_analytics_views(self):
        """Initialize all analytics materialized view specifications"""
        
        # 1. Video Performance Dashboard View
        self.analytics_views['video_performance_dashboard'] = MaterializedViewSpec(
            view_name='mv_video_performance_dashboard',
            base_query="""
                SELECT 
                    v.id as video_id,
                    v.title,
                    v.filename,
                    v.duration,
                    v.file_size,
                    v.user_id,
                    u.username,
                    
                    -- Video Analysis Metrics
                    COUNT(DISTINCT vs.id) as segment_count,
                    AVG(vs.engagement_score) as avg_segment_engagement,
                    MAX(vs.engagement_score) as max_segment_engagement,
                    
                    -- Scene Analysis Metrics
                    COUNT(DISTINCT sa.id) as scene_count,
                    AVG(sa.viral_potential_score) as avg_viral_potential,
                    COUNT(DISTINCT sa.scene_type) as unique_scene_types,
                    
                    -- Audio Analysis Quality
                    AVG(aa.audio_quality_score) as avg_audio_quality,
                    AVG(aa.speech_clarity_score) as avg_speech_clarity,
                    AVG(aa.music_match_score) as avg_music_match,
                    COUNT(DISTINCT aa.language_detected) as languages_detected,
                    
                    -- Motion Analysis
                    AVG(ma.motion_intensity) as avg_motion_intensity,
                    AVG(ma.camera_shake_score) as avg_camera_shake,
                    COUNT(CASE WHEN ma.stabilization_needed THEN 1 END) as segments_needing_stabilization,
                    
                    -- Content Moderation
                    AVG(cm.safety_score) as avg_safety_score,
                    MIN(cm.safety_score) as min_safety_score,
                    COUNT(DISTINCT cm.age_rating) as age_ratings_count,
                    cm.moderation_status,
                    
                    -- Content Performance (if available)
                    COALESCE(AVG(cp.views_count), 0) as avg_views,
                    COALESCE(AVG(cp.engagement_rate), 0) as avg_engagement_rate,
                    COALESCE(AVG(cp.virality_score), 0) as avg_virality_score,
                    COALESCE(SUM(cp.likes_count), 0) as total_likes,
                    COALESCE(SUM(cp.shares_count), 0) as total_shares,
                    
                    -- Timestamps
                    v.created_at as upload_date,
                    v.updated_at as last_modified,
                    DATE_TRUNC('day', v.created_at) as upload_day,
                    DATE_TRUNC('week', v.created_at) as upload_week,
                    DATE_TRUNC('month', v.created_at) as upload_month,
                    
                    -- Performance Indicators
                    CASE 
                        WHEN AVG(sa.viral_potential_score) > 0.7 THEN 'High Viral Potential'
                        WHEN AVG(sa.viral_potential_score) > 0.4 THEN 'Medium Viral Potential'
                        ELSE 'Low Viral Potential'
                    END as viral_potential_category,
                    
                    CASE 
                        WHEN AVG(vs.engagement_score) > 0.8 THEN 'Highly Engaging'
                        WHEN AVG(vs.engagement_score) > 0.5 THEN 'Moderately Engaging'
                        ELSE 'Low Engagement'
                    END as engagement_category,
                    
                    CASE 
                        WHEN MIN(cm.safety_score) >= 0.9 THEN 'Safe'
                        WHEN MIN(cm.safety_score) >= 0.7 THEN 'Needs Review'
                        ELSE 'High Risk'
                    END as safety_category
                    
                FROM videos v
                LEFT JOIN users u ON v.user_id = u.id
                LEFT JOIN video_segments vs ON v.id = vs.video_id
                LEFT JOIN scene_analysis sa ON vs.id = sa.segment_id
                LEFT JOIN audio_analysis aa ON v.id = aa.video_id
                LEFT JOIN motion_analysis ma ON v.id = ma.video_id
                LEFT JOIN content_moderation cm ON v.id = cm.video_id
                LEFT JOIN content_performance cp ON v.id = cp.content_id AND cp.content_type = 'full_video'
                
                WHERE v.deleted_at IS NULL
                
                GROUP BY 
                    v.id, v.title, v.filename, v.duration, v.file_size, v.user_id, 
                    u.username, v.created_at, v.updated_at, cm.moderation_status
            """,
            refresh_strategy='scheduled',
            refresh_interval='0 */1 * * *',  # Every hour
            dependencies=['videos', 'users', 'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation', 'content_performance'],
            estimated_size='200MB',
            access_patterns=['dashboard', 'video_analytics', 'performance_monitoring']
        )
        
        # 2. User Engagement Analytics View
        self.analytics_views['user_engagement_analytics'] = MaterializedViewSpec(
            view_name='mv_user_engagement_analytics',
            base_query="""
                SELECT 
                    u.id as user_id,
                    u.username,
                    u.email,
                    u.subscription_tier,
                    u.created_at as signup_date,
                    
                    -- Video Activity
                    COUNT(DISTINCT v.id) as total_videos,
                    COUNT(DISTINCT CASE WHEN v.created_at >= CURRENT_DATE - INTERVAL '7 days' THEN v.id END) as videos_last_7_days,
                    COUNT(DISTINCT CASE WHEN v.created_at >= CURRENT_DATE - INTERVAL '30 days' THEN v.id END) as videos_last_30_days,
                    
                    -- User Analytics Aggregation
                    COUNT(DISTINCT ua.session_id) as total_sessions,
                    COUNT(DISTINCT CASE WHEN ua.timestamp >= CURRENT_DATE - INTERVAL '7 days' THEN ua.session_id END) as sessions_last_7_days,
                    COUNT(DISTINCT ua.event_type) as unique_event_types,
                    AVG(ua.session_duration_seconds) as avg_session_duration,
                    SUM(ua.time_on_page_seconds) as total_time_spent,
                    AVG(ua.scroll_depth_percent) as avg_scroll_depth,
                    
                    -- Feature Usage
                    JSONB_AGG(DISTINCT jsonb_array_elements_text(ua.features_used)) FILTER (WHERE ua.features_used IS NOT NULL) as all_features_used,
                    JSONB_AGG(DISTINCT jsonb_array_elements_text(ua.ai_systems_invoked)) FILTER (WHERE ua.ai_systems_invoked IS NOT NULL) as ai_systems_used,
                    
                    -- Device and Location Insights
                    MODE() WITHIN GROUP (ORDER BY ua.device_type) as primary_device_type,
                    MODE() WITHIN GROUP (ORDER BY ua.country_code) as primary_country,
                    COUNT(DISTINCT ua.device_type) as device_types_used,
                    
                    -- User Preferences Analysis
                    up.theme,
                    up.language,
                    up.ai_creativity_level,
                    up.pattern_sensitivity,
                    up.auto_process_uploads,
                    
                    -- Feedback and Satisfaction
                    AVG(fs.nps_score) as avg_nps_score,
                    AVG(fs.satisfaction_score) as avg_satisfaction_score,
                    AVG(fs.ease_of_use_score) as avg_ease_of_use_score,
                    COUNT(fs.id) as feedback_surveys_completed,
                    
                    -- Content Performance Impact
                    AVG(cp.views_count) as avg_content_views,
                    AVG(cp.engagement_rate) as avg_content_engagement,
                    AVG(cp.virality_score) as avg_content_virality,
                    SUM(cp.revenue_generated) as total_revenue_generated,
                    
                    -- Engagement Scoring
                    CASE 
                        WHEN COUNT(DISTINCT v.id) >= 10 AND AVG(ua.session_duration_seconds) > 1800 THEN 'Power User'
                        WHEN COUNT(DISTINCT v.id) >= 5 AND AVG(ua.session_duration_seconds) > 900 THEN 'Active User'
                        WHEN COUNT(DISTINCT v.id) >= 1 AND AVG(ua.session_duration_seconds) > 300 THEN 'Regular User'
                        ELSE 'New User'
                    END as user_engagement_tier,
                    
                    -- Time-based Metrics
                    DATE_TRUNC('month', u.created_at) as signup_month,
                    EXTRACT(days FROM CURRENT_DATE - MAX(ua.timestamp)) as days_since_last_activity,
                    MAX(ua.timestamp) as last_activity_date,
                    
                    -- Calculated at view refresh time
                    CURRENT_TIMESTAMP as analytics_updated_at
                    
                FROM users u
                LEFT JOIN videos v ON u.id = v.user_id AND v.deleted_at IS NULL
                LEFT JOIN user_analytics ua ON u.id = ua.user_id
                LEFT JOIN user_preferences up ON u.id = up.user_id
                LEFT JOIN feedback_surveys fs ON u.id = fs.user_id AND fs.completed_at IS NOT NULL
                LEFT JOIN content_performance cp ON v.id = cp.content_id AND cp.user_id = u.id
                
                WHERE u.is_active = true
                
                GROUP BY 
                    u.id, u.username, u.email, u.subscription_tier, u.created_at,
                    up.theme, up.language, up.ai_creativity_level, up.pattern_sensitivity, up.auto_process_uploads
            """,
            refresh_strategy='scheduled',
            refresh_interval='0 */2 * * *',  # Every 2 hours
            dependencies=['users', 'videos', 'user_analytics', 'user_preferences', 'feedback_surveys', 'content_performance'],
            estimated_size='100MB',
            access_patterns=['user_dashboard', 'engagement_analytics', 'user_segmentation']
        )
        
        # 3. Content Analysis Summary View
        self.analytics_views['content_analysis_summary'] = MaterializedViewSpec(
            view_name='mv_content_analysis_summary',
            base_query="""
                SELECT 
                    -- Content Identification
                    v.id as video_id,
                    v.title,
                    v.duration,
                    v.user_id,
                    
                    -- Comprehensive Analysis Aggregation
                    COUNT(DISTINCT vs.id) as total_segments,
                    
                    -- Scene Analysis Patterns
                    JSONB_AGG(DISTINCT sa.scene_type) FILTER (WHERE sa.scene_type IS NOT NULL) as scene_types_detected,
                    JSONB_AGG(DISTINCT sa.lighting_conditions) FILTER (WHERE sa.lighting_conditions IS NOT NULL) as lighting_conditions,
                    JSONB_AGG(DISTINCT sa.camera_movement) FILTER (WHERE sa.camera_movement IS NOT NULL) as camera_movements,
                    JSONB_AGG(DISTINCT sa.shot_type) FILTER (WHERE sa.shot_type IS NOT NULL) as shot_types,
                    
                    -- Visual Analysis
                    AVG(sa.detected_faces) as avg_faces_per_scene,
                    MAX(sa.detected_faces) as max_faces_in_scene,
                    AVG(sa.viral_potential_score) as avg_scene_viral_potential,
                    
                    -- Audio Content Analysis
                    JSONB_AGG(DISTINCT aa.language_detected) FILTER (WHERE aa.language_detected IS NOT NULL) as languages_detected,
                    AVG(aa.audio_quality_score) as avg_audio_quality,
                    AVG(aa.speech_clarity_score) as avg_speech_clarity,
                    AVG(aa.music_match_score) as avg_music_match,
                    
                    -- Motion Dynamics
                    JSONB_AGG(DISTINCT ma.motion_type) FILTER (WHERE ma.motion_type IS NOT NULL) as motion_types,
                    AVG(ma.motion_intensity) as avg_motion_intensity,
                    AVG(ma.camera_shake_score) as avg_camera_shake,
                    COUNT(CASE WHEN ma.stabilization_needed THEN 1 END) as segments_needing_stabilization,
                    AVG(ma.engagement_correlation) as avg_motion_engagement_correlation,
                    
                    -- Content Safety and Compliance
                    AVG(cm.safety_score) as avg_safety_score,
                    AVG(cm.violence_score) as avg_violence_score,
                    AVG(cm.adult_content_score) as avg_adult_content_score,
                    AVG(cm.hate_speech_score) as avg_hate_speech_score,
                    AVG(cm.misinformation_score) as avg_misinformation_score,
                    MODE() WITHIN GROUP (ORDER BY cm.age_rating) as primary_age_rating,
                    MODE() WITHIN GROUP (ORDER BY cm.moderation_status) as moderation_status,
                    
                    -- Content Classification
                    CASE 
                        WHEN AVG(sa.viral_potential_score) > 0.8 THEN 'High Viral Potential'
                        WHEN AVG(sa.viral_potential_score) > 0.6 THEN 'Good Viral Potential'
                        WHEN AVG(sa.viral_potential_score) > 0.4 THEN 'Moderate Viral Potential'
                        ELSE 'Low Viral Potential'
                    END as viral_potential_tier,
                    
                    CASE 
                        WHEN AVG(aa.audio_quality_score) > 0.8 AND AVG(sa.viral_potential_score) > 0.6 THEN 'Premium Quality'
                        WHEN AVG(aa.audio_quality_score) > 0.6 AND AVG(sa.viral_potential_score) > 0.4 THEN 'Good Quality'
                        WHEN AVG(aa.audio_quality_score) > 0.4 OR AVG(sa.viral_potential_score) > 0.3 THEN 'Fair Quality'
                        ELSE 'Needs Improvement'
                    END as overall_quality_tier,
                    
                    -- Technical Insights
                    v.file_size,
                    ROUND((v.file_size::FLOAT / (v.duration * 1000))::NUMERIC, 2) as bitrate_estimate,
                    
                    -- Timestamps
                    v.created_at,
                    v.updated_at,
                    DATE_TRUNC('day', v.created_at) as analysis_date,
                    CURRENT_TIMESTAMP as summary_generated_at
                    
                FROM videos v
                LEFT JOIN video_segments vs ON v.id = vs.video_id
                LEFT JOIN scene_analysis sa ON vs.id = sa.segment_id
                LEFT JOIN audio_analysis aa ON v.id = aa.video_id
                LEFT JOIN motion_analysis ma ON v.id = ma.video_id
                LEFT JOIN content_moderation cm ON v.id = cm.video_id
                
                WHERE v.deleted_at IS NULL
                AND (vs.id IS NOT NULL OR aa.id IS NOT NULL OR ma.id IS NOT NULL OR cm.id IS NOT NULL)
                
                GROUP BY 
                    v.id, v.title, v.duration, v.user_id, v.file_size, v.created_at, v.updated_at
            """,
            refresh_strategy='scheduled',
            refresh_interval='0 */4 * * *',  # Every 4 hours
            dependencies=['videos', 'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation'],
            estimated_size='150MB',
            access_patterns=['content_analytics', 'pattern_analysis', 'quality_insights']
        )
        
        # 4. Platform Performance Trends View
        self.analytics_views['platform_performance_trends'] = MaterializedViewSpec(
            view_name='mv_platform_performance_trends',
            base_query="""
                SELECT 
                    cp.platform,
                    DATE_TRUNC('day', cp.published_at) as performance_date,
                    DATE_TRUNC('week', cp.published_at) as performance_week,
                    DATE_TRUNC('month', cp.published_at) as performance_month,
                    
                    -- Content Volume
                    COUNT(DISTINCT cp.content_id) as total_content_published,
                    COUNT(DISTINCT cp.user_id) as unique_creators,
                    
                    -- Performance Metrics
                    SUM(cp.views_count) as total_views,
                    AVG(cp.views_count) as avg_views_per_content,
                    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY cp.views_count) as median_views,
                    PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY cp.views_count) as p90_views,
                    
                    -- Engagement Metrics
                    SUM(cp.likes_count) as total_likes,
                    SUM(cp.comments_count) as total_comments,
                    SUM(cp.shares_count) as total_shares,
                    AVG(cp.engagement_rate) as avg_engagement_rate,
                    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY cp.engagement_rate) as median_engagement_rate,
                    
                    -- Virality Analysis
                    AVG(cp.virality_score) as avg_virality_score,
                    COUNT(CASE WHEN cp.virality_score > 0.8 THEN 1 END) as viral_content_count,
                    COUNT(CASE WHEN cp.virality_score > 0.6 THEN 1 END) as high_performing_content_count,
                    AVG(CASE WHEN cp.virality_score > 0.8 THEN cp.views_count END) as avg_viral_views,
                    AVG(cp.viral_velocity) as avg_viral_velocity,
                    
                    -- Audience Engagement
                    AVG(cp.view_duration_avg_seconds) as avg_view_duration,
                    AVG(cp.completion_rate) as avg_completion_rate,
                    AVG(cp.click_through_rate) as avg_click_through_rate,
                    AVG(cp.comment_sentiment_score) as avg_comment_sentiment,
                    
                    -- Revenue Metrics
                    SUM(cp.revenue_generated) as total_revenue,
                    AVG(cp.revenue_generated) as avg_revenue_per_content,
                    AVG(cp.cpm_rate) as avg_cpm_rate,
                    COUNT(CASE WHEN cp.revenue_generated > 0 THEN 1 END) as monetized_content_count,
                    
                    -- Performance Trends
                    LAG(AVG(cp.views_count), 1) OVER (
                        PARTITION BY cp.platform 
                        ORDER BY DATE_TRUNC('day', cp.published_at)
                    ) as prev_day_avg_views,
                    
                    LAG(AVG(cp.engagement_rate), 1) OVER (
                        PARTITION BY cp.platform 
                        ORDER BY DATE_TRUNC('day', cp.published_at)
                    ) as prev_day_avg_engagement,
                    
                    -- Platform Insights
                    CASE cp.platform
                        WHEN 'youtube' THEN 'Long-form Focus'
                        WHEN 'tiktok' THEN 'Short-form Viral'
                        WHEN 'instagram' THEN 'Visual Engagement'
                        WHEN 'twitter' THEN 'Real-time Discussion'
                        ELSE 'Multi-platform'
                    END as platform_strategy,
                    
                    -- Performance Categories
                    CASE 
                        WHEN AVG(cp.virality_score) > 0.7 THEN 'High Viral Platform'
                        WHEN AVG(cp.virality_score) > 0.4 THEN 'Moderate Viral Platform'
                        ELSE 'Low Viral Platform'
                    END as viral_performance_category,
                    
                    CASE 
                        WHEN AVG(cp.engagement_rate) > 0.1 THEN 'High Engagement Platform'
                        WHEN AVG(cp.engagement_rate) > 0.05 THEN 'Moderate Engagement Platform'
                        ELSE 'Low Engagement Platform'
                    END as engagement_performance_category,
                    
                    -- Updated timestamp
                    CURRENT_TIMESTAMP as trends_updated_at
                    
                FROM content_performance cp
                WHERE cp.published_at IS NOT NULL
                AND cp.published_at >= CURRENT_DATE - INTERVAL '90 days'
                
                GROUP BY cp.platform, DATE_TRUNC('day', cp.published_at), 
                         DATE_TRUNC('week', cp.published_at), DATE_TRUNC('month', cp.published_at)
                
                HAVING COUNT(DISTINCT cp.content_id) >= 3  -- Minimum content for meaningful trends
                
                ORDER BY cp.platform, performance_date DESC
            """,
            refresh_strategy='scheduled',
            refresh_interval='0 */6 * * *',  # Every 6 hours
            dependencies=['content_performance'],
            estimated_size='75MB',
            access_patterns=['platform_analytics', 'trend_analysis', 'competitive_insights']
        )
        
        # 5. Viral Content Analysis View
        self.analytics_views['viral_content_analysis'] = MaterializedViewSpec(
            view_name='mv_viral_content_analysis',
            base_query="""
                SELECT 
                    v.id as video_id,
                    v.title,
                    v.duration,
                    v.user_id,
                    u.username,
                    
                    -- Viral Performance Metrics
                    cp.platform,
                    cp.views_count,
                    cp.engagement_rate,
                    cp.virality_score,
                    cp.viral_velocity,
                    cp.share_ratio,
                    cp.comment_sentiment_score,
                    
                    -- Content Analysis Factors
                    AVG(sa.viral_potential_score) as avg_scene_viral_potential,
                    COUNT(DISTINCT sa.scene_type) as unique_scene_types,
                    JSONB_AGG(DISTINCT sa.scene_type) as scene_types_present,
                    JSONB_AGG(DISTINCT sa.lighting_conditions) as lighting_conditions,
                    JSONB_AGG(DISTINCT sa.camera_movement) as camera_movements,
                    
                    -- Audio Characteristics
                    AVG(aa.audio_quality_score) as avg_audio_quality,
                    AVG(aa.music_match_score) as avg_music_match,
                    JSONB_AGG(DISTINCT aa.language_detected) as languages_in_content,
                    
                    -- Motion Dynamics
                    AVG(ma.motion_intensity) as avg_motion_intensity,
                    JSONB_AGG(DISTINCT ma.motion_type) as motion_types_present,
                    AVG(ma.engagement_correlation) as motion_engagement_correlation,
                    
                    -- Safety and Compliance
                    AVG(cm.safety_score) as avg_safety_score,
                    cm.age_rating,
                    cm.moderation_status,
                    
                    -- Viral Success Patterns
                    CASE 
                        WHEN cp.virality_score > 0.9 THEN 'Mega Viral'
                        WHEN cp.virality_score > 0.8 THEN 'Highly Viral'
                        WHEN cp.virality_score > 0.6 THEN 'Moderately Viral'
                        ELSE 'Trending'
                    END as viral_tier,
                    
                    -- Success Factor Analysis
                    CASE 
                        WHEN AVG(sa.viral_potential_score) > 0.8 AND AVG(aa.music_match_score) > 0.7 THEN 'Visual + Audio Excellence'
                        WHEN AVG(sa.viral_potential_score) > 0.8 THEN 'Strong Visual Appeal'
                        WHEN AVG(aa.music_match_score) > 0.7 THEN 'Strong Audio Appeal'
                        WHEN AVG(ma.motion_intensity) > 0.7 THEN 'High Motion Energy'
                        ELSE 'Other Factors'
                    END as primary_viral_factor,
                    
                    -- Timing Analysis
                    cp.published_at,
                    EXTRACT(hour FROM cp.published_at) as publish_hour,
                    EXTRACT(dow FROM cp.published_at) as publish_day_of_week,
                    DATE_TRUNC('month', cp.published_at) as publish_month,
                    
                    -- Performance Evolution
                    cp.viral_velocity as early_momentum,
                    cp.views_count / NULLIF(EXTRACT(epoch FROM (CURRENT_TIMESTAMP - cp.published_at)) / 3600, 0) as current_hourly_rate,
                    
                    -- Creator Insights
                    ROW_NUMBER() OVER (PARTITION BY v.user_id ORDER BY cp.virality_score DESC) as user_viral_rank,
                    
                    CURRENT_TIMESTAMP as analysis_updated_at
                    
                FROM content_performance cp
                JOIN videos v ON cp.content_id = v.id
                LEFT JOIN users u ON v.user_id = u.id
                LEFT JOIN video_segments vs ON v.id = vs.video_id
                LEFT JOIN scene_analysis sa ON vs.id = sa.segment_id
                LEFT JOIN audio_analysis aa ON v.id = aa.video_id
                LEFT JOIN motion_analysis ma ON v.id = ma.video_id
                LEFT JOIN content_moderation cm ON v.id = cm.video_id
                
                WHERE cp.virality_score >= 0.6  -- Focus on viral content
                AND cp.published_at >= CURRENT_DATE - INTERVAL '30 days'
                AND v.deleted_at IS NULL
                
                GROUP BY 
                    v.id, v.title, v.duration, v.user_id, u.username,
                    cp.platform, cp.views_count, cp.engagement_rate, cp.virality_score,
                    cp.viral_velocity, cp.share_ratio, cp.comment_sentiment_score,
                    cp.published_at, cm.age_rating, cm.moderation_status
                
                ORDER BY cp.virality_score DESC, cp.viral_velocity DESC
            """,
            refresh_strategy='scheduled',
            refresh_interval='0 */12 * * *',  # Every 12 hours
            dependencies=['content_performance', 'videos', 'users', 'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation'],
            estimated_size='50MB',
            access_patterns=['viral_analysis', 'content_optimization', 'creator_insights']
        )
        
        logger.info(f"Initialized {len(self.analytics_views)} analytics materialized view specifications")
    
    def deploy_all_analytics_views(self) -> Dict[str, bool]:
        """Deploy all analytics materialized views"""
        results = {}
        
        logger.info("Starting deployment of all analytics materialized views...")
        
        for view_key, view_spec in self.analytics_views.items():
            try:
                logger.info(f"Deploying analytics view: {view_key}")
                success = self.view_manager.create_materialized_view(view_spec, force_recreate=False)
                results[view_key] = success
                
                if success:
                    logger.info(f"✅ Successfully deployed analytics view: {view_key}")
                else:
                    logger.warning(f"⚠️ Failed to deploy analytics view: {view_key}")
                    
            except Exception as e:
                logger.error(f"❌ Error deploying analytics view {view_key}: {e}")
                results[view_key] = False
        
        successful_deployments = sum(1 for success in results.values() if success)
        total_views = len(results)
        
        logger.info(f"Analytics views deployment completed: {successful_deployments}/{total_views} successful")
        
        return results
    
    def refresh_all_analytics_views(self) -> Dict[str, bool]:
        """Refresh all analytics materialized views"""
        results = {}
        
        logger.info("Starting refresh of all analytics materialized views...")
        
        for view_key, view_spec in self.analytics_views.items():
            try:
                logger.info(f"Refreshing analytics view: {view_key}")
                refresh_result = self.view_manager.refresh_view(view_spec.view_name, trigger_reason="manual_analytics_refresh")
                results[view_key] = refresh_result.success
                
                if refresh_result.success:
                    logger.info(f"✅ Successfully refreshed analytics view: {view_key} ({refresh_result.rows_affected} rows in {refresh_result.duration_seconds:.2f}s)")
                else:
                    logger.error(f"❌ Failed to refresh analytics view: {view_key} - {refresh_result.error_message}")
                    
            except Exception as e:
                logger.error(f"❌ Error refreshing analytics view {view_key}: {e}")
                results[view_key] = False
        
        successful_refreshes = sum(1 for success in results.values() if success)
        total_views = len(results)
        
        logger.info(f"Analytics views refresh completed: {successful_refreshes}/{total_views} successful")
        
        return results
    
    def get_analytics_view_health(self) -> Dict[str, Any]:
        """Get health status of all analytics views"""
        health_report = {
            'view_count': len(self.analytics_views),
            'views': {},
            'overall_health': 'healthy',
            'last_check': None
        }
        
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                for view_key, view_spec in self.analytics_views.items():
                    view_name = view_spec.view_name
                    
                    # Check if view exists
                    cursor.execute("""
                        SELECT COUNT(*) FROM information_schema.tables 
                        WHERE table_name = %s AND table_type = 'VIEW'
                    """, (view_name,))
                    
                    view_exists = cursor.fetchone()[0] > 0
                    
                    if view_exists:
                        # Get view statistics
                        cursor.execute(f"""
                            SELECT 
                                COUNT(*) as row_count,
                                pg_size_pretty(pg_total_relation_size('{view_name}')) as size_pretty,
                                pg_total_relation_size('{view_name}') as size_bytes
                        """)
                        
                        stats = cursor.fetchone()
                        
                        # Get last refresh info
                        cursor.execute("""
                            SELECT last_refresh, last_refresh_duration, status
                            FROM mv_manager.view_metadata 
                            WHERE view_name = %s
                        """, (view_name,))
                        
                        refresh_info = cursor.fetchone()
                        
                        health_report['views'][view_key] = {
                            'exists': True,
                            'row_count': stats[0] if stats else 0,
                            'size_pretty': stats[1] if stats else 'Unknown',
                            'size_bytes': stats[2] if stats else 0,
                            'last_refresh': refresh_info[0] if refresh_info else None,
                            'last_refresh_duration': refresh_info[1] if refresh_info else None,
                            'status': refresh_info[2] if refresh_info else 'unknown',
                            'definition': self.ANALYTICS_VIEW_DEFINITIONS.get(view_key)
                        }
                        
                    else:
                        health_report['views'][view_key] = {
                            'exists': False,
                            'status': 'missing',
                            'definition': self.ANALYTICS_VIEW_DEFINITIONS.get(view_key)
                        }
                        health_report['overall_health'] = 'degraded'
                
                health_report['last_check'] = logger.info("Analytics view health check completed")
                
        except Exception as e:
            logger.error(f"Error checking analytics view health: {e}")
            health_report['overall_health'] = 'error'
            health_report['error'] = str(e)
        
        return health_report
    
    def get_analytics_insights(self) -> Dict[str, Any]:
        """Get insights from analytics materialized views"""
        insights = {
            'video_performance': {},
            'user_engagement': {},
            'content_patterns': {},
            'platform_trends': {},
            'viral_analysis': {}
        }
        
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                
                # Video Performance Insights
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_videos,
                        AVG(avg_viral_potential) as overall_avg_viral_potential,
                        COUNT(CASE WHEN viral_potential_category = 'High Viral Potential' THEN 1 END) as high_viral_videos,
                        COUNT(CASE WHEN engagement_category = 'Highly Engaging' THEN 1 END) as highly_engaging_videos,
                        COUNT(CASE WHEN safety_category = 'Safe' THEN 1 END) as safe_videos
                    FROM mv_video_performance_dashboard
                    WHERE upload_date >= CURRENT_DATE - INTERVAL '30 days'
                """)
                
                video_stats = cursor.fetchone()
                if video_stats:
                    insights['video_performance'] = {
                        'total_videos_30_days': video_stats[0],
                        'avg_viral_potential': float(video_stats[1] or 0),
                        'high_viral_videos': video_stats[2],
                        'highly_engaging_videos': video_stats[3],
                        'safe_videos': video_stats[4]
                    }
                
                # User Engagement Insights
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_active_users,
                        COUNT(CASE WHEN user_engagement_tier = 'Power User' THEN 1 END) as power_users,
                        AVG(avg_session_duration) as overall_avg_session_duration,
                        AVG(total_videos) as avg_videos_per_user,
                        AVG(avg_nps_score) as overall_nps_score
                    FROM mv_user_engagement_analytics
                    WHERE days_since_last_activity <= 30
                """)
                
                user_stats = cursor.fetchone()
                if user_stats:
                    insights['user_engagement'] = {
                        'active_users_30_days': user_stats[0],
                        'power_users': user_stats[1],
                        'avg_session_duration_seconds': float(user_stats[2] or 0),
                        'avg_videos_per_user': float(user_stats[3] or 0),
                        'nps_score': float(user_stats[4] or 0)
                    }
                
                # Platform Performance Insights
                cursor.execute("""
                    SELECT 
                        platform,
                        SUM(total_views) as platform_total_views,
                        AVG(avg_engagement_rate) as platform_avg_engagement,
                        SUM(viral_content_count) as platform_viral_content
                    FROM mv_platform_performance_trends
                    WHERE performance_date >= CURRENT_DATE - INTERVAL '7 days'
                    GROUP BY platform
                    ORDER BY platform_total_views DESC
                """)
                
                platform_stats = cursor.fetchall()
                insights['platform_trends'] = [
                    {
                        'platform': row[0],
                        'total_views_7_days': row[1],
                        'avg_engagement_rate': float(row[2] or 0),
                        'viral_content_count': row[3]
                    }
                    for row in platform_stats
                ]
                
                logger.info("Analytics insights generated successfully")
                
        except Exception as e:
            logger.error(f"Error generating analytics insights: {e}")
            insights['error'] = str(e)
        
        return insights


def initialize_analytics_materialized_views(db_config: PostgreSQLConfig, view_manager: MaterializedViewManager) -> AnalyticsMaterializedViews:
    """
    Initialize and deploy analytics materialized views
    
    Args:
        db_config: PostgreSQL database configuration
        view_manager: Materialized view manager instance
        
    Returns:
        AnalyticsMaterializedViews instance with deployed views
    """
    analytics_views = AnalyticsMaterializedViews(db_config, view_manager)
    
    # Deploy all analytics views
    deployment_results = analytics_views.deploy_all_analytics_views()
    
    # Log results
    successful_deployments = sum(1 for success in deployment_results.values() if success)
    total_views = len(deployment_results)
    
    if successful_deployments == total_views:
        logger.info(f"✅ All {total_views} analytics materialized views deployed successfully")
    else:
        logger.warning(f"⚠️ {successful_deployments}/{total_views} analytics materialized views deployed successfully")
    
    return analytics_views