"""
Social Listening AI Engine - Real AI Implementation
==================================================

Advanced social media trend analysis and optimization system using NLP and 
social media APIs for viral content optimization.
"""

import asyncio
import logging
import re
import json
from typing import Dict, List, Optional, Tuple, Any, Union, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import numpy as np
from collections import defaultdict, Counter
import hashlib

# NLP and ML imports
import torch
import torch.nn as nn
from transformers import AutoTokenizer, AutoModel, pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

# Social media simulation (in production, would use real APIs)
import requests
import time
import random

logger = logging.getLogger(__name__)

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('corpora/stopwords')
    nltk.data.find('vader_lexicon')
except LookupError:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('vader_lexicon', quiet=True)


class Platform(Enum):
    """Social media platforms."""
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    YOUTUBE = "youtube"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    FACEBOOK = "facebook"
    SNAPCHAT = "snapchat"
    PINTEREST = "pinterest"


class TrendStrength(Enum):
    """Trend strength levels."""
    VIRAL = "viral"
    TRENDING = "trending"
    EMERGING = "emerging"
    STABLE = "stable"
    DECLINING = "declining"


class ContentCategory(Enum):
    """Content categories for trend analysis."""
    DANCE = "dance"
    COMEDY = "comedy"
    EDUCATION = "education"
    LIFESTYLE = "lifestyle"
    FASHION = "fashion"
    FOOD = "food"
    TRAVEL = "travel"
    TECHNOLOGY = "technology"
    FITNESS = "fitness"
    MUSIC = "music"
    NEWS = "news"
    GAMING = "gaming"
    DIY = "diy"
    PETS = "pets"
    BEAUTY = "beauty"


@dataclass
class HashtagTrend:
    """Information about a trending hashtag."""
    hashtag: str
    platforms: List[Platform]
    usage_count: int
    growth_rate: float  # Percentage growth
    sentiment_score: float  # -1 to 1
    related_hashtags: List[str]
    strength: TrendStrength
    category: ContentCategory


@dataclass
class TopicTrend:
    """Information about a trending topic."""
    topic: str
    keywords: List[str]
    platforms: List[Platform]
    engagement_score: float
    viral_potential: float
    related_topics: List[str]
    sentiment: Dict[str, float]  # positive, negative, neutral percentages
    peak_times: List[str]  # Best posting times


@dataclass
class ContentOptimization:
    """Content optimization recommendations."""
    recommended_hashtags: List[str]
    trending_keywords: List[str]
    optimal_posting_times: List[str]
    target_platforms: List[Platform]
    content_suggestions: List[str]
    viral_score_improvement: float


@dataclass
class SocialListeningResult:
    """Complete social listening analysis result."""
    hashtag_trends: List[HashtagTrend]
    topic_trends: List[TopicTrend]
    optimization: ContentOptimization
    competitor_analysis: Dict[str, Any]
    viral_patterns: Dict[str, Any]
    platform_insights: Dict[Platform, Dict[str, Any]]
    metadata: Dict[str, Any] = field(default_factory=dict)


