"""
Effect Combination Analyzer
==========================

Analyzes combinations of video effects to identify synergistic effects
that work better together than individually.
"""

from typing import Dict, List, Any, Optional, Tuple, Set
import numpy as np
from itertools import combinations, permutations
from collections import defaultdict
import logging
from dataclasses import dataclass
from enum import Enum
import json

from .effect_engagement_mapper import EffectType, EffectApplication, EngagementMetrics

logger = logging.getLogger(__name__)


class CombinationType(Enum):
    """Types of effect combinations"""
    SEQUENTIAL = "sequential"  # Effects applied one after another
    PARALLEL = "parallel"      # Effects applied simultaneously
    LAYERED = "layered"       # Effects applied in layers
    CONDITIONAL = "conditional" # Effects applied based on conditions


@dataclass
class EffectCombination:
    """Represents a combination of effects"""
    combination_id: str
    effects: List[EffectApplication]
    combination_type: CombinationType
    timing_relationships: Dict[str, Any]
    synergy_score: float
    expected_performance: float
    complexity_score: float


@dataclass
class CombinationAnalysis:
    """Analysis results for effect combinations"""
    combination: EffectCombination
    performance_metrics: EngagementMetrics
    individual_contributions: Dict[str, float]
    synergy_analysis: Dict[str, Any]
    optimization_suggestions: List[str]
    risk_factors: List[str]


