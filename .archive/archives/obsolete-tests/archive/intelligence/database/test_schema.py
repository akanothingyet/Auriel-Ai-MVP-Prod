"""
Tests for intelligence database schema.
"""

import uuid
from datetime import datetime, timedelta
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.intelligence.database.schema import (
    Base, ClipPerformance, PatternLibrary, PatternInstance,
    EmotionalArc, PlatformPattern, ContentCategory, SuccessMetric,
    LearningHistory, CrossContentLearning, TrendEvolution,
    UserFeedback, ExternalMetric, ABTestVariant, ABTestResult,
    MLModel, ModelVersion, TrainingDataset, PerformanceBenchmark,
    ContentType, Platform, ModelStatus
)


@pytest.fixture
def db_session():
    """Create a test database session."""
    # Use in-memory SQLite for tests
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    yield session
    
    session.close()
    engine.dispose()


class TestClipPerformance:
    """Test ClipPerformance model."""
    
    def test_create_clip_performance(self, db_session):
        """Test creating a clip performance record."""
        clip = ClipPerformance(
            clip_id="test-clip-123",
            platform=Platform.YOUTUBE,
            content_type=ContentType.GAMING,
            views=10000,
            likes=500,
            shares=100,
            comments=50,
            engagement_rate=0.065,
            completion_rate=0.75,
            virality_score=8.5,
            posted_at=datetime.utcnow()
        )
        
        db_session.add(clip)
        db_session.commit()
        
        # Verify
        saved_clip = db_session.query(ClipPerformance).first()
        assert saved_clip is not None
        assert saved_clip.clip_id == "test-clip-123"
        assert saved_clip.platform == Platform.YOUTUBE
        assert saved_clip.views == 10000
        assert saved_clip.virality_score == 8.5
    
    def test_clip_relationships(self, db_session):
        """Test clip performance relationships."""
        # Create clip
        clip = ClipPerformance(
            clip_id="test-clip-456",
            platform=Platform.TIKTOK,
            content_type=ContentType.COMEDY
        )
        db_session.add(clip)
        
        # Create pattern and instance
        pattern = PatternLibrary(
            pattern_type="hook",
            pattern_name="fast_cut_intro",
            avg_engagement=0.85
        )
        db_session.add(pattern)
        db_session.flush()
        
        pattern_instance = PatternInstance(
            pattern_id=pattern.id,
            clip_id=clip.id,
            timestamp_start=0.0,
            timestamp_end=3.0,
            confidence_score=0.95
        )
        db_session.add(pattern_instance)
        db_session.commit()
        
        # Verify relationships
        saved_clip = db_session.query(ClipPerformance).first()
        assert len(saved_clip.patterns) == 1
        assert saved_clip.patterns[0].confidence_score == 0.95


class TestPatternStorage:
    """Test pattern storage system."""
    
    def test_pattern_library(self, db_session):
        """Test pattern library creation."""
        pattern = PatternLibrary(
            pattern_type="visual",
            pattern_name="zoom_transition",
            description="Quick zoom in transition",
            pattern_data={"speed": "fast", "direction": "in"},
            feature_vector=[0.1, 0.2, 0.3, 0.4],
            avg_engagement=0.78,
            success_rate=0.82,
            usage_count=150
        )
        
        db_session.add(pattern)
        db_session.commit()
        
        saved = db_session.query(PatternLibrary).first()
        assert saved.pattern_name == "zoom_transition"
        assert saved.pattern_data["speed"] == "fast"
        assert len(saved.feature_vector) == 4
    
    def test_emotional_arc(self, db_session):
        """Test emotional arc storage."""
        arc = EmotionalArc(
            arc_name="rise_and_fall",
            arc_type="dramatic",
            arc_data={
                "0": 0.2,
                "25": 0.6,
                "50": 0.9,
                "75": 0.4,
                "100": 0.1
            },
            key_moments=[
                {"time": 50, "emotion": "peak", "description": "Climax"},
                {"time": 100, "emotion": "resolution", "description": "End"}
            ],
            avg_completion_rate=0.85,
            avg_engagement_rate=0.72
        )
        
        db_session.add(arc)
        db_session.commit()
        
        saved = db_session.query(EmotionalArc).first()
        assert saved.arc_name == "rise_and_fall"
        assert saved.arc_data["50"] == 0.9
        assert len(saved.key_moments) == 2
    
    def test_platform_pattern(self, db_session):
        """Test platform-specific patterns."""
        pattern = PlatformPattern(
            platform=Platform.TIKTOK,
            pattern_category="timing",
            pattern_name="quick_hook",
            pattern_rules={
                "max_intro_seconds": 3,
                "hook_type": "question"
            },
            effectiveness_score=0.89,
            optimal_duration={"min": 15, "max": 60, "sweet_spot": 30},
            optimal_posting_times=[12, 17, 20],
            algorithm_version="v2024.1"
        )
        
        db_session.add(pattern)
        db_session.commit()
        
        saved = db_session.query(PlatformPattern).first()
        assert saved.platform == Platform.TIKTOK
        assert saved.optimal_duration["sweet_spot"] == 30
        assert 17 in saved.optimal_posting_times


