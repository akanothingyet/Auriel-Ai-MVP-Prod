"""
Intelligence Database Schema for Auriel AI.
Comprehensive schema for learning system, pattern recognition, and model storage.
"""

from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, JSON, Text, 
    Index, ForeignKey, UniqueConstraint, CheckConstraint, Enum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from datetime import datetime
import uuid
import enum

Base = declarative_base()


class ContentType(enum.Enum):
    """Content type enumeration."""
    GAMING = "gaming"
    VLOG = "vlog"
    TUTORIAL = "tutorial"
    COMEDY = "comedy"
    MUSIC = "music"
    EDUCATIONAL = "educational"
    NEWS = "news"
    SPORTS = "sports"
    LIFESTYLE = "lifestyle"
    TECH = "tech"
    OTHER = "other"


class Platform(enum.Enum):
    """Social media platform enumeration."""
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    SNAPCHAT = "snapchat"
    LINKEDIN = "linkedin"
    TWITCH = "twitch"
    OTHER = "other"


class ModelStatus(enum.Enum):
    """ML model status enumeration."""
    TRAINING = "training"
    VALIDATING = "validating"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    FAILED = "failed"
    ARCHIVED = "archived"


# Core Intelligence Schema
class ClipPerformance(Base):
    """Comprehensive clip performance tracking with learning metrics."""
    __tablename__ = 'clip_performance'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    clip_id = Column(String(36), nullable=False)  # Reference to video_clips table
    platform = Column(Enum(Platform), nullable=False)
    content_type = Column(Enum(ContentType), nullable=False)
    
    # Performance metrics
    views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    engagement_rate = Column(Float)  # Calculated metric
    completion_rate = Column(Float)  # Percentage who watched to end
    virality_score = Column(Float)  # Custom virality calculation
    
    # Time-based metrics
    peak_hour = Column(Integer)  # Hour of day with most engagement
    velocity_1h = Column(Float)  # Views in first hour
    velocity_24h = Column(Float)  # Views in first 24 hours
    velocity_7d = Column(Float)  # Views in first 7 days
    
    # Advanced metrics
    sentiment_score = Column(Float)  # -1 to 1
    controversy_score = Column(Float)  # 0 to 1
    shareability_index = Column(Float)  # Custom metric
    audience_retention = Column(JSON)  # {time: retention_percentage}
    
    # Metadata
    posted_at = Column(DateTime)
    tracked_at = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    patterns = relationship("PatternInstance", back_populates="clip")
    ab_variants = relationship("ABTestVariant", back_populates="clip")
    learning_history = relationship("LearningHistory", back_populates="clip")
    
    __table_args__ = (
        Index('idx_clip_perf_clip', 'clip_id'),
        Index('idx_clip_perf_platform', 'platform'),
        Index('idx_clip_perf_content', 'content_type'),
        Index('idx_clip_perf_virality', 'virality_score'),
        Index('idx_clip_perf_posted', 'posted_at'),
    )


# Pattern Storage System
class PatternLibrary(Base):
    """Master library of all discovered patterns."""
    __tablename__ = 'pattern_library'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pattern_type = Column(String(50), nullable=False)  # hook, transition, audio, visual
    pattern_name = Column(String(200), nullable=False, unique=True)
    description = Column(Text)
    
    # Pattern data
    pattern_data = Column(JSONB if hasattr(JSONB, '__module__') else JSON)  # Structured pattern info
    feature_vector = Column(ARRAY(Float) if hasattr(ARRAY, '__module__') else JSON)  # For ML matching
    
    # Performance metrics
    avg_engagement = Column(Float)
    success_rate = Column(Float)  # Percentage of successful uses
    usage_count = Column(Integer, default=0)
    platform_scores = Column(JSON)  # {platform: score}
    
    # Evolution tracking
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    peak_date = Column(DateTime)
    is_trending = Column(Boolean, default=False)
    trend_velocity = Column(Float)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    instances = relationship("PatternInstance", back_populates="pattern")
    emotional_arcs = relationship("EmotionalArc", back_populates="pattern")
    
    __table_args__ = (
        Index('idx_pattern_type', 'pattern_type'),
        Index('idx_pattern_trending', 'is_trending'),
        Index('idx_pattern_success', 'success_rate'),
    )


