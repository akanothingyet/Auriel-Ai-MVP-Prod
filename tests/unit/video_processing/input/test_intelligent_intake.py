"""
Tests for Intelligent Video Intake System
"""

import pytest
import asyncio
import numpy as np
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from backend.video_processing.input.intelligent_intake import (
    IntelligentIntakeSystem,
    ContentAnalysis,
    SimilarityMatch,
    OptimizationSuggestion,
    IntakeAnalysis
)
from backend.video_processing.input.handler import VideoMetadata


class TestIntelligentIntakeSystem:
    """Test suite for intelligent intake system"""
    
    @pytest.fixture
    def intake_system(self):
        """Create intake system instance"""
        return IntelligentIntakeSystem()
        
    @pytest.fixture
    def sample_metadata(self):
        """Create sample video metadata"""
        return VideoMetadata(
            file_path="/test/video.mp4",
            file_size=100000000,  # 100MB
            duration=300.0,  # 5 minutes
            resolution=(1920, 1080),
            fps=30.0,
            codec="h264",
            bitrate=5000000,
            audio_tracks=1,
            creation_date=datetime.now(),
            format="mp4",
            has_audio=True,
            checksum="abc123"
        )
        
    @pytest.fixture
    def sample_features(self):
        """Create sample feature vector"""
        return np.random.rand(512)
        
    @pytest.mark.asyncio
    async def test_content_type_detection(self, intake_system):
        """Test content type auto-detection"""
        # Mock pattern recognizer
        intake_system.pattern_recognizer.recognize_content_patterns = AsyncMock(
            return_value=[
                {'pattern_name': 'gaming_action'},
                {'pattern_name': 'commentary_style'},
                {'pattern_name': 'gameplay_footage'}
            ]
        )
        
        # Mock feature extractors
        intake_system.visual_extractor.extract_sample_features = AsyncMock(
            return_value=np.random.rand(256)
        )
        intake_system.audio_extractor.extract_sample_features = AsyncMock(
            return_value=np.random.rand(256)
        )
        
        # Test content analysis
        content_analysis = await intake_system._analyze_content_type(
            Path("/test/video.mp4"),
            Mock()
        )
        
        assert content_analysis.content_type == 'gaming'
        assert 'gaming' in content_analysis.confidence_scores
        assert len(content_analysis.detected_patterns) == 3
        
    @pytest.mark.asyncio
    async def test_similar_video_matching(self, intake_system, sample_metadata):
        """Test finding similar videos"""
        # Mock historical matcher
        intake_system.historical_matcher.find_historical_matches = AsyncMock(
            return_value=[
                Mock(
                    video=Mock(
                        video_id="video1",
                        performance_metrics={'success_score': 0.8}
                    ),
                    similarity_score=0.9,
                    matching_patterns=['pattern1', 'pattern2']
                ),
                Mock(
                    video=Mock(
                        video_id="video2",
                        performance_metrics={'success_score': 0.6}
                    ),
                    similarity_score=0.85,
                    matching_patterns=['pattern1']
                )
            ]
        )
        
        # Test finding similar videos
        content_analysis = ContentAnalysis(
            content_type='gaming',
            primary_category='gaming',
            secondary_categories=[],
            detected_patterns=[],
            confidence_scores={}
        )
        
        similar_videos = await intake_system._find_similar_videos(
            Path("/test/video.mp4"),
            sample_metadata,
            content_analysis
        )
        
        assert len(similar_videos) == 2
        assert similar_videos[0].video_id == "video1"
        assert similar_videos[0].similarity_score == 0.9
        assert similar_videos[0].successful is True
        assert similar_videos[1].successful is False
        
    @pytest.mark.asyncio
    async def test_success_prediction(self, intake_system, sample_metadata, sample_features):
        """Test success prediction scoring"""
        # Mock success predictor
        intake_system.success_predictor.predict_success = AsyncMock(
            return_value=Mock(
                overall_score=0.75,
                confidence=0.85,
                factors=Mock(),
                contributing_patterns=['strong_hook', 'good_pacing'],
                risk_factors=['long_duration'],
                opportunities=['trending_content']
            )
        )
        
        # Mock feature extraction
        intake_system._extract_comprehensive_features = AsyncMock(
            return_value=sample_features
        )
        
        # Test prediction
        content_analysis = ContentAnalysis(
            content_type='tutorial',
            primary_category='tutorial',
            secondary_categories=[],
            detected_patterns=[],
            confidence_scores={}
        )
        
        score = await intake_system._predict_success(
            Path("/test/video.mp4"),
            sample_metadata,
            content_analysis,
            []
        )
        
        assert score == 0.75
        assert hasattr(intake_system, '_last_prediction_details')
        
    @pytest.mark.asyncio
    async def test_optimization_suggestions(self, intake_system, sample_metadata):
        """Test optimization suggestion generation"""
        content_analysis = ContentAnalysis(
            content_type='tutorial',
            primary_category='tutorial',
            secondary_categories=['educational'],
            detected_patterns=['clear_explanation'],
            confidence_scores={'tutorial': 0.9}
        )
        
        # Mock optimal duration
        intake_system._get_optimal_duration = AsyncMock(return_value=480)
        intake_system._get_content_specific_suggestions = AsyncMock(
            return_value=[
                OptimizationSuggestion(
                    category='content',
                    suggestion='Add chapter markers',
                    impact_score=0.7,
                    confidence=0.8
                )
            ]
        )
        
        suggestions = await intake_system._generate_optimization_suggestions(
            sample_metadata,
            content_analysis,
            [],
            0.7
        )
        
        assert len(suggestions) >= 1
        assert any(s.category == 'content' for s in suggestions)
        
    def test_warning_generation(self, intake_system, sample_metadata):
        """Test warning system for poor performers"""
        # Create mock similar videos with poor performance
        similar_videos = [
            SimilarityMatch(
                video_id=f"video{i}",
                similarity_score=0.8,
                performance_metrics={'success_score': 0.2},
                successful=False,
                matched_patterns=[]
            ) for i in range(4)
        ]
        
        warnings = intake_system._generate_warnings(
            sample_metadata,
            similar_videos,
            0.25  # Low prediction
        )
        
        assert len(warnings) >= 2
        assert any('Low success prediction' in w for w in warnings)
        assert any('Similar videos have historically performed poorly' in w for w in warnings)
        
    def test_success_factor_identification(self, intake_system, sample_metadata):
        """Test success factor highlighting"""
        content_analysis = ContentAnalysis(
            content_type='tutorial',
            primary_category='tutorial',
            secondary_categories=[],
            detected_patterns=[],
            confidence_scores={}
        )
        
        # HD video with good similar videos
        similar_videos = [
            SimilarityMatch(
                video_id=f"video{i}",
                similarity_score=0.8,
                performance_metrics={'success_score': 0.8},
                successful=True,
                matched_patterns=[]
            ) for i in range(3)
        ]
        
        factors = intake_system._identify_success_factors(
            sample_metadata,
            content_analysis,
            similar_videos
        )
        
        assert len(factors) >= 2
        assert any('Strong content category' in f for f in factors)
        assert any('High quality video format' in f for f in factors)
        
    def test_priority_calculation(self, intake_system, sample_metadata):
        """Test processing priority calculation"""
        content_analysis = ContentAnalysis(
            content_type='tutorial',
            primary_category='tutorial',
            secondary_categories=[],
            detected_patterns=[],
            confidence_scores={}
        )
        
        # High success prediction
        priority = intake_system._calculate_priority(
            sample_metadata,
            0.8,  # High success
            content_analysis
        )
        
        assert priority >= 7  # Should be boosted
        
        # Low success prediction
        priority_low = intake_system._calculate_priority(
            sample_metadata,
            0.3,  # Low success
            content_analysis
        )
        
        assert priority_low < priority
        
    def test_resource_allocation(self, intake_system, sample_metadata):
        """Test intelligent resource allocation"""
        content_analysis = ContentAnalysis(
            content_type='gaming',
            primary_category='gaming',
            secondary_categories=[],
            detected_patterns=[],
            confidence_scores={}
        )
        
        allocation = intake_system._determine_resource_allocation(
            sample_metadata,
            content_analysis
        )
        
        assert allocation['gpu_required'] is True
        assert allocation['processing_profile'] == 'gaming_optimized'
        assert allocation['memory_gb'] >= 8
        
    @pytest.mark.asyncio
    async def test_batch_analysis(self, intake_system):
        """Test batch pattern analysis"""
        # Mock components
        intake_system.video_handler.extract_metadata = Mock(
            side_effect=[
                Mock(duration=300, checksum=f"hash{i}")
                for i in range(3)
            ]
        )
        
        intake_system._extract_batch_features = AsyncMock(
            side_effect=[np.random.rand(512) for _ in range(3)]
        )
        
        intake_system.pattern_recognizer.find_common_patterns = AsyncMock(
            return_value=[
                {'pattern_name': 'common_intro', 'frequency': 0.8},
                {'pattern_name': 'similar_pacing', 'frequency': 0.6}
            ]
        )
        
        intake_system.analyze_video_intake = AsyncMock(
            side_effect=[
                Mock(
                    video_metadata=Mock(duration=300),
                    content_analysis=Mock(content_type='tutorial'),
                    success_prediction=0.7,
                    optimization_suggestions=[]
                ) for _ in range(3)
            ]
        )
        
        # Test batch analysis
        result = await intake_system.batch_analyze(
            [f"/test/video{i}.mp4" for i in range(3)]
        )
        
        assert result['success'] is True
        assert result['analyzed'] == 3
        assert len(result['common_patterns']) == 2
        assert 'series_detection' in result
        assert 'batch_insights' in result
        
    @pytest.mark.asyncio
    async def test_complete_intake_flow(self, intake_system, sample_metadata):
        """Test complete intake analysis flow"""
        # Mock all dependencies
        intake_system.video_handler.validate_video = Mock(
            return_value={'valid': True, 'errors': []}
        )
        intake_system.video_handler.extract_metadata = Mock(
            return_value=sample_metadata
        )
        
        # Mock ML components
        with patch.multiple(
            intake_system,
            _analyze_content_type=AsyncMock(
                return_value=ContentAnalysis(
                    content_type='tutorial',
                    primary_category='tutorial',
                    secondary_categories=[],
                    detected_patterns=['clear_speech', 'step_by_step'],
                    confidence_scores={'tutorial': 0.9}
                )
            ),
            _find_similar_videos=AsyncMock(return_value=[]),
            _predict_success=AsyncMock(return_value=0.75),
            _generate_optimization_suggestions=AsyncMock(
                return_value=[
                    OptimizationSuggestion(
                        category='quality',
                        suggestion='Increase resolution',
                        impact_score=0.6,
                        confidence=0.8
                    )
                ]
            ),
            _cache_analysis=AsyncMock()
        ):
            
            # Run analysis
            analysis = await intake_system.analyze_video_intake("/test/video.mp4")
            
            assert analysis is not None
            assert analysis.content_analysis.content_type == 'tutorial'
            assert analysis.success_prediction == 0.75
            assert len(analysis.optimization_suggestions) == 1
            assert analysis.processing_priority >= 5
            
    def test_series_detection(self, intake_system):
        """Test video series detection"""
        # Create metadata for series
        metadata_list = [
            Mock(duration=600 + i*10)  # Similar durations
            for i in range(5)
        ]
        
        file_paths = [
            f"Tutorial_Part_{i+1}_Final.mp4"
            for i in range(5)
        ]
        
        series_info = intake_system._detect_video_series(
            metadata_list,
            file_paths
        )
        
        assert series_info['is_series'] is True
        assert series_info['series_name'] == 'Tutorial_Part'
        assert len(series_info['episode_order']) == 5
        
    def test_processing_order_optimization(self, intake_system):
        """Test optimized processing order"""
        analyses = [
            Mock(
                processing_priority=5,
                success_prediction=0.7,
                video_metadata=Mock(duration=600, resolution=(1920, 1080))
            ),
            Mock(
                processing_priority=8,
                success_prediction=0.9,
                video_metadata=Mock(duration=300, resolution=(1920, 1080))
            ),
            Mock(
                processing_priority=8,
                success_prediction=0.8,
                video_metadata=Mock(duration=400, resolution=(1920, 1080))
            )
        ]
        
        order = intake_system._optimize_processing_order(analyses)
        
        # Should prioritize high priority, high success, shorter videos
        assert order[0] == 1  # Highest priority + success
        assert order[1] == 2  # Same priority, lower success
        assert order[2] == 0  # Lowest priority