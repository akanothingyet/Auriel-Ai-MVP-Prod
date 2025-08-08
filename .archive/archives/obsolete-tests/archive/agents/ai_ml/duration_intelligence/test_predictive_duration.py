"""Tests for Predictive Duration System."""

import pytest
import numpy as np
from unittest.mock import Mock, patch
import torch

from backend.agents.ai_ml.duration_intelligence.predictive_duration import (
    PredictiveDurationSystem,
    OptimalLengthPredictor,
    StoryCompletionDetector,
    HookPayoffAnalyzer,
    PlatformLimitEnforcer,
    LoopOptimizer,
    DurationPrediction,
    StorySegment
)


class TestOptimalLengthPredictor:
    """Test optimal length prediction model."""
    
    def test_initialization(self):
        """Test predictor initialization."""
        predictor = OptimalLengthPredictor()
        
        assert predictor.model_name == "optimal_length_predictor"
        assert hasattr(predictor, 'feature_extractor')
        assert hasattr(predictor, 'duration_predictor')
        assert hasattr(predictor, 'confidence_estimator')
        
    def test_forward_pass(self):
        """Test model forward pass."""
        predictor = OptimalLengthPredictor()
        
        video_features = torch.randn(1, 128)
        duration, confidence = predictor.forward(video_features)
        
        assert duration.shape == (1, 1)
        assert confidence.shape == (1, 1)
        assert duration.item() > 0  # ReLU ensures positive
        assert 0 <= confidence.item() <= 1  # Sigmoid output
        
    def test_prediction(self):
        """Test duration prediction from metadata."""
        predictor = OptimalLengthPredictor()
        
        metadata = {
            'duration_hint': 300.0,
            'scene_count': 10,
            'complexity_score': 0.7
        }
        
        duration, confidence = predictor.predict(metadata)
        
        assert isinstance(duration, float)
        assert isinstance(confidence, float)
        assert duration > 0
        assert 0 <= confidence <= 1
        
    def test_feature_extraction(self):
        """Test feature extraction from metadata."""
        predictor = OptimalLengthPredictor()
        
        metadata = {
            'duration_hint': 180.0,
            'scene_count': 5,
            'complexity_score': 0.5
        }
        
        features = predictor._extract_features(metadata)
        
        assert isinstance(features, np.ndarray)
        assert features.shape == (128,)
        assert features[0] == 180.0
        assert features[1] == 5
        assert features[2] == 0.5


class TestStoryCompletionDetector:
    """Test story completion detection."""
    
    def test_initialization(self):
        """Test detector initialization."""
        detector = StoryCompletionDetector()
        
        assert detector.model_name == "story_completion_detector"
        assert hasattr(detector, 'lstm')
        assert hasattr(detector, 'segment_classifier')
        assert hasattr(detector, 'completion_scorer')
        
    def test_story_segment_detection(self):
        """Test detecting story segments."""
        detector = StoryCompletionDetector()
        
        # Create dummy video features (10 frames)
        video_features = [np.random.randn(64) for _ in range(10)]
        
        segments = detector.detect_story_segments(video_features)
        
        assert isinstance(segments, list)
        assert all(isinstance(seg, StorySegment) for seg in segments)
        
        if segments:
            seg = segments[0]
            assert seg.start_time >= 0
            assert seg.end_time > seg.start_time
            assert seg.segment_type in ['intro', 'development', 'climax', 'resolution']
            assert 0 <= seg.completion_score <= 1
            assert isinstance(seg.can_end_here, bool)
            
    def test_natural_endpoints(self):
        """Test finding natural story endpoints."""
        detector = StoryCompletionDetector()
        
        # Create test segments
        segments = [
            StorySegment(0, 10, 'intro', 0.5, False),
            StorySegment(10, 30, 'development', 0.6, False),
            StorySegment(30, 40, 'climax', 0.8, True),
            StorySegment(40, 50, 'resolution', 0.9, True)
        ]
        
        endpoints = detector.find_natural_endpoints(segments)
        
        assert isinstance(endpoints, list)
        assert 40.0 in endpoints  # Climax with high score
        assert 50.0 in endpoints  # Resolution always included
        assert endpoints == sorted(endpoints)


