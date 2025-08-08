"""
Monetization Intelligence Engine
===============================

Identifies monetization opportunities using advanced engagement analytics, audience behavior analysis,
and revenue optimization algorithms. Focuses on maximizing revenue potential through strategic content
optimization and platform-specific monetization strategies.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict
import json
from pathlib import Path
import asyncio
from datetime import datetime, timedelta

try:
    from transformers import pipeline, AutoTokenizer, AutoModel
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("Transformers not available. NLP features will be limited.")

try:
    from ..core.gpu_manager import GPUManager
    from ..core.base_model import BaseModel
except ImportError:
    # Fallback implementations
    class GPUManager:
        def get_device(self):
            return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    class BaseModel:
        def __init__(self, config=None, **kwargs):
            self.config = config or {}

logger = logging.getLogger(__name__)


class MonetizationType(Enum):
    """Types of monetization opportunities."""
    BRAND_PARTNERSHIP = "brand_partnership"
    AFFILIATE_MARKETING = "affiliate_marketing"
    PRODUCT_PLACEMENT = "product_placement"
    DIRECT_SALES = "direct_sales"
    SUBSCRIPTION_CONTENT = "subscription_content"
    MERCHANDISE = "merchandise"
    SPONSORED_CONTENT = "sponsored_content"
    PLATFORM_MONETIZATION = "platform_monetization"
    COURSE_EDUCATION = "course_education"
    CONSULTATION_SERVICES = "consultation_services"
    LICENSING_CONTENT = "licensing_content"


class AudienceSegment(Enum):
    """Audience segments for targeted monetization."""
    HIGH_VALUE_CONSUMERS = "high_value_consumers"
    TECH_ENTHUSIASTS = "tech_enthusiasts"
    LIFESTYLE_FOLLOWERS = "lifestyle_followers"
    BUSINESS_PROFESSIONALS = "business_professionals"
    CREATIVE_COMMUNITY = "creative_community"
    STUDENTS_LEARNERS = "students_learners"
    ENTERTAINMENT_SEEKERS = "entertainment_seekers"
    DEAL_HUNTERS = "deal_hunters"


class Platform(Enum):
    """Platforms with specific monetization strategies."""
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    FACEBOOK = "facebook"
    TWITCH = "twitch"
    PATREON = "patreon"


@dataclass
class MonetizationOpportunity:
    """Represents a monetization opportunity with analysis."""
    opportunity_type: MonetizationType
    confidence_score: float
    revenue_potential: float  # Estimated revenue score (0-1)
    audience_match: float
    platform_suitability: Dict[Platform, float]
    target_segments: List[AudienceSegment]
    implementation_difficulty: float  # 0=easy, 1=difficult
    time_to_revenue: int  # Days estimated to implement
    recommended_actions: List[str]
    content_requirements: List[str]
    estimated_roi: float
    risk_factors: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)


class EngagementRevenuePredictor(nn.Module):
    """Neural network for predicting revenue potential from engagement metrics."""
    
    def __init__(self, engagement_features: int = 128, 
                 content_features: int = 256,
                 audience_features: int = 64,
                 hidden_dim: int = 512):
        super().__init__()
        
        # Engagement metrics encoder
        self.engagement_encoder = nn.Sequential(
            nn.Linear(engagement_features, hidden_dim // 2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU()
        )
        
        # Content features encoder
        self.content_encoder = nn.Sequential(
            nn.Linear(content_features, hidden_dim // 2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU()
        )
        
        # Audience features encoder
        self.audience_encoder = nn.Sequential(
            nn.Linear(audience_features, hidden_dim // 4),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 4),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim // 4, hidden_dim // 8),
            nn.ReLU()
        )
        
        # Multi-head attention for feature fusion
        fusion_dim = hidden_dim // 4 + hidden_dim // 4 + hidden_dim // 8
        self.attention = nn.MultiheadAttention(
            embed_dim=fusion_dim,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Monetization type classifier
        self.monetization_classifier = nn.Sequential(
            nn.Linear(fusion_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, len(MonetizationType))
        )
        
        # Revenue potential predictor
        self.revenue_predictor = nn.Sequential(
            nn.Linear(fusion_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Audience segment predictor
        self.audience_predictor = nn.Sequential(
            nn.Linear(fusion_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, len(AudienceSegment)),
            nn.Sigmoid()
        )
        
        # Platform suitability predictor
        self.platform_predictor = nn.Sequential(
            nn.Linear(fusion_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, len(Platform)),
            nn.Sigmoid()
        )
        
        # ROI predictor
        self.roi_predictor = nn.Sequential(
            nn.Linear(fusion_dim, 64),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.ReLU()  # ROI can be > 1
        )
    
    def forward(self, engagement_features: torch.Tensor,
                content_features: torch.Tensor,
                audience_features: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass for monetization analysis.
        
        Args:
            engagement_features: Engagement metrics tensor
            content_features: Content analysis features
            audience_features: Audience analysis features
            
        Returns:
            monetization_scores: Monetization type scores
            revenue_potential: Revenue potential scores
            audience_scores: Audience segment scores
            platform_scores: Platform suitability scores
            roi_scores: ROI prediction scores
        """
        # Encode features
        engagement_encoded = self.engagement_encoder(engagement_features)
        content_encoded = self.content_encoder(content_features)
        audience_encoded = self.audience_encoder(audience_features)
        
        # Fuse features
        fused = torch.cat([engagement_encoded, content_encoded, audience_encoded], dim=1)
        
        # Add sequence dimension for attention
        fused_seq = fused.unsqueeze(1)
        
        # Apply attention
        attended, _ = self.attention(fused_seq, fused_seq, fused_seq)
        attended = attended.squeeze(1)
        
        # Make predictions
        monetization_scores = self.monetization_classifier(attended)
        revenue_potential = self.revenue_predictor(attended)
        audience_scores = self.audience_predictor(attended)
        platform_scores = self.platform_predictor(attended)
        roi_scores = self.roi_predictor(attended)
        
        return monetization_scores, revenue_potential, audience_scores, platform_scores, roi_scores


