"""
Trending Topic Integration Suggestion Engine
Part of Checkpoint 7.3: Real-Time Trend Surfing System

Advanced engine to suggest optimal ways to integrate trending topics into content
for maximum viral potential and audience engagement. Competitive advantage over OpusClip.
"""

import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, asdict
from enum import Enum
import re
from collections import defaultdict, Counter


class IntegrationType(Enum):
    """Types of trend integration strategies"""
    DIRECT_REFERENCE = "direct_reference"
    CONTEXTUAL_MENTION = "contextual_mention"
    VISUAL_OVERLAY = "visual_overlay"
    HASHTAG_INTEGRATION = "hashtag_integration"
    AUDIO_SYNC = "audio_sync"
    NARRATIVE_WEAVING = "narrative_weaving"
    REACTION_RESPONSE = "reaction_response"
    CHALLENGE_PARTICIPATION = "challenge_participation"
    EDUCATIONAL_ANGLE = "educational_angle"
    COMMENTARY_ADDITION = "commentary_addition"


@dataclass
class IntegrationStrategy:
    """Specific integration strategy for a trend"""
    strategy_id: str
    integration_type: IntegrationType
    trend_keyword: str
    title: str
    description: str
    implementation_steps: List[str]
    platform_optimization: Dict[str, str]
    viral_potential: float  # 0-1
    effort_required: str  # low, medium, high
    time_investment: int  # minutes
    success_probability: float  # 0-1
    risk_level: str  # low, medium, high
    target_audience_alignment: float  # 0-1
    timing_sensitivity: int  # hours until opportunity expires


@dataclass
class ContentIntegrationPlan:
    """Complete integration plan for content"""
    content_id: str
    trend_keyword: str
    primary_strategy: IntegrationStrategy
    alternative_strategies: List[IntegrationStrategy]
    platform_specific_plans: Dict[str, IntegrationStrategy]
    estimated_engagement_boost: float
    implementation_timeline: Dict[str, int]  # task -> minutes
    risk_assessment: Dict[str, float]
    success_metrics: Dict[str, float]


@dataclass
class TrendOpportunity:
    """Identified trend opportunity"""
    opportunity_id: str
    trend_data: Dict[str, Any]
    opportunity_type: str
    urgency_level: str
    engagement_potential: float
    competition_level: float  # how many others are using this trend
    differentiation_angle: str
    recommended_action: str
    time_window: int  # minutes


