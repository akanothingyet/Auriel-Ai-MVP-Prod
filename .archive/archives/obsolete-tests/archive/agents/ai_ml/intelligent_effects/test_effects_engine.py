"""
Comprehensive Test Suite for Intelligent Effects Engine
======================================================

Tests all components of the intelligent effects system including:
- Effect engagement mapping
- Platform analysis
- Content matching
- Effect selection
- Intensity optimization
- Timing analysis
- Security validation
"""

import pytest
import numpy as np
import torch
from unittest.mock import Mock, patch
import tempfile
import os
from pathlib import Path

# Add project root to path
import sys
project_root = Path(__file__).parent.parent.parent.parent.parent
sys.path.append(str(project_root))

from backend.agents.ai_ml.intelligent_effects.effect_engagement_mapper import (
    EffectEngagementMapper, EffectType, EffectApplication, EngagementMetrics
)
from backend.agents.ai_ml.intelligent_effects.platform_effect_analyzer import (
    PlatformEffectAnalyzer, Platform
)
from backend.agents.ai_ml.intelligent_effects.content_effect_matcher import (
    ContentEffectMatcher, ContentType
)
from backend.agents.ai_ml.intelligent_effects.intelligent_effect_selector import (
    IntelligentEffectSelector, SelectionCriteria, SelectionStrategy
)
from backend.agents.ai_ml.intelligent_effects.effect_intensity_optimizer import (
    EffectIntensityOptimizer, OptimizationObjective
)
from backend.agents.ai_ml.intelligent_effects.effect_timing_analyzer import (
    EffectTimingAnalyzer, TimingStrategy
)
from backend.agents.ai_ml.intelligent_effects.secure_effects_manager import (
    SecureEffectsManager, RateLimitConfig, ThreatType, SecurityLevel
)


class TestEffectEngagementMapper:
    """Test effect engagement mapping functionality"""
    
    @pytest.fixture
    def mapper(self):
        return EffectEngagementMapper()
    
    @pytest.fixture
    def sample_effect(self):
        return EffectApplication(
            effect_type=EffectType.COLOR_FILTER,
            intensity=0.7,
            start_time=0.0,
            duration=5.0,
            parameters={'warmth': 0.6, 'saturation': 0.8},
            platform='tiktok',
            content_type='music'
        )
    
    @pytest.fixture
    def sample_metrics(self):
        return EngagementMetrics(
            retention_rate=0.8,
            completion_rate=0.75,
            replay_rate=0.3,
            share_rate=0.15,
            viral_score=0.65,
            platform_engagement=0.7
        )
    
    def test_initialization(self, mapper):
        """Test mapper initialization"""
        assert mapper is not None
        assert mapper.device is not None
        assert mapper.model is not None
        assert len(mapper.platform_patterns) >= 3
    
    def test_extract_effect_features(self, mapper, sample_effect):
        """Test feature extraction from effect application"""
        features = mapper.extract_effect_features(sample_effect)
        
        assert isinstance(features, np.ndarray)
        assert features.shape == (64,)
        assert np.all(features >= 0.0)
        assert np.all(features <= 1.0)
    
    def test_predict_engagement(self, mapper, sample_effect):
        """Test engagement prediction"""
        metrics = mapper.predict_engagement(sample_effect)
        
        assert isinstance(metrics, EngagementMetrics)
        assert 0.0 <= metrics.retention_rate <= 1.0
        assert 0.0 <= metrics.completion_rate <= 1.0
        assert 0.0 <= metrics.viral_score <= 1.0
        assert 0.0 <= metrics.platform_engagement <= 1.0
    
    def test_learn_from_performance(self, mapper, sample_effect, sample_metrics):
        """Test learning from actual performance"""
        initial_db_size = len(mapper.effect_database[sample_effect.effect_type])
        
        mapper.learn_from_performance(sample_effect, sample_metrics)
        
        new_db_size = len(mapper.effect_database[sample_effect.effect_type])
        assert new_db_size == initial_db_size + 1
    
    def test_get_best_effects_for_content(self, mapper):
        """Test getting best effects for content type"""
        recommendations = mapper.get_best_effects_for_content(
            'music', 'tiktok', count=3
        )
        
        assert len(recommendations) <= 3
        for rec in recommendations:
            assert 'effect_type' in rec
            assert 'predicted_engagement' in rec
            assert 'confidence' in rec
            assert isinstance(rec['effect_type'], EffectType)
    
    def test_analyze_effect_trends(self, mapper, sample_effect, sample_metrics):
        """Test trend analysis"""
        # Add some data
        for i in range(5):
            metrics = EngagementMetrics(
                retention_rate=0.8 + i * 0.02,
                completion_rate=0.75,
                replay_rate=0.3,
                share_rate=0.15,
                viral_score=0.6 + i * 0.05,
                platform_engagement=0.7
            )
            mapper.learn_from_performance(sample_effect, metrics)
        
        trends = mapper.analyze_effect_trends(timeframe_days=30)
        
        assert 'trending_effects' in trends
        assert 'declining_effects' in trends
        assert 'platform_preferences' in trends
    
    def test_model_save_load(self, mapper):
        """Test model saving and loading"""
        with tempfile.TemporaryDirectory() as tmpdir:
            model_path = os.path.join(tmpdir, 'test_model.pth')
            
            # Save model
            mapper.save_model(model_path)
            assert os.path.exists(model_path)
            
            # Create new mapper and load
            new_mapper = EffectEngagementMapper()
            new_mapper.load_model(model_path)
            
            # Basic functionality should work
            assert new_mapper.platform_patterns == mapper.platform_patterns


