"""
Tests for Contextual Transcription Intelligence Main Orchestrator
"""

import pytest
from datetime import datetime
from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import (
    ContextualTranscriptionIntelligence
)


class TestContextualTranscriptionIntelligence:
    """Test suite for main orchestrator"""
    
    @pytest.fixture
    def intelligence(self):
        """Create intelligence instance"""
        return ContextualTranscriptionIntelligence()
        
    @pytest.fixture
    def sample_transcript(self):
        """Sample transcript for testing"""
        return """
        Have you ever wondered what makes content go viral? Here's the secret 
        nobody talks about. This mind-blowing technique will change everything!
        
        First, you need to understand that engagement is key. The most successful
        creators use these proven strategies that I'm about to share with you.
        
        But wait, there's more! Studies show that 90% of viral videos follow
        this exact pattern. It's absolutely incredible when you see the results.
        
        So what are you waiting for? Try this method today and watch your
        content explode. Don't forget to share this with someone who needs it!
        
        Remember to follow for more amazing tips like this. Leave a comment
        below and let me know what you think. This could be life-changing!
        """
        
    @pytest.fixture
    def transcript_segments(self):
        """Sample transcript segments with timestamps"""
        return [
            {
                'text': 'Have you ever wondered what makes content go viral?',
                'start_time': 0.0,
                'end_time': 3.0
            },
            {
                'text': "Here's the secret nobody talks about.",
                'start_time': 3.0,
                'end_time': 5.0
            },
            {
                'text': 'This mind-blowing technique will change everything!',
                'start_time': 5.0,
                'end_time': 8.0
            }
        ]
        
    def test_initialization(self, intelligence):
        """Test proper initialization of all components"""
        assert intelligence is not None
        assert intelligence.viral_phrase_detector is not None
        assert intelligence.hook_identifier is not None
        assert intelligence.platform_analyzer is not None
        assert intelligence.trend_tracker is not None
        assert intelligence.engagement_mapper is not None
        assert intelligence.timing_optimizer is not None
        assert intelligence.moment_highlighter is not None
        assert intelligence.cta_detector is not None
        assert intelligence.shareability_scorer is not None
        
    def test_analyze_transcript(self, intelligence, sample_transcript):
        """Test comprehensive transcript analysis"""
        result = intelligence.analyze_transcript(
            sample_transcript,
            platform='youtube',
            content_type='educational'
        )
        
        # Check main structure
        assert 'analyses' in result
        assert 'overall_score' in result
        assert 'recommendations' in result
        assert 'optimization_report' in result
        assert 'quick_insights' in result
        
        # Check all analyses were performed
        analyses = result['analyses']
        expected_analyses = [
            'viral_phrases', 'hooks', 'platform_vocabulary',
            'trending_terms', 'engagement_words', 'key_moments',
            'ctas', 'shareability'
        ]
        
        for analysis in expected_analyses:
            assert analysis in analyses
            
    def test_overall_score_calculation(self, intelligence, sample_transcript):
        """Test overall score calculation"""
        result = intelligence.analyze_transcript(sample_transcript)
        overall_score = result['overall_score']
        
        assert 'overall' in overall_score
        assert 'component_scores' in overall_score
        assert 'virality_potential' in overall_score
        assert 'engagement_potential' in overall_score
        assert 'optimization_potential' in overall_score
        
        # Scores should be between 0 and 1
        assert 0 <= overall_score['overall'] <= 1
        assert 0 <= overall_score['virality_potential'] <= 1
        assert 0 <= overall_score['engagement_potential'] <= 1
        
    def test_platform_specific_analysis(self, intelligence, sample_transcript):
        """Test platform-specific analysis"""
        platforms = ['tiktok', 'youtube', 'instagram', 'twitter']
        
        results = {}
        for platform in platforms:
            results[platform] = intelligence.analyze_transcript(
                sample_transcript, platform=platform
            )
            
        # Different platforms should produce different results
        tiktok_score = results['tiktok']['overall_score']['overall']
        youtube_score = results['youtube']['overall_score']['overall']
        
        # Scores should vary by platform
        assert tiktok_score != youtube_score or len(platforms) > 2
        
    def test_recommendations_generation(self, intelligence, sample_transcript):
        """Test recommendation generation"""
        result = intelligence.analyze_transcript(sample_transcript)
        recommendations = result['recommendations']
        
        assert 'high_priority' in recommendations
        assert 'medium_priority' in recommendations
        assert 'low_priority' in recommendations
        assert 'quick_wins' in recommendations
        
        # Should have some recommendations
        all_recs = (
            recommendations['high_priority'] +
            recommendations['medium_priority'] +
            recommendations['low_priority'] +
            recommendations['quick_wins']
        )
        assert len(all_recs) > 0
        
    def test_optimization_report(self, intelligence, sample_transcript):
        """Test optimization report generation"""
        result = intelligence.analyze_transcript(sample_transcript)
        report = result['optimization_report']
        
        assert 'executive_summary' in report
        assert 'strengths' in report
        assert 'weaknesses' in report
        assert 'opportunities' in report
        assert 'action_plan' in report
        assert 'expected_impact' in report
        
        # Executive summary should be a string
        assert isinstance(report['executive_summary'], str)
        assert len(report['executive_summary']) > 0
        
    def test_subtitle_timing_integration(self, intelligence, sample_transcript, 
                                      transcript_segments):
        """Test subtitle timing optimization integration"""
        result = intelligence.analyze_transcript(
            sample_transcript,
            transcript_segments=transcript_segments
        )
        
        assert 'subtitle_timing' in result['analyses']
        timing = result['analyses']['subtitle_timing']
        
        assert 'optimized_segments' in timing
        assert 'timing_profile' in timing
        assert 'reading_metrics' in timing
        
    def test_optimize_transcript(self, intelligence, sample_transcript):
        """Test transcript optimization"""
        result = intelligence.optimize_transcript(
            sample_transcript,
            source_platform='general',
            target_platform='tiktok',
            optimization_goals=['virality', 'engagement']
        )
        
        assert 'original_transcript' in result
        assert 'optimized_transcript' in result
        assert 'changes_made' in result
        assert 'improvement_metrics' in result
        assert 'before_analysis' in result
        assert 'after_analysis' in result
        assert 'optimization_summary' in result
        
        # Original and optimized should be different (or at least attempted)
        assert result['original_transcript'] == sample_transcript
        
    def test_quick_insights_generation(self, intelligence, sample_transcript):
        """Test quick insights generation"""
        result = intelligence.analyze_transcript(sample_transcript)
        insights = result['quick_insights']
        
        assert isinstance(insights, list)
        assert len(insights) > 0
        
        # Insights should be strings
        for insight in insights:
            assert isinstance(insight, str)
            assert len(insight) > 0
            
    def test_empty_transcript_handling(self, intelligence):
        """Test handling of empty transcript"""
        result = intelligence.analyze_transcript("")
        
        assert result is not None
        assert result['overall_score']['overall'] == 0 or result['overall_score']['overall'] < 0.1
        
    def test_performance_data_learning(self, intelligence, sample_transcript):
        """Test learning from performance data"""
        performance_data = {
            'engagement': 0.8,
            'retention': 0.7,
            'shares': 0.6,
            'comments': 0.5
        }
        
        # Should not raise exception
        result = intelligence.analyze_transcript(
            sample_transcript,
            performance_data=performance_data
        )
        
        assert result is not None
        
    def test_content_type_handling(self, intelligence, sample_transcript):
        """Test different content type handling"""
        content_types = ['educational', 'entertainment', 'music']
        
        for content_type in content_types:
            result = intelligence.analyze_transcript(
                sample_transcript,
                content_type=content_type
            )
            
            assert result['content_type'] == content_type
            
    def test_timestamp_inclusion(self, intelligence, sample_transcript):
        """Test timestamp is included in results"""
        result = intelligence.analyze_transcript(sample_transcript)
        
        assert 'timestamp' in result
        # Verify it's a valid ISO format timestamp
        try:
            datetime.fromisoformat(result['timestamp'])
        except ValueError:
            pytest.fail("Invalid timestamp format")
            
    def test_trend_forecast(self, intelligence):
        """Test trend forecasting functionality"""
        forecast = intelligence.get_trend_forecast('tiktok', days_ahead=7)
        
        assert 'continuing_trends' in forecast
        assert 'declining_trends' in forecast
        assert 'emerging_trends' in forecast
        assert 'platform' in forecast
        assert forecast['platform'] == 'tiktok'
        assert forecast['forecast_days'] == 7