class ContentMonetizationAnalyzer:
    """Analyzes content for monetization potential."""
    
    def __init__(self):
        self.monetization_keywords = self._load_monetization_keywords()
        self.brand_categories = self._load_brand_categories()
        self.product_indicators = self._load_product_indicators()
    
    def _load_monetization_keywords(self) -> Dict[str, List[str]]:
        """Load keywords that indicate monetization potential."""
        return {
            "product_review": [
                "review", "unboxing", "test", "comparison", "vs", "worth it",
                "honest review", "pros and cons", "rating", "recommendation"
            ],
            "tutorial": [
                "how to", "tutorial", "guide", "step by step", "learn",
                "master", "beginner", "advanced", "tips", "tricks"
            ],
            "lifestyle": [
                "morning routine", "day in my life", "get ready with me",
                "outfit", "skincare", "workout", "diet", "wellness"
            ],
            "tech": [
                "gadget", "app", "software", "device", "technology",
                "smartphone", "laptop", "gaming", "tech review"
            ],
            "business": [
                "entrepreneur", "business", "startup", "investment",
                "money", "finance", "passive income", "side hustle"
            ],
            "education": [
                "course", "lesson", "teach", "explain", "educational",
                "knowledge", "skill", "training", "certification"
            ]
        }
    
    def _load_brand_categories(self) -> Dict[str, List[str]]:
        """Load brand categories for partnership opportunities."""
        return {
            "fashion_beauty": [
                "clothing", "makeup", "skincare", "fashion", "beauty",
                "accessories", "jewelry", "shoes", "bags"
            ],
            "technology": [
                "gadgets", "electronics", "software", "apps", "devices",
                "computers", "phones", "gaming", "tech accessories"
            ],
            "health_fitness": [
                "fitness", "health", "nutrition", "supplements", "workout",
                "gym", "wellness", "medical", "mental health"
            ],
            "food_beverage": [
                "food", "cooking", "recipe", "restaurant", "beverage",
                "nutrition", "diet", "kitchen", "meal prep"
            ],
            "lifestyle": [
                "home", "decor", "travel", "lifestyle", "entertainment",
                "hobbies", "pets", "family", "relationships"
            ],
            "education": [
                "courses", "books", "learning", "education", "skills",
                "training", "certification", "academic", "knowledge"
            ]
        }
    
    def _load_product_indicators(self) -> List[str]:
        """Load indicators of products that could be monetized."""
        return [
            "amazon link", "affiliate", "discount code", "promo code",
            "sponsored", "partnership", "collaboration", "brand deal",
            "use my code", "link in bio", "shop", "buy", "purchase",
            "sale", "deal", "offer", "promotion", "exclusive"
        ]
    
    def analyze_content_monetization(self, transcript: str, 
                                   video_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze content for monetization opportunities."""
        if not transcript:
            return {'categories': [], 'monetization_score': 0.0, 'opportunities': []}
        
        text_lower = transcript.lower()
        analysis = {
            'categories': [],
            'monetization_score': 0.0,
            'opportunities': [],
            'brand_match_categories': [],
            'product_mentions': 0,
            'commercial_intent': 0.0
        }
        
        # Analyze content categories
        category_scores = {}
        for category, keywords in self.monetization_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score > 0:
                category_scores[category] = score
                analysis['categories'].append(category)
        
        # Analyze brand partnership potential
        brand_categories = []
        for category, keywords in self.brand_categories.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score > 0:
                brand_categories.append((category, score))
        
        analysis['brand_match_categories'] = sorted(brand_categories, key=lambda x: x[1], reverse=True)
        
        # Count product indicators
        product_mentions = sum(1 for indicator in self.product_indicators if indicator in text_lower)
        analysis['product_mentions'] = product_mentions
        
        # Calculate commercial intent
        commercial_keywords = [
            "buy", "purchase", "shop", "deal", "sale", "discount",
            "price", "cost", "worth", "invest", "money", "budget"
        ]
        commercial_score = sum(1 for keyword in commercial_keywords if keyword in text_lower)
        analysis['commercial_intent'] = min(1.0, commercial_score / 10.0)
        
        # Calculate overall monetization score
        base_score = len(analysis['categories']) * 0.1
        brand_score = len(brand_categories) * 0.15
        product_score = min(1.0, product_mentions * 0.2)
        commercial_score = analysis['commercial_intent'] * 0.3
        
        analysis['monetization_score'] = min(1.0, base_score + brand_score + product_score + commercial_score)
        
        # Generate specific opportunities
        opportunities = self._generate_content_opportunities(analysis, category_scores)
        analysis['opportunities'] = opportunities
        
        return analysis
    
    def _generate_content_opportunities(self, analysis: Dict, category_scores: Dict) -> List[str]:
        """Generate specific monetization opportunities based on content analysis."""
        opportunities = []
        
        # Product review opportunities
        if 'product_review' in category_scores:
            opportunities.extend([
                "Affiliate marketing for reviewed products",
                "Brand partnerships for product categories",
                "Sponsored product reviews",
                "Comparison video series"
            ])
        
        # Tutorial opportunities
        if 'tutorial' in category_scores:
            opportunities.extend([
                "Educational course creation",
                "Tool/software affiliate partnerships",
                "Consultation services",
                "Premium tutorial content"
            ])
        
        # Lifestyle opportunities
        if 'lifestyle' in category_scores:
            opportunities.extend([
                "Fashion/beauty brand partnerships",
                "Lifestyle product placements",
                "Morning routine collaborations",
                "Wellness brand sponsorships"
            ])
        
        # Tech opportunities
        if 'tech' in category_scores:
            opportunities.extend([
                "Tech brand partnerships",
                "Software affiliate programs",
                "Gadget review sponsorships",
                "Tech education courses"
            ])
        
        # Business opportunities
        if 'business' in category_scores:
            opportunities.extend([
                "Business coaching services",
                "Investment platform partnerships",
                "Financial education courses",
                "Entrepreneur tool affiliates"
            ])
        
        # High commercial intent opportunities
        if analysis['commercial_intent'] > 0.5:
            opportunities.extend([
                "Direct product sales",
                "E-commerce partnerships",
                "Discount code collaborations",
                "Shopping haul sponsorships"
            ])
        
        return opportunities


class AudienceMonetizationAnalyzer:
    """Analyzes audience characteristics for monetization targeting."""
    
    def __init__(self):
        self.segment_indicators = self._load_segment_indicators()
        self.purchasing_power_indicators = self._load_purchasing_power_indicators()
    
    def _load_segment_indicators(self) -> Dict[AudienceSegment, List[str]]:
        """Load indicators for different audience segments."""
        return {
            AudienceSegment.HIGH_VALUE_CONSUMERS: [
                "luxury", "premium", "high-end", "exclusive", "expensive",
                "investment", "quality", "designer", "professional"
            ],
            AudienceSegment.TECH_ENTHUSIASTS: [
                "tech", "gadget", "software", "coding", "gaming",
                "innovation", "startup", "AI", "development"
            ],
            AudienceSegment.LIFESTYLE_FOLLOWERS: [
                "lifestyle", "fashion", "beauty", "wellness", "travel",
                "fitness", "home", "decor", "routine"
            ],
            AudienceSegment.BUSINESS_PROFESSIONALS: [
                "business", "professional", "career", "leadership",
                "management", "entrepreneur", "corporate", "networking"
            ],
            AudienceSegment.CREATIVE_COMMUNITY: [
                "creative", "art", "design", "photography", "music",
                "writing", "content", "artistic", "inspiration"
            ],
            AudienceSegment.STUDENTS_LEARNERS: [
                "student", "learning", "education", "study", "course",
                "tutorial", "beginner", "school", "university"
            ],
            AudienceSegment.ENTERTAINMENT_SEEKERS: [
                "entertainment", "fun", "comedy", "viral", "trending",
                "meme", "funny", "reaction", "challenge"
            ],
            AudienceSegment.DEAL_HUNTERS: [
                "deal", "discount", "sale", "cheap", "budget",
                "save money", "coupon", "offer", "bargain"
            ]
        }
    
    def _load_purchasing_power_indicators(self) -> Dict[str, float]:
        """Load indicators of audience purchasing power."""
        return {
            "luxury": 0.9,
            "premium": 0.8,
            "expensive": 0.7,
            "investment": 0.8,
            "professional": 0.7,
            "business": 0.7,
            "high-end": 0.8,
            "exclusive": 0.8,
            "budget": 0.3,
            "cheap": 0.2,
            "student": 0.3,
            "beginner": 0.4,
            "deal": 0.5
        }
    
    def analyze_audience_segments(self, transcript: str, 
                                engagement_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze audience segments and purchasing power."""
        if not transcript:
            return {'segments': [], 'purchasing_power': 0.5, 'segment_scores': {}}
        
        text_lower = transcript.lower()
        
        # Analyze segment indicators
        segment_scores = {}
        for segment, keywords in self.segment_indicators.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score > 0:
                segment_scores[segment.value] = score
        
        # Calculate purchasing power
        purchasing_power = 0.5  # Default middle value
        power_scores = []
        
        for indicator, power_value in self.purchasing_power_indicators.items():
            if indicator in text_lower:
                power_scores.append(power_value)
        
        if power_scores:
            purchasing_power = np.mean(power_scores)
        
        # Adjust based on engagement quality
        if engagement_data:
            # Higher engagement rates often correlate with higher value audiences
            engagement_rate = engagement_data.get('engagement_rate', 0.05)
            if engagement_rate > 0.1:  # Above 10%
                purchasing_power *= 1.2
            elif engagement_rate < 0.02:  # Below 2%
                purchasing_power *= 0.8
        
        # Get top segments
        top_segments = sorted(segment_scores.items(), key=lambda x: x[1], reverse=True)[:3]
        segments = [segment for segment, _ in top_segments]
        
        return {
            'segments': segments,
            'purchasing_power': min(1.0, purchasing_power),
            'segment_scores': segment_scores,
            'top_segments': top_segments
        }


class MonetizationIntelligenceEngine(BaseModel):
    """Main engine for monetization opportunity analysis and optimization."""
    
    def __init__(self, config: Optional[Dict] = None, gpu_manager: Optional[GPUManager] = None):
        super().__init__(config)
        
        self.gpu_manager = gpu_manager or GPUManager()
        self.device = self.gpu_manager.get_device()
        
        # Configuration
        self.config = config or {}
        self.min_confidence_threshold = self.config.get('min_confidence_threshold', 0.6)
        self.max_opportunities = self.config.get('max_opportunities', 10)
        
        # Initialize models and analyzers
        self.revenue_predictor = EngagementRevenuePredictor().to(self.device)
        self.content_analyzer = ContentMonetizationAnalyzer()
        self.audience_analyzer = AudienceMonetizationAnalyzer()
        
        # Platform-specific monetization data
        self.platform_monetization_data = self._load_platform_data()
        
        # Initialize NLP models if available
        self._init_nlp_models()
        
        logger.info(f"MonetizationIntelligenceEngine initialized on device: {self.device}")
    
    def _load_platform_data(self) -> Dict[Platform, Dict[str, Any]]:
        """Load platform-specific monetization data."""
        return {
            Platform.YOUTUBE: {
                'ad_revenue_potential': 0.8,
                'brand_partnership_potential': 0.9,
                'affiliate_potential': 0.7,
                'min_subscribers_monetization': 1000,
                'avg_cpm': 2.0,
                'best_monetization_types': [
                    MonetizationType.BRAND_PARTNERSHIP,
                    MonetizationType.AFFILIATE_MARKETING,
                    MonetizationType.PLATFORM_MONETIZATION
                ]
            },
            Platform.TIKTOK: {
                'ad_revenue_potential': 0.6,
                'brand_partnership_potential': 0.9,
                'affiliate_potential': 0.8,
                'min_followers_monetization': 10000,
                'avg_cpm': 1.0,
                'best_monetization_types': [
                    MonetizationType.BRAND_PARTNERSHIP,
                    MonetizationType.PRODUCT_PLACEMENT,
                    MonetizationType.AFFILIATE_MARKETING
                ]
            },
            Platform.INSTAGRAM: {
                'ad_revenue_potential': 0.5,
                'brand_partnership_potential': 0.95,
                'affiliate_potential': 0.9,
                'min_followers_monetization': 1000,
                'avg_cpm': 1.5,
                'best_monetization_types': [
                    MonetizationType.BRAND_PARTNERSHIP,
                    MonetizationType.AFFILIATE_MARKETING,
                    MonetizationType.DIRECT_SALES
                ]
            },
            Platform.LINKEDIN: {
                'ad_revenue_potential': 0.3,
                'brand_partnership_potential': 0.7,
                'affiliate_potential': 0.6,
                'min_followers_monetization': 500,
                'avg_cpm': 3.0,
                'best_monetization_types': [
                    MonetizationType.CONSULTATION_SERVICES,
                    MonetizationType.COURSE_EDUCATION,
                    MonetizationType.SPONSORED_CONTENT
                ]
            }
        }
    
    def _init_nlp_models(self):
        """Initialize NLP models for content analysis."""
        if TRANSFORMERS_AVAILABLE:
            try:
                # Sentiment analysis for brand safety
                self.sentiment_analyzer = pipeline(
                    "sentiment-analysis",
                    model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                    device=0 if torch.cuda.is_available() else -1
                )
                
                logger.info("NLP models loaded successfully")
            except Exception as e:
                logger.error(f"Error loading NLP models: {e}")
                self.sentiment_analyzer = None
        else:
            self.sentiment_analyzer = None
    
    async def analyze_monetization_opportunities(self, 
                                               video_path: str,
                                               transcript: Optional[str] = None,
                                               engagement_data: Optional[Dict] = None,
                                               audience_data: Optional[Dict] = None,
                                               platform: Optional[Platform] = None) -> List[MonetizationOpportunity]:
        """
        Analyze monetization opportunities for video content.
        
        Args:
            video_path: Path to video file
            transcript: Video transcript text
            engagement_data: Engagement metrics
            audience_data: Audience analytics data
            platform: Target platform
            
        Returns:
            List of monetization opportunities
        """
        try:
            logger.info(f"Analyzing monetization opportunities for: {video_path}")
            
            # Extract features
            engagement_features = self._extract_engagement_features(engagement_data or {})
            content_features = await self._extract_content_features(video_path, transcript)
            audience_features = self._extract_audience_features(audience_data or {})
            
            # Analyze with neural network
            neural_analysis = await self._analyze_with_neural_network(
                engagement_features, content_features, audience_features
            )
            
            # Analyze content for specific opportunities
            content_analysis = self.content_analyzer.analyze_content_monetization(
                transcript or "", {}
            )
            
            # Analyze audience segments
            audience_analysis = self.audience_analyzer.analyze_audience_segments(
                transcript or "", engagement_data or {}
            )
            
            # Generate opportunities
            opportunities = self._generate_monetization_opportunities(
                neural_analysis, content_analysis, audience_analysis, platform
            )
            
            # Rank and filter opportunities
            final_opportunities = self._rank_and_filter_opportunities(opportunities)
            
            logger.info(f"Generated {len(final_opportunities)} monetization opportunities")
            return final_opportunities
            
        except Exception as e:
            logger.error(f"Error analyzing monetization opportunities: {e}")
            return []
    
    def _extract_engagement_features(self, engagement_data: Dict[str, Any]) -> np.ndarray:
        """Extract engagement features for neural network."""
        features = []
        
        # Basic engagement metrics
        features.extend([
            engagement_data.get('views', 0) / 1000000,  # Normalize to millions
            engagement_data.get('likes', 0) / 10000,    # Normalize to 10k
            engagement_data.get('comments', 0) / 1000,  # Normalize to 1k
            engagement_data.get('shares', 0) / 1000,    # Normalize to 1k
            engagement_data.get('engagement_rate', 0.05) * 100,  # Convert to percentage
            engagement_data.get('watch_time_percent', 0.3) * 100,
            engagement_data.get('click_through_rate', 0.02) * 100
        ])
        
        # Time-based engagement
        features.extend([
            engagement_data.get('avg_view_duration', 30) / 600,  # Normalize to 10 minutes
            engagement_data.get('retention_rate_10s', 0.8),
            engagement_data.get('retention_rate_30s', 0.6),
            engagement_data.get('retention_rate_60s', 0.4),
            engagement_data.get('bounce_rate', 0.3)
        ])
        
        # Audience quality indicators
        features.extend([
            engagement_data.get('subscriber_conversion_rate', 0.05) * 100,
            engagement_data.get('returning_viewer_rate', 0.3),
            engagement_data.get('notification_enabled_rate', 0.1) * 10,
            engagement_data.get('channel_engagement_rate', 0.05) * 100
        ])
        
        # Platform-specific metrics
        features.extend([
            engagement_data.get('viral_coefficient', 0.1) * 10,
            engagement_data.get('trending_score', 0.0),
            engagement_data.get('algorithm_boost_score', 0.5),
            engagement_data.get('cross_platform_shares', 0) / 100
        ])
        
        # Revenue indicators
        features.extend([
            engagement_data.get('premium_audience_percentage', 0.2),
            engagement_data.get('high_intent_viewers', 0.1) * 10,
            engagement_data.get('purchase_referral_rate', 0.01) * 100,
            engagement_data.get('brand_mention_engagement', 0.05) * 100
        ])
        
        # Pad to fixed size
        target_size = 128
        features = np.array(features)
        
        if len(features) < target_size:
            features = np.pad(features, (0, target_size - len(features)), mode='constant')
        else:
            features = features[:target_size]
        
        return features
    
    async def _extract_content_features(self, video_path: str, transcript: Optional[str]) -> np.ndarray:
        """Extract content features for monetization analysis."""
        features = []
        
        # Content analysis features
        if transcript:
            content_analysis = self.content_analyzer.analyze_content_monetization(transcript, {})
            
            features.extend([
                content_analysis['monetization_score'],
                len(content_analysis['categories']) / 6,  # Normalize to max categories
                content_analysis['product_mentions'] / 10,  # Normalize
                content_analysis['commercial_intent'],
                len(content_analysis['brand_match_categories']) / 5  # Normalize
            ])
            
            # Category-specific features
            category_vector = [0.0] * len(self.content_analyzer.monetization_keywords)
            for i, category in enumerate(self.content_analyzer.monetization_keywords.keys()):
                if category in content_analysis['categories']:
                    category_vector[i] = 1.0
            features.extend(category_vector)
            
            # Text analysis features
            text_lower = transcript.lower()
            features.extend([
                len(transcript) / 10000,  # Normalize transcript length
                len(transcript.split()) / 2000,  # Normalize word count
                text_lower.count('!') / 10,  # Excitement indicators
                text_lower.count('?') / 10,  # Question indicators
                sum(1 for c in transcript if c.isupper()) / len(transcript) if transcript else 0
            ])
            
            # Sentiment analysis
            if self.sentiment_analyzer:
                try:
                    sentiment = self.sentiment_analyzer(transcript[:512])[0]
                    features.extend([
                        1.0 if sentiment['label'] in ['POSITIVE', 'LABEL_2'] else 0.0,
                        sentiment['score']
                    ])
                except:
                    features.extend([0.5, 0.5])
            else:
                features.extend([0.5, 0.5])
        else:
            # No transcript available
            features.extend([0.0] * 50)  # Placeholder features
        
        # Video metadata features (if available)
        try:
            import cv2
            cap = cv2.VideoCapture(video_path)
            if cap.isOpened():
                fps = cap.get(cv2.CAP_PROP_FPS)
                frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
                duration = frame_count / fps if fps > 0 else 0
                
                features.extend([
                    duration / 600,  # Normalize to 10 minutes
                    fps / 60,        # Normalize FPS
                    1.0 if duration > 60 else 0.0,  # Long-form content
                    1.0 if duration < 15 else 0.0   # Short-form content
                ])
                
                cap.release()
            else:
                features.extend([0.0] * 4)
        except:
            features.extend([0.0] * 4)
        
        # Pad to fixed size
        target_size = 256
        features = np.array(features)
        
        if len(features) < target_size:
            features = np.pad(features, (0, target_size - len(features)), mode='constant')
        else:
            features = features[:target_size]
        
        return features
    
    def _extract_audience_features(self, audience_data: Dict[str, Any]) -> np.ndarray:
        """Extract audience features for monetization analysis."""
        features = []
        
        # Demographics
        features.extend([
            audience_data.get('avg_age', 25) / 100,  # Normalize age
            audience_data.get('male_percentage', 0.5),
            audience_data.get('female_percentage', 0.5)
        ])
        
        # Geographic distribution
        features.extend([
            audience_data.get('us_percentage', 0.3),
            audience_data.get('europe_percentage', 0.2),
            audience_data.get('asia_percentage', 0.3),
            audience_data.get('tier1_countries_percentage', 0.6)
        ])
        
        # Income/purchasing power indicators
        features.extend([
            audience_data.get('high_income_percentage', 0.2),
            audience_data.get('disposable_income_score', 0.5),
            audience_data.get('purchasing_behavior_score', 0.4),
            audience_data.get('brand_loyalty_score', 0.5)
        ])
        
        # Interest categories
        interest_categories = [
            'technology', 'fashion', 'beauty', 'fitness', 'food',
            'travel', 'business', 'education', 'entertainment', 'lifestyle'
        ]
        
        for category in interest_categories:
            features.append(audience_data.get(f'{category}_interest', 0.1))
        
        # Engagement quality
        features.extend([
            audience_data.get('high_engagement_percentage', 0.1),
            audience_data.get('repeat_visitor_rate', 0.3),
            audience_data.get('cross_platform_following', 0.2),
            audience_data.get('influence_score', 0.1)
        ])
        
        # Monetization readiness
        features.extend([
            audience_data.get('ad_tolerance', 0.7),
            audience_data.get('purchase_intent_score', 0.3),
            audience_data.get('affiliate_click_rate', 0.05) * 20,
            audience_data.get('brand_interaction_rate', 0.02) * 50
        ])
        
        # Pad to fixed size
        target_size = 64
        features = np.array(features)
        
        if len(features) < target_size:
            features = np.pad(features, (0, target_size - len(features)), mode='constant')
        else:
            features = features[:target_size]
        
        return features
    
    async def _analyze_with_neural_network(self, engagement_features: np.ndarray,
                                         content_features: np.ndarray,
                                         audience_features: np.ndarray) -> Dict[str, Any]:
        """Analyze features with neural network."""
        try:
            # Convert to tensors
            engagement_tensor = torch.FloatTensor(engagement_features).unsqueeze(0).to(self.device)
            content_tensor = torch.FloatTensor(content_features).unsqueeze(0).to(self.device)
            audience_tensor = torch.FloatTensor(audience_features).unsqueeze(0).to(self.device)
            
            # Get predictions
            with torch.no_grad():
                monetization_scores, revenue_potential, audience_scores, platform_scores, roi_scores = self.revenue_predictor(
                    engagement_tensor, content_tensor, audience_tensor
                )
            
            # Convert to numpy
            monetization_scores = torch.softmax(monetization_scores, dim=1).cpu().numpy()[0]
            revenue_potential = float(revenue_potential.cpu().numpy()[0, 0])
            audience_scores = audience_scores.cpu().numpy()[0]
            platform_scores = platform_scores.cpu().numpy()[0]
            roi_score = float(roi_scores.cpu().numpy()[0, 0])
            
            # Process results
            monetization_types = list(MonetizationType)
            top_monetization_indices = np.argsort(monetization_scores)[-5:][::-1]
            top_monetizations = [(monetization_types[i], float(monetization_scores[i])) 
                               for i in top_monetization_indices]
            
            audience_segments = list(AudienceSegment)
            top_audience_indices = np.argsort(audience_scores)[-3:][::-1]
            top_audiences = [(audience_segments[i], float(audience_scores[i])) 
                           for i in top_audience_indices if audience_scores[i] > 0.5]
            
            platforms = list(Platform)
            platform_suitability = {platforms[i]: float(platform_scores[i]) 
                                   for i in range(len(platforms))}
            
            return {
                'top_monetizations': top_monetizations,
                'revenue_potential': revenue_potential,
                'top_audiences': top_audiences,
                'platform_suitability': platform_suitability,
                'estimated_roi': roi_score,
                'all_monetization_scores': {mt.value: float(score) 
                                          for mt, score in zip(monetization_types, monetization_scores)},
                'all_audience_scores': {aus.value: float(score) 
                                      for aus, score in zip(audience_segments, audience_scores)}
            }
            
        except Exception as e:
            logger.error(f"Error analyzing with neural network: {e}")
            return {
                'top_monetizations': [(MonetizationType.PLATFORM_MONETIZATION, 0.5)],
                'revenue_potential': 0.3,
                'top_audiences': [(AudienceSegment.ENTERTAINMENT_SEEKERS, 0.6)],
                'platform_suitability': {p: 0.5 for p in Platform},
                'estimated_roi': 1.0
            }
    
    def _generate_monetization_opportunities(self, neural_analysis: Dict[str, Any],
                                           content_analysis: Dict[str, Any],
                                           audience_analysis: Dict[str, Any],
                                           platform: Optional[Platform]) -> List[MonetizationOpportunity]:
        """Generate specific monetization opportunities."""
        opportunities = []
        
        # Generate opportunities from neural network predictions
        for monetization_type, confidence in neural_analysis['top_monetizations']:
            if confidence >= self.min_confidence_threshold:
                opportunity = self._create_opportunity_from_neural_analysis(
                    monetization_type, confidence, neural_analysis, 
                    content_analysis, audience_analysis, platform
                )
                opportunities.append(opportunity)
        
        # Generate opportunities from content analysis
        content_opportunities = self._create_opportunities_from_content(
            content_analysis, neural_analysis, audience_analysis, platform
        )
        opportunities.extend(content_opportunities)
        
        # Generate platform-specific opportunities
        if platform:
            platform_opportunities = self._create_platform_specific_opportunities(
                platform, neural_analysis, content_analysis, audience_analysis
            )
            opportunities.extend(platform_opportunities)
        
        return opportunities
    
    def _create_opportunity_from_neural_analysis(self, monetization_type: MonetizationType,
                                               confidence: float,
                                               neural_analysis: Dict[str, Any],
                                               content_analysis: Dict[str, Any],
                                               audience_analysis: Dict[str, Any],
                                               platform: Optional[Platform]) -> MonetizationOpportunity:
        """Create opportunity from neural network analysis."""
        
        # Calculate platform suitability
        platform_suitability = neural_analysis['platform_suitability']
        
        # Determine target segments
        target_segments = [AudienceSegment(segment) for segment, score in neural_analysis['top_audiences']]
        
        # Generate recommendations based on monetization type
        recommendations = self._get_monetization_recommendations(monetization_type, content_analysis)
        content_requirements = self._get_content_requirements(monetization_type)
        risk_factors = self._get_risk_factors(monetization_type, audience_analysis)
        
        # Calculate implementation difficulty and time to revenue
        difficulty, time_to_revenue = self._calculate_implementation_metrics(monetization_type, platform)
        
        return MonetizationOpportunity(
            opportunity_type=monetization_type,
            confidence_score=confidence,
            revenue_potential=neural_analysis['revenue_potential'],
            audience_match=np.mean([score for _, score in neural_analysis['top_audiences']]) if neural_analysis['top_audiences'] else 0.5,
            platform_suitability=platform_suitability,
            target_segments=target_segments,
            implementation_difficulty=difficulty,
            time_to_revenue=time_to_revenue,
            recommended_actions=recommendations,
            content_requirements=content_requirements,
            estimated_roi=neural_analysis['estimated_roi'],
            risk_factors=risk_factors,
            metadata={
                'neural_analysis': neural_analysis,
                'content_analysis': content_analysis,
                'audience_analysis': audience_analysis
            }
        )
    
    def _create_opportunities_from_content(self, content_analysis: Dict[str, Any],
                                         neural_analysis: Dict[str, Any],
                                         audience_analysis: Dict[str, Any],
                                         platform: Optional[Platform]) -> List[MonetizationOpportunity]:
        """Create opportunities based on content analysis."""
        opportunities = []
        
        # High monetization score content
        if content_analysis['monetization_score'] > 0.7:
            for opportunity_text in content_analysis['opportunities'][:3]:  # Top 3
                monetization_type = self._map_opportunity_text_to_type(opportunity_text)
                
                opportunity = MonetizationOpportunity(
                    opportunity_type=monetization_type,
                    confidence_score=content_analysis['monetization_score'],
                    revenue_potential=content_analysis['monetization_score'] * 0.8,
                    audience_match=audience_analysis['purchasing_power'],
                    platform_suitability={p: 0.6 for p in Platform},  # Default scores
                    target_segments=[AudienceSegment(seg) for seg in audience_analysis['segments'][:2]],
                    implementation_difficulty=0.5,
                    time_to_revenue=14,  # 2 weeks
                    recommended_actions=[opportunity_text, "Develop content strategy", "Build audience engagement"],
                    content_requirements=["High-quality production", "Clear call-to-action", "Engaging thumbnail"],
                    estimated_roi=2.0,
                    risk_factors=["Market saturation", "Audience acceptance"],
                    metadata={
                        'source': 'content_analysis',
                        'opportunity_text': opportunity_text
                    }
                )
                
                opportunities.append(opportunity)
        
        return opportunities
    
    def _create_platform_specific_opportunities(self, platform: Platform,
                                              neural_analysis: Dict[str, Any],
                                              content_analysis: Dict[str, Any],
                                              audience_analysis: Dict[str, Any]) -> List[MonetizationOpportunity]:
        """Create platform-specific monetization opportunities."""
        opportunities = []
        
        if platform in self.platform_monetization_data:
            platform_data = self.platform_monetization_data[platform]
            
            for monetization_type in platform_data['best_monetization_types']:
                confidence = neural_analysis['all_monetization_scores'].get(monetization_type.value, 0.5)
                
                if confidence >= 0.4:  # Lower threshold for platform-specific
                    opportunity = MonetizationOpportunity(
                        opportunity_type=monetization_type,
                        confidence_score=confidence,
                        revenue_potential=platform_data['ad_revenue_potential'] * neural_analysis['revenue_potential'],
                        audience_match=audience_analysis['purchasing_power'],
                        platform_suitability={platform: 0.9},
                        target_segments=[AudienceSegment(seg) for seg in audience_analysis['segments']],
                        implementation_difficulty=0.4,  # Platform-specific is easier
                        time_to_revenue=7,  # 1 week for platform-native
                        recommended_actions=self._get_platform_specific_actions(platform, monetization_type),
                        content_requirements=self._get_platform_content_requirements(platform),
                        estimated_roi=2.5,
                        risk_factors=["Platform policy changes", "Algorithm updates"],
                        metadata={
                            'source': 'platform_specific',
                            'platform': platform.value,
                            'platform_data': platform_data
                        }
                    )
                    
                    opportunities.append(opportunity)
        
        return opportunities
    
    def _get_monetization_recommendations(self, monetization_type: MonetizationType, 
                                        content_analysis: Dict[str, Any]) -> List[str]:
        """Get specific recommendations for monetization type."""
        recommendations = {
            MonetizationType.BRAND_PARTNERSHIP: [
                "Identify brands aligned with content theme",
                "Create media kit with audience demographics",
                "Reach out to brand partnership managers",
                "Develop authentic integration strategies"
            ],
            MonetizationType.AFFILIATE_MARKETING: [
                "Join relevant affiliate programs",
                "Disclose affiliate relationships clearly",
                "Create honest product reviews",
                "Track conversion rates and optimize"
            ],
            MonetizationType.COURSE_EDUCATION: [
                "Identify knowledge gaps in your niche",
                "Create comprehensive course curriculum",
                "Set up learning management system",
                "Market to engaged audience segments"
            ],
            MonetizationType.DIRECT_SALES: [
                "Develop or source quality products",
                "Set up e-commerce infrastructure",
                "Create compelling product presentations",
                "Implement customer service systems"
            ]
        }
        
        return recommendations.get(monetization_type, [
            "Research monetization opportunities",
            "Engage with audience to understand needs",
            "Create high-quality, consistent content",
            "Build trust and credibility"
        ])
    
    def _get_content_requirements(self, monetization_type: MonetizationType) -> List[str]:
        """Get content requirements for monetization type."""
        requirements = {
            MonetizationType.BRAND_PARTNERSHIP: [
                "High production quality",
                "Strong audience engagement",
                "Brand-safe content",
                "Consistent posting schedule"
            ],
            MonetizationType.AFFILIATE_MARKETING: [
                "Product demonstration capability",
                "Clear call-to-action placement",
                "Honest review format",
                "Compliance with FTC guidelines"
            ],
            MonetizationType.COURSE_EDUCATION: [
                "Expert-level knowledge demonstration",
                "Clear teaching methodology",
                "Structured content progression",
                "Student success examples"
            ]
        }
        
        return requirements.get(monetization_type, [
            "Consistent content quality",
            "Engaged audience base",
            "Clear value proposition",
            "Professional presentation"
        ])
    
    def _get_risk_factors(self, monetization_type: MonetizationType, 
                         audience_analysis: Dict[str, Any]) -> List[str]:
        """Get risk factors for monetization type."""
        base_risks = []
        
        # Low purchasing power audience
        if audience_analysis.get('purchasing_power', 0.5) < 0.4:
            base_risks.append("Low audience purchasing power")
        
        # Monetization-specific risks
        type_risks = {
            MonetizationType.BRAND_PARTNERSHIP: [
                "Brand alignment issues",
                "Audience perception of authenticity",
                "Contract dependency"
            ],
            MonetizationType.AFFILIATE_MARKETING: [
                "Commission rate changes",
                "Product quality issues",
                "Market saturation"
            ],
            MonetizationType.DIRECT_SALES: [
                "Inventory management",
                "Customer service demands",
                "Product liability"
            ]
        }
        
        specific_risks = type_risks.get(monetization_type, ["Market competition", "Audience engagement decline"])
        
        return base_risks + specific_risks
    
    def _calculate_implementation_metrics(self, monetization_type: MonetizationType, 
                                        platform: Optional[Platform]) -> Tuple[float, int]:
        """Calculate implementation difficulty and time to revenue."""
        base_metrics = {
            MonetizationType.PLATFORM_MONETIZATION: (0.2, 1),
            MonetizationType.AFFILIATE_MARKETING: (0.3, 7),
            MonetizationType.BRAND_PARTNERSHIP: (0.5, 30),
            MonetizationType.DIRECT_SALES: (0.8, 60),
            MonetizationType.COURSE_EDUCATION: (0.7, 45),
            MonetizationType.CONSULTATION_SERVICES: (0.4, 14)
        }
        
        difficulty, days = base_metrics.get(monetization_type, (0.5, 30))
        
        # Platform-specific adjustments
        if platform and platform in self.platform_monetization_data:
            if monetization_type in self.platform_monetization_data[platform]['best_monetization_types']:
                difficulty *= 0.8  # Easier on preferred platforms
                days = int(days * 0.7)  # Faster implementation
        
        return difficulty, days
    
    def _map_opportunity_text_to_type(self, opportunity_text: str) -> MonetizationType:
        """Map opportunity text to monetization type."""
        text_lower = opportunity_text.lower()
        
        if "affiliate" in text_lower:
            return MonetizationType.AFFILIATE_MARKETING
        elif "brand" in text_lower or "partnership" in text_lower:
            return MonetizationType.BRAND_PARTNERSHIP
        elif "course" in text_lower or "education" in text_lower:
            return MonetizationType.COURSE_EDUCATION
        elif "consultation" in text_lower or "service" in text_lower:
            return MonetizationType.CONSULTATION_SERVICES
        elif "product" in text_lower and "sales" in text_lower:
            return MonetizationType.DIRECT_SALES
        elif "sponsored" in text_lower:
            return MonetizationType.SPONSORED_CONTENT
        else:
            return MonetizationType.PLATFORM_MONETIZATION
    
    def _get_platform_specific_actions(self, platform: Platform, 
                                     monetization_type: MonetizationType) -> List[str]:
        """Get platform-specific actions."""
        actions = {
            (Platform.YOUTUBE, MonetizationType.BRAND_PARTNERSHIP): [
                "Apply for YouTube Partner Program",
                "Create compelling channel trailer",
                "Build consistent upload schedule",
                "Engage with brand outreach emails"
            ],
            (Platform.TIKTOK, MonetizationType.BRAND_PARTNERSHIP): [
                "Join TikTok Creator Fund",
                "Use trending hashtags strategically",
                "Create viral content formats",
                "Engage with brand challenges"
            ],
            (Platform.INSTAGRAM, MonetizationType.AFFILIATE_MARKETING): [
                "Set up Instagram Shopping",
                "Use Stories for product demos",
                "Create visually appealing posts",
                "Leverage Instagram Reels"
            ]
        }
        
        return actions.get((platform, monetization_type), [
            "Optimize for platform algorithm",
            "Engage with platform-specific features",
            "Build platform-native audience",
            "Follow platform monetization guidelines"
        ])
    
    def _get_platform_content_requirements(self, platform: Platform) -> List[str]:
        """Get platform-specific content requirements."""
        requirements = {
            Platform.YOUTUBE: [
                "10+ minute videos for better monetization",
                "Custom thumbnails",
                "Consistent branding",
                "Engaging intro/outro"
            ],
            Platform.TIKTOK: [
                "Vertical video format",
                "Hook within first 3 seconds",
                "Trending audio usage",
                "Clear visual storytelling"
            ],
            Platform.INSTAGRAM: [
                "High-quality visuals",
                "Consistent aesthetic",
                "Story highlights organization",
                "Engaging captions"
            ]
        }
        
        return requirements.get(platform, [
            "Platform-optimized format",
            "Consistent posting schedule",
            "Audience-appropriate content",
            "Platform-specific features usage"
        ])
    
    def _rank_and_filter_opportunities(self, opportunities: List[MonetizationOpportunity]) -> List[MonetizationOpportunity]:
        """Rank and filter monetization opportunities."""
        # Remove duplicates based on opportunity type
        unique_opportunities = {}
        for opp in opportunities:
            key = opp.opportunity_type
            if key not in unique_opportunities or opp.confidence_score > unique_opportunities[key].confidence_score:
                unique_opportunities[key] = opp
        
        filtered_opportunities = list(unique_opportunities.values())
        
        # Sort by combined score
        def opportunity_score(opp):
            return (
                opp.confidence_score * 0.3 +
                opp.revenue_potential * 0.3 +
                opp.audience_match * 0.2 +
                (1 - opp.implementation_difficulty) * 0.1 +
                min(opp.estimated_roi / 3.0, 1.0) * 0.1
            )
        
        filtered_opportunities.sort(key=opportunity_score, reverse=True)
        
        # Limit to max opportunities
        return filtered_opportunities[:self.max_opportunities]
    
    def generate_monetization_strategy(self, opportunities: List[MonetizationOpportunity]) -> Dict[str, Any]:
        """Generate comprehensive monetization strategy."""
        if not opportunities:
            return {'strategy': 'focus_on_growth', 'recommendations': []}
        
        strategy = {
            'total_opportunities': len(opportunities),
            'estimated_total_revenue_potential': sum(opp.revenue_potential for opp in opportunities),
            'avg_confidence': np.mean([opp.confidence_score for opp in opportunities]),
            'quick_wins': [],
            'long_term_opportunities': [],
            'platform_strategy': {},
            'audience_strategy': {},
            'implementation_roadmap': [],
            'risk_mitigation': []
        }
        
        # Categorize opportunities
        for opp in opportunities:
            if opp.implementation_difficulty < 0.4 and opp.time_to_revenue <= 14:
                strategy['quick_wins'].append({
                    'type': opp.opportunity_type.value,
                    'revenue_potential': opp.revenue_potential,
                    'time_to_revenue': opp.time_to_revenue
                })
            else:
                strategy['long_term_opportunities'].append({
                    'type': opp.opportunity_type.value,
                    'revenue_potential': opp.revenue_potential,
                    'estimated_roi': opp.estimated_roi
                })
        
        # Platform strategy
        platform_scores = defaultdict(list)
        for opp in opportunities:
            for platform, score in opp.platform_suitability.items():
                if score > 0.6:
                    platform_scores[platform].append(score)
        
        for platform, scores in platform_scores.items():
            if scores:
                strategy['platform_strategy'][platform.value] = {
                    'suitability_score': np.mean(scores),
                    'recommended_focus': len(scores) > 2
                }
        
        # Implementation roadmap
        sorted_opps = sorted(opportunities, key=lambda x: (x.time_to_revenue, -x.revenue_potential))
        
        for i, opp in enumerate(sorted_opps[:5]):  # Top 5 for roadmap
            strategy['implementation_roadmap'].append({
                'phase': i + 1,
                'opportunity': opp.opportunity_type.value,
                'timeline': f"{opp.time_to_revenue} days",
                'key_actions': opp.recommended_actions[:3],
                'success_metrics': [
                    f"Revenue potential: {opp.revenue_potential:.2f}",
                    f"Estimated ROI: {opp.estimated_roi:.1f}x"
                ]
            })
        
        # Risk mitigation
        all_risks = []
        for opp in opportunities:
            all_risks.extend(opp.risk_factors)
        
        risk_counts = defaultdict(int)
        for risk in all_risks:
            risk_counts[risk] += 1
        
        top_risks = sorted(risk_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        strategy['risk_mitigation'] = [
            {'risk': risk, 'frequency': count, 'mitigation': self._get_risk_mitigation(risk)}
            for risk, count in top_risks
        ]
        
        return strategy
    
    def _get_risk_mitigation(self, risk: str) -> str:
        """Get mitigation strategy for specific risks."""
        mitigations = {
            "Low audience purchasing power": "Focus on building premium audience segments",
            "Market saturation": "Differentiate through unique value proposition",
            "Platform policy changes": "Diversify across multiple platforms",
            "Audience engagement decline": "Implement engagement optimization strategies",
            "Brand alignment issues": "Carefully vet brand partnerships for authenticity",
            "Algorithm updates": "Build direct audience relationships (email, etc.)"
        }
        
        return mitigations.get(risk, "Monitor and adapt strategy as needed")


# Factory function for easy instantiation
def create_monetization_intelligence_engine(config: Optional[Dict] = None) -> MonetizationIntelligenceEngine:
    """Create and return a configured MonetizationIntelligenceEngine instance."""
    return MonetizationIntelligenceEngine(config=config)


# Export main classes
__all__ = [
    'MonetizationIntelligenceEngine',
    'MonetizationOpportunity',
    'MonetizationType',
    'AudienceSegment',
    'Platform',
    'create_monetization_intelligence_engine'
]