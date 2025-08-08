"""
Intelligent Effect Selector
===========================

Main orchestrator for the intelligent effects system.
Combines all analyzers to select optimal effects automatically.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import logging
from dataclasses import dataclass
from enum import Enum

from .effect_engagement_mapper import EffectEngagementMapper, EffectType, EffectApplication, EngagementMetrics
from .platform_effect_analyzer import PlatformEffectAnalyzer, Platform
from .content_effect_matcher import ContentEffectMatcher, ContentType

logger = logging.getLogger(__name__)


class SelectionStrategy(Enum):
    """Effect selection strategies"""
    CONSERVATIVE = "conservative"    # Safe, proven effects
    AGGRESSIVE = "aggressive"       # High-impact, trending effects
    BALANCED = "balanced"          # Mix of safe and trending
    EXPERIMENTAL = "experimental"  # New/untested effects
    PLATFORM_OPTIMIZED = "platform_optimized"  # Platform-specific best


@dataclass
class EffectRecommendation:
    """Recommended effect with metadata"""
    effect_type: EffectType
    confidence_score: float
    predicted_engagement: EngagementMetrics
    optimal_parameters: Dict[str, Any]
    timing_suggestion: Dict[str, Any]
    reasoning: List[str]
    alternatives: List['EffectRecommendation']


@dataclass
class SelectionCriteria:
    """Criteria for effect selection"""
    content_type: str
    platform: str
    target_audience: Optional[str] = None
    duration: Optional[float] = None
    mood: Optional[str] = None
    style_preference: Optional[str] = None
    performance_priority: Optional[str] = None  # engagement, retention, viral, etc.
    strategy: SelectionStrategy = SelectionStrategy.BALANCED


class IntelligentEffectSelector:
    """Main intelligent effect selection system"""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize intelligent effect selector.
        
        Args:
            model_path: Path to pre-trained models
        """
        # Initialize component analyzers
        self.engagement_mapper = EffectEngagementMapper(model_path)
        self.platform_analyzer = PlatformEffectAnalyzer(model_path)
        self.content_matcher = ContentEffectMatcher(model_path)
        
        # Selection weights for different strategies
        self.strategy_weights = {
            SelectionStrategy.CONSERVATIVE: {
                'proven_performance': 0.8,
                'platform_fit': 0.7,
                'content_match': 0.6,
                'trend_alignment': 0.2
            },
            SelectionStrategy.AGGRESSIVE: {
                'proven_performance': 0.4,
                'platform_fit': 0.6,
                'content_match': 0.5,
                'trend_alignment': 0.9
            },
            SelectionStrategy.BALANCED: {
                'proven_performance': 0.6,
                'platform_fit': 0.7,
                'content_match': 0.7,
                'trend_alignment': 0.5
            },
            SelectionStrategy.EXPERIMENTAL: {
                'proven_performance': 0.3,
                'platform_fit': 0.5,
                'content_match': 0.4,
                'trend_alignment': 0.8
            },
            SelectionStrategy.PLATFORM_OPTIMIZED: {
                'proven_performance': 0.5,
                'platform_fit': 0.9,
                'content_match': 0.6,
                'trend_alignment': 0.4
            }
        }
        
        logger.info("Intelligent effect selector initialized")
    
    def select_effects(self, criteria: SelectionCriteria,
                      num_recommendations: int = 5) -> List[EffectRecommendation]:
        """
        Select optimal effects based on criteria.
        
        Args:
            criteria: Selection criteria
            num_recommendations: Number of effects to recommend
            
        Returns:
            List of effect recommendations
        """
        logger.info(f"Selecting effects for {criteria.content_type} on {criteria.platform}")
        
        # Get available effects
        available_effects = list(EffectType)
        
        # Analyze each effect
        effect_scores = []
        for effect in available_effects:
            score_analysis = self._analyze_effect_score(effect, criteria)
            effect_scores.append(score_analysis)
        
        # Sort by composite score
        effect_scores.sort(key=lambda x: x['composite_score'], reverse=True)
        
        # Generate recommendations
        recommendations = []
        for i, effect_analysis in enumerate(effect_scores[:num_recommendations]):
            recommendation = self._create_recommendation(effect_analysis, criteria, i)
            recommendations.append(recommendation)
        
        logger.info(f"Generated {len(recommendations)} effect recommendations")
        return recommendations
    
    def _analyze_effect_score(self, effect: EffectType,
                            criteria: SelectionCriteria) -> Dict[str, Any]:
        """Analyze comprehensive score for an effect"""
        analysis = {
            'effect': effect,
            'scores': {},
            'composite_score': 0.0,
            'metadata': {}
        }
        
        # Platform analysis
        platform_prefs = self.platform_analyzer.analyze_platform_preferences(
            criteria.platform, criteria.content_type
        )
        platform_score = self._calculate_platform_score(effect, platform_prefs)
        analysis['scores']['platform_fit'] = platform_score
        
        # Content matching
        content_analysis = self.content_matcher.analyze_content_compatibility(
            criteria.content_type, [effect]
        )
        content_score = self._extract_content_score(effect, content_analysis)
        analysis['scores']['content_match'] = content_score
        
        # Engagement prediction
        sample_effect = self._create_sample_effect(effect, criteria)
        predicted_engagement = self.engagement_mapper.predict_engagement(sample_effect)
        engagement_score = self._calculate_engagement_score(predicted_engagement, criteria)
        analysis['scores']['proven_performance'] = engagement_score
        
        # Trend analysis
        trend_score = self._calculate_trend_score(effect, criteria)
        analysis['scores']['trend_alignment'] = trend_score
        
        # Calculate composite score based on strategy
        weights = self.strategy_weights[criteria.strategy]
        analysis['composite_score'] = sum(
            analysis['scores'][metric] * weight
            for metric, weight in weights.items()
        )
        
        # Store metadata
        analysis['metadata'] = {
            'predicted_engagement': predicted_engagement,
            'platform_preferences': platform_prefs,
            'content_compatibility': content_analysis,
            'sample_effect': sample_effect
        }
        
        return analysis
    
    def _calculate_platform_score(self, effect: EffectType,
                                platform_prefs: Dict[str, Any]) -> float:
        """Calculate platform fit score for effect"""
        preferred_effects = platform_prefs.get('preferred_effects', [])
        
        for pref_effect in preferred_effects:
            if pref_effect.get('effect') == effect:
                return pref_effect.get('performance_score', 0.5)
        
        return 0.4  # Default score for unranked effects
    
    def _extract_content_score(self, effect: EffectType,
                             content_analysis: Dict[str, Any]) -> float:
        """Extract content compatibility score"""
        rankings = content_analysis.get('effect_rankings', [])
        
        for ranking in rankings:
            if ranking.get('effect') == effect:
                return ranking.get('compatibility_score', 0.5)
        
        return 0.4  # Default score
    
    def _calculate_engagement_score(self, engagement: EngagementMetrics,
                                  criteria: SelectionCriteria) -> float:
        """Calculate engagement score based on priorities"""
        priority = criteria.performance_priority or 'balanced'
        
        if priority == 'engagement':
            return engagement.platform_engagement
        elif priority == 'retention':
            return engagement.retention_rate
        elif priority == 'viral':
            return engagement.viral_score
        elif priority == 'completion':
            return engagement.completion_rate
        else:  # balanced
            return np.mean([
                engagement.retention_rate,
                engagement.completion_rate,
                engagement.viral_score,
                engagement.platform_engagement
            ])
    
    def _calculate_trend_score(self, effect: EffectType,
                             criteria: SelectionCriteria) -> float:
        """Calculate trend alignment score"""
        # Analyze trends from platform analyzer
        platform_trends = self.platform_analyzer._analyze_trend_alignment(
            criteria.platform.lower(), criteria.content_type
        )
        
        # Check if effect is trending
        trending_effects = platform_trends.get('trending_effects', [])
        for trending in trending_effects:
            if trending.get('effect') == effect.value:
                return trending.get('current_performance', 0.5)
        
        # Check if effect is declining
        declining_effects = platform_trends.get('declining_effects', [])
        for declining in declining_effects:
            if declining.get('effect') == effect.value:
                return max(0.2, declining.get('current_performance', 0.5) - 0.2)
        
        return 0.5  # Neutral score for stable effects
    
    def _create_sample_effect(self, effect: EffectType,
                            criteria: SelectionCriteria) -> EffectApplication:
        """Create sample effect application for testing"""
        return EffectApplication(
            effect_type=effect,
            intensity=0.7,
            start_time=0.0,
            duration=criteria.duration or 5.0,
            parameters={},
            platform=criteria.platform,
            content_type=criteria.content_type
        )
    
    def _create_recommendation(self, effect_analysis: Dict[str, Any],
                             criteria: SelectionCriteria,
                             rank: int) -> EffectRecommendation:
        """Create effect recommendation from analysis"""
        effect = effect_analysis['effect']
        metadata = effect_analysis['metadata']
        
        # Get optimal parameters
        optimal_params = self._determine_optimal_parameters(effect, metadata, criteria)
        
        # Get timing suggestions
        timing_suggestion = self._determine_optimal_timing(effect, metadata, criteria)
        
        # Generate reasoning
        reasoning = self._generate_reasoning(effect_analysis, criteria, rank)
        
        # Generate alternatives
        alternatives = self._generate_alternatives(effect, effect_analysis, criteria)
        
        return EffectRecommendation(
            effect_type=effect,
            confidence_score=self._calculate_confidence(effect_analysis),
            predicted_engagement=metadata['predicted_engagement'],
            optimal_parameters=optimal_params,
            timing_suggestion=timing_suggestion,
            reasoning=reasoning,
            alternatives=alternatives
        )
    
    def _determine_optimal_parameters(self, effect: EffectType,
                                    metadata: Dict[str, Any],
                                    criteria: SelectionCriteria) -> Dict[str, Any]:
        """Determine optimal parameters for effect"""
        # Start with platform preferences
        platform_prefs = metadata['platform_preferences']
        optimal_settings = platform_prefs.get('optimal_settings', {})
        
        # Adjust based on content type
        content_compatibility = metadata['content_compatibility']
        content_params = {}
        for ranking in content_compatibility.get('effect_rankings', []):
            if ranking.get('effect') == effect:
                content_params = ranking.get('optimal_parameters', {})
                break
        
        # Combine and optimize
        parameters = {
            'intensity': content_params.get('intensity', 0.7),
            'duration': criteria.duration or 5.0,
            'fade_in': 0.3,
            'fade_out': 0.3
        }
        
        # Strategy-specific adjustments
        if criteria.strategy == SelectionStrategy.AGGRESSIVE:
            parameters['intensity'] = min(1.0, parameters['intensity'] * 1.2)
        elif criteria.strategy == SelectionStrategy.CONSERVATIVE:
            parameters['intensity'] = parameters['intensity'] * 0.8
        
        return parameters
    
    def _determine_optimal_timing(self, effect: EffectType,
                                metadata: Dict[str, Any],
                                criteria: SelectionCriteria) -> Dict[str, Any]:
        """Determine optimal timing for effect"""
        timing = {
            'start_time': 0.0,
            'duration': criteria.duration or 5.0,
            'placement_strategy': 'automatic',
            'sync_points': []
        }
        
        # Content-specific timing
        content_compatibility = metadata['content_compatibility']
        timing_recs = content_compatibility.get('timing_recommendations', {})
        
        if timing_recs.get('strategy') == 'peak_moment_targeting':
            timing['placement_strategy'] = 'peak_moments'
            timing['sync_points'] = ['climax', 'highlight', 'reveal']
        elif timing_recs.get('strategy') == 'rhythm_synchronization':
            timing['placement_strategy'] = 'beat_sync'
            timing['sync_points'] = ['beat', 'measure', 'phrase']
        elif timing_recs.get('strategy') == 'smooth_integration':
            timing['placement_strategy'] = 'seamless'
            timing['sync_points'] = ['transition', 'flow', 'natural_break']
        
        return timing
    
    def _generate_reasoning(self, effect_analysis: Dict[str, Any],
                          criteria: SelectionCriteria, rank: int) -> List[str]:
        """Generate reasoning for recommendation"""
        reasoning = []
        effect = effect_analysis['effect']
        scores = effect_analysis['scores']
        
        # Rank-based reasoning
        if rank == 0:
            reasoning.append(f"Top recommendation based on {criteria.strategy.value} strategy")
        elif rank < 3:
            reasoning.append(f"High-performing option for {criteria.content_type} content")
        
        # Score-based reasoning
        if scores['platform_fit'] > 0.7:
            reasoning.append(f"Excellent fit for {criteria.platform} platform")
        if scores['content_match'] > 0.7:
            reasoning.append(f"Highly compatible with {criteria.content_type} content")
        if scores['proven_performance'] > 0.7:
            reasoning.append("Strong historical performance")
        if scores['trend_alignment'] > 0.7:
            reasoning.append("Aligns with current trends")
        
        # Strategy-specific reasoning
        if criteria.strategy == SelectionStrategy.CONSERVATIVE and scores['proven_performance'] > 0.6:
            reasoning.append("Safe choice with proven results")
        elif criteria.strategy == SelectionStrategy.AGGRESSIVE and scores['trend_alignment'] > 0.6:
            reasoning.append("Trending effect with high viral potential")
        
        return reasoning
    
    def _generate_alternatives(self, primary_effect: EffectType,
                             effect_analysis: Dict[str, Any],
                             criteria: SelectionCriteria) -> List[EffectRecommendation]:
        """Generate alternative effect recommendations"""
        alternatives = []
        
        # Find similar effects
        similar_effects = self._find_similar_effects(primary_effect)
        
        for alt_effect in similar_effects[:2]:  # Top 2 alternatives
            # Quick analysis for alternative
            alt_analysis = self._analyze_effect_score(alt_effect, criteria)
            
            if alt_analysis['composite_score'] > 0.4:  # Minimum threshold
                alt_recommendation = EffectRecommendation(
                    effect_type=alt_effect,
                    confidence_score=self._calculate_confidence(alt_analysis) * 0.8,  # Lower confidence
                    predicted_engagement=alt_analysis['metadata']['predicted_engagement'],
                    optimal_parameters=self._determine_optimal_parameters(
                        alt_effect, alt_analysis['metadata'], criteria
                    ),
                    timing_suggestion=self._determine_optimal_timing(
                        alt_effect, alt_analysis['metadata'], criteria
                    ),
                    reasoning=[f"Alternative to {primary_effect.value}"],
                    alternatives=[]  # No nested alternatives
                )
                alternatives.append(alt_recommendation)
        
        return alternatives
    
    def _find_similar_effects(self, effect: EffectType) -> List[EffectType]:
        """Find effects similar to the given effect"""
        similarity_groups = {
            EffectType.COLOR_FILTER: [EffectType.SATURATION, EffectType.BRIGHTNESS],
            EffectType.BRIGHTNESS: [EffectType.CONTRAST, EffectType.COLOR_FILTER],
            EffectType.SPEED_UP: [EffectType.SLOW_MOTION, EffectType.REVERSE],
            EffectType.ZOOM: [EffectType.CROP, EffectType.SHAKE],
            EffectType.BLUR: [EffectType.VIGNETTE, EffectType.SHARPEN],
        }
        
        return similarity_groups.get(effect, [])
    
    def _calculate_confidence(self, effect_analysis: Dict[str, Any]) -> float:
        """Calculate confidence score for recommendation"""
        scores = effect_analysis['scores']
        
        # Base confidence on score consistency
        score_values = list(scores.values())
        mean_score = np.mean(score_values)
        score_variance = np.var(score_values)
        
        # High mean and low variance = high confidence
        confidence = mean_score * (1.0 - min(0.5, score_variance))
        
        return min(0.95, max(0.1, confidence))
    
    def learn_from_performance(self, effect: EffectApplication,
                             metrics: EngagementMetrics, criteria: SelectionCriteria):
        """Learn from actual effect performance"""
        # Update all component systems
        self.engagement_mapper.learn_from_performance(effect, metrics)
        self.platform_analyzer.learn_platform_performance(
            criteria.platform, effect, metrics, criteria.content_type
        )
        self.content_matcher.learn_content_performance(
            criteria.content_type, effect, metrics
        )
        
        logger.info(f"Learned from performance: {effect.effect_type} - {metrics.viral_score:.2f}")
    
    def get_selection_insights(self, criteria: SelectionCriteria) -> Dict[str, Any]:
        """Get insights about effect selection for given criteria"""
        insights = {
            'criteria': criteria,
            'platform_insights': self.platform_analyzer.analyze_platform_preferences(
                criteria.platform, criteria.content_type
            ),
            'content_insights': self.content_matcher.get_content_insights(criteria.content_type),
            'strategy_analysis': self._analyze_strategy_effectiveness(criteria),
            'recommendations_summary': {}
        }
        
        # Get quick recommendations summary
        recommendations = self.select_effects(criteria, 3)
        insights['recommendations_summary'] = {
            'top_effects': [rec.effect_type.value for rec in recommendations],
            'confidence_range': [rec.confidence_score for rec in recommendations],
            'predicted_performance': [rec.predicted_engagement.viral_score for rec in recommendations]
        }
        
        return insights
    
    def _analyze_strategy_effectiveness(self, criteria: SelectionCriteria) -> Dict[str, Any]:
        """Analyze effectiveness of different strategies"""
        strategy_analysis = {}
        
        for strategy in SelectionStrategy:
            test_criteria = SelectionCriteria(
                content_type=criteria.content_type,
                platform=criteria.platform,
                strategy=strategy
            )
            
            # Get top recommendation for each strategy
            recommendations = self.select_effects(test_criteria, 1)
            if recommendations:
                strategy_analysis[strategy.value] = {
                    'top_effect': recommendations[0].effect_type.value,
                    'confidence': recommendations[0].confidence_score,
                    'predicted_engagement': recommendations[0].predicted_engagement.viral_score
                }
        
        return strategy_analysis