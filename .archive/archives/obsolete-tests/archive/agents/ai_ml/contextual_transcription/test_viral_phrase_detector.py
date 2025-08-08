"""
Tests for Viral Phrase Detector
"""

import pytest
import torch
from backend.agents.ai_ml.contextual_transcription.viral_phrase_detector import (
    ViralPhraseDetector, ViralPhraseModel
)


class TestViralPhraseDetector:
    """Test suite for ViralPhraseDetector"""
    
    @pytest.fixture
    def detector(self):
        """Create a ViralPhraseDetector instance"""
        return ViralPhraseDetector()
        
    @pytest.fixture
    def sample_transcript(self):
        """Sample transcript with viral phrases"""
        return """
        You won't believe what happened next! This is absolutely insane.
        Here's why everyone is talking about this life-changing discovery.
        The secret that nobody tells you about success. Mind-blown!
        Try this one simple trick that will change everything.
        """
        
    def test_initialization(self, detector):
        """Test proper initialization"""
        assert detector is not None
        assert isinstance(detector.model, ViralPhraseModel)
        assert len(detector.viral_patterns) > 0
        assert 'hooks' in detector.viral_patterns
        
    def test_detect_viral_phrases(self, detector, sample_transcript):
        """Test viral phrase detection"""
        result = detector.detect_viral_phrases(sample_transcript, platform='general')
        
        assert 'viral_phrases' in result
        assert 'pattern_matches' in result
        assert 'virality_score' in result
        assert 'recommendations' in result
        
        # Should detect some viral phrases
        assert len(result['viral_phrases']) > 0
        assert result['virality_score'] > 0
        
    def test_platform_specific_detection(self, detector, sample_transcript):
        """Test platform-specific viral phrase detection"""
        platforms = ['tiktok', 'youtube', 'instagram', 'twitter']
        
        for platform in platforms:
            result = detector.detect_viral_phrases(sample_transcript, platform)
            assert result['platform_optimization'] == platform
            
    def test_pattern_matching(self, detector):
        """Test specific pattern matching"""
        test_phrases = {
            "You won't believe this": 'hooks',
            "This is life-changing": 'hooks',
            "Made me cry tears of joy": 'emotional',
            "Try this now": 'action',
            "What happens next will shock you": 'curiosity',
            "Everyone is talking about": 'social_proof',
            "Last chance to see this": 'urgency'
        }
        
        for phrase, expected_category in test_phrases.items():
            result = detector.detect_viral_phrases(phrase)
            matches = result['pattern_matches']
            
            # Check if the expected category has matches
            assert expected_category in matches
            assert len(matches[expected_category]) > 0
            
    def test_empty_transcript(self, detector):
        """Test handling of empty transcript"""
        result = detector.detect_viral_phrases("")
        
        assert result['virality_score'] == 0
        assert len(result['viral_phrases']) == 0
        
    def test_phrase_scoring(self, detector):
        """Test phrase scoring mechanism"""
        high_viral = "You won't believe this mind-blowing secret that everyone is talking about!"
        low_viral = "This is a normal sentence about regular things."
        
        high_result = detector.detect_viral_phrases(high_viral)
        low_result = detector.detect_viral_phrases(low_viral)
        
        assert high_result['virality_score'] > low_result['virality_score']
        
    def test_recommendations_generation(self, detector):
        """Test recommendation generation"""
        # Test with low viral content
        boring_text = "The weather today is nice. I went to the store."
        result = detector.detect_viral_phrases(boring_text)
        
        assert len(result['recommendations']) > 0
        # Should recommend adding viral phrases
        assert any('add' in rec.lower() or 'consider' in rec.lower() 
                  for rec in result['recommendations'])
                  
    def test_model_forward_pass(self):
        """Test the neural network model"""
        model = ViralPhraseModel()
        
        # Create dummy input
        batch_size = 2
        seq_length = 10
        x = torch.randint(0, 1000, (batch_size, seq_length))
        
        # Forward pass
        output = model(x)
        
        # Check output shape
        assert output.shape == (batch_size, 1)
        assert torch.all(output >= 0) and torch.all(output <= 1)  # Sigmoid output
        
    def test_train_on_feedback(self, detector):
        """Test training with feedback"""
        phrases = [
            {'text': 'Amazing discovery', 'score': 0.8},
            {'text': 'Boring content', 'score': 0.2}
        ]
        
        performance_data = {
            'Amazing discovery': 0.9,
            'Boring content': 0.1
        }
        
        # Should not raise exception
        detector.train_on_feedback(phrases, performance_data)
        
        # Verify scores were updated
        assert 'Amazing discovery' in detector.phrase_scores
        assert detector.phrase_scores['Amazing discovery'] == 0.9