class TestFeedbackMechanism:
    """Test feedback and rating systems."""
    
    def test_user_feedback(self, db_session):
        """Test user feedback storage."""
        feedback = UserFeedback(
            clip_id="test-clip-789",
            overall_rating=8,
            engagement_rating=9,
            quality_rating=7,
            virality_rating=8,
            creativity_rating=9,
            liked_elements=["music", "transitions", "hook"],
            disliked_elements=["length"],
            improvement_suggestions="Could be shorter for better retention",
            user_id="user123"
        )
        
        db_session.add(feedback)
        db_session.commit()
        
        saved = db_session.query(UserFeedback).first()
        assert saved.overall_rating == 8
        assert "music" in saved.liked_elements
        assert saved.improvement_suggestions is not None
    
    def test_ab_testing(self, db_session):
        """Test A/B testing framework."""
        # Create clip
        clip = ClipPerformance(
            clip_id="test-ab-clip",
            platform=Platform.YOUTUBE,
            content_type=ContentType.TUTORIAL
        )
        db_session.add(clip)
        db_session.flush()
        
        # Create variant
        variant = ABTestVariant(
            test_id="test-001",
            clip_id=clip.id,
            variant_name="shorter_intro",
            variant_type="duration",
            variant_parameters={"intro_length": 5},
            performance_metrics={"views": 5000, "retention": 0.8},
            conversion_rate=0.12,
            engagement_rate=0.08,
            sample_size=1000,
            confidence_level=0.95,
            p_value=0.03,
            is_winner=True
        )
        db_session.add(variant)
        db_session.flush()
        
        # Create result
        result = ABTestResult(
            variant_id=variant.id,
            metric_name="retention",
            metric_value=0.8,
            baseline_value=0.65,
            improvement_percentage=23.1,
            is_significant=True,
            confidence_interval={"lower": 0.75, "upper": 0.85}
        )
        db_session.add(result)
        db_session.commit()
        
        # Verify
        saved_variant = db_session.query(ABTestVariant).first()
        assert saved_variant.is_winner is True
        assert saved_variant.p_value == 0.03
        assert len(saved_variant.results) == 1
        assert saved_variant.results[0].improvement_percentage == 23.1


class TestMLModelStorage:
    """Test ML model versioning and storage."""
    
    def test_ml_model_creation(self, db_session):
        """Test creating ML models."""
        model = MLModel(
            model_name="virality_predictor_v1",
            model_type="regression",
            target_metric="virality_score",
            architecture={
                "layers": [512, 256, 128, 1],
                "activation": "relu",
                "optimizer": "adam"
            },
            hyperparameters={
                "learning_rate": 0.001,
                "batch_size": 32,
                "epochs": 100
            }
        )
        
        db_session.add(model)
        db_session.commit()
        
        saved = db_session.query(MLModel).first()
        assert saved.model_name == "virality_predictor_v1"
        assert saved.architecture["layers"][0] == 512
        assert saved.hyperparameters["learning_rate"] == 0.001
    
    def test_model_versioning(self, db_session):
        """Test model version control."""
        # Create model
        model = MLModel(
            model_name="pattern_detector",
            model_type="classification"
        )
        db_session.add(model)
        db_session.flush()
        
        # Create dataset
        dataset = TrainingDataset(
            dataset_name="patterns_2024_01",
            total_samples=50000,
            positive_samples=20000,
            negative_samples=30000,
            features_count=128,
            data_quality_score=0.92
        )
        db_session.add(dataset)
        db_session.flush()
        
        # Create version
        version = ModelVersion(
            model_id=model.id,
            version_number="1.0.0",
            model_path="/models/pattern_detector_v1.pt",
            model_hash="abc123def456",
            model_size_mb=125.5,
            training_dataset_id=dataset.id,
            training_duration=2.5,
            validation_accuracy=0.92,
            test_accuracy=0.89,
            precision=0.91,
            recall=0.88,
            f1_score=0.895,
            status=ModelStatus.ACTIVE
        )
        db_session.add(version)
        db_session.commit()
        
        # Verify
        saved_version = db_session.query(ModelVersion).first()
        assert saved_version.version_number == "1.0.0"
        assert saved_version.status == ModelStatus.ACTIVE
        assert saved_version.f1_score == 0.895
        assert saved_version.training_dataset is not None
    
    def test_performance_benchmark(self, db_session):
        """Test performance benchmarking."""
        # Create model and version
        model = MLModel(model_name="test_model", model_type="classification")
        db_session.add(model)
        db_session.flush()
        
        version = ModelVersion(
            model_id=model.id,
            version_number="1.0.0",
            status=ModelStatus.ACTIVE
        )
        db_session.add(version)
        db_session.flush()
        
        # Create benchmark
        benchmark = PerformanceBenchmark(
            model_version_id=version.id,
            benchmark_name="production_load_test",
            test_conditions={
                "hardware": "GPU V100",
                "batch_size": 64,
                "concurrency": 10
            },
            test_dataset="production_sample_1k",
            sample_size=1000,
            accuracy=0.91,
            latency_p50=15.2,
            latency_p95=28.5,
            latency_p99=45.3,
            throughput=250.5,
            cpu_usage=45.2,
            memory_usage=2048.5,
            gpu_usage=78.3
        )
        db_session.add(benchmark)
        db_session.commit()
        
        # Verify
        saved = db_session.query(PerformanceBenchmark).first()
        assert saved.benchmark_name == "production_load_test"
        assert saved.throughput == 250.5
        assert saved.latency_p99 == 45.3


