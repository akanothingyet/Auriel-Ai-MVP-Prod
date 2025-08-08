"""Tests for Content-Aware Duration Intelligence System."""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from backend.agents.ai_ml.duration_intelligence.duration_intelligence import (
    ContentAwareDurationIntelligence,
    DurationIntelligenceResult
)
from backend.agents.ai_ml.duration_intelligence.duration_learner import DurationAnalysis
from backend.agents.ai_ml.duration_intelligence.predictive_duration import DurationPrediction
from backend.agents.ai_ml.duration_intelligence.ab_testing_duration import DurationVariant


class TestContentAwareDurationIntelligence:
    """Test main duration intelligence system."""
    
    def test_initialization(self):
        """Test system initialization."""
        intelligence = ContentAwareDurationIntelligence()
        
        assert hasattr(intelligence, 'duration_learner')
        assert hasattr(intelligence, 'predictive_system')
        assert hasattr(intelligence, 'ab_testing')
        assert hasattr(intelligence, 'analysis_cache')
        assert hasattr(intelligence, 'performance_metrics')
        
    def test_video_duration_analysis(self):
        """Test complete video duration analysis."""
        intelligence = ContentAwareDurationIntelligence()
        
        video_id = "test_video_123"
        video_features = {
            'feature_vector': np.random.randn(64),
            'content_complexity': 0.7,
            'hook_strength': 0.8,
            'content_type': 'tutorial'
        }
        video_frames = [np.random.randn(64) for _ in range(60)]
        detected_hooks = [(5.0, 0.9), (25.0, 0.7)]
        target_platforms = ['youtube', 'tiktok']
        audience_profile = {'age_group': 3, 'attention_span': 0.7}
        
        result = intelligence.analyze_video_duration(
            video_id,
            video_features,
            video_frames,
            detected_hooks,
            target_platforms,
            audience_profile,
            enable_ab_testing=True
        )
        
        assert isinstance(result, DurationIntelligenceResult)
        assert result.optimal_duration > 0
        assert 0 <= result.confidence_score <= 1
        assert isinstance(result.duration_analysis, DurationAnalysis)
        assert isinstance(result.duration_prediction, DurationPrediction)
        assert result.ab_test_variants is not None
        assert len(result.ab_test_variants) > 0
        assert 'youtube' in result.platform_recommendations
        assert 'tiktok' in result.platform_recommendations
        assert isinstance(result.insights, list)
        assert isinstance(result.optimization_path, list)
        
    def test_caching(self):
        """Test analysis caching."""
        intelligence = ContentAwareDurationIntelligence()
        
        video_id = "cached_video"
        video_features = {'feature_vector': np.zeros(64), 'content_type': 'vlog'}
        video_frames = [np.zeros(64) for _ in range(30)]
        detected_hooks = [(5.0, 0.8)]
        target_platforms = ['youtube']
        
        # First call
        result1 = intelligence.analyze_video_duration(
            video_id, video_features, video_frames, detected_hooks, target_platforms
        )
        
        # Second call (should use cache)
        with patch.object(intelligence.logger, 'info') as mock_logger:
            result2 = intelligence.analyze_video_duration(
                video_id, video_features, video_frames, detected_hooks, target_platforms
            )
            
            # Check cache was used
            mock_logger.assert_called_with(f"Using cached duration analysis for {video_id}")
            
        # Results should be identical
        assert result1.optimal_duration == result2.optimal_duration
        assert result1.confidence_score == result2.confidence_score
        
    def test_ab_test_processing(self):
        """Test processing A/B test results."""
        intelligence = ContentAwareDurationIntelligence()
        
        # Create a test first
        test_id, _ = intelligence.ab_testing.create_test(
            "ab_video", 180.0, {}, ['youtube']
        )
        
        # Process results
        variant_performances = {
            'variant_1': {
                'completion_rate': 0.75,
                'engagement_score': 0.82,
                'virality_score': 0.65
            },
            'variant_2': {
                'completion_rate': 0.85,
                'engagement_score': 0.88,
                'virality_score': 0.72
            }
        }
        
        result = intelligence.process_ab_test_results(test_id, variant_performances)
        
        assert 'test_id' in result
        assert result['test_id'] == test_id
        assert 'insights' in result
        assert 'recommendations' in result
        assert 'next_steps' in result
        
    def test_duration_recommendations(self):
        """Test getting duration recommendations."""
        intelligence = ContentAwareDurationIntelligence()
        
        recommendations = intelligence.get_duration_recommendations(
            content_type='tutorial',
            platform='youtube',
            audience_profile={'age_group': 3, 'attention_span': 0.8}
        )
        
        assert 'recommended_duration' in recommendations
        assert recommendations['recommended_duration'] > 0
        assert 'confidence' in recommendations
        assert recommendations['content_type'] == 'tutorial'
        assert recommendations['platform'] == 'youtube'
        assert 'engagement_curve' in recommendations
        assert 'tips' in recommendations
        assert isinstance(recommendations['tips'], list)
        
    def test_optimal_duration_determination(self):
        """Test determining optimal duration from analyses."""
        intelligence = ContentAwareDurationIntelligence()
        
        analysis = DurationAnalysis(
            optimal_duration=300.0,
            confidence_score=0.8,
            success_probability=0.75,
            engagement_curve=[0.8, 0.7, 0.6],
            platform_recommendations={'youtube': 360.0},
            content_type_match='tutorial',
            audience_retention_estimate=0.7
        )
        
        prediction = DurationPrediction(
            predicted_duration=320.0,
            confidence_score=0.85,
            story_endpoints=[180.0, 315.0, 420.0],
            hook_payoff_timing={'avg_hook_to_payoff': 30.0},
            loop_points=[],
            platform_constraints={'youtube': (0.0, 43200.0)},
            optimization_suggestions=[]
        )
        
        optimal = intelligence._determine_optimal_duration(
            analysis, prediction, 'youtube'
        )
        
        # Should be weighted average, snapped to story endpoint
        assert optimal == 315.0  # Closest story endpoint
        
    def test_platform_recommendations_generation(self):
        """Test generating platform-specific recommendations."""
        intelligence = ContentAwareDurationIntelligence()
        
        analysis = Mock()
        analysis.platform_recommendations = {
            'youtube': 600.0,
            'tiktok': 60.0,
            'instagram_reels': 30.0
        }
        
        prediction = Mock()
        prediction.platform_constraints = {
            'tiktok': (3.0, 180.0),
            'instagram_reels': (3.0, 90.0)
        }
        
        recommendations = intelligence._generate_platform_recommendations(
            analysis, prediction, ['youtube', 'tiktok', 'instagram_reels']
        )
        
        assert recommendations['youtube'] == 600.0
        assert recommendations['tiktok'] == 60.0  # Within constraints
        assert recommendations['instagram_reels'] == 30.0  # Within constraints
        
    def test_insights_generation(self):
        """Test generating actionable insights."""
        intelligence = ContentAwareDurationIntelligence()
        
        analysis = Mock()
        analysis.content_type_match = 'tutorial'
        analysis.optimal_duration = 480.0
        analysis.engagement_curve = [0.8, 0.75, 0.7, 0.65]
        
        prediction = Mock()
        prediction.story_endpoints = [120.0, 240.0, 360.0]
        prediction.hook_payoff_timing = {'avg_hook_to_payoff': 50.0}
        prediction.loop_points = [30.0, 60.0]
        
        features = {'target_platforms': ['tiktok']}
        
        insights = intelligence._generate_insights(
            analysis, prediction, 480.0, features
        )
        
        assert any('tutorial' in i for i in insights)
        assert any('story endpoints' in i for i in insights)
        assert any('payoffs' in i for i in insights)
        assert any('loop' in i.lower() for i in insights)
        
    def test_optimization_path_creation(self):
        """Test creating optimization path."""
        intelligence = ContentAwareDurationIntelligence()
        
        path = intelligence._create_optimization_path(
            {'target_platforms': ['youtube']},
            300.0,
            [120.0, 240.0, 300.0]
        )
        
        assert isinstance(path, list)
        assert any('300 seconds' in step for step in path)
        assert any('story endpoint' in step for step in path)
        assert any('youtube' in step.lower() for step in path)
        assert any('hook' in step.lower() for step in path)
        assert any('A/B test' in step for step in path)
        
    def test_confidence_calculation(self):
        """Test overall confidence calculation."""
        intelligence = ContentAwareDurationIntelligence()
        
        analysis = Mock()
        analysis.confidence_score = 0.8
        analysis.optimal_duration = 300.0
        
        prediction = Mock()
        prediction.confidence_score = 0.85
        prediction.predicted_duration = 295.0  # Close to analysis
        
        confidence = intelligence._calculate_overall_confidence(analysis, prediction)
        
        # Should be boosted due to alignment
        assert confidence > 0.825  # Average of 0.8 and 0.85
        
    def test_error_handling(self):
        """Test error handling in analysis."""
        intelligence = ContentAwareDurationIntelligence()
        
        # Force an error
        with patch.object(intelligence.duration_learner, 'analyze_duration') as mock_analyze:
            mock_analyze.side_effect = Exception("Test error")
            
            result = intelligence.analyze_video_duration(
                "error_video",
                {},
                [],
                [],
                ['youtube']
            )
            
        # Should return default result
        assert result.optimal_duration == 180.0
        assert result.confidence_score == 0.5
        assert "Using default duration" in result.duration_prediction.optimization_suggestions[0]
        
    def test_performance_tracking(self):
        """Test performance metrics tracking."""
        intelligence = ContentAwareDurationIntelligence()
        
        initial_count = len(intelligence.performance_metrics)
        
        # Perform analysis
        intelligence.analyze_video_duration(
            "tracked_video",
            {'feature_vector': np.zeros(64), 'content_type': 'vlog'},
            [np.zeros(64) for _ in range(30)],
            [],
            ['youtube']
        )
        
        assert len(intelligence.performance_metrics) == initial_count + 1
        assert intelligence.performance_metrics[-1]['video_id'] == "tracked_video"
        
    def test_analytics_retrieval(self):
        """Test getting analytics."""
        intelligence = ContentAwareDurationIntelligence()
        
        # Add some data
        for i in range(5):
            intelligence.performance_metrics.append({
                'timestamp': datetime.now().isoformat(),
                'video_id': f'video_{i}',
                'optimal_duration': 180.0 + i * 60,
                'confidence': 0.8 + i * 0.02,
                'has_ab_test': i % 2 == 0
            })
            
        analytics = intelligence.get_analytics()
        
        assert analytics['total_videos_analyzed'] == 5
        assert 'average_confidence' in analytics
        assert analytics['average_confidence'] > 0
        assert 'ab_tests_created' in analytics
        assert 'learning_insights' in analytics
        assert 'ab_test_insights' in analytics
        assert 'best_practices' in analytics
        
    def test_duration_tips_generation(self):
        """Test generating duration tips."""
        intelligence = ContentAwareDurationIntelligence()
        
        # Test tutorial tips
        tips = intelligence._generate_duration_tips('tutorial', 'youtube')
        assert any('step-by-step' in tip for tip in tips)
        assert any('8-12 minutes' in tip for tip in tips)
        
        # Test TikTok tips
        tips = intelligence._generate_duration_tips('shorts', 'tiktok')
        assert any('3 seconds' in tip for tip in tips)
        assert any('15-30 seconds' in tip for tip in tips)
        
        # Test comedy tips
        tips = intelligence._generate_duration_tips('comedy', 'instagram_reels')
        assert any('quick' in tip.lower() for tip in tips)
        assert any('30 seconds' in tip for tip in tips)


