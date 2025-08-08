"""
Feature Extraction Pipeline for Auriel AI MVP
Extracts meaningful features from video content, metadata, and engagement data for ML/AI analysis
"""

import json
import logging
import asyncio
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import re
import hashlib
from collections import Counter
import math

class FeatureType(Enum):
    TEMPORAL = "temporal"
    ENGAGEMENT = "engagement"
    CONTENT = "content"
    METADATA = "metadata"
    BEHAVIORAL = "behavioral"
    VIRAL = "viral"

class FeatureCategory(Enum):
    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    TEXT = "text"
    VECTOR = "vector"
    BOOLEAN = "boolean"

@dataclass
class Feature:
    """Individual feature definition"""
    name: str
    category: FeatureCategory
    feature_type: FeatureType
    value: Any
    confidence: float = 1.0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

@dataclass
class FeatureSet:
    """Collection of extracted features"""
    source_id: str
    source_type: str
    extraction_timestamp: datetime
    features: List[Feature]
    extraction_method: str
    quality_score: float = 1.0
    
    def get_features_by_type(self, feature_type: FeatureType) -> List[Feature]:
        return [f for f in self.features if f.feature_type == feature_type]
    
    def get_features_by_category(self, category: FeatureCategory) -> List[Feature]:
        return [f for f in self.features if f.category == category]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'source_id': self.source_id,
            'source_type': self.source_type,
            'extraction_timestamp': self.extraction_timestamp.isoformat(),
            'extraction_method': self.extraction_method,
            'quality_score': self.quality_score,
            'features': {
                feature.name: {
                    'value': feature.value,
                    'category': feature.category.value,
                    'type': feature.feature_type.value,
                    'confidence': feature.confidence,
                    'metadata': feature.metadata
                }
                for feature in self.features
            }
        }

