"""
Breaking News Integration Opportunities System
Part of Checkpoint 7.3: Real-Time Trend Surfing System

Intelligent system to identify and capitalize on breaking news opportunities
for immediate content adaptation and viral potential maximization.
"""

import logging
import asyncio
import json
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, asdict
from enum import Enum
from collections import defaultdict, Counter
import hashlib

# News processing libraries
import feedparser
from textblob import TextBlob


class NewsCategory(Enum):
    """Breaking news categories"""
    TECHNOLOGY = "technology"
    BUSINESS = "business"
    ENTERTAINMENT = "entertainment"
    SPORTS = "sports"
    POLITICS = "politics"
    SCIENCE = "science"
    HEALTH = "health"
    SOCIAL = "social"
    CULTURE = "culture"
    BREAKING = "breaking"


class OpportunityType(Enum):
    """Types of news integration opportunities"""
    IMMEDIATE_REACTION = "immediate_reaction"
    EXPERT_COMMENTARY = "expert_commentary"
    EDUCATIONAL_BREAKDOWN = "educational_breakdown"
    PERSONAL_CONNECTION = "personal_connection"
    INDUSTRY_IMPACT = "industry_impact"
    TREND_PREDICTION = "trend_prediction"
    BEHIND_SCENES = "behind_scenes"
    COMPARISON_ANALYSIS = "comparison_analysis"
    FUTURE_IMPLICATIONS = "future_implications"
    CONTRARIAN_PERSPECTIVE = "contrarian_perspective"


@dataclass
class BreakingNews:
    """Breaking news item structure"""
    news_id: str
    headline: str
    summary: str
    source: str
    published_time: datetime
    category: NewsCategory
    keywords: List[str]
    sentiment: float
    urgency_score: float  # 0-1
    viral_potential: float  # 0-1
    geographic_relevance: List[str]
    related_entities: List[str]
    trending_score: float
    impact_assessment: Dict[str, float]


@dataclass
class ContentOpportunity:
    """Content creation opportunity from breaking news"""
    opportunity_id: str
    news_item: BreakingNews
    opportunity_type: OpportunityType
    title_suggestion: str
    content_angle: str
    target_platforms: List[str]
    estimated_engagement: float
    creation_urgency: int  # minutes
    content_format: str
    key_talking_points: List[str]
    hashtag_suggestions: List[str]
    visual_suggestions: List[str]
    timing_window: int  # minutes until opportunity expires
    competition_level: str  # low, medium, high
    success_probability: float


@dataclass
class NewsAlert:
    """Real-time news alert for content creators"""
    alert_id: str
    breaking_news: BreakingNews
    opportunities: List[ContentOpportunity]
    recommended_action: str
    priority_level: str  # low, medium, high, critical
    time_to_act: int  # minutes
    potential_reach_boost: float
    risk_assessment: Dict[str, float]


