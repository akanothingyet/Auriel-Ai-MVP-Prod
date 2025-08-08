"""Tests for Duration Learning System."""

import pytest
import numpy as np
from unittest.mock import Mock, patch
import torch

from backend.agents.ai_ml.duration_intelligence.duration_learner import (
    DurationLearner,
    SuccessLengthCorrelator,
    ContentTypeAnalyzer,
    PlatformDurationOptimizer,
    AudienceRetentionPredictor,
    EngagementCurveModeler,
    DurationAnalysis,
    ContentTypePattern
)


class TestSuccessLengthCorrelator:
    """Test success-to-length correlation model."""
    
    def test_initialization(self):
        """Test model initialization."""
        model = SuccessLengthCorrelator()
        assert model.model_name == "success_length_correlator"
        assert hasattr(model, 'model')
        
    def test_feature_extraction(self):
        """Test feature extraction."""
        model = SuccessLengthCorrelator()
        
        duration = 180.0
        metadata = {
            'content_complexity': 0.7,
            'hook_strength': 0.8,
            'platform_preference': 0.6,
            'audience_type': 0.5,
            'time_of_day': 14,
            'day_of_week': 3,
            'trending_score': 0.9
        }
        
        features = model.extract_features(duration, metadata)
        
        assert isinstance(features, np.ndarray)
        assert features.shape == (10,)
        assert features[0] == duration
        assert features[1] == duration ** 2
        assert features[2] == np.log1p(duration)
        
    def test_forward_pass(self):
        """Test model forward pass."""
        model = SuccessLengthCorrelator()
        
        # Create dummy features
        features = torch.randn(1, 10)
        
        output = model.forward(features)
        
        assert output.shape == (1, 1)
        assert 0 <= output.item() <= 1  # Sigmoid output


class TestContentTypeAnalyzer:
    """Test content type analysis."""
    
    def test_initialization(self):
        """Test analyzer initialization."""
        analyzer = ContentTypeAnalyzer()
        
        assert analyzer.model_name == "content_type_analyzer"
        assert hasattr(analyzer, 'content_patterns')
        assert hasattr(analyzer, 'classifier')
        
        # Check default patterns
        assert 'tutorial' in analyzer.content_patterns
        assert 'vlog' in analyzer.content_patterns
        assert 'shorts' in analyzer.content_patterns
        
    def test_content_type_analysis(self):
        """Test content type classification."""
        analyzer = ContentTypeAnalyzer()
        
        video_features = np.random.randn(64)
        content_type = analyzer.analyze_content_type(video_features)
        
        assert isinstance(content_type, str)
        assert content_type in analyzer.content_patterns
        
    def test_optimal_duration_retrieval(self):
        """Test getting optimal duration for content type."""
        analyzer = ContentTypeAnalyzer()
        
        # Test general duration
        duration = analyzer.get_optimal_duration('tutorial', 'general')
        assert duration == 480.0  # 8 minutes
        
        # Test platform-specific duration
        duration = analyzer.get_optimal_duration('tutorial', 'youtube')
        assert duration == 600.0  # 10 minutes
        
        duration = analyzer.get_optimal_duration('tutorial', 'tiktok')
        assert duration == 60.0  # 1 minute
        
        # Test unknown content type
        duration = analyzer.get_optimal_duration('unknown', 'general')
        assert duration == 180.0  # Default 3 minutes


class TestPlatformDurationOptimizer:
    """Test platform duration optimization."""
    
    def test_initialization(self):
        """Test optimizer initialization."""
        optimizer = PlatformDurationOptimizer()
        
        assert hasattr(optimizer, 'platform_limits')
        assert hasattr(optimizer, 'platform_preferences')
        
        # Check platform limits
        assert 'tiktok' in optimizer.platform_limits
        assert 'youtube' in optimizer.platform_limits
        
    def test_platform_optimization(self):
        """Test duration optimization for platforms."""
        optimizer = PlatformDurationOptimizer()
        
        # Test TikTok optimization
        base_duration = 120.0  # 2 minutes
        optimized = optimizer.optimize_for_platform(base_duration, 'tiktok')
        
        assert optimized <= 180.0  # TikTok max
        assert optimized >= 3.0  # TikTok min
        
        # Test YouTube optimization
        base_duration = 300.0  # 5 minutes
        optimized = optimizer.optimize_for_platform(base_duration, 'youtube')
        
        assert isinstance(optimized, float)
        
        # Test unknown platform
        optimized = optimizer.optimize_for_platform(base_duration, 'unknown')
        assert optimized == base_duration  # Should use YouTube defaults


class TestAudienceRetentionPredictor:
    """Test audience retention prediction."""
    
    def test_initialization(self):
        """Test predictor initialization."""
        predictor = AudienceRetentionPredictor()
        
        assert predictor.model_name == "audience_retention_predictor"
        assert hasattr(predictor, 'model')
        
    def test_retention_prediction(self):
        """Test retention rate prediction."""
        predictor = AudienceRetentionPredictor()
        
        duration = 180.0
        audience_features = {
            'age_group': 3,
            'attention_span': 0.7,
            'content_preference': 0.8,
            'platform_usage': 0.6,
            'viewing_time': 20,
            'device_type': 0.7,
            'connection_speed': 0.9,
            'previous_completion_rate': 0.75,
            'engagement_history': 0.8,
            'subscription_status': 1.0,
            'notification_enabled': 1.0,
            'repeat_viewer': 0.5
        }
        
        retention = predictor.predict_retention(duration, audience_features)
        
        assert isinstance(retention, float)
        assert 0 <= retention <= 1