class PatternInstance(Base):
    """Instances of patterns found in clips."""
    __tablename__ = 'pattern_instances'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pattern_id = Column(UUID(as_uuid=True), ForeignKey('pattern_library.id'), nullable=False)
    clip_id = Column(UUID(as_uuid=True), ForeignKey('clip_performance.id'), nullable=False)
    
    # Pattern details
    timestamp_start = Column(Float)  # Seconds
    timestamp_end = Column(Float)
    confidence_score = Column(Float)  # 0-1
    variant_data = Column(JSON)  # Specific variations
    
    # Impact metrics
    engagement_impact = Column(Float)  # Percentage change
    retention_impact = Column(Float)
    share_impact = Column(Float)
    
    # Relationships
    pattern = relationship("PatternLibrary", back_populates="instances")
    clip = relationship("ClipPerformance", back_populates="patterns")
    
    __table_args__ = (
        Index('idx_pattern_inst_pattern', 'pattern_id'),
        Index('idx_pattern_inst_clip', 'clip_id'),
    )


class EmotionalArc(Base):
    """Emotional arc templates and patterns."""
    __tablename__ = 'emotional_arcs'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    arc_name = Column(String(200), nullable=False, unique=True)
    pattern_id = Column(UUID(as_uuid=True), ForeignKey('pattern_library.id'))
    
    # Arc data
    arc_data = Column(JSON)  # {time: emotion_value}
    arc_type = Column(String(50))  # rise-fall, steady-rise, rollercoaster, etc.
    key_moments = Column(JSON)  # [{time, emotion, description}]
    
    # Performance
    avg_completion_rate = Column(Float)
    avg_engagement_rate = Column(Float)
    success_count = Column(Integer, default=0)
    
    # Platform optimization
    platform_performance = Column(JSON)  # {platform: {metric: value}}
    
    # Relationships
    pattern = relationship("PatternLibrary", back_populates="emotional_arcs")
    
    __table_args__ = (
        Index('idx_emotional_arc_type', 'arc_type'),
    )


class PlatformPattern(Base):
    """Platform-specific patterns and preferences."""
    __tablename__ = 'platform_patterns'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    platform = Column(Enum(Platform), nullable=False)
    pattern_category = Column(String(100), nullable=False)  # timing, style, content, etc.
    
    # Pattern details
    pattern_name = Column(String(200), nullable=False)
    pattern_rules = Column(JSON)  # Specific rules/parameters
    effectiveness_score = Column(Float)
    
    # Optimization data
    optimal_duration = Column(JSON)  # {min, max, sweet_spot}
    optimal_posting_times = Column(JSON)  # [hour_of_day]
    hashtag_patterns = Column(JSON)
    format_preferences = Column(JSON)
    
    # Algorithm insights
    algorithm_version = Column(String(50))
    boost_factors = Column(JSON)  # What the algorithm favors
    penalty_factors = Column(JSON)  # What the algorithm penalizes
    
    # Tracking
    discovered_at = Column(DateTime, default=datetime.utcnow)
    last_validated = Column(DateTime)
    confidence_level = Column(Float)
    
    __table_args__ = (
        UniqueConstraint('platform', 'pattern_name', name='uq_platform_pattern'),
        Index('idx_platform_pattern_platform', 'platform'),
        Index('idx_platform_pattern_category', 'pattern_category'),
    )


class ContentCategory(Base):
    """Content categorization with success patterns."""
    __tablename__ = 'content_categories'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category = Column(Enum(ContentType), nullable=False)
    subcategory = Column(String(100))
    
    # Success patterns
    success_patterns = Column(JSON)  # Common elements in successful content
    failure_patterns = Column(JSON)  # Common elements in failed content
    key_differentiators = Column(JSON)
    
    # Metrics
    avg_virality_score = Column(Float)
    total_clips = Column(Integer, default=0)
    success_rate = Column(Float)
    
    # Best practices
    best_practices = Column(JSON)
    recommended_length = Column(JSON)  # {platform: {min, max, optimal}}
    recommended_patterns = Column(JSON)  # Pattern IDs
    
    __table_args__ = (
        UniqueConstraint('category', 'subcategory', name='uq_content_category'),
        Index('idx_content_cat_category', 'category'),
    )


class SuccessMetric(Base):
    """Definition and tracking of success metrics."""
    __tablename__ = 'success_metrics'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    metric_name = Column(String(100), nullable=False, unique=True)
    metric_type = Column(String(50))  # engagement, reach, conversion, etc.
    
    # Calculation
    calculation_formula = Column(Text)  # How to calculate
    weight = Column(Float, default=1.0)  # Importance weight
    normalization_method = Column(String(50))
    
    # Thresholds
    success_threshold = Column(Float)
    failure_threshold = Column(Float)
    exceptional_threshold = Column(Float)
    
    # Platform variations
    platform_weights = Column(JSON)  # {platform: weight}
    platform_formulas = Column(JSON)  # {platform: formula}
    
    __table_args__ = (
        Index('idx_success_metric_type', 'metric_type'),
    )