class BreakingNewsIntegrator:
    """
    Breaking News Integration Opportunities System
    
    Key Features:
    - Real-time breaking news monitoring
    - Intelligent opportunity identification
    - Content angle generation
    - Urgency scoring and timing optimization
    - Platform-specific recommendations
    - Risk assessment and brand safety
    - Competitive landscape analysis
    - Success probability prediction
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # News sources configuration
        self.news_sources = {
            'general': [
                'http://feeds.bbci.co.uk/news/rss.xml',
                'http://rss.cnn.com/rss/edition.rss',
                'https://feeds.reuters.com/reuters/topNews',
                'https://feeds.npr.org/1001/rss.xml'
            ],
            'technology': [
                'https://feeds.feedburner.com/TechCrunch',
                'https://rss.cnn.com/rss/edition_technology.rss',
                'https://feeds.reuters.com/reuters/technologyNews'
            ],
            'business': [
                'https://feeds.reuters.com/reuters/businessNews',
                'https://rss.cnn.com/rss/edition_business.rss'
            ],
            'entertainment': [
                'https://feeds.reuters.com/reuters/entertainment',
                'https://rss.cnn.com/rss/edition_entertainment.rss'
            ]
        }
        
        # Opportunity scoring weights
        self.scoring_weights = {
            'recency': 0.25,
            'viral_potential': 0.20,
            'audience_alignment': 0.20,
            'uniqueness': 0.15,
            'timing_advantage': 0.10,
            'brand_safety': 0.10
        }
        
        # Platform-specific optimization
        self.platform_formats = {
            'tiktok': {
                'optimal_formats': ['quick_reaction', 'explainer', 'behind_scenes'],
                'max_length': 60,
                'key_moments': [3, 7, 15],
                'trending_hashtags': True
            },
            'instagram': {
                'optimal_formats': ['story_series', 'carousel', 'reel'],
                'max_length': 90,
                'key_moments': [5, 15, 30],
                'visual_focus': True
            },
            'youtube': {
                'optimal_formats': ['breaking_analysis', 'deep_dive', 'reaction'],
                'max_length': 600,
                'key_moments': [30, 120, 300],
                'seo_important': True
            },
            'twitter': {
                'optimal_formats': ['thread', 'quick_take', 'live_updates'],
                'max_length': 280,
                'key_moments': [1, 3, 5],
                'real_time': True
            }
        }
        
        # Risk assessment categories
        self.risk_categories = {
            'brand_safety': ['controversial', 'political', 'sensitive'],
            'legal_risk': ['ongoing_litigation', 'unverified_claims'],
            'timing_risk': ['developing_story', 'incomplete_information'],
            'competition_risk': ['highly_covered', 'saturated_topic']
        }
        
        self.logger.info("Breaking News Integrator initialized")
    
    async def monitor_breaking_news(self, categories: List[str] = None) -> List[BreakingNews]:
        """
        Monitor breaking news across multiple sources
        
        Args:
            categories: News categories to monitor (default: all)
            
        Returns:
            List of breaking news items
        """
        try:
            if categories is None:
                categories = ['general', 'technology', 'business', 'entertainment']
            
            all_news = []
            
            # Fetch news from all sources concurrently
            tasks = []
            for category in categories:
                if category in self.news_sources:
                    for source_url in self.news_sources[category]:
                        tasks.append(self._fetch_news_from_source(source_url, category))
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for result in results:
                if not isinstance(result, Exception) and result:
                    all_news.extend(result)
            
            # Filter for breaking news (within last 2 hours)
            breaking_news = self._filter_breaking_news(all_news)
            
            # Score and rank news items
            scored_news = []
            for news_item in breaking_news:
                news_item.urgency_score = self._calculate_urgency_score(news_item)
                news_item.viral_potential = self._calculate_viral_potential(news_item)
                news_item.trending_score = news_item.urgency_score * news_item.viral_potential
                scored_news.append(news_item)
            
            # Sort by trending score
            scored_news.sort(key=lambda x: x.trending_score, reverse=True)
            
            self.logger.info(f"Found {len(scored_news)} breaking news items")
            return scored_news[:20]  # Top 20 breaking news items
            
        except Exception as e:
            self.logger.error(f"Error monitoring breaking news: {e}")
            return []
    
    async def identify_content_opportunities(
        self, 
        breaking_news: List[BreakingNews],
        creator_profile: Dict[str, Any] = None
    ) -> List[ContentOpportunity]:
        """
        Identify content creation opportunities from breaking news
        
        Args:
            breaking_news: List of breaking news items
            creator_profile: Content creator profile and preferences
            
        Returns:
            List of ranked content opportunities
        """
        try:
            opportunities = []
            
            for news_item in breaking_news:
                # Generate opportunities for each news item
                news_opportunities = self._generate_opportunities_for_news(news_item, creator_profile)
                opportunities.extend(news_opportunities)
            
            # Score and filter opportunities
            scored_opportunities = []
            for opp in opportunities:
                opp.estimated_engagement = self._estimate_engagement_potential(opp, creator_profile)
                opp.success_probability = self._calculate_success_probability(opp, creator_profile)
                
                # Only include high-potential opportunities
                if opp.estimated_engagement > 0.3 and opp.success_probability > 0.4:
                    scored_opportunities.append(opp)
            
            # Sort by potential impact
            scored_opportunities.sort(
                key=lambda x: x.estimated_engagement * x.success_probability * (2.0 if x.competition_level == 'low' else 1.0),
                reverse=True
            )
            
            self.logger.info(f"Identified {len(scored_opportunities)} content opportunities")
            return scored_opportunities[:15]  # Top 15 opportunities
            
        except Exception as e:
            self.logger.error(f"Error identifying opportunities: {e}")
            return []
    
    async def generate_news_alerts(
        self, 
        creator_profile: Dict[str, Any] = None,
        alert_threshold: float = 0.6
    ) -> List[NewsAlert]:
        """
        Generate actionable news alerts for content creators
        
        Args:
            creator_profile: Creator profile for personalization
            alert_threshold: Minimum threshold for alert generation
            
        Returns:
            List of prioritized news alerts
        """
        try:
            # Monitor breaking news
            breaking_news = await self.monitor_breaking_news()
            
            if not breaking_news:
                return []
            
            # Identify opportunities
            opportunities = await self.identify_content_opportunities(breaking_news, creator_profile)
            
            alerts = []
            
            # Group opportunities by news item
            news_opportunities = defaultdict(list)
            for opp in opportunities:
                news_opportunities[opp.news_item.news_id].append(opp)
            
            for news_id, opps in news_opportunities.items():
                if not opps:
                    continue
                
                news_item = opps[0].news_item  # Get news item from first opportunity
                
                # Calculate overall alert score
                alert_score = max(opp.estimated_engagement * opp.success_probability for opp in opps)
                
                if alert_score >= alert_threshold:
                    alert = self._create_news_alert(news_item, opps, creator_profile)
                    alerts.append(alert)
            
            # Sort alerts by priority and potential impact
            priority_scores = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}
            alerts.sort(
                key=lambda a: priority_scores.get(a.priority_level, 1) * a.potential_reach_boost,
                reverse=True
            )
            
            self.logger.info(f"Generated {len(alerts)} news alerts")
            return alerts[:10]  # Top 10 alerts
            
        except Exception as e:
            self.logger.error(f"Error generating news alerts: {e}")
            return []
    
    async def _fetch_news_from_source(self, source_url: str, category: str) -> List[BreakingNews]:
        """Fetch and parse news from a specific source"""
        try:
            feed = feedparser.parse(source_url)
            news_items = []
            
            for entry in feed.entries[:10]:  # Top 10 items per source
                try:
                    # Parse published time
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                        pub_time = datetime(*entry.published_parsed[:6])
                    else:
                        pub_time = datetime.now()
                    
                    # Extract text content
                    title = entry.get('title', '')
                    summary = entry.get('summary', '')
                    
                    # Generate news item
                    news_item = BreakingNews(
                        news_id=self._generate_news_id(title, pub_time),
                        headline=title,
                        summary=summary,
                        source=feed.feed.get('title', source_url),
                        published_time=pub_time,
                        category=NewsCategory(category) if category in [c.value for c in NewsCategory] else NewsCategory.BREAKING,
                        keywords=self._extract_keywords(title + ' ' + summary),
                        sentiment=self._analyze_sentiment(title + ' ' + summary),
                        urgency_score=0.0,  # Will be calculated later
                        viral_potential=0.0,  # Will be calculated later
                        geographic_relevance=[],
                        related_entities=self._extract_entities(title + ' ' + summary),
                        trending_score=0.0,
                        impact_assessment={}
                    )
                    
                    news_items.append(news_item)
                    
                except Exception as e:
                    self.logger.warning(f"Error parsing news entry: {e}")
                    continue
            
            return news_items
            
        except Exception as e:
            self.logger.error(f"Error fetching news from {source_url}: {e}")
            return []
    
    def _filter_breaking_news(self, all_news: List[BreakingNews]) -> List[BreakingNews]:
        """Filter for truly breaking news (recent and significant)"""
        now = datetime.now()
        breaking_threshold = timedelta(hours=3)  # Consider news breaking if within 3 hours
        
        breaking_news = []
        
        for news_item in all_news:
            time_diff = now - news_item.published_time
            
            # Must be recent
            if time_diff <= breaking_threshold:
                # Check for breaking news indicators
                breaking_indicators = ['breaking', 'urgent', 'alert', 'developing', 'just in', 'update']
                headline_lower = news_item.headline.lower()
                
                is_breaking = any(indicator in headline_lower for indicator in breaking_indicators)
                
                # Also consider very recent news as potentially breaking
                if time_diff <= timedelta(minutes=30):
                    is_breaking = True
                
                if is_breaking:
                    breaking_news.append(news_item)
        
        return breaking_news
    
    def _calculate_urgency_score(self, news_item: BreakingNews) -> float:
        """Calculate urgency score for news item"""
        now = datetime.now()
        time_diff = now - news_item.published_time
        
        # Recency score (decays over time)
        hours_old = time_diff.total_seconds() / 3600
        recency_score = max(0, 1 - (hours_old / 6))  # Decays over 6 hours
        
        # Breaking news indicators
        breaking_words = ['breaking', 'urgent', 'alert', 'developing', 'exclusive', 'just in']
        headline_lower = news_item.headline.lower()
        breaking_score = sum(0.2 for word in breaking_words if word in headline_lower)
        
        # Sentiment intensity (absolute value)
        sentiment_intensity = abs(news_item.sentiment)
        
        # Keyword importance
        important_keywords = ['death', 'crisis', 'breakthrough', 'record', 'first', 'launch', 'resign', 'acquire']
        keyword_score = sum(0.1 for keyword in important_keywords if any(keyword in kw.lower() for kw in news_item.keywords))
        
        urgency = min(1.0, recency_score * 0.4 + breaking_score * 0.3 + sentiment_intensity * 0.2 + keyword_score * 0.1)
        
        return urgency
    
    def _calculate_viral_potential(self, news_item: BreakingNews) -> float:
        """Calculate viral potential for news item"""
        viral_factors = {}
        
        # Emotional impact (higher absolute sentiment = more viral)
        viral_factors['emotional_impact'] = abs(news_item.sentiment)
        
        # Controversial/polarizing content tends to go viral
        polarizing_keywords = ['controversy', 'scandal', 'debate', 'conflict', 'dispute']
        viral_factors['controversy'] = min(1.0, sum(0.3 for keyword in polarizing_keywords if any(keyword in kw.lower() for kw in news_item.keywords)))
        
        # Celebrity/public figure involvement
        celebrity_keywords = ['celebrity', 'star', 'famous', 'ceo', 'president', 'leader']
        viral_factors['celebrity'] = min(1.0, sum(0.2 for keyword in celebrity_keywords if any(keyword in kw.lower() for kw in news_item.keywords)))
        
        # Unexpected/surprising news
        surprise_keywords = ['unexpected', 'surprising', 'shock', 'stunning', 'bizarre']
        viral_factors['surprise'] = min(1.0, sum(0.25 for keyword in surprise_keywords if any(keyword in kw.lower() for kw in news_item.keywords)))
        
        # Visual/shareable content potential
        visual_keywords = ['video', 'photo', 'image', 'footage', 'watch']
        viral_factors['visual'] = min(1.0, sum(0.2 for keyword in visual_keywords if any(keyword in kw.lower() for kw in news_item.keywords)))
        
        # Calculate weighted viral potential
        weights = {'emotional_impact': 0.3, 'controversy': 0.25, 'celebrity': 0.2, 'surprise': 0.15, 'visual': 0.1}
        viral_potential = sum(viral_factors.get(factor, 0) * weight for factor, weight in weights.items())
        
        return min(1.0, viral_potential)
    
    def _generate_opportunities_for_news(
        self, 
        news_item: BreakingNews,
        creator_profile: Dict[str, Any] = None
    ) -> List[ContentOpportunity]:
        """Generate content opportunities for a specific news item"""
        opportunities = []
        
        # Determine relevant opportunity types based on news and creator profile
        relevant_types = self._determine_relevant_opportunity_types(news_item, creator_profile)
        
        for opp_type in relevant_types:
            opportunity = self._create_opportunity(news_item, opp_type, creator_profile)
            if opportunity:
                opportunities.append(opportunity)
        
        return opportunities
    
    def _determine_relevant_opportunity_types(
        self, 
        news_item: BreakingNews,
        creator_profile: Dict[str, Any] = None
    ) -> List[OpportunityType]:
        """Determine which opportunity types are relevant for the news item"""
        relevant_types = []
        
        # Always relevant for breaking news
        relevant_types.append(OpportunityType.IMMEDIATE_REACTION)
        
        # Category-specific opportunities
        if news_item.category == NewsCategory.TECHNOLOGY:
            relevant_types.extend([
                OpportunityType.EDUCATIONAL_BREAKDOWN,
                OpportunityType.INDUSTRY_IMPACT,
                OpportunityType.TREND_PREDICTION
            ])
        elif news_item.category == NewsCategory.BUSINESS:
            relevant_types.extend([
                OpportunityType.INDUSTRY_IMPACT,
                OpportunityType.FUTURE_IMPLICATIONS,
                OpportunityType.EXPERT_COMMENTARY
            ])
        elif news_item.category == NewsCategory.ENTERTAINMENT:
            relevant_types.extend([
                OpportunityType.PERSONAL_CONNECTION,
                OpportunityType.BEHIND_SCENES,
                OpportunityType.COMPARISON_ANALYSIS
            ])
        
        # Creator profile-based filtering
        if creator_profile:
            creator_expertise = creator_profile.get('expertise', [])
            creator_style = creator_profile.get('content_style', 'general')
            
            # Filter based on expertise
            if 'technology' in creator_expertise and news_item.category == NewsCategory.TECHNOLOGY:
                relevant_types.append(OpportunityType.EXPERT_COMMENTARY)
            
            if creator_style == 'contrarian':
                relevant_types.append(OpportunityType.CONTRARIAN_PERSPECTIVE)
        
        # High sentiment news gets personal connection opportunities
        if abs(news_item.sentiment) > 0.5:
            relevant_types.append(OpportunityType.PERSONAL_CONNECTION)
        
        return list(set(relevant_types))[:5]  # Max 5 opportunity types per news item
    
    def _create_opportunity(
        self, 
        news_item: BreakingNews,
        opportunity_type: OpportunityType,
        creator_profile: Dict[str, Any] = None
    ) -> Optional[ContentOpportunity]:
        """Create specific content opportunity"""
        try:
            # Generate title and angle based on opportunity type
            title_angle = self._generate_title_and_angle(news_item, opportunity_type)
            if not title_angle:
                return None
            
            title_suggestion, content_angle = title_angle
            
            # Determine target platforms
            target_platforms = self._determine_target_platforms(opportunity_type, creator_profile)
            
            # Calculate timing
            creation_urgency = self._calculate_creation_urgency(news_item, opportunity_type)
            timing_window = self._calculate_timing_window(news_item, opportunity_type)
            
            # Generate content format
            content_format = self._determine_content_format(opportunity_type, target_platforms)
            
            # Generate talking points
            talking_points = self._generate_talking_points(news_item, opportunity_type)
            
            # Generate hashtags
            hashtag_suggestions = self._generate_hashtag_suggestions(news_item, opportunity_type)
            
            # Generate visual suggestions
            visual_suggestions = self._generate_visual_suggestions(news_item, opportunity_type)
            
            # Assess competition
            competition_level = self._assess_competition_level(news_item, opportunity_type)
            
            opportunity = ContentOpportunity(
                opportunity_id=f"{news_item.news_id}_{opportunity_type.value}",
                news_item=news_item,
                opportunity_type=opportunity_type,
                title_suggestion=title_suggestion,
                content_angle=content_angle,
                target_platforms=target_platforms,
                estimated_engagement=0.0,  # Will be calculated later
                creation_urgency=creation_urgency,
                content_format=content_format,
                key_talking_points=talking_points,
                hashtag_suggestions=hashtag_suggestions,
                visual_suggestions=visual_suggestions,
                timing_window=timing_window,
                competition_level=competition_level,
                success_probability=0.0  # Will be calculated later
            )
            
            return opportunity
            
        except Exception as e:
            self.logger.error(f"Error creating opportunity: {e}")
            return None
    
    def _generate_title_and_angle(
        self, 
        news_item: BreakingNews,
        opportunity_type: OpportunityType
    ) -> Optional[Tuple[str, str]]:
        """Generate title and content angle for opportunity"""
        headline = news_item.headline
        
        templates = {
            OpportunityType.IMMEDIATE_REACTION: (
                f"BREAKING: My reaction to {headline[:50]}...",
                "Share your immediate thoughts and reactions to this breaking news"
            ),
            OpportunityType.EXPERT_COMMENTARY: (
                f"Expert Analysis: What {headline[:50]}... means for you",
                "Provide expert insight and analysis on the implications"
            ),
            OpportunityType.EDUCATIONAL_BREAKDOWN: (
                f"Explained: Everything you need to know about {headline[:40]}...",
                "Break down the complex aspects in easy-to-understand terms"
            ),
            OpportunityType.PERSONAL_CONNECTION: (
                f"How {headline[:50]}... personally affects me (and you)",
                "Connect the news to personal experiences and audience's lives"
            ),
            OpportunityType.INDUSTRY_IMPACT: (
                f"Industry Impact: How {headline[:40]}... will change everything",
                "Analyze the broader industry implications and future changes"
            ),
            OpportunityType.TREND_PREDICTION: (
                f"Predicting what comes next after {headline[:40]}...",
                "Make predictions about future developments and trends"
            ),
            OpportunityType.BEHIND_SCENES: (
                f"What they're NOT telling you about {headline[:40]}...",
                "Reveal behind-the-scenes insights or lesser-known facts"
            ),
            OpportunityType.COMPARISON_ANALYSIS: (
                f"Comparing {headline[:40]}... to similar past events",
                "Draw comparisons to historical or similar events"
            ),
            OpportunityType.FUTURE_IMPLICATIONS: (
                f"The long-term impact of {headline[:40]}... on our future",
                "Explore long-term consequences and future implications"
            ),
            OpportunityType.CONTRARIAN_PERSPECTIVE: (
                f"Unpopular opinion: Why {headline[:40]}... isn't what it seems",
                "Present a contrarian or alternative viewpoint"
            )
        }
        
        return templates.get(opportunity_type)
    
    def _determine_target_platforms(
        self, 
        opportunity_type: OpportunityType,
        creator_profile: Dict[str, Any] = None
    ) -> List[str]:
        """Determine optimal platforms for opportunity type"""
        platform_preferences = {
            OpportunityType.IMMEDIATE_REACTION: ['twitter', 'tiktok', 'instagram'],
            OpportunityType.EXPERT_COMMENTARY: ['youtube', 'instagram', 'twitter'],
            OpportunityType.EDUCATIONAL_BREAKDOWN: ['youtube', 'instagram', 'tiktok'],
            OpportunityType.PERSONAL_CONNECTION: ['instagram', 'tiktok', 'youtube'],
            OpportunityType.INDUSTRY_IMPACT: ['youtube', 'twitter', 'instagram'],
            OpportunityType.TREND_PREDICTION: ['twitter', 'youtube', 'instagram'],
            OpportunityType.BEHIND_SCENES: ['youtube', 'instagram'],
            OpportunityType.COMPARISON_ANALYSIS: ['youtube', 'tiktok'],
            OpportunityType.FUTURE_IMPLICATIONS: ['youtube', 'twitter'],
            OpportunityType.CONTRARIAN_PERSPECTIVE: ['twitter', 'youtube', 'tiktok']
        }
        
        base_platforms = platform_preferences.get(opportunity_type, ['all'])
        
        # Filter based on creator profile
        if creator_profile and 'preferred_platforms' in creator_profile:
            preferred = creator_profile['preferred_platforms']
            base_platforms = [p for p in base_platforms if p in preferred or p == 'all']
        
        return base_platforms[:3]  # Max 3 platforms
    
    def _calculate_creation_urgency(
        self, 
        news_item: BreakingNews,
        opportunity_type: OpportunityType
    ) -> int:
        """Calculate creation urgency in minutes"""
        base_urgency = {
            OpportunityType.IMMEDIATE_REACTION: 15,
            OpportunityType.EXPERT_COMMENTARY: 60,
            OpportunityType.EDUCATIONAL_BREAKDOWN: 120,
            OpportunityType.PERSONAL_CONNECTION: 90,
            OpportunityType.INDUSTRY_IMPACT: 180,
            OpportunityType.TREND_PREDICTION: 240,
            OpportunityType.BEHIND_SCENES: 360,
            OpportunityType.COMPARISON_ANALYSIS: 480,
            OpportunityType.FUTURE_IMPLICATIONS: 720,
            OpportunityType.CONTRARIAN_PERSPECTIVE: 120
        }
        
        base_minutes = base_urgency.get(opportunity_type, 120)
        
        # Adjust based on news urgency
        urgency_factor = news_item.urgency_score
        adjusted_minutes = int(base_minutes * (2.0 - urgency_factor))
        
        return max(10, min(1440, adjusted_minutes))  # Between 10 minutes and 24 hours
    
    def _calculate_timing_window(
        self, 
        news_item: BreakingNews,
        opportunity_type: OpportunityType
    ) -> int:
        """Calculate timing window in minutes until opportunity expires"""
        window_multipliers = {
            OpportunityType.IMMEDIATE_REACTION: 2,
            OpportunityType.EXPERT_COMMENTARY: 6,
            OpportunityType.EDUCATIONAL_BREAKDOWN: 12,
            OpportunityType.PERSONAL_CONNECTION: 8,
            OpportunityType.INDUSTRY_IMPACT: 24,
            OpportunityType.TREND_PREDICTION: 48,
            OpportunityType.BEHIND_SCENES: 72,
            OpportunityType.COMPARISON_ANALYSIS: 96,
            OpportunityType.FUTURE_IMPLICATIONS: 168,
            OpportunityType.CONTRARIAN_PERSPECTIVE: 36
        }
        
        base_hours = window_multipliers.get(opportunity_type, 24)
        
        # Adjust based on viral potential
        viral_factor = news_item.viral_potential
        adjusted_hours = base_hours * (1.0 + viral_factor)
        
        return int(adjusted_hours * 60)  # Convert to minutes
    
    def _determine_content_format(
        self, 
        opportunity_type: OpportunityType,
        target_platforms: List[str]
    ) -> str:
        """Determine optimal content format"""
        format_mapping = {
            OpportunityType.IMMEDIATE_REACTION: 'quick_video',
            OpportunityType.EXPERT_COMMENTARY: 'talking_head',
            OpportunityType.EDUCATIONAL_BREAKDOWN: 'explainer_video',
            OpportunityType.PERSONAL_CONNECTION: 'vlog_style',
            OpportunityType.INDUSTRY_IMPACT: 'presentation',
            OpportunityType.TREND_PREDICTION: 'analysis_video',
            OpportunityType.BEHIND_SCENES: 'documentary_style',
            OpportunityType.COMPARISON_ANALYSIS: 'split_screen',
            OpportunityType.FUTURE_IMPLICATIONS: 'thought_piece',
            OpportunityType.CONTRARIAN_PERSPECTIVE: 'debate_style'
        }
        
        base_format = format_mapping.get(opportunity_type, 'standard_video')
        
        # Adjust for platform preferences
        if 'tiktok' in target_platforms:
            return f"{base_format}_short"
        elif 'youtube' in target_platforms:
            return f"{base_format}_long"
        else:
            return base_format
    
    def _generate_talking_points(
        self, 
        news_item: BreakingNews,
        opportunity_type: OpportunityType
    ) -> List[str]:
        """Generate key talking points for content"""
        base_points = [
            f"Breaking news: {news_item.headline}",
            "What this means for you",
            "My immediate reaction"
        ]
        
        # Add opportunity-specific points
        if opportunity_type == OpportunityType.EXPERT_COMMENTARY:
            base_points.extend([
                "Industry expert analysis",
                "Hidden implications",
                "What to watch for next"
            ])
        elif opportunity_type == OpportunityType.EDUCATIONAL_BREAKDOWN:
            base_points.extend([
                "Context and background",
                "Key facts explained",
                "Why this matters"
            ])
        elif opportunity_type == OpportunityType.FUTURE_IMPLICATIONS:
            base_points.extend([
                "Long-term consequences",
                "Potential outcomes",
                "How to prepare"
            ])
        
        return base_points[:5]  # Max 5 talking points
    
    def _generate_hashtag_suggestions(
        self, 
        news_item: BreakingNews,
        opportunity_type: OpportunityType
    ) -> List[str]:
        """Generate relevant hashtag suggestions"""
        hashtags = ['#BreakingNews', '#NewsUpdate']
        
        # Add keywords from news
        for keyword in news_item.keywords[:3]:
            hashtag = f"#{keyword.replace(' ', '').title()}"
            if len(hashtag) <= 20:  # Reasonable hashtag length
                hashtags.append(hashtag)
        
        # Add opportunity-specific hashtags
        if opportunity_type == OpportunityType.IMMEDIATE_REACTION:
            hashtags.extend(['#Reaction', '#MyTake', '#Breaking'])
        elif opportunity_type == OpportunityType.EXPERT_COMMENTARY:
            hashtags.extend(['#Analysis', '#Expert', '#Insights'])
        elif opportunity_type == OpportunityType.EDUCATIONAL_BREAKDOWN:
            hashtags.extend(['#Explained', '#Education', '#BreakingItDown'])
        
        return hashtags[:8]  # Max 8 hashtags
    
    def _generate_visual_suggestions(
        self, 
        news_item: BreakingNews,
        opportunity_type: OpportunityType
    ) -> List[str]:
        """Generate visual content suggestions"""
        suggestions = [
            "Text overlay with breaking news headline",
            "Split screen with news footage and reaction",
            "Timeline graphic showing key events"
        ]
        
        # Add opportunity-specific suggestions
        if opportunity_type == OpportunityType.EDUCATIONAL_BREAKDOWN:
            suggestions.extend([
                "Infographic explaining key concepts",
                "Before/after comparison visuals"
            ])
        elif opportunity_type == OpportunityType.COMPARISON_ANALYSIS:
            suggestions.extend([
                "Side-by-side comparison charts",
                "Historical timeline graphics"
            ])
        
        return suggestions[:5]  # Max 5 visual suggestions
    
    def _assess_competition_level(
        self, 
        news_item: BreakingNews,
        opportunity_type: OpportunityType
    ) -> str:
        """Assess competition level for the opportunity"""
        # High viral potential = high competition
        if news_item.viral_potential > 0.8:
            return 'high'
        elif news_item.viral_potential > 0.5:
            return 'medium'
        else:
            return 'low'
    
    def _estimate_engagement_potential(
        self, 
        opportunity: ContentOpportunity,
        creator_profile: Dict[str, Any] = None
    ) -> float:
        """Estimate engagement potential for opportunity"""
        factors = {}
        
        # News factors
        factors['news_viral_potential'] = opportunity.news_item.viral_potential
        factors['news_urgency'] = opportunity.news_item.urgency_score
        factors['timing'] = min(1.0, 240 / opportunity.creation_urgency)  # Faster creation = higher potential
        
        # Opportunity factors
        competition_scores = {'low': 0.9, 'medium': 0.6, 'high': 0.3}
        factors['competition'] = competition_scores.get(opportunity.competition_level, 0.6)
        
        # Platform alignment
        platform_count = len(opportunity.target_platforms)
        factors['platform_reach'] = min(1.0, platform_count / 3)
        
        # Calculate weighted engagement potential
        weights = {
            'news_viral_potential': 0.3,
            'news_urgency': 0.25,
            'timing': 0.2,
            'competition': 0.15,
            'platform_reach': 0.1
        }
        
        engagement_potential = sum(
            factors.get(factor, 0.5) * weight 
            for factor, weight in weights.items()
        )
        
        return min(1.0, engagement_potential)
    
    def _calculate_success_probability(
        self, 
        opportunity: ContentOpportunity,
        creator_profile: Dict[str, Any] = None
    ) -> float:
        """Calculate success probability for opportunity"""
        probability_factors = []
        
        # Creator experience and alignment
        if creator_profile:
            experience = creator_profile.get('experience_level', 0.7)
            probability_factors.append(experience)
            
            # Category alignment
            creator_categories = creator_profile.get('content_categories', [])
            news_category = opportunity.news_item.category.value
            
            if news_category in creator_categories:
                probability_factors.append(0.9)
            else:
                probability_factors.append(0.6)
        else:
            probability_factors.extend([0.7, 0.7])  # Default values
        
        # Opportunity factors
        urgency_bonus = min(1.0, 60 / opportunity.creation_urgency)  # Bonus for quick response
        probability_factors.append(urgency_bonus)
        
        # Competition factor
        competition_scores = {'low': 0.8, 'medium': 0.6, 'high': 0.4}
        probability_factors.append(competition_scores.get(opportunity.competition_level, 0.6))
        
        return sum(probability_factors) / len(probability_factors)
    
    def _create_news_alert(
        self, 
        news_item: BreakingNews,
        opportunities: List[ContentOpportunity],
        creator_profile: Dict[str, Any] = None
    ) -> NewsAlert:
        """Create comprehensive news alert"""
        # Select top opportunity
        top_opportunity = max(opportunities, key=lambda x: x.estimated_engagement * x.success_probability)
        
        # Determine priority level
        if news_item.urgency_score > 0.8 and news_item.viral_potential > 0.7:
            priority = 'critical'
        elif news_item.urgency_score > 0.6 or news_item.viral_potential > 0.6:
            priority = 'high'
        elif news_item.urgency_score > 0.4 or news_item.viral_potential > 0.4:
            priority = 'medium'
        else:
            priority = 'low'
        
        # Calculate time to act
        time_to_act = min(opp.creation_urgency for opp in opportunities)
        
        # Calculate potential reach boost
        potential_reach_boost = max(opp.estimated_engagement for opp in opportunities) * 100
        
        # Assess risks
        risk_assessment = self._assess_alert_risks(news_item, opportunities)
        
        # Generate recommended action
        recommended_action = self._generate_recommended_action(news_item, top_opportunity, priority)
        
        return NewsAlert(
            alert_id=f"alert_{news_item.news_id}_{int(datetime.now().timestamp())}",
            breaking_news=news_item,
            opportunities=opportunities,
            recommended_action=recommended_action,
            priority_level=priority,
            time_to_act=time_to_act,
            potential_reach_boost=potential_reach_boost,
            risk_assessment=risk_assessment
        )
    
    def _assess_alert_risks(
        self, 
        news_item: BreakingNews,
        opportunities: List[ContentOpportunity]
    ) -> Dict[str, float]:
        """Assess risks for news alert"""
        risks = {}
        
        # Brand safety risk
        sensitive_keywords = ['controversy', 'scandal', 'death', 'violence', 'political']
        brand_risk = sum(0.2 for keyword in sensitive_keywords if any(keyword in kw.lower() for kw in news_item.keywords))
        risks['brand_safety'] = min(1.0, brand_risk)
        
        # Timing risk (developing story)
        if news_item.urgency_score > 0.8:
            risks['timing'] = 0.7  # High urgency = higher timing risk
        else:
            risks['timing'] = 0.3
        
        # Competition risk
        avg_competition = sum(1.0 if opp.competition_level == 'high' else 0.5 if opp.competition_level == 'medium' else 0.2 for opp in opportunities) / len(opportunities)
        risks['competition'] = avg_competition
        
        # Legal/factual risk
        developing_indicators = ['developing', 'unconfirmed', 'alleged', 'reported']
        legal_risk = sum(0.25 for indicator in developing_indicators if indicator in news_item.headline.lower())
        risks['legal'] = min(1.0, legal_risk)
        
        return risks
    
    def _generate_recommended_action(
        self, 
        news_item: BreakingNews,
        top_opportunity: ContentOpportunity,
        priority: str
    ) -> str:
        """Generate recommended action for alert"""
        if priority == 'critical':
            return f"🚨 CREATE IMMEDIATELY: {top_opportunity.title_suggestion} - Post within {top_opportunity.creation_urgency} minutes for maximum impact"
        elif priority == 'high':
            return f"⚡ HIGH PRIORITY: {top_opportunity.title_suggestion} - Create within {top_opportunity.creation_urgency} minutes"
        elif priority == 'medium':
            return f"📈 GOOD OPPORTUNITY: {top_opportunity.title_suggestion} - Consider creating within {top_opportunity.creation_urgency} minutes"
        else:
            return f"💡 OPTIONAL: {top_opportunity.title_suggestion} - Monitor for increased momentum"
    
    def _generate_news_id(self, title: str, pub_time: datetime) -> str:
        """Generate unique news ID"""
        content = f"{title}_{pub_time.isoformat()}"
        return f"news_{hashlib.md5(content.encode()).hexdigest()[:8]}"
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text"""
        if not text:
            return []
        
        # Simple keyword extraction (in production would use more sophisticated NLP)
        words = re.findall(r'\b[A-Za-z]{3,}\b', text)
        
        # Remove common stop words
        stop_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        keywords = [word.lower() for word in words if word.lower() not in stop_words]
        
        # Return most frequent keywords
        word_counts = Counter(keywords)
        return [word for word, count in word_counts.most_common(10)]
    
    def _extract_entities(self, text: str) -> List[str]:
        """Extract named entities from text (simplified)"""
        entities = []
        
        # Simple patterns for common entities (in production would use NER)
        # Hashtags
        hashtags = re.findall(r'#\w+', text)
        entities.extend(hashtags)
        
        # Mentions
        mentions = re.findall(r'@\w+', text)
        entities.extend(mentions)
        
        # Capitalized words (potential proper nouns)
        proper_nouns = re.findall(r'\b[A-Z][a-z]+\b', text)
        entities.extend(proper_nouns[:5])  # Limit to prevent noise
        
        return list(set(entities))[:10]  # Max 10 entities
    
    def _analyze_sentiment(self, text: str) -> float:
        """Analyze sentiment of text"""
        try:
            if not text:
                return 0.0
            
            blob = TextBlob(text)
            return blob.sentiment.polarity
        except Exception:
            return 0.0