class TrendIntegrationEngine:
    """
    Advanced Trending Topic Integration Suggestion Engine
    
    Key Features:
    - Multiple integration strategies per trend
    - Platform-specific optimization
    - Viral potential prediction
    - Risk-reward analysis
    - Timing optimization
    - Competition analysis
    - Audience alignment scoring
    - Success probability modeling
    - Creative angle generation
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Integration strategy templates
        self.strategy_templates = self._initialize_strategy_templates()
        
        # Platform optimization rules
        self.platform_rules = {
            'tiktok': {
                'preferred_types': [IntegrationType.CHALLENGE_PARTICIPATION, IntegrationType.AUDIO_SYNC, IntegrationType.VISUAL_OVERLAY],
                'optimal_length': 15,
                'hook_position': 3,  # seconds
                'hashtag_limit': 5,
                'text_overlay_optimal': True
            },
            'instagram': {
                'preferred_types': [IntegrationType.VISUAL_OVERLAY, IntegrationType.HASHTAG_INTEGRATION, IntegrationType.NARRATIVE_WEAVING],
                'optimal_length': 30,
                'hook_position': 5,
                'hashtag_limit': 10,
                'story_integration': True
            },
            'youtube': {
                'preferred_types': [IntegrationType.EDUCATIONAL_ANGLE, IntegrationType.COMMENTARY_ADDITION, IntegrationType.REACTION_RESPONSE],
                'optimal_length': 60,
                'hook_position': 15,
                'hashtag_limit': 15,
                'thumbnail_integration': True
            },
            'twitter': {
                'preferred_types': [IntegrationType.DIRECT_REFERENCE, IntegrationType.REACTION_RESPONSE, IntegrationType.COMMENTARY_ADDITION],
                'optimal_length': 30,
                'hook_position': 2,
                'hashtag_limit': 3,
                'thread_opportunity': True
            }
        }
        
        # Viral potential factors
        self.viral_factors = {
            'timing': 0.25,
            'trend_strength': 0.20,
            'audience_alignment': 0.20,
            'creative_uniqueness': 0.15,
            'platform_optimization': 0.10,
            'competition_level': 0.10
        }
        
        self.logger.info("Trend Integration Engine initialized")
    
    def generate_integration_strategies(
        self, 
        trend_data: Dict[str, Any], 
        content_context: Dict[str, Any],
        target_platforms: List[str] = ['all']
    ) -> List[IntegrationStrategy]:
        """
        Generate comprehensive integration strategies for a trend
        
        Args:
            trend_data: Trending topic information
            content_context: Current content context and metadata
            target_platforms: Platforms to optimize for
            
        Returns:
            List of ranked integration strategies
        """
        try:
            strategies = []
            
            # Generate strategies for each integration type
            for integration_type in IntegrationType:
                strategy = self._create_strategy_for_type(
                    integration_type, trend_data, content_context, target_platforms
                )
                if strategy:
                    strategies.append(strategy)
            
            # Calculate viral potential and success probability for each
            for strategy in strategies:
                strategy.viral_potential = self._calculate_viral_potential(strategy, trend_data)
                strategy.success_probability = self._calculate_success_probability(strategy, content_context)
            
            # Rank strategies by effectiveness
            strategies.sort(
                key=lambda s: s.viral_potential * s.success_probability * (1.5 if s.effort_required == 'low' else 1.0 if s.effort_required == 'medium' else 0.7),
                reverse=True
            )
            
            self.logger.info(f"Generated {len(strategies)} integration strategies")
            return strategies[:10]  # Top 10 strategies
            
        except Exception as e:
            self.logger.error(f"Error generating integration strategies: {e}")
            return []
    
    def create_integration_plan(
        self, 
        content_id: str,
        trend_data: Dict[str, Any],
        content_context: Dict[str, Any],
        target_platforms: List[str] = ['tiktok', 'instagram', 'youtube']
    ) -> ContentIntegrationPlan:
        """
        Create comprehensive integration plan for specific content
        
        Args:
            content_id: Unique content identifier
            trend_data: Trending topic data
            content_context: Content metadata and context
            target_platforms: Target platforms for optimization
            
        Returns:
            Complete integration plan with multiple strategies
        """
        try:
            # Generate all possible strategies
            all_strategies = self.generate_integration_strategies(trend_data, content_context, target_platforms)
            
            if not all_strategies:
                return self._create_empty_plan(content_id, trend_data.get('keyword', 'unknown'))
            
            # Select primary strategy (highest scoring)
            primary_strategy = all_strategies[0]
            
            # Select alternative strategies (next 3 highest scoring)
            alternative_strategies = all_strategies[1:4]
            
            # Create platform-specific plans
            platform_specific_plans = {}
            for platform in target_platforms:
                platform_strategy = self._optimize_strategy_for_platform(primary_strategy, platform, trend_data)
                platform_specific_plans[platform] = platform_strategy
            
            # Calculate engagement boost estimate
            engagement_boost = self._estimate_engagement_boost(primary_strategy, trend_data)
            
            # Create implementation timeline
            timeline = self._create_implementation_timeline(primary_strategy)
            
            # Assess risks
            risk_assessment = self._assess_integration_risks(primary_strategy, trend_data)
            
            # Define success metrics
            success_metrics = self._define_success_metrics(primary_strategy, engagement_boost)
            
            plan = ContentIntegrationPlan(
                content_id=content_id,
                trend_keyword=trend_data.get('keyword', ''),
                primary_strategy=primary_strategy,
                alternative_strategies=alternative_strategies,
                platform_specific_plans=platform_specific_plans,
                estimated_engagement_boost=engagement_boost,
                implementation_timeline=timeline,
                risk_assessment=risk_assessment,
                success_metrics=success_metrics
            )
            
            self.logger.info(f"Created integration plan for content {content_id}")
            return plan
            
        except Exception as e:
            self.logger.error(f"Error creating integration plan: {e}")
            return self._create_empty_plan(content_id, trend_data.get('keyword', 'unknown'))
    
    def identify_trend_opportunities(
        self, 
        trend_list: List[Dict[str, Any]],
        content_context: Dict[str, Any],
        competition_data: Optional[Dict[str, Any]] = None
    ) -> List[TrendOpportunity]:
        """
        Identify best trend opportunities for content adaptation
        
        Args:
            trend_list: List of trending topics
            content_context: Content context and metadata  
            competition_data: Optional competition analysis data
            
        Returns:
            Ranked list of trend opportunities
        """
        try:
            opportunities = []
            
            for trend_data in trend_list:
                opportunity = self._analyze_trend_opportunity(trend_data, content_context, competition_data)
                if opportunity.engagement_potential > 0.3:  # Filter out low-potential trends
                    opportunities.append(opportunity)
            
            # Rank by engagement potential and urgency
            opportunities.sort(
                key=lambda o: o.engagement_potential * (2.0 if o.urgency_level == 'critical' else 1.5 if o.urgency_level == 'high' else 1.0),
                reverse=True
            )
            
            self.logger.info(f"Identified {len(opportunities)} trend opportunities")
            return opportunities[:15]  # Top 15 opportunities
            
        except Exception as e:
            self.logger.error(f"Error identifying trend opportunities: {e}")
            return []
    
    def _initialize_strategy_templates(self) -> Dict[IntegrationType, Dict[str, Any]]:
        """Initialize strategy templates for each integration type"""
        templates = {
            IntegrationType.DIRECT_REFERENCE: {
                'base_title': 'Direct Trend Reference',
                'description_template': 'Directly mention and reference {trend} in your content',
                'effort_base': 'low',
                'viral_multiplier': 0.8,
                'platforms': ['all']
            },
            IntegrationType.CONTEXTUAL_MENTION: {
                'base_title': 'Contextual Integration',
                'description_template': 'Naturally weave {trend} into your existing narrative',
                'effort_base': 'medium',
                'viral_multiplier': 0.7,
                'platforms': ['all']
            },
            IntegrationType.VISUAL_OVERLAY: {
                'base_title': 'Visual Trend Integration',
                'description_template': 'Add visual elements referencing {trend}',
                'effort_base': 'medium',
                'viral_multiplier': 0.85,
                'platforms': ['tiktok', 'instagram', 'youtube']
            },
            IntegrationType.HASHTAG_INTEGRATION: {
                'base_title': 'Hashtag Strategy',
                'description_template': 'Use {trend} and related hashtags strategically',
                'effort_base': 'low',
                'viral_multiplier': 0.75,
                'platforms': ['tiktok', 'instagram', 'twitter']
            },
            IntegrationType.AUDIO_SYNC: {
                'base_title': 'Audio Trend Sync',
                'description_template': 'Sync your content with trending audio related to {trend}',
                'effort_base': 'high',
                'viral_multiplier': 0.9,
                'platforms': ['tiktok', 'instagram']
            },
            IntegrationType.NARRATIVE_WEAVING: {
                'base_title': 'Narrative Integration',
                'description_template': 'Weave {trend} into your storytelling naturally',
                'effort_base': 'high',
                'viral_multiplier': 0.8,
                'platforms': ['youtube', 'instagram']
            },
            IntegrationType.REACTION_RESPONSE: {
                'base_title': 'Trend Reaction',
                'description_template': 'Create reaction or response content to {trend}',
                'effort_base': 'medium',
                'viral_multiplier': 0.85,
                'platforms': ['all']
            },
            IntegrationType.CHALLENGE_PARTICIPATION: {
                'base_title': 'Challenge Participation',
                'description_template': 'Participate in or create variations of {trend} challenges',
                'effort_base': 'medium',
                'viral_multiplier': 0.95,
                'platforms': ['tiktok', 'instagram']
            },
            IntegrationType.EDUCATIONAL_ANGLE: {
                'base_title': 'Educational Approach',
                'description_template': 'Educate your audience about {trend}',
                'effort_base': 'high',
                'viral_multiplier': 0.7,
                'platforms': ['youtube', 'instagram']
            },
            IntegrationType.COMMENTARY_ADDITION: {
                'base_title': 'Commentary Integration',
                'description_template': 'Add your commentary or opinion on {trend}',
                'effort_base': 'medium',
                'viral_multiplier': 0.75,
                'platforms': ['all']
            }
        }
        
        return templates
    
    def _create_strategy_for_type(
        self, 
        integration_type: IntegrationType,
        trend_data: Dict[str, Any],
        content_context: Dict[str, Any],
        target_platforms: List[str]
    ) -> Optional[IntegrationStrategy]:
        """Create specific strategy for integration type"""
        try:
            template = self.strategy_templates.get(integration_type)
            if not template:
                return None
            
            trend_keyword = trend_data.get('keyword', '')
            
            # Check platform compatibility
            template_platforms = template['platforms']
            if template_platforms != ['all']:
                platform_match = any(p in target_platforms for p in template_platforms)
                if not platform_match and 'all' not in target_platforms:
                    return None
            
            # Generate strategy
            strategy_id = f"{integration_type.value}_{trend_keyword}_{hash(str(trend_data)) % 10000}"
            
            title = template['base_title']
            description = template['description_template'].format(trend=trend_keyword)
            
            # Generate implementation steps
            implementation_steps = self._generate_implementation_steps(integration_type, trend_data, content_context)
            
            # Generate platform optimization
            platform_optimization = self._generate_platform_optimization(integration_type, target_platforms)
            
            # Estimate time investment
            time_investment = self._estimate_time_investment(integration_type, template['effort_base'])
            
            # Calculate target audience alignment
            audience_alignment = self._calculate_audience_alignment(trend_data, content_context)
            
            # Determine timing sensitivity
            timing_sensitivity = self._calculate_timing_sensitivity(trend_data, integration_type)
            
            # Assess risk level
            risk_level = self._assess_risk_level(integration_type, trend_data)
            
            strategy = IntegrationStrategy(
                strategy_id=strategy_id,
                integration_type=integration_type,
                trend_keyword=trend_keyword,
                title=title,
                description=description,
                implementation_steps=implementation_steps,
                platform_optimization=platform_optimization,
                viral_potential=0.0,  # Will be calculated later
                effort_required=template['effort_base'],
                time_investment=time_investment,
                success_probability=0.0,  # Will be calculated later
                risk_level=risk_level,
                target_audience_alignment=audience_alignment,
                timing_sensitivity=timing_sensitivity
            )
            
            return strategy
            
        except Exception as e:
            self.logger.error(f"Error creating strategy for {integration_type}: {e}")
            return None
    
    def _generate_implementation_steps(
        self, 
        integration_type: IntegrationType,
        trend_data: Dict[str, Any],
        content_context: Dict[str, Any]
    ) -> List[str]:
        """Generate specific implementation steps for strategy"""
        trend_keyword = trend_data.get('keyword', '')
        
        base_steps = {
            IntegrationType.DIRECT_REFERENCE: [
                f"Add '{trend_keyword}' mention in opening 5 seconds",
                "Explain relevance to your content",
                f"Use {trend_keyword} hashtag in description"
            ],
            IntegrationType.CONTEXTUAL_MENTION: [
                "Identify natural integration points in your content",
                f"Weave {trend_keyword} into existing narrative",
                "Ensure seamless flow without forced placement"
            ],
            IntegrationType.VISUAL_OVERLAY: [
                f"Create text overlay with '{trend_keyword}' reference",
                "Position overlay for maximum visibility (first 3 seconds)",
                "Use trending colors/fonts if applicable"
            ],
            IntegrationType.HASHTAG_INTEGRATION: [
                f"Research related hashtags for {trend_keyword}",
                "Create hashtag mix (trending + niche + branded)",
                "Test hashtag performance and adjust"
            ],
            IntegrationType.AUDIO_SYNC: [
                f"Find trending audio related to {trend_keyword}",
                "Sync key moments to audio beats",
                "Ensure audio complements visual content"
            ],
            IntegrationType.REACTION_RESPONSE: [
                f"Research {trend_keyword} thoroughly",
                "Develop unique perspective or angle",
                "Create authentic reaction or response"
            ],
            IntegrationType.CHALLENGE_PARTICIPATION: [
                f"Study existing {trend_keyword} challenge videos",
                "Add your unique spin or variation",
                "Follow challenge format while adding personality"
            ],
            IntegrationType.EDUCATIONAL_ANGLE: [
                f"Research {trend_keyword} background",
                "Structure educational content clearly",
                "Provide value while staying trendy"
            ]
        }
        
        return base_steps.get(integration_type, [
            f"Integrate {trend_keyword} into content",
            "Optimize for platform requirements",
            "Monitor performance and adjust"
        ])
    
    def _generate_platform_optimization(
        self, 
        integration_type: IntegrationType,
        target_platforms: List[str]
    ) -> Dict[str, str]:
        """Generate platform-specific optimization recommendations"""
        optimizations = {}
        
        for platform in target_platforms:
            if platform == 'all':
                continue
                
            platform_rules = self.platform_rules.get(platform, {})
            preferred_types = platform_rules.get('preferred_types', [])
            
            if integration_type in preferred_types:
                optimizations[platform] = f"HIGHLY RECOMMENDED for {platform.upper()}"
            else:
                optimizations[platform] = f"Adapt for {platform} format"
            
            # Add specific optimizations
            if platform == 'tiktok':
                optimizations[platform] += f" - Hook within {platform_rules.get('hook_position', 3)}s"
            elif platform == 'instagram':
                optimizations[platform] += " - Consider story integration"
            elif platform == 'youtube':
                optimizations[platform] += " - Optimize thumbnail and title"
            elif platform == 'twitter':
                optimizations[platform] += " - Consider thread format"
        
        return optimizations
    
    def _estimate_time_investment(self, integration_type: IntegrationType, effort_base: str) -> int:
        """Estimate time investment in minutes for strategy implementation"""
        base_times = {
            'low': 15,
            'medium': 45,
            'high': 90
        }
        
        type_multipliers = {
            IntegrationType.HASHTAG_INTEGRATION: 0.5,
            IntegrationType.DIRECT_REFERENCE: 0.7,
            IntegrationType.AUDIO_SYNC: 1.5,
            IntegrationType.NARRATIVE_WEAVING: 1.8,
            IntegrationType.EDUCATIONAL_ANGLE: 2.0
        }
        
        base_time = base_times.get(effort_base, 45)
        multiplier = type_multipliers.get(integration_type, 1.0)
        
        return int(base_time * multiplier)
    
    def _calculate_audience_alignment(
        self, 
        trend_data: Dict[str, Any],
        content_context: Dict[str, Any]
    ) -> float:
        """Calculate how well trend aligns with target audience"""
        # Simple alignment calculation (in production would use audience analytics)
        trend_category = trend_data.get('category', '')
        content_categories = content_context.get('categories', [])
        
        if trend_category in content_categories:
            return 0.9
        
        # Category relationships
        related_categories = {
            'technology': ['business', 'education'],
            'entertainment': ['social', 'lifestyle'],
            'social': ['entertainment', 'lifestyle']
        }
        
        related = related_categories.get(trend_category, [])
        for category in content_categories:
            if category in related:
                return 0.6
        
        return 0.4  # Default moderate alignment
    
    def _calculate_timing_sensitivity(
        self, 
        trend_data: Dict[str, Any],
        integration_type: IntegrationType
    ) -> int:
        """Calculate timing sensitivity in hours"""
        urgency_level = trend_data.get('urgency_level', 'medium')
        trend_velocity = trend_data.get('velocity', 0.5)
        
        base_hours = {
            'critical': 1,
            'high': 6,
            'medium': 24,
            'low': 72
        }
        
        base = base_hours.get(urgency_level, 24)
        
        # High-velocity trends are more time-sensitive
        velocity_factor = 1.0 - (trend_velocity * 0.3)
        
        # Some integration types are less time-sensitive
        type_factors = {
            IntegrationType.EDUCATIONAL_ANGLE: 1.5,
            IntegrationType.COMMENTARY_ADDITION: 1.2,
            IntegrationType.CHALLENGE_PARTICIPATION: 0.8,
            IntegrationType.REACTION_RESPONSE: 0.6
        }
        
        type_factor = type_factors.get(integration_type, 1.0)
        
        return max(1, int(base * velocity_factor * type_factor))
    
    def _assess_risk_level(
        self, 
        integration_type: IntegrationType,
        trend_data: Dict[str, Any]
    ) -> str:
        """Assess risk level for integration strategy"""
        trend_sentiment = trend_data.get('sentiment', 0.0)
        trend_category = trend_data.get('category', '')
        
        # High-risk factors
        if trend_sentiment < -0.3:
            return 'high'
        
        if trend_category in ['controversy', 'politics']:
            return 'high'
        
        # Medium-risk factors
        risky_types = [IntegrationType.REACTION_RESPONSE, IntegrationType.COMMENTARY_ADDITION]
        if integration_type in risky_types:
            return 'medium'
        
        if trend_sentiment < 0:
            return 'medium'
        
        # Low-risk by default
        return 'low'
    
    def _calculate_viral_potential(
        self, 
        strategy: IntegrationStrategy,
        trend_data: Dict[str, Any]
    ) -> float:
        """Calculate viral potential for integration strategy"""
        factors = {}
        
        # Timing factor
        timing_hours = strategy.timing_sensitivity
        if timing_hours <= 2:
            factors['timing'] = 1.0
        elif timing_hours <= 6:
            factors['timing'] = 0.8
        elif timing_hours <= 24:
            factors['timing'] = 0.6
        else:
            factors['timing'] = 0.4
        
        # Trend strength
        factors['trend_strength'] = trend_data.get('score', 0.5)
        
        # Audience alignment
        factors['audience_alignment'] = strategy.target_audience_alignment
        
        # Creative uniqueness (based on integration type)
        uniqueness_scores = {
            IntegrationType.CHALLENGE_PARTICIPATION: 0.9,
            IntegrationType.AUDIO_SYNC: 0.85,
            IntegrationType.NARRATIVE_WEAVING: 0.8,
            IntegrationType.VISUAL_OVERLAY: 0.75,
            IntegrationType.REACTION_RESPONSE: 0.7,
            IntegrationType.EDUCATIONAL_ANGLE: 0.65,
            IntegrationType.COMMENTARY_ADDITION: 0.6,
            IntegrationType.CONTEXTUAL_MENTION: 0.55,
            IntegrationType.HASHTAG_INTEGRATION: 0.5,
            IntegrationType.DIRECT_REFERENCE: 0.45
        }
        factors['creative_uniqueness'] = uniqueness_scores.get(strategy.integration_type, 0.5)
        
        # Platform optimization (simplified)
        factors['platform_optimization'] = 0.8 if len(strategy.platform_optimization) > 2 else 0.6
        
        # Competition level (inverse - less competition = higher potential)
        factors['competition_level'] = 0.8  # Default assuming moderate competition
        
        # Calculate weighted score
        viral_potential = sum(
            factors[factor] * weight 
            for factor, weight in self.viral_factors.items()
            if factor in factors
        )
        
        return min(1.0, max(0.0, viral_potential))
    
    def _calculate_success_probability(
        self, 
        strategy: IntegrationStrategy,
        content_context: Dict[str, Any]
    ) -> float:
        """Calculate success probability for strategy"""
        factors = []
        
        # Effort vs reward
        effort_scores = {'low': 0.9, 'medium': 0.7, 'high': 0.5}
        factors.append(effort_scores.get(strategy.effort_required, 0.7))
        
        # Risk level (inverse)
        risk_scores = {'low': 0.9, 'medium': 0.6, 'high': 0.3}
        factors.append(risk_scores.get(strategy.risk_level, 0.6))
        
        # Audience alignment
        factors.append(strategy.target_audience_alignment)
        
        # Timing sensitivity (less sensitive = more success probability)
        timing_score = max(0.3, 1.0 - (strategy.timing_sensitivity / 72.0))
        factors.append(timing_score)
        
        # Content creator experience (simplified)
        creator_experience = content_context.get('experience_level', 0.7)
        factors.append(creator_experience)
        
        return sum(factors) / len(factors)
    
    def _optimize_strategy_for_platform(
        self, 
        base_strategy: IntegrationStrategy,
        platform: str,
        trend_data: Dict[str, Any]
    ) -> IntegrationStrategy:
        """Optimize strategy for specific platform"""
        # Create platform-optimized copy
        optimized = IntegrationStrategy(
            strategy_id=f"{base_strategy.strategy_id}_{platform}",
            integration_type=base_strategy.integration_type,
            trend_keyword=base_strategy.trend_keyword,
            title=f"{base_strategy.title} ({platform.title()} Optimized)",
            description=base_strategy.description,
            implementation_steps=base_strategy.implementation_steps.copy(),
            platform_optimization={platform: base_strategy.platform_optimization.get(platform, '')},
            viral_potential=base_strategy.viral_potential,
            effort_required=base_strategy.effort_required,
            time_investment=base_strategy.time_investment,
            success_probability=base_strategy.success_probability,
            risk_level=base_strategy.risk_level,
            target_audience_alignment=base_strategy.target_audience_alignment,
            timing_sensitivity=base_strategy.timing_sensitivity
        )
        
        # Add platform-specific implementation steps
        platform_rules = self.platform_rules.get(platform, {})
        
        if platform == 'tiktok':
            optimized.implementation_steps.insert(0, f"Hook viewers within {platform_rules.get('hook_position', 3)} seconds")
            optimized.implementation_steps.append("Use trending effects or filters")
            
        elif platform == 'instagram':
            optimized.implementation_steps.append("Create story highlights for trend")
            optimized.implementation_steps.append("Consider carousel post format")
            
        elif platform == 'youtube':
            optimized.implementation_steps.insert(0, "Optimize thumbnail with trend reference")
            optimized.implementation_steps.append("Add trend keywords to video tags")
            
        elif platform == 'twitter':
            optimized.implementation_steps.append("Create thread for detailed explanation")
            optimized.implementation_steps.append("Engage with trend-related tweets")
        
        return optimized
    
    def _estimate_engagement_boost(
        self, 
        strategy: IntegrationStrategy,
        trend_data: Dict[str, Any]
    ) -> float:
        """Estimate potential engagement boost percentage"""
        base_boost = strategy.viral_potential * trend_data.get('score', 0.5) * 100
        
        # Adjust based on strategy type
        type_multipliers = {
            IntegrationType.CHALLENGE_PARTICIPATION: 2.5,
            IntegrationType.AUDIO_SYNC: 2.0,
            IntegrationType.REACTION_RESPONSE: 1.8,
            IntegrationType.VISUAL_OVERLAY: 1.5,
            IntegrationType.HASHTAG_INTEGRATION: 1.3
        }
        
        multiplier = type_multipliers.get(strategy.integration_type, 1.0)
        
        return min(500, base_boost * multiplier)  # Cap at 500% boost
    
    def _create_implementation_timeline(self, strategy: IntegrationStrategy) -> Dict[str, int]:
        """Create implementation timeline with time estimates"""
        timeline = {}
        
        step_time = strategy.time_investment // max(1, len(strategy.implementation_steps))
        
        for i, step in enumerate(strategy.implementation_steps):
            timeline[step] = (i + 1) * step_time
        
        return timeline
    
    def _assess_integration_risks(
        self, 
        strategy: IntegrationStrategy,
        trend_data: Dict[str, Any]
    ) -> Dict[str, float]:
        """Assess various risks of integration"""
        risks = {}
        
        # Timing risk
        timing_hours = strategy.timing_sensitivity
        risks['timing_risk'] = min(1.0, timing_hours / 24.0)
        
        # Brand safety risk
        trend_sentiment = trend_data.get('sentiment', 0.0)
        risks['brand_safety_risk'] = max(0.0, -trend_sentiment)
        
        # Competition risk
        trend_score = trend_data.get('score', 0.5)
        risks['competition_risk'] = trend_score  # Higher trending = more competition
        
        # Execution risk
        effort_risk = {'low': 0.2, 'medium': 0.5, 'high': 0.8}
        risks['execution_risk'] = effort_risk.get(strategy.effort_required, 0.5)
        
        return risks
    
    def _define_success_metrics(
        self, 
        strategy: IntegrationStrategy,
        engagement_boost: float
    ) -> Dict[str, float]:
        """Define success metrics for the strategy"""
        return {
            'target_engagement_increase': engagement_boost,
            'minimum_engagement_increase': engagement_boost * 0.5,
            'target_reach_increase': engagement_boost * 0.8,
            'success_threshold': 0.7,  # 70% of target metrics
            'viral_threshold': engagement_boost * 1.5  # Viral if exceeds this
        }
    
    def _analyze_trend_opportunity(
        self, 
        trend_data: Dict[str, Any],
        content_context: Dict[str, Any],
        competition_data: Optional[Dict[str, Any]]
    ) -> TrendOpportunity:
        """Analyze individual trend for opportunity potential"""
        trend_keyword = trend_data.get('keyword', '')
        
        # Determine opportunity type
        if trend_data.get('source') == 'news':
            opportunity_type = 'breaking_news'
        elif trend_data.get('category') == 'social':
            opportunity_type = 'viral_moment'
        elif trend_keyword.startswith('#'):
            opportunity_type = 'hashtag_trend'
        else:
            opportunity_type = 'general_trend'
        
        # Calculate engagement potential
        engagement_potential = (
            trend_data.get('score', 0.5) * 0.4 +
            trend_data.get('velocity', 0.5) * 0.3 +
            abs(trend_data.get('sentiment', 0.0)) * 0.2 +
            (1.0 if trend_data.get('urgency_level') in ['critical', 'high'] else 0.5) * 0.1
        )
        
        # Estimate competition level
        competition_level = trend_data.get('score', 0.5)  # Simplified
        
        # Generate differentiation angle
        content_categories = content_context.get('categories', [])
        differentiation_angle = self._generate_differentiation_angle(trend_data, content_categories)
        
        # Recommend action
        recommended_action = self._recommend_action(trend_data, engagement_potential)
        
        # Calculate time window
        urgency_map = {'critical': 30, 'high': 120, 'medium': 480, 'low': 1440}
        time_window = urgency_map.get(trend_data.get('urgency_level', 'medium'), 480)
        
        return TrendOpportunity(
            opportunity_id=f"opp_{trend_keyword}_{hash(str(trend_data)) % 1000}",
            trend_data=trend_data,
            opportunity_type=opportunity_type,
            urgency_level=trend_data.get('urgency_level', 'medium'),
            engagement_potential=engagement_potential,
            competition_level=competition_level,
            differentiation_angle=differentiation_angle,
            recommended_action=recommended_action,
            time_window=time_window
        )
    
    def _generate_differentiation_angle(
        self, 
        trend_data: Dict[str, Any],
        content_categories: List[str]
    ) -> str:
        """Generate unique differentiation angle for trend"""
        trend_category = trend_data.get('category', '')
        
        # Category-based differentiation
        for category in content_categories:
            if category == 'education' and trend_category != 'education':
                return f"Educational explanation of {trend_data.get('keyword', 'trend')}"
            elif category == 'entertainment' and trend_category != 'entertainment':
                return f"Humorous take on {trend_data.get('keyword', 'trend')}"
            elif category == 'business' and trend_category != 'business':
                return f"Business implications of {trend_data.get('keyword', 'trend')}"
            elif category == 'technology' and trend_category != 'technology':
                return f"Technical breakdown of {trend_data.get('keyword', 'trend')}"
        
        return f"Personal perspective on {trend_data.get('keyword', 'trend')}"
    
    def _recommend_action(self, trend_data: Dict[str, Any], engagement_potential: float) -> str:
        """Recommend specific action for trend"""
        urgency = trend_data.get('urgency_level', 'medium')
        
        if urgency == 'critical' and engagement_potential > 0.7:
            return "CREATE CONTENT IMMEDIATELY - High viral potential"
        elif urgency == 'high' and engagement_potential > 0.6:
            return "PRIORITIZE - Create within 2 hours"
        elif engagement_potential > 0.5:
            return "CONSIDER - Plan content adaptation"
        else:
            return "MONITOR - Watch for momentum increase"
    
    def _create_empty_plan(self, content_id: str, trend_keyword: str) -> ContentIntegrationPlan:
        """Create empty plan when strategy generation fails"""
        empty_strategy = IntegrationStrategy(
            strategy_id="empty",
            integration_type=IntegrationType.DIRECT_REFERENCE,
            trend_keyword=trend_keyword,
            title="No suitable integration found",
            description="Unable to generate integration strategy",
            implementation_steps=[],
            platform_optimization={},
            viral_potential=0.0,
            effort_required="low",
            time_investment=0,
            success_probability=0.0,
            risk_level="low",
            target_audience_alignment=0.0,
            timing_sensitivity=24
        )
        
        return ContentIntegrationPlan(
            content_id=content_id,
            trend_keyword=trend_keyword,
            primary_strategy=empty_strategy,
            alternative_strategies=[],
            platform_specific_plans={},
            estimated_engagement_boost=0.0,
            implementation_timeline={},
            risk_assessment={},
            success_metrics={}
        )


# Example usage and testing
def main():
    """Test the Trend Integration Engine"""
    engine = TrendIntegrationEngine()
    
    print("🎯 Testing Trend Integration Engine...")
    
    # Sample trend data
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
    
    # Sample content context
    content_context = {
        'id': 'test_content_001',
        'categories': ['technology', 'education'],
        'experience_level': 0.8,
        'target_audience': 'tech_enthusiasts',
        'brand_voice': 'educational'
    }
    
    # Test strategy generation
    strategies = engine.generate_integration_strategies(
        sample_trend, content_context, ['tiktok', 'instagram', 'youtube']
    )
    
    print(f"\n📋 Generated {len(strategies)} integration strategies:")
    for i, strategy in enumerate(strategies[:3], 1):
        print(f"\n{i}. {strategy.title}")
        print(f"   Type: {strategy.integration_type.value}")
        print(f"   Viral Potential: {strategy.viral_potential:.2f}")
        print(f"   Success Probability: {strategy.success_probability:.2f}")
        print(f"   Effort: {strategy.effort_required}")
        print(f"   Time: {strategy.time_investment} minutes")
        print(f"   Risk: {strategy.risk_level}")
        print(f"   Description: {strategy.description}")
    
    # Test integration plan
    plan = engine.create_integration_plan(
        'test_content_001', sample_trend, content_context, ['tiktok', 'instagram']
    )
    
    print(f"\n📈 Integration Plan for '{sample_trend['keyword']}':")
    print(f"Primary Strategy: {plan.primary_strategy.title}")
    print(f"Estimated Engagement Boost: {plan.estimated_engagement_boost:.1f}%")
    print(f"Platform Plans: {list(plan.platform_specific_plans.keys())}")
    print(f"Success Metrics: {plan.success_metrics}")
    
    # Test opportunity identification
    trend_list = [sample_trend, {
        'keyword': 'Breaking Tech News',
        'source': 'news',
        'score': 0.9,
        'velocity': 0.95,
        'sentiment': 0.1,
        'timestamp': datetime.now(),
        'category': 'news',
        'urgency_level': 'critical'
    }]
    
    opportunities = engine.identify_trend_opportunities(trend_list, content_context)
    
    print(f"\n🎯 Identified {len(opportunities)} trend opportunities:")
    for i, opp in enumerate(opportunities[:2], 1):
        print(f"\n{i}. {opp.trend_data['keyword']}")
        print(f"   Type: {opp.opportunity_type}")
        print(f"   Engagement Potential: {opp.engagement_potential:.2f}")
        print(f"   Urgency: {opp.urgency_level}")
        print(f"   Time Window: {opp.time_window} minutes")
        print(f"   Recommended Action: {opp.recommended_action}")
        print(f"   Differentiation: {opp.differentiation_angle}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()