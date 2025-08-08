"""
Posting Time Orchestrator
=========================

Main orchestrator for the complete Posting Time Optimization System.
Coordinates all components and provides unified API for timing optimization.

Components integrated:
- PostingTimeOptimizationEngine (core optimization)
- TimezoneOptimizationSystem (global reach)
- PlatformTimingAnalyzer (platform-specific)
- EventTimingSystem (event-based timing)

API endpoints for Phase 6 infrastructure integration.
"""

import torch
import asyncio
import logging
from typing import Dict, List, Optional, Any, Union, Tuple
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
import json
from enum import Enum

from .posting_time_optimization_engine import (
    PostingTimeOptimizationEngine, AudienceActivityData, PostingTimeRecommendation
)
from .timezone_optimization_system import (
    TimezoneOptimizationSystem, TimezoneStrategy, PostingSequence
)
from .platform_timing_analyzer import (
    PlatformTimingAnalyzer, PlatformTimingRecommendation, ContentFormat
)
from .event_timing_system import (
    EventTimingSystem, EventTimingRecommendation
)
from .optimal_timing_detector import Platform

logger = logging.getLogger(__name__)


class OptimizationScope(Enum):
    """Scope of optimization request."""
    SINGLE_POST = "single_post"
    CAMPAIGN = "campaign"
    CONTENT_SERIES = "content_series"
    BRAND_STRATEGY = "brand_strategy"


class OptimizationPriority(Enum):
    """Priority level for optimization."""
    ENGAGEMENT = "engagement"          # Maximize engagement rate
    REACH = "reach"                    # Maximize audience reach
    CONVERSION = "conversion"          # Maximize conversion actions
    BRAND_AWARENESS = "brand_awareness" # Maximize brand exposure
    VIRAL_POTENTIAL = "viral_potential" # Maximize viral spread chance


@dataclass
class OptimizationRequest:
    """Complete optimization request structure."""
    content_data: Dict[str, Any]
    target_platforms: List[Platform]
    optimization_scope: OptimizationScope
    optimization_priority: OptimizationPriority
    
    # Optional parameters
    target_timezones: Optional[List[str]] = None
    content_format: Optional[ContentFormat] = None
    urgency_level: float = 0.5  # 0=evergreen, 1=immediate
    budget_constraints: Optional[Dict[str, Any]] = None
    brand_guidelines: Optional[Dict[str, Any]] = None
    competitor_tracking: bool = False
    
    # Advanced options
    enable_event_timing: bool = True
    enable_timezone_optimization: bool = True
    enable_platform_analysis: bool = True
    enable_real_time_adjustments: bool = False
    
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    created_at: Optional[datetime] = None


@dataclass
class ComprehensiveTimingRecommendation:
    """Complete timing recommendation with all analysis."""
    request_id: str
    
    # Core recommendation
    optimal_posting_time: datetime
    confidence_score: float
    expected_performance_boost: float
    success_probability: float
    
    # Platform breakdown
    platform_recommendations: Dict[Platform, PlatformTimingRecommendation]
    
    # Geographic optimization
    timezone_strategy: Optional[PostingSequence] = None
    global_reach_analysis: Optional[Dict[str, Any]] = None
    
    # Event-based opportunities
    event_opportunities: Optional[List[EventTimingRecommendation]] = None
    
    # Execution strategy
    posting_sequence: List[Tuple[Platform, datetime, str, float]]  # platform, time, reason, confidence
    cross_platform_coordination: Dict[str, Any]
    alternative_strategies: List[Dict[str, Any]]
    
    # Risk assessment
    risk_factors: List[str]
    mitigation_strategies: List[str]
    monitoring_requirements: List[str]
    
    # Performance predictions
    expected_metrics: Dict[str, Any]
    benchmark_comparisons: Dict[str, Any]
    
    # Metadata
    analysis_timestamp: datetime
    expires_at: datetime
    refresh_recommended_at: datetime