class TestPlatformEffectAnalyzer:
    """Test platform-specific effect analysis"""
    
    @pytest.fixture
    def analyzer(self):
        return PlatformEffectAnalyzer()
    
    def test_initialization(self, analyzer):
        """Test analyzer initialization"""
        assert analyzer is not None
        assert len(analyzer.platform_profiles) >= 3
        assert 'tiktok' in analyzer.platform_profiles
        assert 'youtube' in analyzer.platform_profiles
        assert 'instagram' in analyzer.platform_profiles
    
    def test_analyze_platform_preferences(self, analyzer):
        """Test platform preference analysis"""
        analysis = analyzer.analyze_platform_preferences('tiktok', 'music')
        
        assert 'platform' in analysis
        assert 'preferred_effects' in analysis
        assert 'optimal_settings' in analysis
        assert 'trend_alignment' in analysis
        assert 'confidence_scores' in analysis
        
        assert analysis['platform'] == 'tiktok'
        assert isinstance(analysis['preferred_effects'], list)
    
    def test_platform_profiles(self, analyzer):
        """Test platform profile structure"""
        for platform_key, profile in analyzer.platform_profiles.items():
            assert profile.name
            assert isinstance(profile.preferred_effects, list)
            assert isinstance(profile.avoided_effects, list)
            assert isinstance(profile.optimal_intensity_range, tuple)
            assert len(profile.optimal_intensity_range) == 2
            assert profile.optimal_intensity_range[0] <= profile.optimal_intensity_range[1]
    
    def test_learn_platform_performance(self, analyzer):
        """Test learning from platform performance"""
        effect = EffectApplication(
            effect_type=EffectType.COLOR_FILTER,
            intensity=0.7,
            start_time=0.0,
            duration=5.0,
            parameters={},
            platform='tiktok',
            content_type='music'
        )
        
        metrics = EngagementMetrics(
            retention_rate=0.8,
            completion_rate=0.75,
            replay_rate=0.3,
            share_rate=0.15,
            viral_score=0.65,
            platform_engagement=0.7
        )
        
        initial_size = len(analyzer.platform_performance['tiktok'][effect.effect_type.value])
        analyzer.learn_platform_performance('tiktok', effect, metrics, 'music')
        new_size = len(analyzer.platform_performance['tiktok'][effect.effect_type.value])
        
        assert new_size == initial_size + 1
    
    def test_compare_platforms(self, analyzer):
        """Test platform comparison"""
        # Add some test data
        effect = EffectApplication(
            effect_type=EffectType.COLOR_FILTER,
            intensity=0.7,
            start_time=0.0,
            duration=5.0,
            parameters={},
            platform='tiktok',
            content_type='music'
        )
        
        metrics = EngagementMetrics(
            retention_rate=0.8,
            completion_rate=0.75,
            replay_rate=0.3,
            share_rate=0.15,
            viral_score=0.85,
            platform_engagement=0.7
        )
        
        analyzer.learn_platform_performance('tiktok', effect, metrics, 'music')
        
        comparison = analyzer.compare_platforms(EffectType.COLOR_FILTER, 'music')
        
        assert 'effect_type' in comparison
        assert 'platform_rankings' in comparison
        assert comparison['effect_type'] == EffectType.COLOR_FILTER
    
    def test_cross_platform_strategy(self, analyzer):
        """Test cross-platform strategy generation"""
        strategy = analyzer.get_cross_platform_strategy('music')
        
        assert 'universal_effects' in strategy
        assert 'platform_specific' in strategy
        assert 'adaptation_required' in strategy
        assert 'optimization_priority' in strategy


