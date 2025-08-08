"""
Unit tests for Color Grading Intelligence Engine
==============================================
"""

import pytest
import numpy as np
import cv2
import asyncio
from unittest.mock import Mock, patch, MagicMock
from PIL import Image
from typing import List, Dict, Any

from backend.agents.ai_ml.color_grading.color_grading_engine import (
    ColorGradingEngine,
    ColorMood,
    ColorTrend,
    PlatformColorProfile,
    ColorPalette,
    ColorGradingRecommendation,
    ColorTrendAnalysis,
    ColorAnalysisResult,
    ColorExtractor,
    ColorTrendAnalyzer,
    ColorGradingRecommender,
    create_color_grading_engine,
    analyze_video_batch_colors
)


class TestColorGradingEngine:
    """Test cases for Color Grading Engine."""
    
    @pytest.fixture
    def engine(self):
        """Create a color grading engine for testing."""
        return ColorGradingEngine()
    
    @pytest.fixture
    def sample_frame(self):
        """Create a sample video frame."""
        # Create a frame with some color variation
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:160, :, 0] = 255  # Red section
        frame[160:320, :, 1] = 255  # Green section
        frame[320:480, :, 2] = 255  # Blue section
        return frame
    
    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert engine is not None
        assert engine.extractor is not None
        assert engine.trend_analyzer is not None
        assert engine.recommender is not None
    
    def test_factory_function(self):
        """Test factory function."""
        config = {'n_colors': 12}
        engine = create_color_grading_engine(config)
        assert engine is not None
        assert engine.config == config
    
    @pytest.mark.asyncio
    async def test_analyze_video_colors_mock(self, engine):
        """Test video color analysis with mocked video."""
        with patch('cv2.VideoCapture') as mock_cap:
            # Mock video capture
            mock_cap_instance = Mock()
            mock_cap.return_value = mock_cap_instance
            mock_cap_instance.get.side_effect = lambda prop: {
                cv2.CAP_PROP_FRAME_COUNT: 90,
                cv2.CAP_PROP_FPS: 30.0
            }.get(prop, 0)
            
            # Mock frame reading
            sample_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            mock_cap_instance.read.side_effect = [(True, sample_frame)] * 30 + [(False, None)]
            mock_cap_instance.set.return_value = True
            
            result = await engine.analyze_video_colors("/path/to/test_video.mp4")
            
            assert isinstance(result, ColorAnalysisResult)
            assert isinstance(result.palette, ColorPalette)
            assert isinstance(result.trend_analysis, ColorTrendAnalysis)
            assert result.aesthetic_score >= 0.0
            assert result.viral_potential >= 0.0
            assert len(result.grading_recommendations) >= 0
    
    def test_color_palette_creation(self):
        """Test color palette data structure."""
        palette = ColorPalette(
            dominant_colors=[(255, 0, 0), (0, 255, 0), (0, 0, 255)],
            color_percentages=[40.0, 35.0, 25.0],
            color_names=['red', 'green', 'blue'],
            mood=ColorMood.VIBRANT,
            temperature=0.6,
            saturation=0.8,
            brightness=0.7,
            contrast=0.6
        )
        
        assert len(palette.dominant_colors) == 3
        assert len(palette.color_percentages) == 3
        assert len(palette.color_names) == 3
        assert palette.mood == ColorMood.VIBRANT
        assert 0.0 <= palette.temperature <= 1.0
        assert 0.0 <= palette.saturation <= 1.0
        assert 0.0 <= palette.brightness <= 1.0
        assert 0.0 <= palette.contrast <= 1.0
    
    def test_color_grading_recommendation(self):
        """Test color grading recommendation data structure."""
        recommendation = ColorGradingRecommendation(
            target_mood=ColorMood.WARM,
            adjustments={'saturation': 0.1, 'brightness': 0.05},
            lut_suggestion='warm_sunset.cube',
            confidence=0.8,
            reasoning="Enhance warmth for better engagement"
        )
        
        assert recommendation.target_mood == ColorMood.WARM
        assert 'saturation' in recommendation.adjustments
        assert recommendation.confidence == 0.8
        assert len(recommendation.reasoning) > 0