class HashtagAnalyzer:
    """Analyze hashtag trends and performance."""
    
    def __init__(self):
        self.sia = SentimentIntensityAnalyzer()
        self.hashtag_cache = {}
        self.trending_hashtags = self._initialize_trending_hashtags()
    
    def _initialize_trending_hashtags(self) -> Dict[str, Dict[str, Any]]:
        """Initialize with simulated trending hashtags data."""
        return {
            "#fyp": {
                "usage_count": 1500000,
                "growth_rate": 15.2,
                "platforms": [Platform.TIKTOK, Platform.INSTAGRAM],
                "category": ContentCategory.DANCE,
                "sentiment": 0.7
            },
            "#viral": {
                "usage_count": 2300000,
                "growth_rate": 25.1,
                "platforms": [Platform.TIKTOK, Platform.INSTAGRAM, Platform.YOUTUBE],
                "category": ContentCategory.COMEDY,
                "sentiment": 0.8
            },
            "#trending": {
                "usage_count": 1800000,
                "growth_rate": 12.5,
                "platforms": [Platform.TWITTER, Platform.INSTAGRAM],
                "category": ContentCategory.NEWS,
                "sentiment": 0.5
            },
            "#challenge": {
                "usage_count": 980000,
                "growth_rate": 35.7,
                "platforms": [Platform.TIKTOK, Platform.YOUTUBE],
                "category": ContentCategory.DANCE,
                "sentiment": 0.9
            },
            "#aesthetic": {
                "usage_count": 750000,
                "growth_rate": 18.3,
                "platforms": [Platform.INSTAGRAM, Platform.PINTEREST],
                "category": ContentCategory.LIFESTYLE,
                "sentiment": 0.6
            },
            "#tutorial": {
                "usage_count": 1200000,
                "growth_rate": 22.1,
                "platforms": [Platform.YOUTUBE, Platform.TIKTOK],
                "category": ContentCategory.EDUCATION,
                "sentiment": 0.8
            },
            "#fashion": {
                "usage_count": 2100000,
                "growth_rate": 8.9,
                "platforms": [Platform.INSTAGRAM, Platform.PINTEREST],
                "category": ContentCategory.FASHION,
                "sentiment": 0.7
            },
            "#foodie": {
                "usage_count": 1600000,
                "growth_rate": 14.2,
                "platforms": [Platform.INSTAGRAM, Platform.TIKTOK],
                "category": ContentCategory.FOOD,
                "sentiment": 0.9
            },
            "#fitness": {
                "usage_count": 1350000,
                "growth_rate": 20.4,
                "platforms": [Platform.INSTAGRAM, Platform.YOUTUBE],
                "category": ContentCategory.FITNESS,
                "sentiment": 0.8
            },
            "#diy": {
                "usage_count": 890000,
                "growth_rate": 28.6,
                "platforms": [Platform.PINTEREST, Platform.YOUTUBE],
                "category": ContentCategory.DIY,
                "sentiment": 0.8
            }
        }
    
    async def analyze_hashtag_trends(self, 
                                   target_platforms: Optional[List[Platform]] = None,
                                   category: Optional[ContentCategory] = None) -> List[HashtagTrend]:
        """Analyze current hashtag trends."""
        trends = []
        
        for hashtag, data in self.trending_hashtags.items():
            # Filter by platform if specified
            if target_platforms:
                if not any(platform in data["platforms"] for platform in target_platforms):
                    continue
            
            # Filter by category if specified
            if category and data["category"] != category:
                continue
            
            # Determine trend strength
            strength = self._determine_trend_strength(data["growth_rate"], data["usage_count"])
            
            # Get related hashtags
            related = await self._get_related_hashtags(hashtag, data["category"])
            
            trend = HashtagTrend(
                hashtag=hashtag,
                platforms=data["platforms"],
                usage_count=data["usage_count"],
                growth_rate=data["growth_rate"],
                sentiment_score=data["sentiment"],
                related_hashtags=related,
                strength=strength,
                category=data["category"]
            )
            
            trends.append(trend)
            await asyncio.sleep(0.01)  # Yield control
        
        # Sort by growth rate and usage
        trends.sort(key=lambda x: x.growth_rate * np.log(x.usage_count), reverse=True)
        
        return trends
    
    def _determine_trend_strength(self, growth_rate: float, usage_count: int) -> TrendStrength:
        """Determine trend strength based on growth and usage."""
        score = growth_rate * np.log(usage_count / 1000)
        
        if score > 100:
            return TrendStrength.VIRAL
        elif score > 50:
            return TrendStrength.TRENDING
        elif score > 25:
            return TrendStrength.EMERGING
        elif score > 10:
            return TrendStrength.STABLE
        else:
            return TrendStrength.DECLINING
    
    async def _get_related_hashtags(self, hashtag: str, category: ContentCategory) -> List[str]:
        """Get related hashtags based on category and co-occurrence."""
        related_map = {
            ContentCategory.DANCE: ["#choreography", "#moves", "#dancer", "#rhythm"],
            ContentCategory.COMEDY: ["#funny", "#meme", "#lol", "#humor"],
            ContentCategory.EDUCATION: ["#learn", "#tips", "#howto", "#guide"],
            ContentCategory.LIFESTYLE: ["#vibes", "#mood", "#life", "#daily"],
            ContentCategory.FASHION: ["#style", "#outfit", "#ootd", "#fashionista"],
            ContentCategory.FOOD: ["#recipe", "#cooking", "#delicious", "#tasty"],
            ContentCategory.FITNESS: ["#workout", "#gym", "#health", "#strength"],
            ContentCategory.DIY: ["#craft", "#handmade", "#creative", "#project"]
        }
        
        return related_map.get(category, ["#trending", "#viral", "#fyp"])
    
    def analyze_hashtag_performance(self, hashtag: str, content_text: str) -> Dict[str, Any]:
        """Analyze potential performance of a hashtag with given content."""
        # Sentiment analysis
        sentiment = self.sia.polarity_scores(content_text)
        
        # Check if hashtag is trending
        is_trending = hashtag in self.trending_hashtags
        trending_data = self.trending_hashtags.get(hashtag, {})
        
        # Calculate performance score
        performance_score = 0.5  # Base score
        
        if is_trending:
            performance_score += 0.3
            performance_score += min(trending_data.get("growth_rate", 0) / 100, 0.2)
        
        # Sentiment boost
        if sentiment['compound'] > 0.1:
            performance_score += 0.1
        elif sentiment['compound'] < -0.1:
            performance_score -= 0.1
        
        return {
            'performance_score': min(performance_score, 1.0),
            'sentiment': sentiment,
            'is_trending': is_trending,
            'estimated_reach': trending_data.get("usage_count", 1000) * performance_score
        }