class TestContentEffectMatcher:
    """Test content-specific effect matching"""
    
    @pytest.fixture
    def matcher(self):
        return ContentEffectMatcher()
    
    def test_initialization(self, matcher):
        """Test matcher initialization"""
        assert matcher is not None
        assert len(matcher.content_profiles) >= 5
        assert 'gaming' in matcher.content_profiles
        assert 'vlog' in matcher.content_profiles
        assert 'tutorial' in matcher.content_profiles
    
    def test_analyze_content_compatibility(self, matcher):
        """Test content compatibility analysis"""
        effects = [EffectType.COLOR_FILTER, EffectType.BRIGHTNESS, EffectType.BLUR]
        analysis = matcher.analyze_content_compatibility('gaming', effects)
        
        assert 'content_type' in analysis
        assert 'effect_rankings' in analysis
        assert 'optimal_combinations' in analysis
        assert 'timing_recommendations' in analysis
        
        assert analysis['content_type'] == 'gaming'
        assert len(analysis['effect_rankings']) == len(effects)
        
        for ranking in analysis['effect_rankings']:
            assert 'effect' in ranking
            assert 'compatibility_score' in ranking
            assert 'optimal_parameters' in ranking
            assert 0.0 <= ranking['compatibility_score'] <= 1.0
    
    def test_content_profiles(self, matcher):
        """Test content profile structure"""
        for content_key, profile in matcher.content_profiles.items():
            assert profile.content_type
            assert isinstance(profile.optimal_effects, list)
            assert isinstance(profile.avoided_effects, list)
            assert isinstance(profile.intensity_preferences, dict)
            assert isinstance(profile.timing_patterns, dict)
            assert isinstance(profile.success_factors, dict)
    
    def test_learn_content_performance(self, matcher):
        """Test learning from content performance"""
        effect = EffectApplication(
            effect_type=EffectType.COLOR_FILTER,
            intensity=0.7,
            start_time=0.0,
            duration=5.0,
            parameters={},
            platform='tiktok',
            content_type='gaming'
        )
        
        metrics = EngagementMetrics(
            retention_rate=0.8,
            completion_rate=0.75,
            replay_rate=0.3,
            share_rate=0.15,
            viral_score=0.65,
            platform_engagement=0.7
        )
        
        initial_size = len(matcher.content_performance['gaming'][effect.effect_type.value])
        matcher.learn_content_performance('gaming', effect, metrics)
        new_size = len(matcher.content_performance['gaming'][effect.effect_type.value])
        
        assert new_size == initial_size + 1
    
    def test_get_content_insights(self, matcher):
        """Test content insights generation"""
        insights = matcher.get_content_insights('gaming')
        
        assert 'content_type' in insights
        assert 'profile_summary' in insights
        assert insights['content_type'] == 'gaming'


