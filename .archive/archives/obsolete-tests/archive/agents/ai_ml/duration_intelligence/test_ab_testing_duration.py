"""Tests for Duration A/B Testing Framework."""

import pytest
import numpy as np
from unittest.mock import Mock, patch
from datetime import datetime, timedelta
import uuid

from backend.agents.ai_ml.duration_intelligence.ab_testing_duration import (
    DurationABTestingFramework,
    VariantGenerator,
    PerformanceTracker,
    LearningIntegrator,
    OptimizationCycleManager,
    BestPracticeEvolver,
    DurationVariant,
    DurationTestResult
)


class TestVariantGenerator:
    """Test duration variant generation."""
    
    def test_initialization(self):
        """Test generator initialization."""
        generator = VariantGenerator()
        assert hasattr(generator, 'config')
        assert hasattr(generator, 'logger')
        
    def test_variant_generation(self):
        """Test generating duration variants."""
        generator = VariantGenerator()
        
        base_duration = 180.0
        video_metadata = {
            'content_type': 'tutorial',
            'strong_hook': True,
            'loop_compatible': False
        }
        
        variants = generator.generate_variants(
            base_duration,
            video_metadata,
            'youtube',
            num_variants=3
        )
        
        assert len(variants) == 3
        assert all(isinstance(v, DurationVariant) for v in variants)
        
        # First variant should be control
        assert variants[0].duration == base_duration
        assert 'Control' in variants[0].rationale
        
        # Other variants should have different durations
        other_durations = [v.duration for v in variants[1:]]
        assert not all(d == base_duration for d in other_durations)
        
    def test_platform_specific_strategies(self):
        """Test platform-specific variation strategies."""
        generator = VariantGenerator()
        
        # Test TikTok strategies
        strategies = generator._get_variation_strategies(
            120.0, {}, 'tiktok'
        )
        
        assert any(s['type'] == 'snap_to_15' for s in strategies)
        assert any(s['type'] == 'snap_to_30' for s in strategies)
        assert any(s['type'] == 'snap_to_60' for s in strategies)
        
        # Test YouTube strategies  
        strategies = generator._get_variation_strategies(
            300.0, {}, 'youtube'
        )
        
        assert any(s['type'] == 'shorter_engagement' for s in strategies)
        assert any(s['type'] == 'longer_detail' for s in strategies)
        assert any(s['type'] == 'optimal_10min' for s in strategies)
        
    def test_content_based_strategies(self):
        """Test content-based variation strategies."""
        generator = VariantGenerator()
        
        # Test tutorial content
        strategies = generator._get_variation_strategies(
            300.0, {'content_type': 'tutorial'}, 'youtube'
        )
        
        assert any(s['type'] == 'add_buffer' for s in strategies)
        
        # Test entertainment content
        strategies = generator._get_variation_strategies(
            300.0, {'content_type': 'entertainment'}, 'youtube'
        )
        
        assert any(s['type'] == 'tight_edit' for s in strategies)
        
    def test_strategy_application(self):
        """Test applying variation strategies."""
        generator = VariantGenerator()
        
        # Test target strategy
        duration = generator._apply_strategy(
            180.0, {'type': 'snap_to_30', 'target': 30.0}
        )
        assert duration == 30.0
        
        # Test factor strategy
        duration = generator._apply_strategy(
            100.0, {'type': 'shorter', 'factor': 0.8}
        )
        assert duration == 80.0
        
        # Test default (no change)
        duration = generator._apply_strategy(
            100.0, {'type': 'unknown'}
        )
        assert duration == 100.0