class PostingTimeOrchestrator:
    """Main orchestrator for posting time optimization."""
    
    def __init__(self):
        # Initialize all subsystems
        self.posting_engine = PostingTimeOptimizationEngine()
        self.timezone_system = TimezoneOptimizationSystem()
        self.platform_analyzer = PlatformTimingAnalyzer()
        self.event_system = EventTimingSystem()
        
        # Request tracking
        self.active_requests: Dict[str, OptimizationRequest] = {}
        self.recommendation_cache: Dict[str, ComprehensiveTimingRecommendation] = {}
        
        # Performance tracking
        self.success_metrics: Dict[str, float] = {}
        self.learning_data: List[Dict[str, Any]] = []
        
        logger.info("PostingTimeOrchestrator initialized successfully")
    
    async def optimize_posting_time(self, request: OptimizationRequest) -> ComprehensiveTimingRecommendation:
        """Main optimization method - coordinates all subsystems."""
        
        # Generate request ID if not provided
        if not request.request_id:
            request.request_id = f"req_{int(datetime.now().timestamp())}"
        
        if not request.created_at:
            request.created_at = datetime.now(timezone.utc)
        
        # Store request
        self.active_requests[request.request_id] = request
        
        logger.info(f"Starting optimization for request {request.request_id}")
        
        try:
            # Run parallel analysis
            analysis_tasks = []
            
            # Core platform analysis
            if request.enable_platform_analysis:
                analysis_tasks.append(self._analyze_platform_timing(request))
            
            # Timezone optimization
            if request.enable_timezone_optimization and len(request.target_platforms) > 1:
                analysis_tasks.append(self._optimize_timezone_strategy(request))
            
            # Event-based timing
            if request.enable_event_timing:
                analysis_tasks.append(self._analyze_event_opportunities(request))
            
            # Execute parallel analysis
            results = await asyncio.gather(*analysis_tasks, return_exceptions=True)
            
            # Process results
            platform_results = {}
            timezone_strategy = None
            event_opportunities = []
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Analysis task {i} failed: {result}")
                    continue
                
                if isinstance(result, dict) and 'platform_recommendations' in result:
                    platform_results = result['platform_recommendations']
                elif isinstance(result, PostingSequence):
                    timezone_strategy = result
                elif isinstance(result, list) and all(isinstance(x, EventTimingRecommendation) for x in result):
                    event_opportunities = result
            
            # Synthesize comprehensive recommendation
            recommendation = await self._synthesize_recommendation(
                request, platform_results, timezone_strategy, event_opportunities
            )
            
            # Cache recommendation
            self.recommendation_cache[request.request_id] = recommendation
            
            logger.info(f"Optimization completed for request {request.request_id}")
            
            return recommendation
            
        except Exception as e:
            logger.error(f"Optimization failed for request {request.request_id}: {e}")
            raise
    
    async def _analyze_platform_timing(self, request: OptimizationRequest) -> Dict[str, Any]:
        """Analyze platform-specific timing."""
        
        platform_recommendations = {}
        
        for platform in request.target_platforms:
            try:
                # Get content format for platform
                content_format = request.content_format or self._infer_content_format(
                    request.content_data, platform
                )
                
                # Analyze platform timing
                recommendation = self.platform_analyzer.analyze_platform_timing(
                    platform=platform,
                    content_data=request.content_data,
                    content_format=content_format
                )
                
                platform_recommendations[platform] = recommendation
                
            except Exception as e:
                logger.error(f"Platform analysis failed for {platform}: {e}")
                # Continue with other platforms
        
        return {'platform_recommendations': platform_recommendations}
    
    async def _optimize_timezone_strategy(self, request: OptimizationRequest) -> PostingSequence:
        """Optimize timezone posting strategy."""
        
        # Create audience data from request
        audience_data = self._extract_audience_data(request)
        
        # Determine optimization strategy
        strategy = self._determine_timezone_strategy(request)
        
        # Optimize posting sequence
        posting_sequence = self.timezone_system.optimize_posting_sequence(
            audience_data=audience_data,
            strategy=strategy,
            content_type=request.content_data.get('content_type', 'general'),
            max_posts=len(request.target_platforms)
        )
        
        return posting_sequence
    
    async def _analyze_event_opportunities(self, request: OptimizationRequest) -> List[EventTimingRecommendation]:
        """Analyze event-based timing opportunities."""
        
        # Get event opportunities
        opportunities = self.event_system.analyze_event_opportunities(
            content_data=request.content_data,
            platforms=request.target_platforms,
            days_ahead=14  # Look ahead 2 weeks
        )
        
        # Filter by relevance and urgency
        relevant_opportunities = []
        
        for opportunity in opportunities:
            # Check if event aligns with optimization priority
            relevance_score = self._calculate_event_relevance(opportunity, request)
            
            if relevance_score >= 0.3:  # 30% relevance threshold
                relevant_opportunities.append(opportunity)
        
        return relevant_opportunities[:5]  # Top 5 opportunities
    
    def _extract_audience_data(self, request: OptimizationRequest) -> Dict[str, int]:
        """Extract audience data from request."""
        
        # Default audience distribution (would be real data in production)
        audience_data = {
            'US/Eastern': 150000,
            'US/Pacific': 80000,
            'Europe/London': 120000,
            'Europe/Paris': 100000,
            'Asia/Tokyo': 60000,
            'Australia/Sydney': 25000
        }
        
        # Apply request-specific targeting
        if request.target_timezones:
            # Filter to only requested timezones
            filtered_data = {
                tz: audience_data.get(tz, 0) 
                for tz in request.target_timezones
            }
            if any(filtered_data.values()):
                audience_data = filtered_data
        
        return audience_data
    
    def _determine_timezone_strategy(self, request: OptimizationRequest) -> TimezoneStrategy:
        """Determine optimal timezone strategy based on request."""
        
        if request.optimization_priority == OptimizationPriority.REACH:
            return TimezoneStrategy.MAXIMUM_REACH
        elif request.optimization_priority == OptimizationPriority.ENGAGEMENT:
            return TimezoneStrategy.PRIME_TIME_FOCUS
        elif request.optimization_scope == OptimizationScope.CAMPAIGN:
            return TimezoneStrategy.FOLLOW_THE_SUN
        else:
            return TimezoneStrategy.MAXIMUM_REACH
    
    def _infer_content_format(self, content_data: Dict[str, Any], platform: Platform) -> ContentFormat:
        """Infer content format based on content data and platform."""
        
        content_type = content_data.get('content_type', 'general')
        
        # Platform-specific format inference
        if platform == Platform.TIKTOK:
            return ContentFormat.SHORT_FORM_VIDEO
        elif platform == Platform.YOUTUBE:
            if content_data.get('duration', 0) > 60:  # > 1 minute
                return ContentFormat.LONG_FORM_VIDEO
            else:
                return ContentFormat.SHORT_FORM_VIDEO
        elif platform == Platform.INSTAGRAM:
            if content_type in ['reel', 'video']:
                return ContentFormat.SHORT_FORM_VIDEO
            elif content_data.get('is_carousel', False):
                return ContentFormat.CAROUSEL_POST
            else:
                return ContentFormat.STATIC_IMAGE
        elif platform == Platform.TWITTER:
            return ContentFormat.TEXT_POST
        else:
            return ContentFormat.STATIC_IMAGE
    
    def _calculate_event_relevance(self, opportunity: EventTimingRecommendation, 
                                 request: OptimizationRequest) -> float:
        """Calculate relevance score for event opportunity."""
        
        relevance = 0.0
        
        # Check content theme alignment
        content_themes = request.content_data.get('themes', [])
        event_themes = opportunity.event.content_themes
        
        if content_themes and event_themes:
            theme_overlap = len(set(content_themes) & set(event_themes))
            relevance += min(0.4, theme_overlap * 0.1)
        
        # Check platform alignment
        platform_overlap = len(set(request.target_platforms) & set(opportunity.event.relevant_platforms))
        relevance += min(0.3, platform_overlap * 0.1)
        
        # Check timing urgency
        time_until_event = (opportunity.event.start_time - datetime.now(timezone.utc)).total_seconds()
        if time_until_event < 86400:  # Less than 24 hours
            relevance += 0.3
        elif time_until_event < 604800:  # Less than 1 week
            relevance += 0.2
        
        return min(1.0, relevance)
    
    async def _synthesize_recommendation(self, 
                                       request: OptimizationRequest,
                                       platform_results: Dict[Platform, PlatformTimingRecommendation],
                                       timezone_strategy: Optional[PostingSequence],
                                       event_opportunities: List[EventTimingRecommendation]) -> ComprehensiveTimingRecommendation:
        """Synthesize all analysis into comprehensive recommendation."""
        
        # Determine optimal posting time
        optimal_time, confidence = self._calculate_optimal_time(platform_results, timezone_strategy, event_opportunities)
        
        # Calculate performance boost
        performance_boost = self._calculate_performance_boost(platform_results, event_opportunities)
        
        # Generate posting sequence
        posting_sequence = self._generate_posting_sequence(request, platform_results, timezone_strategy)
        
        # Assess risks
        risk_factors, mitigation_strategies = self._assess_risks(request, platform_results, event_opportunities)
        
        # Generate monitoring requirements
        monitoring_requirements = self._generate_monitoring_requirements(request, platform_results)
        
        # Calculate success probability
        success_probability = self._calculate_success_probability(
            confidence, performance_boost, risk_factors, request
        )
        
        # Generate alternative strategies
        alternative_strategies = self._generate_alternatives(request, platform_results)
        
        # Create comprehensive recommendation
        recommendation = ComprehensiveTimingRecommendation(
            request_id=request.request_id,
            optimal_posting_time=optimal_time,
            confidence_score=confidence,
            expected_performance_boost=performance_boost,
            success_probability=success_probability,
            platform_recommendations=platform_results,
            timezone_strategy=timezone_strategy,
            event_opportunities=event_opportunities,
            posting_sequence=posting_sequence,
            cross_platform_coordination=self._generate_cross_platform_coordination(platform_results),
            alternative_strategies=alternative_strategies,
            risk_factors=risk_factors,
            mitigation_strategies=mitigation_strategies,
            monitoring_requirements=monitoring_requirements,
            expected_metrics=self._predict_metrics(platform_results, performance_boost),
            benchmark_comparisons=self._generate_benchmarks(request),
            analysis_timestamp=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=6),  # Expires in 6 hours
            refresh_recommended_at=datetime.now(timezone.utc) + timedelta(hours=2)  # Refresh in 2 hours
        )
        
        return recommendation
    
    def _calculate_optimal_time(self, 
                              platform_results: Dict[Platform, PlatformTimingRecommendation],
                              timezone_strategy: Optional[PostingSequence],
                              event_opportunities: List[EventTimingRecommendation]) -> Tuple[datetime, float]:
        """Calculate optimal posting time from all analyses."""
        
        candidate_times = []
        
        # Platform-specific times
        for platform, result in platform_results.items():
            candidate_times.append((result.optimal_posting_time, result.confidence_score, 'platform'))
        
        # Timezone strategy times
        if timezone_strategy:
            for time, _, score, reason in timezone_strategy.posting_times:
                candidate_times.append((time, score, 'timezone'))
        
        # Event-based times
        for opportunity in event_opportunities:
            candidate_times.append((
                opportunity.recommended_posting_time, 
                opportunity.success_probability, 
                'event'
            ))
        
        if not candidate_times:
            # Fallback to current time + 2 hours
            return datetime.now(timezone.utc) + timedelta(hours=2), 0.5
        
        # Weight and score candidates
        scored_times = []
        for time, confidence, source in candidate_times:
            # Weight by source importance
            source_weights = {'platform': 1.0, 'timezone': 0.8, 'event': 1.2}
            weight = source_weights.get(source, 1.0)
            
            score = confidence * weight
            scored_times.append((time, score))
        
        # Find best time
        best_time, best_score = max(scored_times, key=lambda x: x[1])
        
        # Calculate average confidence
        avg_confidence = sum(score for _, score in scored_times) / len(scored_times)
        
        return best_time, min(1.0, avg_confidence)
    
    def _calculate_performance_boost(self, 
                                   platform_results: Dict[Platform, PlatformTimingRecommendation],
                                   event_opportunities: List[EventTimingRecommendation]) -> float:
        """Calculate expected performance boost."""
        
        boosts = []
        
        # Platform boosts
        for result in platform_results.values():
            if hasattr(result, 'expected_engagement_rate'):
                # Convert engagement rate to boost percentage
                baseline_engagement = 0.05  # 5% baseline
                boost = (result.expected_engagement_rate - baseline_engagement) / baseline_engagement
                boosts.append(boost)
        
        # Event boosts
        for opportunity in event_opportunities:
            boosts.append(opportunity.expected_engagement_boost - 1.0)  # Convert multiplier to boost
        
        if not boosts:
            return 0.2  # Default 20% boost
        
        # Calculate weighted average
        return max(0.0, sum(boosts) / len(boosts))
    
    def _generate_posting_sequence(self, 
                                 request: OptimizationRequest,
                                 platform_results: Dict[Platform, PlatformTimingRecommendation],
                                 timezone_strategy: Optional[PostingSequence]) -> List[Tuple[Platform, datetime, str, float]]:
        """Generate optimal posting sequence across platforms."""
        
        sequence = []
        
        # Sort platforms by success probability
        sorted_platforms = sorted(
            platform_results.items(),
            key=lambda x: x[1].success_probability,
            reverse=True
        )
        
        # Create staggered posting sequence
        base_time = None
        for i, (platform, result) in enumerate(sorted_platforms):
            if base_time is None:
                base_time = result.optimal_posting_time
                post_time = base_time
            else:
                # Stagger subsequent posts by 1-4 hours
                stagger_hours = min(4, i * 1)
                post_time = base_time + timedelta(hours=stagger_hours)
            
            reason = f"Optimized for {platform.value} algorithm and audience"
            confidence = result.confidence_score
            
            sequence.append((platform, post_time, reason, confidence))
        
        return sequence
    
    def _assess_risks(self, 
                     request: OptimizationRequest,
                     platform_results: Dict[Platform, PlatformTimingRecommendation],
                     event_opportunities: List[EventTimingRecommendation]) -> Tuple[List[str], List[str]]:
        """Assess risks and generate mitigation strategies."""
        
        risk_factors = []
        mitigation_strategies = []
        
        # Competition risks
        high_competition_platforms = [
            platform.value for platform, result in platform_results.items()
            if hasattr(result, 'competition_level') and result.competition_level == 'high'
        ]
        
        if high_competition_platforms:
            risk_factors.append(f"High competition on {', '.join(high_competition_platforms)}")
            mitigation_strategies.append("Consider alternative timing windows or unique content angles")
        
        # Event timing risks
        if event_opportunities:
            risk_factors.append("Event-dependent timing may have high competition")
            mitigation_strategies.append("Monitor event trends and be ready to pivot content strategy")
        
        # Timezone coverage risks
        if len(request.target_platforms) > 3:
            risk_factors.append("Multi-platform coordination increases complexity")
            mitigation_strategies.append("Use automated scheduling tools and monitor each platform separately")
        
        # Default risks
        if request.urgency_level > 0.8:
            risk_factors.append("High urgency may compromise optimization quality")
            mitigation_strategies.append("Prioritize top-performing platform for immediate posting")
        
        return risk_factors, mitigation_strategies
    
    def _generate_monitoring_requirements(self, 
                                        request: OptimizationRequest,
                                        platform_results: Dict[Platform, PlatformTimingRecommendation]) -> List[str]:
        """Generate monitoring requirements."""
        
        requirements = [
            "Monitor engagement rates in first 2 hours",
            "Track algorithm boost performance",
            "Watch for trending topic opportunities",
            "Monitor competitor activity levels"
        ]
        
        # Platform-specific monitoring
        for platform in request.target_platforms:
            if platform == Platform.TIKTOK:
                requirements.append("Monitor TikTok For You Page performance")
            elif platform == Platform.INSTAGRAM:
                requirements.append("Track Instagram Explore page reach")
            elif platform == Platform.YOUTUBE:
                requirements.append("Monitor YouTube recommendation algorithm pickup")
            elif platform == Platform.TWITTER:
                requirements.append("Track Twitter trending and hashtag performance")
        
        return requirements
    
    def _calculate_success_probability(self, 
                                     confidence: float,
                                     performance_boost: float,
                                     risk_factors: List[str],
                                     request: OptimizationRequest) -> float:
        """Calculate overall success probability."""
        
        # Base success from confidence and boost
        base_success = (confidence + min(1.0, performance_boost)) / 2.0
        
        # Risk factor penalty
        risk_penalty = len(risk_factors) * 0.05
        
        # Priority boost
        priority_boosts = {
            OptimizationPriority.VIRAL_POTENTIAL: 0.1,
            OptimizationPriority.ENGAGEMENT: 0.05,
            OptimizationPriority.REACH: 0.05
        }
        
        priority_boost = priority_boosts.get(request.optimization_priority, 0.0)
        
        # Calculate final probability
        success_probability = base_success + priority_boost - risk_penalty
        
        return max(0.1, min(1.0, success_probability))
    
    def _generate_alternatives(self, 
                             request: OptimizationRequest,
                             platform_results: Dict[Platform, PlatformTimingRecommendation]) -> List[Dict[str, Any]]:
        """Generate alternative strategies."""
        
        alternatives = []
        
        # Conservative alternative (safer timing)
        alternatives.append({
            'name': 'Conservative Strategy',
            'description': 'Lower risk timing with consistent performance',
            'adjustments': ['Use off-peak hours', 'Reduce platform count', 'Focus on proven content types'],
            'expected_boost': '10-20%',
            'risk_level': 'Low'
        })
        
        # Aggressive alternative (higher risk/reward)
        alternatives.append({
            'name': 'Aggressive Strategy', 
            'description': 'High-risk, high-reward timing targeting viral potential',
            'adjustments': ['Target peak competition hours', 'Leverage trending events', 'Multi-platform simultaneous posting'],
            'expected_boost': '40-80%',
            'risk_level': 'High'
        })
        
        # Event-focused alternative
        if request.enable_event_timing:
            alternatives.append({
                'name': 'Event-Driven Strategy',
                'description': 'Focus entirely on upcoming events and trends',
                'adjustments': ['Align all content with events', 'Real-time trend monitoring', 'Rapid content adaptation'],
                'expected_boost': '30-60%',
                'risk_level': 'Medium-High'
            })
        
        return alternatives
    
    def _generate_cross_platform_coordination(self, 
                                            platform_results: Dict[Platform, PlatformTimingRecommendation]) -> Dict[str, Any]:
        """Generate cross-platform coordination strategy."""
        
        coordination = {
            'strategy': 'staggered_posting',
            'total_duration_hours': len(platform_results) * 2,
            'synchronization_points': [],
            'content_adaptation_requirements': [],
            'cross_promotion_opportunities': []
        }
        
        # Add platform-specific coordination points
        for platform, result in platform_results.items():
            if hasattr(result, 'cross_platform_coordination'):
                coordination['cross_promotion_opportunities'].extend([
                    f"Cross-promote {platform.value} content on other platforms",
                    f"Use {platform.value} hashtags across platforms where relevant"
                ])
        
        return coordination
    
    def _predict_metrics(self, 
                        platform_results: Dict[Platform, PlatformTimingRecommendation],
                        performance_boost: float) -> Dict[str, Any]:
        """Predict expected metrics."""
        
        # Base metrics (would be real historical data in production)
        base_metrics = {
            'engagement_rate': 0.05,
            'reach': 10000,
            'impressions': 50000,
            'clicks': 500,
            'shares': 100
        }
        
        # Apply performance boost
        predicted_metrics = {}
        for metric, value in base_metrics.items():
            boosted_value = value * (1 + performance_boost)
            predicted_metrics[metric] = round(boosted_value, 2)
        
        # Add platform-specific predictions
        platform_breakdown = {}
        total_platforms = len(platform_results)
        
        for platform, result in platform_results.items():
            platform_share = 1.0 / total_platforms  # Equal distribution for now
            
            platform_breakdown[platform.value] = {
                'expected_engagement_rate': getattr(result, 'expected_engagement_rate', 0.05),
                'expected_reach': int(predicted_metrics['reach'] * platform_share),
                'confidence': result.confidence_score
            }
        
        predicted_metrics['platform_breakdown'] = platform_breakdown
        
        return predicted_metrics
    
    def _generate_benchmarks(self, request: OptimizationRequest) -> Dict[str, Any]:
        """Generate benchmark comparisons."""
        
        # Industry benchmarks (would be real data in production)
        benchmarks = {
            'industry_average_engagement': 0.045,
            'platform_averages': {
                'tiktok': 0.058,
                'instagram': 0.043,
                'youtube': 0.038,
                'twitter': 0.028
            },
            'content_type_averages': {
                'entertainment': 0.065,
                'educational': 0.042,
                'lifestyle': 0.048,
                'business': 0.035
            },
            'optimal_timing_boost': 0.25  # 25% average boost from optimal timing
        }
        
        return benchmarks
    
    # API Methods for Phase 6 Integration
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get system status for monitoring."""
        
        return {
            'status': 'operational',
            'active_requests': len(self.active_requests),
            'cached_recommendations': len(self.recommendation_cache),
            'success_rate': self.success_metrics.get('overall_success_rate', 0.8),
            'last_optimization': datetime.now(timezone.utc).isoformat(),
            'subsystem_status': {
                'posting_engine': 'operational',
                'timezone_system': 'operational', 
                'platform_analyzer': 'operational',
                'event_system': 'operational'
            }
        }
    
    def get_recommendation(self, request_id: str) -> Optional[ComprehensiveTimingRecommendation]:
        """Get cached recommendation by request ID."""
        
        return self.recommendation_cache.get(request_id)
    
    def clear_expired_cache(self) -> int:
        """Clear expired recommendations from cache."""
        
        current_time = datetime.now(timezone.utc)
        expired_keys = []
        
        for key, recommendation in self.recommendation_cache.items():
            if current_time > recommendation.expires_at:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.recommendation_cache[key]
        
        return len(expired_keys)
    
    def track_performance(self, request_id: str, actual_metrics: Dict[str, Any]) -> None:
        """Track actual performance against predictions."""
        
        if request_id in self.recommendation_cache:
            recommendation = self.recommendation_cache[request_id]
            
            # Calculate performance accuracy
            predicted_engagement = recommendation.expected_metrics.get('engagement_rate', 0.05)
            actual_engagement = actual_metrics.get('engagement_rate', 0.05)
            
            accuracy = 1.0 - abs(predicted_engagement - actual_engagement) / predicted_engagement
            
            # Store learning data
            learning_record = {
                'request_id': request_id,
                'predicted_metrics': recommendation.expected_metrics,
                'actual_metrics': actual_metrics,
                'accuracy': accuracy,
                'timestamp': datetime.now(timezone.utc)
            }
            
            self.learning_data.append(learning_record)
            
            # Update success metrics
            self._update_success_metrics(accuracy)
    
    def _update_success_metrics(self, accuracy: float) -> None:
        """Update overall success metrics."""
        
        if 'overall_success_rate' not in self.success_metrics:
            self.success_metrics['overall_success_rate'] = accuracy
        else:
            # Exponential moving average
            alpha = 0.1
            current_rate = self.success_metrics['overall_success_rate']
            self.success_metrics['overall_success_rate'] = (1 - alpha) * current_rate + alpha * accuracy
    
    def get_insights(self, days_back: int = 30) -> Dict[str, Any]:
        """Get optimization insights and analytics."""
        
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
        recent_data = [
            record for record in self.learning_data 
            if record['timestamp'] > cutoff_date
        ]
        
        if not recent_data:
            return {'status': 'insufficient_data'}
        
        # Calculate insights
        accuracies = [record['accuracy'] for record in recent_data]
        
        insights = {
            'period_days': days_back,
            'total_optimizations': len(recent_data),
            'average_accuracy': sum(accuracies) / len(accuracies),
            'success_rate': len([a for a in accuracies if a > 0.7]) / len(accuracies),
            'top_performing_platforms': self._get_top_platforms(recent_data),
            'optimization_trends': self._analyze_trends(recent_data),
            'recommendations': self._generate_improvement_recommendations(recent_data)
        }
        
        return insights
    
    def _get_top_platforms(self, data: List[Dict[str, Any]]) -> List[str]:
        """Get top-performing platforms from recent data."""
        
        platform_performance = {}
        
        for record in data:
            predicted = record.get('predicted_metrics', {}).get('platform_breakdown', {})
            actual = record.get('actual_metrics', {}).get('platform_breakdown', {})
            
            for platform in predicted.keys():
                if platform not in platform_performance:
                    platform_performance[platform] = []
                
                pred_eng = predicted[platform].get('expected_engagement_rate', 0.05)
                actual_eng = actual.get(platform, {}).get('engagement_rate', 0.05)
                
                platform_performance[platform].append(actual_eng / pred_eng)
        
        # Calculate average performance ratio for each platform
        platform_scores = {
            platform: sum(ratios) / len(ratios)
            for platform, ratios in platform_performance.items()
            if ratios
        }
        
        # Return top 3 platforms
        return sorted(platform_scores.keys(), key=lambda p: platform_scores[p], reverse=True)[:3]
    
    def _analyze_trends(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze optimization trends."""
        
        # Sort by timestamp
        sorted_data = sorted(data, key=lambda x: x['timestamp'])
        
        if len(sorted_data) < 2:
            return {'status': 'insufficient_data'}
        
        # Calculate trend
        recent_accuracy = sum(record['accuracy'] for record in sorted_data[-10:]) / min(10, len(sorted_data))
        early_accuracy = sum(record['accuracy'] for record in sorted_data[:10]) / min(10, len(sorted_data))
        
        trend = recent_accuracy - early_accuracy
        
        return {
            'accuracy_trend': 'improving' if trend > 0.05 else 'declining' if trend < -0.05 else 'stable',
            'trend_magnitude': abs(trend),
            'recent_performance': recent_accuracy,
            'baseline_performance': early_accuracy
        }
    
    def _generate_improvement_recommendations(self, data: List[Dict[str, Any]]) -> List[str]:
        """Generate recommendations for system improvement."""
        
        recommendations = []
        
        # Analyze common failure patterns
        low_accuracy_records = [record for record in data if record['accuracy'] < 0.6]
        
        if len(low_accuracy_records) > len(data) * 0.3:
            recommendations.append("Consider updating platform timing models with recent data")
        
        if len(data) > 50:
            recommendations.append("Sufficient data available for model retraining")
        
        recommendations.append("Continue monitoring performance metrics")
        recommendations.append("Consider A/B testing alternative timing strategies")
        
        return recommendations


