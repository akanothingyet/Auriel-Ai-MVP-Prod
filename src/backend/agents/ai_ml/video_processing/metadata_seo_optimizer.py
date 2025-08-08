"""
Metadata and SEO Optimization Engine
===================================

Advanced metadata preservation and SEO optimization system:
- Intelligent metadata extraction and preservation
- Platform-specific SEO optimization
- Keyword analysis and trend integration
- Automated tag generation and hashtag optimization
- Content classification and categorization
- Performance prediction based on metadata

Features:
- AI-powered keyword extraction
- Trending hashtag integration
- Platform-specific optimization
- Content quality scoring
- SEO performance prediction
- Metadata validation and enrichment
"""

import asyncio
import logging
import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
from pathlib import Path
import hashlib
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.tag import pos_tag
from nltk.chunk import ne_chunk
import requests
from textblob import TextBlob
import yake

logger = logging.getLogger(__name__)

# Download required NLTK data
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('averaged_perceptron_tagger', quiet=True)
    nltk.download('maxent_ne_chunker', quiet=True)
    nltk.download('words', quiet=True)
except:
    logger.warning("Failed to download NLTK data")


@dataclass
class VideoMetadata:
    """Comprehensive video metadata."""
    # Basic metadata
    title: str
    description: str
    duration: float
    resolution: Tuple[int, int]
    fps: float
    file_size: int
    format: str
    codec: str
    
    # Content metadata
    language: str = "en"
    category: Optional[str] = None
    genre: Optional[str] = None
    mood: Optional[str] = None
    topics: List[str] = field(default_factory=list)
    entities: List[str] = field(default_factory=list)
    
    # Technical metadata
    created_at: Optional[datetime] = None
    modified_at: Optional[datetime] = None
    camera_info: Optional[Dict[str, Any]] = None
    location: Optional[Dict[str, Any]] = None
    
    # AI-generated metadata
    ai_tags: List[str] = field(default_factory=list)
    content_warnings: List[str] = field(default_factory=list)
    accessibility_features: List[str] = field(default_factory=list)
    
    # Custom metadata
    custom_fields: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SEOOptimization:
    """SEO optimization results."""
    optimized_title: str
    optimized_description: str
    keywords: List[str]
    hashtags: List[str]
    tags: List[str]
    category: str
    thumbnail_suggestions: List[str] = field(default_factory=list)
    posting_time_suggestions: List[datetime] = field(default_factory=list)
    platform_specific: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    seo_score: float = 0.0
    predicted_performance: Dict[str, float] = field(default_factory=dict)


@dataclass
class TrendAnalysis:
    """Trending topics and hashtags analysis."""
    trending_hashtags: List[Tuple[str, float]]  # (hashtag, trend_score)
    trending_keywords: List[Tuple[str, float]]  # (keyword, trend_score)
    seasonal_trends: List[str]
    competitor_hashtags: List[str]
    niche_opportunities: List[str]
    trend_momentum: float  # Overall trend momentum score
    updated_at: datetime = field(default_factory=datetime.now)


