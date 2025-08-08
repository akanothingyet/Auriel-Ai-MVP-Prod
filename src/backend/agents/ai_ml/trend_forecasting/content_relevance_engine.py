"""
Content Relevance Scoring Engine
Part of Checkpoint 7.3: Real-Time Trend Surfing System

Advanced algorithm to automatically score content relevance to trending topics
and generate actionable adaptation suggestions. Competitive advantage over OpusClip.
"""

import logging
import re
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, asdict
from collections import Counter, defaultdict
import json

# NLP libraries for semantic analysis
from textblob import TextBlob
import hashlib


@dataclass
class ContentAnalysis:
    """Content analysis results"""
    content_id: str
    keywords: List[str]
    entities: List[str]
    categories: List[str]
    sentiment: float
    engagement_potential: float
    topics: List[str]
    semantic_features: Dict[str, float]
    metadata: Dict[str, Any]


@dataclass
class RelevanceScore:
    """Relevance scoring results"""
    trend_keyword: str
    content_id: str
    relevance_score: float  # 0-1
    semantic_similarity: float
    topical_alignment: float
    temporal_relevance: float
    engagement_potential: float
    adaptation_opportunities: List[str]
    confidence: float
    reasoning: str


@dataclass
class AdaptationSuggestion:
    """Specific content adaptation suggestion"""
    suggestion_id: str
    type: str  # hashtag, caption, visual, timing, audio
    description: str
    implementation: str
    impact_score: float
    effort_level: str  # low, medium, high
    timing_urgency: int  # minutes
    platform_specific: List[str]