class TestIntelligentEffectSelector:
    """Test main effect selection system"""
    
    @pytest.fixture
    def selector(self):
        return IntelligentEffectSelector()
    
    @pytest.fixture
    def sample_criteria(self):
        return SelectionCriteria(
            content_type='gaming',
            platform='tiktok',
            duration=30.0,
            strategy=SelectionStrategy.BALANCED
        )
    
    def test_initialization(self, selector):
        """Test selector initialization"""
        assert selector is not None
        assert selector.engagement_mapper is not None
        assert selector.platform_analyzer is not None
        assert selector.content_matcher is not None
        assert len(selector.strategy_weights) == len(SelectionStrategy)
    
    def test_select_effects(self, selector, sample_criteria):
        """Test effect selection"""
        recommendations = selector.select_effects(sample_criteria, num_recommendations=3)
        
        assert len(recommendations) <= 3
        for rec in recommendations:
            assert hasattr(rec, 'effect_type')
            assert hasattr(rec, 'confidence_score')
            assert hasattr(rec, 'predicted_engagement')
            assert hasattr(rec, 'optimal_parameters')
            assert hasattr(rec, 'reasoning')
            
            assert isinstance(rec.effect_type, EffectType)
            assert 0.0 <= rec.confidence_score <= 1.0
            assert isinstance(rec.reasoning, list)
    
    def test_different_strategies(self, selector):
        """Test different selection strategies"""
        base_criteria = SelectionCriteria(
            content_type='gaming',
            platform='tiktok'
        )
        
        for strategy in SelectionStrategy:
            criteria = SelectionCriteria(
                content_type=base_criteria.content_type,
                platform=base_criteria.platform,
                strategy=strategy
            )
            
            recommendations = selector.select_effects(criteria, num_recommendations=2)
            assert len(recommendations) <= 2
    
    def test_learn_from_performance(self, selector, sample_criteria):
        """Test learning from performance feedback"""
        effect = EffectApplication(
            effect_type=EffectType.COLOR_FILTER,
            intensity=0.7,
            start_time=0.0,
            duration=5.0,
            parameters={},
            platform=sample_criteria.platform,
            content_type=sample_criteria.content_type
        )
        
        metrics = EngagementMetrics(
            retention_rate=0.8,
            completion_rate=0.75,
            replay_rate=0.3,
            share_rate=0.15,
            viral_score=0.65,
            platform_engagement=0.7
        )
        
        # Should not raise exception
        selector.learn_from_performance(effect, metrics, sample_criteria)
    
    def test_get_selection_insights(self, selector, sample_criteria):
        """Test selection insights generation"""
        insights = selector.get_selection_insights(sample_criteria)
        
        assert 'criteria' in insights
        assert 'platform_insights' in insights
        assert 'content_insights' in insights
        assert 'strategy_analysis' in insights
        assert 'recommendations_summary' in insights


class TestEffectIntensityOptimizer:
    """Test intensity optimization functionality"""
    
    @pytest.fixture
    def optimizer(self):
        return EffectIntensityOptimizer()
    
    @pytest.fixture
    def sample_effect(self):
        return EffectApplication(
            effect_type=EffectType.COLOR_FILTER,
            intensity=0.5,
            start_time=0.0,
            duration=5.0,
            parameters={},
            platform='tiktok',
            content_type='gaming'
        )
    
    @pytest.fixture
    def sample_context(self):
        return {
            'platform': 'tiktok',
            'content_type': 'gaming',
            'duration': 30.0,
            'energy_level': 0.8,
            'visual_complexity': 0.6
        }
    
    def test_initialization(self, optimizer):
        """Test optimizer initialization"""
        assert optimizer is not None
        assert optimizer.model is not None
        assert len(optimizer.default_ranges) > 0
    
    def test_optimize_intensity(self, optimizer, sample_effect, sample_context):
        """Test intensity optimization"""
        result = optimizer.optimize_intensity(
            sample_effect, 
            sample_context, 
            OptimizationObjective.BALANCED
        )
        
        assert hasattr(result, 'optimal_intensity')
        assert hasattr(result, 'predicted_performance')
        assert hasattr(result, 'confidence_score')
        assert hasattr(result, 'tested_intensities')
        assert hasattr(result, 'performance_curve')
        assert hasattr(result, 'reasoning')
        
        assert 0.0 <= result.optimal_intensity <= 1.0
        assert 0.0 <= result.predicted_performance <= 1.0
        assert 0.0 <= result.confidence_score <= 1.0
        assert isinstance(result.reasoning, list)
    
    def test_different_objectives(self, optimizer, sample_effect, sample_context):
        """Test optimization with different objectives"""
        for objective in OptimizationObjective:
            result = optimizer.optimize_intensity(sample_effect, sample_context, objective)
            assert result is not None
            assert 0.0 <= result.optimal_intensity <= 1.0
    
    def test_learn_from_actual_performance(self, optimizer, sample_effect, sample_context):
        """Test learning from actual performance"""
        metrics = EngagementMetrics(
            retention_rate=0.8,
            completion_rate=0.75,
            replay_rate=0.3,
            share_rate=0.15,
            viral_score=0.65,
            platform_engagement=0.7
        )
        
        # Should not raise exception
        optimizer.learn_from_actual_performance(
            sample_effect, sample_context, metrics, OptimizationObjective.VIRAL_SCORE
        )
    
    def test_get_intensity_insights(self, optimizer):
        """Test intensity insights generation"""
        context = {'platform': 'tiktok', 'content_type': 'gaming'}
        insights = optimizer.get_intensity_insights(EffectType.COLOR_FILTER, context)
        
        assert 'effect_type' in insights
        assert 'context' in insights
        assert 'optimization_history_count' in insights
        assert 'recommended_range' in insights