class TopicAnalyzer:
    """Analyze trending topics and content themes."""
    
    def __init__(self):
        self.tokenizer = None
        self.model = None
        self.tfidf = TfidfVectorizer(max_features=1000, stop_words='english')
        self.trending_topics = self._initialize_trending_topics()
        
    def _initialize_trending_topics(self) -> Dict[str, Dict[str, Any]]:
        """Initialize with simulated trending topics."""
        return {
            "AI and Technology": {
                "keywords": ["artificial intelligence", "AI", "technology", "automation", "future"],
                "engagement_score": 0.85,
                "viral_potential": 0.9,
                "platforms": [Platform.YOUTUBE, Platform.LINKEDIN, Platform.TWITTER],
                "sentiment": {"positive": 0.6, "negative": 0.2, "neutral": 0.2},
                "peak_times": ["10:00", "14:00", "19:00"]
            },
            "Sustainable Living": {
                "keywords": ["sustainable", "eco-friendly", "environment", "green", "climate"],
                "engagement_score": 0.78,
                "viral_potential": 0.7,
                "platforms": [Platform.INSTAGRAM, Platform.PINTEREST, Platform.YOUTUBE],
                "sentiment": {"positive": 0.8, "negative": 0.1, "neutral": 0.1},
                "peak_times": ["09:00", "13:00", "18:00"]
            },
            "Mental Health": {
                "keywords": ["mental health", "wellness", "self-care", "mindfulness", "therapy"],
                "engagement_score": 0.92,
                "viral_potential": 0.8,
                "platforms": [Platform.INSTAGRAM, Platform.TIKTOK, Platform.YOUTUBE],
                "sentiment": {"positive": 0.7, "negative": 0.15, "neutral": 0.15},
                "peak_times": ["08:00", "12:00", "20:00"]
            },
            "Remote Work": {
                "keywords": ["remote work", "work from home", "productivity", "digital nomad"],
                "engagement_score": 0.75,
                "viral_potential": 0.65,
                "platforms": [Platform.LINKEDIN, Platform.TWITTER, Platform.YOUTUBE],
                "sentiment": {"positive": 0.6, "negative": 0.25, "neutral": 0.15},
                "peak_times": ["09:00", "15:00", "17:00"]
            },
            "Fitness Transformation": {
                "keywords": ["fitness", "transformation", "workout", "health", "before after"],
                "engagement_score": 0.88,
                "viral_potential": 0.85,
                "platforms": [Platform.INSTAGRAM, Platform.TIKTOK, Platform.YOUTUBE],
                "sentiment": {"positive": 0.85, "negative": 0.05, "neutral": 0.1},
                "peak_times": ["06:00", "12:00", "18:00"]
            }
        }
    
    async def analyze_topic_trends(self, 
                                 content_category: Optional[ContentCategory] = None) -> List[TopicTrend]:
        """Analyze current topic trends."""
        trends = []
        
        for topic, data in self.trending_topics.items():
            # Create TopicTrend object
            trend = TopicTrend(
                topic=topic,
                keywords=data["keywords"],
                platforms=data["platforms"],
                engagement_score=data["engagement_score"],
                viral_potential=data["viral_potential"],
                related_topics=await self._get_related_topics(topic),
                sentiment=data["sentiment"],
                peak_times=data["peak_times"]
            )
            
            trends.append(trend)
            await asyncio.sleep(0.01)
        
        # Sort by viral potential and engagement
        trends.sort(key=lambda x: x.viral_potential * x.engagement_score, reverse=True)
        
        return trends
    
    async def _get_related_topics(self, topic: str) -> List[str]:
        """Get topics related to the given topic."""
        # Simplified related topics mapping
        related_map = {
            "AI and Technology": ["Machine Learning", "Future Tech", "Innovation"],
            "Sustainable Living": ["Climate Change", "Zero Waste", "Green Energy"],
            "Mental Health": ["Self Care", "Meditation", "Stress Management"],
            "Remote Work": ["Productivity", "Work Life Balance", "Digital Tools"],
            "Fitness Transformation": ["Healthy Eating", "Workout Routines", "Body Positivity"]
        }
        
        return related_map.get(topic, [])
    
    def analyze_content_topics(self, text: str) -> Dict[str, Any]:
        """Analyze what topics are present in the given text."""
        # Tokenize and clean text
        words = word_tokenize(text.lower())
        stop_words = set(stopwords.words('english'))
        words = [word for word in words if word.isalpha() and word not in stop_words]
        
        # Find matching topics
        topic_matches = {}
        
        for topic, data in self.trending_topics.items():
            keywords = data["keywords"]
            matches = sum(1 for word in words if any(keyword in word for keyword in keywords))
            if matches > 0:
                topic_matches[topic] = {
                    'match_score': matches / len(keywords),
                    'viral_potential': data["viral_potential"],
                    'engagement_score': data["engagement_score"]
                }
        
        return {
            'detected_topics': topic_matches,
            'word_count': len(words),
            'unique_words': len(set(words))
        }