class ContentRelevanceEngine:
    """
    Advanced Content Relevance Scoring Algorithm
    
    Key Features:
    - Multi-dimensional relevance scoring
    - Semantic similarity analysis
    - Topical alignment detection
    - Temporal relevance calculation
    - Engagement potential prediction
    - Automated adaptation suggestions
    - Platform-specific optimization
    - Confidence scoring with reasoning
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Scoring weights for different relevance dimensions
        self.scoring_weights = {
            'semantic_similarity': 0.35,
            'topical_alignment': 0.25,
            'temporal_relevance': 0.20,
            'engagement_potential': 0.15,
            'keyword_match': 0.05
        }
        
        # Content category mappings
        self.category_keywords = {
            'technology': ['ai', 'tech', 'digital', 'software', 'app', 'innovation', 'coding', 'automation'],
            'entertainment': ['movie', 'music', 'celebrity', 'show', 'film', 'entertainment', 'fun', 'comedy'],
            'education': ['tutorial', 'learn', 'how-to', 'guide', 'education', 'teaching', 'tips', 'knowledge'],
            'business': ['business', 'entrepreneur', 'startup', 'money', 'finance', 'marketing', 'success'],
            'lifestyle': ['lifestyle', 'food', 'travel', 'fitness', 'health', 'fashion', 'beauty', 'home'],
            'gaming': ['game', 'gaming', 'esports', 'streamer', 'gameplay', 'twitch', 'console'],
            'social': ['social media', 'viral', 'trend', 'meme', 'community', 'influencer', 'content creator']
        }
        
        # Platform-specific optimization patterns
        self.platform_patterns = {
            'tiktok': {
                'hashtag_limit': 5,
                'trending_formats': ['challenge', 'duet', 'transition', 'dance'],
                'optimal_length': 15,
                'engagement_boosters': ['trending_audio', 'effects', 'captions']
            },
            'instagram': {
                'hashtag_limit': 10,
                'trending_formats': ['reel', 'story', 'carousel'],
                'optimal_length': 30,
                'engagement_boosters': ['location_tag', 'user_tags', 'story_stickers']
            },
            'youtube': {
                'hashtag_limit': 15,
                'trending_formats': ['shorts', 'long-form', 'live'],
                'optimal_length': 60,
                'engagement_boosters': ['thumbnail', 'title_optimization', 'end_screens']
            },
            'twitter': {
                'hashtag_limit': 3,
                'trending_formats': ['video', 'thread', 'reply'],
                'optimal_length': 30,
                'engagement_boosters': ['trending_hashtags', 'mentions', 'retweets']
            }
        }
        
        self.logger.info("Content Relevance Engine initialized")
    
    def analyze_content(self, content_data: Dict[str, Any]) -> ContentAnalysis:
        """
        Comprehensive content analysis
        
        Args:
            content_data: Dictionary containing content information
            
        Returns:
            ContentAnalysis object with extracted features
        """
        try:
            content_id = content_data.get('id', self._generate_content_id())
            
            # Extract text content
            text_content = self._extract_text_content(content_data)
            
            # Analyze keywords
            keywords = self._extract_keywords(text_content)
            
            # Extract entities
            entities = self._extract_entities(text_content)
            
            # Categorize content
            categories = self._categorize_content(text_content, keywords)
            
            # Sentiment analysis
            sentiment = self._analyze_sentiment(text_content)
            
            # Predict engagement potential
            engagement_potential = self._predict_engagement_potential(content_data, keywords, sentiment)
            
            # Extract topics
            topics = self._extract_topics(text_content, keywords)
            
            # Generate semantic features
            semantic_features = self._generate_semantic_features(text_content, keywords, entities)
            
            # Compile metadata
            metadata = self._extract_metadata(content_data)
            
            analysis = ContentAnalysis(
                content_id=content_id,
                keywords=keywords,
                entities=entities,
                categories=categories,
                sentiment=sentiment,
                engagement_potential=engagement_potential,
                topics=topics,
                semantic_features=semantic_features,
                metadata=metadata
            )
            
            self.logger.info(f"Content analysis completed for {content_id}")
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing content: {e}")
            # Return minimal analysis
            return ContentAnalysis(
                content_id=content_data.get('id', 'unknown'),
                keywords=[],
                entities=[],
                categories=[],
                sentiment=0.0,
                engagement_potential=0.5,
                topics=[],
                semantic_features={},
                metadata={}
            )
    
    def calculate_relevance_score(self, content_analysis: ContentAnalysis, trend_data: Dict[str, Any]) -> RelevanceScore:
        """
        Calculate multi-dimensional relevance score between content and trend
        
        Args:
            content_analysis: Analyzed content data
            trend_data: Trending topic information
            
        Returns:
            RelevanceScore with detailed scoring breakdown
        """
        try:
            trend_keyword = trend_data.get('keyword', '')
            
            # Calculate individual relevance dimensions
            semantic_similarity = self._calculate_semantic_similarity(content_analysis, trend_data)
            topical_alignment = self._calculate_topical_alignment(content_analysis, trend_data)
            temporal_relevance = self._calculate_temporal_relevance(content_analysis, trend_data)
            engagement_potential = self._calculate_engagement_potential_score(content_analysis, trend_data)
            keyword_match = self._calculate_keyword_match(content_analysis, trend_data)
            
            # Calculate composite relevance score
            relevance_score = (
                semantic_similarity * self.scoring_weights['semantic_similarity'] +
                topical_alignment * self.scoring_weights['topical_alignment'] +
                temporal_relevance * self.scoring_weights['temporal_relevance'] +
                engagement_potential * self.scoring_weights['engagement_potential'] +
                keyword_match * self.scoring_weights['keyword_match']
            )
            
            # Generate adaptation opportunities
            adaptation_opportunities = self._generate_adaptation_opportunities(
                content_analysis, trend_data, relevance_score
            )
            
            # Calculate confidence score
            confidence = self._calculate_confidence_score(
                semantic_similarity, topical_alignment, temporal_relevance
            )
            
            # Generate reasoning
            reasoning = self._generate_reasoning(
                semantic_similarity, topical_alignment, temporal_relevance,
                engagement_potential, keyword_match, relevance_score
            )
            
            score = RelevanceScore(
                trend_keyword=trend_keyword,
                content_id=content_analysis.content_id,
                relevance_score=min(1.0, max(0.0, relevance_score)),
                semantic_similarity=semantic_similarity,
                topical_alignment=topical_alignment,
                temporal_relevance=temporal_relevance,
                engagement_potential=engagement_potential,
                adaptation_opportunities=adaptation_opportunities,
                confidence=confidence,
                reasoning=reasoning
            )
            
            self.logger.info(f"Relevance score calculated: {relevance_score:.3f} for trend '{trend_keyword}'")
            return score
            
        except Exception as e:
            self.logger.error(f"Error calculating relevance score: {e}")
            return RelevanceScore(
                trend_keyword=trend_data.get('keyword', 'unknown'),
                content_id=content_analysis.content_id,
                relevance_score=0.0,
                semantic_similarity=0.0,
                topical_alignment=0.0,
                temporal_relevance=0.0,
                engagement_potential=0.0,
                adaptation_opportunities=[],
                confidence=0.0,
                reasoning="Error in calculation"
            )
    
    def generate_adaptation_suggestions(
        self, 
        content_analysis: ContentAnalysis, 
        trend_data: Dict[str, Any],
        platform: str = 'all'
    ) -> List[AdaptationSuggestion]:
        """
        Generate specific, actionable adaptation suggestions
        
        Args:
            content_analysis: Analyzed content
            trend_data: Trending topic data
            platform: Target platform for optimization
            
        Returns:
            List of prioritized adaptation suggestions
        """
        try:
            suggestions = []
            trend_keyword = trend_data.get('keyword', '')
            
            # Hashtag suggestions
            hashtag_suggestions = self._generate_hashtag_suggestions(
                content_analysis, trend_data, platform
            )
            suggestions.extend(hashtag_suggestions)
            
            # Caption adaptation suggestions
            caption_suggestions = self._generate_caption_suggestions(
                content_analysis, trend_data, platform
            )
            suggestions.extend(caption_suggestions)
            
            # Visual adaptation suggestions
            visual_suggestions = self._generate_visual_suggestions(
                content_analysis, trend_data, platform
            )
            suggestions.extend(visual_suggestions)
            
            # Timing optimization suggestions
            timing_suggestions = self._generate_timing_suggestions(
                content_analysis, trend_data, platform
            )
            suggestions.extend(timing_suggestions)
            
            # Audio/music suggestions
            audio_suggestions = self._generate_audio_suggestions(
                content_analysis, trend_data, platform
            )
            suggestions.extend(audio_suggestions)
            
            # Sort by impact score and effort level
            suggestions.sort(
                key=lambda s: s.impact_score * (1.5 if s.effort_level == 'low' else 1.0 if s.effort_level == 'medium' else 0.7),
                reverse=True
            )
            
            self.logger.info(f"Generated {len(suggestions)} adaptation suggestions")
            return suggestions[:10]  # Top 10 suggestions
            
        except Exception as e:
            self.logger.error(f"Error generating adaptation suggestions: {e}")
            return []
    
    def _extract_text_content(self, content_data: Dict[str, Any]) -> str:
        """Extract all textual content from content data"""
        text_parts = []
        
        # Extract from various fields
        for field in ['title', 'description', 'caption', 'transcript', 'tags']:
            if field in content_data and content_data[field]:
                text_parts.append(str(content_data[field]))
        
        return ' '.join(text_parts).strip()
    
    def _extract_keywords(self, text: str, max_keywords: int = 20) -> List[str]:
        """Extract meaningful keywords from text"""
        if not text:
            return []
        
        # Clean text and extract words
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                     'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 
                     'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
                     'this', 'that', 'these', 'those', 'you', 'your', 'can', 'get', 'make'}
        
        filtered_words = [word for word in words if word not in stop_words and len(word) > 2]
        
        # Count frequency and return most common
        word_counts = Counter(filtered_words)
        return [word for word, count in word_counts.most_common(max_keywords)]
    
    def _extract_entities(self, text: str) -> List[str]:
        """Extract named entities from text (simplified)"""
        entities = []
        
        # Simple pattern matching for common entities
        # In production, would use spaCy or similar NER
        
        # URLs
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        entities.extend(re.findall(url_pattern, text))
        
        # Mentions
        mention_pattern = r'@[A-Za-z0-9_]+'
        entities.extend(re.findall(mention_pattern, text))
        
        # Hashtags
        hashtag_pattern = r'#[A-Za-z0-9_]+'
        entities.extend(re.findall(hashtag_pattern, text))
        
        return list(set(entities))[:10]  # Unique entities, max 10
    
    def _categorize_content(self, text: str, keywords: List[str]) -> List[str]:
        """Categorize content based on keywords and content"""
        categories = []
        text_lower = text.lower()
        keywords_lower = [kw.lower() for kw in keywords]
        
        for category, category_keywords in self.category_keywords.items():
            category_score = 0
            
            # Check text content
            for keyword in category_keywords:
                if keyword in text_lower:
                    category_score += 1
            
            # Check extracted keywords
            for keyword in keywords_lower:
                if keyword in category_keywords:
                    category_score += 2  # Higher weight for extracted keywords
            
            if category_score > 0:
                categories.append(category)
        
        return categories or ['general']
    
    def _analyze_sentiment(self, text: str) -> float:
        """Analyze sentiment of text content"""
        try:
            if not text:
                return 0.0
            
            blob = TextBlob(text)
            return blob.sentiment.polarity
        except Exception:
            return 0.0
    
    def _predict_engagement_potential(
        self, 
        content_data: Dict[str, Any], 
        keywords: List[str], 
        sentiment: float
    ) -> float:
        """Predict engagement potential based on various factors"""
        engagement_score = 0.5  # Base score
        
        # Positive sentiment boost
        engagement_score += max(0, sentiment) * 0.2
        
        # High-engagement keywords
        engagement_keywords = ['viral', 'trending', 'challenge', 'reaction', 'tutorial', 'tips', 'hack']
        for keyword in keywords:
            if keyword.lower() in engagement_keywords:
                engagement_score += 0.1
        
        # Content length optimization
        text_length = len(self._extract_text_content(content_data))
        if 50 <= text_length <= 200:  # Optimal length range
            engagement_score += 0.1
        
        # Visual content boost
        if content_data.get('has_video', False) or content_data.get('has_images', False):
            engagement_score += 0.15
        
        return min(1.0, max(0.0, engagement_score))
    
    def _extract_topics(self, text: str, keywords: List[str]) -> List[str]:
        """Extract high-level topics from content"""
        topics = []
        
        # Topic clustering based on keywords (simplified)
        topic_mapping = {
            'technology': ['ai', 'tech', 'digital', 'app', 'software', 'code'],
            'creativity': ['art', 'design', 'creative', 'music', 'video', 'photo'],
            'education': ['learn', 'tutorial', 'how', 'guide', 'tip', 'teach'],
            'entertainment': ['fun', 'funny', 'comedy', 'meme', 'viral', 'challenge'],
            'business': ['business', 'money', 'success', 'entrepreneur', 'marketing'],
            'lifestyle': ['life', 'daily', 'routine', 'health', 'fitness', 'food']
        }
        
        for topic, topic_words in topic_mapping.items():
            score = sum(1 for keyword in keywords if keyword.lower() in topic_words)
            if score > 0:
                topics.append(topic)
        
        return topics or ['general']
    
    def _generate_semantic_features(
        self, 
        text: str, 
        keywords: List[str], 
        entities: List[str]
    ) -> Dict[str, float]:
        """Generate semantic feature vector for content"""
        features = {}
        
        # Basic text statistics
        features['text_length'] = len(text)
        features['word_count'] = len(text.split())
        features['unique_words'] = len(set(text.lower().split()))
        features['keyword_density'] = len(keywords) / max(1, len(text.split()))
        features['entity_density'] = len(entities) / max(1, len(text.split()))
        
        # Content complexity
        features['avg_word_length'] = sum(len(word) for word in text.split()) / max(1, len(text.split()))
        features['question_marks'] = text.count('?') / max(1, len(text))
        features['exclamation_marks'] = text.count('!') / max(1, len(text))
        
        # Normalize features
        for key, value in features.items():
            features[key] = min(1.0, max(0.0, value / 100))  # Simple normalization
        
        return features
    
    def _extract_metadata(self, content_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract relevant metadata from content"""
        metadata = {}
        
        # Extract standard metadata fields
        for field in ['duration', 'platform', 'upload_date', 'view_count', 'like_count', 
                     'comment_count', 'share_count', 'aspect_ratio']:
            if field in content_data:
                metadata[field] = content_data[field]
        
        return metadata
    
    def _calculate_semantic_similarity(self, content_analysis: ContentAnalysis, trend_data: Dict[str, Any]) -> float:
        """Calculate semantic similarity between content and trend"""
        trend_keyword = trend_data.get('keyword', '').lower()
        trend_terms = trend_data.get('related_terms', [])
        
        # Simple word overlap similarity (in production would use embeddings)
        content_words = set([kw.lower() for kw in content_analysis.keywords])
        trend_words = set([trend_keyword] + [term.lower() for term in trend_terms])
        
        if not trend_words:
            return 0.0
        
        intersection = len(content_words.intersection(trend_words))
        union = len(content_words.union(trend_words))
        
        jaccard_similarity = intersection / max(1, union)
        
        # Boost for exact keyword matches
        exact_match_boost = 0.3 if trend_keyword in content_words else 0.0
        
        return min(1.0, jaccard_similarity + exact_match_boost)
    
    def _calculate_topical_alignment(self, content_analysis: ContentAnalysis, trend_data: Dict[str, Any]) -> float:
        """Calculate topical alignment between content and trend"""
        trend_category = trend_data.get('category', '')
        content_categories = content_analysis.categories
        
        if not trend_category or not content_categories:
            return 0.5  # Neutral alignment
        
        # Direct category match
        if trend_category in content_categories:
            return 1.0
        
        # Related category scoring
        category_relationships = {
            'technology': ['business', 'education'],
            'entertainment': ['social', 'lifestyle'],
            'education': ['business', 'technology'],
            'social': ['entertainment', 'lifestyle']
        }
        
        related_categories = category_relationships.get(trend_category, [])
        for category in content_categories:
            if category in related_categories:
                return 0.7
        
        return 0.3  # Some alignment but not strong
    
    def _calculate_temporal_relevance(self, content_analysis: ContentAnalysis, trend_data: Dict[str, Any]) -> float:
        """Calculate temporal relevance of content to trend timing"""
        trend_timestamp = trend_data.get('timestamp')
        content_metadata = content_analysis.metadata
        
        if not trend_timestamp:
            return 0.7  # Default relevance
        
        # Calculate time difference
        now = datetime.now()
        if isinstance(trend_timestamp, str):
            trend_time = datetime.fromisoformat(trend_timestamp.replace('Z', '+00:00'))
        else:
            trend_time = trend_timestamp
        
        time_diff_hours = abs((now - trend_time).total_seconds() / 3600)
        
        # Relevance decays over time
        if time_diff_hours < 1:
            return 1.0  # Perfect timing
        elif time_diff_hours < 6:
            return 0.9  # Very good timing
        elif time_diff_hours < 24:
            return 0.7  # Good timing
        elif time_diff_hours < 72:
            return 0.5  # Moderate timing
        else:
            return 0.3  # Poor timing
    
    def _calculate_engagement_potential_score(self, content_analysis: ContentAnalysis, trend_data: Dict[str, Any]) -> float:
        """Calculate potential engagement boost from trend alignment"""
        base_engagement = content_analysis.engagement_potential
        trend_score = trend_data.get('score', 0.5)
        trend_velocity = trend_data.get('velocity', 0.5)
        
        # Trend strength multiplier
        trend_multiplier = (trend_score * 0.6 + trend_velocity * 0.4)
        
        # Sentiment alignment
        content_sentiment = content_analysis.sentiment
        trend_sentiment = trend_data.get('sentiment', 0.0)
        sentiment_alignment = 1.0 - abs(content_sentiment - trend_sentiment) / 2.0
        
        engagement_score = base_engagement * trend_multiplier * sentiment_alignment
        
        return min(1.0, max(0.0, engagement_score))
    
    def _calculate_keyword_match(self, content_analysis: ContentAnalysis, trend_data: Dict[str, Any]) -> float:
        """Calculate direct keyword matching score"""
        trend_keyword = trend_data.get('keyword', '').lower()
        content_keywords = [kw.lower() for kw in content_analysis.keywords]
        
        if trend_keyword in content_keywords:
            return 1.0
        
        # Partial matches
        trend_words = trend_keyword.split()
        match_score = 0.0
        
        for trend_word in trend_words:
            for content_word in content_keywords:
                if trend_word in content_word or content_word in trend_word:
                    match_score += 0.5 / len(trend_words)
        
        return min(1.0, match_score)
    
    def _generate_adaptation_opportunities(
        self, 
        content_analysis: ContentAnalysis, 
        trend_data: Dict[str, Any],
        relevance_score: float
    ) -> List[str]:
        """Generate high-level adaptation opportunities"""
        opportunities = []
        trend_keyword = trend_data.get('keyword', '')
        
        if relevance_score > 0.7:
            opportunities.append(f"HIGH RELEVANCE: Integrate {trend_keyword} directly into content")
        elif relevance_score > 0.5:
            opportunities.append(f"MODERATE RELEVANCE: Reference {trend_keyword} in caption or description")
        elif relevance_score > 0.3:
            opportunities.append(f"LOW RELEVANCE: Use {trend_keyword} as context or inspiration")
        
        # Category-specific opportunities
        trend_category = trend_data.get('category', '')
        if trend_category == 'news':
            opportunities.append("Create timely response or commentary")
        elif trend_category == 'social':
            opportunities.append("Join the conversation with your unique perspective")
        elif trend_category == 'technology':
            opportunities.append("Explain or demonstrate the technology")
        
        return opportunities[:5]
    
    def _calculate_confidence_score(self, semantic_sim: float, topical_align: float, temporal_rel: float) -> float:
        """Calculate confidence in the relevance scoring"""
        # Higher confidence when multiple dimensions align
        high_scores = sum(1 for score in [semantic_sim, topical_align, temporal_rel] if score > 0.7)
        medium_scores = sum(1 for score in [semantic_sim, topical_align, temporal_rel] if 0.4 <= score <= 0.7)
        
        if high_scores >= 2:
            return 0.9
        elif high_scores == 1 and medium_scores >= 1:
            return 0.7
        elif medium_scores >= 2:
            return 0.6
        else:
            return 0.4
    
    def _generate_reasoning(
        self, 
        semantic_sim: float, 
        topical_align: float, 
        temporal_rel: float,
        engagement_pot: float, 
        keyword_match: float, 
        overall_score: float
    ) -> str:
        """Generate human-readable reasoning for the score"""
        reasoning_parts = []
        
        if semantic_sim > 0.7:
            reasoning_parts.append("Strong semantic similarity")
        elif semantic_sim > 0.4:
            reasoning_parts.append("Moderate semantic similarity")
        
        if topical_align > 0.7:
            reasoning_parts.append("Excellent topical alignment")
        elif topical_align > 0.4:
            reasoning_parts.append("Good topical alignment")
        
        if temporal_rel > 0.8:
            reasoning_parts.append("Perfect timing window")
        elif temporal_rel > 0.6:
            reasoning_parts.append("Good timing window")
        
        if engagement_pot > 0.7:
            reasoning_parts.append("High engagement potential")
        
        if keyword_match > 0.8:
            reasoning_parts.append("Direct keyword match")
        
        if overall_score > 0.8:
            conclusion = "HIGHLY RECOMMENDED for trend adaptation"
        elif overall_score > 0.6:
            conclusion = "RECOMMENDED with modifications"
        elif overall_score > 0.4:
            conclusion = "CONSIDER with significant adaptation"
        else:
            conclusion = "LOW PRIORITY for this trend"
        
        reasoning = ". ".join(reasoning_parts)
        if reasoning:
            reasoning += f". {conclusion}"
        else:
            reasoning = conclusion
        
        return reasoning
    
    def _generate_hashtag_suggestions(
        self, 
        content_analysis: ContentAnalysis, 
        trend_data: Dict[str, Any],
        platform: str
    ) -> List[AdaptationSuggestion]:
        """Generate hashtag adaptation suggestions"""
        suggestions = []
        trend_keyword = trend_data.get('keyword', '')
        
        if not trend_keyword:
            return suggestions
        
        # Platform-specific hashtag limits
        hashtag_limit = self.platform_patterns.get(platform, {}).get('hashtag_limit', 5)
        
        # Primary trend hashtag
        if trend_keyword.startswith('#'):
            primary_hashtag = trend_keyword
        else:
            primary_hashtag = f"#{trend_keyword.replace(' ', '').replace('#', '')}"
        
        suggestion = AdaptationSuggestion(
            suggestion_id=f"hashtag_primary_{content_analysis.content_id}",
            type="hashtag",
            description=f"Add trending hashtag {primary_hashtag}",
            implementation=f"Include {primary_hashtag} in your hashtag list",
            impact_score=0.8,
            effort_level="low",
            timing_urgency=30,
            platform_specific=[platform] if platform != 'all' else ['tiktok', 'instagram', 'twitter']
        )
        suggestions.append(suggestion)
        
        # Related hashtags
        related_terms = trend_data.get('related_terms', [])[:3]
        for term in related_terms:
            related_hashtag = f"#{term.replace(' ', '').replace('#', '')}"
            suggestion = AdaptationSuggestion(
                suggestion_id=f"hashtag_related_{content_analysis.content_id}_{term}",
                type="hashtag",
                description=f"Add related hashtag {related_hashtag}",
                implementation=f"Include {related_hashtag} to increase discoverability",
                impact_score=0.6,
                effort_level="low",
                timing_urgency=60,
                platform_specific=[platform] if platform != 'all' else ['tiktok', 'instagram', 'twitter']
            )
            suggestions.append(suggestion)
        
        return suggestions[:hashtag_limit]
    
    def _generate_caption_suggestions(
        self, 
        content_analysis: ContentAnalysis, 
        trend_data: Dict[str, Any],
        platform: str
    ) -> List[AdaptationSuggestion]:
        """Generate caption adaptation suggestions"""
        suggestions = []
        trend_keyword = trend_data.get('keyword', '')
        
        # Opening hook suggestion
        suggestion = AdaptationSuggestion(
            suggestion_id=f"caption_hook_{content_analysis.content_id}",
            type="caption",
            description=f"Start with trending topic: '{trend_keyword}'",
            implementation=f"Begin caption with: 'With all the buzz around {trend_keyword}...' or 'Jumping on the {trend_keyword} trend because...'",
            impact_score=0.75,
            effort_level="low",
            timing_urgency=45,
            platform_specific=[platform] if platform != 'all' else ['all']
        )
        suggestions.append(suggestion)
        
        # Context integration suggestion
        if trend_data.get('category') == 'news':
            suggestion = AdaptationSuggestion(
                suggestion_id=f"caption_news_{content_analysis.content_id}",
                type="caption",
                description="Add your perspective on the news",
                implementation="Include your unique take or how it relates to your content niche",
                impact_score=0.7,
                effort_level="medium",
                timing_urgency=15,
                platform_specific=[platform] if platform != 'all' else ['all']
            )
            suggestions.append(suggestion)
        
        return suggestions
    
    def _generate_visual_suggestions(
        self, 
        content_analysis: ContentAnalysis, 
        trend_data: Dict[str, Any],
        platform: str
    ) -> List[AdaptationSuggestion]:
        """Generate visual adaptation suggestions"""
        suggestions = []
        
        # Text overlay suggestion
        suggestion = AdaptationSuggestion(
            suggestion_id=f"visual_overlay_{content_analysis.content_id}",
            type="visual",
            description="Add trending topic text overlay",
            implementation=f"Add text overlay mentioning {trend_data.get('keyword', '')} in the first 3 seconds",
            impact_score=0.65,
            effort_level="medium",
            timing_urgency=90,
            platform_specific=[platform] if platform != 'all' else ['tiktok', 'instagram', 'youtube']
        )
        suggestions.append(suggestion)
        
        return suggestions
    
    def _generate_timing_suggestions(
        self, 
        content_analysis: ContentAnalysis, 
        trend_data: Dict[str, Any],
        platform: str
    ) -> List[AdaptationSuggestion]:
        """Generate timing optimization suggestions"""
        suggestions = []
        
        urgency_level = trend_data.get('urgency_level', 'medium')
        
        if urgency_level == 'critical':
            suggestion = AdaptationSuggestion(
                suggestion_id=f"timing_urgent_{content_analysis.content_id}",
                type="timing",
                description="URGENT: Post immediately while trend is breaking",
                implementation="Publish within the next 30 minutes to maximize trend benefit",
                impact_score=0.9,
                effort_level="low",
                timing_urgency=30,
                platform_specific=[platform] if platform != 'all' else ['all']
            )
            suggestions.append(suggestion)
        
        return suggestions
    
    def _generate_audio_suggestions(
        self, 
        content_analysis: ContentAnalysis, 
        trend_data: Dict[str, Any],
        platform: str
    ) -> List[AdaptationSuggestion]:
        """Generate audio/music adaptation suggestions"""
        suggestions = []
        
        if platform in ['tiktok', 'instagram']:
            suggestion = AdaptationSuggestion(
                suggestion_id=f"audio_trending_{content_analysis.content_id}",
                type="audio",
                description="Use trending audio if available",
                implementation="Check if there's trending audio related to this topic and consider using it",
                impact_score=0.7,
                effort_level="medium",
                timing_urgency=120,
                platform_specific=[platform]
            )
            suggestions.append(suggestion)
        
        return suggestions
    
    def _generate_content_id(self) -> str:
        """Generate unique content ID"""
        timestamp = str(int(datetime.now().timestamp()))
        return f"content_{timestamp}_{hash(timestamp) % 10000}"