class MetadataSEOOptimizer:
    """
    Advanced metadata preservation and SEO optimization engine.
    
    Features:
    - AI-powered metadata extraction
    - Platform-specific SEO optimization
    - Trend analysis and integration
    - Performance prediction
    - Content classification
    """
    
    def __init__(self, 
                 working_directory: Optional[str] = None,
                 enable_trend_analysis: bool = True):
        """Initialize metadata and SEO optimizer."""
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "metadata_seo"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (self.working_dir / "cache").mkdir(exist_ok=True)
        (self.working_dir / "trends").mkdir(exist_ok=True)
        
        self.enable_trend_analysis = enable_trend_analysis
        
        # Initialize NLP components
        try:
            self.stop_words = set(stopwords.words('english'))
        except:
            self.stop_words = set()
            
        # Keyword extractor
        self.kw_extractor = yake.KeywordExtractor(
            lan="en",
            n=3,  # n-grams up to 3 words
            dedupLim=0.7,
            top=20
        )
        
        # Trend cache
        self.trend_cache: Dict[str, TrendAnalysis] = {}
        self.trend_cache_ttl = timedelta(hours=1)
        
        # Platform-specific configurations
        self.platform_configs = self._initialize_platform_configs()
        
        logger.info("Metadata SEO Optimizer initialized")
        
    def _initialize_platform_configs(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific SEO configurations."""
        return {
            'tiktok': {
                'title_max_length': 150,
                'description_max_length': 2200,
                'hashtag_limit': 100,  # Character limit, not count
                'optimal_hashtags': 3-5,
                'trending_weight': 0.8,
                'engagement_keywords': ['viral', 'trend', 'fyp', 'discover'],
                'avoid_keywords': ['subscribe', 'like', 'follow'],
                'optimal_posting_times': [(18, 22), (6, 10)],  # Hours in day
            },
            'youtube': {
                'title_max_length': 100,
                'description_max_length': 5000,
                'tag_limit': 500,  # Characters
                'optimal_tags': 10-15,
                'trending_weight': 0.6,
                'engagement_keywords': ['tutorial', 'review', 'how to', 'guide'],
                'avoid_keywords': [],
                'optimal_posting_times': [(14, 16), (20, 22)],
            },
            'instagram': {
                'title_max_length': 125,
                'description_max_length': 2200,
                'hashtag_limit': 30,
                'optimal_hashtags': 5-10,
                'trending_weight': 0.7,
                'engagement_keywords': ['aesthetic', 'lifestyle', 'inspiration'],
                'avoid_keywords': ['link in bio'],
                'optimal_posting_times': [(11, 13), (17, 19)],
            },
            'twitter': {
                'title_max_length': 280,
                'description_max_length': 0,  # No separate description
                'hashtag_limit': 2,  # Optimal number of hashtags
                'optimal_hashtags': 1-2,
                'trending_weight': 0.9,
                'engagement_keywords': ['breaking', 'thread', 'update'],
                'avoid_keywords': [],
                'optimal_posting_times': [(12, 15), (17, 18)],
            },
            'linkedin': {
                'title_max_length': 150,
                'description_max_length': 3000,
                'hashtag_limit': 5,
                'optimal_hashtags': 3-5,
                'trending_weight': 0.4,
                'engagement_keywords': ['professional', 'insights', 'industry', 'career'],
                'avoid_keywords': ['viral', 'trending', 'fyp'],
                'optimal_posting_times': [(8, 10), (12, 14), (17, 18)],
            }
        }
        
    async def extract_and_optimize_metadata(self, 
                                          video_path: str,
                                          base_metadata: Optional[VideoMetadata] = None,
                                          target_platforms: List[str] = None) -> Tuple[VideoMetadata, Dict[str, SEOOptimization]]:
        """
        Extract and optimize metadata for video.
        
        Args:
            video_path: Path to video file
            base_metadata: Optional base metadata
            target_platforms: List of target platforms
            
        Returns:
            Tuple of (enhanced_metadata, platform_optimizations)
        """
        logger.info(f"Starting metadata extraction and SEO optimization for {video_path}")
        
        # Extract comprehensive metadata
        if not base_metadata:
            metadata = await self._extract_video_metadata(video_path)
        else:
            metadata = base_metadata
            
        # Enhance metadata with AI analysis
        metadata = await self._enhance_metadata_with_ai(metadata, video_path)
        
        # Get trend analysis
        trend_analysis = await self._get_trend_analysis()
        
        # Generate platform-specific optimizations
        if not target_platforms:
            target_platforms = list(self.platform_configs.keys())
            
        platform_optimizations = {}
        for platform in target_platforms:
            optimization = await self._optimize_for_platform(
                metadata, platform, trend_analysis
            )
            platform_optimizations[platform] = optimization
            
        logger.info(f"Metadata optimization completed for {len(target_platforms)} platforms")
        return metadata, platform_optimizations
        
    async def _extract_video_metadata(self, video_path: str) -> VideoMetadata:
        """Extract basic video metadata."""
        try:
            import ffmpeg
            
            # Get video properties
            probe = ffmpeg.probe(video_path)
            video_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'video'), None)
            audio_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'audio'), None)
            
            # Extract basic information
            metadata = VideoMetadata(
                title=Path(video_path).stem,
                description="",
                duration=float(probe['format']['duration']),
                resolution=(int(video_stream['width']), int(video_stream['height'])) if video_stream else (0, 0),
                fps=eval(video_stream['r_frame_rate']) if video_stream else 0,
                file_size=int(probe['format']['size']),
                format=probe['format']['format_name'],
                codec=video_stream['codec_name'] if video_stream else 'unknown'
            )
            
            # Extract creation time if available
            if 'creation_time' in probe['format'].get('tags', {}):
                try:
                    metadata.created_at = datetime.fromisoformat(
                        probe['format']['tags']['creation_time'].replace('Z', '+00:00')
                    )
                except:
                    pass
                    
            # Extract location if available
            tags = probe['format'].get('tags', {})
            if 'location' in tags:
                try:
                    location_str = tags['location']
                    # Parse location string (format varies)
                    metadata.location = {'raw': location_str}
                except:
                    pass
                    
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to extract video metadata: {e}")
            # Return minimal metadata
            return VideoMetadata(
                title=Path(video_path).stem,
                description="",
                duration=0.0,
                resolution=(0, 0),
                fps=0.0,
                file_size=Path(video_path).stat().st_size if Path(video_path).exists() else 0,
                format="unknown",
                codec="unknown"
            )
            
    async def _enhance_metadata_with_ai(self, metadata: VideoMetadata, video_path: str) -> VideoMetadata:
        """Enhance metadata with AI analysis."""
        try:
            # Analyze title and description for content extraction
            if metadata.title:
                # Extract keywords from title
                title_keywords = self._extract_keywords(metadata.title)
                metadata.topics.extend([kw[1] for kw in title_keywords[:5]])
                
                # Detect language
                try:
                    blob = TextBlob(metadata.title)
                    metadata.language = blob.detect_language()
                except:
                    metadata.language = "en"
                    
                # Extract entities
                entities = self._extract_entities(metadata.title)
                metadata.entities.extend(entities)
                
            if metadata.description:
                # Extract keywords from description
                desc_keywords = self._extract_keywords(metadata.description)
                metadata.topics.extend([kw[1] for kw in desc_keywords[:10]])
                
                # Extract entities from description
                entities = self._extract_entities(metadata.description)
                metadata.entities.extend(entities)
                
                # Sentiment analysis
                blob = TextBlob(metadata.description)
                sentiment = blob.sentiment.polarity
                if sentiment > 0.3:
                    metadata.mood = "positive"
                elif sentiment < -0.3:
                    metadata.mood = "negative"
                else:
                    metadata.mood = "neutral"
                    
            # Remove duplicates
            metadata.topics = list(set(metadata.topics))
            metadata.entities = list(set(metadata.entities))
            
            # Content classification based on keywords and entities
            metadata.category = self._classify_content(metadata.topics, metadata.entities)
            
            # Generate AI tags
            metadata.ai_tags = await self._generate_ai_tags(metadata)
            
            # Detect content warnings
            metadata.content_warnings = self._detect_content_warnings(metadata)
            
            # Accessibility features
            metadata.accessibility_features = self._detect_accessibility_features(metadata)
            
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to enhance metadata with AI: {e}")
            return metadata
            
    def _extract_keywords(self, text: str) -> List[Tuple[float, str]]:
        """Extract keywords using YAKE algorithm."""
        try:
            keywords = self.kw_extractor.extract_keywords(text)
            return keywords
        except Exception as e:
            logger.error(f"Keyword extraction failed: {e}")
            return []
            
    def _extract_entities(self, text: str) -> List[str]:
        """Extract named entities from text."""
        try:
            tokens = word_tokenize(text)
            pos_tags = pos_tag(tokens)
            chunks = ne_chunk(pos_tags)
            
            entities = []
            for chunk in chunks:
                if hasattr(chunk, 'label'):
                    entity = ' '.join([token for token, pos in chunk.leaves()])
                    entities.append(entity)
                    
            return entities
        except Exception as e:
            logger.error(f"Entity extraction failed: {e}")
            return []
            
    def _classify_content(self, topics: List[str], entities: List[str]) -> str:
        """Classify content based on topics and entities."""
        # Simple classification based on keywords
        all_terms = [term.lower() for term in topics + entities]
        
        # Category keywords
        categories = {
            'education': ['tutorial', 'learn', 'how to', 'guide', 'lesson', 'course', 'tips'],
            'entertainment': ['funny', 'comedy', 'fun', 'entertainment', 'viral', 'meme'],
            'music': ['music', 'song', 'artist', 'album', 'concert', 'dance', 'beat'],
            'sports': ['sports', 'game', 'football', 'basketball', 'soccer', 'exercise', 'fitness'],
            'technology': ['tech', 'computer', 'software', 'app', 'digital', 'ai', 'programming'],
            'lifestyle': ['lifestyle', 'fashion', 'beauty', 'food', 'travel', 'health', 'wellness'],
            'news': ['news', 'breaking', 'report', 'update', 'politics', 'current', 'events'],
            'gaming': ['game', 'gaming', 'play', 'gamer', 'video game', 'console', 'stream']
        }
        
        # Score each category
        category_scores = {}
        for category, keywords in categories.items():
            score = sum(1 for term in all_terms if any(kw in term for kw in keywords))
            if score > 0:
                category_scores[category] = score
                
        # Return highest scoring category
        if category_scores:
            return max(category_scores.items(), key=lambda x: x[1])[0]
        else:
            return 'general'
            
    async def _generate_ai_tags(self, metadata: VideoMetadata) -> List[str]:
        """Generate AI-powered tags."""
        tags = []
        
        # Tags based on content
        if metadata.category:
            tags.append(metadata.category)
            
        # Tags based on topics
        tags.extend(metadata.topics[:5])
        
        # Tags based on technical properties
        width, height = metadata.resolution
        if width > height:
            tags.append('landscape')
        elif height > width:
            tags.append('portrait')
        else:
            tags.append('square')
            
        if metadata.duration < 30:
            tags.append('short-form')
        elif metadata.duration > 300:
            tags.append('long-form')
            
        # Tags based on quality
        if width >= 1920:
            tags.append('hd')
        if width >= 3840:
            tags.append('4k')
            
        return list(set(tags))
        
    def _detect_content_warnings(self, metadata: VideoMetadata) -> List[str]:
        """Detect potential content warnings."""
        warnings = []
        
        # Check for potentially sensitive content
        sensitive_keywords = [
            'violence', 'blood', 'weapon', 'fight', 'war',
            'alcohol', 'drug', 'smoking', 'adult', 'mature'
        ]
        
        all_text = f"{metadata.title} {metadata.description}".lower()
        for keyword in sensitive_keywords:
            if keyword in all_text:
                warnings.append(keyword)
                
        return warnings
        
    def _detect_accessibility_features(self, metadata: VideoMetadata) -> List[str]:
        """Detect accessibility features."""
        features = []
        
        # Check for accessibility-related content
        accessibility_keywords = {
            'captions': ['caption', 'subtitle', 'text'],
            'audio_description': ['audio description', 'voice over', 'narration'],
            'sign_language': ['sign language', 'asl', 'deaf'],
            'high_contrast': ['high contrast', 'accessibility']
        }
        
        all_text = f"{metadata.title} {metadata.description}".lower()
        for feature, keywords in accessibility_keywords.items():
            if any(keyword in all_text for keyword in keywords):
                features.append(feature)
                
        return features
        
    async def _get_trend_analysis(self) -> TrendAnalysis:
        """Get current trend analysis."""
        cache_key = "global_trends"
        
        # Check cache
        if cache_key in self.trend_cache:
            cached_analysis = self.trend_cache[cache_key]
            if datetime.now() - cached_analysis.updated_at < self.trend_cache_ttl:
                return cached_analysis
                
        # Generate new trend analysis
        trend_analysis = await self._generate_trend_analysis()
        self.trend_cache[cache_key] = trend_analysis
        
        return trend_analysis
        
    async def _generate_trend_analysis(self) -> TrendAnalysis:
        """Generate trend analysis."""
        # This is a simplified implementation
        # In production, you would integrate with real trending APIs
        
        # Simulated trending hashtags
        trending_hashtags = [
            ('#viral', 0.95),
            ('#trending', 0.90),
            ('#fyp', 0.85),
            ('#discover', 0.80),
            ('#explore', 0.75),
            ('#new', 0.70),
            ('#popular', 0.65),
            ('#amazing', 0.60),
            ('#awesome', 0.55),
            ('#cool', 0.50)
        ]
        
        # Simulated trending keywords
        trending_keywords = [
            ('tutorial', 0.85),
            ('review', 0.80),
            ('unboxing', 0.75),
            ('challenge', 0.70),
            ('reaction', 0.65),
            ('compilation', 0.60),
            ('behind the scenes', 0.55),
            ('transformation', 0.50)
        ]
        
        # Seasonal trends (simplified)
        seasonal_trends = self._get_seasonal_trends()
        
        return TrendAnalysis(
            trending_hashtags=trending_hashtags,
            trending_keywords=trending_keywords,
            seasonal_trends=seasonal_trends,
            competitor_hashtags=[],
            niche_opportunities=[],
            trend_momentum=0.75
        )
        
    def _get_seasonal_trends(self) -> List[str]:
        """Get seasonal trends based on current date."""
        current_month = datetime.now().month
        
        seasonal_map = {
            1: ['new year', 'resolution', 'fresh start'],
            2: ['valentine', 'love', 'romance'],
            3: ['spring', 'march madness', 'renewal'],
            4: ['easter', 'spring break', 'outdoors'],
            5: ['mother\'s day', 'graduation', 'spring'],
            6: ['summer', 'vacation', 'father\'s day'],
            7: ['summer', 'independence day', 'vacation'],
            8: ['back to school', 'summer end', 'preparation'],
            9: ['fall', 'school', 'autumn'],
            10: ['halloween', 'spooky', 'autumn'],
            11: ['thanksgiving', 'gratitude', 'fall'],
            12: ['christmas', 'holiday', 'year end']
        }
        
        return seasonal_map.get(current_month, [])
        
    async def _optimize_for_platform(self, 
                                   metadata: VideoMetadata,
                                   platform: str,
                                   trend_analysis: TrendAnalysis) -> SEOOptimization:
        """Optimize metadata for specific platform."""
        config = self.platform_configs.get(platform, {})
        
        # Optimize title
        optimized_title = self._optimize_title(metadata.title, config)
        
        # Optimize description
        optimized_description = self._optimize_description(metadata.description, config)
        
        # Generate keywords
        keywords = self._generate_keywords(metadata, trend_analysis, config)
        
        # Generate hashtags
        hashtags = self._generate_hashtags(metadata, trend_analysis, config)
        
        # Generate tags
        tags = self._generate_tags(metadata, keywords, config)
        
        # Suggest category
        category = self._suggest_category(metadata, platform)
        
        # Generate thumbnail suggestions
        thumbnail_suggestions = self._generate_thumbnail_suggestions(metadata)
        
        # Suggest optimal posting times
        posting_times = self._suggest_posting_times(config)
        
        # Calculate SEO score
        seo_score = self._calculate_seo_score(
            optimized_title, optimized_description, keywords, hashtags, config
        )
        
        # Predict performance
        predicted_performance = self._predict_performance(
            metadata, keywords, hashtags, trend_analysis, platform
        )
        
        return SEOOptimization(
            optimized_title=optimized_title,
            optimized_description=optimized_description,
            keywords=keywords,
            hashtags=hashtags,
            tags=tags,
            category=category,
            thumbnail_suggestions=thumbnail_suggestions,
            posting_time_suggestions=posting_times,
            seo_score=seo_score,
            predicted_performance=predicted_performance,
            platform_specific={
                platform: {
                    'character_limits': {
                        'title': config.get('title_max_length', 100),
                        'description': config.get('description_max_length', 1000)
                    },
                    'hashtag_recommendations': len(hashtags),
                    'trend_alignment': self._calculate_trend_alignment(keywords + hashtags, trend_analysis)
                }
            }
        )
        
    def _optimize_title(self, title: str, config: Dict[str, Any]) -> str:
        """Optimize title for platform."""
        if not title:
            return "Untitled Video"
            
        max_length = config.get('title_max_length', 100)
        
        # Truncate if too long
        if len(title) > max_length:
            title = title[:max_length-3] + "..."
            
        # Add engagement keywords if space allows
        engagement_keywords = config.get('engagement_keywords', [])
        for keyword in engagement_keywords:
            if keyword.lower() not in title.lower() and len(title) + len(keyword) + 3 <= max_length:
                title = f"{title} | {keyword}"
                break
                
        return title
        
    def _optimize_description(self, description: str, config: Dict[str, Any]) -> str:
        """Optimize description for platform."""
        if not description:
            return ""
            
        max_length = config.get('description_max_length', 1000)
        
        # Truncate if too long
        if len(description) > max_length:
            description = description[:max_length-3] + "..."
            
        return description
        
    def _generate_keywords(self, 
                          metadata: VideoMetadata,
                          trend_analysis: TrendAnalysis,
                          config: Dict[str, Any]) -> List[str]:
        """Generate optimized keywords."""
        keywords = []
        
        # Add topics as keywords
        keywords.extend(metadata.topics[:5])
        
        # Add trending keywords with high scores
        trending_weight = config.get('trending_weight', 0.5)
        for keyword, score in trend_analysis.trending_keywords:
            if score >= trending_weight:
                keywords.append(keyword)
                
        # Add engagement keywords
        engagement_keywords = config.get('engagement_keywords', [])
        keywords.extend(engagement_keywords[:3])
        
        # Add seasonal trends
        keywords.extend(trend_analysis.seasonal_trends[:2])
        
        # Remove duplicates and avoid keywords
        avoid_keywords = set(config.get('avoid_keywords', []))
        keywords = [kw for kw in set(keywords) if kw.lower() not in avoid_keywords]
        
        return keywords[:15]  # Limit to 15 keywords
        
    def _generate_hashtags(self,
                          metadata: VideoMetadata,
                          trend_analysis: TrendAnalysis,
                          config: Dict[str, Any]) -> List[str]:
        """Generate optimized hashtags."""
        hashtags = []
        
        # Add trending hashtags
        trending_weight = config.get('trending_weight', 0.5)
        for hashtag, score in trend_analysis.trending_hashtags:
            if score >= trending_weight:
                hashtags.append(hashtag)
                
        # Add category-based hashtags
        if metadata.category:
            hashtags.append(f"#{metadata.category}")
            
        # Add topic-based hashtags
        for topic in metadata.topics[:3]:
            if ' ' not in topic:  # Single word topics work better as hashtags
                hashtags.append(f"#{topic}")
                
        # Add format-specific hashtags
        if metadata.duration < 30:
            hashtags.append("#shorts")
        if metadata.resolution[1] > metadata.resolution[0]:
            hashtags.append("#vertical")
            
        # Respect platform limits
        hashtag_limit = config.get('hashtag_limit', 30)
        optimal_count = config.get('optimal_hashtags', 5)
        
        if isinstance(optimal_count, str) and '-' in optimal_count:
            # Parse range like "3-5"
            min_tags, max_tags = map(int, optimal_count.split('-'))
            optimal_count = min_tags
        elif isinstance(optimal_count, (list, tuple)):
            optimal_count = optimal_count[0]
            
        # Limit hashtags
        if len(hashtags) > optimal_count:
            hashtags = hashtags[:optimal_count]
            
        # Remove duplicates
        hashtags = list(dict.fromkeys(hashtags))
        
        return hashtags
        
    def _generate_tags(self, 
                      metadata: VideoMetadata,
                      keywords: List[str],
                      config: Dict[str, Any]) -> List[str]:
        """Generate platform-specific tags."""
        tags = []
        
        # Add keywords as tags
        tags.extend(keywords)
        
        # Add AI-generated tags
        tags.extend(metadata.ai_tags)
        
        # Add technical tags
        width, height = metadata.resolution
        if width >= 1920:
            tags.append("HD")
        if width >= 3840:
            tags.append("4K")
            
        # Add duration-based tags
        if metadata.duration < 60:
            tags.append("Short")
        elif metadata.duration > 600:
            tags.append("Long Form")
            
        # Remove duplicates
        tags = list(set(tags))
        
        # Respect platform tag limits
        tag_limit = config.get('tag_limit', 500)  # Character limit
        optimal_tags = config.get('optimal_tags', 10)
        
        if isinstance(optimal_tags, str) and '-' in optimal_tags:
            min_tags, max_tags = map(int, optimal_tags.split('-'))
            optimal_tags = max_tags
        elif isinstance(optimal_tags, (list, tuple)):
            optimal_tags = optimal_tags[1] if len(optimal_tags) > 1 else optimal_tags[0]
            
        return tags[:optimal_tags]
        
    def _suggest_category(self, metadata: VideoMetadata, platform: str) -> str:
        """Suggest appropriate category for platform."""
        if metadata.category:
            # Map general categories to platform-specific ones
            category_mapping = {
                'tiktok': {
                    'education': 'Educational',
                    'entertainment': 'Comedy',
                    'music': 'Music',
                    'sports': 'Sports',
                    'technology': 'Tech',
                    'lifestyle': 'Lifestyle',
                    'gaming': 'Gaming'
                },
                'youtube': {
                    'education': 'Education',
                    'entertainment': 'Entertainment',
                    'music': 'Music',
                    'sports': 'Sports',
                    'technology': 'Science & Technology',
                    'lifestyle': 'People & Blogs',
                    'gaming': 'Gaming'
                }
            }
            
            platform_categories = category_mapping.get(platform, {})
            return platform_categories.get(metadata.category, metadata.category)
            
        return 'General'
        
    def _generate_thumbnail_suggestions(self, metadata: VideoMetadata) -> List[str]:
        """Generate thumbnail optimization suggestions."""
        suggestions = []
        
        # Based on content type
        if metadata.category == 'education':
            suggestions.extend([
                "Use clear, readable text overlay",
                "Include visual diagrams or charts",
                "Use bright, contrasting colors"
            ])
        elif metadata.category == 'entertainment':
            suggestions.extend([
                "Use expressive facial expressions",
                "Include bright, eye-catching colors",
                "Add dramatic lighting"
            ])
        elif metadata.category == 'technology':
            suggestions.extend([
                "Show the main product/technology",
                "Use clean, modern design",
                "Include relevant icons or symbols"
            ])
            
        # Based on video properties
        width, height = metadata.resolution
        if height > width:
            suggestions.append("Optimize for vertical/mobile viewing")
        else:
            suggestions.append("Use landscape orientation effectively")
            
        return suggestions
        
    def _suggest_posting_times(self, config: Dict[str, Any]) -> List[datetime]:
        """Suggest optimal posting times."""
        optimal_times = config.get('optimal_posting_times', [(12, 18)])
        current_date = datetime.now().date()
        
        suggestions = []
        for time_range in optimal_times:
            start_hour, end_hour = time_range
            # Suggest middle of the time range
            hour = (start_hour + end_hour) // 2
            suggested_time = datetime.combine(current_date, datetime.min.time().replace(hour=hour))
            suggestions.append(suggested_time)
            
        return suggestions
        
    def _calculate_seo_score(self, 
                           title: str,
                           description: str,
                           keywords: List[str],
                           hashtags: List[str],
                           config: Dict[str, Any]) -> float:
        """Calculate SEO optimization score."""
        score = 0.0
        
        # Title score (0-30 points)
        if title:
            title_score = min(30, len(title) * 0.3)  # Longer titles generally better
            if any(kw.lower() in title.lower() for kw in keywords[:3]):
                title_score += 10  # Bonus for keyword in title
            score += title_score
            
        # Description score (0-25 points)
        if description:
            desc_score = min(25, len(description) * 0.01)
            if any(kw.lower() in description.lower() for kw in keywords[:5]):
                desc_score += 10  # Bonus for keywords in description
            score += desc_score
            
        # Keywords score (0-20 points)
        keyword_score = min(20, len(keywords) * 2)
        score += keyword_score
        
        # Hashtags score (0-15 points)
        optimal_hashtags = config.get('optimal_hashtags', 5)
        if isinstance(optimal_hashtags, str):
            optimal_hashtags = int(optimal_hashtags.split('-')[0])
        elif isinstance(optimal_hashtags, (list, tuple)):
            optimal_hashtags = optimal_hashtags[0]
            
        if len(hashtags) >= optimal_hashtags:
            score += 15
        else:
            score += len(hashtags) * (15 / optimal_hashtags)
            
        # Engagement potential (0-10 points)
        engagement_keywords = config.get('engagement_keywords', [])
        engagement_count = sum(1 for kw in engagement_keywords if kw.lower() in f"{title} {description}".lower())
        score += min(10, engagement_count * 3)
        
        return min(100.0, score)
        
    def _predict_performance(self, 
                           metadata: VideoMetadata,
                           keywords: List[str],
                           hashtags: List[str],
                           trend_analysis: TrendAnalysis,
                           platform: str) -> Dict[str, float]:
        """Predict content performance."""
        # Simplified performance prediction model
        base_score = 0.5
        
        # Trend alignment boost
        trend_alignment = self._calculate_trend_alignment(keywords + hashtags, trend_analysis)
        trend_boost = trend_alignment * 0.3
        
        # Content quality factors
        quality_factors = 0.0
        
        # Technical quality
        width, height = metadata.resolution
        if width >= 1920:
            quality_factors += 0.1
        if metadata.fps >= 30:
            quality_factors += 0.1
            
        # Content completeness
        if metadata.title and len(metadata.title) > 10:
            quality_factors += 0.1
        if metadata.description and len(metadata.description) > 50:
            quality_factors += 0.1
        if len(keywords) >= 5:
            quality_factors += 0.1
            
        # Platform-specific factors
        platform_boost = 0.0
        config = self.platform_configs.get(platform, {})
        
        # Optimal duration for platform
        if platform in ['tiktok', 'instagram'] and metadata.duration <= 60:
            platform_boost += 0.1
        elif platform == 'youtube' and 60 <= metadata.duration <= 600:
            platform_boost += 0.1
            
        # Calculate final scores
        engagement_score = min(1.0, base_score + trend_boost + quality_factors + platform_boost)
        reach_score = min(1.0, base_score + (trend_boost * 1.5) + (quality_factors * 0.5))
        virality_score = min(1.0, trend_boost * 2 + (quality_factors * 0.3))
        
        return {
            'engagement_rate': round(engagement_score, 2),
            'reach_potential': round(reach_score, 2),
            'virality_potential': round(virality_score, 2),
            'overall_score': round((engagement_score + reach_score + virality_score) / 3, 2)
        }
        
    def _calculate_trend_alignment(self, 
                                 content_terms: List[str],
                                 trend_analysis: TrendAnalysis) -> float:
        """Calculate how well content aligns with current trends."""
        if not content_terms:
            return 0.0
            
        alignment_score = 0.0
        total_weight = 0.0
        
        # Check hashtag alignment
        content_hashtags = [term for term in content_terms if term.startswith('#')]
        for hashtag, weight in trend_analysis.trending_hashtags:
            total_weight += weight
            if hashtag in content_hashtags:
                alignment_score += weight
                
        # Check keyword alignment
        content_keywords = [term.lower() for term in content_terms if not term.startswith('#')]
        for keyword, weight in trend_analysis.trending_keywords:
            total_weight += weight
            if any(keyword.lower() in term for term in content_keywords):
                alignment_score += weight
                
        return alignment_score / max(total_weight, 1.0) if total_weight > 0 else 0.0
        
    async def optimize_for_viral_potential(self, 
                                         metadata: VideoMetadata,
                                         target_platforms: List[str]) -> Dict[str, SEOOptimization]:
        """Optimize metadata specifically for viral potential."""
        # Get trend analysis
        trend_analysis = await self._get_trend_analysis()
        
        # Focus on highest trending elements
        viral_optimizations = {}
        
        for platform in target_platforms:
            config = self.platform_configs.get(platform, {})
            
            # Use only top trending hashtags and keywords
            viral_hashtags = [tag for tag, score in trend_analysis.trending_hashtags[:5] if score > 0.8]
            viral_keywords = [kw for kw, score in trend_analysis.trending_keywords[:3] if score > 0.8]
            
            # Create viral-optimized title
            viral_title = self._create_viral_title(metadata.title, viral_keywords, config)
            
            # Create viral-optimized description
            viral_description = self._create_viral_description(metadata.description, viral_keywords, config)
            
            optimization = SEOOptimization(
                optimized_title=viral_title,
                optimized_description=viral_description,
                keywords=viral_keywords,
                hashtags=viral_hashtags,
                tags=viral_keywords + [tag.replace('#', '') for tag in viral_hashtags],
                category=metadata.category or 'viral',
                seo_score=95.0,  # High score for viral optimization
                predicted_performance={
                    'virality_potential': 0.9,
                    'engagement_rate': 0.85,
                    'reach_potential': 0.95,
                    'overall_score': 0.9
                }
            )
            
            viral_optimizations[platform] = optimization
            
        return viral_optimizations
        
    def _create_viral_title(self, original_title: str, viral_keywords: List[str], config: Dict[str, Any]) -> str:
        """Create viral-optimized title."""
        max_length = config.get('title_max_length', 100)
        
        # Start with original title
        title = original_title
        
        # Add viral keywords if space allows
        for keyword in viral_keywords:
            if keyword.lower() not in title.lower():
                test_title = f"{title} {keyword}"
                if len(test_title) <= max_length:
                    title = test_title
                    break
                    
        # Add viral indicators
        viral_indicators = ['🔥', '✨', '💯', '🚀']
        for indicator in viral_indicators:
            if len(title) + 2 <= max_length:
                title = f"{indicator} {title}"
                break
                
        return title
        
    def _create_viral_description(self, original_description: str, viral_keywords: List[str], config: Dict[str, Any]) -> str:
        """Create viral-optimized description."""
        max_length = config.get('description_max_length', 1000)
        
        # Start with original description
        description = original_description
        
        # Add call-to-action for virality
        viral_ctas = [
            "Share if you agree!",
            "Tag someone who needs to see this!",
            "Double tap if you love this!",
            "Comment your thoughts below!"
        ]
        
        for cta in viral_ctas:
            if len(description) + len(cta) + 3 <= max_length:
                description = f"{description}\n\n{cta}"
                break
                
        return description
        
    def get_optimization_summary(self, optimizations: Dict[str, SEOOptimization]) -> Dict[str, Any]:
        """Get summary of all optimizations."""
        summary = {
            'platforms_optimized': len(optimizations),
            'average_seo_score': sum(opt.seo_score for opt in optimizations.values()) / len(optimizations),
            'total_hashtags': sum(len(opt.hashtags) for opt in optimizations.values()),
            'total_keywords': sum(len(opt.keywords) for opt in optimizations.values()),
            'predicted_performance': {},
            'recommendations': []
        }
        
        # Aggregate predicted performance
        for platform, opt in optimizations.items():
            summary['predicted_performance'][platform] = opt.predicted_performance
            
        # Generate recommendations
        avg_score = summary['average_seo_score']
        if avg_score < 60:
            summary['recommendations'].append("Consider adding more relevant keywords and hashtags")
        if avg_score < 70:
            summary['recommendations'].append("Optimize titles for better engagement")
        if avg_score >= 80:
            summary['recommendations'].append("Great optimization! Consider A/B testing different versions")
            
        return summary