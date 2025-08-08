"""
Quality Prediction System Tests
==============================

Comprehensive test suite for the quality prediction system.
"""

import pytest
import numpy as np
import torch
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import json
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../src'))

from agents.ai_ml.quality_prediction.quality_prediction_engine import QualityPredictionEngine
from agents.ai_ml.quality_prediction.success_predictor import SuccessPredictor
from agents.ai_ml.quality_prediction.confidence_calculator import ConfidenceCalculator
from agents.ai_ml.quality_prediction.platform_predictor import PlatformPredictor
from agents.ai_ml.quality_prediction.improvement_suggester import ImprovementSuggester
from agents.ai_ml.quality_prediction.security.secure_quality_predictor import SecureQualityPredictor
from agents.ai_ml.core.gpu_manager import GPUManager


class TestSuccessPredictor:
    """Test suite for SuccessPredictor."""
    
    @pytest.fixture
    def mock_gpu_manager(self):
        """Mock GPU manager."""
        mock_gpu = Mock(spec=GPUManager)
        mock_gpu.get_device.return_value = torch.device('cpu')
        mock_gpu.is_available.return_value = False
        return mock_gpu
    
    @pytest.fixture
    def success_predictor(self, mock_gpu_manager):
        """Create SuccessPredictor instance."""
        config = {
            'input_dim': 100,
            'hidden_dims': [64, 32],
            'learning_rate': 1e-4
        }
        return SuccessPredictor(config, mock_gpu_manager)
    
    @pytest.fixture
    def sample_video_features(self):
        """Sample video features for testing."""
        return {
            'hook_strength': 0.7,
            'visual_quality': 0.8,
            'audio_quality': 0.6,
            'engagement_triggers': 0.5,
            'story_coherence': 0.6,
            'emotional_peaks': 0.7,
            'duration': 45,
            'aspect_ratio': '9:16',
            'content_quality': 0.7,
            'technical_quality': 0.8,
            'trending_elements': 0.4,
            'shareability_score': 0.6
        }
    
    def test_initialization(self, success_predictor):
        """Test SuccessPredictor initialization."""
        assert success_predictor.name == 'SuccessPredictor'
        assert success_predictor.version == '1.0.0'
        assert success_predictor.device == torch.device('cpu')
        assert hasattr(success_predictor, 'network')
        assert hasattr(success_predictor, 'success_factors')
    
    def test_predict_success(self, success_predictor, sample_video_features):
        """Test success prediction."""
        result = success_predictor.predict_success(sample_video_features, 'tiktok')
        
        assert isinstance(result, dict)
        assert 'success_probability' in result
        assert 'success_category' in result
        assert 'confidence' in result
        assert 'factor_scores' in result
        assert 'platform' in result
        assert 'timestamp' in result
        
        # Check value ranges
        assert 0 <= result['success_probability'] <= 1
        assert result['success_category'] in ['high', 'medium-high', 'medium', 'low-medium', 'low']
        assert 0 <= result['confidence'] <= 1
        assert result['platform'] == 'tiktok'
    
    def test_extract_features(self, success_predictor, sample_video_features):
        """Test feature extraction."""
        features = success_predictor._extract_features(sample_video_features, 'tiktok')
        
        assert isinstance(features, np.ndarray)
        assert features.dtype == np.float32
        assert len(features) == success_predictor.config['input_dim']
        assert not np.any(np.isnan(features))
        assert not np.any(np.isinf(features))
    
    def test_categorize_success(self, success_predictor):
        """Test success categorization."""
        assert success_predictor._categorize_success(0.9) == 'high'
        assert success_predictor._categorize_success(0.7) == 'medium-high'
        assert success_predictor._categorize_success(0.5) == 'medium'
        assert success_predictor._categorize_success(0.3) == 'low-medium'
        assert success_predictor._categorize_success(0.1) == 'low'
    
    def test_calculate_confidence(self, success_predictor):
        """Test confidence calculation."""
        factor_scores = {
            'content_quality': 0.7,
            'viral_patterns': 0.6,
            'platform_alignment': 0.8
        }
        
        # Test different success probabilities
        confidence_high = success_predictor._calculate_confidence(0.9, factor_scores)
        confidence_medium = success_predictor._calculate_confidence(0.5, factor_scores)
        confidence_low = success_predictor._calculate_confidence(0.1, factor_scores)
        
        assert 0 <= confidence_high <= 1
        assert 0 <= confidence_medium <= 1
        assert 0 <= confidence_low <= 1
        assert confidence_high > confidence_medium
        assert confidence_high > confidence_low
    
    def test_update_accuracy_metrics(self, success_predictor):
        """Test accuracy metrics update."""
        predictions = [0.8, 0.6, 0.9, 0.3, 0.7]
        actuals = [0.9, 0.5, 0.8, 0.2, 0.8]
        
        success_predictor.update_accuracy_metrics(predictions, actuals)
        
        metrics = success_predictor.accuracy_metrics
        assert metrics['total_predictions'] == 5
        assert metrics['correct_predictions'] >= 0
        assert 0 <= metrics['accuracy'] <= 1
        assert 0 <= metrics['precision'] <= 1
        assert 0 <= metrics['recall'] <= 1
        assert 0 <= metrics['f1_score'] <= 1
    
    def test_performance_stats(self, success_predictor, sample_video_features):
        """Test performance statistics."""
        # Make a prediction to populate history
        success_predictor.predict_success(sample_video_features, 'tiktok')
        
        stats = success_predictor.get_performance_stats()
        
        assert isinstance(stats, dict)
        assert 'accuracy_metrics' in stats
        assert 'total_predictions' in stats
        assert 'recent_predictions' in stats
        assert 'model_info' in stats
        assert stats['total_predictions'] == 1


