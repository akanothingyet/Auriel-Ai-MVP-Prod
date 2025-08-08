"""
Hashtag Intelligence Integration API
APIs for Phase 5 Multi-Modal Content Analysis Integration
Phase 4.2 - Hashtag Intelligence System
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path
import json

# Import all hashtag intelligence components
from .hashtag_intelligence_engine import (
    HashtagIntelligenceEngine,
    HashtagRecommendation,
    HashtagSet,
    generate_hashtags_for_content,
    get_hashtag_intelligence_status
)
from .trend_analysis_engine import (
    TrendAnalysisEngine,
    TrendCorrelation,
    TimingRecommendation,
    analyze_hashtag_trends,
    get_optimal_timing,
    get_trend_analysis_status
)
from .competition_analysis_engine import (
    CompetitionAnalysisEngine,
    HashtagCompetition,
    CompetitionGap,
    analyze_competition,
    find_opportunities,
    get_competition_analysis_status
)
from .performance_tracking_engine import (
    PerformanceTrackingEngine,
    HashtagPerformanceData,
    PerformanceMetrics,
    ReachPrediction,
    predict_reach,
    track_performance,
    get_performance_tracking_status
)

# Import content analysis from Phase 4.1
from backend.agents.ai_ml.transcription_intelligence.transcription_service_api import (
    ContentAnalysisResult,
    analyze_content_for_multimodal
)

logger = logging.getLogger(__name__)

@dataclass
class HashtagIntelligenceResult:
    """Comprehensive hashtag intelligence result for multi-modal integration"""
    content_id: str
    platform: str
    hashtag_set: HashtagSet
    trend_analysis: List[TrendCorrelation]
    competition_analysis: List[HashtagCompetition]
    timing_recommendations: List[TimingRecommendation]
    reach_prediction: Optional[ReachPrediction]
    confidence_score: float
    processing_timestamp: str
    content_analysis_metadata: Dict[str, Any]

@dataclass
class MultiModalHashtagContext:
    """Context for multi-modal hashtag generation"""
    visual_features: Optional[Dict[str, Any]] = None
    audio_features: Optional[Dict[str, Any]] = None
    text_content: Optional[str] = None
    content_themes: List[str] = None
    audience_insights: Optional[Dict[str, Any]] = None
    brand_context: Optional[Dict[str, Any]] = None
    platform_requirements: Dict[str, Any] = None

class HashtagIntelligenceAPI:
    """
    Main integration API for Phase 5 Multi-Modal Content Analysis
    Provides comprehensive hashtag intelligence with multi-modal context
    """
    
    def __init__(self):
        # Initialize core engines
        self.hashtag_engine = HashtagIntelligenceEngine()
        self.trend_engine = TrendAnalysisEngine()
        self.competition_engine = CompetitionAnalysisEngine()
        self.performance_engine = PerformanceTrackingEngine()
        
        # Integration cache
        self.integration_cache: Dict[str, HashtagIntelligenceResult] = {}
        self.cross_modal_mappings: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Hashtag Intelligence Integration API initialized")
        
    async def analyze_content_hashtags(
        self,
        audio_path: Union[str, Path],
        platform: str = "instagram",
        strategy: str = "balanced",
        multi_modal_context: Optional[MultiModalHashtagContext] = None,
        enable_advanced_analysis: bool = True
    ) -> Optional[HashtagIntelligenceResult]:
        """
        Comprehensive hashtag analysis for multi-modal content
        
        Args:
            audio_path: Path to audio/video content
            platform: Target social media platform
            strategy: Hashtag generation strategy
            multi_modal_context: Additional multi-modal context
            enable_advanced_analysis: Whether to run trend/competition analysis
            
        Returns:
            Complete hashtag intelligence result for Phase 5 integration
        """
        try:
            content_id = f"content_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            logger.info(f"Starting comprehensive hashtag analysis for {content_id}")
            
            # Step 1: Generate hashtags from content
            hashtag_set = await generate_hashtags_for_content(
                audio_path=audio_path,
                platform=platform,
                strategy=strategy
            )
            
            if not hashtag_set:
                logger.error("Failed to generate hashtags from content")
                return None
                
            # Step 2: Enhance hashtags with multi-modal context
            if multi_modal_context:
                hashtag_set = await self._enhance_hashtags_with_context(
                    hashtag_set, multi_modal_context, platform
                )
                
            # Step 3: Advanced analysis if enabled
            trend_analysis = []
            competition_analysis = []
            timing_recommendations = []
            reach_prediction = None
            
            if enable_advanced_analysis:
                # Extract hashtags for analysis
                all_hashtags = [h.hashtag for h in hashtag_set.primary_hashtags + hashtag_set.secondary_hashtags]
                
                # Trend analysis
                trend_analysis = await analyze_hashtag_trends(
                    all_hashtags[:10], platform, 30  # Top 10 hashtags, 30-day window
                )
                
                # Competition analysis  
                competition_analysis = await analyze_competition(
                    all_hashtags[:8], platform  # Top 8 hashtags
                )
                
                # Timing recommendations
                timing_recommendations = await get_optimal_timing(
                    all_hashtags[:5], platform  # Top 5 hashtags
                )
                
                # Reach prediction
                reach_prediction = await predict_reach(
                    all_hashtags[:8], platform, "general"
                )
                
            # Step 4: Calculate overall confidence
            confidence_score = await self._calculate_overall_confidence(
                hashtag_set, trend_analysis, competition_analysis, reach_prediction
            )
            
            # Step 5: Create comprehensive result
            result = HashtagIntelligenceResult(
                content_id=content_id,
                platform=platform,
                hashtag_set=hashtag_set,
                trend_analysis=trend_analysis,
                competition_analysis=competition_analysis,
                timing_recommendations=timing_recommendations,
                reach_prediction=reach_prediction,
                confidence_score=confidence_score,
                processing_timestamp=datetime.now().isoformat(),
                content_analysis_metadata={
                    'strategy_used': strategy,
                    'multi_modal_enhanced': multi_modal_context is not None,
                    'advanced_analysis_enabled': enable_advanced_analysis,
                    'total_hashtags_generated': len(hashtag_set.primary_hashtags + hashtag_set.secondary_hashtags)
                }
            )
            
            # Cache result
            self.integration_cache[content_id] = result
            
            logger.info(f"Comprehensive hashtag analysis completed for {content_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error in comprehensive hashtag analysis: {e}")
            return None
            
    async def _enhance_hashtags_with_context(
        self,
        hashtag_set: HashtagSet,
        context: MultiModalHashtagContext,
        platform: str
    ) -> HashtagSet:
        """Enhance hashtags with multi-modal context"""
        
        try:
            enhanced_primary = []
            enhanced_secondary = []
            
            # Enhance primary hashtags
            for hashtag in hashtag_set.primary_hashtags:
                enhanced_hashtag = await self._enhance_single_hashtag(
                    hashtag, context, platform, is_primary=True
                )
                enhanced_primary.append(enhanced_hashtag)
                
            # Enhance secondary hashtags
            for hashtag in hashtag_set.secondary_hashtags:
                enhanced_hashtag = await self._enhance_single_hashtag(
                    hashtag, context, platform, is_primary=False
                )
                enhanced_secondary.append(enhanced_hashtag)
                
            # Generate additional context-based hashtags
            context_hashtags = await self._generate_context_hashtags(context, platform)
            
            # Add context hashtags to secondary
            enhanced_secondary.extend(context_hashtags[:5])  # Add up to 5 context hashtags
            
            # Update hashtag set
            hashtag_set.primary_hashtags = enhanced_primary
            hashtag_set.secondary_hashtags = enhanced_secondary
            
            # Update expected reach with context enhancement
            context_boost = await self._calculate_context_boost(context)
            hashtag_set.expected_reach_increase *= (1 + context_boost)
            
            return hashtag_set
            
        except Exception as e:
            logger.error(f"Error enhancing hashtags with context: {e}")
            return hashtag_set
            
    async def _enhance_single_hashtag(
        self,
        hashtag: HashtagRecommendation,
        context: MultiModalHashtagContext,
        platform: str,
        is_primary: bool
    ) -> HashtagRecommendation:
        """Enhance a single hashtag with multi-modal context"""
        
        # Visual context enhancement
        if context.visual_features:
            visual_boost = await self._calculate_visual_relevance(
                hashtag.hashtag, context.visual_features
            )
            hashtag.relevance_score = min(hashtag.relevance_score * (1 + visual_boost), 1.0)
            
        # Audio context enhancement
        if context.audio_features:
            audio_boost = await self._calculate_audio_relevance(
                hashtag.hashtag, context.audio_features
            )
            hashtag.relevance_score = min(hashtag.relevance_score * (1 + audio_boost), 1.0)
            
        # Theme alignment
        if context.content_themes:
            theme_alignment = await self._calculate_theme_alignment(
                hashtag.hashtag, context.content_themes
            )
            hashtag.confidence = min(hashtag.confidence * (1 + theme_alignment), 1.0)
            
        # Audience insights
        if context.audience_insights:
            audience_boost = await self._calculate_audience_relevance(
                hashtag.hashtag, context.audience_insights
            )
            hashtag.reach_prediction = int(hashtag.reach_prediction * (1 + audience_boost))
            
        # Platform-specific enhancements
        if context.platform_requirements:
            platform_boost = context.platform_requirements.get(platform, {}).get('hashtag_multiplier', 1.0)
            hashtag.platform_optimization[platform] = min(
                hashtag.platform_optimization.get(platform, 0.5) * platform_boost, 1.0
            )
            
        return hashtag
        
    async def _generate_context_hashtags(
        self,
        context: MultiModalHashtagContext,
        platform: str
    ) -> List[HashtagRecommendation]:
        """Generate additional hashtags from multi-modal context"""
        
        context_hashtags = []
        
        try:
            # Visual feature hashtags
            if context.visual_features:
                visual_hashtags = await self._extract_visual_hashtags(context.visual_features)
                context_hashtags.extend(visual_hashtags)
                
            # Audio feature hashtags
            if context.audio_features:
                audio_hashtags = await self._extract_audio_hashtags(context.audio_features)
                context_hashtags.extend(audio_hashtags)
                
            # Brand context hashtags
            if context.brand_context:
                brand_hashtags = await self._extract_brand_hashtags(context.brand_context)
                context_hashtags.extend(brand_hashtags)
                
            # Limit and score context hashtags
            context_hashtags = context_hashtags[:10]  # Max 10 context hashtags
            
            return context_hashtags
            
        except Exception as e:
            logger.error(f"Error generating context hashtags: {e}")
            return []
            
    async def _calculate_visual_relevance(
        self,
        hashtag: str,
        visual_features: Dict[str, Any]
    ) -> float:
        """Calculate visual relevance boost for hashtag"""
        
        # Mock visual relevance calculation
        # In production, this would analyze visual features against hashtag semantics
        
        visual_keywords = visual_features.get('detected_objects', [])
        colors = visual_features.get('dominant_colors', [])
        composition = visual_features.get('composition_analysis', {})
        
        relevance_boost = 0.0
        
        # Object detection relevance
        if visual_keywords:
            keyword_matches = sum(1 for keyword in visual_keywords if keyword.lower() in hashtag.lower())
            relevance_boost += keyword_matches * 0.1
            
        # Color relevance (for color-themed hashtags)
        color_hashtags = ['red', 'blue', 'green', 'black', 'white', 'pink', 'purple', 'yellow']
        if any(color in hashtag.lower() for color in color_hashtags):
            relevance_boost += 0.15
            
        return min(relevance_boost, 0.3)  # Max 30% boost
        
    async def _calculate_audio_relevance(
        self,
        hashtag: str,
        audio_features: Dict[str, Any]
    ) -> float:
        """Calculate audio relevance boost for hashtag"""
        
        # Mock audio relevance calculation
        music_genre = audio_features.get('music_genre', '')
        tempo = audio_features.get('tempo', 'medium')
        mood = audio_features.get('mood', 'neutral')
        
        relevance_boost = 0.0
        
        # Genre matching
        if music_genre and music_genre.lower() in hashtag.lower():
            relevance_boost += 0.2
            
        # Tempo matching
        tempo_hashtags = ['slow', 'fast', 'upbeat', 'chill', 'energetic']
        if any(tempo_tag in hashtag.lower() for tempo_tag in tempo_hashtags):
            relevance_boost += 0.1
            
        # Mood matching  
        mood_hashtags = ['happy', 'sad', 'energetic', 'calm', 'exciting']
        if any(mood_tag in hashtag.lower() for mood_tag in mood_hashtags):
            relevance_boost += 0.1
            
        return min(relevance_boost, 0.25)  # Max 25% boost
        
    async def _calculate_theme_alignment(
        self,
        hashtag: str,
        themes: List[str]
    ) -> float:
        """Calculate theme alignment boost"""
        
        theme_matches = sum(1 for theme in themes if theme.lower() in hashtag.lower())
        return min(theme_matches * 0.15, 0.3)  # Max 30% boost
        
    async def _calculate_audience_relevance(
        self,
        hashtag: str,
        audience_insights: Dict[str, Any]
    ) -> float:
        """Calculate audience relevance boost"""
        
        # Mock audience relevance - in production would use audience demographics
        target_age = audience_insights.get('primary_age_group', '25-34')
        interests = audience_insights.get('top_interests', [])
        
        relevance_boost = 0.0
        
        # Age group relevance
        age_hashtags = ['gen', 'millennial', 'boomer', 'teen', 'adult']
        if any(age_tag in hashtag.lower() for age_tag in age_hashtags):
            relevance_boost += 0.1
            
        # Interest relevance
        if interests:
            interest_matches = sum(1 for interest in interests if interest.lower() in hashtag.lower())
            relevance_boost += interest_matches * 0.1
            
        return min(relevance_boost, 0.25)  # Max 25% boost
        
    async def _calculate_context_boost(
        self,
        context: MultiModalHashtagContext
    ) -> float:
        """Calculate overall context enhancement boost"""
        
        boost_factors = []
        
        if context.visual_features:
            boost_factors.append(0.1)
        if context.audio_features:
            boost_factors.append(0.1)  
        if context.content_themes:
            boost_factors.append(0.05)
        if context.audience_insights:
            boost_factors.append(0.08)
        if context.brand_context:
            boost_factors.append(0.07)
            
        return sum(boost_factors)
        
    async def _extract_visual_hashtags(
        self,
        visual_features: Dict[str, Any]
    ) -> List[HashtagRecommendation]:
        """Extract hashtags from visual features"""
        
        visual_hashtags = []
        
        # Extract from detected objects
        objects = visual_features.get('detected_objects', [])
        for obj in objects[:3]:  # Top 3 objects
            hashtag = obj.lower().replace(' ', '')
            if len(hashtag) > 3:
                visual_hashtags.append(HashtagRecommendation(
                    hashtag=hashtag,
                    relevance_score=0.7,
                    popularity_score=0.4,
                    competition_score=0.5,
                    reach_prediction=8000,
                    hashtag_type='visual_context',
                    platform_optimization={'instagram': 0.8, 'tiktok': 0.7},
                    confidence=0.7
                ))
                
        # Extract from scene analysis
        scene = visual_features.get('scene_type', '')
        if scene:
            scene_hashtag = scene.lower().replace(' ', '')
            if len(scene_hashtag) > 3:
                visual_hashtags.append(HashtagRecommendation(
                    hashtag=scene_hashtag,
                    relevance_score=0.8,
                    popularity_score=0.5,
                    competition_score=0.4,
                    reach_prediction=12000,
                    hashtag_type='scene_context',
                    platform_optimization={'instagram': 0.9, 'tiktok': 0.8},
                    confidence=0.8
                ))
                
        return visual_hashtags
        
    async def _extract_audio_hashtags(
        self,
        audio_features: Dict[str, Any]
    ) -> List[HashtagRecommendation]:
        """Extract hashtags from audio features"""
        
        audio_hashtags = []
        
        # Extract from music genre
        genre = audio_features.get('music_genre', '')
        if genre:
            genre_hashtag = genre.lower().replace(' ', '')
            audio_hashtags.append(HashtagRecommendation(
                hashtag=genre_hashtag,
                relevance_score=0.75,
                popularity_score=0.6,
                competition_score=0.6,
                reach_prediction=15000,
                hashtag_type='audio_context',
                platform_optimization={'tiktok': 0.9, 'instagram': 0.7},
                confidence=0.8
            ))
            
        # Extract from mood
        mood = audio_features.get('mood', '')
        if mood and mood != 'neutral':
            mood_hashtag = mood.lower()
            audio_hashtags.append(HashtagRecommendation(
                hashtag=mood_hashtag,
                relevance_score=0.7,
                popularity_score=0.5,
                competition_score=0.5,
                reach_prediction=10000,
                hashtag_type='mood_context',
                platform_optimization={'tiktok': 0.8, 'instagram': 0.6},
                confidence=0.7
            ))
            
        return audio_hashtags
        
    async def _extract_brand_hashtags(
        self,
        brand_context: Dict[str, Any]
    ) -> List[HashtagRecommendation]:
        """Extract hashtags from brand context"""
        
        brand_hashtags = []
        
        # Brand name hashtag
        brand_name = brand_context.get('brand_name', '')
        if brand_name:
            brand_hashtag = brand_name.lower().replace(' ', '')
            brand_hashtags.append(HashtagRecommendation(
                hashtag=brand_hashtag,
                relevance_score=0.9,
                popularity_score=0.3,  # Brand hashtags typically lower popularity
                competition_score=0.2,  # But lower competition
                reach_prediction=5000,
                hashtag_type='brand_context',
                platform_optimization={'instagram': 0.9, 'tiktok': 0.6, 'linkedin': 0.8},
                confidence=0.9
            ))
            
        # Brand category hashtags
        category = brand_context.get('industry_category', '')
        if category:
            category_hashtag = category.lower().replace(' ', '')
            brand_hashtags.append(HashtagRecommendation(
                hashtag=category_hashtag,
                relevance_score=0.8,
                popularity_score=0.6,
                competition_score=0.7,
                reach_prediction=18000,
                hashtag_type='industry_context',
                platform_optimization={'linkedin': 0.9, 'instagram': 0.7},
                confidence=0.8
            ))
            
        return brand_hashtags
        
    async def _calculate_overall_confidence(
        self,
        hashtag_set: HashtagSet,
        trend_analysis: List[TrendCorrelation],
        competition_analysis: List[HashtagCompetition],
        reach_prediction: Optional[ReachPrediction]
    ) -> float:
        """Calculate overall confidence score for the analysis"""
        
        confidence_factors = []
        
        # Hashtag set confidence
        confidence_factors.append(hashtag_set.confidence_score * 0.3)
        
        # Trend analysis confidence
        if trend_analysis:
            trend_confidence = sum(t.confidence_score for t in trend_analysis) / len(trend_analysis)
            confidence_factors.append(trend_confidence * 0.2)
        else:
            confidence_factors.append(0.5 * 0.2)  # Neutral if no trend analysis
            
        # Competition analysis confidence
        if competition_analysis:
            # Higher opportunity score = higher confidence
            comp_confidence = sum(c.opportunity_score for c in competition_analysis) / len(competition_analysis)
            confidence_factors.append(comp_confidence * 0.2)
        else:
            confidence_factors.append(0.5 * 0.2)
            
        # Reach prediction confidence
        if reach_prediction:
            confidence_factors.append(reach_prediction.prediction_confidence * 0.3)
        else:
            confidence_factors.append(0.5 * 0.3)
            
        return sum(confidence_factors)
        
    async def track_hashtag_performance_integration(
        self,
        hashtag_result: HashtagIntelligenceResult,
        actual_performance_metrics: Dict[str, Any]
    ) -> Optional[HashtagPerformanceData]:
        """
        Track performance of hashtags used in multi-modal content
        Integration point for Phase 5 performance feedback
        """
        try:
            logger.info(f"Tracking performance for content {hashtag_result.content_id}")
            
            # Track performance using the performance engine
            performance_data = await track_performance(
                hashtag_set=hashtag_result.hashtag_set,
                platform=hashtag_result.platform,
                content_id=hashtag_result.content_id,
                metrics=actual_performance_metrics
            )
            
            if performance_data:
                # Store cross-modal performance mapping
                self.cross_modal_mappings[hashtag_result.content_id] = {
                    'performance_data': asdict(performance_data),
                    'original_prediction': asdict(hashtag_result.reach_prediction) if hashtag_result.reach_prediction else None,
                    'confidence_score': hashtag_result.confidence_score,
                    'multi_modal_context': hashtag_result.content_analysis_metadata
                }
                
                logger.info(f"Performance tracking completed for {hashtag_result.content_id}")
                
            return performance_data
            
        except Exception as e:
            logger.error(f"Error tracking hashtag performance: {e}")
            return None
            
    def get_integration_status(self) -> Dict[str, Any]:
        """Get comprehensive status of hashtag intelligence integration"""
        
        return {
            'service_name': 'Hashtag Intelligence Integration API',
            'version': '1.0.0',
            'status': 'operational',
            'components': {
                'hashtag_generation': get_hashtag_intelligence_status(),
                'trend_analysis': get_trend_analysis_status(),
                'competition_analysis': get_competition_analysis_status(),
                'performance_tracking': get_performance_tracking_status()
            },
            'integration_metrics': {
                'cached_results': len(self.integration_cache),
                'cross_modal_mappings': len(self.cross_modal_mappings),
                'phase_5_ready': True
            },
            'capabilities': [
                'multi_modal_context_enhancement',
                'comprehensive_hashtag_analysis',
                'performance_prediction',
                'trend_correlation_analysis',
                'competition_gap_identification',
                'cross_platform_optimization'
            ],
            'last_updated': datetime.now().isoformat()
        }
        
    async def get_hashtag_recommendations_for_multimodal(
        self,
        content_themes: List[str],
        visual_context: Optional[Dict[str, Any]] = None,
        audio_context: Optional[Dict[str, Any]] = None,
        platform: str = "instagram",
        max_hashtags: int = 20
    ) -> List[HashtagRecommendation]:
        """
        Quick hashtag recommendations for Phase 5 multi-modal content
        Optimized for real-time integration
        """
        try:
            # Create simplified multi-modal context
            context = MultiModalHashtagContext(
                visual_features=visual_context,
                audio_features=audio_context,
                content_themes=content_themes
            )
            
            # Generate base hashtags from themes
            base_hashtags = []
            for theme in content_themes[:5]:  # Top 5 themes
                theme_hashtag = theme.lower().replace(' ', '')
                if len(theme_hashtag) > 2:
                    base_hashtags.append(HashtagRecommendation(
                        hashtag=theme_hashtag,
                        relevance_score=0.8,
                        popularity_score=0.6,
                        competition_score=0.5,
                        reach_prediction=12000,
                        hashtag_type='theme_based',
                        platform_optimization={platform: 0.7},
                        confidence=0.7
                    ))
                    
            # Add context-based hashtags
            if visual_context:
                visual_hashtags = await self._extract_visual_hashtags(visual_context)
                base_hashtags.extend(visual_hashtags)
                
            if audio_context:
                audio_hashtags = await self._extract_audio_hashtags(audio_context)
                base_hashtags.extend(audio_hashtags)
                
            # Sort by relevance and return top hashtags
            base_hashtags.sort(key=lambda h: h.relevance_score * h.confidence, reverse=True)
            
            return base_hashtags[:max_hashtags]
            
        except Exception as e:
            logger.error(f"Error getting multimodal hashtag recommendations: {e}")
            return []

# Singleton instance for global access
hashtag_intelligence_api = HashtagIntelligenceAPI()

# Main integration functions for Phase 5
async def analyze_content_for_hashtags(
    audio_path: Union[str, Path],
    platform: str = "instagram",
    multi_modal_context: Optional[MultiModalHashtagContext] = None
) -> Optional[HashtagIntelligenceResult]:
    """
    Main entry point for Phase 5: Comprehensive hashtag analysis
    """
    return await hashtag_intelligence_api.analyze_content_hashtags(
        audio_path=audio_path,
        platform=platform,
        multi_modal_context=multi_modal_context
    )

async def get_multimodal_hashtag_recommendations(
    content_themes: List[str],
    visual_context: Optional[Dict[str, Any]] = None,
    audio_context: Optional[Dict[str, Any]] = None,
    platform: str = "instagram"
) -> List[HashtagRecommendation]:
    """
    Quick hashtag recommendations for multi-modal content
    """
    return await hashtag_intelligence_api.get_hashtag_recommendations_for_multimodal(
        content_themes=content_themes,
        visual_context=visual_context,
        audio_context=audio_context,
        platform=platform
    )

def get_hashtag_integration_status() -> Dict[str, Any]:
    """
    Get integration API status for health checks
    """
    return hashtag_intelligence_api.get_integration_status()