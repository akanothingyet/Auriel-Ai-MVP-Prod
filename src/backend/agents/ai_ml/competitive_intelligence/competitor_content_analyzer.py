"""
Auriel AI - Competitor Content Analysis System
Advanced competitor tracking and content analysis for strategic intelligence

Analyzes competitor content across platforms to identify:
- Content strategies and patterns
- Performance metrics and engagement 
- Posting schedules and frequency
- Visual style and branding patterns
- Audience engagement tactics
- Content themes and topics
- Technical production quality
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from pathlib import Path
import hashlib
import re
from collections import defaultdict, Counter
import statistics

# External dependencies (would be installed via requirements.txt)
try:
    from transformers import pipeline
    import cv2
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.cluster import KMeans
    from sklearn.metrics.pairwise import cosine_similarity
    import matplotlib.pyplot as plt
    import seaborn as sns
except ImportError as e:
    logging.warning(f"Some dependencies not available: {e}. Running in mock mode.")

@dataclass
class CompetitorContent:
    """Represents a single piece of competitor content"""
    content_id: str
    platform: str
    competitor_name: str
    content_type: str  # video, image, carousel, story
    caption: str
    hashtags: List[str]
    engagement_metrics: Dict[str, int]  # likes, comments, shares, views
    timestamp: str
    duration: Optional[float]  # for videos
    aspect_ratio: Optional[str]
    visual_elements: Dict[str, Any]
    audio_features: Dict[str, Any]
    performance_score: float
    viral_indicators: List[str]

@dataclass
class CompetitorProfile:
    """Complete competitor analysis profile"""
    competitor_name: str
    platforms: List[str]
    total_content_analyzed: int
    average_performance: Dict[str, float]
    content_strategy: Dict[str, Any]
    posting_patterns: Dict[str, Any]
    visual_signature: Dict[str, Any]
    audience_insights: Dict[str, Any]
    strengths: List[str]
    weaknesses: List[str]
    opportunities: List[str]

class CompetitorContentAnalyzer:
    """Advanced competitor content analysis system"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.logger = self._setup_logging()
        self.content_database = []
        self.competitor_profiles = {}
        self.analysis_cache = {}
        
        # Initialize AI models
        self._initialize_models()
        
        # Performance thresholds
        self.performance_thresholds = {
            'high_performing': 0.8,
            'viral_threshold': 0.95,
            'engagement_rate_good': 0.05,
            'engagement_rate_excellent': 0.10
        }
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger('CompetitorAnalyzer')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _initialize_models(self):
        """Initialize AI models for content analysis"""
        try:
            # Sentiment analysis model
            self.sentiment_analyzer = pipeline("sentiment-analysis")
            
            # Text similarity model
            self.text_vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words='english',
                ngram_range=(1, 3)
            )
            
            # Clustering model
            self.content_clusterer = KMeans(n_clusters=8, random_state=42)
            
            self.models_available = True
            self.logger.info("AI models initialized successfully")
            
        except Exception as e:
            self.logger.warning(f"Models not available: {e}. Using mock analysis.")
            self.models_available = False
    
    async def analyze_competitor_content(
        self, 
        competitor_data: List[Dict], 
        competitor_name: str
    ) -> CompetitorProfile:
        """
        Analyze all content from a specific competitor
        
        Args:
            competitor_data: List of content data from competitor
            competitor_name: Name of the competitor
            
        Returns:
            CompetitorProfile with comprehensive analysis
        """
        self.logger.info(f"Analyzing content for competitor: {competitor_name}")
        
        try:
            # Parse and process content
            content_items = []
            for item in competitor_data:
                content = await self._process_content_item(item, competitor_name)
                content_items.append(content)
                self.content_database.append(content)
            
            # Perform comprehensive analysis
            strategy_analysis = await self._analyze_content_strategy(content_items)
            posting_patterns = await self._analyze_posting_patterns(content_items)
            visual_signature = await self._analyze_visual_signature(content_items)
            audience_insights = await self._analyze_audience_engagement(content_items)
            performance_metrics = await self._calculate_performance_metrics(content_items)
            swot_analysis = await self._perform_swot_analysis(content_items, strategy_analysis)
            
            # Create competitor profile
            profile = CompetitorProfile(
                competitor_name=competitor_name,
                platforms=list(set([item.platform for item in content_items])),
                total_content_analyzed=len(content_items),
                average_performance=performance_metrics,
                content_strategy=strategy_analysis,
                posting_patterns=posting_patterns,
                visual_signature=visual_signature,
                audience_insights=audience_insights,
                strengths=swot_analysis['strengths'],
                weaknesses=swot_analysis['weaknesses'],
                opportunities=swot_analysis['opportunities']
            )
            
            self.competitor_profiles[competitor_name] = profile
            
            self.logger.info(f"Completed analysis for {competitor_name}: {len(content_items)} items analyzed")
            return profile
            
        except Exception as e:
            self.logger.error(f"Error analyzing competitor content: {e}")
            raise
    
    async def _process_content_item(self, item: Dict, competitor_name: str) -> CompetitorContent:
        """Process individual content item"""
        
        # Generate content ID
        content_id = hashlib.md5(
            f"{competitor_name}_{item.get('timestamp', '')}_{item.get('caption', '')}".encode()
        ).hexdigest()
        
        # Extract hashtags
        hashtags = self._extract_hashtags(item.get('caption', ''))
        
        # Calculate performance score
        performance_score = await self._calculate_performance_score(item)
        
        # Identify viral indicators
        viral_indicators = await self._identify_viral_indicators(item)
        
        # Analyze visual elements
        visual_elements = await self._analyze_visual_elements(item)
        
        # Analyze audio features
        audio_features = await self._analyze_audio_features(item)
        
        return CompetitorContent(
            content_id=content_id,
            platform=item.get('platform', 'unknown'),
            competitor_name=competitor_name,
            content_type=item.get('content_type', 'video'),
            caption=item.get('caption', ''),
            hashtags=hashtags,
            engagement_metrics=item.get('engagement_metrics', {}),
            timestamp=item.get('timestamp', ''),
            duration=item.get('duration'),
            aspect_ratio=item.get('aspect_ratio'),
            visual_elements=visual_elements,
            audio_features=audio_features,
            performance_score=performance_score,
            viral_indicators=viral_indicators
        )
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        hashtag_pattern = r'#\w+'
        return re.findall(hashtag_pattern, text.lower())
    
    async def _calculate_performance_score(self, item: Dict) -> float:
        """Calculate normalized performance score (0-1)"""
        metrics = item.get('engagement_metrics', {})
        
        # Get metrics with defaults
        likes = metrics.get('likes', 0)
        comments = metrics.get('comments', 0)
        shares = metrics.get('shares', 0)
        views = metrics.get('views', 1)  # Avoid division by zero
        
        # Calculate engagement rate
        total_engagements = likes + comments + (shares * 2)  # Weight shares more
        engagement_rate = total_engagements / max(views, 1)
        
        # Normalize to 0-1 scale (assuming 20% engagement rate is maximum)
        performance_score = min(engagement_rate / 0.20, 1.0)
        
        return performance_score
    
    async def _identify_viral_indicators(self, item: Dict) -> List[str]:
        """Identify viral indicators in content"""
        indicators = []
        
        metrics = item.get('engagement_metrics', {})
        
        # High engagement rate
        if await self._calculate_performance_score(item) > self.performance_thresholds['viral_threshold']:
            indicators.append('viral_engagement')
        
        # Rapid growth patterns
        if metrics.get('shares', 0) > metrics.get('likes', 0) * 0.1:
            indicators.append('high_shareability')
        
        # Comment engagement
        if metrics.get('comments', 0) > metrics.get('likes', 0) * 0.05:
            indicators.append('conversation_starter')
        
        # Trending hashtags (mock analysis)
        hashtags = self._extract_hashtags(item.get('caption', ''))
        if any(tag in ['#viral', '#trending', '#fyp'] for tag in hashtags):
            indicators.append('trending_hashtags')
        
        return indicators
    
    async def _analyze_visual_elements(self, item: Dict) -> Dict[str, Any]:
        """Analyze visual elements of content"""
        visual_analysis = {
            'dominant_colors': [],
            'text_overlay': False,
            'face_count': 0,
            'scene_type': 'unknown',
            'visual_complexity': 'medium',
            'brand_elements': []
        }
        
        try:
            # Mock visual analysis (in production, would use computer vision)
            if self.models_available:
                # Would analyze actual visual content here
                visual_analysis.update({
                    'dominant_colors': ['#FF6B6B', '#4ECDC4', '#45B7D1'],
                    'text_overlay': True,
                    'face_count': 1,
                    'scene_type': 'indoor',
                    'visual_complexity': 'high',
                    'brand_elements': ['logo', 'consistent_font']
                })
            
        except Exception as e:
            self.logger.warning(f"Visual analysis failed: {e}")
        
        return visual_analysis
    
    async def _analyze_audio_features(self, item: Dict) -> Dict[str, Any]:
        """Analyze audio features of content"""
        audio_analysis = {
            'has_music': False,
            'music_genre': 'unknown',
            'speech_to_music_ratio': 0.5,
            'audio_quality': 'medium',
            'trending_sound': False,
            'original_audio': True
        }
        
        try:
            # Mock audio analysis (in production, would use audio processing)
            if self.models_available and item.get('content_type') == 'video':
                audio_analysis.update({
                    'has_music': True,
                    'music_genre': 'pop',
                    'speech_to_music_ratio': 0.7,
                    'audio_quality': 'high',
                    'trending_sound': False,
                    'original_audio': False
                })
            
        except Exception as e:
            self.logger.warning(f"Audio analysis failed: {e}")
        
        return audio_analysis
    
    async def _analyze_content_strategy(self, content_items: List[CompetitorContent]) -> Dict[str, Any]:
        """Analyze overall content strategy"""
        
        # Content type distribution
        content_types = Counter([item.content_type for item in content_items])
        
        # Platform focus
        platforms = Counter([item.platform for item in content_items])
        
        # Hashtag strategy
        all_hashtags = []
        for item in content_items:
            all_hashtags.extend(item.hashtags)
        common_hashtags = Counter(all_hashtags).most_common(20)
        
        # Caption length analysis
        caption_lengths = [len(item.caption) for item in content_items]
        avg_caption_length = statistics.mean(caption_lengths) if caption_lengths else 0
        
        # Content themes (using simple keyword analysis)
        all_captions = " ".join([item.caption for item in content_items])
        
        themes = await self._identify_content_themes(all_captions)
        
        return {
            'content_type_distribution': dict(content_types),
            'platform_focus': dict(platforms),
            'top_hashtags': common_hashtags,
            'average_caption_length': avg_caption_length,
            'content_themes': themes,
            'posting_consistency': await self._calculate_posting_consistency(content_items),
            'engagement_strategy': await self._analyze_engagement_strategy(content_items)
        }
    
    async def _identify_content_themes(self, text: str) -> List[Dict[str, Any]]:
        """Identify content themes using text analysis"""
        
        try:
            if self.models_available and text:
                # Simple keyword-based theme identification
                common_words = Counter(text.lower().split()).most_common(10)
                
                # Group into themes
                themes = []
                lifestyle_words = ['life', 'day', 'morning', 'night', 'home', 'family']
                business_words = ['work', 'business', 'money', 'success', 'career']
                entertainment_words = ['fun', 'funny', 'music', 'dance', 'party']
                
                for word, count in common_words:
                    if word in lifestyle_words:
                        themes.append({'theme': 'lifestyle', 'frequency': count, 'keywords': [word]})
                    elif word in business_words:
                        themes.append({'theme': 'business', 'frequency': count, 'keywords': [word]})
                    elif word in entertainment_words:
                        themes.append({'theme': 'entertainment', 'frequency': count, 'keywords': [word]})
                
                return themes[:5]  # Top 5 themes
                
        except Exception as e:
            self.logger.warning(f"Theme identification failed: {e}")
        
        # Fallback themes
        return [
            {'theme': 'lifestyle', 'frequency': 10, 'keywords': ['life', 'day']},
            {'theme': 'entertainment', 'frequency': 8, 'keywords': ['fun', 'music']},
            {'theme': 'education', 'frequency': 6, 'keywords': ['tips', 'learn']}
        ]
    
    async def _calculate_posting_consistency(self, content_items: List[CompetitorContent]) -> Dict[str, Any]:
        """Calculate posting consistency metrics"""
        
        if not content_items:
            return {'consistency_score': 0, 'posting_frequency': 0}
        
        # Parse timestamps (assuming ISO format)
        timestamps = []
        for item in content_items:
            try:
                if item.timestamp:
                    timestamps.append(datetime.fromisoformat(item.timestamp.replace('Z', '+00:00')))
            except:
                continue
        
        if len(timestamps) < 2:
            return {'consistency_score': 0, 'posting_frequency': 0}
        
        # Sort timestamps
        timestamps.sort()
        
        # Calculate intervals between posts
        intervals = []
        for i in range(1, len(timestamps)):
            interval = (timestamps[i] - timestamps[i-1]).total_seconds() / 3600  # hours
            intervals.append(interval)
        
        # Calculate consistency (lower std deviation = more consistent)
        avg_interval = statistics.mean(intervals)
        std_interval = statistics.stdev(intervals) if len(intervals) > 1 else 0
        
        # Consistency score (0-1, where 1 is perfectly consistent)
        consistency_score = max(0, 1 - (std_interval / max(avg_interval, 1)))
        
        # Posting frequency (posts per week)
        posting_frequency = 7 * 24 / avg_interval if avg_interval > 0 else 0
        
        return {
            'consistency_score': consistency_score,
            'posting_frequency': posting_frequency,
            'average_interval_hours': avg_interval,
            'interval_std_deviation': std_interval
        }
    
    async def _analyze_engagement_strategy(self, content_items: List[CompetitorContent]) -> Dict[str, Any]:
        """Analyze engagement tactics and strategy"""
        
        # Call-to-action analysis
        cta_keywords = ['comment', 'like', 'share', 'follow', 'subscribe', 'tag', 'dm']
        cta_count = 0
        
        for item in content_items:
            caption_lower = item.caption.lower()
            if any(keyword in caption_lower for keyword in cta_keywords):
                cta_count += 1
        
        cta_usage_rate = cta_count / len(content_items) if content_items else 0
        
        # Question-based engagement
        question_count = sum(1 for item in content_items if '?' in item.caption)
        question_rate = question_count / len(content_items) if content_items else 0
        
        # User-generated content encouragement
        ugc_keywords = ['tag me', 'show me', 'share your', 'your turn', 'try this']
        ugc_count = 0
        
        for item in content_items:
            caption_lower = item.caption.lower()
            if any(keyword in caption_lower for keyword in ugc_keywords):
                ugc_count += 1
        
        ugc_rate = ugc_count / len(content_items) if content_items else 0
        
        return {
            'cta_usage_rate': cta_usage_rate,
            'question_engagement_rate': question_rate,
            'ugc_encouragement_rate': ugc_rate,
            'average_hashtags_per_post': statistics.mean([len(item.hashtags) for item in content_items]) if content_items else 0,
            'engagement_score': (cta_usage_rate + question_rate + ugc_rate) / 3
        }
    
    async def _analyze_posting_patterns(self, content_items: List[CompetitorContent]) -> Dict[str, Any]:
        """Analyze posting patterns and timing"""
        
        if not content_items:
            return {}
        
        # Time-based analysis
        posting_hours = []
        posting_days = []
        
        for item in content_items:
            try:
                if item.timestamp:
                    dt = datetime.fromisoformat(item.timestamp.replace('Z', '+00:00'))
                    posting_hours.append(dt.hour)
                    posting_days.append(dt.weekday())  # 0=Monday, 6=Sunday
            except:
                continue
        
        # Find optimal posting times
        hour_distribution = Counter(posting_hours)
        day_distribution = Counter(posting_days)
        
        optimal_hours = [hour for hour, count in hour_distribution.most_common(3)]
        optimal_days = [day for day, count in day_distribution.most_common(3)]
        
        day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        optimal_day_names = [day_names[day] for day in optimal_days]
        
        return {
            'optimal_posting_hours': optimal_hours,
            'optimal_posting_days': optimal_day_names,
            'hour_distribution': dict(hour_distribution),
            'day_distribution': {day_names[day]: count for day, count in day_distribution.items()},
            'posting_frequency_per_week': len(content_items) / max(1, len(set(posting_days)))
        }
    
    async def _analyze_visual_signature(self, content_items: List[CompetitorContent]) -> Dict[str, Any]:
        """Analyze visual branding and signature elements"""
        
        # Aggregate visual elements
        all_colors = []
        text_overlay_count = 0
        face_counts = []
        scene_types = []
        brand_elements = []
        
        for item in content_items:
            visual = item.visual_elements
            
            if visual.get('dominant_colors'):
                all_colors.extend(visual['dominant_colors'])
            
            if visual.get('text_overlay'):
                text_overlay_count += 1
            
            if visual.get('face_count') is not None:
                face_counts.append(visual['face_count'])
            
            if visual.get('scene_type'):
                scene_types.append(visual['scene_type'])
            
            if visual.get('brand_elements'):
                brand_elements.extend(visual['brand_elements'])
        
        # Analyze patterns
        color_palette = Counter(all_colors).most_common(5) if all_colors else []
        text_overlay_rate = text_overlay_count / len(content_items) if content_items else 0
        avg_face_count = statistics.mean(face_counts) if face_counts else 0
        common_scenes = Counter(scene_types).most_common(3) if scene_types else []
        brand_consistency = Counter(brand_elements) if brand_elements else {}
        
        return {
            'signature_color_palette': [color for color, count in color_palette],
            'text_overlay_usage_rate': text_overlay_rate,
            'average_face_count': avg_face_count,
            'preferred_scene_types': [scene for scene, count in common_scenes],
            'brand_element_consistency': dict(brand_consistency),
            'visual_consistency_score': await self._calculate_visual_consistency(content_items)
        }
    
    async def _calculate_visual_consistency(self, content_items: List[CompetitorContent]) -> float:
        """Calculate visual consistency score"""
        
        if not content_items:
            return 0.0
        
        # Simple consistency scoring based on repeated elements
        consistency_factors = []
        
        # Color consistency
        all_colors = []
        for item in content_items:
            all_colors.extend(item.visual_elements.get('dominant_colors', []))
        
        if all_colors:
            color_diversity = len(set(all_colors)) / len(all_colors)
            consistency_factors.append(1 - color_diversity)
        
        # Scene type consistency
        scene_types = [item.visual_elements.get('scene_type') for item in content_items]
        scene_types = [s for s in scene_types if s]
        
        if scene_types:
            scene_consistency = Counter(scene_types).most_common(1)[0][1] / len(scene_types)
            consistency_factors.append(scene_consistency)
        
        # Brand element consistency
        brand_usage = sum(1 for item in content_items 
                         if item.visual_elements.get('brand_elements'))
        brand_consistency = brand_usage / len(content_items) if content_items else 0
        consistency_factors.append(brand_consistency)
        
        return statistics.mean(consistency_factors) if consistency_factors else 0.0
    
    async def _analyze_audience_engagement(self, content_items: List[CompetitorContent]) -> Dict[str, Any]:
        """Analyze audience engagement patterns"""
        
        # Engagement metrics analysis
        all_metrics = []
        for item in content_items:
            metrics = item.engagement_metrics
            if metrics:
                all_metrics.append(metrics)
        
        if not all_metrics:
            return {'engagement_insights': 'No engagement data available'}
        
        # Calculate averages
        avg_likes = statistics.mean([m.get('likes', 0) for m in all_metrics])
        avg_comments = statistics.mean([m.get('comments', 0) for m in all_metrics])
        avg_shares = statistics.mean([m.get('shares', 0) for m in all_metrics])
        avg_views = statistics.mean([m.get('views', 1) for m in all_metrics])
        
        # Engagement rate
        total_engagement = avg_likes + avg_comments + avg_shares
        engagement_rate = total_engagement / avg_views if avg_views > 0 else 0
        
        # Content performance tiers
        high_performers = [item for item in content_items 
                          if item.performance_score > self.performance_thresholds['high_performing']]
        
        # Engagement patterns by content type
        engagement_by_type = {}
        for item in content_items:
            content_type = item.content_type
            if content_type not in engagement_by_type:
                engagement_by_type[content_type] = []
            engagement_by_type[content_type].append(item.performance_score)
        
        avg_by_type = {
            ctype: statistics.mean(scores) 
            for ctype, scores in engagement_by_type.items()
        }
        
        return {
            'average_engagement_rate': engagement_rate,
            'average_likes': avg_likes,
            'average_comments': avg_comments,
            'average_shares': avg_shares,
            'average_views': avg_views,
            'high_performers_count': len(high_performers),
            'high_performers_rate': len(high_performers) / len(content_items) if content_items else 0,
            'performance_by_content_type': avg_by_type,
            'engagement_quality_score': await self._calculate_engagement_quality(content_items)
        }
    
    async def _calculate_engagement_quality(self, content_items: List[CompetitorContent]) -> float:
        """Calculate overall engagement quality score"""
        
        if not content_items:
            return 0.0
        
        quality_factors = []
        
        # Comment to like ratio (higher is better for engagement quality)
        total_likes = sum(item.engagement_metrics.get('likes', 0) for item in content_items)
        total_comments = sum(item.engagement_metrics.get('comments', 0) for item in content_items)
        
        if total_likes > 0:
            comment_ratio = min(total_comments / total_likes, 0.2) / 0.2  # Normalize to 0-1
            quality_factors.append(comment_ratio)
        
        # Share rate (viral potential)
        total_shares = sum(item.engagement_metrics.get('shares', 0) for item in content_items)
        total_views = sum(item.engagement_metrics.get('views', 1) for item in content_items)
        
        if total_views > 0:
            share_rate = min(total_shares / total_views, 0.1) / 0.1  # Normalize to 0-1
            quality_factors.append(share_rate)
        
        # Consistency in performance
        performance_scores = [item.performance_score for item in content_items]
        if len(performance_scores) > 1:
            performance_consistency = 1 - (statistics.stdev(performance_scores) / max(statistics.mean(performance_scores), 0.1))
            quality_factors.append(max(0, performance_consistency))
        
        return statistics.mean(quality_factors) if quality_factors else 0.0
    
    async def _calculate_performance_metrics(self, content_items: List[CompetitorContent]) -> Dict[str, float]:
        """Calculate overall performance metrics"""
        
        if not content_items:
            return {}
        
        performance_scores = [item.performance_score for item in content_items]
        
        return {
            'overall_performance': statistics.mean(performance_scores),
            'performance_consistency': 1 - statistics.stdev(performance_scores) if len(performance_scores) > 1 else 0,
            'top_performer_threshold': max(performance_scores) * 0.8 if performance_scores else 0,
            'viral_content_rate': sum(1 for score in performance_scores if score > self.performance_thresholds['viral_threshold']) / len(performance_scores),
            'success_rate': sum(1 for score in performance_scores if score > self.performance_thresholds['high_performing']) / len(performance_scores)
        }
    
    async def _perform_swot_analysis(
        self, 
        content_items: List[CompetitorContent], 
        strategy_analysis: Dict[str, Any]
    ) -> Dict[str, List[str]]:
        """Perform SWOT analysis on competitor"""
        
        swot = {
            'strengths': [],
            'weaknesses': [],
            'opportunities': []
        }
        
        # Analyze strengths
        avg_performance = statistics.mean([item.performance_score for item in content_items]) if content_items else 0
        
        if avg_performance > 0.7:
            swot['strengths'].append('High average content performance')
        
        posting_consistency = strategy_analysis.get('posting_consistency', {}).get('consistency_score', 0)
        if posting_consistency > 0.8:
            swot['strengths'].append('Consistent posting schedule')
        
        engagement_rate = strategy_analysis.get('engagement_strategy', {}).get('engagement_score', 0)
        if engagement_rate > 0.6:
            swot['strengths'].append('Strong audience engagement tactics')
        
        # Analyze weaknesses
        if avg_performance < 0.3:
            swot['weaknesses'].append('Low average content performance')
        
        if posting_consistency < 0.4:
            swot['weaknesses'].append('Inconsistent posting schedule')
        
        platform_count = len(set(item.platform for item in content_items))
        if platform_count < 2:
            swot['weaknesses'].append('Limited platform presence')
        
        # Identify opportunities
        content_types = Counter([item.content_type for item in content_items])
        if len(content_types) < 3:
            swot['opportunities'].append('Diversify content types for broader appeal')
        
        hashtag_usage = statistics.mean([len(item.hashtags) for item in content_items]) if content_items else 0
        if hashtag_usage < 5:
            swot['opportunities'].append('Increase hashtag usage for better discoverability')
        
        viral_content = sum(1 for item in content_items if 'viral_engagement' in item.viral_indicators)
        if viral_content == 0:
            swot['opportunities'].append('Focus on viral content creation strategies')
        
        return swot
    
    async def compare_competitors(self, competitor_names: List[str]) -> Dict[str, Any]:
        """Compare multiple competitors across key metrics"""
        
        if not competitor_names or not all(name in self.competitor_profiles for name in competitor_names):
            raise ValueError("All competitor names must be analyzed first")
        
        comparison = {
            'competitors': competitor_names,
            'performance_comparison': {},
            'strategy_comparison': {},
            'opportunity_gaps': [],
            'competitive_positioning': {}
        }
        
        profiles = [self.competitor_profiles[name] for name in competitor_names]
        
        # Performance comparison
        for profile in profiles:
            comparison['performance_comparison'][profile.competitor_name] = {
                'overall_performance': profile.average_performance.get('overall_performance', 0),
                'success_rate': profile.average_performance.get('success_rate', 0),
                'viral_rate': profile.average_performance.get('viral_content_rate', 0),
                'engagement_quality': profile.audience_insights.get('engagement_quality_score', 0)
            }
        
        # Strategy comparison
        for profile in profiles:
            comparison['strategy_comparison'][profile.competitor_name] = {
                'content_diversity': len(profile.content_strategy.get('content_type_distribution', {})),
                'platform_presence': len(profile.platforms),
                'posting_frequency': profile.posting_patterns.get('posting_frequency_per_week', 0),
                'consistency_score': profile.content_strategy.get('posting_consistency', {}).get('consistency_score', 0)
            }
        
        # Identify opportunity gaps
        all_strengths = set()
        for profile in profiles:
            all_strengths.update(profile.strengths)
        
        common_weaknesses = set(profiles[0].weaknesses)
        for profile in profiles[1:]:
            common_weaknesses &= set(profile.weaknesses)
        
        comparison['opportunity_gaps'] = list(common_weaknesses)
        
        # Competitive positioning
        best_performer = max(profiles, 
                           key=lambda p: p.average_performance.get('overall_performance', 0))
        most_consistent = max(profiles, 
                            key=lambda p: p.content_strategy.get('posting_consistency', {}).get('consistency_score', 0))
        
        comparison['competitive_positioning'] = {
            'performance_leader': best_performer.competitor_name,
            'consistency_leader': most_consistent.competitor_name,
            'market_gaps': await self._identify_market_gaps(profiles)
        }
        
        return comparison
    
    async def _identify_market_gaps(self, profiles: List[CompetitorProfile]) -> List[str]:
        """Identify gaps in the competitive market"""
        
        gaps = []
        
        # Content type gaps
        all_content_types = set()
        for profile in profiles:
            all_content_types.update(profile.content_strategy.get('content_type_distribution', {}).keys())
        
        common_types = ['video', 'image', 'carousel', 'story', 'live']
        missing_types = set(common_types) - all_content_types
        
        for missing_type in missing_types:
            gaps.append(f"Opportunity in {missing_type} content")
        
        # Platform gaps
        all_platforms = set()
        for profile in profiles:
            all_platforms.update(profile.platforms)
        
        major_platforms = ['tiktok', 'instagram', 'youtube', 'twitter', 'linkedin']
        missing_platforms = set(major_platforms) - {p.lower() for p in all_platforms}
        
        for missing_platform in missing_platforms:
            gaps.append(f"Platform opportunity on {missing_platform}")
        
        # Engagement strategy gaps
        avg_engagement_strategies = []
        for profile in profiles:
            strategy_score = profile.content_strategy.get('engagement_strategy', {}).get('engagement_score', 0)
            avg_engagement_strategies.append(strategy_score)
        
        if statistics.mean(avg_engagement_strategies) < 0.5:
            gaps.append("Overall weak audience engagement strategies")
        
        # Consistency gaps
        consistency_scores = []
        for profile in profiles:
            consistency = profile.content_strategy.get('posting_consistency', {}).get('consistency_score', 0)
            consistency_scores.append(consistency)
        
        if statistics.mean(consistency_scores) < 0.6:
            gaps.append("Inconsistent posting schedules across competitors")
        
        return gaps[:5]  # Return top 5 gaps
    
    async def generate_competitive_insights(self, competitor_name: str) -> Dict[str, Any]:
        """Generate actionable competitive insights"""
        
        if competitor_name not in self.competitor_profiles:
            raise ValueError(f"Competitor {competitor_name} not analyzed yet")
        
        profile = self.competitor_profiles[competitor_name]
        
        insights = {
            'key_insights': [],
            'action_recommendations': [],
            'content_opportunities': [],
            'strategic_advantages': [],
            'risk_assessment': []
        }
        
        # Key insights
        avg_performance = profile.average_performance.get('overall_performance', 0)
        if avg_performance > 0.8:
            insights['key_insights'].append(f"{competitor_name} has exceptionally high content performance ({avg_performance:.1%})")
        elif avg_performance < 0.3:
            insights['key_insights'].append(f"{competitor_name} struggles with content performance ({avg_performance:.1%})")
        
        # Posting patterns
        optimal_days = profile.posting_patterns.get('optimal_posting_days', [])
        if optimal_days:
            insights['key_insights'].append(f"Most active on {', '.join(optimal_days[:3])}")
        
        # Action recommendations
        for weakness in profile.weaknesses[:3]:
            insights['action_recommendations'].append(f"Address competitor weakness: {weakness}")
        
        for strength in profile.strengths[:2]:
            insights['action_recommendations'].append(f"Counter competitor strength: {strength}")
        
        # Content opportunities
        content_gaps = profile.opportunities
        insights['content_opportunities'].extend(content_gaps[:3])
        
        # Strategic advantages
        if avg_performance < 0.5:
            insights['strategic_advantages'].append("Opportunity to outperform with higher quality content")
        
        posting_freq = profile.posting_patterns.get('posting_frequency_per_week', 0)
        if posting_freq < 3:
            insights['strategic_advantages'].append("Opportunity to dominate with more frequent posting")
        
        # Risk assessment
        if avg_performance > 0.7:
            insights['risk_assessment'].append("Strong competitor - requires differentiated strategy")
        
        viral_rate = profile.average_performance.get('viral_content_rate', 0)
        if viral_rate > 0.1:
            insights['risk_assessment'].append("High viral content rate - monitor for trending patterns")
        
        return insights
    
    def export_analysis_report(self, output_path: str, competitor_name: Optional[str] = None) -> str:
        """Export comprehensive analysis report"""
        
        try:
            if competitor_name:
                if competitor_name not in self.competitor_profiles:
                    raise ValueError(f"Competitor {competitor_name} not found")
                data = asdict(self.competitor_profiles[competitor_name])
                filename = f"{competitor_name}_analysis_report.json"
            else:
                data = {
                    'competitor_profiles': {name: asdict(profile) for name, profile in self.competitor_profiles.items()},
                    'analysis_summary': {
                        'total_competitors': len(self.competitor_profiles),
                        'total_content_analyzed': len(self.content_database),
                        'analysis_timestamp': datetime.now().isoformat()
                    }
                }
                filename = "competitive_intelligence_report.json"
            
            report_path = Path(output_path) / filename
            
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Analysis report exported to {report_path}")
            return str(report_path)
            
        except Exception as e:
            self.logger.error(f"Failed to export report: {e}")
            raise

