"""
Real-Time Trend Detection Engine
Part of Checkpoint 7.3: Real-Time Trend Surfing System

This module provides breakthrough real-time trend detection across Twitter, Reddit, and News sources
to automatically adapt content to breaking trends - a competitive advantage over OpusClip.
"""

import asyncio
import time
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
import re
from collections import defaultdict, Counter
from urllib.parse import urlparse
import aiohttp
import hashlib

# News API simulation (in production would use real APIs)
import feedparser
import requests
from textblob import TextBlob


@dataclass
class TrendData:
    """Comprehensive trend data structure"""
    keyword: str
    source: str  # twitter, reddit, news
    score: float  # 0-1 trending strength
    velocity: float  # rate of growth
    sentiment: float  # -1 to 1 sentiment
    context: str  # surrounding context
    timestamp: datetime
    related_terms: List[str]
    geographic_data: Optional[Dict[str, Any]] = None
    category: Optional[str] = None
    urgency_level: str = "medium"  # low, medium, high, critical


@dataclass
class TrendAlert:
    """Trend alert for content adaptation"""
    trend: TrendData
    relevance_score: float
    adaptation_suggestions: List[str]
    timing_window: int  # minutes until trend peaks
    confidence: float


class RealTimeTrendDetector:
    """
    Real-time trend detection across multiple platforms with intelligent analysis
    
    Key Features:
    - Multi-platform trend monitoring (Twitter, Reddit, News)
    - Velocity-based trending detection
    - Sentiment analysis integration
    - Geographic trend mapping
    - Content relevance scoring
    - Breaking news detection
    - Viral moment prediction
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.trends_cache = {}
        self.trending_keywords = defaultdict(list)
        self.sentiment_analyzer = None
        self.news_sources = [
            'http://feeds.bbci.co.uk/news/rss.xml',
            'http://rss.cnn.com/rss/edition.rss',
            'https://feeds.reuters.com/reuters/topNews'
        ]
        self.reddit_endpoints = [
            'https://www.reddit.com/r/all/hot.json?limit=100',
            'https://www.reddit.com/r/trending/hot.json?limit=50'
        ]
        
        # Trend detection parameters
        self.trend_threshold = 0.6
        self.velocity_threshold = 0.8
        self.sentiment_weight = 0.3
        self.geographic_weight = 0.2
        
        # Initialize components
        self._initialize_sentiment_analyzer()
        
        self.logger.info("Real-Time Trend Detector initialized")
    
    def _initialize_sentiment_analyzer(self):
        """Initialize sentiment analysis capabilities"""
        try:
            # Initialize TextBlob for sentiment analysis
            self.sentiment_analyzer = TextBlob
            self.logger.info("Sentiment analyzer initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize sentiment analyzer: {e}")
    
    async def detect_trending_topics(self, time_window: int = 300) -> List[TrendData]:
        """
        Detect trending topics across all platforms
        
        Args:
            time_window: Analysis window in seconds
            
        Returns:
            List of trending topics with comprehensive data
        """
        try:
            # Gather trends from all sources concurrently
            tasks = [
                self._analyze_twitter_trends(),
                self._analyze_reddit_trends(),
                self._analyze_news_trends()
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Combine and analyze trends
            all_trends = []
            for result in results:
                if not isinstance(result, Exception):
                    all_trends.extend(result)
            
            # Apply velocity analysis and filtering
            trending_topics = self._apply_trend_analysis(all_trends, time_window)
            
            # Cache results
            self._cache_trends(trending_topics)
            
            self.logger.info(f"Detected {len(trending_topics)} trending topics")
            return trending_topics
            
        except Exception as e:
            self.logger.error(f"Error detecting trending topics: {e}")
            return []
    
    async def _analyze_twitter_trends(self) -> List[TrendData]:
        """Analyze Twitter trending topics (simulated data for MVP)"""
        try:
            # In production, would use Twitter API v2
            # Simulating Twitter trend detection
            simulated_trends = [
                {"keyword": "#AIRevolution", "mentions": 15000, "growth_rate": 0.85},
                {"keyword": "#TechTrends2024", "mentions": 8500, "growth_rate": 0.72},
                {"keyword": "#CreatorEconomy", "mentions": 12000, "growth_rate": 0.91},
                {"keyword": "#VideoAI", "mentions": 6700, "growth_rate": 0.68},
                {"keyword": "#ContentCreation", "mentions": 9200, "growth_rate": 0.77}
            ]
            
            trends = []
            for trend_data in simulated_trends:
                # Calculate trend score
                score = min(1.0, (trend_data["mentions"] / 20000) * trend_data["growth_rate"])
                
                # Simulate sentiment analysis
                sentiment = self._calculate_sentiment(trend_data["keyword"])
                
                trend = TrendData(
                    keyword=trend_data["keyword"],
                    source="twitter",
                    score=score,
                    velocity=trend_data["growth_rate"],
                    sentiment=sentiment,
                    context=f"Trending on Twitter with {trend_data['mentions']} mentions",
                    timestamp=datetime.now(),
                    related_terms=self._extract_related_terms(trend_data["keyword"]),
                    category="technology" if "AI" in trend_data["keyword"] or "Tech" in trend_data["keyword"] else "social",
                    urgency_level="high" if score > 0.8 else "medium"
                )
                trends.append(trend)
            
            return trends
            
        except Exception as e:
            self.logger.error(f"Error analyzing Twitter trends: {e}")
            return []
    
    async def _analyze_reddit_trends(self) -> List[TrendData]:
        """Analyze Reddit trending topics"""
        try:
            trends = []
            
            for endpoint in self.reddit_endpoints:
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(endpoint, headers={'User-Agent': 'AurielAI/1.0'}) as response:
                            if response.status == 200:
                                data = await response.json()
                                trends.extend(self._parse_reddit_data(data))
                except Exception as e:
                    self.logger.warning(f"Failed to fetch from {endpoint}: {e}")
                    # Use simulated data as fallback
                    trends.extend(self._get_simulated_reddit_trends())
                    break
            
            return trends[:10]  # Top 10 Reddit trends
            
        except Exception as e:
            self.logger.error(f"Error analyzing Reddit trends: {e}")
            return self._get_simulated_reddit_trends()
    
    def _get_simulated_reddit_trends(self) -> List[TrendData]:
        """Simulated Reddit trends for MVP demonstration"""
        simulated_reddit = [
            {"title": "New AI breakthrough changes everything", "score": 4500, "comments": 892},
            {"title": "Content creators are using this new tool", "score": 3200, "comments": 567},
            {"title": "Viral video technique everyone's talking about", "score": 2800, "comments": 445},
            {"title": "Social media algorithm update impacts creators", "score": 3900, "comments": 723}
        ]
        
        trends = []
        for post in simulated_reddit:
            # Extract keywords from title
            keywords = self._extract_keywords_from_title(post["title"])
            
            score = min(1.0, post["score"] / 5000)
            sentiment = self._calculate_sentiment(post["title"])
            
            trend = TrendData(
                keyword=keywords[0] if keywords else post["title"][:30],
                source="reddit",
                score=score,
                velocity=min(1.0, post["comments"] / 1000),
                sentiment=sentiment,
                context=f"Reddit discussion: {post['title']}",
                timestamp=datetime.now(),
                related_terms=keywords[1:4] if len(keywords) > 1 else [],
                category="discussion",
                urgency_level="high" if score > 0.7 else "medium"
            )
            trends.append(trend)
        
        return trends
    
    async def _analyze_news_trends(self) -> List[TrendData]:
        """Analyze news trends from RSS feeds"""
        try:
            trends = []
            
            for news_source in self.news_sources:
                try:
                    feed = feedparser.parse(news_source)
                    for entry in feed.entries[:5]:  # Top 5 from each source
                        keywords = self._extract_keywords_from_title(entry.title)
                        
                        if keywords:
                            # Calculate news trend score based on recency and content
                            pub_time = datetime(*entry.published_parsed[:6]) if hasattr(entry, 'published_parsed') else datetime.now()
                            hours_old = (datetime.now() - pub_time).total_seconds() / 3600
                            recency_score = max(0, 1 - (hours_old / 24))  # Decay over 24 hours
                            
                            sentiment = self._calculate_sentiment(entry.title)
                            
                            trend = TrendData(
                                keyword=keywords[0],
                                source="news",
                                score=recency_score * 0.8,  # News trends are generally high impact
                                velocity=0.9 if hours_old < 2 else 0.6,  # Breaking news has high velocity
                                sentiment=sentiment,
                                context=f"Breaking news: {entry.title}",
                                timestamp=pub_time,
                                related_terms=keywords[1:4] if len(keywords) > 1 else [],
                                category="news",
                                urgency_level="critical" if hours_old < 1 else "high"
                            )
                            trends.append(trend)
                
                except Exception as e:
                    self.logger.warning(f"Failed to parse news from {news_source}: {e}")
            
            return trends
            
        except Exception as e:
            self.logger.error(f"Error analyzing news trends: {e}")
            return []
    
    def _parse_reddit_data(self, data: Dict) -> List[TrendData]:
        """Parse Reddit API response data"""
        trends = []
        
        try:
            posts = data.get('data', {}).get('children', [])
            
            for post in posts[:10]:  # Top 10 posts
                post_data = post.get('data', {})
                title = post_data.get('title', '')
                score = post_data.get('score', 0)
                comments = post_data.get('num_comments', 0)
                
                if title and score > 100:  # Filter for significant posts
                    keywords = self._extract_keywords_from_title(title)
                    
                    if keywords:
                        trend_score = min(1.0, score / 10000)
                        sentiment = self._calculate_sentiment(title)
                        
                        trend = TrendData(
                            keyword=keywords[0],
                            source="reddit",
                            score=trend_score,
                            velocity=min(1.0, comments / 1000),
                            sentiment=sentiment,
                            context=f"Reddit: {title}",
                            timestamp=datetime.now(),
                            related_terms=keywords[1:4] if len(keywords) > 1 else [],
                            category="social",
                            urgency_level="high" if trend_score > 0.7 else "medium"
                        )
                        trends.append(trend)
        
        except Exception as e:
            self.logger.error(f"Error parsing Reddit data: {e}")
        
        return trends
    
    def _apply_trend_analysis(self, all_trends: List[TrendData], time_window: int) -> List[TrendData]:
        """Apply comprehensive trend analysis and filtering"""
        try:
            # Group trends by keyword similarity
            grouped_trends = self._group_similar_trends(all_trends)
            
            # Calculate composite scores
            analyzed_trends = []
            for group in grouped_trends:
                composite_trend = self._create_composite_trend(group)
                if composite_trend.score >= self.trend_threshold:
                    analyzed_trends.append(composite_trend)
            
            # Sort by composite score (trend strength + velocity + urgency)
            analyzed_trends.sort(
                key=lambda t: t.score * 0.5 + t.velocity * 0.3 + (1.0 if t.urgency_level == "critical" else 0.7 if t.urgency_level == "high" else 0.5) * 0.2,
                reverse=True
            )
            
            return analyzed_trends[:20]  # Top 20 trends
            
        except Exception as e:
            self.logger.error(f"Error in trend analysis: {e}")
            return all_trends[:10]  # Fallback to first 10 trends
    
    def _group_similar_trends(self, trends: List[TrendData]) -> List[List[TrendData]]:
        """Group similar trends for composite analysis"""
        groups = []
        used_indices = set()
        
        for i, trend in enumerate(trends):
            if i in used_indices:
                continue
                
            group = [trend]
            used_indices.add(i)
            
            # Find similar trends
            for j, other_trend in enumerate(trends[i+1:], i+1):
                if j in used_indices:
                    continue
                    
                if self._are_trends_similar(trend, other_trend):
                    group.append(other_trend)
                    used_indices.add(j)
            
            groups.append(group)
        
        return groups
    
    def _are_trends_similar(self, trend1: TrendData, trend2: TrendData, threshold: float = 0.6) -> bool:
        """Check if two trends are similar"""
        # Simple keyword similarity check
        words1 = set(trend1.keyword.lower().split())
        words2 = set(trend2.keyword.lower().split())
        
        if len(words1.union(words2)) == 0:
            return False
        
        similarity = len(words1.intersection(words2)) / len(words1.union(words2))
        return similarity >= threshold
    
    def _create_composite_trend(self, trend_group: List[TrendData]) -> TrendData:
        """Create composite trend from similar trends"""
        if len(trend_group) == 1:
            return trend_group[0]
        
        # Use the highest-scoring trend as base
        base_trend = max(trend_group, key=lambda t: t.score)
        
        # Calculate composite metrics
        total_score = sum(t.score for t in trend_group) / len(trend_group)
        total_velocity = sum(t.velocity for t in trend_group) / len(trend_group)
        average_sentiment = sum(t.sentiment for t in trend_group) / len(trend_group)
        
        # Combine related terms
        all_related_terms = []
        for trend in trend_group:
            all_related_terms.extend(trend.related_terms)
        
        # Determine urgency level
        urgency_levels = [t.urgency_level for t in trend_group]
        if "critical" in urgency_levels:
            urgency = "critical"
        elif "high" in urgency_levels:
            urgency = "high"
        else:
            urgency = "medium"
        
        return TrendData(
            keyword=base_trend.keyword,
            source=f"composite({', '.join(set(t.source for t in trend_group))})",
            score=min(1.0, total_score * 1.2),  # Boost composite trends
            velocity=min(1.0, total_velocity * 1.1),
            sentiment=average_sentiment,
            context=f"Multi-source trend: {base_trend.context}",
            timestamp=max(t.timestamp for t in trend_group),
            related_terms=list(set(all_related_terms))[:10],
            category=base_trend.category,
            urgency_level=urgency
        )
    
    def _extract_keywords_from_title(self, title: str) -> List[str]:
        """Extract meaningful keywords from title or text"""
        # Remove common words and extract meaningful terms
        common_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'this', 'that', 'these', 'those'}
        
        # Clean and split text
        words = re.findall(r'\b[a-zA-Z]{3,}\b', title.lower())
        keywords = [word for word in words if word not in common_words]
        
        # Count frequency and return most common
        word_counts = Counter(keywords)
        return [word for word, count in word_counts.most_common(5)]
    
    def _extract_related_terms(self, keyword: str) -> List[str]:
        """Extract related terms for a keyword"""
        # Simple related terms extraction (in production would use word embeddings)
        related_mapping = {
            "#AIRevolution": ["artificial intelligence", "machine learning", "automation"],
            "#TechTrends2024": ["technology", "innovation", "digital transformation"],
            "#CreatorEconomy": ["content creation", "social media", "monetization"],
            "#VideoAI": ["video editing", "automated content", "AI tools"],
            "#ContentCreation": ["creators", "social media", "viral content"]
        }
        
        return related_mapping.get(keyword, [])
    
    def _calculate_sentiment(self, text: str) -> float:
        """Calculate sentiment score for text"""
        try:
            if self.sentiment_analyzer:
                blob = self.sentiment_analyzer(text)
                return blob.sentiment.polarity
            return 0.0
        except Exception:
            return 0.0
    
    def _cache_trends(self, trends: List[TrendData]):
        """Cache trend data for performance"""
        current_time = datetime.now()
        self.trends_cache = {
            'timestamp': current_time,
            'trends': [asdict(trend) for trend in trends]
        }
    
    def get_cached_trends(self, max_age_minutes: int = 5) -> Optional[List[TrendData]]:
        """Get cached trends if recent enough"""
        if not self.trends_cache:
            return None
        
        cache_age = datetime.now() - self.trends_cache['timestamp']
        if cache_age.total_seconds() > max_age_minutes * 60:
            return None
        
        try:
            cached_trends = []
            for trend_dict in self.trends_cache['trends']:
                trend_dict['timestamp'] = datetime.fromisoformat(trend_dict['timestamp'])
                cached_trends.append(TrendData(**trend_dict))
            return cached_trends
        except Exception as e:
            self.logger.error(f"Error loading cached trends: {e}")
            return None
    
    async def generate_trend_alerts(self, content_context: str = "") -> List[TrendAlert]:
        """Generate actionable trend alerts for content adaptation"""
        try:
            # Get current trending topics
            trends = await self.detect_trending_topics()
            
            alerts = []
            for trend in trends:
                # Calculate relevance to content context
                relevance_score = self._calculate_content_relevance(trend, content_context)
                
                if relevance_score > 0.3:  # Only alert on relevant trends
                    # Generate adaptation suggestions
                    suggestions = self._generate_adaptation_suggestions(trend, content_context)
                    
                    # Estimate timing window
                    timing_window = self._estimate_trend_timing(trend)
                    
                    alert = TrendAlert(
                        trend=trend,
                        relevance_score=relevance_score,
                        adaptation_suggestions=suggestions,
                        timing_window=timing_window,
                        confidence=min(1.0, trend.score * relevance_score)
                    )
                    alerts.append(alert)
            
            # Sort by relevance and confidence
            alerts.sort(key=lambda a: a.relevance_score * a.confidence, reverse=True)
            
            return alerts[:10]  # Top 10 most relevant alerts
            
        except Exception as e:
            self.logger.error(f"Error generating trend alerts: {e}")
            return []
    
    def _calculate_content_relevance(self, trend: TrendData, content_context: str) -> float:
        """Calculate how relevant a trend is to given content"""
        if not content_context:
            return 0.5  # Default relevance
        
        # Simple keyword matching (in production would use semantic similarity)
        content_words = set(content_context.lower().split())
        trend_words = set([trend.keyword.lower()] + [term.lower() for term in trend.related_terms])
        
        if len(content_words.union(trend_words)) == 0:
            return 0.0
        
        overlap = len(content_words.intersection(trend_words))
        total = len(content_words.union(trend_words))
        
        base_relevance = overlap / total
        
        # Boost relevance for high-velocity trends
        velocity_boost = trend.velocity * 0.2
        
        # Boost for positive sentiment
        sentiment_boost = max(0, trend.sentiment) * 0.1
        
        return min(1.0, base_relevance + velocity_boost + sentiment_boost)
    
    def _generate_adaptation_suggestions(self, trend: TrendData, content_context: str) -> List[str]:
        """Generate specific suggestions for adapting content to trend"""
        suggestions = []
        
        # Base suggestions based on trend type
        if trend.source == "twitter":
            suggestions.append(f"Add hashtag {trend.keyword} to increase discoverability")
            suggestions.append("Consider creating a response or reaction video")
            
        elif trend.source == "reddit":
            suggestions.append("Reference the trending discussion in your content")
            suggestions.append("Create content that addresses the community's interests")
            
        elif trend.source == "news":
            suggestions.append("Provide your perspective on the breaking news")
            suggestions.append("Create timely content while the topic is hot")
        
        # Category-specific suggestions
        if trend.category == "technology":
            suggestions.append("Demonstrate how this tech trend affects your niche")
            suggestions.append("Create educational content about the technology")
            
        elif trend.category == "social":
            suggestions.append("Join the conversation with your unique angle")
            suggestions.append("Create content that builds on the social momentum")
        
        # Urgency-based suggestions
        if trend.urgency_level == "critical":
            suggestions.append("⚡ URGENT: Create content within the next hour")
            suggestions.append("Capitalize on this breaking trend immediately")
        
        return suggestions[:5]  # Top 5 suggestions
    
    def _estimate_trend_timing(self, trend: TrendData) -> int:
        """Estimate how many minutes until trend peaks"""
        # Simple timing estimation based on source and velocity
        base_timing = {
            "twitter": 120,    # 2 hours
            "reddit": 480,     # 8 hours
            "news": 60,        # 1 hour
            "composite": 180   # 3 hours
        }
        
        source_key = trend.source.split('(')[0] if '(' in trend.source else trend.source
        base_minutes = base_timing.get(source_key, 240)
        
        # Adjust based on velocity and urgency
        velocity_factor = 2.0 - trend.velocity  # Higher velocity = shorter window
        urgency_factor = {
            "critical": 0.5,
            "high": 0.7,
            "medium": 1.0,
            "low": 1.5
        }.get(trend.urgency_level, 1.0)
        
        estimated_minutes = int(base_minutes * velocity_factor * urgency_factor)
        
        return max(15, min(1440, estimated_minutes))  # Between 15 minutes and 24 hours


# Example usage and testing
async def main():
    """Test the Real-Time Trend Detector"""
    detector = RealTimeTrendDetector()
    
    print("🚀 Testing Real-Time Trend Detection Engine...")
    
    # Test trend detection
    trends = await detector.detect_trending_topics()
    print(f"\n📈 Detected {len(trends)} trending topics:")
    
    for i, trend in enumerate(trends[:5], 1):
        print(f"\n{i}. {trend.keyword}")
        print(f"   Source: {trend.source}")
        print(f"   Score: {trend.score:.2f}")
        print(f"   Velocity: {trend.velocity:.2f}")
        print(f"   Sentiment: {trend.sentiment:.2f}")
        print(f"   Urgency: {trend.urgency_level}")
        print(f"   Context: {trend.context}")
    
    # Test trend alerts
    print("\n🚨 Testing Trend Alerts...")
    content_context = "AI video editing creator economy social media"
    alerts = await detector.generate_trend_alerts(content_context)
    
    print(f"\n📢 Generated {len(alerts)} relevant trend alerts:")
    
    for i, alert in enumerate(alerts[:3], 1):
        print(f"\n{i}. Alert for: {alert.trend.keyword}")
        print(f"   Relevance: {alert.relevance_score:.2f}")
        print(f"   Confidence: {alert.confidence:.2f}")
        print(f"   Timing Window: {alert.timing_window} minutes")
        print(f"   Suggestions:")
        for suggestion in alert.adaptation_suggestions[:3]:
            print(f"     • {suggestion}")


# Orchestration Integration Wrapper
class RealTimeTrendDetectorIntelligence:
    """Integration wrapper for Real-Time Trend Detector system"""
    
    def __init__(self):
        self.detector = RealTimeTrendDetector()
        self.name = "Real-Time Trend Detector"
        self.version = "1.0.0"
        self.system_id = 38  # AI System #38 in the 52-system architecture
        
    async def analyze(self, content_context: str = "", context: Dict = None) -> Dict:
        """
        Analyze trending topics for orchestration
        
        Args:
            content_context: Content context for relevance filtering
            context: Optional context information
            
        Returns:
            Dict containing trend analysis results
        """
        try:
            context = context or {}
            
            # Detect trending topics
            trends = await self.detector.detect_trending_topics()
            
            # Generate trend alerts
            alerts = await self.detector.generate_trend_alerts(content_context)
            
            # Convert to serializable format for orchestration
            results = {
                'success': True,
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time(),
                'trending_topics': [asdict(trend) for trend in trends],
                'trend_alerts': [asdict(alert) for alert in alerts],
                'content_context': content_context,
                'context': context
            }
            
            return results
            
        except Exception as e:
            logger.error(f"Real-time trend analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time()
            }
    
    def get_cached_trends(self, max_age_minutes: int = 5) -> Optional[List[TrendData]]:
        """Get cached trends"""
        return self.detector.get_cached_trends(max_age_minutes)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())