class LearningHistory(Base):
    """Track learning evolution and improvements."""
    __tablename__ = 'learning_history'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    clip_id = Column(UUID(as_uuid=True), ForeignKey('clip_performance.id'))
    model_version_id = Column(UUID(as_uuid=True), ForeignKey('model_versions.id'))
    
    # Learning event
    event_type = Column(String(50))  # pattern_discovered, prediction_made, etc.
    event_data = Column(JSON)
    confidence_score = Column(Float)
    
    # Outcome
    prediction = Column(JSON)  # What was predicted
    actual = Column(JSON)  # What actually happened
    accuracy = Column(Float)  # How accurate was the prediction
    
    # Impact
    improvement_delta = Column(Float)  # Improvement over baseline
    learning_applied = Column(JSON)  # What was learned and applied
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    clip = relationship("ClipPerformance", back_populates="learning_history")
    model_version = relationship("ModelVersion", back_populates="learning_history")
    
    __table_args__ = (
        Index('idx_learning_hist_clip', 'clip_id'),
        Index('idx_learning_hist_model', 'model_version_id'),
        Index('idx_learning_hist_created', 'created_at'),
    )


class CrossContentLearning(Base):
    """Cross-content pattern correlations and learnings."""
    __tablename__ = 'cross_content_learning'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_content_type = Column(Enum(ContentType))
    target_content_type = Column(Enum(ContentType))
    
    # Pattern transfer
    transferable_patterns = Column(JSON)  # Pattern IDs that work across content
    adaptation_rules = Column(JSON)  # How to adapt patterns
    success_rate = Column(Float)
    
    # Insights
    key_insights = Column(JSON)
    surprising_correlations = Column(JSON)
    
    # Validation
    test_count = Column(Integer, default=0)
    validation_score = Column(Float)
    last_validated = Column(DateTime)
    
    __table_args__ = (
        UniqueConstraint('source_content_type', 'target_content_type', name='uq_cross_content'),
        Index('idx_cross_content_types', 'source_content_type', 'target_content_type'),
    )


class TrendEvolution(Base):
    """Track trend evolution and lifecycle."""
    __tablename__ = 'trend_evolution'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trend_name = Column(String(200), nullable=False)
    trend_type = Column(String(50))  # audio, visual, style, challenge, etc.
    
    # Lifecycle tracking
    first_detected = Column(DateTime)
    peak_date = Column(DateTime)
    decline_started = Column(DateTime)
    lifecycle_stage = Column(String(50))  # emerging, growing, peak, declining, dead
    
    # Metrics
    current_velocity = Column(Float)
    peak_velocity = Column(Float)
    adoption_rate = Column(Float)
    saturation_level = Column(Float)  # 0-1
    
    # Predictions
    predicted_peak = Column(DateTime)
    predicted_decline = Column(DateTime)
    longevity_score = Column(Float)
    
    # Related patterns
    associated_patterns = Column(JSON)  # Pattern IDs
    platform_adoption = Column(JSON)  # {platform: adoption_level}
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_trend_evo_stage', 'lifecycle_stage'),
        Index('idx_trend_evo_type', 'trend_type'),
    )


# Feedback Mechanism
class UserFeedback(Base):
    """Enhanced user feedback with detailed metrics."""
    __tablename__ = 'user_feedback'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    clip_id = Column(String(36), nullable=False)
    
    # Multi-metric ratings
    overall_rating = Column(Integer)  # 1-10
    engagement_rating = Column(Integer)
    quality_rating = Column(Integer)
    virality_rating = Column(Integer)
    creativity_rating = Column(Integer)
    
    # Detailed feedback
    liked_elements = Column(JSON)  # What worked
    disliked_elements = Column(JSON)  # What didn't work
    improvement_suggestions = Column(Text)
    
    # Comparison data
    compared_to_clips = Column(JSON)  # Other clip IDs for comparison
    preference_ranking = Column(Integer)  # If compared
    
    # Metadata
    user_id = Column(String(100))
    feedback_source = Column(String(50))  # manual, automated, imported
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_feedback_clip', 'clip_id'),
        Index('idx_user_feedback_rating', 'overall_rating'),
        Index('idx_user_feedback_created', 'created_at'),
    )


