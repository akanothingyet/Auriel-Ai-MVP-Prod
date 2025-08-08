"""
Tests for Enhanced Success Prediction System
"""

import pytest
import numpy as np
import torch
from unittest.mock import Mock, AsyncMock, patch

from backend.video_processing.input.success_predictor import (
    EnhancedSuccessPredictor,
    SuccessPrediction,
    PredictionFactors,
    VideoSuccessModel
)


class TestEnhancedSuccessPredictor:
    """Test suite for enhanced success predictor"""
    
    @pytest.fixture
    def predictor(self):
        """Create predictor instance"""
        return EnhancedSuccessPredictor()
        
    @pytest.fixture
    def sample_factors(self):
        """Create sample prediction factors"""
        return PredictionFactors(
            technical_quality=0.8,
            content_relevance=0.85,
            timing_optimization=0.7,
            pattern_strength=0.75,
            historical_correlation=0.6,
            trend_alignment=0.8
        )
        
    @pytest.fixture
    def sample_metadata(self):
        """Create sample video metadata"""
        return {
            'duration': 300,
            'resolution': [1920, 1080],
            'fps': 30,
            'bitrate': 5000000,
            'has_audio': True,
            'audio_bitrate': 192000
        }
        
    @pytest.mark.asyncio
    async def test_predict_success(self, predictor, sample_metadata):
        """Test complete success prediction"""
        feature_vector = np.random.rand(512)
        content_analysis = {
            'content_type': 'tutorial',
            'detected_patterns': ['strong_hook', 'clear_explanation']
        }
        historical_matches = []
        
        # Mock pattern database
        predictor.pattern_db.get_pattern_performance = AsyncMock(
            return_value={'success_rate': 0.8}
        )
        
        # Test prediction
        prediction = await predictor.predict_success(
            feature_vector,
            content_analysis,
            sample_metadata,
            historical_matches
        )
        
        assert isinstance(prediction, SuccessPrediction)
        assert 0 <= prediction.overall_score <= 1
        assert 0 <= prediction.confidence <= 1
        assert isinstance(prediction.factors, PredictionFactors)
        assert len(prediction.contributing_patterns) >= 0
        
    def test_technical_quality_assessment(self, predictor, sample_metadata):
        """Test technical quality scoring"""
        # Test HD video
        quality = predictor._assess_technical_quality(sample_metadata)
        assert quality > 0.5  # Should be above average
        
        # Test 4K video
        metadata_4k = sample_metadata.copy()
        metadata_4k['resolution'] = [3840, 2160]
        quality_4k = predictor._assess_technical_quality(metadata_4k)
        assert quality_4k > quality  # 4K should score higher
        
        # Test low quality
        metadata_low = sample_metadata.copy()
        metadata_low['resolution'] = [640, 480]
        metadata_low['fps'] = 15
        metadata_low['bitrate'] = 500000
        quality_low = predictor._assess_technical_quality(metadata_low)
        assert quality_low < 0.5  # Should be below average
        
    @pytest.mark.asyncio
    async def test_content_relevance_assessment(self, predictor):
        """Test content relevance scoring"""
        # Test different content types
        relevance_tutorial = await predictor._assess_content_relevance('tutorial')
        relevance_gaming = await predictor._assess_content_relevance('gaming')
        relevance_unknown = await predictor._assess_content_relevance('unknown')
        
        assert relevance_tutorial > 0.8  # Tutorials are highly relevant
        assert relevance_gaming > 0.7   # Gaming is also strong
        assert relevance_unknown == 0.5  # Unknown gets baseline
        
    def test_timing_optimization_assessment(self, predictor):
        """Test timing/duration optimization scoring"""
        # Test optimal duration
        metadata_optimal = {'duration': 480}  # 8 minutes for tutorial
        content_analysis = {'content_type': 'tutorial'}
        timing_score = predictor._assess_timing(metadata_optimal, content_analysis)
        assert timing_score > 0.8  # Should be near perfect
        
        # Test too short
        metadata_short = {'duration': 60}  # 1 minute
        timing_short = predictor._assess_timing(metadata_short, content_analysis)
        assert timing_short < timing_score
        
        # Test too long
        metadata_long = {'duration': 3600}  # 1 hour
        timing_long = predictor._assess_timing(metadata_long, content_analysis)
        assert timing_long < 0.5  # Should be penalized
        
    @pytest.mark.asyncio
    async def test_pattern_strength_assessment(self, predictor):
        """Test pattern strength calculation"""
        # Mock pattern performance
        predictor.pattern_db.get_pattern_performance = AsyncMock(
            side_effect=[
                {'success_rate': 0.9},
                {'success_rate': 0.8},
                {'success_rate': 0.7}
            ]
        )
        
        # Test with strong patterns
        patterns = ['viral_hook', 'perfect_pacing', 'strong_cta']
        strength = await predictor._assess_pattern_strength(patterns)
        assert strength > 0.7  # Should be strong
        
        # Test with many patterns (bonus)
        patterns_many = patterns + ['pattern4', 'pattern5', 'pattern6']
        predictor.pattern_db.get_pattern_performance = AsyncMock(
            return_value={'success_rate': 0.75}
        )
        strength_many = await predictor._assess_pattern_strength(patterns_many)
        assert strength_many > 0.8  # Should get bonus
        
    def test_historical_correlation_assessment(self, predictor):
        """Test historical correlation scoring"""
        # Create matches with varying success
        matches = [
            Mock(
                similarity_score=0.9,
                video=Mock(performance_metrics={'success_score': 0.8})
            ),
            Mock(
                similarity_score=0.8,
                video=Mock(performance_metrics={'success_score': 0.7})
            ),
            Mock(
                similarity_score=0.7,
                video=Mock(performance_metrics={'success_score': 0.6})
            )
        ]
        
        correlation = predictor._assess_historical_correlation(matches)
        assert 0.6 < correlation < 0.8  # Should be weighted average
        
        # Test with no matches
        correlation_none = predictor._assess_historical_correlation([])
        assert correlation_none == 0.5  # Neutral
        
    def test_factor_score_calculation(self, predictor, sample_factors):
        """Test weighted factor score calculation"""
        score = predictor._calculate_factor_score(sample_factors)
        
        # Should be weighted combination
        assert 0 < score < 1
        
        # Test with perfect factors
        perfect_factors = PredictionFactors(
            technical_quality=1.0,
            content_relevance=1.0,
            timing_optimization=1.0,
            pattern_strength=1.0,
            historical_correlation=1.0,
            trend_alignment=1.0
        )
        perfect_score = predictor._calculate_factor_score(perfect_factors)
        assert perfect_score == 1.0
        
    def test_confidence_calculation(self, predictor, sample_factors):
        """Test prediction confidence calculation"""
        feature_vector = np.random.rand(512)
        
        # Test with good data
        matches_many = [Mock() for _ in range(15)]
        confidence_high = predictor._calculate_confidence(
            feature_vector,
            matches_many,
            sample_factors
        )
        assert confidence_high > 0.7  # Should be confident
        
        # Test with limited data
        matches_few = [Mock() for _ in range(2)]
        confidence_low = predictor._calculate_confidence(
            feature_vector,
            matches_few,
            sample_factors
        )
        assert confidence_low < confidence_high
        
    def test_risk_identification(self, predictor, sample_factors):
        """Test risk factor identification"""
        # Low quality factors
        low_factors = PredictionFactors(
            technical_quality=0.3,
            content_relevance=0.5,
            timing_optimization=0.3,
            pattern_strength=0.3,
            historical_correlation=0.2,
            trend_alignment=0.5
        )
        
        metadata = {'duration': 3600, 'resolution': [640, 480]}
        matches = []
        
        risks = predictor._identify_risks(low_factors, metadata, matches)
        
        assert len(risks) >= 3
        assert any('technical quality' in r for r in risks)
        assert any('duration' in r for r in risks)
        assert any('pattern' in r for r in risks)
        
    def test_opportunity_identification(self, predictor):
        """Test opportunity factor identification"""
        # High relevance factors
        factors = PredictionFactors(
            technical_quality=0.5,
            content_relevance=0.9,
            timing_optimization=0.7,
            pattern_strength=0.8,
            historical_correlation=0.6,
            trend_alignment=0.85
        )
        
        content_analysis = {
            'content_type': 'tutorial',
            'secondary_categories': ['educational', 'tech']
        }
        
        matches = [
            Mock(video=Mock(performance_metrics={'success_score': 0.9}))
            for _ in range(3)
        ]
        
        opportunities = predictor._identify_opportunities(
            factors,
            content_analysis,
            matches
        )
        
        assert len(opportunities) >= 3
        assert any('High demand' in o for o in opportunities)
        assert any('trend' in o for o in opportunities)
        assert any('Cross-category' in o for o in opportunities)
        
    @pytest.mark.asyncio
    async def test_comparative_metrics(self, predictor):
        """Test baseline and percentile calculation"""
        score = 0.75
        matches = [
            Mock(video=Mock(performance_metrics={'success_score': s}))
            for s in [0.6, 0.7, 0.8, 0.85, 0.9]
        ]
        
        baseline, percentile = await predictor._calculate_comparative_metrics(
            score,
            matches
        )
        
        assert baseline == 0.77  # Average of matches
        assert 40 <= percentile <= 60  # Should be around middle
        
    def test_metadata_feature_extraction(self, predictor, sample_metadata):
        """Test metadata feature extraction"""
        features = predictor._extract_metadata_features(sample_metadata)
        
        assert len(features) == 16  # Fixed size
        assert features[0] == np.log1p(300)  # Duration feature
        assert features[1] == 1080 / 2160.0  # Resolution feature
        assert features[2] == 30 / 60.0  # FPS feature
        assert features[4] == 1.0  # Has audio
        
    def test_video_success_model(self):
        """Test neural network model"""
        model = VideoSuccessModel(input_dim=512)
        
        # Test forward pass
        features = torch.randn(1, 512)
        patterns = torch.randn(1, 64)
        metadata = torch.randn(1, 16)
        
        with torch.no_grad():
            output = model(features, patterns, metadata)
            
        assert output.shape == (1, 1)
        assert 0 <= output.item() <= 1  # Sigmoid output
        
    def test_model_save_load(self, predictor, tmp_path):
        """Test model saving and loading"""
        # Save model
        model_path = tmp_path / "test_model.pth"
        predictor.save_model(str(model_path))
        assert model_path.exists()
        
        # Load model
        new_predictor = EnhancedSuccessPredictor()
        new_predictor.load_model(str(model_path))
        
        # Verify loaded correctly
        assert isinstance(new_predictor.model, VideoSuccessModel)