class TestCrossContentLearning:
    """Test cross-content learning features."""
    
    def test_cross_content_patterns(self, db_session):
        """Test cross-content pattern storage."""
        learning = CrossContentLearning(
            source_content_type=ContentType.GAMING,
            target_content_type=ContentType.TUTORIAL,
            transferable_patterns=["quick_cuts", "energy_music", "hook_question"],
            adaptation_rules={
                "quick_cuts": {"reduce_speed_by": 0.7},
                "energy_music": {"volume_adjustment": -3}
            },
            success_rate=0.73,
            key_insights=[
                "Gaming energy works for tutorial intros",
                "Slower pace needed for explanation sections"
            ],
            test_count=45,
            validation_score=0.81
        )
        
        db_session.add(learning)
        db_session.commit()
        
        saved = db_session.query(CrossContentLearning).first()
        assert saved.source_content_type == ContentType.GAMING
        assert "quick_cuts" in saved.transferable_patterns
        assert saved.success_rate == 0.73
    
    def test_trend_evolution(self, db_session):
        """Test trend tracking and evolution."""
        trend = TrendEvolution(
            trend_name="POV_style_videos",
            trend_type="style",
            first_detected=datetime.utcnow() - timedelta(days=30),
            peak_date=datetime.utcnow() - timedelta(days=10),
            lifecycle_stage="declining",
            current_velocity=-0.15,
            peak_velocity=2.5,
            adoption_rate=0.68,
            saturation_level=0.85,
            associated_patterns=["first_person_view", "text_overlay", "relatable_scenario"],
            platform_adoption={
                "tiktok": 0.9,
                "instagram": 0.7,
                "youtube": 0.4
            }
        )
        
        db_session.add(trend)
        db_session.commit()
        
        saved = db_session.query(TrendEvolution).first()
        assert saved.trend_name == "POV_style_videos"
        assert saved.lifecycle_stage == "declining"
        assert saved.platform_adoption["tiktok"] == 0.9


class TestSuccessMetrics:
    """Test success metric definitions."""
    
    def test_success_metric_creation(self, db_session):
        """Test creating success metrics."""
        metric = SuccessMetric(
            metric_name="viral_potential_score",
            metric_type="composite",
            calculation_formula="(views * 0.3 + shares * 0.4 + comments * 0.3) / duration",
            weight=1.5,
            normalization_method="min_max",
            success_threshold=0.7,
            failure_threshold=0.3,
            exceptional_threshold=0.9,
            platform_weights={
                "youtube": 1.0,
                "tiktok": 1.2,
                "instagram": 0.9
            }
        )
        
        db_session.add(metric)
        db_session.commit()
        
        saved = db_session.query(SuccessMetric).first()
        assert saved.metric_name == "viral_potential_score"
        assert saved.weight == 1.5
        assert saved.platform_weights["tiktok"] == 1.2


class TestLearningHistory:
    """Test learning history tracking."""
    
    def test_learning_event(self, db_session):
        """Test recording learning events."""
        # Create clip
        clip = ClipPerformance(
            clip_id="learning-test-clip",
            platform=Platform.YOUTUBE,
            content_type=ContentType.EDUCATIONAL
        )
        db_session.add(clip)
        db_session.flush()
        
        # Create learning history
        history = LearningHistory(
            clip_id=clip.id,
            event_type="pattern_discovered",
            event_data={
                "pattern": "educational_hook",
                "confidence": 0.92
            },
            confidence_score=0.92,
            prediction={"virality_score": 7.5, "engagement_rate": 0.08},
            actual={"virality_score": 8.2, "engagement_rate": 0.09},
            accuracy=0.89,
            improvement_delta=0.15,
            learning_applied={
                "hook_optimization": True,
                "duration_adjustment": True
            }
        )
        
        db_session.add(history)
        db_session.commit()
        
        saved = db_session.query(LearningHistory).first()
        assert saved.event_type == "pattern_discovered"
        assert saved.accuracy == 0.89
        assert saved.learning_applied["hook_optimization"] is True