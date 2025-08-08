"""
Viral Moment Hijacking Recommendations Engine
Part of Checkpoint 7.3: Real-Time Trend Surfing System

Advanced AI system to identify and capitalize on viral moments with intelligent
hijacking strategies for maximum organic reach. Major competitive advantage over OpusClip.
"""

import logging
import asyncio
import json
import re
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, asdict
from enum import Enum
from collections import defaultdict, Counter, deque
import hashlib

# Analysis libraries
from textblob import TextBlob


class ViralPattern(Enum):
    """Types of viral patterns"""
    EXPLOSIVE_GROWTH = "explosive_growth"
    STEADY_CLIMB = "steady_climb"
    PEAK_AND_SUSTAIN = "peak_and_sustain"
    CYCLICAL_WAVES = "cyclical_waves"
    FLASH_VIRAL = "flash_viral"
    SNOWBALL_EFFECT = "snowball_effect"


class HijackStrategy(Enum):
    """Viral hijacking strategies"""
    EARLY_RIDER = "early_rider"  # Jump on early before peak
    PEAK_SURFER = "peak_surfer"  # Ride at peak momentum
    SECOND_WAVE = "second_wave"  # Create follow-up content
    SPIN_OFF = "spin_off"  # Create related/derivative content
    CONTRARIAN_ANGLE = "contrarian_angle"  # Present opposite viewpoint
    META_COMMENTARY = "meta_commentary"  # Comment on the viral moment itself
    REMIX_HIJACK = "remix_hijack"  # Remix/reinterpret the viral content
    CROSSOVER_CONNECT = "crossover_connect"  # Connect to different viral moments
    EDUCATIONAL_HIJACK = "educational_hijack"  # Explain the viral phenomenon
    NOSTALGIA_TRIGGER = "nostalgia_trigger"  # Connect to past viral moments


@dataclass
class ViralMoment:
    """Viral moment data structure"""
    moment_id: str
    content_description: str
    source_platform: str
    viral_keywords: List[str]
    engagement_metrics: Dict[str, int]
    growth_velocity: float  # Rate of viral spread
    viral_pattern: ViralPattern
    peak_timestamp: datetime
    current_phase: str  # emerging, growing, peak, declining, dead
    sentiment: float
    geographic_spread: List[str]
    demographic_appeal: Dict[str, float]
    content_categories: List[str]
    estimated_lifespan: int  # hours
    hijack_difficulty: float  # 0-1 (0=easy, 1=very difficult)
    competition_level: float  # 0-1
    brand_safety_score: float  # 0-1
    viral_score: float  # Overall viral potential 0-1


@dataclass
class HijackOpportunity:
    """Viral hijacking opportunity"""
    opportunity_id: str
    viral_moment: ViralMoment
    hijack_strategy: HijackStrategy
    content_suggestion: str
    angle_description: str
    optimal_timing: datetime
    time_window: int  # minutes remaining
    success_probability: float
    estimated_reach: int
    effort_level: str  # low, medium, high
    platform_recommendations: List[str]
    content_format: str
    key_elements: List[str]
    hashtags: List[str]
    visual_requirements: List[str]
    risk_level: str
    competitive_advantage: str


@dataclass
class HijackCampaign:
    """Complete viral hijacking campaign"""
    campaign_id: str
    primary_opportunity: HijackOpportunity
    supporting_opportunities: List[HijackOpportunity]
    cross_platform_strategy: Dict[str, str]
    content_sequence: List[str]
    timing_schedule: Dict[str, datetime]
    success_metrics: Dict[str, float]
    contingency_plans: List[str]