class TestColorExtractor:
    """Test cases for Color Extractor."""
    
    @pytest.fixture
    def extractor(self):
        """Create color extractor."""
        return ColorExtractor(n_colors=5)
    
    @pytest.fixture
    def test_frame(self):
        """Create a test frame with known colors."""
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        frame[:50, :50] = [255, 0, 0]  # Red
        frame[:50, 50:] = [0, 255, 0]  # Green
        frame[50:, :50] = [0, 0, 255]  # Blue
        frame[50:, 50:] = [255, 255, 255]  # White
        return frame
    
    def test_extractor_initialization(self, extractor):
        """Test extractor initialization."""
        assert extractor.n_colors == 5
        assert len(extractor.color_names) > 0
        assert 'red' in extractor.color_names
        assert 'blue' in extractor.color_names
    
    def test_palette_extraction(self, extractor, test_frame):
        """Test color palette extraction from frame."""
        palette = extractor.extract_palette_from_frame(test_frame)
        
        assert isinstance(palette, ColorPalette)
        assert len(palette.dominant_colors) <= 5
        assert len(palette.color_percentages) == len(palette.dominant_colors)
        assert len(palette.color_names) == len(palette.dominant_colors)
        assert isinstance(palette.mood, ColorMood)
        assert 0.0 <= palette.temperature <= 1.0
        assert 0.0 <= palette.saturation <= 1.0
        assert 0.0 <= palette.brightness <= 1.0
        assert 0.0 <= palette.contrast <= 1.0
    
    def test_color_name_mapping(self, extractor):
        """Test color name mapping."""
        # Test known colors
        red_name = extractor._get_color_name((255, 0, 0))
        assert red_name == 'red'
        
        blue_name = extractor._get_color_name((0, 0, 255))
        assert blue_name == 'blue'
        
        # Test unknown color
        unknown_name = extractor._get_color_name((123, 87, 156))
        assert isinstance(unknown_name, str)
    
    def test_mood_determination(self, extractor):
        """Test color mood determination."""
        # Test vibrant colors
        vibrant_colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255)]
        percentages = [33.3, 33.3, 33.4]
        
        mood = extractor._determine_color_mood(vibrant_colors, percentages)
        # Should classify as vibrant or similar
        assert isinstance(mood, ColorMood)
        
        # Test muted colors
        muted_colors = [(128, 128, 128), (100, 100, 100), (150, 150, 150)]
        mood = extractor._determine_color_mood(muted_colors, percentages)
        assert isinstance(mood, ColorMood)
    
    def test_color_temperature_calculation(self, extractor):
        """Test color temperature calculation."""
        # Warm colors (more red)
        warm_colors = [(255, 100, 50), (200, 150, 100)]
        percentages = [50.0, 50.0]
        
        temp = extractor._calculate_color_temperature(warm_colors, percentages)
        assert 0.0 <= temp <= 1.0
        
        # Cool colors (more blue)
        cool_colors = [(50, 100, 255), (100, 150, 200)]
        temp = extractor._calculate_color_temperature(cool_colors, percentages)
        assert 0.0 <= temp <= 1.0
    
    def test_contrast_calculation(self, extractor):
        """Test contrast calculation."""
        # High contrast image
        high_contrast = np.zeros((100, 100, 3), dtype=np.uint8)
        high_contrast[:50, :] = 255
        
        contrast = extractor._calculate_contrast(high_contrast)
        assert contrast > 0.0
        
        # Low contrast image
        low_contrast = np.full((100, 100, 3), 128, dtype=np.uint8)
        contrast = extractor._calculate_contrast(low_contrast)
        assert contrast >= 0.0