class EffectCombinationAnalyzer:
    """Analyzes effect combinations for optimal synergy"""
    
    def __init__(self):
        """Initialize combination analyzer"""
        
        # Combination rules and constraints
        self.combination_rules = {
            'max_simultaneous_effects': 3,
            'max_sequential_effects': 5,
            'min_effect_duration': 0.1,
            'max_total_duration': 10.0
        }
        
        # Known synergies and conflicts
        self.known_synergies = {
            (EffectType.COLOR_FILTER, EffectType.BRIGHTNESS): 0.8,
            (EffectType.ZOOM, EffectType.SLOW_MOTION): 0.7,
            (EffectType.TRANSITION, EffectType.SPEED_UP): 0.6,
            (EffectType.BLUR, EffectType.SHARPEN): -0.5,  # Negative synergy
            (EffectType.CONTRAST, EffectType.SATURATION): 0.5,
            (EffectType.VIGNETTE, EffectType.COLOR_FILTER): 0.4
        }
        
        self.known_conflicts = {
            (EffectType.BLUR, EffectType.SHARPEN),
            (EffectType.SPEED_UP, EffectType.SLOW_MOTION),
            (EffectType.BRIGHTNESS, EffectType.CONTRAST)  # Can conflict if both high
        }
        
        # Performance history for combinations
        self.combination_performance = defaultdict(list)
        self.combination_counter = 0
        
        # Platform-specific combination preferences
        self.platform_preferences = {
            'tiktok': {
                'preferred_types': [CombinationType.SEQUENTIAL, CombinationType.PARALLEL],
                'max_effects': 3,
                'intensity_bias': 0.2  # Higher intensity preferred
            },
            'youtube': {
                'preferred_types': [CombinationType.LAYERED, CombinationType.CONDITIONAL],
                'max_effects': 4,
                'intensity_bias': 0.0  # Neutral intensity
            },
            'instagram': {
                'preferred_types': [CombinationType.PARALLEL, CombinationType.LAYERED],
                'max_effects': 2,
                'intensity_bias': 0.1  # Slightly higher intensity
            }
        }
        
        logger.info("Effect combination analyzer initialized")
    
    def analyze_combination(self, effects: List[EffectApplication],
                          combination_type: CombinationType,
                          context: Dict[str, Any]) -> CombinationAnalysis:
        """
        Analyze a specific combination of effects.
        
        Args:
            effects: List of effects in the combination
            combination_type: Type of combination
            context: Context information
            
        Returns:
            Analysis results
        """
        # Create combination object
        combination = self._create_combination(effects, combination_type, context)
        
        # Calculate individual contributions
        individual_contributions = self._calculate_individual_contributions(effects, context)
        
        # Analyze synergies
        synergy_analysis = self._analyze_synergies(effects, combination_type, context)
        
        # Generate optimization suggestions
        optimization_suggestions = self._generate_optimization_suggestions(
            combination, synergy_analysis, context
        )
        
        # Identify risk factors
        risk_factors = self._identify_risk_factors(combination, context)
        
        # Create mock performance metrics for analysis
        performance_metrics = self._predict_combination_performance(combination, context)
        
        return CombinationAnalysis(
            combination=combination,
            performance_metrics=performance_metrics,
            individual_contributions=individual_contributions,
            synergy_analysis=synergy_analysis,
            optimization_suggestions=optimization_suggestions,
            risk_factors=risk_factors
        )
    
    def _create_combination(self, effects: List[EffectApplication],
                          combination_type: CombinationType,
                          context: Dict[str, Any]) -> EffectCombination:
        """Create a combination object"""
        self.combination_counter += 1
        combination_id = f"combo_{self.combination_counter:04d}"
        
        # Calculate timing relationships
        timing_relationships = self._calculate_timing_relationships(effects, combination_type)
        
        # Calculate synergy score
        synergy_score = self._calculate_synergy_score(effects, combination_type)
        
        # Predict performance
        expected_performance = self._predict_combination_performance_score(
            effects, combination_type, context
        )
        
        # Calculate complexity
        complexity_score = self._calculate_complexity_score(effects, combination_type)
        
        return EffectCombination(
            combination_id=combination_id,
            effects=effects,
            combination_type=combination_type,
            timing_relationships=timing_relationships,
            synergy_score=synergy_score,
            expected_performance=expected_performance,
            complexity_score=complexity_score
        )
    
    def _calculate_timing_relationships(self, effects: List[EffectApplication],
                                      combination_type: CombinationType) -> Dict[str, Any]:
        """Calculate timing relationships between effects"""
        relationships = {
            'total_duration': 0.0,
            'overlap_duration': 0.0,
            'sequential_gaps': [],
            'parallel_overlaps': []
        }
        
        if combination_type == CombinationType.SEQUENTIAL:
            # Effects are applied one after another
            current_time = 0.0
            for i, effect in enumerate(effects):
                if i > 0:
                    gap = effect.start_time - current_time
                    relationships['sequential_gaps'].append(gap)
                current_time = effect.start_time + effect.duration
            
            relationships['total_duration'] = current_time
        
        elif combination_type == CombinationType.PARALLEL:
            # Effects are applied simultaneously
            start_times = [effect.start_time for effect in effects]
            end_times = [effect.start_time + effect.duration for effect in effects]
            
            relationships['total_duration'] = max(end_times) - min(start_times)
            
            # Calculate overlaps
            for i, effect1 in enumerate(effects):
                for j, effect2 in enumerate(effects[i+1:], i+1):
                    overlap = self._calculate_overlap(effect1, effect2)
                    if overlap > 0:
                        relationships['parallel_overlaps'].append({
                            'effect1': i,
                            'effect2': j,
                            'overlap_duration': overlap
                        })
        
        return relationships
    
    def _calculate_overlap(self, effect1: EffectApplication, effect2: EffectApplication) -> float:
        """Calculate overlap duration between two effects"""
        start1, end1 = effect1.start_time, effect1.start_time + effect1.duration
        start2, end2 = effect2.start_time, effect2.start_time + effect2.duration
        
        overlap_start = max(start1, start2)
        overlap_end = min(end1, end2)
        
        return max(0, overlap_end - overlap_start)
    
    def _calculate_synergy_score(self, effects: List[EffectApplication],
                               combination_type: CombinationType) -> float:
        """Calculate synergy score for effect combination"""
        if len(effects) < 2:
            return 0.0
        
        total_synergy = 0.0
        pair_count = 0
        
        # Check all pairs of effects
        for i, effect1 in enumerate(effects):
            for j, effect2 in enumerate(effects[i+1:], i+1):
                effect_pair = (effect1.effect_type, effect2.effect_type)
                reverse_pair = (effect2.effect_type, effect1.effect_type)
                
                # Check known synergies
                if effect_pair in self.known_synergies:
                    synergy = self.known_synergies[effect_pair]
                elif reverse_pair in self.known_synergies:
                    synergy = self.known_synergies[reverse_pair]
                else:
                    # Default synergy based on effect types
                    synergy = self._calculate_default_synergy(effect1, effect2)
                
                # Check for conflicts
                if effect_pair in self.known_conflicts or reverse_pair in self.known_conflicts:
                    synergy -= 0.3
                
                # Adjust based on timing
                if combination_type == CombinationType.PARALLEL:
                    overlap = self._calculate_overlap(effect1, effect2)
                    if overlap > 0:
                        synergy *= min(1.0, overlap / min(effect1.duration, effect2.duration))
                
                total_synergy += synergy
                pair_count += 1
        
        return total_synergy / max(1, pair_count)
    
    def _calculate_default_synergy(self, effect1: EffectApplication, effect2: EffectApplication) -> float:
        """Calculate default synergy between two effects"""
        # Group effects by category
        visual_effects = {
            EffectType.COLOR_FILTER, EffectType.BRIGHTNESS, EffectType.CONTRAST,
            EffectType.SATURATION, EffectType.VIGNETTE
        }
        
        motion_effects = {
            EffectType.ZOOM, EffectType.SHAKE, EffectType.SLOW_MOTION,
            EffectType.SPEED_UP, EffectType.TRANSITION
        }
        
        filter_effects = {
            EffectType.BLUR, EffectType.SHARPEN, EffectType.MIRROR, EffectType.ROTATE
        }
        
        # Effects in same category have moderate synergy
        if (effect1.effect_type in visual_effects and effect2.effect_type in visual_effects):
            return 0.2
        elif (effect1.effect_type in motion_effects and effect2.effect_type in motion_effects):
            return 0.1  # Motion effects can conflict
        elif (effect1.effect_type in filter_effects and effect2.effect_type in filter_effects):
            return 0.0  # Filter effects often conflict
        
        # Cross-category synergies
        elif ((effect1.effect_type in visual_effects and effect2.effect_type in motion_effects) or
              (effect1.effect_type in motion_effects and effect2.effect_type in visual_effects)):
            return 0.3  # Visual + motion often work well
        
        return 0.1  # Default small positive synergy
    
    def _calculate_individual_contributions(self, effects: List[EffectApplication],
                                          context: Dict[str, Any]) -> Dict[str, float]:
        """Calculate individual contribution of each effect"""
        contributions = {}
        
        for i, effect in enumerate(effects):
            # Base contribution based on effect type and intensity
            base_contribution = self._get_base_effect_contribution(effect, context)
            
            # Adjust based on timing and position
            timing_multiplier = self._get_timing_multiplier(effect, i, len(effects))
            
            contribution = base_contribution * timing_multiplier
            contributions[f"effect_{i}_{effect.effect_type.value}"] = contribution
        
        return contributions
    
    def _get_base_effect_contribution(self, effect: EffectApplication, context: Dict[str, Any]) -> float:
        """Get base contribution score for an effect"""
        # Platform-specific base scores
        platform = context.get('platform', '').lower()
        
        base_scores = {
            'tiktok': {
                EffectType.SPEED_UP: 0.8,
                EffectType.TRANSITION: 0.7,
                EffectType.ZOOM: 0.6,
                EffectType.COLOR_FILTER: 0.5,
                EffectType.SLOW_MOTION: 0.4
            },
            'youtube': {
                EffectType.COLOR_FILTER: 0.7,
                EffectType.BRIGHTNESS: 0.6,
                EffectType.CONTRAST: 0.5,
                EffectType.ZOOM: 0.4,
                EffectType.TRANSITION: 0.3
            },
            'instagram': {
                EffectType.COLOR_FILTER: 0.8,
                EffectType.VIGNETTE: 0.6,
                EffectType.BRIGHTNESS: 0.5,
                EffectType.SATURATION: 0.4,
                EffectType.BLUR: 0.3
            }
        }
        
        platform_scores = base_scores.get(platform, {})
        base_score = platform_scores.get(effect.effect_type, 0.4)
        
        # Adjust by intensity
        intensity_multiplier = 0.5 + (effect.intensity * 0.5)
        
        return base_score * intensity_multiplier
    
    def _get_timing_multiplier(self, effect: EffectApplication, position: int, total_effects: int) -> float:
        """Get timing multiplier based on effect position"""
        # First and last effects often have higher impact
        if position == 0:  # First effect
            return 1.2
        elif position == total_effects - 1:  # Last effect
            return 1.1
        else:  # Middle effects
            return 1.0
    
    def _analyze_synergies(self, effects: List[EffectApplication],
                         combination_type: CombinationType,
                         context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze synergies in the combination"""
        analysis = {
            'total_synergy_score': 0.0,
            'positive_synergies': [],
            'negative_synergies': [],
            'neutral_pairs': [],
            'complexity_impact': 0.0
        }
        
        synergy_sum = 0.0
        pair_count = 0
        
        for i, effect1 in enumerate(effects):
            for j, effect2 in enumerate(effects[i+1:], i+1):
                effect_pair = (effect1.effect_type, effect2.effect_type)
                synergy = self._calculate_pair_synergy(effect1, effect2, combination_type, context)
                
                pair_info = {
                    'effect1': effect1.effect_type.value,
                    'effect2': effect2.effect_type.value,
                    'synergy_score': synergy,
                    'reasoning': self._get_synergy_reasoning(effect1, effect2, synergy)
                }
                
                if synergy > 0.1:
                    analysis['positive_synergies'].append(pair_info)
                elif synergy < -0.1:
                    analysis['negative_synergies'].append(pair_info)
                else:
                    analysis['neutral_pairs'].append(pair_info)
                
                synergy_sum += synergy
                pair_count += 1
        
        analysis['total_synergy_score'] = synergy_sum / max(1, pair_count)
        
        # Calculate complexity impact
        analysis['complexity_impact'] = self._calculate_complexity_impact(effects, combination_type)
        
        return analysis
    
    def _calculate_pair_synergy(self, effect1: EffectApplication, effect2: EffectApplication,
                              combination_type: CombinationType, context: Dict[str, Any]) -> float:
        """Calculate synergy between two specific effects"""
        # Get base synergy
        effect_pair = (effect1.effect_type, effect2.effect_type)
        reverse_pair = (effect2.effect_type, effect1.effect_type)
        
        if effect_pair in self.known_synergies:
            base_synergy = self.known_synergies[effect_pair]
        elif reverse_pair in self.known_synergies:
            base_synergy = self.known_synergies[reverse_pair]
        else:
            base_synergy = self._calculate_default_synergy(effect1, effect2)
        
        # Adjust based on intensity matching
        intensity_diff = abs(effect1.intensity - effect2.intensity)
        intensity_penalty = intensity_diff * 0.2  # Penalty for mismatched intensities
        
        # Adjust based on timing
        timing_bonus = 0.0
        if combination_type == CombinationType.PARALLEL:
            overlap = self._calculate_overlap(effect1, effect2)
            if overlap > 0:
                timing_bonus = 0.1
        elif combination_type == CombinationType.SEQUENTIAL:
            # Sequential effects with good timing get bonus
            gap = effect2.start_time - (effect1.start_time + effect1.duration)
            if 0 <= gap <= 0.5:  # Good timing
                timing_bonus = 0.1
        
        return base_synergy - intensity_penalty + timing_bonus
    
    def _get_synergy_reasoning(self, effect1: EffectApplication, effect2: EffectApplication, synergy: float) -> str:
        """Get reasoning for synergy score"""
        if synergy > 0.1:
            return f"{effect1.effect_type.value} and {effect2.effect_type.value} work well together"
        elif synergy < -0.1:
            return f"{effect1.effect_type.value} and {effect2.effect_type.value} may conflict"
        else:
            return f"{effect1.effect_type.value} and {effect2.effect_type.value} have neutral interaction"
    
    def _calculate_complexity_impact(self, effects: List[EffectApplication],
                                   combination_type: CombinationType) -> float:
        """Calculate how complexity affects the combination"""
        complexity = len(effects)
        
        # Base complexity penalty
        complexity_penalty = (complexity - 1) * 0.1
        
        # Type-specific adjustments
        if combination_type == CombinationType.PARALLEL:
            complexity_penalty *= 1.5  # Parallel effects are more complex
        elif combination_type == CombinationType.SEQUENTIAL:
            complexity_penalty *= 0.8  # Sequential is simpler
        
        return -complexity_penalty  # Negative impact
    
    def _predict_combination_performance(self, combination: EffectCombination,
                                       context: Dict[str, Any]) -> EngagementMetrics:
        """Predict performance metrics for combination"""
        base_performance = combination.expected_performance
        
        # Create mock metrics based on predicted performance
        return EngagementMetrics(
            retention_rate=min(1.0, base_performance + np.random.normal(0, 0.1)),
            completion_rate=min(1.0, base_performance + np.random.normal(0, 0.1)),
            replay_rate=min(1.0, base_performance * 0.8 + np.random.normal(0, 0.1)),
            share_rate=min(1.0, base_performance * 0.6 + np.random.normal(0, 0.1)),
            viral_score=min(1.0, base_performance * 0.9 + np.random.normal(0, 0.1)),
            platform_engagement=min(1.0, base_performance + np.random.normal(0, 0.1))
        )
    
    def _predict_combination_performance_score(self, effects: List[EffectApplication],
                                             combination_type: CombinationType,
                                             context: Dict[str, Any]) -> float:
        """Predict overall performance score"""
        # Base score from individual effects
        individual_scores = [
            self._get_base_effect_contribution(effect, context) for effect in effects
        ]
        
        base_score = np.mean(individual_scores)
        
        # Adjust for synergy
        synergy_score = self._calculate_synergy_score(effects, combination_type)
        
        # Adjust for complexity
        complexity_penalty = len(effects) * 0.05
        
        # Platform preferences
        platform = context.get('platform', '').lower()
        platform_prefs = self.platform_preferences.get(platform, {})
        
        platform_bonus = 0.0
        if combination_type in platform_prefs.get('preferred_types', []):
            platform_bonus = 0.1
        
        final_score = base_score + synergy_score - complexity_penalty + platform_bonus
        
        return np.clip(final_score, 0.0, 1.0)
    
    def _calculate_complexity_score(self, effects: List[EffectApplication],
                                  combination_type: CombinationType) -> float:
        """Calculate complexity score for the combination"""
        base_complexity = len(effects) / 5.0  # Normalize by max typical effects
        
        # Type-specific complexity
        type_complexity = {
            CombinationType.SEQUENTIAL: 0.5,
            CombinationType.PARALLEL: 1.0,
            CombinationType.LAYERED: 1.2,
            CombinationType.CONDITIONAL: 1.5
        }
        
        complexity = base_complexity * type_complexity.get(combination_type, 1.0)
        
        # Parameter complexity
        param_complexity = 0.0
        for effect in effects:
            param_count = len(effect.parameters) if effect.parameters else 0
            param_complexity += param_count / 10.0  # Normalize
        
        return min(1.0, complexity + param_complexity)
    
    def _generate_optimization_suggestions(self, combination: EffectCombination,
                                         synergy_analysis: Dict[str, Any],
                                         context: Dict[str, Any]) -> List[str]:
        """Generate optimization suggestions"""
        suggestions = []
        
        # Synergy-based suggestions
        if synergy_analysis['total_synergy_score'] < 0:
            suggestions.append("Consider removing conflicting effects or adjusting their timing")
        
        negative_synergies = synergy_analysis.get('negative_synergies', [])
        if negative_synergies:
            suggestions.append(f"Effects {negative_synergies[0]['effect1']} and {negative_synergies[0]['effect2']} may conflict")
        
        # Complexity suggestions
        if combination.complexity_score > 0.8:
            suggestions.append("Consider simplifying the combination to reduce complexity")
        
        # Platform-specific suggestions
        platform = context.get('platform', '').lower()
        platform_prefs = self.platform_preferences.get(platform, {})
        
        if len(combination.effects) > platform_prefs.get('max_effects', 5):
            suggestions.append(f"Consider reducing effects count for {platform}")
        
        # Timing suggestions
        if combination.combination_type == CombinationType.SEQUENTIAL:
            gaps = combination.timing_relationships.get('sequential_gaps', [])
            if any(gap > 1.0 for gap in gaps):
                suggestions.append("Consider reducing gaps between sequential effects")
        
        return suggestions
    
    def _identify_risk_factors(self, combination: EffectCombination,
                             context: Dict[str, Any]) -> List[str]:
        """Identify risk factors for the combination"""
        risks = []
        
        # Performance risks
        if combination.expected_performance < 0.4:
            risks.append("Low expected performance")
        
        # Complexity risks
        if combination.complexity_score > 0.7:
            risks.append("High complexity may confuse viewers")
        
        # Synergy risks
        if combination.synergy_score < -0.2:
            risks.append("Strong negative synergies detected")
        
        # Platform risks
        platform = context.get('platform', '').lower()
        if platform == 'tiktok' and combination.timing_relationships['total_duration'] > 15:
            risks.append("Duration too long for TikTok")
        
        # Effect-specific risks
        blur_effects = [e for e in combination.effects if e.effect_type == EffectType.BLUR]
        if len(blur_effects) > 1:
            risks.append("Multiple blur effects may reduce visual clarity")
        
        return risks
    
    def suggest_optimal_combinations(self, available_effects: List[EffectApplication],
                                   context: Dict[str, Any],
                                   max_combinations: int = 5) -> List[EffectCombination]:
        """Suggest optimal combinations from available effects"""
        platform = context.get('platform', '').lower()
        platform_prefs = self.platform_preferences.get(platform, {})
        max_effects = platform_prefs.get('max_effects', 3)
        
        suggestions = []
        
        # Generate combinations of different sizes
        for combo_size in range(2, min(max_effects + 1, len(available_effects) + 1)):
            for effect_combo in combinations(available_effects, combo_size):
                # Try different combination types
                for combo_type in platform_prefs.get('preferred_types', [CombinationType.SEQUENTIAL]):
                    combination = self._create_combination(list(effect_combo), combo_type, context)
                    
                    # Filter by performance threshold
                    if combination.expected_performance > 0.5:
                        suggestions.append(combination)
        
        # Sort by expected performance
        suggestions.sort(key=lambda c: c.expected_performance, reverse=True)
        
        return suggestions[:max_combinations]
    
    def learn_from_combination_result(self, combination: EffectCombination,
                                    actual_metrics: EngagementMetrics,
                                    context: Dict[str, Any]) -> None:
        """Learn from actual combination performance"""
        # Calculate actual performance score
        actual_score = np.mean([
            actual_metrics.retention_rate,
            actual_metrics.completion_rate,
            actual_metrics.viral_score,
            actual_metrics.platform_engagement
        ])
        
        # Store performance data
        combo_key = f"{combination.combination_type.value}_{len(combination.effects)}"
        self.combination_performance[combo_key].append({
            'combination': combination,
            'predicted_performance': combination.expected_performance,
            'actual_performance': actual_score,
            'context': context,
            'error': abs(combination.expected_performance - actual_score)
        })
        
        # Update synergy knowledge
        self._update_synergy_knowledge(combination, actual_score)
        
        logger.info(f"Learned from combination {combination.combination_id}: "
                   f"predicted={combination.expected_performance:.3f}, "
                   f"actual={actual_score:.3f}")
    
    def _update_synergy_knowledge(self, combination: EffectCombination, actual_score: float):
        """Update synergy knowledge based on results"""
        # Update known synergies based on performance
        effects = combination.effects
        
        for i, effect1 in enumerate(effects):
            for j, effect2 in enumerate(effects[i+1:], i+1):
                effect_pair = (effect1.effect_type, effect2.effect_type)
                
                # Calculate performance contribution
                if actual_score > 0.7:
                    # Good performance, increase synergy
                    current_synergy = self.known_synergies.get(effect_pair, 0.0)
                    self.known_synergies[effect_pair] = min(1.0, current_synergy + 0.1)
                elif actual_score < 0.3:
                    # Poor performance, decrease synergy
                    current_synergy = self.known_synergies.get(effect_pair, 0.0)
                    self.known_synergies[effect_pair] = max(-1.0, current_synergy - 0.1)
    
    def get_combination_insights(self, platform: str, content_type: str) -> Dict[str, Any]:
        """Get insights about effective combinations"""
        insights = {
            'platform': platform,
            'content_type': content_type,
            'most_effective_combinations': [],
            'synergy_insights': [],
            'recommendations': []
        }
        
        # Analyze historical performance
        all_performances = []
        for combo_type, performances in self.combination_performance.items():
            platform_performances = [
                p for p in performances
                if p['context'].get('platform', '').lower() == platform.lower()
            ]
            all_performances.extend(platform_performances)
        
        if all_performances:
            # Find best combinations
            best_combinations = sorted(
                all_performances,
                key=lambda x: x['actual_performance'],
                reverse=True
            )[:5]
            
            insights['most_effective_combinations'] = [
                {
                    'effects': [e.effect_type.value for e in combo['combination'].effects],
                    'performance': combo['actual_performance'],
                    'synergy_score': combo['combination'].synergy_score
                }
                for combo in best_combinations
            ]
        
        # Synergy insights
        positive_synergies = [
            f"{pair[0].value} + {pair[1].value}: {score:.2f}"
            for pair, score in self.known_synergies.items()
            if score > 0.3
        ]
        
        insights['synergy_insights'] = positive_synergies[:10]
        
        # Platform-specific recommendations
        platform_prefs = self.platform_preferences.get(platform.lower(), {})
        insights['recommendations'] = [
            f"Prefer {combo_type.value} combinations for {platform}"
            for combo_type in platform_prefs.get('preferred_types', [])
        ]
        
        return insights