# Example usage and testing
async def main():
    """Example usage of CompetitorContentAnalyzer"""
    
    analyzer = CompetitorContentAnalyzer()
    
    # Sample competitor data (in production, this would come from social media APIs)
    sample_data = [
        {
            'platform': 'tiktok',
            'content_type': 'video',
            'caption': 'Day in my life as a content creator! ✨ #dayinmylife #contentcreator #fyp #viral',
            'engagement_metrics': {'likes': 15000, 'comments': 450, 'shares': 200, 'views': 75000},
            'timestamp': '2024-01-15T14:30:00Z',
            'duration': 45.0,
            'aspect_ratio': '9:16'
        },
        {
            'platform': 'instagram',
            'content_type': 'carousel',
            'caption': 'Swipe for my morning routine tips! 💫 Which tip will you try? #morningroutine #productivity #lifestyle',
            'engagement_metrics': {'likes': 8500, 'comments': 120, 'shares': 80, 'views': 25000},
            'timestamp': '2024-01-16T09:00:00Z',
            'duration': None,
            'aspect_ratio': '1:1'
        }
    ]
    
    # Analyze competitor
    competitor_name = "CreatorX"
    profile = await analyzer.analyze_competitor_content(sample_data, competitor_name)
    
    print(f"\n=== Analysis Results for {competitor_name} ===")
    print(f"Content analyzed: {profile.total_content_analyzed}")
    print(f"Platforms: {', '.join(profile.platforms)}")
    print(f"Overall performance: {profile.average_performance.get('overall_performance', 0):.2%}")
    print(f"Strengths: {', '.join(profile.strengths)}")
    print(f"Opportunities: {', '.join(profile.opportunities[:3])}")
    
    # Generate insights
    insights = await analyzer.generate_competitive_insights(competitor_name)
    print(f"\n=== Key Insights ===")
    for insight in insights['key_insights']:
        print(f"• {insight}")
    
    print(f"\n=== Action Recommendations ===")
    for recommendation in insights['action_recommendations']:
        print(f"• {recommendation}")

if __name__ == "__main__":
    asyncio.run(main())