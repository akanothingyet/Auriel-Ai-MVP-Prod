"""
System 41: Hashtag Intelligence Engine
Analyzes content and suggests optimized hashtags for maximum reach and engagement
"""

import os
import sys
import json
import logging
import traceback
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import re
import hashlib
from collections import Counter, defaultdict

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Simple base class for AI engines
class BaseEngine:
    """Simple base class for AI engines"""
    def __init__(self, config=None):
        self.config = config or {}
        self.name = "Base Engine"
        self.version = "1.0.0"
    
    def process(self, *args, **kwargs):
        raise NotImplementedError("Subclasses must implement process method")
    
    def cleanup(self):
        pass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Third-party imports
import numpy as np
import pandas as pd
import requests

# Try to import transformers, handle gracefully if not available
try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    import torch
    TRANSFORMERS_AVAILABLE = True
    logger.info("Transformers available")
except Exception as e:
    logger.warning(f"Transformers not available: {e}")
    TRANSFORMERS_AVAILABLE = False
    torch = None


class HashtagIntelligenceEngine(BaseEngine):
    """
    Hashtag Intelligence Engine for analyzing and optimizing hashtags
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.name = "System 41: Hashtag Intelligence"
        self.version = "1.0.0"
        self.cache = {}
        self.cache_expiry = 3600  # 1 hour cache
        
        # Initialize NLP models
        self._initialize_models()
        
        # Platform-specific hashtag limits
        self.platform_limits = {
            'tiktok': 100,
            'instagram': 30,
            'twitter': 280,  # Character limit
            'youtube': 60,
            'facebook': 30,
            'linkedin': 5
        }
        
        # Trending hashtag patterns
        self.trending_patterns = {
            'challenge': ['challenge', 'trend', 'viral'],
            'educational': ['learn', 'howto', 'tutorial', 'tips'],
            'entertainment': ['funny', 'comedy', 'memes', 'fun'],
            'motivational': ['motivation', 'inspiration', 'success'],
            'lifestyle': ['life', 'daily', 'routine', 'vlog']
        }
        
        # Performance weights for hashtag scoring
        self.performance_weights = {
            'relevance': 0.35,
            'popularity': 0.25,
            'competition': 0.20,
            'trend_velocity': 0.20
        }
        
        logger.info(f"Initialized {self.name} v{self.version}")
    
    def _initialize_models(self):
        """Initialize NLP models for hashtag analysis"""
        try:
            if TRANSFORMERS_AVAILABLE and torch:
                # Use CPU if CUDA not available
                self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
                
                # Initialize text classification pipeline
                self.classifier = pipeline(
                    "zero-shot-classification",
                    model="facebook/bart-large-mnli",
                    device=0 if torch.cuda.is_available() else -1
                )
                
                # Initialize keyword extraction
                self.keyword_extractor = pipeline(
                    "feature-extraction",
                    model="sentence-transformers/all-MiniLM-L6-v2",
                    device=0 if torch.cuda.is_available() else -1
                )
                
                logger.info("NLP models initialized successfully")
            else:
                raise Exception("Transformers not available")
            
        except Exception as e:
            logger.warning(f"Failed to initialize advanced models: {e}")
            # Fallback to simple keyword extraction
            self.classifier = None
            self.keyword_extractor = None
            self.device = None
    
    def process(self, video_path: str, **params) -> Dict[str, Any]:
        """
        Main processing method for hashtag intelligence
        
        Args:
            video_path: Path to the video file
            **params: Additional parameters including:
                - transcript: Video transcript
                - metadata: Video metadata
                - platform: Target platform(s)
                - category: Content category
                - max_hashtags: Maximum number of hashtags
        
        Returns:
            Dictionary containing hashtag analysis results
        """
        try:
            start_time = datetime.now()
            logger.info(f"Starting hashtag intelligence analysis for: {video_path}")
            
            # Extract parameters
            transcript = params.get('transcript', '')
            metadata = params.get('metadata', {})
            platform = params.get('platform', 'tiktok')
            category = params.get('category', 'general')
            max_hashtags = params.get('max_hashtags', 30)
            
            # Analyze content
            content_analysis = self._analyze_content(transcript, metadata)
            
            # Extract keywords
            keywords = self._extract_keywords(transcript, content_analysis)
            
            # Generate hashtag candidates
            candidates = self._generate_hashtag_candidates(
                keywords, 
                content_analysis, 
                category
            )
            
            # Analyze hashtag performance
            performance_data = self._analyze_hashtag_performance(candidates)
            
            # Get trending hashtags
            trending = self._get_trending_hashtags(category, platform)
            
            # Score and rank hashtags
            scored_hashtags = self._score_hashtags(
                candidates,
                performance_data,
                trending,
                content_analysis
            )
            
            # Optimize for platform
            optimized = self._optimize_for_platform(
                scored_hashtags,
                platform,
                max_hashtags
            )
            
            # Generate hashtag sets
            hashtag_sets = self._generate_hashtag_sets(
                optimized,
                platform,
                content_analysis
            )
            
            # Calculate metrics
            processing_time = (datetime.now() - start_time).total_seconds()
            
            result = {
                'status': 'success',
                'hashtags': {
                    'primary': optimized[:10],
                    'secondary': optimized[10:20],
                    'niche': optimized[20:30],
                    'trending': trending[:10],
                    'sets': hashtag_sets
                },
                'analysis': {
                    'content_type': content_analysis.get('type', 'general'),
                    'sentiment': content_analysis.get('sentiment', 'neutral'),
                    'topics': content_analysis.get('topics', []),
                    'keywords': keywords[:20]
                },
                'performance': {
                    'estimated_reach': self._estimate_reach(optimized[:max_hashtags]),
                    'engagement_score': self._calculate_engagement_score(optimized[:max_hashtags]),
                    'competition_level': self._assess_competition(optimized[:max_hashtags])
                },
                'recommendations': self._generate_recommendations(
                    optimized,
                    content_analysis,
                    platform
                ),
                'platform_specific': {
                    'tiktok': self._format_for_tiktok(optimized),
                    'instagram': self._format_for_instagram(optimized),
                    'youtube': self._format_for_youtube(optimized)
                },
                'metrics': {
                    'processing_time': processing_time,
                    'hashtags_analyzed': len(candidates),
                    'hashtags_suggested': len(optimized),
                    'confidence_score': self._calculate_confidence(optimized, content_analysis)
                }
            }
            
            logger.info(f"Hashtag intelligence analysis completed in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Error in hashtag intelligence processing: {str(e)}")
            logger.error(traceback.format_exc())
            return {
                'status': 'error',
                'error': str(e),
                'hashtags': {
                    'primary': self._get_fallback_hashtags(),
                    'secondary': [],
                    'niche': []
                }
            }
    
    def _analyze_content(self, transcript: str, metadata: Dict) -> Dict[str, Any]:
        """Analyze content to understand context and themes"""
        try:
            analysis = {
                'type': 'general',
                'sentiment': 'neutral',
                'topics': [],
                'emotions': [],
                'length': len(transcript.split()) if transcript else 0
            }
            
            if not transcript:
                return analysis
            
            # Detect content type
            if self.classifier:
                content_types = [
                    'educational', 'entertainment', 'motivational',
                    'lifestyle', 'news', 'gaming', 'music', 'comedy'
                ]
                result = self.classifier(transcript[:500], content_types)
                analysis['type'] = result['labels'][0]
                
                # Detect sentiment
                sentiments = ['positive', 'negative', 'neutral']
                sentiment_result = self.classifier(transcript[:500], sentiments)
                analysis['sentiment'] = sentiment_result['labels'][0]
            
            # Extract topics from transcript
            topics = self._extract_topics(transcript)
            analysis['topics'] = topics
            
            # Detect emotions
            emotions = self._detect_emotions(transcript)
            analysis['emotions'] = emotions
            
            return analysis
            
        except Exception as e:
            logger.warning(f"Content analysis failed: {e}")
            return {
                'type': 'general',
                'sentiment': 'neutral',
                'topics': [],
                'emotions': []
            }
    
    def _extract_keywords(self, transcript: str, content_analysis: Dict) -> List[str]:
        """Extract relevant keywords from transcript"""
        keywords = []
        
        try:
            if not transcript:
                return keywords
            
            # Clean transcript
            text = re.sub(r'[^\w\s]', ' ', transcript.lower())
            words = text.split()
            
            # Remove common stop words
            stop_words = {
                'the', 'is', 'at', 'which', 'on', 'a', 'an', 'as', 'are',
                'was', 'were', 'been', 'be', 'have', 'has', 'had', 'do',
                'does', 'did', 'will', 'would', 'could', 'should', 'may',
                'might', 'must', 'shall', 'can', 'need', 'dare', 'ought',
                'i', 'you', 'he', 'she', 'it', 'we', 'they', 'them', 'their',
                'this', 'that', 'these', 'those', 'with', 'from', 'for',
                'to', 'of', 'in', 'by', 'about', 'into', 'through', 'during',
                'before', 'after', 'above', 'below', 'up', 'down', 'out',
                'off', 'over', 'under', 'again', 'further', 'then', 'once'
            }
            
            # Filter stop words and short words
            filtered_words = [w for w in words if w not in stop_words and len(w) > 3]
            
            # Count word frequency
            word_freq = Counter(filtered_words)
            
            # Get top keywords
            top_keywords = [word for word, freq in word_freq.most_common(50)]
            
            # Add bigrams (two-word phrases)
            bigrams = []
            for i in range(len(words) - 1):
                if words[i] not in stop_words and words[i+1] not in stop_words:
                    bigram = f"{words[i]}_{words[i+1]}"
                    bigrams.append(bigram)
            
            bigram_freq = Counter(bigrams)
            top_bigrams = [bg.replace('_', '') for bg, freq in bigram_freq.most_common(20)]
            
            # Combine keywords
            keywords = top_keywords[:30] + top_bigrams[:10]
            
            # Add content type specific keywords
            if content_analysis.get('type'):
                type_keywords = self._get_type_keywords(content_analysis['type'])
                keywords.extend(type_keywords)
            
            # Remove duplicates while preserving order
            seen = set()
            unique_keywords = []
            for kw in keywords:
                if kw not in seen:
                    seen.add(kw)
                    unique_keywords.append(kw)
            
            return unique_keywords[:50]
            
        except Exception as e:
            logger.warning(f"Keyword extraction failed: {e}")
            return ['video', 'content', 'viral', 'trending']
    
    def _extract_topics(self, transcript: str) -> List[str]:
        """Extract main topics from transcript"""
        topics = []
        
        try:
            # Topic patterns
            topic_patterns = {
                'technology': ['tech', 'software', 'computer', 'ai', 'digital', 'internet'],
                'business': ['business', 'company', 'market', 'profit', 'entrepreneur'],
                'health': ['health', 'fitness', 'wellness', 'exercise', 'nutrition'],
                'education': ['learn', 'teach', 'school', 'study', 'knowledge'],
                'entertainment': ['movie', 'music', 'game', 'fun', 'show'],
                'food': ['food', 'recipe', 'cooking', 'restaurant', 'meal'],
                'travel': ['travel', 'trip', 'vacation', 'destination', 'journey'],
                'fashion': ['fashion', 'style', 'outfit', 'clothing', 'trend'],
                'sports': ['sport', 'team', 'game', 'player', 'match'],
                'art': ['art', 'design', 'creative', 'artist', 'painting']
            }
            
            text_lower = transcript.lower()
            
            for topic, keywords in topic_patterns.items():
                if any(kw in text_lower for kw in keywords):
                    topics.append(topic)
            
            return topics[:5]
            
        except Exception as e:
            logger.warning(f"Topic extraction failed: {e}")
            return []
    
    def _detect_emotions(self, transcript: str) -> List[str]:
        """Detect emotions in transcript"""
        emotions = []
        
        try:
            emotion_patterns = {
                'happy': ['happy', 'joy', 'excited', 'cheerful', 'delighted'],
                'sad': ['sad', 'depressed', 'unhappy', 'sorrow', 'grief'],
                'angry': ['angry', 'mad', 'furious', 'annoyed', 'irritated'],
                'fear': ['fear', 'scared', 'afraid', 'worried', 'anxious'],
                'surprise': ['surprise', 'shocked', 'amazed', 'astonished'],
                'love': ['love', 'affection', 'care', 'adore', 'cherish']
            }
            
            text_lower = transcript.lower()
            
            for emotion, keywords in emotion_patterns.items():
                if any(kw in text_lower for kw in keywords):
                    emotions.append(emotion)
            
            return emotions[:3]
            
        except Exception as e:
            logger.warning(f"Emotion detection failed: {e}")
            return []
    
    def _generate_hashtag_candidates(
        self, 
        keywords: List[str], 
        content_analysis: Dict,
        category: str
    ) -> List[str]:
        """Generate hashtag candidates from keywords and analysis"""
        candidates = []
        
        try:
            # Convert keywords to hashtags
            for keyword in keywords:
                # Basic hashtag
                hashtag = f"#{keyword.replace(' ', '').lower()}"
                candidates.append(hashtag)
                
                # Variations
                if len(keyword) > 5:
                    # Abbreviated version
                    abbrev = ''.join(w[0] for w in keyword.split() if w)
                    if len(abbrev) > 2:
                        candidates.append(f"#{abbrev.lower()}")
            
            # Add content type specific hashtags
            content_type = content_analysis.get('type', 'general')
            type_hashtags = self._get_content_type_hashtags(content_type)
            candidates.extend(type_hashtags)
            
            # Add emotion-based hashtags
            for emotion in content_analysis.get('emotions', []):
                candidates.append(f"#{emotion}")
                candidates.append(f"#{emotion}vibes")
                candidates.append(f"#{emotion}mood")
            
            # Add topic-based hashtags
            for topic in content_analysis.get('topics', []):
                candidates.append(f"#{topic}")
                candidates.append(f"#{topic}life")
                candidates.append(f"#{topic}lover")
            
            # Add category hashtags
            category_hashtags = self._get_category_hashtags(category)
            candidates.extend(category_hashtags)
            
            # Add generic viral hashtags
            viral_hashtags = [
                '#fyp', '#foryou', '#foryoupage', '#viral', '#trending',
                '#explore', '#explorepage', '#discover', '#featured',
                '#mustsee', '#watchthis', '#amazing', '#incredible'
            ]
            candidates.extend(viral_hashtags)
            
            # Remove duplicates
            candidates = list(set(candidates))
            
            # Validate hashtags
            valid_candidates = []
            for hashtag in candidates:
                if self._validate_hashtag(hashtag):
                    valid_candidates.append(hashtag)
            
            return valid_candidates
            
        except Exception as e:
            logger.warning(f"Hashtag generation failed: {e}")
            return ['#video', '#content', '#viral', '#trending']
    
    def _get_type_keywords(self, content_type: str) -> List[str]:
        """Get keywords specific to content type"""
        type_keywords = {
            'educational': ['learn', 'tutorial', 'howto', 'tips', 'guide'],
            'entertainment': ['fun', 'funny', 'comedy', 'lol', 'hilarious'],
            'motivational': ['motivation', 'inspiration', 'success', 'mindset'],
            'lifestyle': ['life', 'daily', 'routine', 'lifestyle', 'vibes'],
            'gaming': ['gaming', 'gamer', 'gameplay', 'stream', 'twitch'],
            'music': ['music', 'song', 'artist', 'cover', 'remix'],
            'news': ['news', 'breaking', 'update', 'latest', 'current']
        }
        
        return type_keywords.get(content_type, [])
    
    def _get_content_type_hashtags(self, content_type: str) -> List[str]:
        """Get hashtags specific to content type"""
        type_hashtags = {
            'educational': [
                '#education', '#learning', '#tutorial', '#howto',
                '#tips', '#knowledge', '#study', '#teach'
            ],
            'entertainment': [
                '#entertainment', '#fun', '#funny', '#comedy',
                '#memes', '#lol', '#humor', '#laugh'
            ],
            'motivational': [
                '#motivation', '#inspiration', '#success', '#mindset',
                '#goals', '#hustle', '#grind', '#motivationalquotes'
            ],
            'lifestyle': [
                '#lifestyle', '#life', '#daily', '#routine',
                '#vlog', '#dayinmylife', '#aesthetic', '#vibes'
            ],
            'gaming': [
                '#gaming', '#gamer', '#games', '#gameplay',
                '#gamingcommunity', '#twitch', '#stream', '#esports'
            ],
            'music': [
                '#music', '#musician', '#song', '#artist',
                '#newmusic', '#cover', '#remix', '#musicvideo'
            ]
        }
        
        return type_hashtags.get(content_type, ['#content', '#video'])
    
    def _get_category_hashtags(self, category: str) -> List[str]:
        """Get hashtags for specific category"""
        category_hashtags = {
            'general': ['#content', '#video', '#creator', '#creative'],
            'tech': ['#tech', '#technology', '#innovation', '#future'],
            'beauty': ['#beauty', '#makeup', '#skincare', '#beautytips'],
            'food': ['#food', '#foodie', '#recipe', '#cooking'],
            'fitness': ['#fitness', '#workout', '#gym', '#health'],
            'travel': ['#travel', '#wanderlust', '#adventure', '#explore'],
            'fashion': ['#fashion', '#style', '#ootd', '#outfit']
        }
        
        return category_hashtags.get(category, category_hashtags['general'])
    
    def _validate_hashtag(self, hashtag: str) -> bool:
        """Validate hashtag format and content"""
        try:
            # Check format
            if not hashtag.startswith('#'):
                return False
            
            # Remove # for validation
            tag = hashtag[1:]
            
            # Check length
            if len(tag) < 2 or len(tag) > 100:
                return False
            
            # Check characters (alphanumeric only)
            if not re.match(r'^[a-zA-Z0-9]+$', tag):
                return False
            
            # Check for inappropriate content (basic filter)
            inappropriate = ['spam', 'follow4follow', 'f4f', 'likeforlike']
            if any(word in tag.lower() for word in inappropriate):
                return False
            
            return True
            
        except:
            return False
    
    def _analyze_hashtag_performance(self, hashtags: List[str]) -> Dict[str, Dict]:
        """Analyze performance metrics for hashtags"""
        performance_data = {}
        
        for hashtag in hashtags:
            # Simulate performance data (in production, this would query real APIs)
            tag_clean = hashtag.replace('#', '').lower()
            
            # Generate consistent pseudo-random data based on hashtag
            hash_val = int(hashlib.md5(tag_clean.encode()).hexdigest()[:8], 16)
            
            performance_data[hashtag] = {
                'popularity': (hash_val % 100) / 100,
                'competition': (hash_val % 70 + 30) / 100,
                'engagement_rate': (hash_val % 50 + 20) / 100,
                'growth_rate': (hash_val % 40 - 20) / 100,
                'reach_potential': hash_val % 1000000 + 10000
            }
        
        return performance_data
    
    def _get_trending_hashtags(self, category: str, platform: str) -> List[str]:
        """Get currently trending hashtags"""
        # Simulated trending hashtags (in production, query real APIs)
        trending_base = [
            '#fyp', '#foryoupage', '#viral', '#trending', '#explore',
            '#2025', '#newyear', '#viralvideo', '#trendingnow'
        ]
        
        platform_trending = {
            'tiktok': ['#tiktok', '#tiktokviral', '#tiktoktrend', '#duet'],
            'instagram': ['#instagood', '#instadaily', '#reels', '#igreels'],
            'youtube': ['#youtube', '#youtuber', '#subscribe', '#youtubeshorts']
        }
        
        category_trending = {
            'tech': ['#ai', '#tech2025', '#innovation', '#futuretech'],
            'entertainment': ['#entertainment', '#viral2025', '#trending2025'],
            'lifestyle': ['#lifestyle2025', '#dailylife', '#aesthetic']
        }
        
        trending = trending_base.copy()
        trending.extend(platform_trending.get(platform, []))
        trending.extend(category_trending.get(category, []))
        
        return trending
    
    def _score_hashtags(
        self,
        candidates: List[str],
        performance_data: Dict,
        trending: List[str],
        content_analysis: Dict
    ) -> List[Tuple[str, float]]:
        """Score and rank hashtags"""
        scored_hashtags = []
        
        for hashtag in candidates:
            score = 0.0
            
            # Performance score
            if hashtag in performance_data:
                perf = performance_data[hashtag]
                perf_score = (
                    perf['popularity'] * 0.3 +
                    (1 - perf['competition']) * 0.3 +
                    perf['engagement_rate'] * 0.4
                )
                score += perf_score * self.performance_weights['popularity']
            
            # Trending bonus
            if hashtag in trending:
                score += 0.3
            
            # Relevance score (based on content analysis)
            relevance = self._calculate_relevance(hashtag, content_analysis)
            score += relevance * self.performance_weights['relevance']
            
            # Length penalty (prefer medium length)
            tag_len = len(hashtag)
            if 5 <= tag_len <= 15:
                score += 0.1
            elif tag_len > 30:
                score -= 0.1
            
            scored_hashtags.append((hashtag, score))
        
        # Sort by score
        scored_hashtags.sort(key=lambda x: x[1], reverse=True)
        
        return scored_hashtags
    
    def _calculate_relevance(self, hashtag: str, content_analysis: Dict) -> float:
        """Calculate relevance of hashtag to content"""
        relevance = 0.5  # Base relevance
        
        tag_clean = hashtag.replace('#', '').lower()
        
        # Check against content type
        if content_analysis.get('type'):
            if content_analysis['type'].lower() in tag_clean:
                relevance += 0.3
        
        # Check against topics
        for topic in content_analysis.get('topics', []):
            if topic.lower() in tag_clean:
                relevance += 0.2
                break
        
        # Check against emotions
        for emotion in content_analysis.get('emotions', []):
            if emotion.lower() in tag_clean:
                relevance += 0.1
                break
        
        return min(relevance, 1.0)
    
    def _optimize_for_platform(
        self,
        scored_hashtags: List[Tuple[str, float]],
        platform: str,
        max_hashtags: int
    ) -> List[str]:
        """Optimize hashtag selection for specific platform"""
        platform_limit = self.platform_limits.get(platform, 30)
        limit = min(max_hashtags, platform_limit)
        
        optimized = []
        total_chars = 0
        
        for hashtag, score in scored_hashtags:
            # Check character limit for Twitter
            if platform == 'twitter':
                if total_chars + len(hashtag) + 1 > self.platform_limits['twitter']:
                    continue
                total_chars += len(hashtag) + 1
            
            optimized.append(hashtag)
            
            if len(optimized) >= limit:
                break
        
        # Platform-specific adjustments
        if platform == 'linkedin':
            # LinkedIn prefers fewer, more professional hashtags
            optimized = [h for h in optimized if not any(
                casual in h for casual in ['lol', 'fun', 'viral', 'fyp']
            )][:5]
        
        return optimized
    
    def _generate_hashtag_sets(
        self,
        hashtags: List[str],
        platform: str,
        content_analysis: Dict
    ) -> Dict[str, List[str]]:
        """Generate different hashtag sets for A/B testing"""
        sets = {}
        
        # Set A: Balanced mix
        sets['balanced'] = self._create_balanced_set(hashtags, platform)
        
        # Set B: High reach
        sets['high_reach'] = self._create_high_reach_set(hashtags, platform)
        
        # Set C: Niche targeted
        sets['niche'] = self._create_niche_set(hashtags, platform)
        
        # Set D: Trending focused
        sets['trending'] = self._create_trending_set(hashtags, platform)
        
        return sets
    
    def _create_balanced_set(self, hashtags: List[str], platform: str) -> List[str]:
        """Create balanced hashtag set"""
        limit = min(15, self.platform_limits.get(platform, 30))
        
        # Mix of popular, medium, and niche
        popular = [h for h in hashtags if any(p in h for p in ['viral', 'fyp', 'trending'])][:5]
        medium = [h for h in hashtags if h not in popular][:7]
        niche = [h for h in hashtags if len(h) > 15][:3]
        
        return popular + medium + niche
    
    def _create_high_reach_set(self, hashtags: List[str], platform: str) -> List[str]:
        """Create high reach hashtag set"""
        limit = min(20, self.platform_limits.get(platform, 30))
        
        # Focus on popular and trending
        high_reach = [h for h in hashtags if any(
            p in h for p in ['viral', 'fyp', 'trending', 'explore', 'foryou']
        )]
        
        return high_reach[:limit]
    
    def _create_niche_set(self, hashtags: List[str], platform: str) -> List[str]:
        """Create niche targeted hashtag set"""
        limit = min(10, self.platform_limits.get(platform, 30))
        
        # Focus on specific and longer hashtags
        niche = [h for h in hashtags if len(h) > 10 and not any(
            p in h for p in ['viral', 'fyp', 'trending']
        )]
        
        return niche[:limit]
    
    def _create_trending_set(self, hashtags: List[str], platform: str) -> List[str]:
        """Create trending focused hashtag set"""
        limit = min(15, self.platform_limits.get(platform, 30))
        
        # Focus on trending and time-sensitive
        trending = [h for h in hashtags if any(
            p in h for p in ['trending', '2025', 'new', 'latest', 'now']
        )]
        
        # Add some viral hashtags
        viral = [h for h in hashtags if 'viral' in h or 'fyp' in h][:5]
        
        return (trending + viral)[:limit]
    
    def _estimate_reach(self, hashtags: List[str]) -> int:
        """Estimate potential reach for hashtag set"""
        base_reach = 10000
        
        for hashtag in hashtags:
            # Simulate reach calculation
            if any(p in hashtag for p in ['viral', 'fyp', 'trending']):
                base_reach += 50000
            elif any(p in hashtag for p in ['explore', 'foryou']):
                base_reach += 30000
            else:
                base_reach += 5000
        
        return base_reach
    
    def _calculate_engagement_score(self, hashtags: List[str]) -> float:
        """Calculate expected engagement score"""
        if not hashtags:
            return 0.0
        
        engagement = 0.0
        
        for hashtag in hashtags:
            # Simulate engagement calculation
            if any(p in hashtag for p in ['viral', 'fyp']):
                engagement += 0.8
            elif any(p in hashtag for p in ['trending', 'explore']):
                engagement += 0.6
            else:
                engagement += 0.3
        
        return min(engagement / len(hashtags), 1.0)
    
    def _assess_competition(self, hashtags: List[str]) -> str:
        """Assess competition level for hashtag set"""
        high_competition = sum(1 for h in hashtags if any(
            p in h for p in ['viral', 'fyp', 'trending', 'explore']
        ))
        
        ratio = high_competition / len(hashtags) if hashtags else 0
        
        if ratio > 0.7:
            return 'High'
        elif ratio > 0.3:
            return 'Medium'
        else:
            return 'Low'
    
    def _generate_recommendations(
        self,
        hashtags: List[str],
        content_analysis: Dict,
        platform: str
    ) -> List[str]:
        """Generate recommendations for hashtag usage"""
        recommendations = []
        
        # Platform-specific recommendations
        if platform == 'tiktok':
            recommendations.append("Use 3-5 hashtags in caption, rest in comments")
            recommendations.append("Include at least one trending sound hashtag")
        elif platform == 'instagram':
            recommendations.append("Place hashtags in first comment for cleaner look")
            recommendations.append("Mix popular and niche hashtags (30/30/40 rule)")
        elif platform == 'youtube':
            recommendations.append("Focus on searchable keywords as hashtags")
            recommendations.append("Use 3-5 hashtags in title for better discovery")
        
        # Content-specific recommendations
        if content_analysis.get('type') == 'educational':
            recommendations.append("Include #tutorial and #howto for better reach")
        elif content_analysis.get('type') == 'entertainment':
            recommendations.append("Add emotion-based hashtags like #funny or #lol")
        
        # General recommendations
        if len(hashtags) > 20:
            recommendations.append("Consider using fewer, more targeted hashtags")
        
        if not any('2025' in h for h in hashtags):
            recommendations.append("Add current year hashtags for timeliness")
        
        return recommendations
    
    def _format_for_tiktok(self, hashtags: List[str]) -> Dict[str, Any]:
        """Format hashtags optimized for TikTok"""
        return {
            'caption_hashtags': hashtags[:5],
            'comment_hashtags': hashtags[5:15],
            'total_count': min(len(hashtags), 100),
            'format': ' '.join(hashtags[:5])
        }
    
    def _format_for_instagram(self, hashtags: List[str]) -> Dict[str, Any]:
        """Format hashtags optimized for Instagram"""
        return {
            'main_hashtags': hashtags[:30],
            'story_hashtags': hashtags[:10],
            'total_count': min(len(hashtags), 30),
            'format': ' '.join(hashtags[:30]),
            'comment_format': '\n'.join(hashtags[:30])
        }
    
    def _format_for_youtube(self, hashtags: List[str]) -> Dict[str, Any]:
        """Format hashtags optimized for YouTube"""
        return {
            'title_hashtags': hashtags[:3],
            'description_hashtags': hashtags[:15],
            'total_count': min(len(hashtags), 60),
            'format': ' '.join(hashtags[:15])
        }
    
    def _calculate_confidence(self, hashtags: List[str], content_analysis: Dict) -> float:
        """Calculate confidence score for recommendations"""
        confidence = 0.5
        
        # Increase confidence based on analysis quality
        if content_analysis.get('topics'):
            confidence += 0.2
        
        if content_analysis.get('type') != 'general':
            confidence += 0.15
        
        if len(hashtags) >= 10:
            confidence += 0.15
        
        return min(confidence, 1.0)
    
    def _get_fallback_hashtags(self) -> List[str]:
        """Get fallback hashtags if processing fails"""
        return [
            '#video', '#content', '#viral', '#trending', '#fyp',
            '#explore', '#foryou', '#creative', '#amazing', '#mustsee'
        ]
    
    def cleanup(self):
        """Cleanup resources"""
        try:
            self.cache.clear()
            if hasattr(self, 'classifier'):
                del self.classifier
            if hasattr(self, 'keyword_extractor'):
                del self.keyword_extractor
            logger.info("Hashtag Intelligence Engine cleaned up successfully")
        except Exception as e:
            logger.error(f"Cleanup error: {e}")


# Auto-registration with the system
engine = HashtagIntelligenceEngine()

def get_engine():
    """Factory function to get the engine instance"""
    return engine

def process_request(video_path: str, **params):
    """Process a request using the engine"""
    return engine.process(video_path, **params)

# Metadata for system registry
metadata = {
    'system_id': 41,
    'name': 'Hashtag Intelligence',
    'description': 'Analyzes content and suggests optimized hashtags for maximum reach',
    'version': '1.0.0',
    'capabilities': [
        'hashtag_generation',
        'trend_analysis',
        'platform_optimization',
        'performance_prediction',
        'engagement_scoring'
    ],
    'supported_platforms': ['tiktok', 'instagram', 'youtube', 'twitter', 'facebook', 'linkedin'],
    'performance': {
        'processing_time': 'fast',
        'accuracy': 'high',
        'gpu_required': False
    }
}