class TestPerformanceTracker:
    """Test performance tracking for variants."""
    
    def test_initialization(self):
        """Test tracker initialization."""
        tracker = PerformanceTracker()
        
        assert hasattr(tracker, 'metrics_history')
        assert hasattr(tracker, 'logger')
        
    def test_performance_tracking(self):
        """Test tracking performance metrics."""
        tracker = PerformanceTracker()
        
        variant_id = "variant_123"
        metrics = {
            'completion_rate': 0.75,
            'engagement_score': 0.82,
            'virality_score': 0.65
        }
        
        tracker.track_performance(variant_id, metrics)
        
        assert variant_id in tracker.metrics_history
        assert len(tracker.metrics_history[variant_id]) == 1
        assert tracker.metrics_history[variant_id][0]['metrics'] == metrics
        
    def test_aggregated_metrics(self):
        """Test getting aggregated metrics."""
        tracker = PerformanceTracker()
        
        variant_id = "variant_456"
        
        # Track multiple performances
        for i in range(5):
            tracker.track_performance(
                variant_id,
                {'completion_rate': 0.7 + i * 0.02}
            )
            
        aggregated = tracker.get_aggregated_metrics(variant_id)
        
        assert 'completion_rate' in aggregated
        assert 'mean' in aggregated['completion_rate']
        assert 'std' in aggregated['completion_rate']
        assert 'min' in aggregated['completion_rate']
        assert 'max' in aggregated['completion_rate']
        assert aggregated['completion_rate']['count'] == 5
        
        # Test empty variant
        empty_metrics = tracker.get_aggregated_metrics("nonexistent")
        assert empty_metrics == {}
        
    def test_statistical_significance(self):
        """Test calculating statistical significance."""
        tracker = PerformanceTracker()
        
        # Add data for variant A
        for i in range(20):
            tracker.track_performance(
                "variant_a",
                {'engagement': 0.7 + np.random.normal(0, 0.05)}
            )
            
        # Add data for variant B (significantly different)
        for i in range(20):
            tracker.track_performance(
                "variant_b", 
                {'engagement': 0.8 + np.random.normal(0, 0.05)}
            )
            
        is_significant, p_value = tracker.calculate_statistical_significance(
            "variant_a", "variant_b", "engagement"
        )
        
        assert isinstance(is_significant, bool)
        assert isinstance(p_value, float)
        assert 0 <= p_value <= 1
        
        # Test with insufficient data
        is_significant, p_value = tracker.calculate_statistical_significance(
            "variant_a", "nonexistent", "engagement"
        )
        
        assert not is_significant
        assert p_value == 0.0


class TestLearningIntegrator:
    """Test learning integration from A/B tests."""
    
    def test_initialization(self):
        """Test integrator initialization."""
        integrator = LearningIntegrator()
        
        assert hasattr(integrator, 'learning_history')
        assert hasattr(integrator, 'logger')
        
    def test_result_integration(self):
        """Test integrating test results."""
        integrator = LearningIntegrator()
        
        # Create mock test result
        variants = [
            DurationVariant("control", 180.0, "Control", "youtube", {}, datetime.now()),
            DurationVariant("test", 120.0, "Shorter", "youtube", {'factor': 0.67}, datetime.now())
        ]
        
        test_result = DurationTestResult(
            test_id="test_123",
            variants=variants,
            metrics={
                "control": {'engagement': 0.7},
                "test": {'engagement': 0.85}
            },
            winner="test",
            confidence_level=0.95,
            statistical_significance=True,
            insights=["Shorter duration performed better"],
            recommendations=["Use 120s for similar content"]
        )
        
        # Mock duration learner
        mock_learner = Mock()
        
        integrator.integrate_results(test_result, mock_learner)
        
        assert len(integrator.learning_history) == 1
        assert integrator.learning_history[0]['test_id'] == "test_123"
        assert integrator.learning_history[0]['winner'] == "test"
        
        # Check learner was called
        mock_learner.learn_from_performance.assert_called_once()
        
    def test_optimization_insights(self):
        """Test getting optimization insights."""
        integrator = LearningIntegrator()
        
        # Add test history
        for i in range(10):
            integrator.learning_history.append({
                'timestamp': datetime.now().isoformat(),
                'test_id': f'test_{i}',
                'winner': 'variant_1' if i % 2 == 0 else None,
                'confidence': 0.9,
                'insights': ['shorter variants win'] if i % 3 == 0 else ['longer variants win']
            })
            
        insights = integrator.get_optimization_insights()
        
        assert insights['total_tests'] == 10
        assert insights['successful_tests'] == 5
        assert insights['average_confidence'] == 0.9
        assert 'common_winners' in insights
        assert 'platform_insights' in insights
        
    def test_pattern_analysis(self):
        """Test analyzing common patterns."""
        integrator = LearningIntegrator()
        
        # Add tests with patterns
        for i in range(10):
            integrator.learning_history.append({
                'timestamp': datetime.now().isoformat(),
                'test_id': f'test_{i}',
                'winner': 'variant_1',
                'confidence': 0.9,
                'insights': ['Shorter duration wins'] if i < 7 else ['Loop optimization wins']
            })
            
        patterns = integrator._analyze_common_patterns()
        
        assert isinstance(patterns, list)
        assert any('shorter' in p.lower() for p in patterns)