class ViralMomentHijacker:
    """
    Viral Moment Hijacking Recommendations Engine
    
    Key Features:
    - Real-time viral moment detection
    - Pattern recognition and classification
    - Optimal timing calculation
    - Multi-strategy hijacking recommendations
    - Competition analysis and differentiation
    - Risk assessment and brand safety
    - Cross-platform optimization
    - Success probability modeling
    - Automated campaign generation
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Viral detection parameters
        self.viral_thresholds = {
            'engagement_velocity': 1000,  # Engagements per hour
            'growth_rate': 2.0,  # 2x growth rate
            'cross_platform_mentions': 3,  # Mentioned on 3+ platforms
            'sentiment_intensity': 0.3  # Absolute sentiment > 0.3
        }
        
        # Pattern recognition weights
        self.pattern_weights = {
            'velocity_consistency': 0.3,
            'peak_sharpness': 0.25,
            'sustain_ability': 0.2,
            'platform_spread': 0.15,
            'demographic_penetration': 0.1
        }
        
        # Strategy effectiveness by phase
        self.strategy_effectiveness = {
            'emerging': {
                HijackStrategy.EARLY_RIDER: 0.95,
                HijackStrategy.EDUCATIONAL_HIJACK: 0.8,
                HijackStrategy.SPIN_OFF: 0.7
            },
            'growing': {
                HijackStrategy.EARLY_RIDER: 0.9,
                HijackStrategy.PEAK_SURFER: 0.85,
                HijackStrategy.REMIX_HIJACK: 0.8,
                HijackStrategy.CONTRARIAN_ANGLE: 0.75
            },
            'peak': {
                HijackStrategy.PEAK_SURFER: 0.95,
                HijackStrategy.META_COMMENTARY: 0.85,
                HijackStrategy.REMIX_HIJACK: 0.8,
                HijackStrategy.CROSSOVER_CONNECT: 0.7
            },
            'declining': {
                HijackStrategy.SECOND_WAVE: 0.9,
                HijackStrategy.NOSTALGIA_TRIGGER: 0.8,
                HijackStrategy.META_COMMENTARY: 0.7,
                HijackStrategy.CONTRARIAN_ANGLE: 0.6
            }
        }
        
        # Platform viral characteristics
        self.platform_characteristics = {
            'tiktok': {
                'viral_speed': 0.95,  # Very fast viral spread
                'peak_duration': 2,   # Hours at peak
                'content_lifespan': 24,  # Hours total lifespan
                'algorithm_boost': 0.9,
                'best_strategies': [HijackStrategy.REMIX_HIJACK, HijackStrategy.EARLY_RIDER]
            },
            'twitter': {
                'viral_speed': 0.9,
                'peak_duration': 4,
                'content_lifespan': 12,
                'algorithm_boost': 0.7,
                'best_strategies': [HijackStrategy.META_COMMENTARY, HijackStrategy.CONTRARIAN_ANGLE]
            },
            'instagram': {
                'viral_speed': 0.7,
                'peak_duration': 8,
                'content_lifespan': 48,
                'algorithm_boost': 0.8,
                'best_strategies': [HijackStrategy.SPIN_OFF, HijackStrategy.EDUCATIONAL_HIJACK]
            },
            'youtube': {
                'viral_speed': 0.6,
                'peak_duration': 24,
                'content_lifespan': 168,  # 1 week
                'algorithm_boost': 0.85,
                'best_strategies': [HijackStrategy.EDUCATIONAL_HIJACK, HijackStrategy.SECOND_WAVE]
            }
        }
        
        # Historical viral data for pattern analysis
        self.viral_history = deque(maxlen=1000)
        
        # Competition tracking
        self.competitor_actions = defaultdict(list)
        
        self.logger.info("Viral Moment Hijacker initialized")
    
    async def detect_viral_moments(self, monitoring_sources: List[str] = None) -> List[ViralMoment]:
        """
        Detect emerging and active viral moments across platforms
        
        Args:
            monitoring_sources: Sources to monitor for viral content
            
        Returns:
            List of detected viral moments
        """
        try:
            if monitoring_sources is None:
                monitoring_sources = ['tiktok', 'twitter', 'instagram', 'youtube', 'reddit']
            
            viral_moments = []
            
            # Simulate viral moment detection (in production would use real APIs)
            simulated_viral_data = self._get_simulated_viral_data()
            
            for data in simulated_viral_data:
                viral_moment = self._analyze_viral_candidate(data)
                if viral_moment and viral_moment.viral_score >= 0.6:
                    viral_moments.append(viral_moment)
            
            # Update viral history
            for moment in viral_moments:
                self.viral_history.append(moment)
            
            # Sort by viral score and recency
            viral_moments.sort(
                key=lambda vm: vm.viral_score * self._calculate_recency_factor(vm),
                reverse=True
            )
            
            self.logger.info(f"Detected {len(viral_moments)} viral moments")
            return viral_moments[:15]  # Top 15 viral moments
            
        except Exception as e:
            self.logger.error(f"Error detecting viral moments: {e}")
            return []
    
    async def generate_hijack_opportunities(
        self, 
        viral_moments: List[ViralMoment],
        creator_profile: Dict[str, Any] = None
    ) -> List[HijackOpportunity]:
        """
        Generate hijacking opportunities for detected viral moments
        
        Args:
            viral_moments: List of viral moments to analyze
            creator_profile: Creator profile for personalization
            
        Returns:
            List of ranked hijacking opportunities
        """
        try:
            opportunities = []
            
            for viral_moment in viral_moments:
                # Generate multiple hijacking strategies for each moment
                moment_opportunities = self._generate_strategies_for_moment(viral_moment, creator_profile)
                opportunities.extend(moment_opportunities)
            
            # Score and filter opportunities
            scored_opportunities = []
            for opp in opportunities:
                # Calculate success probability and estimated reach
                opp.success_probability = self._calculate_hijack_success_probability(opp, creator_profile)
                opp.estimated_reach = self._estimate_potential_reach(opp, creator_profile)
                
                # Only include high-potential opportunities
                if opp.success_probability > 0.4:
                    scored_opportunities.append(opp)
            
            # Rank opportunities
            scored_opportunities.sort(
                key=lambda o: (
                    o.success_probability * 
                    (o.estimated_reach / 10000) * 
                    (2.0 if o.effort_level == 'low' else 1.5 if o.effort_level == 'medium' else 1.0) *
                    (2.0 if o.risk_level == 'low' else 1.5 if o.risk_level == 'medium' else 0.5)
                ),
                reverse=True
            )
            
            self.logger.info(f"Generated {len(scored_opportunities)} hijacking opportunities")
            return scored_opportunities[:20]  # Top 20 opportunities
            
        except Exception as e:
            self.logger.error(f"Error generating hijack opportunities: {e}")
            return []
    
    async def create_hijack_campaign(
        self, 
        primary_opportunity: HijackOpportunity,
        viral_moments: List[ViralMoment],
        creator_profile: Dict[str, Any] = None
    ) -> HijackCampaign:
        """
        Create comprehensive viral hijacking campaign
        
        Args:
            primary_opportunity: Main hijacking opportunity
            viral_moments: Available viral moments for support
            creator_profile: Creator profile for optimization
            
        Returns:
            Complete hijacking campaign strategy
        """
        try:
            # Find supporting opportunities
            supporting_opportunities = self._find_supporting_opportunities(
                primary_opportunity, viral_moments, creator_profile
            )
            
            # Create cross-platform strategy
            cross_platform_strategy = self._create_cross_platform_strategy(
                primary_opportunity, supporting_opportunities
            )
            
            # Generate content sequence
            content_sequence = self._generate_content_sequence(
                primary_opportunity, supporting_opportunities
            )
            
            # Create timing schedule
            timing_schedule = self._create_timing_schedule(
                primary_opportunity, supporting_opportunities
            )
            
            # Define success metrics
            success_metrics = self._define_campaign_success_metrics(
                primary_opportunity, supporting_opportunities
            )
            
            # Create contingency plans
            contingency_plans = self._create_contingency_plans(
                primary_opportunity, viral_moments
            )
            
            campaign = HijackCampaign(
                campaign_id=f"hijack_campaign_{primary_opportunity.opportunity_id}",
                primary_opportunity=primary_opportunity,
                supporting_opportunities=supporting_opportunities,
                cross_platform_strategy=cross_platform_strategy,
                content_sequence=content_sequence,
                timing_schedule=timing_schedule,
                success_metrics=success_metrics,
                contingency_plans=contingency_plans
            )
            
            self.logger.info(f"Created hijack campaign: {campaign.campaign_id}")
            return campaign
            
        except Exception as e:
            self.logger.error(f"Error creating hijack campaign: {e}")
            return self._create_empty_campaign(primary_opportunity)
    
    def _get_simulated_viral_data(self) -> List[Dict[str, Any]]:
        """Get simulated viral data for MVP demonstration"""
        return [
            {
                'content': 'AI creates perfect video in seconds - everyone is trying this',
                'platform': 'tiktok',
                'keywords': ['AI video', 'viral trend', 'content creation'],
                'metrics': {'views': 2500000, 'likes': 180000, 'shares': 25000, 'comments': 8500},
                'growth_rate': 3.2,
                'sentiment': 0.7,
                'timestamp': datetime.now() - timedelta(hours=2),
                'categories': ['technology', 'creativity']
            },
            {
                'content': 'Small creator beats algorithm with this simple trick',
                'platform': 'youtube',
                'keywords': ['algorithm hack', 'creator tips', 'viral growth'],
                'metrics': {'views': 890000, 'likes': 45000, 'shares': 12000, 'comments': 3200},
                'growth_rate': 2.8,
                'sentiment': 0.5,
                'timestamp': datetime.now() - timedelta(hours=4),
                'categories': ['education', 'social media']
            },
            {
                'content': 'Breaking: Major platform changes algorithm overnight',
                'platform': 'twitter',
                'keywords': ['algorithm change', 'platform update', 'creator impact'],
                'metrics': {'views': 450000, 'likes': 25000, 'shares': 18000, 'comments': 5500},
                'growth_rate': 4.1,
                'sentiment': -0.3,
                'timestamp': datetime.now() - timedelta(minutes=45),
                'categories': ['news', 'social media']
            },
            {
                'content': 'This editing technique makes any video look professional',
                'platform': 'instagram',
                'keywords': ['video editing', 'professional tips', 'content quality'],
                'metrics': {'views': 320000, 'likes': 28000, 'shares': 6500, 'comments': 1800},
                'growth_rate': 2.3,
                'sentiment': 0.8,
                'timestamp': datetime.now() - timedelta(hours=1),
                'categories': ['education', 'creativity']
            },
            {
                'content': 'Controversial AI tool everyone is talking about',
                'platform': 'reddit',
                'keywords': ['AI controversy', 'tech debate', 'ethics'],
                'metrics': {'views': 180000, 'likes': 15000, 'shares': 8500, 'comments': 4200},
                'growth_rate': 2.9,
                'sentiment': -0.2,
                'timestamp': datetime.now() - timedelta(hours=6),
                'categories': ['technology', 'controversy']
            }
        ]
    
    def _analyze_viral_candidate(self, data: Dict[str, Any]) -> Optional[ViralMoment]:
        """Analyze potential viral content and create ViralMoment object"""
        try:
            # Calculate viral score
            viral_score = self._calculate_viral_score(data)
            
            if viral_score < 0.5:  # Filter out low-potential content
                return None
            
            # Determine viral pattern
            viral_pattern = self._classify_viral_pattern(data)
            
            # Determine current phase
            current_phase = self._determine_viral_phase(data)
            
            # Calculate metrics
            total_engagement = sum(data['metrics'].values())
            growth_velocity = data.get('growth_rate', 1.0)
            
            # Estimate lifespan based on platform and pattern
            platform = data.get('platform', 'unknown')
            estimated_lifespan = self.platform_characteristics.get(platform, {}).get('content_lifespan', 24)
            
            # Calculate hijack difficulty
            hijack_difficulty = self._calculate_hijack_difficulty(data, current_phase)
            
            # Calculate competition level
            competition_level = min(1.0, viral_score)  # Higher viral score = more competition
            
            # Brand safety assessment
            brand_safety_score = self._assess_brand_safety(data)
            
            viral_moment = ViralMoment(
                moment_id=self._generate_moment_id(data),
                content_description=data.get('content', ''),
                source_platform=platform,
                viral_keywords=data.get('keywords', []),
                engagement_metrics=data.get('metrics', {}),
                growth_velocity=growth_velocity,
                viral_pattern=viral_pattern,
                peak_timestamp=self._estimate_peak_time(data),
                current_phase=current_phase,
                sentiment=data.get('sentiment', 0.0),
                geographic_spread=['US', 'UK', 'CA'],  # Simplified
                demographic_appeal={'13-17': 0.3, '18-24': 0.4, '25-34': 0.3},  # Simplified
                content_categories=data.get('categories', []),
                estimated_lifespan=estimated_lifespan,
                hijack_difficulty=hijack_difficulty,
                competition_level=competition_level,
                brand_safety_score=brand_safety_score,
                viral_score=viral_score
            )
            
            return viral_moment
            
        except Exception as e:
            self.logger.error(f"Error analyzing viral candidate: {e}")
            return None
    
    def _calculate_viral_score(self, data: Dict[str, Any]) -> float:
        """Calculate comprehensive viral score"""
        metrics = data.get('metrics', {})
        growth_rate = data.get('growth_rate', 1.0)
        
        # Engagement velocity (engagements per hour)
        timestamp = data.get('timestamp', datetime.now())
        hours_old = max(1, (datetime.now() - timestamp).total_seconds() / 3600)
        
        total_engagement = sum(metrics.values())
        engagement_velocity = total_engagement / hours_old
        
        # Normalize metrics
        velocity_score = min(1.0, engagement_velocity / 50000)  # Max at 50k/hour
        growth_score = min(1.0, growth_rate / 5.0)  # Max at 5x growth
        sentiment_score = abs(data.get('sentiment', 0.0))  # Absolute sentiment
        
        # Cross-platform factor (simplified)
        cross_platform_score = 0.8  # Default
        
        # Combine scores
        viral_score = (
            velocity_score * 0.35 +
            growth_score * 0.25 +
            sentiment_score * 0.2 +
            cross_platform_score * 0.2
        )
        
        return min(1.0, viral_score)
    
    def _classify_viral_pattern(self, data: Dict[str, Any]) -> ViralPattern:
        """Classify the viral growth pattern"""
        growth_rate = data.get('growth_rate', 1.0)
        timestamp = data.get('timestamp', datetime.now())
        hours_old = (datetime.now() - timestamp).total_seconds() / 3600
        
        # Simple pattern classification (in production would use historical data)
        if growth_rate > 4.0 and hours_old < 2:
            return ViralPattern.EXPLOSIVE_GROWTH
        elif growth_rate > 2.5 and hours_old < 6:
            return ViralPattern.STEADY_CLIMB
        elif growth_rate > 2.0 and hours_old > 6:
            return ViralPattern.PEAK_AND_SUSTAIN
        elif hours_old < 1:
            return ViralPattern.FLASH_VIRAL
        else:
            return ViralPattern.SNOWBALL_EFFECT
    
    def _determine_viral_phase(self, data: Dict[str, Any]) -> str:
        """Determine current viral phase"""
        timestamp = data.get('timestamp', datetime.now())
        hours_old = (datetime.now() - timestamp).total_seconds() / 3600
        growth_rate = data.get('growth_rate', 1.0)
        
        if hours_old < 1 and growth_rate > 3.0:
            return 'emerging'
        elif hours_old < 4 and growth_rate > 2.0:
            return 'growing'
        elif hours_old < 12 and growth_rate > 1.5:
            return 'peak'
        elif hours_old < 24:
            return 'declining'
        else:
            return 'dead'
    
    def _calculate_recency_factor(self, viral_moment: ViralMoment) -> float:
        """Calculate recency factor for ranking"""
        hours_old = (datetime.now() - viral_moment.peak_timestamp).total_seconds() / 3600
        return max(0.1, 1.0 - (hours_old / 24.0))
    
    def _estimate_peak_time(self, data: Dict[str, Any]) -> datetime:
        """Estimate when viral moment will peak"""
        current_time = datetime.now()
        timestamp = data.get('timestamp', current_time)
        platform = data.get('platform', 'unknown')
        
        # Platform-specific peak timing
        platform_char = self.platform_characteristics.get(platform, {})
        peak_duration = platform_char.get('peak_duration', 12)
        
        # Estimate peak based on current phase and growth
        hours_old = (current_time - timestamp).total_seconds() / 3600
        growth_rate = data.get('growth_rate', 1.0)
        
        if growth_rate > 3.0:
            hours_to_peak = max(0.5, 2.0 - hours_old)  # Fast-growing content peaks quickly
        else:
            hours_to_peak = max(1.0, peak_duration - hours_old)
        
        return current_time + timedelta(hours=hours_to_peak)
    
    def _calculate_hijack_difficulty(self, data: Dict[str, Any], phase: str) -> float:
        """Calculate how difficult it is to hijack this viral moment"""
        base_difficulty = {
            'emerging': 0.2,
            'growing': 0.4,
            'peak': 0.8,
            'declining': 0.6,
            'dead': 0.9
        }
        
        difficulty = base_difficulty.get(phase, 0.5)
        
        # Adjust based on competition (more popular = harder to hijack)
        total_engagement = sum(data.get('metrics', {}).values())
        competition_factor = min(0.4, total_engagement / 1000000)  # Max 0.4 additional difficulty
        
        return min(1.0, difficulty + competition_factor)
    
    def _assess_brand_safety(self, data: Dict[str, Any]) -> float:
        """Assess brand safety score for viral moment"""
        content = data.get('content', '').lower()
        keywords = [kw.lower() for kw in data.get('keywords', [])]
        
        # Risk keywords
        risk_keywords = ['controversy', 'scandal', 'death', 'violence', 'politics', 'nsfw', 'inappropriate']
        
        risk_count = 0
        for risk_word in risk_keywords:
            if risk_word in content or any(risk_word in kw for kw in keywords):
                risk_count += 1
        
        # Sentiment factor
        sentiment = data.get('sentiment', 0.0)
        sentiment_risk = max(0, -sentiment * 0.3)  # Negative sentiment adds risk
        
        # Calculate safety score (higher = safer)
        base_safety = 1.0 - (risk_count * 0.2) - sentiment_risk
        
        return max(0.0, min(1.0, base_safety))
    
    def _generate_strategies_for_moment(
        self, 
        viral_moment: ViralMoment,
        creator_profile: Dict[str, Any] = None
    ) -> List[HijackOpportunity]:
        """Generate multiple hijacking strategies for a viral moment"""
        opportunities = []
        
        # Get effective strategies for current phase
        phase_strategies = self.strategy_effectiveness.get(viral_moment.current_phase, {})
        
        for strategy, effectiveness in phase_strategies.items():
            if effectiveness < 0.6:  # Filter out low-effectiveness strategies
                continue
            
            opportunity = self._create_hijack_opportunity(viral_moment, strategy, creator_profile)
            if opportunity:
                opportunities.append(opportunity)
        
        return opportunities
    
    def _create_hijack_opportunity(
        self, 
        viral_moment: ViralMoment,
        strategy: HijackStrategy,
        creator_profile: Dict[str, Any] = None
    ) -> Optional[HijackOpportunity]:
        """Create specific hijack opportunity"""
        try:
            # Generate content suggestion and angle
            content_angle = self._generate_content_angle(viral_moment, strategy)
            if not content_angle:
                return None
            
            content_suggestion, angle_description = content_angle
            
            # Calculate optimal timing
            optimal_timing = self._calculate_optimal_timing(viral_moment, strategy)
            
            # Calculate time window
            time_window = self._calculate_time_window(viral_moment, strategy)
            
            # Determine effort level
            effort_level = self._determine_effort_level(strategy, viral_moment)
            
            # Get platform recommendations
            platform_recommendations = self._get_platform_recommendations(strategy, viral_moment)
            
            # Determine content format
            content_format = self._determine_content_format(strategy, viral_moment, platform_recommendations)
            
            # Generate key elements
            key_elements = self._generate_key_elements(viral_moment, strategy)
            
            # Generate hashtags
            hashtags = self._generate_hijack_hashtags(viral_moment, strategy)
            
            # Generate visual requirements
            visual_requirements = self._generate_visual_requirements(strategy, viral_moment)
            
            # Assess risk level
            risk_level = self._assess_hijack_risk(strategy, viral_moment)
            
            # Generate competitive advantage
            competitive_advantage = self._generate_competitive_advantage(strategy, viral_moment)
            
            opportunity = HijackOpportunity(
                opportunity_id=f"{viral_moment.moment_id}_{strategy.value}",
                viral_moment=viral_moment,
                hijack_strategy=strategy,
                content_suggestion=content_suggestion,
                angle_description=angle_description,
                optimal_timing=optimal_timing,
                time_window=time_window,
                success_probability=0.0,  # Will be calculated later
                estimated_reach=0,  # Will be calculated later
                effort_level=effort_level,
                platform_recommendations=platform_recommendations,
                content_format=content_format,
                key_elements=key_elements,
                hashtags=hashtags,
                visual_requirements=visual_requirements,
                risk_level=risk_level,
                competitive_advantage=competitive_advantage
            )
            
            return opportunity
            
        except Exception as e:
            self.logger.error(f"Error creating hijack opportunity: {e}")
            return None
    
    def _generate_content_angle(
        self, 
        viral_moment: ViralMoment,
        strategy: HijackStrategy
    ) -> Optional[Tuple[str, str]]:
        """Generate content suggestion and angle description"""
        content_desc = viral_moment.content_description
        keywords = viral_moment.viral_keywords
        
        angles = {
            HijackStrategy.EARLY_RIDER: (
                f"Jumping on {keywords[0] if keywords else 'this trend'} before it explodes",
                "Be one of the first to capitalize on this emerging viral moment"
            ),
            HijackStrategy.PEAK_SURFER: (
                f"My take on the viral {keywords[0] if keywords else 'moment'} everyone's talking about",
                "Ride the peak momentum with your unique perspective"
            ),
            HijackStrategy.SECOND_WAVE: (
                f"The REAL story behind {keywords[0] if keywords else 'the viral moment'}",
                "Create follow-up content that adds new value to the conversation"
            ),
            HijackStrategy.SPIN_OFF: (
                f"What {keywords[0] if keywords else 'this viral trend'} ACTUALLY means for your content",
                "Create related content that connects to the viral moment"
            ),
            HijackStrategy.CONTRARIAN_ANGLE: (
                f"Unpopular opinion: Why the {keywords[0] if keywords else 'viral trend'} is wrong",
                "Present the opposite viewpoint to stand out from the crowd"
            ),
            HijackStrategy.META_COMMENTARY: (
                f"Why everyone is obsessed with {keywords[0] if keywords else 'this viral moment'}",
                "Comment on the viral phenomenon itself and what it reveals"
            ),
            HijackStrategy.REMIX_HIJACK: (
                f"My version of the {keywords[0] if keywords else 'viral trend'} (with a twist)",
                "Remix or reinterpret the viral content with your unique style"
            ),
            HijackStrategy.CROSSOVER_CONNECT: (
                f"Connecting {keywords[0] if keywords else 'this viral moment'} to [your niche]",
                "Bridge the viral moment to your content area or expertise"
            ),
            HijackStrategy.EDUCATIONAL_HIJACK: (
                f"Explaining the {keywords[0] if keywords else 'viral phenomenon'} (what you need to know)",
                "Educate your audience about the viral moment and its significance"
            ),
            HijackStrategy.NOSTALGIA_TRIGGER: (
                f"This {keywords[0] if keywords else 'viral moment'} reminds me of [past viral moment]",
                "Connect to past viral moments or nostalgic references"
            )
        }
        
        return angles.get(strategy)
    
    def _calculate_optimal_timing(
        self, 
        viral_moment: ViralMoment,
        strategy: HijackStrategy
    ) -> datetime:
        """Calculate optimal timing for hijack strategy"""
        now = datetime.now()
        peak_time = viral_moment.peak_timestamp
        
        # Strategy-specific timing preferences
        timing_preferences = {
            HijackStrategy.EARLY_RIDER: -0.8,  # Well before peak
            HijackStrategy.PEAK_SURFER: 0.0,   # At peak
            HijackStrategy.SECOND_WAVE: 0.5,   # After peak
            HijackStrategy.SPIN_OFF: -0.3,     # Slightly before peak
            HijackStrategy.CONTRARIAN_ANGLE: 0.2,  # Just after peak
            HijackStrategy.META_COMMENTARY: 0.3,   # After peak
            HijackStrategy.REMIX_HIJACK: -0.1,     # Near peak
            HijackStrategy.CROSSOVER_CONNECT: -0.2,  # Before peak
            HijackStrategy.EDUCATIONAL_HIJACK: 0.1,   # Slightly after peak
            HijackStrategy.NOSTALGIA_TRIGGER: 0.6     # Well after peak
        }
        
        timing_offset = timing_preferences.get(strategy, 0.0)
        
        # Calculate optimal time based on peak and strategy preference
        peak_duration_hours = viral_moment.estimated_lifespan * 0.2  # Peak is 20% of total lifespan
        optimal_offset_hours = timing_offset * peak_duration_hours
        
        optimal_time = peak_time + timedelta(hours=optimal_offset_hours)
        
        # Ensure timing is not in the past
        if optimal_time < now:
            optimal_time = now + timedelta(minutes=15)  # 15 minutes from now
        
        return optimal_time
    
    def _calculate_time_window(
        self, 
        viral_moment: ViralMoment,
        strategy: HijackStrategy
    ) -> int:
        """Calculate time window remaining for strategy (in minutes)"""
        now = datetime.now()
        optimal_time = self._calculate_optimal_timing(viral_moment, strategy)
        
        # Strategy effectiveness windows
        effectiveness_windows = {
            HijackStrategy.EARLY_RIDER: 6,    # 6 hours window
            HijackStrategy.PEAK_SURFER: 3,    # 3 hours window  
            HijackStrategy.SECOND_WAVE: 12,   # 12 hours window
            HijackStrategy.SPIN_OFF: 8,       # 8 hours window
            HijackStrategy.CONTRARIAN_ANGLE: 6,  # 6 hours window
            HijackStrategy.META_COMMENTARY: 24,  # 24 hours window
            HijackStrategy.REMIX_HIJACK: 4,      # 4 hours window
            HijackStrategy.CROSSOVER_CONNECT: 10,  # 10 hours window
            HijackStrategy.EDUCATIONAL_HIJACK: 18,  # 18 hours window
            HijackStrategy.NOSTALGIA_TRIGGER: 48    # 48 hours window
        }
        
        window_hours = effectiveness_windows.get(strategy, 8)
        window_end = optimal_time + timedelta(hours=window_hours)
        
        remaining_minutes = max(0, int((window_end - now).total_seconds() / 60))
        
        return remaining_minutes
    
    def _determine_effort_level(self, strategy: HijackStrategy, viral_moment: ViralMoment) -> str:
        """Determine effort level required for strategy"""
        effort_levels = {
            HijackStrategy.EARLY_RIDER: 'low',
            HijackStrategy.PEAK_SURFER: 'low',
            HijackStrategy.SECOND_WAVE: 'medium',
            HijackStrategy.SPIN_OFF: 'medium',
            HijackStrategy.CONTRARIAN_ANGLE: 'medium',
            HijackStrategy.META_COMMENTARY: 'high',
            HijackStrategy.REMIX_HIJACK: 'high',
            HijackStrategy.CROSSOVER_CONNECT: 'medium',
            HijackStrategy.EDUCATIONAL_HIJACK: 'high',
            HijackStrategy.NOSTALGIA_TRIGGER: 'medium'
        }
        
        base_effort = effort_levels.get(strategy, 'medium')
        
        # Adjust based on viral moment complexity
        if viral_moment.hijack_difficulty > 0.8:
            effort_map = {'low': 'medium', 'medium': 'high', 'high': 'high'}
            return effort_map.get(base_effort, 'high')
        
        return base_effort
    
    def _get_platform_recommendations(
        self, 
        strategy: HijackStrategy,
        viral_moment: ViralMoment
    ) -> List[str]:
        """Get platform recommendations for strategy"""
        # Platform preferences by strategy
        strategy_platforms = {
            HijackStrategy.EARLY_RIDER: ['tiktok', 'twitter', 'instagram'],
            HijackStrategy.PEAK_SURFER: ['tiktok', 'instagram', 'twitter'],
            HijackStrategy.SECOND_WAVE: ['youtube', 'instagram', 'twitter'],
            HijackStrategy.SPIN_OFF: ['instagram', 'youtube', 'tiktok'],
            HijackStrategy.CONTRARIAN_ANGLE: ['twitter', 'youtube', 'tiktok'],
            HijackStrategy.META_COMMENTARY: ['youtube', 'twitter', 'instagram'],
            HijackStrategy.REMIX_HIJACK: ['tiktok', 'instagram', 'youtube'],
            HijackStrategy.CROSSOVER_CONNECT: ['instagram', 'youtube', 'twitter'],
            HijackStrategy.EDUCATIONAL_HIJACK: ['youtube', 'instagram', 'tiktok'],
            HijackStrategy.NOSTALGIA_TRIGGER: ['youtube', 'instagram', 'twitter']
        }
        
        recommended = strategy_platforms.get(strategy, ['all'])
        
        # Consider original platform
        if viral_moment.source_platform and viral_moment.source_platform not in recommended:
            recommended.insert(0, viral_moment.source_platform)
        
        return recommended[:3]  # Top 3 platforms
    
    def _determine_content_format(
        self, 
        strategy: HijackStrategy,
        viral_moment: ViralMoment,
        platforms: List[str]
    ) -> str:
        """Determine optimal content format"""
        format_mapping = {
            HijackStrategy.EARLY_RIDER: 'quick_reaction',
            HijackStrategy.PEAK_SURFER: 'trending_format',
            HijackStrategy.SECOND_WAVE: 'follow_up_video',
            HijackStrategy.SPIN_OFF: 'original_twist',
            HijackStrategy.CONTRARIAN_ANGLE: 'opinion_piece',
            HijackStrategy.META_COMMENTARY: 'analysis_video',
            HijackStrategy.REMIX_HIJACK: 'creative_remix',
            HijackStrategy.CROSSOVER_CONNECT: 'comparison_video',
            HijackStrategy.EDUCATIONAL_HIJACK: 'explainer_content',
            HijackStrategy.NOSTALGIA_TRIGGER: 'throwback_comparison'
        }
        
        base_format = format_mapping.get(strategy, 'standard_video')
        
        # Adjust for primary platform
        if 'tiktok' in platforms[:1]:
            return f"{base_format}_short"
        elif 'youtube' in platforms[:1]:
            return f"{base_format}_long"
        else:
            return base_format
    
    def _generate_key_elements(
        self, 
        viral_moment: ViralMoment,
        strategy: HijackStrategy
    ) -> List[str]:
        """Generate key elements to include in hijack content"""
        base_elements = [
            f"Reference to: {viral_moment.content_description[:50]}",
            f"Use trending keywords: {', '.join(viral_moment.viral_keywords[:3])}",
            "Hook viewers in first 3 seconds"
        ]
        
        # Strategy-specific elements
        strategy_elements = {
            HijackStrategy.EARLY_RIDER: [
                "Emphasize being 'first' or 'early'",
                "Predict future developments",
                "Call out the trend's potential"
            ],
            HijackStrategy.PEAK_SURFER: [
                "Acknowledge the viral moment directly",
                "Add your immediate reaction",
                "Use the exact viral format/style"
            ],
            HijackStrategy.CONTRARIAN_ANGLE: [
                "Present alternative viewpoint",
                "Use 'unpopular opinion' or 'but wait' hooks",
                "Provide counterevidence or examples"
            ],
            HijackStrategy.EDUCATIONAL_HIJACK: [
                "Break down complex concepts",
                "Provide historical context",
                "Explain 'why this matters'"
            ],
            HijackStrategy.REMIX_HIJACK: [
                "Maintain recognizable elements",
                "Add your unique twist or style",
                "Credit original while being creative"
            ]
        }
        
        specific_elements = strategy_elements.get(strategy, [])
        base_elements.extend(specific_elements)
        
        return base_elements[:6]  # Max 6 key elements
    
    def _generate_hijack_hashtags(
        self, 
        viral_moment: ViralMoment,
        strategy: HijackStrategy
    ) -> List[str]:
        """Generate hashtags for hijack content"""
        hashtags = []
        
        # Use viral keywords as hashtags
        for keyword in viral_moment.viral_keywords[:3]:
            hashtag = f"#{keyword.replace(' ', '').replace('#', '')}"
            if len(hashtag) <= 25:
                hashtags.append(hashtag)
        
        # Strategy-specific hashtags
        strategy_hashtags = {
            HijackStrategy.EARLY_RIDER: ['#EarlyAdopter', '#TrendAlert', '#FirstToSeeThis'],
            HijackStrategy.PEAK_SURFER: ['#Trending', '#ViralMoment', '#JoiningIn'],
            HijackStrategy.CONTRARIAN_ANGLE: ['#UnpopularOpinion', '#PlotTwist', '#Contrarian'],
            HijackStrategy.EDUCATIONAL_HIJACK: ['#Explained', '#LearnSomething', '#Education'],
            HijackStrategy.REMIX_HIJACK: ['#MyVersion', '#CreativeRemix', '#PutMySpinOnIt']
        }
        
        specific_tags = strategy_hashtags.get(strategy, ['#Content', '#Creator'])
        hashtags.extend(specific_tags)
        
        # Add general trending hashtags
        hashtags.extend(['#Viral', '#Trending', '#FYP'])
        
        return hashtags[:10]  # Max 10 hashtags
    
    def _generate_visual_requirements(
        self, 
        strategy: HijackStrategy,
        viral_moment: ViralMoment
    ) -> List[str]:
        """Generate visual requirements for hijack content"""
        requirements = [
            "Hook visual in first frame",
            "Include viral moment reference visually",
            "Use trending colors/aesthetics if applicable"
        ]
        
        # Strategy-specific visual requirements
        if strategy == HijackStrategy.REMIX_HIJACK:
            requirements.extend([
                "Recreate key visual elements from original",
                "Add your unique visual style",
                "Maintain recognizable format"
            ])
        elif strategy == HijackStrategy.CONTRARIAN_ANGLE:
            requirements.extend([
                "Use contrasting visual style",
                "Split screen or before/after comparisons",
                "Bold text overlays for emphasis"
            ])
        elif strategy == HijackStrategy.EDUCATIONAL_HIJACK:
            requirements.extend([
                "Clear, easy-to-read text overlays",
                "Infographic-style elements",
                "Step-by-step visual progression"
            ])
        
        return requirements[:5]  # Max 5 requirements
    
    def _assess_hijack_risk(self, strategy: HijackStrategy, viral_moment: ViralMoment) -> str:
        """Assess risk level for hijack strategy"""
        # Base risk by strategy
        strategy_risks = {
            HijackStrategy.EARLY_RIDER: 'medium',    # Risk if trend dies
            HijackStrategy.PEAK_SURFER: 'low',       # Safe at peak
            HijackStrategy.CONTRARIAN_ANGLE: 'high', # Controversial takes
            HijackStrategy.META_COMMENTARY: 'low',   # Generally safe
            HijackStrategy.REMIX_HIJACK: 'medium'    # Copyright considerations
        }
        
        base_risk = strategy_risks.get(strategy, 'medium')
        
        # Adjust based on viral moment characteristics
        if viral_moment.brand_safety_score < 0.5:
            risk_escalation = {'low': 'medium', 'medium': 'high', 'high': 'high'}
            return risk_escalation.get(base_risk, 'high')
        
        # Adjust based on competition level
        if viral_moment.competition_level > 0.8:
            risk_escalation = {'low': 'medium', 'medium': 'medium', 'high': 'high'}
            return risk_escalation.get(base_risk, 'high')
        
        return base_risk
    
    def _generate_competitive_advantage(
        self, 
        strategy: HijackStrategy,
        viral_moment: ViralMoment
    ) -> str:
        """Generate competitive advantage description"""
        advantages = {
            HijackStrategy.EARLY_RIDER: "First-mover advantage with minimal competition",
            HijackStrategy.PEAK_SURFER: "Maximum visibility during peak viral moment",
            HijackStrategy.SECOND_WAVE: "Less competition as others move on to new trends",
            HijackStrategy.CONTRARIAN_ANGLE: "Stand out from crowd with unique perspective",
            HijackStrategy.META_COMMENTARY: "Thought leadership positioning",
            HijackStrategy.REMIX_HIJACK: "Creative differentiation with recognizable elements",
            HijackStrategy.EDUCATIONAL_HIJACK: "Value-add positioning as expert/educator",
            HijackStrategy.NOSTALGIA_TRIGGER: "Emotional connection through nostalgia"
        }
        
        base_advantage = advantages.get(strategy, "Strategic viral moment capitalization")
        
        # Add viral moment specific advantages
        phase_advantages = {
            'emerging': " + Early adoption bonus",
            'growing': " + Momentum riding advantage", 
            'peak': " + Maximum exposure potential",
            'declining': " + Reduced competition window"
        }
        
        phase_bonus = phase_advantages.get(viral_moment.current_phase, "")
        
        return base_advantage + phase_bonus
    
    def _calculate_hijack_success_probability(
        self, 
        opportunity: HijackOpportunity,
        creator_profile: Dict[str, Any] = None
    ) -> float:
        """Calculate success probability for hijack opportunity"""
        factors = []
        
        # Strategy effectiveness for current phase
        phase_effectiveness = self.strategy_effectiveness.get(
            opportunity.viral_moment.current_phase, {}
        ).get(opportunity.hijack_strategy, 0.5)
        factors.append(phase_effectiveness)
        
        # Viral moment strength
        factors.append(opportunity.viral_moment.viral_score)
        
        # Timing factor
        now = datetime.now()
        optimal_timing = opportunity.optimal_timing
        time_diff_hours = abs((optimal_timing - now).total_seconds() / 3600)
        timing_factor = max(0.3, 1.0 - (time_diff_hours / 12.0))  # Decays over 12 hours
        factors.append(timing_factor)
        
        # Competition factor (inverse)
        competition_factor = 1.0 - opportunity.viral_moment.competition_level
        factors.append(competition_factor)
        
        # Brand safety factor
        factors.append(opportunity.viral_moment.brand_safety_score)
        
        # Risk adjustment
        risk_adjustments = {'low': 1.0, 'medium': 0.8, 'high': 0.5}
        risk_factor = risk_adjustments.get(opportunity.risk_level, 0.8)
        factors.append(risk_factor)
        
        # Creator profile alignment
        if creator_profile:
            creator_experience = creator_profile.get('experience_level', 0.7)
            factors.append(creator_experience)
        else:
            factors.append(0.7)  # Default
        
        return sum(factors) / len(factors)
    
    def _estimate_potential_reach(
        self, 
        opportunity: HijackOpportunity,
        creator_profile: Dict[str, Any] = None
    ) -> int:
        """Estimate potential reach for hijack opportunity"""
        base_reach = sum(opportunity.viral_moment.engagement_metrics.values()) * 0.1  # 10% of viral reach
        
        # Strategy multipliers
        strategy_multipliers = {
            HijackStrategy.EARLY_RIDER: 2.0,   # Algorithm boost for early adoption
            HijackStrategy.PEAK_SURFER: 1.5,   # Maximum visibility
            HijackStrategy.REMIX_HIJACK: 1.8,  # Creative content performs well
            HijackStrategy.CONTRARIAN_ANGLE: 1.3,  # Engagement from debate
            HijackStrategy.EDUCATIONAL_HIJACK: 1.2   # Value-add content
        }
        
        strategy_multiplier = strategy_multipliers.get(opportunity.hijack_strategy, 1.0)
        
        # Platform multipliers
        platform_multipliers = {'tiktok': 1.5, 'youtube': 1.2, 'instagram': 1.3, 'twitter': 1.1}
        platform_multiplier = 1.0
        if opportunity.platform_recommendations:
            primary_platform = opportunity.platform_recommendations[0]
            platform_multiplier = platform_multipliers.get(primary_platform, 1.0)
        
        # Success probability factor
        success_factor = opportunity.success_probability
        
        estimated_reach = int(base_reach * strategy_multiplier * platform_multiplier * success_factor)
        
        return max(1000, min(10000000, estimated_reach))  # Clamp between 1k and 10M
    
    def _find_supporting_opportunities(
        self, 
        primary_opportunity: HijackOpportunity,
        viral_moments: List[ViralMoment],
        creator_profile: Dict[str, Any] = None
    ) -> List[HijackOpportunity]:
        """Find supporting opportunities for campaign"""
        supporting = []
        
        # Look for complementary viral moments
        for viral_moment in viral_moments[:5]:  # Check top 5 viral moments
            if viral_moment.moment_id == primary_opportunity.viral_moment.moment_id:
                continue
            
            # Find opportunities that complement the primary strategy
            complementary_strategies = self._get_complementary_strategies(primary_opportunity.hijack_strategy)
            
            for strategy in complementary_strategies:
                opportunity = self._create_hijack_opportunity(viral_moment, strategy, creator_profile)
                if opportunity and opportunity.success_probability > 0.5:
                    supporting.append(opportunity)
                    break  # One opportunity per viral moment
        
        return supporting[:3]  # Max 3 supporting opportunities
    
    def _get_complementary_strategies(self, primary_strategy: HijackStrategy) -> List[HijackStrategy]:
        """Get strategies that complement the primary strategy"""
        complements = {
            HijackStrategy.EARLY_RIDER: [HijackStrategy.EDUCATIONAL_HIJACK, HijackStrategy.SPIN_OFF],
            HijackStrategy.PEAK_SURFER: [HijackStrategy.REMIX_HIJACK, HijackStrategy.META_COMMENTARY],
            HijackStrategy.CONTRARIAN_ANGLE: [HijackStrategy.EDUCATIONAL_HIJACK, HijackStrategy.META_COMMENTARY],
            HijackStrategy.EDUCATIONAL_HIJACK: [HijackStrategy.SECOND_WAVE, HijackStrategy.CROSSOVER_CONNECT],
            HijackStrategy.REMIX_HIJACK: [HijackStrategy.SECOND_WAVE, HijackStrategy.SPIN_OFF]
        }
        
        return complements.get(primary_strategy, [HijackStrategy.SECOND_WAVE])
    
    def _create_cross_platform_strategy(
        self, 
        primary_opportunity: HijackOpportunity,
        supporting_opportunities: List[HijackOpportunity]
    ) -> Dict[str, str]:
        """Create cross-platform strategy"""
        strategy = {}
        
        # Primary platform gets primary opportunity
        primary_platform = primary_opportunity.platform_recommendations[0] if primary_opportunity.platform_recommendations else 'tiktok'
        strategy[primary_platform] = f"Primary: {primary_opportunity.content_suggestion}"
        
        # Distribute supporting opportunities across other platforms
        all_platforms = ['tiktok', 'instagram', 'youtube', 'twitter']
        remaining_platforms = [p for p in all_platforms if p != primary_platform]
        
        for i, opportunity in enumerate(supporting_opportunities):
            if i < len(remaining_platforms):
                platform = remaining_platforms[i]
                strategy[platform] = f"Supporting: {opportunity.content_suggestion}"
        
        return strategy
    
    def _generate_content_sequence(
        self, 
        primary_opportunity: HijackOpportunity,
        supporting_opportunities: List[HijackOpportunity]
    ) -> List[str]:
        """Generate content creation sequence"""
        sequence = [f"1. {primary_opportunity.content_suggestion}"]
        
        for i, opportunity in enumerate(supporting_opportunities, 2):
            sequence.append(f"{i}. {opportunity.content_suggestion}")
        
        return sequence
    
    def _create_timing_schedule(
        self, 
        primary_opportunity: HijackOpportunity,
        supporting_opportunities: List[HijackOpportunity]
    ) -> Dict[str, datetime]:
        """Create timing schedule for campaign"""
        schedule = {}
        schedule['primary'] = primary_opportunity.optimal_timing
        
        # Schedule supporting content after primary
        base_time = primary_opportunity.optimal_timing
        for i, opportunity in enumerate(supporting_opportunities):
            # Space out supporting content
            delay_hours = (i + 1) * 2  # 2, 4, 6 hours after primary
            schedule[f'supporting_{i+1}'] = base_time + timedelta(hours=delay_hours)
        
        return schedule
    
    def _define_campaign_success_metrics(
        self, 
        primary_opportunity: HijackOpportunity,
        supporting_opportunities: List[HijackOpportunity]
    ) -> Dict[str, float]:
        """Define success metrics for campaign"""
        total_estimated_reach = primary_opportunity.estimated_reach
        total_estimated_reach += sum(opp.estimated_reach * 0.5 for opp in supporting_opportunities)  # Supporting at 50% efficiency
        
        return {
            'target_total_reach': total_estimated_reach,
            'target_engagement_rate': 0.05,  # 5% engagement rate
            'success_threshold': 0.7,  # 70% of target metrics
            'viral_threshold': total_estimated_reach * 2,  # 2x estimated reach = viral
            'campaign_roi': 3.0  # 3x return on effort invested
        }
    
    def _create_contingency_plans(
        self, 
        primary_opportunity: HijackOpportunity,
        viral_moments: List[ViralMoment]
    ) -> List[str]:
        """Create contingency plans for campaign"""
        plans = []
        
        # Plan for if viral moment dies early
        plans.append("If viral moment dies: Pivot to educational angle explaining why it failed")
        
        # Plan for high competition
        plans.append("If high competition: Add contrarian angle or unique personal story")
        
        # Plan for timing miss
        plans.append("If miss optimal timing: Switch to 'better late than never' or nostalgia angle")
        
        # Plan for low performance
        plans.append("If low initial performance: Double down on best-performing platform and format")
        
        # Backup viral moments
        if len(viral_moments) > 1:
            backup_moment = viral_moments[1]
            plans.append(f"Backup plan: Pivot to {backup_moment.content_description[:50]}...")
        
        return plans
    
    def _create_empty_campaign(self, primary_opportunity: HijackOpportunity) -> HijackCampaign:
        """Create empty campaign when creation fails"""
        return HijackCampaign(
            campaign_id=f"empty_campaign_{primary_opportunity.opportunity_id}",
            primary_opportunity=primary_opportunity,
            supporting_opportunities=[],
            cross_platform_strategy={},
            content_sequence=[primary_opportunity.content_suggestion],
            timing_schedule={'primary': datetime.now()},
            success_metrics={},
            contingency_plans=["Monitor for new viral opportunities"]
        )
    
    def _generate_moment_id(self, data: Dict[str, Any]) -> str:
        """Generate unique moment ID"""
        content = f"{data.get('content', '')}_{data.get('platform', '')}_{data.get('timestamp', '')}"
        return f"viral_{hashlib.md5(content.encode()).hexdigest()[:8]}"


# Example usage and testing
async def main():
    """Test the Viral Moment Hijacker"""
    hijacker = ViralMomentHijacker()
    
    print("🎯 Testing Viral Moment Hijacker...")
    
    # Test viral moment detection
    print("\n🔍 Detecting viral moments...")
    viral_moments = await hijacker.detect_viral_moments()
    
    print(f"Detected {len(viral_moments)} viral moments:")
    for i, moment in enumerate(viral_moments[:3], 1):
        print(f"\n{i}. {moment.content_description}")
        print(f"   Platform: {moment.source_platform}")
        print(f"   Phase: {moment.current_phase}")
        print(f"   Viral Score: {moment.viral_score:.2f}")
        print(f"   Competition: {moment.competition_level:.2f}")
        print(f"   Keywords: {', '.join(moment.viral_keywords[:3])}")
    
    if viral_moments:
        # Test hijack opportunity generation
        print(f"\n🎯 Generating hijack opportunities...")
        creator_profile = {
            'experience_level': 0.8,
            'content_categories': ['technology', 'education'],
            'preferred_platforms': ['tiktok', 'youtube', 'instagram'],
            'style': 'educational_entertaining'
        }
        
        opportunities = await hijacker.generate_hijack_opportunities(viral_moments[:3], creator_profile)
        
        print(f"Generated {len(opportunities)} hijack opportunities:")
        for i, opp in enumerate(opportunities[:5], 1):
            print(f"\n{i}. {opp.content_suggestion}")
            print(f"   Strategy: {opp.hijack_strategy.value}")
            print(f"   Success Probability: {opp.success_probability:.2f}")
            print(f"   Estimated Reach: {opp.estimated_reach:,}")
            print(f"   Effort Level: {opp.effort_level}")
            print(f"   Risk Level: {opp.risk_level}")
            print(f"   Time Window: {opp.time_window} minutes")
            print(f"   Platforms: {', '.join(opp.platform_recommendations)}")
            print(f"   Competitive Advantage: {opp.competitive_advantage}")
        
        if opportunities:
            # Test campaign creation
            print(f"\n🚀 Creating hijack campaign...")
            campaign = await hijacker.create_hijack_campaign(opportunities[0], viral_moments, creator_profile)
            
            print(f"Created campaign: {campaign.campaign_id}")
            print(f"Primary: {campaign.primary_opportunity.content_suggestion}")
            print(f"Supporting Opportunities: {len(campaign.supporting_opportunities)}")
            print(f"Cross-Platform Strategy: {list(campaign.cross_platform_strategy.keys())}")
            print(f"Content Sequence: {len(campaign.content_sequence)} pieces")
            print(f"Success Metrics: {campaign.success_metrics}")
            print(f"Contingency Plans: {len(campaign.contingency_plans)} plans")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())