class TestEffectTimingAnalyzer:
    """Test timing analysis functionality"""
    
    @pytest.fixture
    def analyzer(self):
        return EffectTimingAnalyzer()
    
    @pytest.fixture
    def sample_video_data(self):
        return {
            'duration': 30.0,
            'audio_features': {
                'beats': [i * 0.5 for i in range(60)],
                'tempo': 120
            },
            'visual_features': {
                'scene_changes': [
                    {'time': 10.0, 'strength': 0.8},
                    {'time': 20.0, 'strength': 0.6}
                ]
            },
            'engagement_timeline': [
                {'time': i * 0.5, 'score': 0.5 + 0.3 * np.sin(i * 0.1)}
                for i in range(60)
            ],
            'emotion_features': {
                'timeline': [
                    {'time': i * 0.5, 'intensity': 0.5 + 0.2 * np.cos(i * 0.1)}
                    for i in range(60)
                ]
            }
        }
    
    @pytest.fixture
    def sample_context(self):
        return {
            'platform': 'tiktok',
            'content_type': 'music',
            'duration': 30.0
        }
    
    def test_initialization(self, analyzer):
        """Test analyzer initialization"""
        assert analyzer is not None
        assert analyzer.model is not None
        assert len(analyzer.strategy_configs) == len(TimingStrategy)
    
    def test_analyze_timing(self, analyzer, sample_video_data, sample_context):
        """Test timing analysis"""
        analysis = analyzer.analyze_timing(
            sample_video_data, 
            EffectType.COLOR_FILTER, 
            sample_context,
            TimingStrategy.PEAK_MOMENTS
        )
        
        assert hasattr(analysis, 'recommended_points')
        assert hasattr(analysis, 'strategy')
        assert hasattr(analysis, 'overall_confidence')
        assert hasattr(analysis, 'timing_insights')
        assert hasattr(analysis, 'alternative_strategies')
        
        assert isinstance(analysis.recommended_points, list)
        assert isinstance(analysis.strategy, TimingStrategy)
        assert 0.0 <= analysis.overall_confidence <= 1.0
    
    def test_different_strategies(self, analyzer, sample_video_data, sample_context):
        """Test different timing strategies"""
        strategies_to_test = [
            TimingStrategy.PEAK_MOMENTS,
            TimingStrategy.TRANSITION_POINTS,
            TimingStrategy.RHYTHMIC,
            TimingStrategy.STORYTELLING
        ]
        
        for strategy in strategies_to_test:
            analysis = analyzer.analyze_timing(
                sample_video_data, 
                EffectType.COLOR_FILTER, 
                sample_context,
                strategy
            )
            assert analysis is not None
            assert analysis.strategy == strategy
    
    def test_timing_point_validation(self, analyzer, sample_video_data, sample_context):
        """Test timing point validation"""
        analysis = analyzer.analyze_timing(
            sample_video_data, 
            EffectType.COLOR_FILTER, 
            sample_context
        )
        
        for point in analysis.recommended_points:
            assert hasattr(point, 'start_time')
            assert hasattr(point, 'duration')
            assert hasattr(point, 'confidence')
            assert hasattr(point, 'reasoning')
            assert hasattr(point, 'sync_type')
            
            assert point.start_time >= 0.0
            assert point.duration > 0.0
            assert 0.0 <= point.confidence <= 1.0
            assert isinstance(point.reasoning, str)