class TestColorTrendAnalyzer:
    """Test cases for Color Trend Analyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create color trend analyzer."""
        return ColorTrendAnalyzer()
    
    @pytest.fixture
    def sample_palette(self):
        """Create sample color palette."""
        return ColorPalette(
            dominant_colors=[(255, 165, 0), (255, 69, 0)],  # Orange colors
            color_percentages=[60.0, 40.0],
            color_names=['orange', 'red_orange'],
            mood=ColorMood.WARM,
            temperature=0.8,
            saturation=0.7,
            brightness=0.6,
            contrast=0.5
        )
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert len(analyzer.viral_color_trends) > 0
        assert len(analyzer.platform_preferences) > 0
        assert ColorTrend.SUNSET in analyzer.viral_color_trends
        assert PlatformColorProfile.TIKTOK in analyzer.platform_preferences
    
    def test_trend_analysis(self, analyzer, sample_palette):
        """Test trend analysis."""
        analysis = analyzer.analyze_trends(sample_palette)
        
        assert isinstance(analysis, ColorTrendAnalysis)
        assert isinstance(analysis.current_trend, ColorTrend)
        assert 0.0 <= analysis.trend_score <= 1.0
        assert 0.0 <= analysis.viral_color_score <= 1.0
        assert 0.0 <= analysis.seasonal_relevance <= 1.0
        assert len(analysis.platform_optimization) > 0
    
    def test_trend_matching(self, analyzer, sample_palette):
        """Test trend matching."""
        best_trend = analyzer._match_to_trend(sample_palette)
        assert isinstance(best_trend, ColorTrend)
        
        # Orange colors should match sunset trend well
        if best_trend == ColorTrend.SUNSET:
            score = analyzer._calculate_trend_score(sample_palette, ColorTrend.SUNSET)
            assert score > 0.0
    
    def test_viral_score_calculation(self, analyzer, sample_palette):
        """Test viral color score calculation."""
        score = analyzer._calculate_viral_color_score(sample_palette)
        assert 0.0 <= score <= 1.0
    
    def test_platform_score_calculation(self, analyzer, sample_palette):
        """Test platform-specific score calculation."""
        for platform in PlatformColorProfile:
            score = analyzer._calculate_platform_score(sample_palette, platform)
            assert 0.0 <= score <= 1.0


class TestColorGradingRecommender:
    """Test cases for Color Grading Recommender."""
    
    @pytest.fixture
    def recommender(self):
        """Create color grading recommender."""
        return ColorGradingRecommender()
    
    @pytest.fixture
    def test_palette(self):
        """Create test palette."""
        return ColorPalette(
            dominant_colors=[(180, 180, 180)],  # Gray
            color_percentages=[100.0],
            color_names=['gray'],
            mood=ColorMood.MUTED,
            temperature=0.5,
            saturation=0.3,  # Low saturation
            brightness=0.4,  # Low brightness
            contrast=0.3     # Low contrast
        )
    
    def test_recommender_initialization(self, recommender):
        """Test recommender initialization."""
        assert len(recommender.lut_library) > 0
    
    def test_recommendation_generation(self, recommender, test_palette):
        """Test recommendation generation."""
        recommendations = recommender.generate_recommendations(test_palette)
        
        assert isinstance(recommendations, list)
        for rec in recommendations:
            assert isinstance(rec, ColorGradingRecommendation)
            assert len(rec.reasoning) > 0
            assert isinstance(rec.adjustments, dict)
    
    def test_viral_enhancement_recommendation(self, recommender, test_palette):
        """Test viral enhancement recommendation."""
        rec = recommender._create_viral_enhancement_recommendation(test_palette)
        
        # Should suggest improvements for low saturation/brightness/contrast
        if rec:
            assert isinstance(rec, ColorGradingRecommendation)
            assert len(rec.adjustments) > 0
            # Should suggest increasing saturation/brightness/contrast
            if 'saturation' in rec.adjustments:
                assert rec.adjustments['saturation'] > 0
    
    def test_platform_optimization_recommendation(self, recommender, test_palette):
        """Test platform optimization recommendation."""
        rec = recommender._create_platform_optimization_recommendation(
            test_palette, PlatformColorProfile.TIKTOK
        )
        
        if rec:
            assert isinstance(rec, ColorGradingRecommendation)
            assert len(rec.adjustments) > 0
    
    def test_lut_suggestion(self, recommender, test_palette):
        """Test LUT suggestion."""
        # Test different moods
        test_palette.mood = ColorMood.WARM
        lut = recommender._suggest_lut(test_palette)
        if lut:
            assert isinstance(lut, str)
            assert lut.endswith('.cube')
        
        test_palette.mood = ColorMood.VINTAGE
        lut = recommender._suggest_lut(test_palette)
        if lut:
            assert isinstance(lut, str)


