"""
Database schema for feedback collection system.
Stores performance metrics, ratings, and analytics data.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, JSON, Text, Index, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class VideoClip(Base):
    """Stores information about processed video clips."""
    __tablename__ = 'video_clips'
    
    id = Column(String(36), primary_key=True)  # UUID
    original_video_id = Column(String(36), nullable=False)
    title = Column(String(255))
    duration = Column(Float)  # seconds
    created_at = Column(DateTime, default=datetime.utcnow)
    processing_params = Column(JSON)  # Store processing parameters
    file_path = Column(String(500))
    thumbnail_path = Column(String(500))
    
    # Relationships
    performance_metrics = relationship("PerformanceMetric", back_populates="video_clip")
    feedback_entries = relationship("FeedbackEntry", back_populates="video_clip")
    
    # Indexes for fast lookups
    __table_args__ = (
        Index('idx_clip_created', 'created_at'),
        Index('idx_clip_video', 'original_video_id'),
    )


class PerformanceMetric(Base):
    """Stores platform-specific performance metrics."""
    __tablename__ = 'performance_metrics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    video_clip_id = Column(String(36), ForeignKey('video_clips.id'), nullable=False)
    platform = Column(String(50), nullable=False)  # youtube, tiktok, instagram, etc.
    metric_type = Column(String(50), nullable=False)  # views, likes, shares, comments, etc.
    value = Column(Float, nullable=False)
    recorded_at = Column(DateTime, default=datetime.utcnow)
    is_normalized = Column(Boolean, default=False)
    normalized_value = Column(Float)  # 0-1 scale
    
    # Relationship
    video_clip = relationship("VideoClip", back_populates="performance_metrics")
    
    # Indexes
    __table_args__ = (
        Index('idx_metric_clip', 'video_clip_id'),
        Index('idx_metric_platform', 'platform'),
        Index('idx_metric_type', 'metric_type'),
        Index('idx_metric_recorded', 'recorded_at'),
    )


class FeedbackEntry(Base):
    """Stores user feedback and ratings."""
    __tablename__ = 'feedback_entries'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    video_clip_id = Column(String(36), ForeignKey('video_clips.id'), nullable=False)
    rating = Column(Integer)  # 1-10 scale
    feedback_type = Column(String(50))  # quick_rating, detailed_form, bulk_import, api
    user_id = Column(String(100))  # Optional user identifier
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Multi-metric feedback stored as JSON
    metrics = Column(JSON)  # {engagement: 8, quality: 9, virality: 7, etc.}
    
    # Optional detailed feedback
    comments = Column(Text)
    tags = Column(JSON)  # ['trending', 'high-quality', 'needs-improvement']
    
    # Relationship
    video_clip = relationship("VideoClip", back_populates="feedback_entries")
    
    # Indexes
    __table_args__ = (
        Index('idx_feedback_clip', 'video_clip_id'),
        Index('idx_feedback_created', 'created_at'),
        Index('idx_feedback_rating', 'rating'),
    )


class PlatformMapping(Base):
    """Maps platform-specific metrics to standardized metrics."""
    __tablename__ = 'platform_mappings'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    platform = Column(String(50), nullable=False)
    platform_metric = Column(String(100), nullable=False)
    standard_metric = Column(String(100), nullable=False)
    conversion_factor = Column(Float, default=1.0)
    weight = Column(Float, default=1.0)  # Importance weight for this metric
    
    # Unique constraint
    __table_args__ = (
        Index('idx_platform_mapping', 'platform', 'platform_metric', unique=True),
    )


class ImportJob(Base):
    """Tracks bulk import jobs."""
    __tablename__ = 'import_jobs'
    
    id = Column(String(36), primary_key=True)  # UUID
    job_type = Column(String(50))  # csv, json, api_webhook
    status = Column(String(50))  # pending, processing, completed, failed
    file_path = Column(String(500))
    total_records = Column(Integer)
    processed_records = Column(Integer, default=0)
    failed_records = Column(Integer, default=0)
    error_log = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Indexes
    __table_args__ = (
        Index('idx_import_status', 'status'),
        Index('idx_import_created', 'created_at'),
    )


class LearningTrigger(Base):
    """Stores learning trigger configurations and history."""
    __tablename__ = 'learning_triggers'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    trigger_type = Column(String(50))  # threshold, scheduled, event, manual, emergency
    trigger_name = Column(String(100), unique=True)
    is_active = Column(Boolean, default=True)
    configuration = Column(JSON)  # Trigger-specific config
    last_triggered = Column(DateTime)
    trigger_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Trigger history
    trigger_events = relationship("TriggerEvent", back_populates="trigger")
    
    # Indexes
    __table_args__ = (
        Index('idx_trigger_type', 'trigger_type'),
        Index('idx_trigger_active', 'is_active'),
    )


class TriggerEvent(Base):
    """Records when learning triggers fire."""
    __tablename__ = 'trigger_events'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    trigger_id = Column(Integer, ForeignKey('learning_triggers.id'), nullable=False)
    triggered_at = Column(DateTime, default=datetime.utcnow)
    trigger_reason = Column(Text)
    metrics_snapshot = Column(JSON)  # Current metrics when triggered
    learning_job_id = Column(String(36))  # Reference to learning job
    status = Column(String(50))  # initiated, completed, failed
    
    # Relationship
    trigger = relationship("LearningTrigger", back_populates="trigger_events")
    
    # Indexes
    __table_args__ = (
        Index('idx_trigger_event_time', 'triggered_at'),
        Index('idx_trigger_event_trigger', 'trigger_id'),
    )


class AggregatedMetrics(Base):
    """Stores pre-computed aggregated metrics for faster queries."""
    __tablename__ = 'aggregated_metrics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    aggregation_type = Column(String(50))  # hourly, daily, weekly, platform
    aggregation_key = Column(String(100))  # e.g., '2024-01-07', 'tiktok'
    metric_name = Column(String(100))
    average_value = Column(Float)
    min_value = Column(Float)
    max_value = Column(Float)
    sum_value = Column(Float)
    count = Column(Integer)
    computed_at = Column(DateTime, default=datetime.utcnow)
    time_period_start = Column(DateTime)
    time_period_end = Column(DateTime)
    
    # Indexes
    __table_args__ = (
        Index('idx_agg_type_key', 'aggregation_type', 'aggregation_key'),
        Index('idx_agg_metric', 'metric_name'),
        Index('idx_agg_period', 'time_period_start', 'time_period_end'),
    )