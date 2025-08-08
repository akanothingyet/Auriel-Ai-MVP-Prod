"""
Competition Analysis Engine
Advanced hashtag competition and saturation analysis
Phase 4.2 - Hashtag Intelligence System
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import numpy as np
from collections import defaultdict, Counter
import json
import math

logger = logging.getLogger(__name__)

@dataclass
class CompetitorProfile:
    """Profile of a competitor using similar hashtags"""
    creator_id: str
    follower_count: int
    average_engagement_rate: float
    posting_frequency: float  # Posts per day
    common_hashtags: List[str]
    content_quality_score: float
    platform_authority: float
    recent_performance: Dict[str, float]  # engagement metrics

@dataclass
class HashtagCompetition:
    """Competition analysis for a specific hashtag"""
    hashtag: str
    saturation_score: float  # 0-1 scale, 1 = highly saturated
    competition_intensity: str  # 'low', 'medium', 'high', 'extreme'
    total_posts_estimate: int
    top_competitors: List[CompetitorProfile]
    entry_barrier_score: float  # How hard to compete
    opportunity_score: float  # Overall opportunity rating
    niche_opportunities: List[str]  # Sub-niches with less competition
    optimal_content_strategy: Dict[str, Any]
    trend_saturation_forecast: Dict[str, float]  # Future saturation prediction

@dataclass
class CompetitionGap:
    """Identified gap in hashtag competition"""
    hashtag_combination: List[str]
    gap_type: str  # 'temporal', 'content', 'audience', 'geographic'
    opportunity_window: Tuple[datetime, datetime]
    competition_level: str
    expected_reach: int
    confidence_score: float
    recommended_action: str
    supporting_data: Dict[str, Any]

@dataclass
class MarketPosition:
    """Market positioning analysis for content creator"""
    creator_strength: float  # 0-1 overall competitive strength
    competitive_advantages: List[str]
    weak_areas: List[str]
    recommended_hashtag_strategy: str
    target_competition_level: str
    growth_opportunities: List[CompetitionGap]
    market_share_potential: Dict[str, float]

class CompetitionAnalysisEngine:
    """
    Advanced competition analysis engine for hashtag strategy optimization
    Analyzes market saturation, competitor behavior, and identifies opportunities
    """
    
    def __init__(self, analysis_depth: str = "standard"):
        self.analysis_depth = analysis_depth  # 'basic', 'standard', 'comprehensive'
        
        # Competition database (mock data for MVP)
        self.competitor_database: Dict[str, List[CompetitorProfile]] = {}
        self.hashtag_usage_database: Dict[str, Dict[str, Any]] = {}
        self.market_trend_data: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        
        # Analysis cache
        self.competition_cache: Dict[str, HashtagCompetition] = {}
        self.gap_analysis_cache: Dict[str, List[CompetitionGap]] = {}
        
        # Initialize mock competition data
        self._initialize_competition_database()
        
        logger.info(f"Competition Analysis Engine initialized with {analysis_depth} depth")
        
    def _initialize_competition_database(self):
        """Initialize with mock competitor and usage data"""
        
        # Mock competitor profiles for different hashtag categories
        hashtag_categories = {
            'ai': {
                'high_tier': [
                    {'followers': 500000, 'engagement': 0.08, 'authority': 0.9, 'quality': 0.95},
                    {'followers': 350000, 'engagement': 0.06, 'authority': 0.85, 'quality': 0.9}
                ],
                'mid_tier': [
                    {'followers': 100000, 'engagement': 0.05, 'authority': 0.7, 'quality': 0.8},
                    {'followers': 75000, 'engagement': 0.07, 'authority': 0.65, 'quality': 0.75}
                ],
                'emerging': [
                    {'followers': 25000, 'engagement': 0.09, 'authority': 0.5, 'quality': 0.7},
                    {'followers': 15000, 'engagement': 0.12, 'authority': 0.4, 'quality': 0.65}
                ]
            },
            'viral': {
                'high_tier': [
                    {'followers': 2000000, 'engagement': 0.12, 'authority': 0.95, 'quality': 0.8},
                    {'followers': 1500000, 'engagement': 0.1, 'authority': 0.9, 'quality': 0.85}
                ],
                'mid_tier': [
                    {'followers': 400000, 'engagement': 0.08, 'authority': 0.7, 'quality': 0.7},
                    {'followers': 250000, 'engagement': 0.09, 'authority': 0.6, 'quality': 0.75}
                ],
                'emerging': [
                    {'followers': 50000, 'engagement': 0.15, 'authority': 0.4, 'quality': 0.6},
                    {'followers': 30000, 'engagement': 0.18, 'authority': 0.3, 'quality': 0.65}
                ]
            },
            'tutorial': {
                'high_tier': [
                    {'followers': 800000, 'engagement': 0.05, 'authority': 0.9, 'quality': 0.95},
                    {'followers': 600000, 'engagement': 0.04, 'authority': 0.85, 'quality': 0.9}
                ],
                'mid_tier': [
                    {'followers': 150000, 'engagement': 0.06, 'authority': 0.7, 'quality': 0.8},
                    {'followers': 100000, 'engagement': 0.07, 'authority': 0.65, 'quality': 0.75}
                ],
                'emerging': [
                    {'followers': 35000, 'engagement': 0.08, 'authority': 0.5, 'quality': 0.7},
                    {'followers': 20000, 'engagement': 0.1, 'authority': 0.4, 'quality': 0.68}
                ]
            }
        }
        
        # Generate competitor profiles
        for hashtag, tiers in hashtag_categories.items():
            competitors = []
            competitor_id = 0
            
            for tier_name, tier_data in tiers.items():
                for profile_data in tier_data:
                    competitor = CompetitorProfile(
                        creator_id=f"{hashtag}_creator_{competitor_id}",
                        follower_count=profile_data['followers'],
                        average_engagement_rate=profile_data['engagement'],
                        posting_frequency=np.random.uniform(0.5, 3.0),  # Posts per day
                        common_hashtags=[hashtag] + self._generate_related_hashtags(hashtag),
                        content_quality_score=profile_data['quality'],
                        platform_authority=profile_data['authority'],
                        recent_performance={
                            'avg_likes': profile_data['followers'] * profile_data['engagement'] * 0.8,
                            'avg_shares': profile_data['followers'] * profile_data['engagement'] * 0.1,
                            'avg_comments': profile_data['followers'] * profile_data['engagement'] * 0.1
                        }
                    )
                    competitors.append(competitor)
                    competitor_id += 1
                    
            self.competitor_database[hashtag] = competitors
            
        # Generate hashtag usage statistics
        for hashtag in hashtag_categories.keys():
            total_competitors = len(self.competitor_database[hashtag])
            estimated_posts = sum(c.follower_count * 0.001 for c in self.competitor_database[hashtag])
            
            self.hashtag_usage_database[hashtag] = {
                'total_posts_estimate': int(estimated_posts),
                'active_creators': total_competitors,
                'posting_frequency': np.mean([c.posting_frequency for c in self.competitor_database[hashtag]]),
                'average_engagement': np.mean([c.average_engagement_rate for c in self.competitor_database[hashtag]]),
                'market_concentration': self._calculate_market_concentration(self.competitor_database[hashtag])
            }
            
        logger.info(f"Competition database initialized with {sum(len(v) for v in self.competitor_database.values())} competitor profiles")
        
    def _generate_related_hashtags(self, primary_hashtag: str) -> List[str]:
        """Generate related hashtags for competitor profiles"""
        
        related_mapping = {
            'ai': ['tech', 'artificial', 'machine', 'learning', 'future', 'innovation'],
            'viral': ['trending', 'fyp', 'discover', 'share', 'amazing', 'wow'],
            'tutorial': ['howto', 'learn', 'guide', 'tips', 'education', 'stepbystep'],
            'tech': ['technology', 'digital', 'innovation', 'startup', 'coding', 'programming'],
            'business': ['entrepreneur', 'marketing', 'growth', 'success', 'strategy', 'leadership']
        }
        
        return related_mapping.get(primary_hashtag, ['general', 'content', 'creator'])[:4]
        
    def _calculate_market_concentration(self, competitors: List[CompetitorProfile]) -> float:
        """Calculate market concentration using Herfindahl-Hirschman Index"""
        
        total_influence = sum(c.follower_count * c.platform_authority for c in competitors)
        
        if total_influence == 0:
            return 0.0
            
        # Calculate market share for each competitor
        market_shares = [(c.follower_count * c.platform_authority) / total_influence for c in competitors]
        
        # HHI calculation
        hhi = sum(share ** 2 for share in market_shares)
        
        return hhi
        
    async def analyze_hashtag_competition(
        self,
        hashtags: List[str],
        platform: str = "instagram",
        creator_profile: Optional[Dict[str, Any]] = None
    ) -> List[HashtagCompetition]:
        """
        Comprehensive competition analysis for hashtags
        
        Args:
            hashtags: List of hashtags to analyze
            platform: Target platform 
            creator_profile: Optional creator profile for personalized analysis
            
        Returns:
            List of competition analyses
        """
        try:
            logger.info(f"Analyzing competition for {len(hashtags)} hashtags on {platform}")
            
            competitions = []
            
            for hashtag in hashtags:
                # Check cache first
                cache_key = f"{hashtag}_{platform}"
                if cache_key in self.competition_cache:
                    competitions.append(self.competition_cache[cache_key])
                    continue
                    
                # Analyze hashtag competition
                competition = await self._analyze_single_hashtag_competition(
                    hashtag, platform, creator_profile
                )
                
                if competition:
                    # Cache result
                    self.competition_cache[cache_key] = competition
                    competitions.append(competition)
                    
            logger.info(f"Completed competition analysis for {len(competitions)} hashtags")
            return competitions
            
        except Exception as e:
            logger.error(f"Error in competition analysis: {e}")
            return []
            
    async def _analyze_single_hashtag_competition(
        self,
        hashtag: str,
        platform: str,
        creator_profile: Optional[Dict[str, Any]]
    ) -> Optional[HashtagCompetition]:
        """Analyze competition for a single hashtag"""
        
        # Get competitor data
        competitors = self.competitor_database.get(hashtag, [])
        usage_data = self.hashtag_usage_database.get(hashtag, {})
        
        if not competitors and not usage_data:
            # Generate estimated competition for unknown hashtags
            return await self._estimate_hashtag_competition(hashtag, platform)
            
        # Calculate saturation score
        saturation_score = await self._calculate_saturation_score(
            hashtag, competitors, usage_data
        )
        
        # Determine competition intensity
        competition_intensity = self._classify_competition_intensity(saturation_score)
        
        # Get top competitors
        top_competitors = await self._identify_top_competitors(
            competitors, creator_profile
        )
        
        # Calculate entry barrier
        entry_barrier = await self._calculate_entry_barrier(
            competitors, usage_data
        )
        
        # Calculate opportunity score
        opportunity_score = await self._calculate_opportunity_score(
            saturation_score, entry_barrier, competitors
        )
        
        # Identify niche opportunities
        niche_opportunities = await self._find_niche_opportunities(
            hashtag, competitors
        )
        
        # Generate content strategy
        content_strategy = await self._generate_content_strategy(
            hashtag, competitors, creator_profile
        )
        
        # Forecast trend saturation
        saturation_forecast = await self._forecast_saturation_trend(
            hashtag, usage_data
        )
        
        return HashtagCompetition(
            hashtag=hashtag,
            saturation_score=saturation_score,
            competition_intensity=competition_intensity,
            total_posts_estimate=usage_data.get('total_posts_estimate', 0),
            top_competitors=top_competitors,
            entry_barrier_score=entry_barrier,
            opportunity_score=opportunity_score,
            niche_opportunities=niche_opportunities,
            optimal_content_strategy=content_strategy,
            trend_saturation_forecast=saturation_forecast
        )
        
    async def _estimate_hashtag_competition(
        self,
        hashtag: str,
        platform: str
    ) -> HashtagCompetition:
        """Estimate competition for hashtags without data"""
        
        # Simple heuristics for unknown hashtags
        hashtag_length = len(hashtag)
        
        # Longer hashtags typically have less competition
        if hashtag_length > 15:
            saturation_score = 0.2
            competition_intensity = 'low'
            entry_barrier = 0.3
        elif hashtag_length > 10:
            saturation_score = 0.4
            competition_intensity = 'medium'
            entry_barrier = 0.5
        else:
            saturation_score = 0.7
            competition_intensity = 'high'
            entry_barrier = 0.7
            
        opportunity_score = 1.0 - saturation_score
        
        return HashtagCompetition(
            hashtag=hashtag,
            saturation_score=saturation_score,
            competition_intensity=competition_intensity,
            total_posts_estimate=int(saturation_score * 100000),
            top_competitors=[],
            entry_barrier_score=entry_barrier,
            opportunity_score=opportunity_score,
            niche_opportunities=[f"{hashtag}tips", f"{hashtag}guide"],
            optimal_content_strategy={'strategy': 'niche_focus'},
            trend_saturation_forecast={'current': saturation_score, 'projected_1_month': saturation_score + 0.1}
        )
        
    async def _calculate_saturation_score(
        self,
        hashtag: str,
        competitors: List[CompetitorProfile],
        usage_data: Dict[str, Any]
    ) -> float:
        """Calculate hashtag saturation score (0-1 scale)"""
        
        factors = []
        
        # Factor 1: Number of active creators
        creator_count = len(competitors)
        if creator_count > 100:
            creator_factor = 1.0
        elif creator_count > 50:
            creator_factor = 0.8
        elif creator_count > 20:
            creator_factor = 0.6
        else:
            creator_factor = 0.3
        factors.append(creator_factor * 0.3)
        
        # Factor 2: Total estimated posts
        total_posts = usage_data.get('total_posts_estimate', 0)
        if total_posts > 500000:
            posts_factor = 1.0
        elif total_posts > 100000:
            posts_factor = 0.7
        elif total_posts > 25000:
            posts_factor = 0.5
        else:
            posts_factor = 0.2
        factors.append(posts_factor * 0.3)
        
        # Factor 3: Market concentration (high = saturated)
        market_concentration = usage_data.get('market_concentration', 0.1)
        concentration_factor = min(market_concentration * 2, 1.0)
        factors.append(concentration_factor * 0.2)
        
        # Factor 4: Average competitor strength
        if competitors:
            avg_authority = np.mean([c.platform_authority for c in competitors])
            strength_factor = avg_authority
        else:
            strength_factor = 0.5
        factors.append(strength_factor * 0.2)
        
        return sum(factors)
        
    def _classify_competition_intensity(self, saturation_score: float) -> str:
        """Classify competition intensity based on saturation score"""
        
        if saturation_score >= 0.8:
            return 'extreme'
        elif saturation_score >= 0.6:
            return 'high'
        elif saturation_score >= 0.4:
            return 'medium'
        else:
            return 'low'
            
    async def _identify_top_competitors(
        self,
        competitors: List[CompetitorProfile],
        creator_profile: Optional[Dict[str, Any]]
    ) -> List[CompetitorProfile]:
        """Identify top competitors based on influence and relevance"""
        
        if not competitors:
            return []
            
        # Score competitors based on multiple factors
        scored_competitors = []
        
        for competitor in competitors:
            # Base influence score
            influence_score = (
                math.log(competitor.follower_count + 1) * 0.4 +
                competitor.average_engagement_rate * 1000 * 0.3 +
                competitor.platform_authority * 100 * 0.3
            )
            
            # Relevance to creator profile
            relevance_score = 1.0
            if creator_profile:
                creator_followers = creator_profile.get('follower_count', 1000)
                # Competitors with similar follower counts are more relevant
                follower_ratio = min(competitor.follower_count, creator_followers) / max(competitor.follower_count, creator_followers)
                relevance_score = 0.5 + (follower_ratio * 0.5)
                
            total_score = influence_score * relevance_score
            scored_competitors.append((competitor, total_score))
            
        # Sort by total score and return top 5
        scored_competitors.sort(key=lambda x: x[1], reverse=True)
        return [comp for comp, _ in scored_competitors[:5]]
        
    async def _calculate_entry_barrier(
        self,
        competitors: List[CompetitorProfile],
        usage_data: Dict[str, Any]
    ) -> float:
        """Calculate how difficult it is to compete in this hashtag"""
        
        barriers = []
        
        # Barrier 1: Top competitor dominance
        if competitors:
            top_competitor = max(competitors, key=lambda c: c.follower_count * c.platform_authority)
            dominance = (top_competitor.follower_count * top_competitor.platform_authority) / 1000000
            barriers.append(min(dominance, 1.0) * 0.3)
        else:
            barriers.append(0.0)
            
        # Barrier 2: Average content quality
        if competitors:
            avg_quality = np.mean([c.content_quality_score for c in competitors])
            barriers.append(avg_quality * 0.2)
        else:
            barriers.append(0.0)
            
        # Barrier 3: Posting frequency requirements
        if competitors:
            avg_frequency = np.mean([c.posting_frequency for c in competitors])
            frequency_barrier = min(avg_frequency / 2.0, 1.0)  # 2 posts/day = max barrier
            barriers.append(frequency_barrier * 0.2)
        else:
            barriers.append(0.0)
            
        # Barrier 4: Market concentration
        market_concentration = usage_data.get('market_concentration', 0.1)
        barriers.append(market_concentration * 0.3)
        
        return sum(barriers)
        
    async def _calculate_opportunity_score(
        self,
        saturation_score: float,
        entry_barrier: float,
        competitors: List[CompetitorProfile]
    ) -> float:
        """Calculate overall opportunity score for hashtag"""
        
        # Base opportunity is inverse of saturation
        base_opportunity = 1.0 - saturation_score
        
        # Adjust for entry barriers
        barrier_adjusted = base_opportunity * (1.0 - entry_barrier * 0.5)
        
        # Growth potential adjustment
        if competitors:
            # Check for emerging competitors (high engagement, low followers)
            emerging_count = sum(1 for c in competitors 
                               if c.average_engagement_rate > 0.1 and c.follower_count < 50000)
            growth_factor = 1.0 + (emerging_count / len(competitors)) * 0.2
        else:
            growth_factor = 1.2  # Unknown hashtags have high growth potential
            
        final_opportunity = min(barrier_adjusted * growth_factor, 1.0)
        
        return final_opportunity
        
    async def _find_niche_opportunities(
        self,
        hashtag: str,
        competitors: List[CompetitorProfile]
    ) -> List[str]:
        """Find niche sub-hashtags with less competition"""
        
        niche_opportunities = []
        
        # Generate potential niche hashtags
        niche_suffixes = ['tips', 'guide', 'hack', 'secret', 'beginner', 'advanced', 
                         '101', 'tutorial', 'howto', 'pro', 'expert', 'daily']
        
        niche_prefixes = ['mini', 'quick', 'easy', 'free', 'ultimate', 'best', 
                         'simple', 'effective', 'smart', 'creative']
        
        # Create niche combinations
        for suffix in niche_suffixes[:4]:
            niche_hashtag = f"{hashtag}{suffix}"
            niche_opportunities.append(niche_hashtag)
            
        for prefix in niche_prefixes[:3]:
            niche_hashtag = f"{prefix}{hashtag}"
            niche_opportunities.append(niche_hashtag)
            
        # Content-specific niches
        if hashtag in ['ai', 'tech']:
            niche_opportunities.extend([f"{hashtag}coding", f"{hashtag}startup", f"{hashtag}future"])
        elif hashtag in ['tutorial', 'howto']:
            niche_opportunities.extend([f"{hashtag}design", f"{hashtag}business", f"{hashtag}art"])
            
        return niche_opportunities[:5]
        
    async def _generate_content_strategy(
        self,
        hashtag: str,
        competitors: List[CompetitorProfile],
        creator_profile: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate optimal content strategy for competing in hashtag"""
        
        strategy = {}
        
        # Analyze competitor content patterns
        if competitors:
            avg_quality = np.mean([c.content_quality_score for c in competitors])
            avg_frequency = np.mean([c.posting_frequency for c in competitors])
            
            # Quality recommendation
            if avg_quality > 0.8:
                strategy['quality_requirement'] = 'high'
                strategy['content_focus'] = 'premium_quality'
            elif avg_quality > 0.6:
                strategy['quality_requirement'] = 'medium'
                strategy['content_focus'] = 'balanced'
            else:
                strategy['quality_requirement'] = 'low'
                strategy['content_focus'] = 'volume_based'
                
            # Frequency recommendation
            if avg_frequency > 1.5:
                strategy['posting_frequency'] = 'high'
                strategy['recommended_posts_per_day'] = 2.0
            elif avg_frequency > 0.8:
                strategy['posting_frequency'] = 'medium'
                strategy['recommended_posts_per_day'] = 1.0
            else:
                strategy['posting_frequency'] = 'low'
                strategy['recommended_posts_per_day'] = 0.5
                
        # Strategy based on creator profile
        if creator_profile:
            creator_followers = creator_profile.get('follower_count', 1000)
            if creator_followers < 10000:
                strategy['approach'] = 'niche_focus'
                strategy['hashtag_mix'] = 'long_tail'
            elif creator_followers < 100000:
                strategy['approach'] = 'growth_oriented'
                strategy['hashtag_mix'] = 'balanced'
            else:
                strategy['approach'] = 'authority_building'
                strategy['hashtag_mix'] = 'broad_reach'
        else:
            strategy['approach'] = 'exploratory'
            strategy['hashtag_mix'] = 'test_and_learn'
            
        return strategy
        
    async def _forecast_saturation_trend(
        self,
        hashtag: str,
        usage_data: Dict[str, Any]
    ) -> Dict[str, float]:
        """Forecast how hashtag saturation will change"""
        
        current_saturation = usage_data.get('market_concentration', 0.5)
        
        # Simple trend extrapolation (in production would use time series analysis)
        growth_indicators = {
            'ai': 0.1,  # Growing rapidly
            'viral': 0.05,  # Moderate growth
            'tutorial': 0.02,  # Slow growth
            'trending': 0.15,  # Very rapid growth but volatile
            'tech': 0.08  # Steady growth
        }
        
        growth_rate = 0.03  # Default growth rate
        for keyword, rate in growth_indicators.items():
            if keyword in hashtag.lower():
                growth_rate = rate
                break
                
        # Forecast for different time horizons
        forecast = {
            'current': current_saturation,
            'projected_1_week': min(current_saturation + growth_rate * 0.25, 1.0),
            'projected_1_month': min(current_saturation + growth_rate, 1.0),
            'projected_3_months': min(current_saturation + growth_rate * 2.5, 1.0),
            'trend_direction': 'increasing' if growth_rate > 0.05 else 'stable'
        }
        
        return forecast
        
    async def identify_competition_gaps(
        self,
        hashtags: List[str],
        platform: str = "instagram",
        gap_types: List[str] = None
    ) -> List[CompetitionGap]:
        """
        Identify gaps in hashtag competition that present opportunities
        
        Args:
            hashtags: List of hashtags to analyze
            platform: Target platform
            gap_types: Types of gaps to look for ['temporal', 'content', 'audience']
            
        Returns:
            List of identified competition gaps
        """
        try:
            if gap_types is None:
                gap_types = ['temporal', 'content', 'audience']
                
            logger.info(f"Identifying competition gaps for {len(hashtags)} hashtags")
            
            gaps = []
            
            for hashtag in hashtags:
                # Temporal gaps - times when competition is lower
                if 'temporal' in gap_types:
                    temporal_gaps = await self._find_temporal_gaps(hashtag, platform)
                    gaps.extend(temporal_gaps)
                    
                # Content gaps - underserved content types
                if 'content' in gap_types:
                    content_gaps = await self._find_content_gaps(hashtag, platform)
                    gaps.extend(content_gaps)
                    
                # Audience gaps - underserved audience segments
                if 'audience' in gap_types:
                    audience_gaps = await self._find_audience_gaps(hashtag, platform)
                    gaps.extend(audience_gaps)
                    
            # Sort by opportunity score
            gaps.sort(key=lambda g: g.confidence_score, reverse=True)
            
            logger.info(f"Identified {len(gaps)} competition gaps")
            return gaps[:10]  # Return top 10 opportunities
            
        except Exception as e:
            logger.error(f"Error identifying competition gaps: {e}")
            return []
            
    async def _find_temporal_gaps(
        self,
        hashtag: str,
        platform: str
    ) -> List[CompetitionGap]:
        """Find temporal gaps when competition is lower"""
        
        gaps = []
        
        # Mock temporal analysis - in production would analyze posting patterns
        low_competition_times = [
            {'start_hour': 2, 'end_hour': 6, 'day': 'tuesday'},
            {'start_hour': 10, 'end_hour': 12, 'day': 'wednesday'},
            {'start_hour': 22, 'end_hour': 24, 'day': 'sunday'}
        ]
        
        for time_slot in low_competition_times:
            gap = CompetitionGap(
                hashtag_combination=[hashtag],
                gap_type='temporal',
                opportunity_window=(
                    datetime.now().replace(hour=time_slot['start_hour'], minute=0),
                    datetime.now().replace(hour=time_slot['end_hour'], minute=0)
                ),
                competition_level='low',
                expected_reach=25000,
                confidence_score=0.7,
                recommended_action=f"Post during {time_slot['day']} {time_slot['start_hour']}-{time_slot['end_hour']}",
                supporting_data={'analysis_type': 'temporal', 'platform': platform}
            )
            gaps.append(gap)
            
        return gaps
        
    async def _find_content_gaps(
        self,
        hashtag: str,
        platform: str
    ) -> List[CompetitionGap]:
        """Find content gaps in hashtag competition"""
        
        gaps = []
        
        # Mock content gap analysis
        underserved_content = [
            'beginner tutorials',
            'behind-the-scenes',
            'community challenges',
            'tool reviews'
        ]
        
        for content_type in underserved_content:
            niche_hashtag = f"{hashtag}{content_type.replace(' ', '')}"
            
            gap = CompetitionGap(
                hashtag_combination=[hashtag, niche_hashtag],
                gap_type='content',
                opportunity_window=(
                    datetime.now(),
                    datetime.now() + timedelta(days=30)
                ),
                competition_level='low',
                expected_reach=15000,
                confidence_score=0.75,
                recommended_action=f"Create {content_type} content with {hashtag}",
                supporting_data={'content_type': content_type, 'niche_hashtag': niche_hashtag}
            )
            gaps.append(gap)
            
        return gaps[:2]  # Top 2 content gaps
        
    async def _find_audience_gaps(
        self,
        hashtag: str,
        platform: str
    ) -> List[CompetitionGap]:
        """Find underserved audience segments"""
        
        gaps = []
        
        # Mock audience gap analysis
        underserved_audiences = [
            {'segment': 'beginners', 'hashtag_suffix': 'beginner'},
            {'segment': 'professionals', 'hashtag_suffix': 'pro'},
            {'segment': 'students', 'hashtag_suffix': 'student'}
        ]
        
        for audience in underserved_audiences:
            audience_hashtag = f"{hashtag}{audience['hashtag_suffix']}"
            
            gap = CompetitionGap(
                hashtag_combination=[hashtag, audience_hashtag],
                gap_type='audience',
                opportunity_window=(
                    datetime.now(),
                    datetime.now() + timedelta(days=60)
                ),
                competition_level='medium',
                expected_reach=20000,
                confidence_score=0.65,
                recommended_action=f"Target {audience['segment']} with {audience_hashtag}",
                supporting_data={'audience_segment': audience['segment']}
            )
            gaps.append(gap)
            
        return gaps[:1]  # Top audience gap

# Singleton instance for global access
competition_analysis_engine = CompetitionAnalysisEngine()

# Convenience functions for external integration
async def analyze_competition(
    hashtags: List[str],
    platform: str = "instagram",
    creator_profile: Optional[Dict[str, Any]] = None
) -> List[HashtagCompetition]:
    """
    Analyze competition for hashtags
    """
    return await competition_analysis_engine.analyze_hashtag_competition(
        hashtags, platform, creator_profile
    )

async def find_opportunities(
    hashtags: List[str],
    platform: str = "instagram"
) -> List[CompetitionGap]:
    """
    Find competition gaps and opportunities
    """
    return await competition_analysis_engine.identify_competition_gaps(
        hashtags, platform
    )

def get_competition_analysis_status() -> Dict[str, Any]:
    """Get competition analysis service status"""
    return {
        'service_available': competition_analysis_engine is not None,
        'competitor_profiles': sum(len(v) for v in competition_analysis_engine.competitor_database.values()),
        'tracked_hashtags': list(competition_analysis_engine.hashtag_usage_database.keys()),
        'cache_size': len(competition_analysis_engine.competition_cache),
        'analysis_depth': competition_analysis_engine.analysis_depth
    }