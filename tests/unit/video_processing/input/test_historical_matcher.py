"""
Tests for Historical Video Matching System
"""

import pytest
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock

from backend.video_processing.input.historical_matcher import (
    HistoricalMatcher,
    HistoricalVideo,
    HistoricalMatch,
    PatternApplication
)


class TestHistoricalMatcher:
    """Test suite for historical matching system"""
    
    @pytest.fixture
    def matcher(self):
        """Create historical matcher instance"""
        return HistoricalMatcher()
        
    @pytest.fixture
    def sample_historical_video(self):
        """Create sample historical video"""
        return HistoricalVideo(
            video_id="hist_video_1",
            upload_date=datetime.now() - timedelta(days=30),
            content_type="tutorial",
            duration=480.0,
            resolution=(1920, 1080),
            performance_metrics={
                'success_score': 0.85,
                'engagement_rate': 0.72,
                'completion_rate': 0.65,
                'share_rate': 0.15
            },
            patterns=['strong_hook', 'clear_explanation', 'good_pacing'],
            feature_vector=np.random.rand(512),
            processing_settings={'preset': 'high_quality', 'fps': 30}
        )
        
    @pytest.mark.asyncio
    async def test_find_historical_matches(self, matcher):
        """Test finding historical matches"""
        # Mock feature store
        matcher.feature_store.find_similar_features = AsyncMock(
            return_value=[
                {'video_id': 'video1', 'similarity': 0.9},
                {'video_id': 'video2', 'similarity': 0.85}
            ]
        )
        
        # Mock video loading
        matcher._load_historical_video = AsyncMock(
            side_effect=[
                HistoricalVideo(
                    video_id='video1',
                    upload_date=datetime.now(),
                    content_type='tutorial',
                    duration=300,
                    resolution=(1920, 1080),
                    performance_metrics={'success_score': 0.8},
                    patterns=['pattern1'],
                    feature_vector=np.random.rand(512),
                    processing_settings={}
                ),
                HistoricalVideo(
                    video_id='video2',
                    upload_date=datetime.now(),
                    content_type='tutorial',
                    duration=400,
                    resolution=(1920, 1080),
                    performance_metrics={'success_score': 0.6},
                    patterns=['pattern2'],
                    feature_vector=np.random.rand(512),
                    processing_settings={}
                )
            ]
        )
        
        # Mock pattern matching
        matcher._find_matching_patterns = AsyncMock(
            side_effect=[['pattern1'], ['pattern2']]
        )
        
        # Mock performance comparison
        matcher._compare_performance = AsyncMock(
            return_value={'success_score_ratio': 1.2}
        )
        
        # Test finding matches
        feature_vector = np.random.rand(512)
        matches = await matcher.find_historical_matches(
            feature_vector,
            'tutorial',
            {'duration': 350},
            limit=10
        )
        
        assert len(matches) == 2
        assert isinstance(matches[0], HistoricalMatch)
        assert matches[0].video.video_id == 'video1'
        assert len(matches[0].matching_patterns) > 0
        
    @pytest.mark.asyncio
    async def test_analyze_success_patterns(self, matcher, sample_historical_video):
        """Test analyzing success patterns from matches"""
        # Create successful matches
        matches = [
            HistoricalMatch(
                video=sample_historical_video,
                similarity_score=0.9,
                matching_patterns=['strong_hook', 'good_pacing'],
                performance_comparison={},
                success_indicators=[],
                risk_factors=[]
            ),
            HistoricalMatch(
                video=HistoricalVideo(
                    video_id="video2",
                    upload_date=datetime.now(),
                    content_type="tutorial",
                    duration=500,
                    resolution=(1920, 1080),
                    performance_metrics={'success_score': 0.75},
                    patterns=['strong_hook', 'clear_cta'],
                    feature_vector=np.random.rand(512),
                    processing_settings={'preset': 'standard'}
                ),
                similarity_score=0.85,
                matching_patterns=['strong_hook'],
                performance_comparison={},
                success_indicators=[],
                risk_factors=[]
            )
        ]
        
        # Analyze patterns
        pattern_applications = await matcher.analyze_success_patterns(matches)
        
        assert len(pattern_applications) > 0
        assert pattern_applications[0].pattern_name == 'strong_hook'  # Most common
        assert pattern_applications[0].success_rate > 0.7
        assert len(pattern_applications[0].source_videos) >= 2
        
    @pytest.mark.asyncio
    async def test_compare_with_similar_videos(self, matcher):
        """Test performance comparison with similar videos"""
        # Create matches with varying performance
        matches = [
            HistoricalMatch(
                video=Mock(
                    performance_metrics={'success_score': 0.8, 'engagement_rate': 0.7}
                ),
                similarity_score=0.9,
                matching_patterns=['pattern1'],
                performance_comparison={},
                success_indicators=[],
                risk_factors=[]
            ),
            HistoricalMatch(
                video=Mock(
                    performance_metrics={'success_score': 0.6, 'engagement_rate': 0.5}
                ),
                similarity_score=0.85,
                matching_patterns=['pattern2'],
                performance_comparison={},
                success_indicators=[],
                risk_factors=[]
            )
        ]
        
        # Compare performance
        feature_vector = np.random.rand(512)
        comparison = await matcher.compare_with_similar_videos(
            feature_vector,
            matches
        )
        
        assert comparison['comparison_available'] is True
        assert 'metrics' in comparison
        assert comparison['metrics']['success_score']['average'] == 0.7
        assert comparison['performance_tier'] == 'above_average'
        assert len(comparison['top_performers']) > 0
        
    @pytest.mark.asyncio
    async def test_pattern_evolution(self, matcher):
        """Test tracking pattern evolution over time"""
        # Mock pattern history
        matcher.pattern_db.get_pattern_history = AsyncMock(
            return_value=[
                {'timestamp': datetime.now() - timedelta(days=i*10), 'success_rate': 0.7 + i*0.02}
                for i in range(5)
            ]
        )
        
        # Test evolution tracking
        evolution = await matcher.get_pattern_evolution('strong_hook')
        
        assert evolution['evolution_available'] is True
        assert evolution['pattern'] == 'strong_hook'
        assert evolution['trend'] == 'increasing'
        assert evolution['current_success_rate'] > 0.7
        
    def test_similarity_calculation(self, matcher, sample_historical_video):
        """Test comprehensive similarity calculation"""
        vector1 = np.random.rand(512)
        vector2 = np.random.rand(512)
        
        metadata1 = {
            'duration': 450,
            'resolution': [1920, 1080],
            'content_type': 'tutorial'
        }
        
        similarity = matcher._calculate_similarity(
            vector1,
            vector2,
            metadata1,
            sample_historical_video
        )
        
        assert 0 <= similarity <= 1
        # Should have high similarity for same content type
        assert similarity > 0.5
        
    def test_success_indicator_identification(self, matcher):
        """Test identifying success indicators"""
        video = Mock(
            performance_metrics={
                'success_score': 0.85,
                'engagement_rate': 0.75,
                'completion_rate': 0.7
            },
            patterns=['pattern1', 'pattern2', 'pattern3', 'pattern4', 'pattern5', 'pattern6']
        )
        
        performance = {
            'success_score_ratio': 1.3,
            'engagement_rate_ratio': 1.2,
            'completion_rate_ratio': 0.9
        }
        
        indicators = matcher._identify_success_indicators(video, performance)
        
        assert len(indicators) >= 3
        assert any('High overall success score' in i for i in indicators)
        assert any('Above average' in i for i in indicators)
        assert any('Multiple successful patterns' in i for i in indicators)
        
    def test_risk_factor_identification(self, matcher):
        """Test identifying risk factors"""
        video = Mock(
            performance_metrics={
                'success_score': 0.25,
                'engagement_rate': 0.3,
                'completion_rate': 0.4
            },
            patterns=[],
            duration=2400  # 40 minutes
        )
        
        performance = {
            'success_score_ratio': 0.5,
            'engagement_rate_ratio': 0.6,
            'completion_rate_ratio': 0.7
        }
        
        risks = matcher._identify_risk_factors(video, performance)
        
        assert len(risks) >= 3
        assert any('Low historical success rate' in r for r in risks)
        assert any('Below average' in r for r in risks)
        assert any('Long duration' in r for r in risks)
        
    def test_common_settings_extraction(self, matcher):
        """Test extracting common settings from videos"""
        settings_list = [
            {'preset': 'high', 'fps': 30, 'bitrate': 5000000},
            {'preset': 'high', 'fps': 30, 'bitrate': 6000000},
            {'preset': 'medium', 'fps': 60, 'bitrate': 5500000}
        ]
        
        common_settings = matcher._extract_common_settings(settings_list)
        
        assert common_settings['preset'] == 'high'  # Most common
        assert common_settings['fps'] == 30  # Most common
        assert common_settings['bitrate'] == 5500000  # Median
        
    def test_performance_tier_classification(self, matcher):
        """Test performance tier classification"""
        assert matcher._classify_performance_tier(0.85) == 'top_performer'
        assert matcher._classify_performance_tier(0.65) == 'above_average'
        assert matcher._classify_performance_tier(0.45) == 'average'
        assert matcher._classify_performance_tier(0.35) == 'below_average'
        
    @pytest.mark.asyncio
    async def test_content_type_baseline(self, matcher):
        """Test getting content type baseline metrics"""
        # Mock database query
        matcher.db_manager.get_content_type_baseline = AsyncMock(
            return_value={
                'success_score': 0.6,
                'engagement_rate': 0.55,
                'completion_rate': 0.5,
                'share_rate': 0.12
            }
        )
        
        baseline = await matcher._get_content_type_baseline('tutorial')
        
        assert baseline['success_score'] == 0.6
        assert 'engagement_rate' in baseline
        
        # Test caching
        baseline2 = await matcher._get_content_type_baseline('tutorial')
        assert baseline2 == baseline  # Should be cached