# Example usage and testing
async def main():
    """Test the Breaking News Integrator"""
    integrator = BreakingNewsIntegrator()
    
    print("📰 Testing Breaking News Integrator...")
    
    # Test news monitoring
    print("\n🔍 Monitoring breaking news...")
    breaking_news = await integrator.monitor_breaking_news(['general', 'technology'])
    
    print(f"Found {len(breaking_news)} breaking news items:")
    for i, news in enumerate(breaking_news[:3], 1):
        print(f"\n{i}. {news.headline}")
        print(f"   Source: {news.source}")
        print(f"   Category: {news.category.value}")
        print(f"   Urgency: {news.urgency_score:.2f}")
        print(f"   Viral Potential: {news.viral_potential:.2f}")
        print(f"   Published: {news.published_time.strftime('%H:%M')}")
    
    if breaking_news:
        # Test opportunity identification
        print(f"\n🎯 Identifying content opportunities...")
        creator_profile = {
            'experience_level': 0.8,
            'content_categories': ['technology', 'business'],
            'preferred_platforms': ['youtube', 'tiktok', 'instagram'],
            'content_style': 'educational'
        }
        
        opportunities = await integrator.identify_content_opportunities(breaking_news[:2], creator_profile)
        
        print(f"Identified {len(opportunities)} content opportunities:")
        for i, opp in enumerate(opportunities[:3], 1):
            print(f"\n{i}. {opp.title_suggestion}")
            print(f"   Type: {opp.opportunity_type.value}")
            print(f"   Platforms: {', '.join(opp.target_platforms)}")
            print(f"   Urgency: {opp.creation_urgency} minutes")
            print(f"   Engagement: {opp.estimated_engagement:.2f}")
            print(f"   Success Prob: {opp.success_probability:.2f}")
            print(f"   Competition: {opp.competition_level}")
        
        # Test news alerts
        print(f"\n🚨 Generating news alerts...")
        alerts = await integrator.generate_news_alerts(creator_profile)
        
        print(f"Generated {len(alerts)} news alerts:")
        for i, alert in enumerate(alerts[:2], 1):
            print(f"\n{i}. ALERT - {alert.breaking_news.headline[:60]}...")
            print(f"   Priority: {alert.priority_level.upper()}")
            print(f"   Time to Act: {alert.time_to_act} minutes")
            print(f"   Potential Boost: {alert.potential_reach_boost:.1f}%")
            print(f"   Action: {alert.recommended_action}")
            print(f"   Risks: {alert.risk_assessment}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())