class TestColorAnalysisIntegration:
    """Integration tests for color analysis."""
    
    @pytest.fixture
    def engine(self):
        """Create engine for integration tests."""
        return ColorGradingEngine()
    
    def test_palette_aggregation(self, engine):
        """Test palette aggregation from multiple samples."""
        # Create multiple palettes
        palettes = []
        for i in range(3):
            palette = ColorPalette(
                dominant_colors=[(255-i*50, i*50, 100)],
                color_percentages=[100.0],
                color_names=['test_color'],
                mood=ColorMood.VIBRANT,
                temperature=0.5 + i*0.1,
                saturation=0.6 + i*0.1,
                brightness=0.7 + i*0.1,
                contrast=0.5 + i*0.1
            )
            palettes.append(palette)
        
        aggregated = engine._aggregate_palettes(palettes)
        
        assert isinstance(aggregated, ColorPalette)
        assert len(aggregated.dominant_colors) > 0
        assert len(aggregated.color_percentages) == len(aggregated.dominant_colors)
    
    def test_aesthetic_score_calculation(self, engine):
        """Test aesthetic score calculation."""
        palette = ColorPalette(
            dominant_colors=[(255, 0, 0), (0, 255, 0)],  # Complementary colors
            color_percentages=[50.0, 50.0],
            color_names=['red', 'green'],
            mood=ColorMood.VIBRANT,
            temperature=0.5,
            saturation=0.6,
            brightness=0.6,
            contrast=0.5
        )
        
        score = engine._calculate_aesthetic_score(palette)
        assert 0.0 <= score <= 1.0
    
    def test_color_harmony_calculation(self, engine):
        """Test color harmony calculation."""
        # Complementary colors (should have good harmony)
        colors = [(255, 0, 0), (0, 255, 0)]  # Red and green
        harmony = engine._calculate_color_harmony(colors)
        assert 0.0 <= harmony <= 1.0
        
        # Similar colors (should have lower harmony)
        colors = [(255, 0, 0), (200, 0, 0)]  # Similar reds
        harmony = engine._calculate_color_harmony(colors)
        assert 0.0 <= harmony <= 1.0
    
    def test_color_diversity_calculation(self, engine):
        """Test color diversity calculation."""
        # Diverse colors
        diverse_colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255)]
        diversity = engine._calculate_color_diversity(diverse_colors)
        assert diversity > 0.0
        
        # Similar colors
        similar_colors = [(100, 100, 100), (110, 110, 110)]
        diversity = engine._calculate_color_diversity(similar_colors)
        assert diversity >= 0.0
    
    @pytest.mark.asyncio
    async def test_batch_processing(self):
        """Test batch color analysis."""
        video_paths = ["/path/to/video1.mp4", "/path/to/video2.mp4"]
        
        with patch('backend.agents.ai_ml.color_grading.color_grading_engine.ColorGradingEngine.analyze_video_colors') as mock_analyze:
            # Mock successful analysis
            mock_result = ColorAnalysisResult(
                palette=ColorPalette(
                    dominant_colors=[(255, 0, 0)],
                    color_percentages=[100.0],
                    color_names=['red'],
                    mood=ColorMood.WARM,
                    temperature=0.8,
                    saturation=0.7,
                    brightness=0.6,
                    contrast=0.5
                ),
                trend_analysis=ColorTrendAnalysis(
                    current_trend=ColorTrend.SUNSET,
                    trend_score=0.8,
                    viral_color_score=0.7,
                    platform_optimization={},
                    seasonal_relevance=0.6
                ),
                grading_recommendations=[],
                aesthetic_score=0.8,
                viral_potential=0.7,
                platform_scores={}
            )
            mock_analyze.return_value = mock_result
            
            results = await analyze_video_batch_colors(video_paths)
            
            assert len(results) == 2
            assert all(isinstance(result, ColorAnalysisResult) for result in results)
    
    def test_color_corrections_extraction(self, engine):
        """Test color corrections extraction."""
        # Create analysis result with recommendations
        result = ColorAnalysisResult(
            palette=ColorPalette(
                dominant_colors=[(128, 128, 128)],
                color_percentages=[100.0],
                color_names=['gray'],
                mood=ColorMood.MUTED,
                temperature=0.5,
                saturation=0.3,
                brightness=0.4,
                contrast=0.3
            ),
            trend_analysis=ColorTrendAnalysis(
                current_trend=ColorTrend.MONOCHROME,
                trend_score=0.5,
                viral_color_score=0.4,
                platform_optimization={},
                seasonal_relevance=0.5
            ),
            grading_recommendations=[
                ColorGradingRecommendation(
                    target_mood=ColorMood.VIBRANT,
                    adjustments={'saturation': 0.2, 'brightness': 0.1},
                    confidence=0.8,
                    reasoning="Enhance for better engagement"
                )
            ],
            aesthetic_score=0.5,
            viral_potential=0.4,
            platform_scores={}
        )
        
        corrections = engine.get_color_corrections(result, ColorMood.VIBRANT)
        assert isinstance(corrections, dict)


if __name__ == "__main__":
    pytest.main([__file__])