class TestConfidenceCalculator:
    """Test suite for ConfidenceCalculator."""
    
    @pytest.fixture
    def confidence_calculator(self):
        """Create ConfidenceCalculator instance."""
        return ConfidenceCalculator(confidence_level=0.95, min_samples=5)
    
    @pytest.fixture
    def sample_features(self):
        """Sample features for testing."""
        return {
            'feature1': 0.5,
            'feature2': 0.7,
            'feature3': 0.3
        }
    
    def test_initialization(self, confidence_calculator):
        """Test ConfidenceCalculator initialization."""
        assert confidence_calculator.confidence_level == 0.95
        assert confidence_calculator.min_samples == 5
        assert confidence_calculator.bootstrap_samples == 1000
        assert len(confidence_calculator.prediction_history) == 0
    
    def test_calculate_confidence_interval_insufficient_data(self, confidence_calculator, sample_features):
        """Test confidence interval calculation with insufficient data."""
        result = confidence_calculator.calculate_confidence_interval(0.7, sample_features)
        
        assert isinstance(result, dict)
        assert 'confidence_level' in result
        assert 'lower_bound' in result
        assert 'upper_bound' in result
        assert 'margin_of_error' in result
        assert 'method' in result
        assert result['method'] == 'fallback'
    
    def test_calculate_confidence_interval_bootstrap(self, confidence_calculator, sample_features):
        """Test bootstrap confidence interval calculation."""
        # Add some prediction history
        for i in range(10):
            confidence_calculator.prediction_history.append(0.5 + i * 0.05)
            confidence_calculator.feature_history.append(sample_features)
        
        result = confidence_calculator.calculate_confidence_interval(0.7, sample_features, method='bootstrap')
        
        assert isinstance(result, dict)
        assert 'confidence_level' in result
        assert 'lower_bound' in result
        assert 'upper_bound' in result
        assert 'margin_of_error' in result
        assert 'method' in result
        assert result['method'] == 'bootstrap'
        assert 0 <= result['lower_bound'] <= 1
        assert 0 <= result['upper_bound'] <= 1
        assert result['lower_bound'] <= result['upper_bound']
    
    def test_update_history(self, confidence_calculator, sample_features):
        """Test history update."""
        confidence_calculator.update_history(0.7, sample_features, 0.8)
        
        assert len(confidence_calculator.prediction_history) == 1
        assert len(confidence_calculator.feature_history) == 1
        assert len(confidence_calculator.accuracy_history) == 1
        assert confidence_calculator.prediction_history[0] == 0.7
        assert confidence_calculator.accuracy_history[0] == 0.8
    
    def test_prediction_statistics(self, confidence_calculator, sample_features):
        """Test prediction statistics."""
        # Add some data
        for i in range(5):
            confidence_calculator.update_history(0.5 + i * 0.1, sample_features, 0.6 + i * 0.1)
        
        stats = confidence_calculator.get_prediction_statistics()
        
        assert isinstance(stats, dict)
        assert 'total_predictions' in stats
        assert 'mean_prediction' in stats
        assert 'std_prediction' in stats
        assert 'confidence_level' in stats
        assert stats['total_predictions'] == 5
    
    def test_calibrate_confidence(self, confidence_calculator):
        """Test confidence calibration."""
        predictions = [0.7, 0.8, 0.6, 0.9, 0.5]
        actuals = [0.8, 0.7, 0.6, 0.9, 0.4]
        
        result = confidence_calculator.calibrate_confidence(predictions, actuals)
        
        assert isinstance(result, dict)
        assert 'calibration_results' in result
        assert 'actual_coverage' in result
        assert 'expected_coverage' in result
        assert 'calibration_error' in result
        assert len(result['calibration_results']) == 5