class TestSecureEffectsManager:
    """Test security functionality"""
    
    @pytest.fixture
    def security_manager(self):
        config = RateLimitConfig(
            requests_per_minute=10,
            requests_per_hour=100,
            burst_limit=5,
            cooldown_period=60
        )
        return SecureEffectsManager(config)
    
    @pytest.fixture
    def valid_effect(self):
        return EffectApplication(
            effect_type=EffectType.COLOR_FILTER,
            intensity=0.7,
            start_time=0.0,
            duration=5.0,
            parameters={'warmth': 0.6},
            platform='tiktok',
            content_type='gaming'
        )
    
    @pytest.fixture
    def invalid_effect(self):
        return EffectApplication(
            effect_type=EffectType.COLOR_FILTER,
            intensity=2.0,  # Invalid intensity
            start_time=-5.0,  # Invalid start time
            duration=500.0,  # Too long duration
            parameters={'<script>alert("xss")</script>': 'malicious'},
            platform='tiktok',
            content_type='gaming'
        )
    
    def test_initialization(self, security_manager):
        """Test security manager initialization"""
        assert security_manager is not None
        assert security_manager.validator is not None
        assert security_manager.rate_limiter is not None
        assert security_manager.auditor is not None
    
    def test_secure_effect_request_valid(self, security_manager, valid_effect):
        """Test valid effect request"""
        success, message, sanitized = security_manager.secure_effect_request(
            valid_effect, 'test_user', '127.0.0.1'
        )
        
        assert success is True
        assert sanitized is not None
        assert isinstance(sanitized, EffectApplication)
    
    def test_secure_effect_request_invalid(self, security_manager, invalid_effect):
        """Test invalid effect request"""
        success, message, sanitized = security_manager.secure_effect_request(
            invalid_effect, 'test_user', '127.0.0.1'
        )
        
        assert success is False
        assert sanitized is None
        assert 'Validation failed' in message
    
    def test_rate_limiting(self, security_manager, valid_effect):
        """Test rate limiting functionality"""
        user_id = 'rate_test_user'
        
        # Make requests up to the limit
        for i in range(5):  # Burst limit is 5
            success, _, _ = security_manager.secure_effect_request(
                valid_effect, user_id, '127.0.0.1'
            )
            assert success is True
        
        # Next request should be rate limited
        success, message, _ = security_manager.secure_effect_request(
            valid_effect, user_id, '127.0.0.1'
        )
        assert success is False
        assert 'Rate limit exceeded' in message
    
    def test_validate_effect_metrics(self, security_manager):
        """Test metrics validation"""
        valid_metrics = EngagementMetrics(
            retention_rate=0.8,
            completion_rate=0.75,
            replay_rate=0.3,
            share_rate=0.15,
            viral_score=0.65,
            platform_engagement=0.7
        )
        
        success, message = security_manager.validate_effect_metrics(
            valid_metrics, 'test_user', '127.0.0.1'
        )
        assert success is True
        
        # Test invalid metrics
        invalid_metrics = EngagementMetrics(
            retention_rate=1.5,  # Invalid value
            completion_rate=0.75,
            replay_rate=0.3,
            share_rate=0.15,
            viral_score=0.65,
            platform_engagement=0.7
        )
        
        success, message = security_manager.validate_effect_metrics(
            invalid_metrics, 'test_user', '127.0.0.1'
        )
        assert success is False
    
    def test_get_security_status(self, security_manager):
        """Test security status reporting"""
        status = security_manager.get_security_status()
        
        assert 'security_settings' in status
        assert 'rate_limiter_status' in status
        assert 'security_summary' in status
        assert 'validator_ranges' in status
    
    def test_generate_security_report(self, security_manager, valid_effect):
        """Test security report generation"""
        # Generate some activity
        for i in range(3):
            security_manager.secure_effect_request(
                valid_effect, f'user_{i}', f'192.168.1.{i}'
            )
        
        report = security_manager.generate_security_report(time_range_hours=1)
        
        assert 'time_range_hours' in report
        assert 'total_events' in report
        assert 'severity_breakdown' in report
        assert 'threat_breakdown' in report
        assert 'recommendations' in report