class TestOptimizationCycleManager:
    """Test optimization cycle management."""
    
    def test_initialization(self):
        """Test manager initialization."""
        manager = OptimizationCycleManager()
        
        assert hasattr(manager, 'cycles')
        assert hasattr(manager, 'current_cycle')
        assert manager.current_cycle is None
        
    def test_cycle_creation(self):
        """Test starting optimization cycle."""
        manager = OptimizationCycleManager()
        
        cycle_id = manager.start_cycle("video_123", 180.0)
        
        assert isinstance(cycle_id, str)
        assert cycle_id.startswith("cycle_")
        assert manager.current_cycle is not None
        assert manager.current_cycle['video_id'] == "video_123"
        assert manager.current_cycle['initial_duration'] == 180.0
        assert manager.current_cycle['status'] == 'active'
        
    def test_iteration_addition(self):
        """Test adding iterations to cycle."""
        manager = OptimizationCycleManager()
        
        manager.start_cycle("video_456", 240.0)
        
        test_result = DurationTestResult(
            test_id="test_789",
            variants=[],
            metrics={},
            winner="variant_1",
            confidence_level=0.95,
            statistical_significance=True,
            insights=[],
            recommendations=[]
        )
        
        manager.add_iteration(test_result, "continue_testing")
        
        assert len(manager.current_cycle['iterations']) == 1
        assert manager.current_cycle['iterations'][0]['test_id'] == "test_789"
        assert manager.current_cycle['iterations'][0]['next_action'] == "continue_testing"
        
    def test_continuation_logic(self):
        """Test deciding whether to continue optimization."""
        manager = OptimizationCycleManager()
        
        manager.start_cycle("video_789", 300.0)
        
        # Should continue initially
        assert manager.should_continue_optimization()
        
        # Add iterations with diminishing returns
        for i in range(3):
            test_result = Mock()
            manager.current_cycle['iterations'].append({
                'iteration_number': i + 1,
                'test_id': f'test_{i}',
                'winner': 'variant_1',
                'improvement': 0.02,  # Small improvement
                'next_action': 'continue',
                'timestamp': datetime.now().isoformat()
            })
            
        # Should stop due to diminishing returns
        assert not manager.should_continue_optimization()
        
    def test_cycle_completion(self):
        """Test completing optimization cycle."""
        manager = OptimizationCycleManager()
        
        manager.start_cycle("video_999", 360.0)
        
        # Add some iterations
        manager.current_cycle['iterations'].append({
            'iteration_number': 1,
            'improvement': 0.15
        })
        
        summary = manager.complete_cycle()
        
        assert summary['status'] == 'completed'
        assert 'end_time' in summary
        assert summary['total_improvement'] == 0.15
        assert manager.current_cycle is None


class TestBestPracticeEvolver:
    """Test best practice evolution."""
    
    def test_initialization(self):
        """Test evolver initialization."""
        evolver = BestPracticeEvolver()
        
        assert hasattr(evolver, 'best_practices')
        assert hasattr(evolver, 'practice_history')
        
    def test_best_practice_update(self):
        """Test updating best practices."""
        evolver = BestPracticeEvolver()
        
        variants = [
            DurationVariant("control", 180.0, "Control", "youtube", {}, datetime.now()),
            DurationVariant("winner", 240.0, "Longer", "youtube", {'type': 'extended'}, datetime.now())
        ]
        
        test_result = DurationTestResult(
            test_id="test_practice",
            variants=variants,
            metrics={},
            winner="winner",
            confidence_level=0.95,
            statistical_significance=True,
            insights=[],
            recommendations=[]
        )
        
        evolver.update_best_practices(test_result)
        
        assert len(evolver.best_practices) > 0
        assert len(evolver.practice_history) == 1
        
        # Check practice was created
        practice_key = "youtube_general"
        assert practice_key in evolver.best_practices
        practice = evolver.best_practices[practice_key]
        assert practice['platform'] == "youtube"
        assert practice['success_count'] == 1
        
    def test_recommendation_retrieval(self):
        """Test getting recommendations."""
        evolver = BestPracticeEvolver()
        
        # Add some best practices
        evolver.best_practices['youtube_tutorial'] = {
            'platform': 'youtube',
            'modification_type': {'type': 'tutorial_optimized'},
            'recommended_duration': 480.0,
            'success_count': 5,
            'average_improvement': 0.15,
            'last_updated': datetime.now()
        }
        
        recommendation = evolver.get_recommendation('youtube', {'content_type': 'tutorial'})
        
        assert recommendation is not None
        assert recommendation['recommended_duration'] == 480.0
        assert recommendation['confidence'] == 0.5  # 5/10
        assert 'rationale' in recommendation
        
        # Test no recommendation
        recommendation = evolver.get_recommendation('unknown_platform', {})
        assert recommendation is None


