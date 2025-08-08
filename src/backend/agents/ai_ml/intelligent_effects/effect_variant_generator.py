"""
Effect Variant Generator
=======================

Generates intelligent variations of video effects for A/B testing and optimization.
Creates parameter combinations that are likely to improve engagement.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
from itertools import product
from dataclasses import dataclass
from enum import Enum
import logging
from collections import defaultdict

from .effect_engagement_mapper import EffectType, EffectApplication, EngagementMetrics

logger = logging.getLogger(__name__)


class VariantGenerationStrategy(Enum):
    """Strategies for generating effect variants"""
    RANDOM = "random"
    GRID_SEARCH = "grid_search"
    GENETIC = "genetic"
    GRADIENT_BASED = "gradient_based"
    BAYESIAN = "bayesian"
    SMART_SAMPLING = "smart_sampling"


@dataclass
class EffectVariant:
    """Represents a variant of an effect with specific parameters"""
    variant_id: str
    base_effect: EffectApplication
    parameters: Dict[str, Any]
    expected_performance: float
    generation_strategy: VariantGenerationStrategy
    confidence_score: float
    novelty_score: float


@dataclass
class VariantGenerationConfig:
    """Configuration for variant generation"""
    max_variants: int = 10
    strategy: VariantGenerationStrategy = VariantGenerationStrategy.SMART_SAMPLING
    parameter_bounds: Dict[str, Tuple[float, float]] = None
    exploration_rate: float = 0.3
    novelty_weight: float = 0.2
    performance_weight: float = 0.8


class EffectVariantGenerator:
    """Generates intelligent variations of video effects"""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize effect variant generator.
        
        Args:
            model_path: Path to pre-trained model
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Parameter bounds for different effect types
        self.parameter_bounds = {
            EffectType.COLOR_FILTER: {
                'intensity': (0.1, 1.0),
                'hue_shift': (-0.5, 0.5),
                'saturation_mult': (0.5, 2.0),
                'warmth': (-0.3, 0.3)
            },
            EffectType.BRIGHTNESS: {
                'intensity': (0.1, 0.9),
                'gamma': (0.5, 2.0),
                'contrast_boost': (0.0, 0.5)
            },
            EffectType.CONTRAST: {
                'intensity': (0.1, 1.0),
                'mid_point': (0.3, 0.7),
                'highlight_protection': (0.0, 0.5)
            },
            EffectType.BLUR: {
                'intensity': (0.1, 0.8),
                'kernel_size': (3, 15),
                'edge_preservation': (0.0, 1.0)
            },
            EffectType.SHARPEN: {
                'intensity': (0.1, 1.0),
                'radius': (0.5, 3.0),
                'threshold': (0.0, 0.3)
            },
            EffectType.ZOOM: {
                'intensity': (0.1, 0.8),
                'center_x': (0.2, 0.8),
                'center_y': (0.2, 0.8),
                'ease_type': ('linear', 'ease_in', 'ease_out', 'ease_in_out')
            },
            EffectType.TRANSITION: {
                'intensity': (0.3, 1.0),
                'duration': (0.2, 2.0),
                'ease_curve': ('linear', 'cubic', 'bounce', 'elastic')
            },
            EffectType.SLOW_MOTION: {
                'intensity': (0.3, 1.0),
                'speed_factor': (0.25, 0.75),
                'smooth_transitions': (0.0, 1.0)
            },
            EffectType.SPEED_UP: {
                'intensity': (0.2, 1.0),
                'speed_factor': (1.25, 4.0),
                'frame_blending': (0.0, 1.0)
            }
        }
        
        # Historical performance data
        self.performance_history = defaultdict(list)
        self.variant_history = defaultdict(list)
        
        # Generate variant ID counter
        self.variant_counter = 0
        
        logger.info("Effect variant generator initialized")
    
    def generate_variants(self, base_effect: EffectApplication,
                         context: Dict[str, Any],
                         config: VariantGenerationConfig) -> List[EffectVariant]:
        """
        Generate variants of a base effect.
        
        Args:
            base_effect: Base effect to generate variants from
            context: Context information (platform, content type, etc.)
            config: Generation configuration
            
        Returns:
            List of generated variants
        """
        logger.info(f"Generating {config.max_variants} variants for {base_effect.effect_type.value}")
        
        # Select generation strategy
        if config.strategy == VariantGenerationStrategy.SMART_SAMPLING:
            variants = self._smart_sampling_generation(base_effect, context, config)
        elif config.strategy == VariantGenerationStrategy.GRID_SEARCH:
            variants = self._grid_search_generation(base_effect, context, config)
        elif config.strategy == VariantGenerationStrategy.RANDOM:
            variants = self._random_generation(base_effect, context, config)
        elif config.strategy == VariantGenerationStrategy.GENETIC:
            variants = self._genetic_generation(base_effect, context, config)
        else:
            # Default to smart sampling
            variants = self._smart_sampling_generation(base_effect, context, config)
        
        # Sort by expected performance
        variants.sort(key=lambda v: v.expected_performance, reverse=True)
        
        # Store variants for learning
        self._store_variants(base_effect, variants)
        
        return variants[:config.max_variants]
    
    def _smart_sampling_generation(self, base_effect: EffectApplication,
                                 context: Dict[str, Any],
                                 config: VariantGenerationConfig) -> List[EffectVariant]:
        """Generate variants using smart sampling strategy"""
        variants = []
        
        # Get parameter bounds for this effect type
        bounds = self.parameter_bounds.get(base_effect.effect_type, {})
        if not bounds:
            logger.warning(f"No parameter bounds defined for {base_effect.effect_type}")
            return self._random_generation(base_effect, context, config)
        
        # Generate base parameter combinations
        param_combinations = self._generate_smart_combinations(bounds, config.max_variants * 2)
        
        # Evaluate each combination
        for i, params in enumerate(param_combinations):
            if len(variants) >= config.max_variants:
                break
            
            # Create variant
            variant = self._create_variant(base_effect, params, context, config.strategy)
            
            # Skip if too similar to existing variants
            if not self._is_sufficiently_different(variant, variants):
                continue
            
            variants.append(variant)
        
        return variants
    
    def _generate_smart_combinations(self, bounds: Dict[str, Any], num_combinations: int) -> List[Dict[str, Any]]:
        """Generate smart parameter combinations"""
        combinations = []
        
        # Generate strategic points
        for i in range(num_combinations):
            params = {}
            
            for param_name, param_bounds in bounds.items():
                if isinstance(param_bounds, tuple) and len(param_bounds) == 2:
                    min_val, max_val = param_bounds
                    
                    if isinstance(min_val, (int, float)) and isinstance(max_val, (int, float)):
                        # Generate values with strategic distribution
                        if i < num_combinations // 3:
                            # Low values
                            value = np.random.uniform(min_val, min_val + (max_val - min_val) * 0.4)
                        elif i < 2 * num_combinations // 3:
                            # Medium values
                            value = np.random.uniform(min_val + (max_val - min_val) * 0.3, 
                                                    min_val + (max_val - min_val) * 0.7)
                        else:
                            # High values
                            value = np.random.uniform(min_val + (max_val - min_val) * 0.6, max_val)
                        
                        params[param_name] = value
                    else:
                        # Handle non-numeric bounds (e.g., string choices)
                        if hasattr(param_bounds, '__iter__') and not isinstance(param_bounds, str):
                            params[param_name] = np.random.choice(list(param_bounds))
                        else:
                            params[param_name] = param_bounds
            
            combinations.append(params)
        
        return combinations
    
    def _grid_search_generation(self, base_effect: EffectApplication,
                              context: Dict[str, Any],
                              config: VariantGenerationConfig) -> List[EffectVariant]:
        """Generate variants using grid search strategy"""
        variants = []
        bounds = self.parameter_bounds.get(base_effect.effect_type, {})
        
        if not bounds:
            return self._random_generation(base_effect, context, config)
        
        # Create grid points for each parameter
        param_grids = {}
        for param_name, param_bounds in bounds.items():
            if isinstance(param_bounds, tuple) and len(param_bounds) == 2:
                min_val, max_val = param_bounds
                if isinstance(min_val, (int, float)) and isinstance(max_val, (int, float)):
                    # Create 3-4 grid points per parameter
                    num_points = min(4, max(2, int(np.sqrt(config.max_variants))))
                    param_grids[param_name] = np.linspace(min_val, max_val, num_points)
                else:
                    param_grids[param_name] = [min_val, max_val] if hasattr(param_bounds, '__iter__') else [param_bounds]
        
        # Generate all combinations
        param_names = list(param_grids.keys())
        param_values = list(param_grids.values())
        
        for combination in product(*param_values):
            if len(variants) >= config.max_variants:
                break
            
            params = dict(zip(param_names, combination))
            variant = self._create_variant(base_effect, params, context, config.strategy)
            variants.append(variant)
        
        return variants
    
    def _random_generation(self, base_effect: EffectApplication,
                         context: Dict[str, Any],
                         config: VariantGenerationConfig) -> List[EffectVariant]:
        """Generate variants using random sampling"""
        variants = []
        bounds = self.parameter_bounds.get(base_effect.effect_type, {})
        
        for i in range(config.max_variants):
            params = {}
            
            for param_name, param_bounds in bounds.items():
                if isinstance(param_bounds, tuple) and len(param_bounds) == 2:
                    min_val, max_val = param_bounds
                    if isinstance(min_val, (int, float)) and isinstance(max_val, (int, float)):
                        params[param_name] = np.random.uniform(min_val, max_val)
                    else:
                        if hasattr(param_bounds, '__iter__') and not isinstance(param_bounds, str):
                            params[param_name] = np.random.choice(list(param_bounds))
                        else:
                            params[param_name] = param_bounds
            
            variant = self._create_variant(base_effect, params, context, config.strategy)
            variants.append(variant)
        
        return variants
    
    def _genetic_generation(self, base_effect: EffectApplication,
                          context: Dict[str, Any],
                          config: VariantGenerationConfig) -> List[EffectVariant]:
        """Generate variants using genetic algorithm approach"""
        # Start with random population
        population_size = config.max_variants * 2
        population = self._random_generation(base_effect, context, 
                                           VariantGenerationConfig(max_variants=population_size))
        
        # Evolve population
        for generation in range(3):  # 3 generations
            # Select top performers
            population.sort(key=lambda v: v.expected_performance, reverse=True)
            elite = population[:config.max_variants // 2]
            
            # Generate offspring
            offspring = []
            while len(offspring) < config.max_variants:
                # Select parents
                parent1, parent2 = np.random.choice(elite, 2, replace=False)
                
                # Create offspring through crossover
                child_params = self._crossover_parameters(parent1.parameters, parent2.parameters)
                
                # Mutate
                child_params = self._mutate_parameters(child_params, base_effect.effect_type, 0.1)
                
                # Create variant
                child = self._create_variant(base_effect, child_params, context, config.strategy)
                offspring.append(child)
            
            population = elite + offspring
        
        # Return best variants
        population.sort(key=lambda v: v.expected_performance, reverse=True)
        return population[:config.max_variants]
    
    def _crossover_parameters(self, params1: Dict[str, Any], params2: Dict[str, Any]) -> Dict[str, Any]:
        """Create offspring parameters through crossover"""
        offspring = {}
        
        for param_name in params1.keys():
            if param_name in params2:
                # Random crossover
                if np.random.random() < 0.5:
                    offspring[param_name] = params1[param_name]
                else:
                    offspring[param_name] = params2[param_name]
                
                # Blend crossover for numeric parameters
                if isinstance(params1[param_name], (int, float)) and isinstance(params2[param_name], (int, float)):
                    alpha = np.random.uniform(0.2, 0.8)
                    offspring[param_name] = alpha * params1[param_name] + (1 - alpha) * params2[param_name]
        
        return offspring
    
    def _mutate_parameters(self, params: Dict[str, Any], effect_type: EffectType, mutation_rate: float) -> Dict[str, Any]:
        """Mutate parameters"""
        bounds = self.parameter_bounds.get(effect_type, {})
        
        for param_name, value in params.items():
            if np.random.random() < mutation_rate:
                if param_name in bounds:
                    param_bounds = bounds[param_name]
                    if isinstance(param_bounds, tuple) and len(param_bounds) == 2:
                        min_val, max_val = param_bounds
                        if isinstance(min_val, (int, float)) and isinstance(max_val, (int, float)):
                            # Gaussian mutation
                            mutation = np.random.normal(0, (max_val - min_val) * 0.1)
                            params[param_name] = np.clip(value + mutation, min_val, max_val)
        
        return params
    
    def _create_variant(self, base_effect: EffectApplication, parameters: Dict[str, Any],
                       context: Dict[str, Any], strategy: VariantGenerationStrategy) -> EffectVariant:
        """Create a variant with performance prediction"""
        self.variant_counter += 1
        variant_id = f"variant_{self.variant_counter:04d}"
        
        # Predict performance
        expected_performance = self._predict_variant_performance(base_effect, parameters, context)
        
        # Calculate confidence and novelty
        confidence = self._calculate_confidence(base_effect, parameters, context)
        novelty = self._calculate_novelty(base_effect, parameters)
        
        return EffectVariant(
            variant_id=variant_id,
            base_effect=base_effect,
            parameters=parameters,
            expected_performance=expected_performance,
            generation_strategy=strategy,
            confidence_score=confidence,
            novelty_score=novelty
        )
    
    def _predict_variant_performance(self, base_effect: EffectApplication,
                                   parameters: Dict[str, Any], context: Dict[str, Any]) -> float:
        """Predict performance of a variant"""
        # Base performance prediction using heuristics
        base_score = 0.5
        
        # Platform adjustments
        platform = context.get('platform', '').lower()
        
        # Intensity-based adjustments
        intensity = parameters.get('intensity', base_effect.intensity)
        
        if platform == 'tiktok':
            # TikTok prefers higher intensity
            if intensity > 0.7:
                base_score += 0.15
            elif intensity < 0.4:
                base_score -= 0.1
        elif platform == 'youtube':
            # YouTube prefers moderate intensity
            if 0.4 <= intensity <= 0.7:
                base_score += 0.1
        elif platform == 'instagram':
            # Instagram aesthetic focus
            if 0.5 <= intensity <= 0.8:
                base_score += 0.12
        
        # Effect-specific adjustments
        if base_effect.effect_type == EffectType.COLOR_FILTER:
            saturation = parameters.get('saturation_mult', 1.0)
            if 0.8 <= saturation <= 1.5:
                base_score += 0.08
        elif base_effect.effect_type == EffectType.BLUR:
            if intensity < 0.5:  # Subtle blur is usually better
                base_score += 0.1
        elif base_effect.effect_type == EffectType.ZOOM:
            ease_type = parameters.get('ease_type', 'linear')
            if ease_type in ['ease_in_out', 'cubic']:
                base_score += 0.05
        
        # Content type adjustments
        content_type = context.get('content_type', '').lower()
        if content_type == 'gaming' and intensity > 0.6:
            base_score += 0.08
        elif content_type == 'tutorial' and intensity < 0.6:
            base_score += 0.12
        elif content_type == 'music' and intensity > 0.7:
            base_score += 0.15
        
        # Add some randomness for exploration
        noise = np.random.normal(0, 0.05)
        base_score += noise
        
        return np.clip(base_score, 0.0, 1.0)
    
    def _calculate_confidence(self, base_effect: EffectApplication,
                            parameters: Dict[str, Any], context: Dict[str, Any]) -> float:
        """Calculate confidence in the performance prediction"""
        # Base confidence
        confidence = 0.6
        
        # Historical data availability
        effect_key = f"{base_effect.effect_type.value}_{context.get('platform', 'unknown')}"
        history_count = len(self.performance_history.get(effect_key, []))
        
        if history_count > 20:
            confidence += 0.2
        elif history_count > 5:
            confidence += 0.1
        
        # Parameter familiarity
        intensity = parameters.get('intensity', 0.5)
        if 0.3 <= intensity <= 0.8:  # Common range
            confidence += 0.1
        
        # Platform knowledge
        platform = context.get('platform', '').lower()
        if platform in ['tiktok', 'youtube', 'instagram']:
            confidence += 0.05
        
        return min(0.95, confidence)
    
    def _calculate_novelty(self, base_effect: EffectApplication, parameters: Dict[str, Any]) -> float:
        """Calculate novelty score of the variant"""
        # Compare with historical variants
        effect_key = base_effect.effect_type.value
        historical_variants = self.variant_history.get(effect_key, [])
        
        if not historical_variants:
            return 0.8  # High novelty if no history
        
        # Calculate parameter distance from historical variants
        distances = []
        for hist_variant in historical_variants[-20:]:  # Last 20 variants
            distance = self._parameter_distance(parameters, hist_variant.parameters)
            distances.append(distance)
        
        if distances:
            avg_distance = np.mean(distances)
            # Normalize to 0-1 range
            novelty = min(1.0, avg_distance / 2.0)
        else:
            novelty = 0.5
        
        return novelty
    
    def _parameter_distance(self, params1: Dict[str, Any], params2: Dict[str, Any]) -> float:
        """Calculate distance between parameter sets"""
        distance = 0.0
        param_count = 0
        
        for param_name in params1.keys():
            if param_name in params2:
                val1, val2 = params1[param_name], params2[param_name]
                if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                    # Normalized euclidean distance
                    distance += ((val1 - val2) ** 2)
                    param_count += 1
                elif val1 != val2:
                    # Categorical difference
                    distance += 1.0
                    param_count += 1
        
        return np.sqrt(distance / max(1, param_count))
    
    def _is_sufficiently_different(self, variant: EffectVariant, existing_variants: List[EffectVariant]) -> bool:
        """Check if variant is sufficiently different from existing ones"""
        for existing in existing_variants:
            distance = self._parameter_distance(variant.parameters, existing.parameters)
            if distance < 0.1:  # Too similar
                return False
        return True
    
    def _store_variants(self, base_effect: EffectApplication, variants: List[EffectVariant]):
        """Store variants for learning"""
        effect_key = base_effect.effect_type.value
        self.variant_history[effect_key].extend(variants)
        
        # Limit history size
        if len(self.variant_history[effect_key]) > 100:
            self.variant_history[effect_key] = self.variant_history[effect_key][-100:]
    
    def learn_from_results(self, variant: EffectVariant, actual_metrics: EngagementMetrics):
        """Learn from actual performance results"""
        # Update performance history
        effect_key = f"{variant.base_effect.effect_type.value}_{variant.base_effect.platform}"
        
        actual_performance = np.mean([
            actual_metrics.retention_rate,
            actual_metrics.completion_rate,
            actual_metrics.viral_score,
            actual_metrics.platform_engagement
        ])
        
        self.performance_history[effect_key].append({
            'variant': variant,
            'predicted_performance': variant.expected_performance,
            'actual_performance': actual_performance,
            'error': abs(variant.expected_performance - actual_performance)
        })
        
        # Limit history size
        if len(self.performance_history[effect_key]) > 200:
            self.performance_history[effect_key] = self.performance_history[effect_key][-200:]
        
        logger.info(f"Learned from variant {variant.variant_id}: "
                   f"predicted={variant.expected_performance:.3f}, "
                   f"actual={actual_performance:.3f}")
    
    def get_generation_insights(self, effect_type: EffectType, platform: str) -> Dict[str, Any]:
        """Get insights about variant generation for an effect type"""
        effect_key = f"{effect_type.value}_{platform}"
        history = self.performance_history.get(effect_key, [])
        
        insights = {
            'effect_type': effect_type.value,
            'platform': platform,
            'total_variants_tested': len(history),
            'prediction_accuracy': 0.0,
            'best_parameters': {},
            'parameter_insights': {}
        }
        
        if history:
            # Calculate prediction accuracy
            errors = [entry['error'] for entry in history]
            insights['prediction_accuracy'] = 1.0 - np.mean(errors)
            
            # Find best performing variant
            best_entry = max(history, key=lambda x: x['actual_performance'])
            insights['best_parameters'] = best_entry['variant'].parameters
            
            # Parameter insights
            for param_name in self.parameter_bounds.get(effect_type, {}).keys():
                param_values = []
                performances = []
                
                for entry in history:
                    if param_name in entry['variant'].parameters:
                        param_values.append(entry['variant'].parameters[param_name])
                        performances.append(entry['actual_performance'])
                
                if param_values and len(param_values) > 3:
                    # Calculate correlation
                    try:
                        correlation = np.corrcoef(param_values, performances)[0, 1]
                        insights['parameter_insights'][param_name] = {
                            'correlation_with_performance': correlation,
                            'optimal_range': self._find_optimal_range(param_values, performances)
                        }
                    except:
                        pass
        
        return insights
    
    def _find_optimal_range(self, param_values: List[float], performances: List[float]) -> Tuple[float, float]:
        """Find optimal parameter range based on performance"""
        if len(param_values) < 3:
            return (min(param_values), max(param_values))
        
        # Sort by performance
        sorted_pairs = sorted(zip(param_values, performances), key=lambda x: x[1], reverse=True)
        
        # Take top 25% performers
        top_count = max(1, len(sorted_pairs) // 4)
        top_params = [pair[0] for pair in sorted_pairs[:top_count]]
        
        return (min(top_params), max(top_params))