class TestHookPayoffAnalyzer:
    """Test hook-payoff timing analysis."""
    
    def test_initialization(self):
        """Test analyzer initialization."""
        analyzer = HookPayoffAnalyzer()
        
        assert analyzer.model_name == "hook_payoff_analyzer"
        assert hasattr(analyzer, 'hook_detector')
        assert hasattr(analyzer, 'payoff_predictor')
        
    def test_hook_payoff_timing_analysis(self):
        """Test analyzing hook-payoff timing."""
        analyzer = HookPayoffAnalyzer()
        
        video_features = [np.random.randn(64) for _ in range(60)]
        detected_hooks = [(5.0, 0.9), (20.0, 0.7), (35.0, 0.8)]
        
        timing = analyzer.analyze_hook_payoff_timing(video_features, detected_hooks)
        
        assert isinstance(timing, dict)
        assert 'avg_hook_to_payoff' in timing
        assert 'optimal_first_payoff' in timing
        assert 'hook_density' in timing
        assert 'payoff_satisfaction' in timing
        
        assert timing['avg_hook_to_payoff'] >= 0
        assert timing['optimal_first_payoff'] >= detected_hooks[0][0]
        assert 0 <= timing['hook_density'] <= 1
        assert 0 <= timing['payoff_satisfaction'] <= 1
        
    def test_empty_hooks(self):
        """Test handling empty hooks."""
        analyzer = HookPayoffAnalyzer()
        
        video_features = [np.random.randn(64) for _ in range(30)]
        timing = analyzer.analyze_hook_payoff_timing(video_features, [])
        
        assert timing['avg_hook_to_payoff'] == 0.0
        assert timing['optimal_first_payoff'] == 0.0
        assert timing['hook_density'] == 0.0
        assert timing['payoff_satisfaction'] == 0.0
        
    def test_hook_context_extraction(self):
        """Test extracting hook context."""
        analyzer = HookPayoffAnalyzer()
        
        features = [np.ones(64) * i for i in range(20)]
        context = analyzer._get_hook_context(features, 10.0)
        
        assert isinstance(context, np.ndarray)
        assert context.shape == (128,)  # Mean + Max concatenated
        
    def test_satisfaction_calculation(self):
        """Test payoff satisfaction calculation."""
        analyzer = HookPayoffAnalyzer()
        
        hooks = [(5.0, 0.9), (20.0, 0.5), (40.0, 0.3)]
        payoffs = [20.0, 50.0, 85.0]
        
        satisfaction = analyzer._calculate_satisfaction(hooks, payoffs)
        
        assert isinstance(satisfaction, float)
        assert 0 <= satisfaction <= 1


class TestPlatformLimitEnforcer:
    """Test platform limit enforcement."""
    
    def test_initialization(self):
        """Test enforcer initialization."""
        enforcer = PlatformLimitEnforcer()
        
        assert hasattr(enforcer, 'platform_limits')
        assert 'tiktok' in enforcer.platform_limits
        assert 'youtube' in enforcer.platform_limits
        
    def test_limit_enforcement(self):
        """Test enforcing platform limits."""
        enforcer = PlatformLimitEnforcer()
        
        # Test TikTok limits
        duration, valid = enforcer.enforce_limits(300.0, 'tiktok')
        assert duration <= 180.0  # TikTok max
        assert not valid  # Was adjusted
        
        duration, valid = enforcer.enforce_limits(30.0, 'tiktok')
        assert duration == 30.0  # Within limits
        assert valid  # Not adjusted
        
        # Test YouTube limits
        duration, valid = enforcer.enforce_limits(1000.0, 'youtube')
        assert duration == 1000.0  # Within YouTube limits
        assert valid
        
        # Test unknown platform
        duration, valid = enforcer.enforce_limits(500.0, 'unknown_platform')
        assert duration == 500.0  # No change
        assert valid
        
    def test_platform_constraints(self):
        """Test getting platform constraints."""
        enforcer = PlatformLimitEnforcer()
        
        min_dur, max_dur = enforcer.get_platform_constraints('tiktok')
        assert min_dur == 3
        assert max_dur == 180
        
        min_dur, max_dur = enforcer.get_platform_constraints('youtube')
        assert min_dur == 0
        assert max_dur == 43200
        
        min_dur, max_dur = enforcer.get_platform_constraints('unknown')
        assert min_dur == 0.0
        assert max_dur == float('inf')
        
    def test_preferred_duration_snapping(self):
        """Test snapping to preferred durations."""
        enforcer = PlatformLimitEnforcer()
        
        # Test snapping to TikTok preferred (15, 30, 60)
        duration, _ = enforcer.enforce_limits(28.0, 'tiktok')
        assert duration == 30.0  # Should snap to 30
        
        duration, _ = enforcer.enforce_limits(14.0, 'tiktok')
        assert duration == 15.0  # Should snap to 15


class TestLoopOptimizer:
    """Test loop optimization."""
    
    def test_initialization(self):
        """Test optimizer initialization."""
        optimizer = LoopOptimizer()
        
        assert optimizer.model_name == "loop_optimizer"
        assert hasattr(optimizer, 'similarity_network')
        
    def test_loop_point_detection(self):
        """Test finding loop points."""
        optimizer = LoopOptimizer()
        
        # Create features with similar start/end
        video_features = []
        # Similar start
        for i in range(5):
            video_features.append(np.ones(64) * 0.1)
        # Different middle
        for i in range(20):
            video_features.append(np.random.randn(64))
        # Similar end
        for i in range(5):
            video_features.append(np.ones(64) * 0.1)
            
        loop_points = optimizer.find_loop_points(video_features)
        
        assert isinstance(loop_points, list)
        assert all(isinstance(p, float) for p in loop_points)
        
    def test_loop_optimization(self):
        """Test optimizing duration for loops."""
        optimizer = LoopOptimizer()
        
        duration = 35.0
        loop_points = [15.0, 30.0, 45.0, 60.0]
        
        optimized = optimizer.optimize_for_loop(duration, loop_points)
        
        # Should choose 30.0 as it's closest and within 20%
        assert optimized == 30.0
        
        # Test when no close loop points
        duration = 100.0
        loop_points = [15.0, 30.0]
        
        optimized = optimizer.optimize_for_loop(duration, loop_points)
        assert optimized == 100.0  # No change
        
        # Test empty loop points
        optimized = optimizer.optimize_for_loop(50.0, [])
        assert optimized == 50.0