# Global instance for API access
global_orchestrator = PostingTimeOrchestrator()


# API Functions for Phase 6 Integration
async def optimize_posting_time_api(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """API endpoint for posting time optimization."""
    
    try:
        # Parse request
        request = OptimizationRequest(
            content_data=request_data.get('content_data', {}),
            target_platforms=[Platform(p) for p in request_data.get('target_platforms', ['instagram'])],
            optimization_scope=OptimizationScope(request_data.get('optimization_scope', 'single_post')),
            optimization_priority=OptimizationPriority(request_data.get('optimization_priority', 'engagement')),
            **{k: v for k, v in request_data.items() if k not in ['content_data', 'target_platforms', 'optimization_scope', 'optimization_priority']}
        )
        
        # Get recommendation
        recommendation = await global_orchestrator.optimize_posting_time(request)
        
        # Convert to serializable format
        return {
            'request_id': recommendation.request_id,
            'optimal_posting_time': recommendation.optimal_posting_time.isoformat(),
            'confidence_score': recommendation.confidence_score,
            'expected_performance_boost': recommendation.expected_performance_boost,
            'success_probability': recommendation.success_probability,
            'posting_sequence': [
                {
                    'platform': platform.value,
                    'posting_time': time.isoformat(),
                    'reason': reason,
                    'confidence': confidence
                }
                for platform, time, reason, confidence in recommendation.posting_sequence
            ],
            'risk_factors': recommendation.risk_factors,
            'monitoring_requirements': recommendation.monitoring_requirements,
            'expires_at': recommendation.expires_at.isoformat()
        }
        
    except Exception as e:
        logger.error(f"API optimization failed: {e}")
        return {'error': str(e)}


def get_system_status_api() -> Dict[str, Any]:
    """API endpoint for system status."""
    return global_orchestrator.get_system_status()


def track_performance_api(request_id: str, metrics: Dict[str, Any]) -> Dict[str, Any]:
    """API endpoint for performance tracking."""
    try:
        global_orchestrator.track_performance(request_id, metrics)
        return {'status': 'success'}
    except Exception as e:
        return {'error': str(e)}


def get_insights_api(days_back: int = 30) -> Dict[str, Any]:
    """API endpoint for optimization insights."""
    return global_orchestrator.get_insights(days_back)