class TestPlatformPredictor:
    """Test suite for PlatformPredictor."""
    
    @pytest.fixture
    def mock_gpu_manager(self):
        """Mock GPU manager."""
        mock_gpu = Mock(spec=GPUManager)
        mock_gpu.get_device.return_value = torch.device('cpu')
        mock_gpu.is_available.return_value = False
        return mock_gpu
    
    @pytest.fixture
    def platform_predictor(self, mock_gpu_manager):
        """Create PlatformPredictor instance."""
        config = {
            'input_dim': 100,
            'platform_embedding_dim': 32,
            'hidden_dims': [64, 32]
        }
        return PlatformPredictor(config, mock_gpu_manager)
    
    @pytest.fixture
    def sample_video_features(self):
        """Sample video features for testing."""
        return {
            'hook_strength': 0.7,
            'visual_quality': 0.8,
            'audio_quality': 0.6,
            'duration': 45,
            'aspect_ratio': '9:16',
            'content_quality': 0.7,
            'technical_quality': 0.8
        }
    
    def test_initialization(self, platform_predictor):
        """Test PlatformPredictor initialization."""
        assert platform_predictor.name == 'PlatformPredictor'
        assert hasattr(platform_predictor, 'network')
        assert hasattr(platform_predictor, 'platform_configs')
        assert 'tiktok' in platform_predictor.platform_configs
        assert 'youtube' in platform_predictor.platform_configs
        assert 'instagram' in platform_predictor.platform_configs
    
    def test_predict_platform_success(self, platform_predictor, sample_video_features):
        """Test platform-specific success prediction."""
        result = platform_predictor.predict_platform_success(sample_video_features, 'tiktok')
        
        assert isinstance(result, dict)
        assert 'platform' in result
        assert 'success_probability' in result
        assert 'success_category' in result
        assert 'confidence' in result
        assert 'platform_metrics' in result
        assert 'recommendations' in result
        assert 'compliance' in result
        assert result['platform'] == 'tiktok'
        assert 0 <= result['success_probability'] <= 1
    
    def test_duration_score_calculation(self, platform_predictor):
        """Test duration score calculation."""
        optimal_duration = {'min': 15, 'max': 60, 'sweet_spot': 30}
        
        # Test optimal duration
        score_optimal = platform_predictor._calculate_duration_score(30, optimal_duration)
        assert score_optimal == 1.0
        
        # Test within range
        score_within = platform_predictor._calculate_duration_score(45, optimal_duration)
        assert 0 < score_within < 1
        
        # Test below range
        score_below = platform_predictor._calculate_duration_score(10, optimal_duration)
        assert 0 <= score_below < 1
        
        # Test above range
        score_above = platform_predictor._calculate_duration_score(90, optimal_duration)
        assert 0 <= score_above < 1
    
    def test_aspect_score_calculation(self, platform_predictor):
        """Test aspect ratio score calculation."""
        aspect_config = {
            'primary': '9:16',
            'acceptable': ['9:16', '1:1', '16:9']
        }
        
        # Test primary aspect ratio
        score_primary = platform_predictor._calculate_aspect_score('9:16', aspect_config)
        assert score_primary == 1.0
        
        # Test acceptable aspect ratio
        score_acceptable = platform_predictor._calculate_aspect_score('1:1', aspect_config)
        assert score_acceptable == 0.8
        
        # Test non-acceptable aspect ratio
        score_non_acceptable = platform_predictor._calculate_aspect_score('4:3', aspect_config)
        assert score_non_acceptable == 0.3
    
    def test_platform_compliance_check(self, platform_predictor, sample_video_features):
        """Test platform compliance checking."""
        compliance = platform_predictor._check_platform_compliance(sample_video_features, 'tiktok')
        
        assert isinstance(compliance, dict)
        assert 'overall_compliant' in compliance
        assert 'issues' in compliance
        assert 'warnings' in compliance
        assert 'requirements_met' in compliance
        assert 'total_requirements' in compliance
        assert 'compliance_score' in compliance
        assert isinstance(compliance['overall_compliant'], bool)
        assert isinstance(compliance['issues'], list)
        assert isinstance(compliance['warnings'], list)
        assert 0 <= compliance['compliance_score'] <= 1
    
    def test_generate_platform_recommendations(self, platform_predictor, sample_video_features):
        """Test platform-specific recommendations."""
        platform_metrics = {
            'duration_optimization': 0.5,
            'aspect_ratio_compliance': 0.6,
            'algorithm_alignment': 0.4,
            'content_type_match': 0.5,
            'trending_alignment': 0.3
        }
        
        recommendations = platform_predictor._generate_platform_recommendations(
            sample_video_features, 'tiktok', 0.6, platform_metrics
        )
        
        assert isinstance(recommendations, list)
        for rec in recommendations:
            assert isinstance(rec, dict)
            assert 'category' in rec
            assert 'priority' in rec
            assert 'message' in rec
            assert 'current_score' in rec
            assert rec['priority'] in ['high', 'medium', 'low']
    
    def test_unknown_platform_handling(self, platform_predictor, sample_video_features):
        """Test handling of unknown platform."""
        result = platform_predictor.predict_platform_success(sample_video_features, 'unknown_platform')
        
        assert result['platform'] == 'general'  # Should fallback to general
        assert 'success_probability' in result
    
    def test_performance_tracking(self, platform_predictor, sample_video_features):
        """Test platform performance tracking."""
        # Make predictions for different platforms
        platform_predictor.predict_platform_success(sample_video_features, 'tiktok')
        platform_predictor.predict_platform_success(sample_video_features, 'youtube')
        
        performance = platform_predictor.get_platform_performance()
        
        assert isinstance(performance, dict)
        assert 'tiktok' in performance
        assert 'youtube' in performance
        assert performance['tiktok']['total_predictions'] == 1
        assert performance['youtube']['total_predictions'] == 1