class TestPredictiveDurationSystem:
    """Test main predictive duration system."""
    
    def test_initialization(self):
        """Test system initialization."""
        system = PredictiveDurationSystem()
        
        assert hasattr(system, 'length_predictor')
        assert hasattr(system, 'story_detector')
        assert hasattr(system, 'hook_analyzer')
        assert hasattr(system, 'platform_enforcer')
        assert hasattr(system, 'loop_optimizer')
        
    def test_duration_prediction(self):
        """Test complete duration prediction."""
        system = PredictiveDurationSystem()
        
        video_metadata = {
            'duration_hint': 300.0,
            'scene_count': 10,
            'complexity_score': 0.7
        }
        
        video_features = [np.random.randn(64) for _ in range(60)]
        detected_hooks = [(5.0, 0.9), (25.0, 0.7)]
        target_platforms = ['youtube', 'tiktok']
        
        prediction = system.predict_duration(
            video_metadata,
            video_features,
            detected_hooks,
            target_platforms
        )
        
        assert isinstance(prediction, DurationPrediction)
        assert prediction.predicted_duration > 0
        assert 0 <= prediction.confidence_score <= 1
        assert isinstance(prediction.story_endpoints, list)
        assert isinstance(prediction.hook_payoff_timing, dict)
        assert isinstance(prediction.loop_points, list)
        assert isinstance(prediction.platform_constraints, dict)
        assert 'youtube' in prediction.platform_constraints
        assert 'tiktok' in prediction.platform_constraints
        assert isinstance(prediction.optimization_suggestions, list)
        
    def test_optimal_duration_finding(self):
        """Test finding optimal duration from multiple factors."""
        system = PredictiveDurationSystem()
        
        base_duration = 180.0
        endpoints = [60.0, 120.0, 175.0, 240.0]
        hook_timing = {'optimal_first_payoff': 45.0}
        loop_points = [30.0, 60.0, 90.0]
        platform_constraints = {'tiktok': (3.0, 180.0)}
        
        optimal = system._find_optimal_duration(
            base_duration,
            endpoints,
            hook_timing,
            loop_points,
            platform_constraints,
            'tiktok'
        )
        
        # Should choose 175.0 (closest endpoint) and ensure it includes payoff
        assert optimal >= hook_timing['optimal_first_payoff'] + 10.0
        assert optimal <= 180.0  # TikTok limit
        
    def test_suggestion_generation(self):
        """Test generating optimization suggestions."""
        system = PredictiveDurationSystem()
        
        suggestions = system._generate_suggestions(
            optimal=120.0,
            base=180.0,
            endpoints=[60.0, 120.0, 180.0],
            hook_timing={'avg_hook_to_payoff': 50.0},
            loop_points=[60.0, 120.0]
        )
        
        assert isinstance(suggestions, list)
        assert len(suggestions) > 0
        assert any('shortened' in s.lower() for s in suggestions)
        assert any('endpoint' in s.lower() for s in suggestions)
        
    def test_error_handling(self):
        """Test error handling in prediction."""
        system = PredictiveDurationSystem()
        
        with patch.object(system.logger, 'error') as mock_logger:
            # Cause an error with invalid inputs
            prediction = system.predict_duration(
                {},  # Empty metadata
                [],  # Empty features
                [],  # Empty hooks
                []   # Empty platforms
            )
            
            # Should return default prediction
            assert prediction.predicted_duration == 180.0
            assert prediction.confidence_score == 0.5
            assert len(prediction.optimization_suggestions) > 0
            mock_logger.assert_called_once()


class TestDurationPrediction:
    """Test DurationPrediction dataclass."""
    
    def test_prediction_creation(self):
        """Test creating duration prediction."""
        prediction = DurationPrediction(
            predicted_duration=180.0,
            confidence_score=0.85,
            story_endpoints=[60.0, 120.0, 180.0],
            hook_payoff_timing={'avg_hook_to_payoff': 30.0},
            loop_points=[30.0, 60.0],
            platform_constraints={'youtube': (0.0, 43200.0)},
            optimization_suggestions=['Trim to story endpoint']
        )
        
        assert prediction.predicted_duration == 180.0
        assert prediction.confidence_score == 0.85
        assert len(prediction.story_endpoints) == 3
        assert prediction.hook_payoff_timing['avg_hook_to_payoff'] == 30.0
        assert len(prediction.loop_points) == 2
        assert 'youtube' in prediction.platform_constraints
        assert len(prediction.optimization_suggestions) == 1