class TestIntegration:
    """Integration tests for the complete effects system"""
    
    @pytest.fixture
    def complete_system(self):
        """Set up complete effects system"""
        return {
            'selector': IntelligentEffectSelector(),
            'security': SecureEffectsManager(),
            'optimizer': EffectIntensityOptimizer(),
            'timing': EffectTimingAnalyzer()
        }
    
    def test_end_to_end_workflow(self, complete_system):
        """Test complete end-to-end workflow"""
        selector = complete_system['selector']
        security = complete_system['security']
        optimizer = complete_system['optimizer']
        timing = complete_system['timing']
        
        # 1. Get effect recommendations
        criteria = SelectionCriteria(
            content_type='gaming',
            platform='tiktok',
            strategy=SelectionStrategy.BALANCED
        )
        
        recommendations = selector.select_effects(criteria, num_recommendations=1)
        assert len(recommendations) > 0
        
        selected_effect_type = recommendations[0].effect_type
        
        # 2. Create effect application
        effect = EffectApplication(
            effect_type=selected_effect_type,
            intensity=0.7,
            start_time=0.0,
            duration=5.0,
            parameters={},
            platform=criteria.platform,
            content_type=criteria.content_type
        )
        
        # 3. Security validation
        success, message, sanitized_effect = security.secure_effect_request(
            effect, 'test_user', '127.0.0.1'
        )
        assert success is True
        assert sanitized_effect is not None
        
        # 4. Optimize intensity
        context = {
            'platform': criteria.platform,
            'content_type': criteria.content_type,
            'duration': 30.0
        }
        
        optimization_result = optimizer.optimize_intensity(
            sanitized_effect, context, OptimizationObjective.BALANCED
        )
        assert optimization_result is not None
        
        # 5. Analyze timing
        video_data = {
            'duration': 30.0,
            'audio_features': {'beats': [i * 0.5 for i in range(60)], 'tempo': 120},
            'engagement_timeline': [
                {'time': i * 0.5, 'score': 0.6 + 0.2 * np.sin(i * 0.1)}
                for i in range(60)
            ]
        }
        
        timing_analysis = timing.analyze_timing(
            video_data, selected_effect_type, context
        )
        assert timing_analysis is not None
        assert len(timing_analysis.recommended_points) > 0
        
        # 6. Learn from performance
        metrics = EngagementMetrics(
            retention_rate=0.8,
            completion_rate=0.75,
            replay_rate=0.3,
            share_rate=0.15,
            viral_score=0.65,
            platform_engagement=0.7
        )
        
        selector.learn_from_performance(sanitized_effect, metrics, criteria)
        optimizer.learn_from_actual_performance(
            sanitized_effect, context, metrics, OptimizationObjective.BALANCED
        )
        
        # Validate metrics
        metrics_valid, _ = security.validate_effect_metrics(
            metrics, 'test_user', '127.0.0.1'
        )
        assert metrics_valid is True
    
    def test_cross_component_consistency(self, complete_system):
        """Test consistency across components"""
        selector = complete_system['selector']
        
        # Get recommendations from selector
        criteria = SelectionCriteria(
            content_type='music',
            platform='tiktok',
            strategy=SelectionStrategy.PLATFORM_OPTIMIZED
        )
        
        recommendations = selector.select_effects(criteria, num_recommendations=3)
        
        # Verify each recommendation is valid for other components
        for rec in recommendations:
            effect = EffectApplication(
                effect_type=rec.effect_type,
                intensity=rec.optimal_parameters.get('intensity', 0.7),
                start_time=0.0,
                duration=rec.optimal_parameters.get('duration', 5.0),
                parameters={},
                platform=criteria.platform,
                content_type=criteria.content_type
            )
            
            # Should pass security validation
            success, _, _ = complete_system['security'].secure_effect_request(
                effect, 'test_user', '127.0.0.1'
            )
            assert success is True
    
    def test_performance_under_load(self, complete_system):
        """Test system performance under load"""
        import time
        
        selector = complete_system['selector']
        security = complete_system['security']
        
        start_time = time.time()
        
        # Simulate multiple concurrent requests
        for i in range(10):
            criteria = SelectionCriteria(
                content_type='gaming',
                platform='tiktok',
                strategy=SelectionStrategy.BALANCED
            )
            
            recommendations = selector.select_effects(criteria, num_recommendations=2)
            assert len(recommendations) > 0
            
            for rec in recommendations:
                effect = EffectApplication(
                    effect_type=rec.effect_type,
                    intensity=0.7,
                    start_time=0.0,
                    duration=5.0,
                    parameters={},
                    platform=criteria.platform,
                    content_type=criteria.content_type
                )
                
                success, _, _ = security.secure_effect_request(
                    effect, f'user_{i}', f'192.168.1.{i % 10}'
                )
                # Some may fail due to rate limiting, that's expected
        
        end_time = time.time()
        
        # Should complete in reasonable time
        assert end_time - start_time < 10.0  # 10 seconds max


if __name__ == '__main__':
    # Run tests with pytest
    pytest.main([__file__, '-v', '--tb=short'])