class TestImprovementSuggester:
    """Test suite for ImprovementSuggester."""
    
    @pytest.fixture
    def improvement_suggester(self):
        """Create ImprovementSuggester instance."""
        return ImprovementSuggester(min_impact_threshold=0.1)
    
    @pytest.fixture
    def sample_video_features(self):
        """Sample video features for testing."""
        return {
            'hook_strength': 0.3,  # Low to trigger suggestions
            'visual_quality': 0.4,
            'audio_quality': 0.5,
            'engagement_triggers': 0.4,
            'pacing': 0.3,
            'platform_optimization': 0.5,
            'trending_elements': 0.2
        }
    
    def test_initialization(self, improvement_suggester):
        """Test ImprovementSuggester initialization."""
        assert improvement_suggester.min_impact_threshold == 0.1
        assert hasattr(improvement_suggester, 'improvement_templates')
        assert len(improvement_suggester.improvement_templates) > 0
    
    def test_generate_suggestions(self, improvement_suggester, sample_video_features):
        """Test suggestion generation."""
        suggestions = improvement_suggester.generate_suggestions(sample_video_features, 'tiktok')
        
        assert isinstance(suggestions, list)
        assert len(suggestions) > 0
        
        for suggestion in suggestions:
            assert hasattr(suggestion, 'category')
            assert hasattr(suggestion, 'priority')
            assert hasattr(suggestion, 'title')
            assert hasattr(suggestion, 'description')
            assert hasattr(suggestion, 'action_items')
            assert hasattr(suggestion, 'expected_impact')
            assert hasattr(suggestion, 'confidence')
            assert 0 <= suggestion.expected_impact <= 1
            assert 0 <= suggestion.confidence <= 1
    
    def test_suggestion_filtering(self, improvement_suggester, sample_video_features):
        """Test suggestion filtering."""
        # Generate suggestions
        suggestions = improvement_suggester.generate_suggestions(sample_video_features, 'tiktok')
        
        # All suggestions should meet minimum impact threshold
        for suggestion in suggestions:
            assert suggestion.expected_impact >= improvement_suggester.min_impact_threshold
    
    def test_platform_specific_suggestions(self, improvement_suggester, sample_video_features):
        """Test platform-specific suggestions."""
        tiktok_suggestions = improvement_suggester.generate_suggestions(sample_video_features, 'tiktok')
        youtube_suggestions = improvement_suggester.generate_suggestions(sample_video_features, 'youtube')
        
        # Should have some platform-specific suggestions
        tiktok_platform_specific = [s for s in tiktok_suggestions if s.platform_specific]
        youtube_platform_specific = [s for s in youtube_suggestions if s.platform_specific]
        
        assert len(tiktok_platform_specific) > 0
        assert len(youtube_platform_specific) > 0
    
    def test_suggestion_summary(self, improvement_suggester, sample_video_features):
        """Test suggestion summary."""
        suggestions = improvement_suggester.generate_suggestions(sample_video_features, 'tiktok')
        summary = improvement_suggester.get_suggestion_summary(suggestions)
        
        assert isinstance(summary, dict)
        assert 'total_suggestions' in summary
        assert 'by_category' in summary
        assert 'by_priority' in summary
        assert 'total_expected_impact' in summary
        assert 'avg_confidence' in summary
        assert 'quick_wins' in summary
        assert 'high_impact' in summary
        assert summary['total_suggestions'] == len(suggestions)
    
    def test_track_suggestion_effectiveness(self, improvement_suggester, sample_video_features):
        """Test suggestion effectiveness tracking."""
        suggestions = improvement_suggester.generate_suggestions(sample_video_features, 'tiktok')
        
        if suggestions:
            suggestion = suggestions[0]
            improvement_suggester.track_suggestion_effectiveness(suggestion, 0.3, 0.7)
            
            # Check that effectiveness is tracked
            assert len(improvement_suggester.improvement_history) == 1
            assert suggestion.category.value in improvement_suggester.effectiveness_tracking
    
    def test_effectiveness_report(self, improvement_suggester, sample_video_features):
        """Test effectiveness report generation."""
        suggestions = improvement_suggester.generate_suggestions(sample_video_features, 'tiktok')
        
        # Track some effectiveness
        if suggestions:
            suggestion = suggestions[0]
            improvement_suggester.track_suggestion_effectiveness(suggestion, 0.3, 0.7)
        
        report = improvement_suggester.get_effectiveness_report()
        
        if improvement_suggester.improvement_history:
            assert 'total_tracked' in report
            assert 'category_effectiveness' in report
            assert 'avg_effectiveness' in report
            assert report['total_tracked'] > 0
        else:
            assert 'message' in report