class TestDurationABTestingFramework:
    """Test main A/B testing framework."""
    
    def test_initialization(self):
        """Test framework initialization."""
        framework = DurationABTestingFramework()
        
        assert hasattr(framework, 'variant_generator')
        assert hasattr(framework, 'performance_tracker')
        assert hasattr(framework, 'learning_integrator')
        assert hasattr(framework, 'cycle_manager')
        assert hasattr(framework, 'best_practice_evolver')
        assert hasattr(framework, 'active_tests')
        
    def test_test_creation(self):
        """Test creating A/B test."""
        framework = DurationABTestingFramework()
        
        test_id, variants = framework.create_test(
            video_id="video_ab_123",
            base_duration=300.0,
            video_metadata={'content_type': 'vlog'},
            target_platforms=['youtube', 'facebook'],
            num_variants=3
        )
        
        assert test_id.startswith("test_")
        assert len(variants) == 3
        assert test_id in framework.active_tests
        assert framework.active_tests[test_id]['video_id'] == "video_ab_123"
        assert framework.active_tests[test_id]['status'] == 'active'
        
    def test_performance_recording(self):
        """Test recording variant performance."""
        framework = DurationABTestingFramework()
        
        # Create test
        test_id, variants = framework.create_test(
            "video_perf", 200.0, {}, ['youtube']
        )
        
        # Record performance
        framework.record_performance(
            test_id,
            variants[0].variant_id,
            {'completion_rate': 0.85, 'engagement_score': 0.9}
        )
        
        # Check it was recorded
        metrics = framework.performance_tracker.get_aggregated_metrics(
            variants[0].variant_id
        )
        assert 'completion_rate' in metrics
        
    def test_test_analysis(self):
        """Test analyzing test results."""
        framework = DurationABTestingFramework()
        
        # Create and populate test
        test_id, variants = framework.create_test(
            "video_analysis", 180.0, {}, ['youtube']
        )
        
        # Add performance data
        for i, variant in enumerate(variants):
            for j in range(10):
                framework.record_performance(
                    test_id,
                    variant.variant_id,
                    {
                        'completion_rate': 0.7 + i * 0.1 + np.random.normal(0, 0.02),
                        'engagement_score': 0.6 + i * 0.1 + np.random.normal(0, 0.02)
                    }
                )
                
        result = framework.analyze_test(test_id)
        
        assert isinstance(result, DurationTestResult)
        assert result.test_id == test_id
        assert len(result.variants) == len(variants)
        assert isinstance(result.metrics, dict)
        assert isinstance(result.insights, list)
        assert isinstance(result.recommendations, list)
        
    def test_test_completion(self):
        """Test completing A/B test."""
        framework = DurationABTestingFramework()
        
        # Create test
        test_id, _ = framework.create_test(
            "video_complete", 240.0, {}, ['youtube']
        )
        
        # Mock duration learner
        mock_learner = Mock()
        
        completion = framework.complete_test(test_id, mock_learner)
        
        assert 'test_id' in completion
        assert 'insights' in completion
        assert 'recommendations' in completion
        assert framework.active_tests[test_id]['status'] == 'completed'
        
    def test_winner_determination(self):
        """Test determining test winner."""
        framework = DurationABTestingFramework()
        
        variants = [
            DurationVariant("v1", 180.0, "Control", "youtube", {}, datetime.now()),
            DurationVariant("v2", 150.0, "Shorter", "youtube", {}, datetime.now())
        ]
        
        metrics = {
            "v1": {
                'completion_rate': {'mean': 0.7, 'std': 0.05, 'count': 20},
                'engagement_score': {'mean': 0.65, 'std': 0.05, 'count': 20}
            },
            "v2": {
                'completion_rate': {'mean': 0.85, 'std': 0.03, 'count': 20},
                'engagement_score': {'mean': 0.8, 'std': 0.04, 'count': 20}
            }
        }
        
        # Mock statistical significance
        with patch.object(
            framework.performance_tracker,
            'calculate_statistical_significance',
            return_value=(True, 0.01)
        ):
            winner, is_significant = framework._determine_winner(
                variants, metrics, 0.95
            )
            
        assert winner == "v2"
        assert is_significant
        
    def test_test_history(self):
        """Test getting test history."""
        framework = DurationABTestingFramework()
        
        # Create multiple tests
        for i in range(3):
            framework.create_test(
                f"video_{i}", 180.0 + i * 60, {}, ['youtube']
            )
            
        history = framework.get_test_history()
        
        assert len(history) == 3
        assert all('test_id' in h for h in history)
        assert all('video_id' in h for h in history)
        assert all('status' in h for h in history)