class TestEngagementCurveModeler:
    """Test engagement curve modeling."""
    
    def test_initialization(self):
        """Test modeler initialization."""
        modeler = EngagementCurveModeler()
        
        assert modeler.model_name == "engagement_curve_modeler"
        assert hasattr(modeler, 'lstm')
        assert hasattr(modeler, 'output_layer')
        
    def test_engagement_curve_modeling(self):
        """Test engagement curve generation."""
        modeler = EngagementCurveModeler()
        
        duration = 60.0
        video_features = {
            'hook_strength': 0.9,
            'content_density': 0.7,
            'pacing_score': 0.8,
            'climax_position': 0.6
        }
        
        curve = modeler.model_engagement_curve(duration, video_features)
        
        assert isinstance(curve, list)
        assert len(curve) == int(duration)
        assert all(0 <= val <= 1 for val in curve)
        
    def test_average_engagement_calculation(self):
        """Test average engagement calculation."""
        modeler = EngagementCurveModeler()
        
        curve = [0.8, 0.7, 0.6, 0.5, 0.6, 0.7]
        avg = modeler.calculate_average_engagement(curve)
        
        assert avg == pytest.approx(0.65, 0.01)
        
        # Test empty curve
        avg = modeler.calculate_average_engagement([])
        assert avg == 0.0


class TestDurationLearner:
    """Test main duration learning system."""
    
    def test_initialization(self):
        """Test duration learner initialization."""
        learner = DurationLearner()
        
        assert hasattr(learner, 'success_correlator')
        assert hasattr(learner, 'content_analyzer')
        assert hasattr(learner, 'platform_optimizer')
        assert hasattr(learner, 'retention_predictor')
        assert hasattr(learner, 'engagement_modeler')
        assert isinstance(learner.duration_history, list)
        
    def test_duration_analysis(self):
        """Test complete duration analysis."""
        learner = DurationLearner()
        
        video_features = {
            'feature_vector': np.random.randn(64),
            'content_complexity': 0.6,
            'hook_strength': 0.8,
            'platform_preference': 0.7,
            'audience_type': 0.5,
            'time_of_day': 14,
            'day_of_week': 3,
            'trending_score': 0.8
        }
        
        analysis = learner.analyze_duration(
            video_features,
            target_platform='youtube',
            audience_profile={'age_group': 3, 'attention_span': 0.7}
        )
        
        assert isinstance(analysis, DurationAnalysis)
        assert analysis.optimal_duration > 0
        assert 0 <= analysis.confidence_score <= 1
        assert 0 <= analysis.success_probability <= 1
        assert isinstance(analysis.engagement_curve, list)
        assert isinstance(analysis.platform_recommendations, dict)
        assert 'youtube' in analysis.platform_recommendations
        assert isinstance(analysis.content_type_match, str)
        assert 0 <= analysis.audience_retention_estimate <= 1
        
    def test_learning_from_performance(self):
        """Test learning from performance feedback."""
        learner = DurationLearner()
        
        initial_history_length = len(learner.duration_history)
        
        learner.learn_from_performance(
            duration=300.0,
            performance_metrics={'completion_rate': 0.8, 'engagement': 0.7},
            video_features={'content_type': 'tutorial'},
            platform='youtube'
        )
        
        assert len(learner.duration_history) == initial_history_length + 1
        assert learner.duration_history[-1]['duration'] == 300.0
        assert learner.duration_history[-1]['platform'] == 'youtube'
        
    def test_confidence_calculation(self):
        """Test confidence score calculation."""
        learner = DurationLearner()
        
        # Test with complete features
        features_complete = {
            'feature_vector': np.zeros(64),
            'content_complexity': 0.5,
            'hook_strength': 0.7
        }
        confidence = learner._calculate_confidence(features_complete)
        assert confidence == 1.0
        
        # Test with missing features
        features_partial = {'feature_vector': np.zeros(64)}
        confidence = learner._calculate_confidence(features_partial)
        assert confidence < 1.0
        
    def test_duration_insights(self):
        """Test getting duration insights."""
        learner = DurationLearner()
        
        # Add some history
        for i in range(5):
            learner.learn_from_performance(
                duration=180.0 + i * 60,
                performance_metrics={'completion_rate': 0.7 + i * 0.05},
                video_features={'content_type': 'vlog'},
                platform='youtube'
            )
            
        insights = learner.get_duration_insights()
        
        assert isinstance(insights, dict)
        assert insights['total_videos_analyzed'] == 5
        assert 'content_type_patterns' in insights
        assert 'platform_preferences' in insights
        
    def test_error_handling(self):
        """Test error handling in duration analysis."""
        learner = DurationLearner()
        
        # Test with invalid features
        with patch.object(learner.logger, 'error') as mock_logger:
            analysis = learner.analyze_duration(
                {},  # Empty features
                target_platform='invalid_platform'
            )
            
            # Should return default analysis
            assert analysis.optimal_duration == 180.0
            assert analysis.confidence_score == 0.5
            mock_logger.assert_called_once()


class TestContentTypePattern:
    """Test ContentTypePattern dataclass."""
    
    def test_pattern_creation(self):
        """Test creating content type pattern."""
        pattern = ContentTypePattern(
            content_type='tutorial',
            avg_duration=480.0,
            std_deviation=120.0,
            success_rate=0.75,
            sample_count=100,
            platform_variations={'youtube': 600.0, 'tiktok': 60.0}
        )
        
        assert pattern.content_type == 'tutorial'
        assert pattern.avg_duration == 480.0
        assert pattern.std_deviation == 120.0
        assert pattern.success_rate == 0.75
        assert pattern.sample_count == 100
        assert pattern.platform_variations['youtube'] == 600.0