class TestQualityPredictionEngine:
    """Test suite for QualityPredictionEngine."""
    
    @pytest.fixture
    def mock_gpu_manager(self):
        """Mock GPU manager."""
        mock_gpu = Mock(spec=GPUManager)
        mock_gpu.get_device.return_value = torch.device('cpu')
        mock_gpu.is_available.return_value = False
        return mock_gpu
    
    @pytest.fixture
    def quality_engine(self, mock_gpu_manager):
        """Create QualityPredictionEngine instance."""
        config = {
            'success_predictor': {'input_dim': 100, 'hidden_dims': [64, 32]},
            'platform_predictor': {'input_dim': 100, 'hidden_dims': [64, 32]},
            'confidence_level': 0.95,
            'min_impact_threshold': 0.1
        }
        return QualityPredictionEngine(config, mock_gpu_manager)
    
    @pytest.fixture
    def sample_video_features(self):
        """Sample video features for testing."""
        return {
            'hook_strength': 0.7,
            'visual_quality': 0.8,
            'audio_quality': 0.6,
            'engagement_triggers': 0.5,
            'story_coherence': 0.6,
            'emotional_peaks': 0.7,
            'duration': 45,
            'aspect_ratio': '9:16',
            'content_quality': 0.7,
            'technical_quality': 0.8
        }
    
    def test_initialization(self, quality_engine):
        """Test QualityPredictionEngine initialization."""
        assert hasattr(quality_engine, 'success_predictor')
        assert hasattr(quality_engine, 'confidence_calculator')
        assert hasattr(quality_engine, 'platform_predictor')
        assert hasattr(quality_engine, 'improvement_suggester')
        assert len(quality_engine.prediction_cache) == 0
    
    def test_predict_quality(self, quality_engine, sample_video_features):
        """Test quality prediction."""
        result = quality_engine.predict_quality(sample_video_features, 'tiktok')
        
        assert isinstance(result, dict)
        assert 'success_prediction' in result
        assert 'platform_prediction' in result
        assert 'confidence_analysis' in result
        assert 'improvement_suggestions' in result
        assert 'overall_assessment' in result
        assert 'quality_breakdown' in result
        assert result['platform'] == 'tiktok'
        assert 'from_cache' in result
    
    def test_overall_assessment(self, quality_engine, sample_video_features):
        """Test overall assessment generation."""
        result = quality_engine.predict_quality(sample_video_features, 'tiktok')
        assessment = result['overall_assessment']
        
        assert isinstance(assessment, dict)
        assert 'overall_score' in assessment
        assert 'quality_level' in assessment
        assert 'recommendation' in assessment
        assert 'success_probability' in assessment
        assert 'platform_optimization' in assessment
        assert 0 <= assessment['overall_score'] <= 1
        assert assessment['quality_level'] in ['excellent', 'good', 'average', 'poor', 'very_poor']
    
    def test_quality_breakdown(self, quality_engine, sample_video_features):
        """Test quality breakdown generation."""
        result = quality_engine.predict_quality(sample_video_features, 'tiktok')
        breakdown = result['quality_breakdown']
        
        assert isinstance(breakdown, dict)
        assert 'content_quality' in breakdown
        assert 'technical_quality' in breakdown
        assert 'engagement_potential' in breakdown
        assert 'platform_alignment' in breakdown
        assert 'viral_potential' in breakdown
        assert 'production_value' in breakdown
        assert 'factor_importance' in breakdown
        assert 'weighted_average' in breakdown
        
        # Check all scores are in valid range
        for key, value in breakdown.items():
            if key not in ['factor_importance', 'weighted_average'] and isinstance(value, (int, float)):
                assert 0 <= value <= 1
    
    def test_batch_predict_quality(self, quality_engine, sample_video_features):
        """Test batch quality prediction."""
        video_list = [sample_video_features, sample_video_features.copy()]
        
        results = quality_engine.batch_predict_quality(video_list, 'tiktok', max_workers=2)
        
        assert isinstance(results, list)
        assert len(results) == 2
        
        for result in results:
            assert isinstance(result, dict)
            if 'error' not in result:
                assert 'success_prediction' in result
                assert 'platform_prediction' in result
    
    def test_compare_platforms(self, quality_engine, sample_video_features):
        """Test platform comparison."""
        platforms = ['tiktok', 'youtube', 'instagram']
        
        result = quality_engine.compare_platforms(sample_video_features, platforms)
        
        assert isinstance(result, dict)
        assert 'platforms' in result
        assert 'best_platform' in result
        assert 'platform_ranking' in result
        assert 'optimization_opportunities' in result
        assert len(result['platforms']) == len(platforms)
        
        # Check platform ranking
        if result['platform_ranking']:
            assert len(result['platform_ranking']) <= len(platforms)
            for platform, score in result['platform_ranking']:
                assert platform in platforms
                assert isinstance(score, (int, float))
    
    def test_caching(self, quality_engine, sample_video_features):
        """Test prediction caching."""
        # First prediction
        result1 = quality_engine.predict_quality(sample_video_features, 'tiktok')
        assert result1['from_cache'] is False
        
        # Second prediction (should be cached)
        result2 = quality_engine.predict_quality(sample_video_features, 'tiktok')
        assert result2['from_cache'] is True
        
        # Cache should not be empty
        assert len(quality_engine.prediction_cache) > 0
    
    def test_performance_metrics(self, quality_engine, sample_video_features):
        """Test performance metrics."""
        # Make a prediction to generate metrics
        quality_engine.predict_quality(sample_video_features, 'tiktok')
        
        metrics = quality_engine.get_performance_metrics()
        
        assert isinstance(metrics, dict)
        assert 'engine_metrics' in metrics
        assert 'success_predictor_metrics' in metrics
        assert 'platform_predictor_metrics' in metrics
        assert 'confidence_calculator_metrics' in metrics
        assert 'improvement_suggester_metrics' in metrics
        assert 'cache_size' in metrics
        assert 'cache_max_size' in metrics
        assert metrics['engine_metrics']['total_predictions'] > 0
    
    def test_system_health(self, quality_engine):
        """Test system health check."""
        health = quality_engine.get_system_health()
        
        assert isinstance(health, dict)
        assert 'timestamp' in health
        assert 'status' in health
        assert 'components' in health
        assert 'performance' in health
        assert 'gpu_available' in health
        assert health['status'] in ['healthy', 'degraded']
        assert isinstance(health['components'], dict)
        assert isinstance(health['gpu_available'], bool)
    
    def test_clear_cache(self, quality_engine, sample_video_features):
        """Test cache clearing."""
        # Make a prediction to populate cache
        quality_engine.predict_quality(sample_video_features, 'tiktok')
        assert len(quality_engine.prediction_cache) > 0
        
        # Clear cache
        quality_engine.clear_cache()
        assert len(quality_engine.prediction_cache) == 0