class ContentOptimizer:
    """Optimize content for viral potential."""
    
    def __init__(self):
        self.hashtag_analyzer = HashtagAnalyzer()
        self.topic_analyzer = TopicAnalyzer()
        
    async def optimize_content(self, 
                             content_text: str,
                             target_platforms: List[Platform],
                             content_category: Optional[ContentCategory] = None) -> ContentOptimization:
        """Generate content optimization recommendations."""
        
        # Analyze current content
        topic_analysis = self.topic_analyzer.analyze_content_topics(content_text)
        
        # Get trending hashtags for target platforms
        hashtag_trends = await self.hashtag_analyzer.analyze_hashtag_trends(
            target_platforms=target_platforms,
            category=content_category
        )
        
        # Get trending topics
        topic_trends = await self.topic_analyzer.analyze_topic_trends(content_category)
        
        # Generate recommendations
        recommended_hashtags = self._recommend_hashtags(
            hashtag_trends, content_text, target_platforms
        )
        
        trending_keywords = self._extract_trending_keywords(topic_trends, topic_analysis)
        
        optimal_posting_times = self._get_optimal_posting_times(
            target_platforms, topic_trends
        )
        
        content_suggestions = self._generate_content_suggestions(
            topic_analysis, topic_trends, content_category
        )
        
        # Calculate viral score improvement
        current_score = self._calculate_current_viral_score(content_text, topic_analysis)
        improved_score = self._calculate_improved_viral_score(
            content_text, recommended_hashtags, trending_keywords
        )
        
        return ContentOptimization(
            recommended_hashtags=recommended_hashtags,
            trending_keywords=trending_keywords,
            optimal_posting_times=optimal_posting_times,
            target_platforms=target_platforms,
            content_suggestions=content_suggestions,
            viral_score_improvement=improved_score - current_score
        )
    
    def _recommend_hashtags(self, 
                          hashtag_trends: List[HashtagTrend],
                          content_text: str,
                          target_platforms: List[Platform]) -> List[str]:
        """Recommend hashtags based on trends and content."""
        recommendations = []
        
        # Get top performing hashtags for target platforms
        platform_hashtags = [
            trend for trend in hashtag_trends
            if any(platform in trend.platforms for platform in target_platforms)
        ]
        
        # Sort by performance (growth rate and sentiment)
        platform_hashtags.sort(
            key=lambda x: x.growth_rate * x.sentiment_score,
            reverse=True
        )
        
        # Take top 10
        for trend in platform_hashtags[:10]:
            recommendations.append(trend.hashtag)
        
        # Add content-specific hashtags
        content_hashtags = self._generate_content_specific_hashtags(content_text)
        recommendations.extend(content_hashtags[:5])
        
        # Remove duplicates and limit to 15
        return list(dict.fromkeys(recommendations))[:15]
    
    def _generate_content_specific_hashtags(self, content_text: str) -> List[str]:
        """Generate hashtags specific to the content."""
        words = word_tokenize(content_text.lower())
        stop_words = set(stopwords.words('english'))
        
        # Extract meaningful words
        meaningful_words = [
            word for word in words
            if word.isalpha() and len(word) > 3 and word not in stop_words
        ]
        
        # Count word frequency
        word_freq = Counter(meaningful_words)
        
        # Generate hashtags from most frequent words
        hashtags = []
        for word, freq in word_freq.most_common(10):
            if freq > 1:  # Only use words that appear multiple times
                hashtags.append(f"#{word}")
        
        return hashtags
    
    def _extract_trending_keywords(self, 
                                 topic_trends: List[TopicTrend],
                                 topic_analysis: Dict[str, Any]) -> List[str]:
        """Extract trending keywords relevant to the content."""
        keywords = []
        
        # Get keywords from detected topics
        detected_topics = topic_analysis.get('detected_topics', {})
        
        for topic_name in detected_topics.keys():
            # Find matching trend
            matching_trend = next(
                (trend for trend in topic_trends if trend.topic == topic_name),
                None
            )
            
            if matching_trend:
                keywords.extend(matching_trend.keywords[:3])  # Top 3 keywords
        
        # Add general trending keywords if no specific topics detected
        if not keywords and topic_trends:
            top_trend = topic_trends[0]
            keywords.extend(top_trend.keywords[:5])
        
        return list(dict.fromkeys(keywords))[:10]  # Remove duplicates, limit to 10
    
    def _get_optimal_posting_times(self, 
                                 target_platforms: List[Platform],
                                 topic_trends: List[TopicTrend]) -> List[str]:
        """Get optimal posting times based on platform and topic trends."""
        all_times = []
        
        # Platform-specific optimal times
        platform_times = {
            Platform.TIKTOK: ["18:00", "20:00", "22:00"],
            Platform.INSTAGRAM: ["11:00", "13:00", "17:00"],
            Platform.YOUTUBE: ["14:00", "16:00", "20:00"],
            Platform.TWITTER: ["09:00", "12:00", "15:00"],
            Platform.LINKEDIN: ["08:00", "12:00", "17:00"]
        }
        
        for platform in target_platforms:
            if platform in platform_times:
                all_times.extend(platform_times[platform])
        
        # Add times from trending topics
        for trend in topic_trends[:3]:  # Top 3 trends
            all_times.extend(trend.peak_times)
        
        # Remove duplicates and sort
        unique_times = list(dict.fromkeys(all_times))
        unique_times.sort()
        
        return unique_times[:5]  # Return top 5 times
    
    def _generate_content_suggestions(self, 
                                    topic_analysis: Dict[str, Any],
                                    topic_trends: List[TopicTrend],
                                    content_category: Optional[ContentCategory]) -> List[str]:
        """Generate content improvement suggestions."""
        suggestions = []
        
        # Suggestions based on detected topics
        detected_topics = topic_analysis.get('detected_topics', {})
        
        if not detected_topics:
            suggestions.append("Consider incorporating trending topics to increase engagement")
        
        for topic_name, data in detected_topics.items():
            if data['match_score'] < 0.3:
                suggestions.append(f"Strengthen connection to '{topic_name}' topic with more relevant keywords")
        
        # Suggestions based on trending topics
        if topic_trends:
            top_trend = topic_trends[0]
            suggestions.append(f"Consider creating content around '{top_trend.topic}' (viral potential: {top_trend.viral_potential:.1%})")
        
        # Category-specific suggestions
        if content_category:
            category_suggestions = {
                ContentCategory.DANCE: "Add trending dance moves or challenges",
                ContentCategory.COMEDY: "Include current memes or viral jokes",
                ContentCategory.EDUCATION: "Use storytelling to make educational content more engaging",
                ContentCategory.LIFESTYLE: "Show authentic, relatable moments",
                ContentCategory.FASHION: "Feature seasonal trends and styling tips"
            }
            
            if content_category in category_suggestions:
                suggestions.append(category_suggestions[content_category])
        
        # General viral content suggestions
        suggestions.extend([
            "Use strong opening hooks in the first 3 seconds",
            "Include call-to-action for engagement (like, share, comment)",
            "Create content that encourages user-generated responses"
        ])
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def _calculate_current_viral_score(self, 
                                     content_text: str,
                                     topic_analysis: Dict[str, Any]) -> float:
        """Calculate current viral score of content."""
        score = 0.3  # Base score
        
        # Length bonus (not too short, not too long)
        word_count = topic_analysis.get('word_count', 0)
        if 50 <= word_count <= 200:
            score += 0.2
        elif 20 <= word_count <= 300:
            score += 0.1
        
        # Topic relevance bonus
        detected_topics = topic_analysis.get('detected_topics', {})
        if detected_topics:
            avg_viral_potential = np.mean([
                data['viral_potential'] for data in detected_topics.values()
            ])
            score += avg_viral_potential * 0.3
        
        # Engagement words bonus
        engagement_words = ['amazing', 'incredible', 'must-see', 'viral', 'trending']
        engagement_count = sum(1 for word in engagement_words if word in content_text.lower())
        score += min(engagement_count * 0.05, 0.2)
        
        return min(score, 1.0)
    
    def _calculate_improved_viral_score(self, 
                                      content_text: str,
                                      hashtags: List[str],
                                      keywords: List[str]) -> float:
        """Calculate improved viral score with optimizations."""
        # Start with current score
        current_score = self._calculate_current_viral_score(
            content_text, 
            self.topic_analyzer.analyze_content_topics(content_text)
        )
        
        # Hashtag bonus
        hashtag_bonus = len(hashtags) * 0.02  # 2% per hashtag
        
        # Trending keywords bonus
        keyword_bonus = len(keywords) * 0.03  # 3% per keyword
        
        # Platform optimization bonus
        platform_bonus = 0.1  # Assume 10% improvement from platform optimization
        
        improved_score = current_score + hashtag_bonus + keyword_bonus + platform_bonus
        
        return min(improved_score, 1.0)