# Example usage and testing
def main():
    """Test the Content Relevance Engine"""
    engine = ContentRelevanceEngine()
    
    print("🎯 Testing Content Relevance Scoring Engine...")
    
    # Test content analysis
    sample_content = {
        'id': 'test_content_001',
        'title': 'AI Video Editing Tutorial',
        'description': 'Learn how to use AI tools for creating viral social media content',
        'tags': ['AI', 'video editing', 'tutorial', 'social media'],
        'has_video': True,
        'duration': 45
    }
    
    analysis = engine.analyze_content(sample_content)
    print(f"\n📊 Content Analysis for '{sample_content['title']}':")
    print(f"Keywords: {analysis.keywords[:5]}")
    print(f"Categories: {analysis.categories}")
    print(f"Sentiment: {analysis.sentiment:.2f}")
    print(f"Engagement Potential: {analysis.engagement_potential:.2f}")
    print(f"Topics: {analysis.topics}")
    
    # Test relevance scoring
    sample_trend = {
        'keyword': '#AIRevolution',
        'source': 'twitter',
        'score': 0.85,
        'velocity': 0.72,
        'sentiment': 0.3,
        'timestamp': datetime.now(),
        'related_terms': ['artificial intelligence', 'automation', 'technology'],
        'category': 'technology',
        'urgency_level': 'high'
    }
    
    relevance_score = engine.calculate_relevance_score(analysis, sample_trend)
    print(f"\n🎯 Relevance Score for trend '{sample_trend['keyword']}':")
    print(f"Overall Relevance: {relevance_score.relevance_score:.3f}")
    print(f"Semantic Similarity: {relevance_score.semantic_similarity:.3f}")
    print(f"Topical Alignment: {relevance_score.topical_alignment:.3f}")
    print(f"Temporal Relevance: {relevance_score.temporal_relevance:.3f}")
    print(f"Confidence: {relevance_score.confidence:.3f}")
    print(f"Reasoning: {relevance_score.reasoning}")
    
    # Test adaptation suggestions
    suggestions = engine.generate_adaptation_suggestions(analysis, sample_trend, 'tiktok')
    print(f"\n💡 Adaptation Suggestions ({len(suggestions)}):")
    for i, suggestion in enumerate(suggestions[:3], 1):
        print(f"\n{i}. {suggestion.description}")
        print(f"   Type: {suggestion.type}")
        print(f"   Impact: {suggestion.impact_score:.2f}")
        print(f"   Effort: {suggestion.effort_level}")
        print(f"   Urgency: {suggestion.timing_urgency} minutes")
        print(f"   Implementation: {suggestion.implementation}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()