class ExternalMetric(Base):
    """Store imported external metrics."""
    __tablename__ = 'external_metrics'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    clip_id = Column(String(36), nullable=False)
    source = Column(String(100))  # Where the metric came from
    
    # Raw metrics
    raw_data = Column(JSON)  # Original format
    
    # Standardized metrics
    views = Column(Integer)
    likes = Column(Integer)
    shares = Column(Integer)
    comments = Column(Integer)
    custom_metrics = Column(JSON)
    
    # Import metadata
    import_batch_id = Column(String(36))
    imported_at = Column(DateTime, default=datetime.utcnow)
    data_timestamp = Column(DateTime)  # When the data was captured
    
    __table_args__ = (
        Index('idx_external_metric_clip', 'clip_id'),
        Index('idx_external_metric_source', 'source'),
        Index('idx_external_metric_imported', 'imported_at'),
    )


class ABTestVariant(Base):
    """A/B test variants for clips."""
    __tablename__ = 'ab_test_variants'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id = Column(String(36), nullable=False)
    clip_id = Column(UUID(as_uuid=True), ForeignKey('clip_performance.id'))
    variant_name = Column(String(100))
    
    # Variant details
    variant_type = Column(String(50))  # duration, style, hook, etc.
    variant_parameters = Column(JSON)  # What was changed
    
    # Performance
    performance_metrics = Column(JSON)
    conversion_rate = Column(Float)
    engagement_rate = Column(Float)
    
    # Statistical data
    sample_size = Column(Integer)
    confidence_level = Column(Float)
    p_value = Column(Float)
    is_winner = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Relationships
    clip = relationship("ClipPerformance", back_populates="ab_variants")
    results = relationship("ABTestResult", back_populates="variant")
    
    __table_args__ = (
        Index('idx_ab_variant_test', 'test_id'),
        Index('idx_ab_variant_clip', 'clip_id'),
    )


class ABTestResult(Base):
    """Detailed A/B test results and learnings."""
    __tablename__ = 'ab_test_results'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    variant_id = Column(UUID(as_uuid=True), ForeignKey('ab_test_variants.id'))
    
    # Results
    metric_name = Column(String(100))
    metric_value = Column(Float)
    baseline_value = Column(Float)
    improvement_percentage = Column(Float)
    
    # Statistical significance
    is_significant = Column(Boolean)
    confidence_interval = Column(JSON)  # {lower, upper}
    
    # Learnings
    key_insights = Column(JSON)
    recommendations = Column(JSON)
    
    # Relationships
    variant = relationship("ABTestVariant", back_populates="results")
    
    __table_args__ = (
        Index('idx_ab_result_variant', 'variant_id'),
        Index('idx_ab_result_metric', 'metric_name'),
    )


# ML Model Storage
class MLModel(Base):
    """ML model registry."""
    __tablename__ = 'ml_models'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name = Column(String(200), nullable=False, unique=True)
    model_type = Column(String(100))  # classification, regression, embedding, etc.
    target_metric = Column(String(100))  # What it predicts
    
    # Model details
    architecture = Column(JSON)  # Model architecture details
    hyperparameters = Column(JSON)
    feature_importance = Column(JSON)
    
    # Performance
    current_version_id = Column(UUID(as_uuid=True))
    best_performance = Column(Float)
    avg_inference_time = Column(Float)  # milliseconds
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    versions = relationship("ModelVersion", back_populates="model")
    
    __table_args__ = (
        Index('idx_ml_model_type', 'model_type'),
        Index('idx_ml_model_target', 'target_metric'),
    )