class TestDurationIntelligenceResult:
    """Test DurationIntelligenceResult dataclass."""
    
    def test_result_creation(self):
        """Test creating duration intelligence result."""
        analysis = Mock(spec=DurationAnalysis)
        prediction = Mock(spec=DurationPrediction)
        variants = [Mock(spec=DurationVariant)]
        
        result = DurationIntelligenceResult(
            optimal_duration=300.0,
            confidence_score=0.85,
            duration_analysis=analysis,
            duration_prediction=prediction,
            ab_test_variants=variants,
            platform_recommendations={'youtube': 300.0, 'tiktok': 60.0},
            insights=['High engagement expected', 'Story complete at 300s'],
            optimization_path=['Trim to 300s', 'Add hook at start']
        )
        
        assert result.optimal_duration == 300.0
        assert result.confidence_score == 0.85
        assert result.duration_analysis == analysis
        assert result.duration_prediction == prediction
        assert len(result.ab_test_variants) == 1
        assert result.platform_recommendations['youtube'] == 300.0
        assert len(result.insights) == 2
        assert len(result.optimization_path) == 2


class TestIntegration:
    """Integration tests for duration intelligence."""
    
    def test_end_to_end_analysis(self):
        """Test complete end-to-end analysis flow."""
        intelligence = ContentAwareDurationIntelligence()
        
        # Prepare comprehensive test data
        video_id = "integration_test"
        video_features = {
            'feature_vector': np.random.randn(64),
            'content_complexity': 0.6,
            'hook_strength': 0.8,
            'platform_preference': 0.7,
            'audience_type': 0.5,
            'time_of_day': 14,
            'day_of_week': 3,
            'trending_score': 0.8,
            'content_type': 'tutorial',
            'strong_hook': True,
            'loop_compatible': False
        }
        
        # Simulate 2 minutes of video frames
        video_frames = [np.random.randn(64) for _ in range(120)]
        
        # Multiple hooks detected
        detected_hooks = [
            (3.0, 0.95),   # Strong opening hook
            (30.0, 0.7),   # Mid-video hook
            (60.0, 0.8),   # Another hook
            (90.0, 0.6)    # Weak hook
        ]
        
        target_platforms = ['youtube', 'tiktok', 'instagram_reels']
        
        audience_profile = {
            'age_group': 2,  # Young audience
            'attention_span': 0.6,
            'content_preference': 0.8,
            'platform_usage': 0.9,
            'viewing_time': 20,
            'device_type': 0.8,  # Mostly mobile
            'connection_speed': 0.9,
            'previous_completion_rate': 0.7,
            'engagement_history': 0.75,
            'subscription_status': 0.3,
            'notification_enabled': 0.5,
            'repeat_viewer': 0.4
        }
        
        # Perform analysis
        result = intelligence.analyze_video_duration(
            video_id,
            video_features,
            video_frames,
            detected_hooks,
            target_platforms,
            audience_profile,
            enable_ab_testing=True
        )
        
        # Comprehensive assertions
        assert result.optimal_duration > 0
        assert result.optimal_duration <= 600.0  # Reasonable for tutorial
        
        # Platform-specific checks
        assert result.platform_recommendations['tiktok'] <= 180.0  # TikTok limit
        assert result.platform_recommendations['instagram_reels'] <= 90.0  # Reels limit
        assert result.platform_recommendations['youtube'] >= 180.0  # YouTube typically longer
        
        # A/B test variants
        assert len(result.ab_test_variants) >= 2
        durations = [v.duration for v in result.ab_test_variants]
        assert len(set(durations)) >= 2  # At least 2 different durations
        
        # Insights should reflect the input
        assert any('tutorial' in i.lower() for i in result.insights)
        assert len(result.optimization_path) >= 3
        
        # Confidence should be reasonable
        assert 0.5 <= result.confidence_score <= 1.0
        
    def test_ab_test_cycle(self):
        """Test complete A/B testing cycle."""
        intelligence = ContentAwareDurationIntelligence()
        
        # Create initial analysis with A/B test
        video_id = "ab_cycle_test"
        result = intelligence.analyze_video_duration(
            video_id,
            {'feature_vector': np.zeros(64), 'content_type': 'vlog'},
            [np.zeros(64) for _ in range(60)],
            [(5.0, 0.8)],
            ['youtube'],
            enable_ab_testing=True
        )
        
        # Get test ID
        test_id = intelligence.ab_testing.active_tests[
            list(intelligence.ab_testing.active_tests.keys())[0]
        ]['test_id']
        
        # Simulate performance data for each variant
        performances = {}
        for i, variant in enumerate(result.ab_test_variants):
            # Winner has better metrics
            base_score = 0.8 if i == 1 else 0.7
            performances[variant.variant_id] = {
                'completion_rate': base_score + np.random.normal(0, 0.02),
                'engagement_score': base_score + 0.05 + np.random.normal(0, 0.02),
                'virality_score': base_score - 0.1 + np.random.normal(0, 0.02),
                'retention_rate': base_score + np.random.normal(0, 0.02)
            }
            
        # Process results
        test_result = intelligence.process_ab_test_results(test_id, performances)
        
        assert 'winner' in test_result
        assert 'insights' in test_result
        assert 'recommendations' in test_result
        assert 'next_steps' in test_result
        
        # Get updated analytics
        analytics = intelligence.get_analytics()
        assert analytics['ab_tests_created'] >= 1