"""
Unit tests for Social Listening AI Engine
=========================================
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from typing import List, Dict, Any

from backend.agents.ai_ml.social_listening.social_listening_engine import (
    SocialListeningEngine,
    Platform,
    TrendStrength,
    ContentCategory,
    HashtagTrend,
    TopicTrend,
    ContentOptimization,
    SocialListeningResult,
    HashtagAnalyzer,
    TopicAnalyzer,
    ContentOptimizer,
    create_social_listening_engine,
    analyze_social_trends_batch
)


class TestSocialListeningEngine:
    """Test cases for Social Listening Engine."""
    
    @pytest.fixture
    def engine(self):
        """Create a social listening engine for testing."""
        return SocialListeningEngine()
    
    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert engine is not None
        assert engine.hashtag_analyzer is not None
        assert engine.topic_analyzer is not None
        assert engine.content_optimizer is not None
        assert engine.api_calls == 0
    
    def test_factory_function(self):
        """Test factory function."""
        config = {'max_api_calls': 1000}
        engine = create_social_listening_engine(config)
        assert engine is not None
        assert engine.config == config
    
    @pytest.mark.asyncio
    async def test_analyze_social_trends(self, engine):
        """Test social trends analysis."""
        target_platforms = [Platform.TIKTOK, Platform.INSTAGRAM]
        category = ContentCategory.DANCE
        
        result = await engine.analyze_social_trends(target_platforms, category)
        
        assert isinstance(result, SocialListeningResult)
        assert len(result.hashtag_trends) > 0
        assert len(result.topic_trends) > 0
        assert isinstance(result.optimization, ContentOptimization)
        assert isinstance(result.competitor_analysis, dict)
        assert isinstance(result.viral_patterns, dict)
        assert len(result.platform_insights) > 0
    
    @pytest.mark.asyncio
    async def test_optimize_content_for_virality(self, engine):
        """Test content optimization for virality."""
        content_text = "Check out this amazing dance tutorial! Learn the latest moves."
        target_platforms = [Platform.TIKTOK, Platform.INSTAGRAM]
        category = ContentCategory.DANCE
        
        optimization = await engine.optimize_content_for_virality(
            content_text, target_platforms, category
        )
        
        assert isinstance(optimization, ContentOptimization)
        assert len(optimization.recommended_hashtags) > 0
        assert len(optimization.trending_keywords) > 0
        assert len(optimization.optimal_posting_times) > 0
        assert len(optimization.target_platforms) > 0
        assert len(optimization.content_suggestions) > 0
        assert optimization.viral_score_improvement >= 0.0
    
    def test_hashtag_trend_creation(self):
        """Test hashtag trend data structure."""
        trend = HashtagTrend(
            hashtag="#viral",
            platforms=[Platform.TIKTOK, Platform.INSTAGRAM],
            usage_count=1500000,
            growth_rate=25.5,
            sentiment_score=0.8,
            related_hashtags=["#trending", "#fyp"],
            strength=TrendStrength.VIRAL,
            category=ContentCategory.COMEDY
        )
        
        assert trend.hashtag == "#viral"
        assert len(trend.platforms) == 2
        assert trend.usage_count == 1500000
        assert trend.growth_rate == 25.5
        assert 0.0 <= trend.sentiment_score <= 1.0
        assert len(trend.related_hashtags) == 2
        assert trend.strength == TrendStrength.VIRAL
        assert trend.category == ContentCategory.COMEDY
    
    def test_topic_trend_creation(self):
        """Test topic trend data structure."""
        trend = TopicTrend(
            topic="AI and Technology",
            keywords=["artificial intelligence", "AI", "technology"],
            platforms=[Platform.YOUTUBE, Platform.LINKEDIN],
            engagement_score=0.85,
            viral_potential=0.9,
            related_topics=["Machine Learning", "Future Tech"],
            sentiment={"positive": 0.6, "negative": 0.2, "neutral": 0.2},
            peak_times=["10:00", "14:00", "19:00"]
        )
        
        assert trend.topic == "AI and Technology"
        assert len(trend.keywords) == 3
        assert len(trend.platforms) == 2
        assert 0.0 <= trend.engagement_score <= 1.0
        assert 0.0 <= trend.viral_potential <= 1.0
        assert len(trend.related_topics) == 2
        assert sum(trend.sentiment.values()) == 1.0
        assert len(trend.peak_times) == 3
    
    def test_content_optimization_creation(self):
        """Test content optimization data structure."""
        optimization = ContentOptimization(
            recommended_hashtags=["#viral", "#trending", "#dance"],
            trending_keywords=["tutorial", "moves", "learn"],
            optimal_posting_times=["18:00", "20:00", "12:00"],
            target_platforms=[Platform.TIKTOK, Platform.INSTAGRAM],
            content_suggestions=["Add trending music", "Use popular effects"],
            viral_score_improvement=0.25
        )
        
        assert len(optimization.recommended_hashtags) == 3
        assert len(optimization.trending_keywords) == 3
        assert len(optimization.optimal_posting_times) == 3
        assert len(optimization.target_platforms) == 2
        assert len(optimization.content_suggestions) == 2
        assert optimization.viral_score_improvement == 0.25


class TestHashtagAnalyzer:
    """Test cases for Hashtag Analyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create hashtag analyzer."""
        return HashtagAnalyzer()
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert len(analyzer.trending_hashtags) > 0
        assert "#fyp" in analyzer.trending_hashtags
        assert "#viral" in analyzer.trending_hashtags
    
    @pytest.mark.asyncio
    async def test_analyze_hashtag_trends(self, analyzer):
        """Test hashtag trends analysis."""
        target_platforms = [Platform.TIKTOK, Platform.INSTAGRAM]
        category = ContentCategory.DANCE
        
        trends = await analyzer.analyze_hashtag_trends(target_platforms, category)
        
        assert isinstance(trends, list)
        assert len(trends) > 0
        
        for trend in trends:
            assert isinstance(trend, HashtagTrend)
            assert trend.hashtag.startswith("#")
            assert len(trend.platforms) > 0
            assert trend.usage_count > 0
            assert trend.growth_rate >= 0.0
            assert -1.0 <= trend.sentiment_score <= 1.0
            assert isinstance(trend.strength, TrendStrength)
            assert isinstance(trend.category, ContentCategory)
    
    def test_trend_strength_determination(self, analyzer):
        """Test trend strength determination."""
        # High growth, high usage
        strength = analyzer._determine_trend_strength(50.0, 2000000)
        assert isinstance(strength, TrendStrength)
        
        # Low growth, low usage
        strength = analyzer._determine_trend_strength(5.0, 10000)
        assert isinstance(strength, TrendStrength)
    
    def test_hashtag_performance_analysis(self, analyzer):
        """Test hashtag performance analysis."""
        hashtag = "#viral"
        content_text = "This is an amazing viral video that everyone should watch!"
        
        performance = analyzer.analyze_hashtag_performance(hashtag, content_text)
        
        assert isinstance(performance, dict)
        assert 'performance_score' in performance
        assert 'sentiment' in performance
        assert 'is_trending' in performance
        assert 'estimated_reach' in performance
        
        assert 0.0 <= performance['performance_score'] <= 1.0
        assert isinstance(performance['is_trending'], bool)
        assert performance['estimated_reach'] > 0
    
    @pytest.mark.asyncio
    async def test_related_hashtags_generation(self, analyzer):
        """Test related hashtags generation."""
        related = await analyzer._get_related_hashtags("#dance", ContentCategory.DANCE)
        
        assert isinstance(related, list)
        assert len(related) > 0
        
        for hashtag in related:
            assert hashtag.startswith("#")


class TestTopicAnalyzer:
    """Test cases for Topic Analyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create topic analyzer."""
        return TopicAnalyzer()
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert len(analyzer.trending_topics) > 0
        assert "AI and Technology" in analyzer.trending_topics
        assert "Mental Health" in analyzer.trending_topics
    
    @pytest.mark.asyncio
    async def test_analyze_topic_trends(self, analyzer):
        """Test topic trends analysis."""
        category = ContentCategory.EDUCATION
        
        trends = await analyzer.analyze_topic_trends(category)
        
        assert isinstance(trends, list)
        assert len(trends) > 0
        
        for trend in trends:
            assert isinstance(trend, TopicTrend)
            assert len(trend.topic) > 0
            assert len(trend.keywords) > 0
            assert len(trend.platforms) > 0
            assert 0.0 <= trend.engagement_score <= 1.0
            assert 0.0 <= trend.viral_potential <= 1.0
            assert len(trend.peak_times) > 0
    
    def test_content_topics_analysis(self, analyzer):
        """Test content topics analysis."""
        text = "Learn about artificial intelligence and machine learning technology"
        
        analysis = analyzer.analyze_content_topics(text)
        
        assert isinstance(analysis, dict)
        assert 'detected_topics' in analysis
        assert 'word_count' in analysis
        assert 'unique_words' in analysis
        
        assert isinstance(analysis['detected_topics'], dict)
        assert analysis['word_count'] > 0
        assert analysis['unique_words'] > 0
    
    @pytest.mark.asyncio
    async def test_related_topics_generation(self, analyzer):
        """Test related topics generation."""
        related = await analyzer._get_related_topics("AI and Technology")
        
        assert isinstance(related, list)
        assert len(related) > 0


class TestContentOptimizer:
    """Test cases for Content Optimizer."""
    
    @pytest.fixture
    def optimizer(self):
        """Create content optimizer."""
        return ContentOptimizer()
    
    @pytest.mark.asyncio
    async def test_optimize_content(self, optimizer):
        """Test content optimization."""
        content_text = "Amazing dance moves tutorial"
        target_platforms = [Platform.TIKTOK, Platform.INSTAGRAM]
        category = ContentCategory.DANCE
        
        optimization = await optimizer.optimize_content(
            content_text, target_platforms, category
        )
        
        assert isinstance(optimization, ContentOptimization)
        assert len(optimization.recommended_hashtags) > 0
        assert len(optimization.trending_keywords) >= 0
        assert len(optimization.optimal_posting_times) > 0
        assert optimization.target_platforms == target_platforms
        assert len(optimization.content_suggestions) > 0
        assert optimization.viral_score_improvement >= 0.0
    
    def test_hashtag_recommendation(self, optimizer):
        """Test hashtag recommendation."""
        hashtag_trends = [
            HashtagTrend(
                hashtag="#dance",
                platforms=[Platform.TIKTOK],
                usage_count=1000000,
                growth_rate=20.0,
                sentiment_score=0.8,
                related_hashtags=[],
                strength=TrendStrength.TRENDING,
                category=ContentCategory.DANCE
            ),
            HashtagTrend(
                hashtag="#viral",
                platforms=[Platform.TIKTOK, Platform.INSTAGRAM],
                usage_count=2000000,
                growth_rate=30.0,
                sentiment_score=0.9,
                related_hashtags=[],
                strength=TrendStrength.VIRAL,
                category=ContentCategory.COMEDY
            )
        ]
        
        content_text = "Amazing dance tutorial"
        target_platforms = [Platform.TIKTOK]
        
        recommendations = optimizer._recommend_hashtags(
            hashtag_trends, content_text, target_platforms
        )
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        
        for hashtag in recommendations:
            assert hashtag.startswith("#")
    
    def test_content_specific_hashtags(self, optimizer):
        """Test content-specific hashtag generation."""
        content_text = "amazing dance tutorial moves choreography"
        
        hashtags = optimizer._generate_content_specific_hashtags(content_text)
        
        assert isinstance(hashtags, list)
        
        for hashtag in hashtags:
            assert hashtag.startswith("#")
    
    def test_optimal_posting_times(self, optimizer):
        """Test optimal posting times calculation."""
        target_platforms = [Platform.TIKTOK, Platform.INSTAGRAM]
        topic_trends = [
            TopicTrend(
                topic="Dance",
                keywords=[],
                platforms=[],
                engagement_score=0.8,
                viral_potential=0.9,
                related_topics=[],
                sentiment={},
                peak_times=["18:00", "20:00"]
            )
        ]
        
        times = optimizer._get_optimal_posting_times(target_platforms, topic_trends)
        
        assert isinstance(times, list)
        assert len(times) > 0
        
        for time_str in times:
            assert ":" in time_str
            # Validate time format
            hour, minute = time_str.split(":")
            assert 0 <= int(hour) <= 23
            assert 0 <= int(minute) <= 59
    
    def test_viral_score_calculation(self, optimizer):
        """Test viral score calculation."""
        content_text = "Amazing viral dance tutorial with trending moves"
        topic_analysis = {
            'word_count': 8,
            'detected_topics': {
                'Dance': {'viral_potential': 0.9, 'match_score': 0.8}
            }
        }
        
        current_score = optimizer._calculate_current_viral_score(content_text, topic_analysis)
        assert 0.0 <= current_score <= 1.0
        
        improved_score = optimizer._calculate_improved_viral_score(
            content_text, ["#viral", "#dance"], ["trending", "moves"]
        )
        assert 0.0 <= improved_score <= 1.0
        assert improved_score >= current_score


class TestSocialListeningIntegration:
    """Integration tests for social listening."""
    
    @pytest.fixture
    def engine(self):
        """Create engine for integration tests."""
        return SocialListeningEngine()
    
    @pytest.mark.asyncio
    async def test_competitor_analysis(self, engine):
        """Test competitor analysis."""
        platforms = [Platform.TIKTOK, Platform.INSTAGRAM]
        
        analysis = await engine._analyze_competitors(platforms)
        
        assert isinstance(analysis, dict)
        assert 'top_performing_content_types' in analysis
        assert 'common_hashtags' in analysis
        assert 'posting_frequency' in analysis
        assert 'engagement_strategies' in analysis
        assert 'content_length_preference' in analysis
    
    @pytest.mark.asyncio
    async def test_viral_patterns_analysis(self, engine):
        """Test viral patterns analysis."""
        hashtag_trends = []
        topic_trends = []
        
        patterns = await engine._analyze_viral_patterns(hashtag_trends, topic_trends)
        
        assert isinstance(patterns, dict)
        assert 'common_elements' in patterns
        assert 'optimal_content_length' in patterns
        assert 'viral_timing_patterns' in patterns
        assert 'engagement_patterns' in patterns
    
    @pytest.mark.asyncio
    async def test_platform_insights(self, engine):
        """Test platform-specific insights."""
        platform = Platform.TIKTOK
        hashtag_trends = [
            HashtagTrend(
                hashtag="#fyp",
                platforms=[Platform.TIKTOK],
                usage_count=1000000,
                growth_rate=15.0,
                sentiment_score=0.7,
                related_hashtags=[],
                strength=TrendStrength.VIRAL,
                category=ContentCategory.DANCE
            )
        ]
        topic_trends = []
        
        insights = await engine._analyze_platform_insights(
            platform, hashtag_trends, topic_trends
        )
        
        assert isinstance(insights, dict)
        assert 'trending_features' in insights
        assert 'content_preferences' in insights
        assert 'peak_engagement_times' in insights
        assert 'algorithm_factors' in insights
        assert 'trending_hashtags' in insights
    
    def test_hashtag_performance_prediction(self, engine):
        """Test hashtag performance prediction."""
        hashtag = "#viral"
        content_text = "This is viral content!"
        
        prediction = engine.get_hashtag_performance_prediction(hashtag, content_text)
        
        assert isinstance(prediction, dict)
        assert 'performance_score' in prediction
        assert 0.0 <= prediction['performance_score'] <= 1.0
    
    def test_viral_score_prediction(self, engine):
        """Test viral score prediction."""
        content_text = "Amazing viral dance tutorial with trending moves and music!"
        
        score = engine.get_viral_score_prediction(content_text)
        
        assert 0.0 <= score <= 1.0
    
    @pytest.mark.asyncio
    async def test_batch_analysis(self):
        """Test batch social trends analysis."""
        content_list = [
            "Amazing dance tutorial",
            "Funny comedy sketch",
            "Educational AI content"
        ]
        target_platforms = [Platform.TIKTOK, Platform.INSTAGRAM]
        
        with patch('backend.agents.ai_ml.social_listening.social_listening_engine.SocialListeningEngine.optimize_content_for_virality') as mock_optimize:
            # Mock successful optimization
            mock_result = ContentOptimization(
                recommended_hashtags=["#viral", "#trending"],
                trending_keywords=["amazing", "tutorial"],
                optimal_posting_times=["18:00", "20:00"],
                target_platforms=target_platforms,
                content_suggestions=["Add trending music"],
                viral_score_improvement=0.2
            )
            mock_optimize.return_value = mock_result
            
            results = await analyze_social_trends_batch(content_list, target_platforms)
            
            assert len(results) == 3
            assert all(isinstance(result, ContentOptimization) for result in results)
    
    def test_enum_values(self):
        """Test enum value integrity."""
        # Test Platform enum
        assert Platform.TIKTOK.value == "tiktok"
        assert Platform.INSTAGRAM.value == "instagram"
        
        # Test TrendStrength enum
        assert TrendStrength.VIRAL.value == "viral"
        assert TrendStrength.TRENDING.value == "trending"
        
        # Test ContentCategory enum
        assert ContentCategory.DANCE.value == "dance"
        assert ContentCategory.COMEDY.value == "comedy"
    
    def test_error_handling(self, engine):
        """Test error handling in social listening."""
        # Test with empty content
        with pytest.raises(Exception):
            asyncio.run(engine.optimize_content_for_virality("", []))


if __name__ == "__main__":
    pytest.main([__file__])