class ModelVersion(Base):
    """Version control for ML models."""
    __tablename__ = 'model_versions'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(UUID(as_uuid=True), ForeignKey('ml_models.id'), nullable=False)
    version_number = Column(String(50), nullable=False)
    
    # Model files
    model_path = Column(String(500))  # Path to saved model
    model_hash = Column(String(64))  # SHA256 hash for integrity
    model_size_mb = Column(Float)
    
    # Training details
    training_dataset_id = Column(UUID(as_uuid=True), ForeignKey('training_datasets.id'))
    training_duration = Column(Float)  # hours
    training_cost = Column(Float)  # Optional cost tracking
    
    # Performance metrics
    validation_accuracy = Column(Float)
    test_accuracy = Column(Float)
    precision = Column(Float)
    recall = Column(Float)
    f1_score = Column(Float)
    custom_metrics = Column(JSON)
    
    # Status
    status = Column(Enum(ModelStatus), default=ModelStatus.TRAINING)
    deployed_at = Column(DateTime)
    deprecated_at = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text)
    
    # Relationships
    model = relationship("MLModel", back_populates="versions")
    training_dataset = relationship("TrainingDataset", back_populates="model_versions")
    benchmarks = relationship("PerformanceBenchmark", back_populates="model_version")
    learning_history = relationship("LearningHistory", back_populates="model_version")
    
    __table_args__ = (
        UniqueConstraint('model_id', 'version_number', name='uq_model_version'),
        Index('idx_model_version_status', 'status'),
        Index('idx_model_version_created', 'created_at'),
    )


class TrainingDataset(Base):
    """Training datasets for ML models."""
    __tablename__ = 'training_datasets'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_name = Column(String(200), nullable=False)
    
    # Dataset details
    total_samples = Column(Integer)
    positive_samples = Column(Integer)
    negative_samples = Column(Integer)
    features_count = Column(Integer)
    
    # Data splits
    train_split = Column(Float, default=0.7)
    validation_split = Column(Float, default=0.15)
    test_split = Column(Float, default=0.15)
    
    # Storage
    data_path = Column(String(500))
    preprocessed_path = Column(String(500))
    data_hash = Column(String(64))  # For integrity
    
    # Quality metrics
    data_quality_score = Column(Float)
    class_balance = Column(JSON)
    feature_statistics = Column(JSON)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    source_description = Column(Text)
    
    # Relationships
    model_versions = relationship("ModelVersion", back_populates="training_dataset")
    
    __table_args__ = (
        Index('idx_training_dataset_name', 'dataset_name'),
        Index('idx_training_dataset_created', 'created_at'),
    )


class PerformanceBenchmark(Base):
    """Model performance benchmarks."""
    __tablename__ = 'performance_benchmarks'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_version_id = Column(UUID(as_uuid=True), ForeignKey('model_versions.id'))
    benchmark_name = Column(String(200))
    
    # Benchmark conditions
    test_conditions = Column(JSON)  # Environment, hardware, etc.
    test_dataset = Column(String(200))
    sample_size = Column(Integer)
    
    # Performance metrics
    accuracy = Column(Float)
    latency_p50 = Column(Float)  # milliseconds
    latency_p95 = Column(Float)
    latency_p99 = Column(Float)
    throughput = Column(Float)  # predictions per second
    
    # Resource usage
    cpu_usage = Column(Float)  # percentage
    memory_usage = Column(Float)  # MB
    gpu_usage = Column(Float)  # percentage
    
    # Comparison
    baseline_model_id = Column(UUID(as_uuid=True))
    improvement_percentage = Column(Float)
    
    # Metadata
    benchmarked_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    model_version = relationship("ModelVersion", back_populates="benchmarks")
    
    __table_args__ = (
        Index('idx_perf_benchmark_model', 'model_version_id'),
        Index('idx_perf_benchmark_name', 'benchmark_name'),
    )


class ModelComparison(Base):
    """Store model comparison results."""
    __tablename__ = 'model_comparisons'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    comparison_name = Column(String(200))
    
    # Models being compared
    model_a_id = Column(UUID(as_uuid=True), ForeignKey('model_versions.id'))
    model_b_id = Column(UUID(as_uuid=True), ForeignKey('model_versions.id'))
    
    # Comparison results
    metric_comparisons = Column(JSON)  # {metric: {model_a, model_b, winner}}
    overall_winner = Column(String(1))  # 'A' or 'B'
    confidence_level = Column(Float)
    
    # Statistical tests
    statistical_tests = Column(JSON)  # Test results
    
    # Recommendations
    recommendation = Column(Text)
    switch_impact = Column(JSON)  # Expected impact of switching
    
    # Metadata
    compared_at = Column(DateTime, default=datetime.utcnow)
    compared_by = Column(String(100))
    
    __table_args__ = (
        Index('idx_model_comp_models', 'model_a_id', 'model_b_id'),
    )


# Add indexes for complex queries
Index('idx_clip_perf_trending', ClipPerformance.virality_score, ClipPerformance.velocity_24h)
Index('idx_pattern_success_trending', PatternLibrary.success_rate, PatternLibrary.is_trending)
Index('idx_model_version_performance', ModelVersion.status, ModelVersion.validation_accuracy)