class FeatureExtractor:
    """
    Comprehensive feature extraction engine for video content analysis
    Extracts features for ML models, viral prediction, and content understanding
    """
    
    def __init__(self, database_client=None, cache_client=None, config: Optional[Dict] = None):
        """
        Initialize the feature extractor
        
        Args:
            database_client: Database client for storing features
            cache_client: Redis cache for caching extracted features
            config: Feature extraction configuration
        """
        self.db = database_client
        self.cache = cache_client
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Feature extraction statistics
        self.extraction_stats = {
            'total_extractions': 0,
            'successful_extractions': 0,
            'failed_extractions': 0,
            'features_extracted_by_type': {},
            'processing_times': [],
            'quality_scores': []
        }
        
        # Feature extractors registry
        self.extractors = {
            'video_metadata': self._extract_metadata_features,
            'engagement_data': self._extract_engagement_features,
            'content_text': self._extract_content_features,
            'temporal_data': self._extract_temporal_features,
            'viral_signals': self._extract_viral_features,
            'behavioral_patterns': self._extract_behavioral_features
        }
        
        # Initialize feature vocabularies and models
        self._initialize_feature_models()
    
    async def extract_features(self, data: Dict[str, Any], 
                             source_type: str = "video_metadata",
                             feature_types: Optional[List[FeatureType]] = None) -> FeatureSet:
        """
        Extract features from input data
        
        Args:
            data: Input data to extract features from
            source_type: Type of source data
            feature_types: Specific feature types to extract (None for all)
            
        Returns:
            FeatureSet containing extracted features
        """
        start_time = datetime.now()
        
        try:
            features = []
            source_id = data.get('id', f"unknown_{hash(str(data))}")
            
            # Extract features based on source type
            if source_type in self.extractors:
                extracted_features = await self.extractors[source_type](data, feature_types)
                features.extend(extracted_features)
            
            # Extract cross-cutting features
            cross_features = await self._extract_cross_cutting_features(data, feature_types)
            features.extend(cross_features)
            
            # Calculate quality score
            quality_score = self._calculate_feature_quality(features)
            
            # Create feature set
            feature_set = FeatureSet(
                source_id=source_id,
                source_type=source_type,
                extraction_timestamp=datetime.now(),
                features=features,
                extraction_method=f"automated_{source_type}",
                quality_score=quality_score
            )
            
            # Update statistics
            processing_time = (datetime.now() - start_time).total_seconds()
            self._update_extraction_stats(len(features), processing_time, quality_score, True)
            
            self.logger.info(f"Extracted {len(features)} features with quality score {quality_score:.2f}")
            
            return feature_set
            
        except Exception as e:
            self.logger.error(f"Error extracting features: {e}")
            self._update_extraction_stats(0, 0, 0, False)
            
            # Return empty feature set
            return FeatureSet(
                source_id=data.get('id', 'error'),
                source_type=source_type,
                extraction_timestamp=datetime.now(),
                features=[],
                extraction_method="failed_extraction",
                quality_score=0.0
            )
    
    async def extract_features_batch(self, data_batch: List[Dict[str, Any]], 
                                   source_type: str = "video_metadata",
                                   parallel_processing: bool = True) -> List[FeatureSet]:
        """
        Extract features from a batch of data records
        
        Args:
            data_batch: List of data records
            source_type: Type of source data
            parallel_processing: Whether to use parallel processing
            
        Returns:
            List of FeatureSets
        """
        if parallel_processing and len(data_batch) > 1:
            # Process in parallel with concurrency limit
            semaphore = asyncio.Semaphore(self.config.get('max_concurrent_extractions', 10))
            
            async def extract_single(data_item):
                async with semaphore:
                    return await self.extract_features(data_item, source_type)
            
            results = await asyncio.gather(
                *[extract_single(item) for item in data_batch],
                return_exceptions=True
            )
            
            # Handle exceptions
            feature_sets = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    self.logger.error(f"Error extracting features from batch item {i}: {result}")
                    feature_sets.append(FeatureSet(
                        source_id=f"error_{i}",
                        source_type=source_type,
                        extraction_timestamp=datetime.now(),
                        features=[],
                        extraction_method="failed_batch_extraction",
                        quality_score=0.0
                    ))
                else:
                    feature_sets.append(result)
            
            return feature_sets
        else:
            # Sequential processing
            return [await self.extract_features(item, source_type) for item in data_batch]
    
    async def _extract_metadata_features(self, data: Dict[str, Any], 
                                       feature_types: Optional[List[FeatureType]] = None) -> List[Feature]:
        """Extract features from video metadata"""
        features = []
        
        if not feature_types or FeatureType.METADATA in feature_types:
            # Basic metadata features
            features.extend([
                Feature("title_length", FeatureCategory.NUMERIC, FeatureType.METADATA, 
                       len(data.get('title', ''))),
                Feature("description_length", FeatureCategory.NUMERIC, FeatureType.METADATA, 
                       len(data.get('description', ''))),
                Feature("duration_seconds", FeatureCategory.NUMERIC, FeatureType.METADATA, 
                       data.get('duration_seconds', 0)),
                Feature("platform", FeatureCategory.CATEGORICAL, FeatureType.METADATA, 
                       data.get('platform', 'unknown')),
                Feature("has_thumbnail", FeatureCategory.BOOLEAN, FeatureType.METADATA, 
                       bool(data.get('thumbnail_url'))),
            ])
            
            # Duration categories
            duration = data.get('duration_seconds', 0)
            if duration > 0:
                if duration <= 30:
                    duration_category = 'short'
                elif duration <= 300:
                    duration_category = 'medium'
                elif duration <= 1800:
                    duration_category = 'long'
                else:
                    duration_category = 'very_long'
                
                features.append(Feature("duration_category", FeatureCategory.CATEGORICAL, 
                                      FeatureType.METADATA, duration_category))
            
            # Creator features
            creator_name = data.get('creator_name', '')
            if creator_name:
                features.extend([
                    Feature("creator_name_length", FeatureCategory.NUMERIC, FeatureType.METADATA, 
                           len(creator_name)),
                    Feature("creator_verified", FeatureCategory.BOOLEAN, FeatureType.METADATA, 
                           self._is_verified_creator(creator_name)),
                ])
            
            # URL features
            url = data.get('url', '')
            if url:
                features.extend([
                    Feature("url_length", FeatureCategory.NUMERIC, FeatureType.METADATA, len(url)),
                    Feature("has_custom_url", FeatureCategory.BOOLEAN, FeatureType.METADATA, 
                           self._has_custom_url(url)),
                ])
        
        return features
    
    async def _extract_engagement_features(self, data: Dict[str, Any], 
                                         feature_types: Optional[List[FeatureType]] = None) -> List[Feature]:
        """Extract engagement-related features"""
        features = []
        
        if not feature_types or FeatureType.ENGAGEMENT in feature_types:
            # Basic engagement metrics
            view_count = data.get('view_count', 0)
            like_count = data.get('like_count', 0)
            comment_count = data.get('comment_count', 0)
            share_count = data.get('share_count', 0)
            
            features.extend([
                Feature("view_count", FeatureCategory.NUMERIC, FeatureType.ENGAGEMENT, view_count),
                Feature("like_count", FeatureCategory.NUMERIC, FeatureType.ENGAGEMENT, like_count),
                Feature("comment_count", FeatureCategory.NUMERIC, FeatureType.ENGAGEMENT, comment_count),
                Feature("share_count", FeatureCategory.NUMERIC, FeatureType.ENGAGEMENT, share_count),
            ])
            
            # Engagement ratios
            if view_count > 0:
                features.extend([
                    Feature("like_rate", FeatureCategory.NUMERIC, FeatureType.ENGAGEMENT, 
                           like_count / view_count),
                    Feature("comment_rate", FeatureCategory.NUMERIC, FeatureType.ENGAGEMENT, 
                           comment_count / view_count),
                ])
                
                if share_count > 0:
                    features.append(Feature("share_rate", FeatureCategory.NUMERIC, FeatureType.ENGAGEMENT, 
                                          share_count / view_count))
            
            # Engagement velocity (views per day since upload)
            if data.get('upload_date'):
                try:
                    from dateutil.parser import parse
                    upload_date = parse(data['upload_date'])
                    days_since_upload = max(1, (datetime.now(upload_date.tzinfo) - upload_date).days)
                    velocity = view_count / days_since_upload
                    
                    features.append(Feature("engagement_velocity", FeatureCategory.NUMERIC, 
                                          FeatureType.ENGAGEMENT, velocity))
                except:
                    pass
            
            # Engagement categories
            total_engagement = like_count + comment_count + share_count
            if total_engagement > 0:
                if total_engagement < 100:
                    engagement_tier = 'low'
                elif total_engagement < 1000:
                    engagement_tier = 'medium'
                elif total_engagement < 10000:
                    engagement_tier = 'high'
                else:
                    engagement_tier = 'viral'
                
                features.append(Feature("engagement_tier", FeatureCategory.CATEGORICAL, 
                                      FeatureType.ENGAGEMENT, engagement_tier))
        
        return features
    
    async def _extract_content_features(self, data: Dict[str, Any], 
                                      feature_types: Optional[List[FeatureType]] = None) -> List[Feature]:
        """Extract content-based features"""
        features = []
        
        if not feature_types or FeatureType.CONTENT in feature_types:
            title = data.get('title', '')
            description = data.get('description', '')
            tags = data.get('tags', [])
            hashtags = data.get('hashtags', [])
            
            # Text analysis features
            if title:
                features.extend([
                    Feature("title_word_count", FeatureCategory.NUMERIC, FeatureType.CONTENT, 
                           len(title.split())),
                    Feature("title_caps_ratio", FeatureCategory.NUMERIC, FeatureType.CONTENT, 
                           self._calculate_caps_ratio(title)),
                    Feature("title_exclamation_count", FeatureCategory.NUMERIC, FeatureType.CONTENT,
                           title.count('!')),
                    Feature("title_question_count", FeatureCategory.NUMERIC, FeatureType.CONTENT,
                           title.count('?')),
                    Feature("title_has_numbers", FeatureCategory.BOOLEAN, FeatureType.CONTENT,
                           bool(re.search(r'\d', title))),
                ])
                
                # Sentiment analysis (simplified)
                sentiment_score = self._analyze_sentiment_simple(title)
                features.append(Feature("title_sentiment", FeatureCategory.NUMERIC, FeatureType.CONTENT,
                                      sentiment_score))
            
            if description:
                features.extend([
                    Feature("description_word_count", FeatureCategory.NUMERIC, FeatureType.CONTENT,
                           len(description.split())),
                    Feature("description_line_count", FeatureCategory.NUMERIC, FeatureType.CONTENT,
                           len(description.split('\n'))),
                    Feature("description_url_count", FeatureCategory.NUMERIC, FeatureType.CONTENT,
                           len(re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', description))),
                ])
            
            # Tag analysis
            if tags:
                features.extend([
                    Feature("tag_count", FeatureCategory.NUMERIC, FeatureType.CONTENT, len(tags)),
                    Feature("avg_tag_length", FeatureCategory.NUMERIC, FeatureType.CONTENT,
                           sum(len(tag) for tag in tags) / len(tags) if tags else 0),
                ])
            
            if hashtags:
                features.extend([
                    Feature("hashtag_count", FeatureCategory.NUMERIC, FeatureType.CONTENT, len(hashtags)),
                    Feature("hashtag_diversity", FeatureCategory.NUMERIC, FeatureType.CONTENT,
                           len(set(hashtags)) / len(hashtags) if hashtags else 0),
                ])
            
            # Content category detection
            content_category = self._detect_content_category(title, description, tags)
            features.append(Feature("content_category", FeatureCategory.CATEGORICAL, 
                                  FeatureType.CONTENT, content_category))
            
            # Language detection (simplified)
            language = self._detect_language_simple(title + ' ' + description)
            features.append(Feature("detected_language", FeatureCategory.CATEGORICAL, 
                                  FeatureType.CONTENT, language))
        
        return features
    
    async def _extract_temporal_features(self, data: Dict[str, Any], 
                                       feature_types: Optional[List[FeatureType]] = None) -> List[Feature]:
        """Extract temporal features"""
        features = []
        
        if not feature_types or FeatureType.TEMPORAL in feature_types:
            upload_date_str = data.get('upload_date')
            if upload_date_str:
                try:
                    from dateutil.parser import parse
                    upload_date = parse(upload_date_str)
                    
                    # Time-based features
                    features.extend([
                        Feature("upload_hour", FeatureCategory.NUMERIC, FeatureType.TEMPORAL, 
                               upload_date.hour),
                        Feature("upload_day_of_week", FeatureCategory.NUMERIC, FeatureType.TEMPORAL,
                               upload_date.weekday()),
                        Feature("upload_month", FeatureCategory.NUMERIC, FeatureType.TEMPORAL,
                               upload_date.month),
                        Feature("upload_year", FeatureCategory.NUMERIC, FeatureType.TEMPORAL,
                               upload_date.year),
                    ])
                    
                    # Categorical time features
                    if upload_date.hour < 6:
                        time_of_day = 'late_night'
                    elif upload_date.hour < 12:
                        time_of_day = 'morning'
                    elif upload_date.hour < 18:
                        time_of_day = 'afternoon'
                    else:
                        time_of_day = 'evening'
                    
                    features.append(Feature("time_of_day", FeatureCategory.CATEGORICAL, 
                                          FeatureType.TEMPORAL, time_of_day))
                    
                    # Weekend vs weekday
                    is_weekend = upload_date.weekday() >= 5
                    features.append(Feature("is_weekend", FeatureCategory.BOOLEAN, 
                                          FeatureType.TEMPORAL, is_weekend))
                    
                    # Age of content
                    age_days = (datetime.now(upload_date.tzinfo) - upload_date).days
                    features.extend([
                        Feature("content_age_days", FeatureCategory.NUMERIC, FeatureType.TEMPORAL, age_days),
                        Feature("is_recent", FeatureCategory.BOOLEAN, FeatureType.TEMPORAL, age_days <= 7),
                    ])
                    
                except Exception as e:
                    self.logger.warning(f"Error parsing upload date: {e}")
        
        return features
    
    async def _extract_viral_features(self, data: Dict[str, Any], 
                                    feature_types: Optional[List[FeatureType]] = None) -> List[Feature]:
        """Extract features that correlate with viral potential"""
        features = []
        
        if not feature_types or FeatureType.VIRAL in feature_types:
            # Viral indicators from title
            title = data.get('title', '').lower()
            viral_keywords = ['viral', 'trending', 'amazing', 'shocking', 'incredible', 'unbelievable', 
                            'epic', 'crazy', 'insane', 'mindblowing', 'ultimate', 'best ever']
            
            viral_keyword_count = sum(1 for keyword in viral_keywords if keyword in title)
            features.append(Feature("viral_keywords_in_title", FeatureCategory.NUMERIC, 
                                  FeatureType.VIRAL, viral_keyword_count))
            
            # Clickbait indicators
            clickbait_patterns = [
                r'\d+ \w+ that will',
                r'you won\'t believe',
                r'this will \w+ you',
                r'number \d+ will',
                r'wait for it',
                r'what happens next'
            ]
            
            clickbait_score = sum(1 for pattern in clickbait_patterns 
                                if re.search(pattern, title, re.IGNORECASE))
            features.append(Feature("clickbait_score", FeatureCategory.NUMERIC, 
                                  FeatureType.VIRAL, clickbait_score))
            
            # Engagement ratios that indicate viral potential
            view_count = data.get('view_count', 0)
            like_count = data.get('like_count', 0)
            share_count = data.get('share_count', 0)
            comment_count = data.get('comment_count', 0)
            
            if view_count > 0:
                # High engagement rate indicates viral potential
                total_engagement = like_count + share_count + comment_count
                engagement_rate = total_engagement / view_count
                
                features.extend([
                    Feature("total_engagement_rate", FeatureCategory.NUMERIC, FeatureType.VIRAL, 
                           engagement_rate),
                    Feature("high_engagement", FeatureCategory.BOOLEAN, FeatureType.VIRAL, 
                           engagement_rate > 0.1),  # 10% engagement is high
                ])
                
                # Share rate is particularly important for virality
                if share_count > 0:
                    share_rate = share_count / view_count
                    features.extend([
                        Feature("share_rate", FeatureCategory.NUMERIC, FeatureType.VIRAL, share_rate),
                        Feature("highly_shareable", FeatureCategory.BOOLEAN, FeatureType.VIRAL, 
                               share_rate > 0.05),  # 5% share rate is high
                    ])
            
            # Growth velocity
            if data.get('upload_date'):
                try:
                    from dateutil.parser import parse
                    upload_date = parse(data['upload_date'])
                    hours_since_upload = max(1, (datetime.now(upload_date.tzinfo) - upload_date).total_seconds() / 3600)
                    
                    if hours_since_upload <= 24:  # Within first 24 hours
                        early_views = view_count
                        early_engagement = like_count + comment_count + share_count
                        
                        features.extend([
                            Feature("early_view_velocity", FeatureCategory.NUMERIC, FeatureType.VIRAL,
                                   early_views / hours_since_upload),
                            Feature("early_engagement_velocity", FeatureCategory.NUMERIC, FeatureType.VIRAL,
                                   early_engagement / hours_since_upload),
                        ])
                except:
                    pass
            
            # Platform-specific viral indicators
            platform = data.get('platform', '').lower()
            if platform == 'tiktok':
                # TikTok-specific viral features
                hashtags = data.get('hashtags', [])
                trending_hashtags = ['fyp', 'foryou', 'viral', 'trending', 'foryoupage']
                trending_hashtag_count = sum(1 for tag in hashtags if tag.lower() in trending_hashtags)
                
                features.append(Feature("trending_hashtag_count", FeatureCategory.NUMERIC, 
                                      FeatureType.VIRAL, trending_hashtag_count))
            
            # Overall viral potential score
            viral_score = self._calculate_viral_potential_score(data)
            features.append(Feature("viral_potential_score", FeatureCategory.NUMERIC, 
                                  FeatureType.VIRAL, viral_score))
        
        return features
    
    async def _extract_behavioral_features(self, data: Dict[str, Any], 
                                         feature_types: Optional[List[FeatureType]] = None) -> List[Feature]:
        """Extract behavioral pattern features"""
        features = []
        
        if not feature_types or FeatureType.BEHAVIORAL in feature_types:
            # Creator behavior patterns
            creator_id = data.get('creator_id')
            if creator_id:
                # Note: In a real implementation, you'd query historical data for the creator
                # For now, we'll extract what we can from current data
                
                creator_name = data.get('creator_name', '')
                features.extend([
                    Feature("creator_name_type", FeatureCategory.CATEGORICAL, FeatureType.BEHAVIORAL,
                           self._classify_creator_name_type(creator_name)),
                    Feature("creator_consistency", FeatureCategory.NUMERIC, FeatureType.BEHAVIORAL,
                           self._estimate_creator_consistency(data)),
                ])
            
            # Content posting patterns (would need historical data)
            platform = data.get('platform', '')
            if platform:
                # Estimated optimal posting time for platform
                optimal_time_score = self._calculate_optimal_timing_score(data)
                features.append(Feature("optimal_timing_score", FeatureCategory.NUMERIC, 
                                      FeatureType.BEHAVIORAL, optimal_time_score))
            
            # Audience behavior indicators
            view_count = data.get('view_count', 0)
            like_count = data.get('like_count', 0)
            comment_count = data.get('comment_count', 0)
            
            if view_count > 0:
                # Comment-to-view ratio indicates audience engagement behavior
                comment_to_view_ratio = comment_count / view_count
                features.append(Feature("audience_engagement_depth", FeatureCategory.NUMERIC,
                                      FeatureType.BEHAVIORAL, comment_to_view_ratio))
                
                # Like-to-view ratio indicates casual engagement
                like_to_view_ratio = like_count / view_count
                features.append(Feature("audience_casual_engagement", FeatureCategory.NUMERIC,
                                      FeatureType.BEHAVIORAL, like_to_view_ratio))
        
        return features
    
    async def _extract_cross_cutting_features(self, data: Dict[str, Any], 
                                            feature_types: Optional[List[FeatureType]] = None) -> List[Feature]:
        """Extract features that span multiple categories"""
        features = []
        
        # Quality indicators
        overall_quality_score = self._calculate_content_quality_score(data)
        features.append(Feature("content_quality_score", FeatureCategory.NUMERIC, 
                              FeatureType.METADATA, overall_quality_score))
        
        # Completeness score
        completeness_score = self._calculate_data_completeness(data)
        features.append(Feature("data_completeness", FeatureCategory.NUMERIC, 
                              FeatureType.METADATA, completeness_score))
        
        # Cross-platform normalization score
        normalization_score = self._calculate_normalization_quality(data)
        features.append(Feature("normalization_quality", FeatureCategory.NUMERIC, 
                              FeatureType.METADATA, normalization_score))
        
        return features
    
    # Utility methods for feature calculation
    def _calculate_caps_ratio(self, text: str) -> float:
        """Calculate ratio of capital letters in text"""
        if not text:
            return 0.0
        
        caps_count = sum(1 for c in text if c.isupper())
        return caps_count / len(text)
    
    def _analyze_sentiment_simple(self, text: str) -> float:
        """Simple sentiment analysis (returns score between -1 and 1)"""
        if not text:
            return 0.0
        
        positive_words = ['amazing', 'awesome', 'great', 'excellent', 'fantastic', 'wonderful', 
                         'incredible', 'outstanding', 'perfect', 'brilliant']
        negative_words = ['terrible', 'awful', 'horrible', 'bad', 'worst', 'disappointing',
                         'frustrating', 'annoying', 'useless', 'pathetic']
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        total_words = len(text.split())
        if total_words == 0:
            return 0.0
        
        sentiment_score = (positive_count - negative_count) / total_words
        return max(-1.0, min(1.0, sentiment_score))
    
    def _detect_content_category(self, title: str, description: str, tags: List[str]) -> str:
        """Detect content category based on text analysis"""
        text = f"{title} {description} {' '.join(tags)}".lower()
        
        categories = {
            'gaming': ['game', 'gaming', 'play', 'player', 'level', 'boss', 'fps', 'rpg'],
            'music': ['music', 'song', 'album', 'artist', 'band', 'concert', 'lyrics'],
            'education': ['tutorial', 'learn', 'how to', 'guide', 'tips', 'explain', 'lesson'],
            'entertainment': ['comedy', 'funny', 'humor', 'laugh', 'joke', 'entertainment'],
            'news': ['news', 'breaking', 'report', 'update', 'current', 'today'],
            'sports': ['sports', 'football', 'basketball', 'soccer', 'game', 'match', 'team'],
            'technology': ['tech', 'technology', 'computer', 'software', 'app', 'gadget'],
            'lifestyle': ['lifestyle', 'vlog', 'daily', 'routine', 'life', 'personal']
        }
        
        category_scores = {}
        for category, keywords in categories.items():
            score = sum(1 for keyword in keywords if keyword in text)
            if score > 0:
                category_scores[category] = score
        
        if category_scores:
            return max(category_scores, key=category_scores.get)
        else:
            return 'general'
    
    def _detect_language_simple(self, text: str) -> str:
        """Simple language detection based on character patterns"""
        if not text:
            return 'unknown'
        
        # Very simplified language detection
        if re.search(r'[äöüß]', text.lower()):
            return 'german'
        elif re.search(r'[àáâãäåæçèéêë]', text.lower()):
            return 'french'
        elif re.search(r'[ñáéíóúü]', text.lower()):
            return 'spanish'
        elif re.search(r'[а-яё]', text.lower()):
            return 'russian'
        elif re.search(r'[一-龯]', text):
            return 'chinese'
        elif re.search(r'[ひらがなカタカナ]', text):
            return 'japanese'
        else:
            return 'english'  # Default assumption
    
    def _is_verified_creator(self, creator_name: str) -> bool:
        """Check if creator appears to be verified (simple heuristics)"""
        # In real implementation, this would check against a database
        # For now, use simple heuristics
        verified_indicators = ['✓', '✔', 'verified', 'official']
        return any(indicator in creator_name.lower() for indicator in verified_indicators)
    
    def _has_custom_url(self, url: str) -> bool:
        """Check if URL appears to be customized"""
        # Simple check for custom URLs vs auto-generated IDs
        if 'youtube.com' in url:
            return '/c/' in url or '/user/' in url
        elif 'tiktok.com' in url:
            return not re.search(r'/@[\w\.]+$', url)
        else:
            return False
    
    def _calculate_viral_potential_score(self, data: Dict[str, Any]) -> float:
        """Calculate overall viral potential score"""
        score = 0.0
        
        # Engagement metrics (40% of score)
        view_count = data.get('view_count', 0)
        like_count = data.get('like_count', 0)
        share_count = data.get('share_count', 0)
        comment_count = data.get('comment_count', 0)
        
        if view_count > 0:
            engagement_rate = (like_count + share_count + comment_count) / view_count
            score += min(0.4, engagement_rate * 4)  # Cap at 0.4
        
        # Content quality indicators (30% of score)
        title = data.get('title', '')
        if title:
            title_score = 0
            # Length optimization
            if 30 <= len(title) <= 100:
                title_score += 0.1
            # Emotional words
            emotional_words = ['amazing', 'incredible', 'shocking', 'unbelievable']
            if any(word in title.lower() for word in emotional_words):
                title_score += 0.1
            # Numbers in title
            if re.search(r'\d+', title):
                title_score += 0.05
            # Questions
            if '?' in title:
                title_score += 0.05
            
            score += min(0.3, title_score)
        
        # Timing factors (20% of score)
        if data.get('upload_date'):
            try:
                from dateutil.parser import parse
                upload_date = parse(data['upload_date'])
                
                # Recent content gets bonus
                age_hours = (datetime.now(upload_date.tzinfo) - upload_date).total_seconds() / 3600
                if age_hours <= 24:
                    score += 0.1
                elif age_hours <= 168:  # Within a week
                    score += 0.05
                
                # Optimal posting time
                hour = upload_date.hour
                if 18 <= hour <= 22:  # Prime time
                    score += 0.1
                
            except:
                pass
        
        # Platform-specific factors (10% of score)
        platform = data.get('platform', '').lower()
        if platform == 'tiktok':
            hashtags = data.get('hashtags', [])
            if len(hashtags) >= 3:
                score += 0.05
            trending_tags = ['fyp', 'foryou', 'viral']
            if any(tag.lower() in trending_tags for tag in hashtags):
                score += 0.05
        
        return min(1.0, score)
    
    def _classify_creator_name_type(self, creator_name: str) -> str:
        """Classify type of creator name"""
        if not creator_name:
            return 'unknown'
        
        if re.search(r'^[A-Za-z]+\s+[A-Za-z]+$', creator_name):
            return 'full_name'
        elif re.search(r'^\w+$', creator_name):
            return 'username'
        elif 'official' in creator_name.lower():
            return 'official_account'
        elif any(char in creator_name for char in ['✓', '✔']):
            return 'verified_account'
        else:
            return 'branded_name'
    
    def _estimate_creator_consistency(self, data: Dict[str, Any]) -> float:
        """Estimate creator consistency based on available data"""
        # Simplified consistency score based on data completeness
        # In real implementation, would analyze historical posting patterns
        
        consistency_indicators = [
            bool(data.get('title')),
            bool(data.get('description')),
            bool(data.get('thumbnail_url')),
            bool(data.get('tags')),
            data.get('duration_seconds', 0) > 0
        ]
        
        return sum(consistency_indicators) / len(consistency_indicators)
    
    def _calculate_optimal_timing_score(self, data: Dict[str, Any]) -> float:
        """Calculate how well-timed the content posting was"""
        if not data.get('upload_date'):
            return 0.5  # Neutral score
        
        try:
            from dateutil.parser import parse
            upload_date = parse(data['upload_date'])
            
            platform = data.get('platform', '').lower()
            hour = upload_date.hour
            weekday = upload_date.weekday()
            
            # Platform-specific optimal times
            if platform == 'youtube':
                # YouTube optimal: weekdays 2-4 PM, weekends 9-11 AM
                if weekday < 5:  # Weekday
                    if 14 <= hour <= 16:
                        return 1.0
                    elif 12 <= hour <= 18:
                        return 0.8
                else:  # Weekend
                    if 9 <= hour <= 11:
                        return 1.0
                    elif 8 <= hour <= 14:
                        return 0.8
            
            elif platform == 'tiktok':
                # TikTok optimal: 6-10 AM, 7-9 PM
                if 6 <= hour <= 10 or 19 <= hour <= 21:
                    return 1.0
                elif 11 <= hour <= 18:
                    return 0.6
            
            elif platform == 'instagram':
                # Instagram optimal: 11 AM - 1 PM, 7-9 PM
                if 11 <= hour <= 13 or 19 <= hour <= 21:
                    return 1.0
                elif 9 <= hour <= 18:
                    return 0.7
            
            # Default timing score
            if 9 <= hour <= 21:  # General daytime hours
                return 0.7
            else:
                return 0.3
                
        except:
            return 0.5
    
    def _calculate_content_quality_score(self, data: Dict[str, Any]) -> float:
        """Calculate overall content quality score"""
        quality_factors = []
        
        # Title quality
        title = data.get('title', '')
        if title:
            title_quality = 0
            if 20 <= len(title) <= 120:  # Optimal length
                title_quality += 0.3
            if not title.isupper():  # Not all caps
                title_quality += 0.2
            if title[0].isupper():  # Proper capitalization
                title_quality += 0.2
            if re.search(r'[.!?]$', title):  # Proper ending
                title_quality += 0.1
            if not re.search(r'[^\w\s.!?-]', title):  # No strange characters
                title_quality += 0.2
            
            quality_factors.append(min(1.0, title_quality))
        
        # Description quality
        description = data.get('description', '')
        if description:
            desc_quality = 0
            if 50 <= len(description) <= 2000:  # Good length
                desc_quality += 0.4
            if '\n' in description:  # Has structure
                desc_quality += 0.2
            if not description.isupper():  # Not all caps
                desc_quality += 0.2
            if len(description.split('.')) > 1:  # Multiple sentences
                desc_quality += 0.2
            
            quality_factors.append(min(1.0, desc_quality))
        
        # Metadata completeness
        completeness = self._calculate_data_completeness(data)
        quality_factors.append(completeness)
        
        # Technical quality indicators
        if data.get('duration_seconds', 0) > 0:
            quality_factors.append(1.0)
        if data.get('thumbnail_url'):
            quality_factors.append(1.0)
        
        return sum(quality_factors) / len(quality_factors) if quality_factors else 0.0
    
    def _calculate_data_completeness(self, data: Dict[str, Any]) -> float:
        """Calculate data completeness score"""
        expected_fields = [
            'id', 'title', 'url', 'platform', 'upload_date', 'creator_name',
            'view_count', 'like_count', 'duration_seconds'
        ]
        
        present_fields = sum(1 for field in expected_fields if data.get(field) is not None)
        return present_fields / len(expected_fields)
    
    def _calculate_normalization_quality(self, data: Dict[str, Any]) -> float:
        """Calculate quality of data normalization"""
        quality_score = 0.0
        
        # URL format check
        url = data.get('url', '')
        if url and self._is_valid_url(url):
            quality_score += 0.2
        
        # Date format check
        upload_date = data.get('upload_date')
        if upload_date and self._is_valid_date_format(upload_date):
            quality_score += 0.2
        
        # Numeric fields check
        numeric_fields = ['view_count', 'like_count', 'duration_seconds']
        valid_numeric = sum(1 for field in numeric_fields 
                          if isinstance(data.get(field), (int, float)) and data.get(field, -1) >= 0)
        quality_score += (valid_numeric / len(numeric_fields)) * 0.3
        
        # Platform consistency
        platform = data.get('platform', '').lower()
        if platform and url:
            if platform in url.lower():
                quality_score += 0.2
        
        # Text field quality
        title = data.get('title', '')
        if title and len(title.strip()) > 0:
            quality_score += 0.1
        
        return quality_score
    
    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid"""
        from urllib.parse import urlparse
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    def _is_valid_date_format(self, date_str: str) -> bool:
        """Check if date string is in valid format"""
        try:
            from dateutil.parser import parse
            parse(date_str)
            return True
        except:
            return False
    
    def _calculate_feature_quality(self, features: List[Feature]) -> float:
        """Calculate overall quality of extracted features"""
        if not features:
            return 0.0
        
        # Weight features by confidence and type importance
        type_weights = {
            FeatureType.ENGAGEMENT: 1.0,
            FeatureType.VIRAL: 1.0,
            FeatureType.CONTENT: 0.8,
            FeatureType.TEMPORAL: 0.6,
            FeatureType.METADATA: 0.4,
            FeatureType.BEHAVIORAL: 0.9
        }
        
        weighted_quality = 0.0
        total_weight = 0.0
        
        for feature in features:
            weight = type_weights.get(feature.feature_type, 0.5)
            weighted_quality += feature.confidence * weight
            total_weight += weight
        
        return weighted_quality / total_weight if total_weight > 0 else 0.0
    
    def _update_extraction_stats(self, feature_count: int, processing_time: float, 
                               quality_score: float, success: bool) -> None:
        """Update extraction statistics"""
        self.extraction_stats['total_extractions'] += 1
        
        if success:
            self.extraction_stats['successful_extractions'] += 1
        else:
            self.extraction_stats['failed_extractions'] += 1
        
        if processing_time > 0:
            self.extraction_stats['processing_times'].append(processing_time)
        
        if quality_score > 0:
            self.extraction_stats['quality_scores'].append(quality_score)
    
    def _initialize_feature_models(self) -> None:
        """Initialize any ML models or vocabularies needed for feature extraction"""
        # In a real implementation, this would load pre-trained models
        # for sentiment analysis, content classification, etc.
        pass
    
    def get_extraction_stats(self) -> Dict[str, Any]:
        """Get feature extraction statistics"""
        stats = self.extraction_stats.copy()
        
        # Calculate additional metrics
        if stats['processing_times']:
            stats['average_processing_time'] = sum(stats['processing_times']) / len(stats['processing_times'])
        else:
            stats['average_processing_time'] = 0
        
        if stats['quality_scores']:
            stats['average_quality_score'] = sum(stats['quality_scores']) / len(stats['quality_scores'])
        else:
            stats['average_quality_score'] = 0
        
        total_extractions = stats['total_extractions']
        if total_extractions > 0:
            stats['success_rate'] = (stats['successful_extractions'] / total_extractions) * 100
        else:
            stats['success_rate'] = 0
        
        return stats