class TestSecureQualityPredictor:
    """Test suite for SecureQualityPredictor."""
    
    @pytest.fixture
    def mock_quality_engine(self):
        """Mock quality engine."""
        mock_engine = Mock(spec=QualityPredictionEngine)
        mock_engine.predict_quality.return_value = {
            'success_prediction': {'success_probability': 0.7},
            'platform_prediction': {'success_probability': 0.8},
            'overall_assessment': {'overall_score': 0.75},
            'timestamp': datetime.now().isoformat()
        }
        return mock_engine
    
    @pytest.fixture
    def secure_predictor(self, mock_quality_engine):
        """Create SecureQualityPredictor instance."""
        return SecureQualityPredictor(
            mock_quality_engine,
            max_requests_per_minute=10,
            max_requests_per_hour=100,
            enable_adversarial_detection=True
        )
    
    @pytest.fixture
    def sample_video_features(self):
        """Sample video features for testing."""
        return {
            'hook_strength': 0.7,
            'visual_quality': 0.8,
            'audio_quality': 0.6
        }
    
    def test_initialization(self, secure_predictor):
        """Test SecureQualityPredictor initialization."""
        assert hasattr(secure_predictor, 'quality_engine')
        assert hasattr(secure_predictor, 'input_validator')
        assert hasattr(secure_predictor, 'rate_limiter')
        assert hasattr(secure_predictor, 'adversarial_detector')
        assert hasattr(secure_predictor, 'security_metrics')
        assert hasattr(secure_predictor, 'security_policies')
    
    def test_secure_predict_quality(self, secure_predictor, sample_video_features):
        """Test secure quality prediction."""
        result = secure_predictor.secure_predict_quality(
            sample_video_features, 'tiktok', 'test_client'
        )
        
        assert isinstance(result, dict)
        if 'error' not in result:
            assert 'security' in result
            assert 'validated' in result['security']
            assert 'sanitized' in result['security']
            assert 'client_id' in result['security']
            assert result['security']['validated'] is True
            assert result['security']['sanitized'] is True
    
    def test_input_validation(self, secure_predictor, sample_video_features):
        """Test input validation."""
        # Valid input
        valid_result = secure_predictor._validate_inputs(sample_video_features, 'tiktok')
        assert valid_result['valid'] is True
        
        # Invalid platform
        invalid_platform_result = secure_predictor._validate_inputs(sample_video_features, 'invalid_platform')
        assert invalid_platform_result['valid'] is False
        assert 'not allowed' in invalid_platform_result['error']
        
        # Invalid features type
        invalid_features_result = secure_predictor._validate_inputs("not_a_dict", 'tiktok')
        assert invalid_features_result['valid'] is False
        assert 'dictionary' in invalid_features_result['error']
    
    def test_feature_validation(self, secure_predictor):
        """Test feature value validation."""
        # Valid values
        assert secure_predictor._validate_feature_value('test', 0.5) is True
        assert secure_predictor._validate_feature_value('test', 100) is True
        assert secure_predictor._validate_feature_value('test', 'valid_string') is True
        assert secure_predictor._validate_feature_value('test', [1, 2, 3]) is True
        assert secure_predictor._validate_feature_value('test', {'key': 'value'}) is True
        
        # Invalid values
        assert secure_predictor._validate_feature_value('test', float('nan')) is False
        assert secure_predictor._validate_feature_value('test', float('inf')) is False
        assert secure_predictor._validate_feature_value('test', 1e11) is False  # Too large
        assert secure_predictor._validate_feature_value('test', '<script>alert(1)</script>') is False
    
    def test_feature_sanitization(self, secure_predictor):
        """Test feature sanitization."""
        dangerous_features = {
            'normal_key': 0.5,
            'dangerous<script>': 0.7,
            'large_number': 1e10,
            'negative_large': -1e10,
            'string_with_danger': 'test<script>alert(1)</script>',
            'list_feature': [1, 2, 3, 1e10],
            'dict_feature': {'key': 'value<script>'}
        }
        
        sanitized = secure_predictor._sanitize_features(dangerous_features)
        
        assert isinstance(sanitized, dict)
        assert 'normalkey' in sanitized  # Cleaned key
        assert 'dangerousscript' in sanitized  # Cleaned key
        assert sanitized['large_number'] == 1e6  # Clipped
        assert sanitized['negative_large'] == -1e6  # Clipped
        assert '<script>' not in sanitized['string_with_danger']  # Cleaned string
        assert isinstance(sanitized['list_feature'], list)
        assert isinstance(sanitized['dict_feature'], dict)
    
    def test_security_metrics(self, secure_predictor, sample_video_features):
        """Test security metrics tracking."""
        # Make a prediction
        secure_predictor.secure_predict_quality(sample_video_features, 'tiktok', 'test_client')
        
        metrics = secure_predictor.get_security_metrics()
        
        assert isinstance(metrics, dict)
        assert 'security_metrics' in metrics
        assert 'suspicious_clients' in metrics
        assert 'request_history_size' in metrics
        assert 'security_policies' in metrics
        assert metrics['security_metrics']['total_requests'] > 0
    
    def test_batch_security(self, secure_predictor, sample_video_features):
        """Test batch processing security."""
        video_list = [sample_video_features, sample_video_features.copy()]
        
        results = secure_predictor.secure_batch_predict_quality(
            video_list, 'tiktok', 'test_client'
        )
        
        assert isinstance(results, list)
        assert len(results) == 2
        
        for result in results:
            assert isinstance(result, dict)
            if 'error' not in result:
                assert 'security' in result
    
    def test_rate_limiting(self, secure_predictor, sample_video_features):
        """Test rate limiting (mock test)."""
        # This would require mocking the rate limiter to simulate rate limiting
        # For now, just test that rate limiting is configured
        assert hasattr(secure_predictor, 'rate_limiter')
        assert secure_predictor.rate_limiter is not None
    
    def test_client_blocking(self, secure_predictor, sample_video_features):
        """Test client blocking functionality."""
        client_id = 'test_client'
        
        # Flag client as suspicious
        secure_predictor._flag_suspicious_client(client_id)
        assert client_id in secure_predictor.suspicious_clients
        
        # Try to make prediction with blocked client
        result = secure_predictor.secure_predict_quality(
            sample_video_features, 'tiktok', client_id
        )
        
        assert 'error' in result
        assert result['error_type'] == 'client_blocked'
        
        # Unblock client
        secure_predictor.unblock_client(client_id)
        assert client_id not in secure_predictor.suspicious_clients
    
    def test_security_policies_update(self, secure_predictor):
        """Test security policies update."""
        new_policies = {
            'max_feature_size': 500000,
            'max_batch_size': 50
        }
        
        secure_predictor.update_security_policies(new_policies)
        
        assert secure_predictor.security_policies['max_feature_size'] == 500000
        assert secure_predictor.security_policies['max_batch_size'] == 50
    
    def test_health_status(self, secure_predictor):
        """Test security system health status."""
        health = secure_predictor.get_health_status()
        
        assert isinstance(health, dict)
        assert 'status' in health
        assert 'components' in health
        assert 'security_metrics' in health
        assert 'last_check' in health
        assert health['status'] in ['healthy', 'degraded']
        assert isinstance(health['components'], dict)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])