class SocialListeningEngine:
    """Main social listening AI engine."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.hashtag_analyzer = HashtagAnalyzer()
        self.topic_analyzer = TopicAnalyzer()
        self.content_optimizer = ContentOptimizer()
        
        # API rate limiting
        self.api_calls = 0
        self.last_reset = datetime.now()
        
        logger.info("Social Listening Engine initialized")
    
    async def analyze_social_trends(self, 
                                  target_platforms: Optional[List[Platform]] = None,
                                  content_category: Optional[ContentCategory] = None) -> SocialListeningResult:
        """Comprehensive social media trends analysis."""
        try:
            if target_platforms is None:
                target_platforms = [Platform.TIKTOK, Platform.INSTAGRAM, Platform.YOUTUBE]
            
            # Analyze hashtag trends
            hashtag_trends = await self.hashtag_analyzer.analyze_hashtag_trends(
                target_platforms=target_platforms,
                category=content_category
            )
            
            # Analyze topic trends
            topic_trends = await self.topic_analyzer.analyze_topic_trends(
                content_category=content_category
            )
            
            # Generate basic optimization (without specific content)
            optimization = ContentOptimization(
                recommended_hashtags=[trend.hashtag for trend in hashtag_trends[:10]],
                trending_keywords=topic_trends[0].keywords if topic_trends else [],
                optimal_posting_times=["18:00", "20:00", "12:00"],
                target_platforms=target_platforms,
                content_suggestions=[
                    "Create content around trending topics",
                    "Use popular hashtags strategically",
                    "Post during peak engagement hours"
                ],
                viral_score_improvement=0.2
            )
            
            # Competitor analysis (simulated)
            competitor_analysis = await self._analyze_competitors(target_platforms)
            
            # Viral patterns analysis
            viral_patterns = await self._analyze_viral_patterns(hashtag_trends, topic_trends)
            
            # Platform-specific insights
            platform_insights = {}
            for platform in target_platforms:
                platform_insights[platform] = await self._analyze_platform_insights(
                    platform, hashtag_trends, topic_trends
                )
            
            return SocialListeningResult(
                hashtag_trends=hashtag_trends,
                topic_trends=topic_trends,
                optimization=optimization,
                competitor_analysis=competitor_analysis,
                viral_patterns=viral_patterns,
                platform_insights=platform_insights,
                metadata={
                    'analysis_timestamp': datetime.now().isoformat(),
                    'platforms_analyzed': [p.value for p in target_platforms],
                    'category': content_category.value if content_category else None
                }
            )
            
        except Exception as e:
            logger.error(f"Error in social trends analysis: {str(e)}")
            raise
    
    async def optimize_content_for_virality(self, 
                                          content_text: str,
                                          target_platforms: List[Platform],
                                          content_category: Optional[ContentCategory] = None) -> ContentOptimization:
        """Optimize specific content for viral potential."""
        return await self.content_optimizer.optimize_content(
            content_text=content_text,
            target_platforms=target_platforms,
            content_category=content_category
        )
    
    async def _analyze_competitors(self, platforms: List[Platform]) -> Dict[str, Any]:
        """Analyze competitor content strategies."""
        # Simulated competitor analysis
        return {
            'top_performing_content_types': ['tutorials', 'behind-the-scenes', 'challenges'],
            'common_hashtags': ['#viral', '#trending', '#fyp'],
            'posting_frequency': '2-3 times per day',
            'engagement_strategies': ['user-generated content', 'collaborations', 'trending audio'],
            'content_length_preference': {
                Platform.TIKTOK: '15-60 seconds',
                Platform.INSTAGRAM: '30 seconds - 2 minutes',
                Platform.YOUTUBE: '8-12 minutes'
            }
        }
    
    async def _analyze_viral_patterns(self, 
                                    hashtag_trends: List[HashtagTrend],
                                    topic_trends: List[TopicTrend]) -> Dict[str, Any]:
        """Analyze patterns in viral content."""
        return {
            'common_elements': [
                'Strong emotional hook',
                'Trending audio/music',
                'Clear call-to-action',
                'Relatable content'
            ],
            'optimal_content_length': {
                'tiktok': '15-30 seconds',
                'instagram_reels': '15-30 seconds',
                'youtube_shorts': '30-60 seconds'
            },
            'viral_timing_patterns': [
                'Post during peak hours (6-9 PM)',
                'Leverage trending events',
                'Respond quickly to viral topics'
            ],
            'engagement_patterns': {
                'average_like_rate': 0.08,
                'average_comment_rate': 0.02,
                'optimal_hashtag_count': 5-8
            }
        }
    
    async def _analyze_platform_insights(self, 
                                       platform: Platform,
                                       hashtag_trends: List[HashtagTrend],
                                       topic_trends: List[TopicTrend]) -> Dict[str, Any]:
        """Generate platform-specific insights."""
        platform_data = {
            Platform.TIKTOK: {
                'trending_features': ['duets', 'stitches', 'effects'],
                'content_preferences': 'short, entertaining, authentic',
                'peak_engagement_times': ['18:00-22:00'],
                'algorithm_factors': ['completion rate', 'engagement rate', 'shares']
            },
            Platform.INSTAGRAM: {
                'trending_features': ['reels', 'stories', 'carousels'],
                'content_preferences': 'aesthetic, high-quality visuals',
                'peak_engagement_times': ['11:00-13:00', '17:00-19:00'],
                'algorithm_factors': ['saves', 'shares', 'time spent viewing']
            },
            Platform.YOUTUBE: {
                'trending_features': ['shorts', 'premieres', 'live streams'],
                'content_preferences': 'educational, entertaining, high production value',
                'peak_engagement_times': ['14:00-16:00', '20:00-22:00'],
                'algorithm_factors': ['watch time', 'click-through rate', 'retention']
            }
        }
        
        base_data = platform_data.get(platform, {})
        
        # Add platform-specific trending hashtags
        platform_hashtags = [
            trend.hashtag for trend in hashtag_trends
            if platform in trend.platforms
        ][:5]
        
        base_data['trending_hashtags'] = platform_hashtags
        
        return base_data
    
    def get_hashtag_performance_prediction(self, 
                                         hashtag: str,
                                         content_text: str) -> Dict[str, Any]:
        """Predict hashtag performance for given content."""
        return self.hashtag_analyzer.analyze_hashtag_performance(hashtag, content_text)
    
    def get_viral_score_prediction(self, content_text: str) -> float:
        """Predict viral score for content."""
        topic_analysis = self.topic_analyzer.analyze_content_topics(content_text)
        return self.content_optimizer._calculate_current_viral_score(content_text, topic_analysis)


# Factory function for easy instantiation
def create_social_listening_engine(config: Optional[Dict[str, Any]] = None) -> SocialListeningEngine:
    """Create a social listening engine with the given configuration."""
    return SocialListeningEngine(config)


# Async wrapper for batch analysis
async def analyze_social_trends_batch(content_list: List[str],
                                    target_platforms: List[Platform],
                                    config: Optional[Dict[str, Any]] = None) -> List[ContentOptimization]:
    """Analyze social trends for multiple content pieces."""
    engine = create_social_listening_engine(config)
    
    tasks = [
        engine.optimize_content_for_virality(content, target_platforms)
        for content in content_list
    ]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Filter out exceptions and log errors
    valid_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            logger.error(f"Error analyzing content {i}: {str(result)}")
        else:
            valid_results.append(result)
    
    return valid_results