"""A/B Testing Framework for Duration Optimization.

Systematic testing of duration variations with statistical analysis and
learning integration.
"""

import numpy as np
from scipy import stats
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime
import json
import uuid
from collections import defaultdict

from ..core.base_model import BaseModel
from ..learning.ab_testing import BaseABTest, TestResult


@dataclass
class DurationVariant:
    """Represents a duration variant for testing."""
    variant_id: str
    duration: float
    rationale: str
    platform: str
    modifications: Dict[str, Any]
    created_at: datetime
    
    
@dataclass
class DurationTestResult:
    """Results from duration A/B test."""
    test_id: str
    variants: List[DurationVariant]
    metrics: Dict[str, Dict[str, float]]  # variant_id -> metric -> value
    winner: Optional[str]
    confidence_level: float
    statistical_significance: bool
    insights: List[str]
    recommendations: List[str]


class VariantGenerator:
    """Generates duration variants for testing."""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
    def generate_variants(
        self,
        base_duration: float,
        video_metadata: Dict[str, Any],
        platform: str,
        num_variants: int = 3
    ) -> List[DurationVariant]:
        """Generate duration variants for testing."""
        variants = []
        
        # Always include base duration as control
        variants.append(DurationVariant(
            variant_id=f"variant_{uuid.uuid4().hex[:8]}",
            duration=base_duration,
            rationale="Control - Base predicted duration",
            platform=platform,
            modifications={},
            created_at=datetime.now()
        ))
        
        # Generate test variants based on strategy
        strategies = self._get_variation_strategies(base_duration, video_metadata, platform)
        
        for i, strategy in enumerate(strategies[:num_variants-1]):
            variant_duration = self._apply_strategy(base_duration, strategy)
            
            variants.append(DurationVariant(
                variant_id=f"variant_{uuid.uuid4().hex[:8]}",
                duration=variant_duration,
                rationale=strategy['rationale'],
                platform=platform,
                modifications=strategy['modifications'],
                created_at=datetime.now()
            ))
            
        return variants
        
    def _get_variation_strategies(
        self,
        base: float,
        metadata: Dict[str, Any],
        platform: str
    ) -> List[Dict[str, Any]]:
        """Get variation strategies based on context."""
        strategies = []
        
        # Platform-specific strategies
        if platform == 'tiktok':
            strategies.extend([
                {
                    'type': 'snap_to_15',
                    'target': 15.0,
                    'rationale': 'TikTok 15-second optimization',
                    'modifications': {'snap_to_duration': 15.0}
                },
                {
                    'type': 'snap_to_30',
                    'target': 30.0,
                    'rationale': 'TikTok 30-second optimization',
                    'modifications': {'snap_to_duration': 30.0}
                },
                {
                    'type': 'snap_to_60',
                    'target': 60.0,
                    'rationale': 'TikTok 60-second optimization',
                    'modifications': {'snap_to_duration': 60.0}
                }
            ])
        elif platform == 'youtube':
            strategies.extend([
                {
                    'type': 'shorter_engagement',
                    'factor': 0.8,
                    'rationale': 'Shorter for higher completion rate',
                    'modifications': {'duration_factor': 0.8}
                },
                {
                    'type': 'longer_detail',
                    'factor': 1.2,
                    'rationale': 'Longer for more detail and watch time',
                    'modifications': {'duration_factor': 1.2}
                },
                {
                    'type': 'optimal_10min',
                    'target': 600.0,
                    'rationale': 'YouTube 10-minute optimization',
                    'modifications': {'snap_to_duration': 600.0}
                }
            ])
            
        # Content-based strategies
        content_type = metadata.get('content_type', 'general')
        if content_type == 'tutorial':
            strategies.append({
                'type': 'add_buffer',
                'factor': 1.1,
                'rationale': 'Additional time for tutorial completeness',
                'modifications': {'buffer_factor': 1.1}
            })
        elif content_type == 'entertainment':
            strategies.append({
                'type': 'tight_edit',
                'factor': 0.9,
                'rationale': 'Tighter edit for entertainment value',
                'modifications': {'edit_factor': 0.9}
            })
            
        # Hook-based strategies
        if metadata.get('strong_hook', False):
            strategies.append({
                'type': 'quick_payoff',
                'factor': 0.85,
                'rationale': 'Quicker payoff for strong hook',
                'modifications': {'payoff_timing': 'quick'}
            })
            
        # Loop optimization
        if metadata.get('loop_compatible', False):
            strategies.append({
                'type': 'perfect_loop',
                'target': metadata.get('loop_point', base),
                'rationale': 'Optimized for perfect loop',
                'modifications': {'loop_optimization': True}
            })
            
        return strategies
        
    def _apply_strategy(self, base: float, strategy: Dict[str, Any]) -> float:
        """Apply variation strategy to base duration."""
        if 'target' in strategy:
            return strategy['target']
        elif 'factor' in strategy:
            return base * strategy['factor']
        else:
            return base


class PerformanceTracker:
    """Tracks performance metrics for duration variants."""
    
    def __init__(self):
        self.metrics_history: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.logger = logging.getLogger(__name__)
        
    def track_performance(
        self,
        variant_id: str,
        metrics: Dict[str, float],
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Track performance metrics for a variant."""
        record = {
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics,
            'metadata': metadata or {}
        }
        
        self.metrics_history[variant_id].append(record)
        
    def get_aggregated_metrics(self, variant_id: str) -> Dict[str, float]:
        """Get aggregated metrics for a variant."""
        history = self.metrics_history.get(variant_id, [])
        
        if not history:
            return {}
            
        # Aggregate metrics
        aggregated = {}
        metric_values = defaultdict(list)
        
        for record in history:
            for metric, value in record['metrics'].items():
                metric_values[metric].append(value)
                
        for metric, values in metric_values.items():
            aggregated[metric] = {
                'mean': np.mean(values),
                'std': np.std(values),
                'min': np.min(values),
                'max': np.max(values),
                'count': len(values)
            }
            
        return aggregated
        
    def calculate_statistical_significance(
        self,
        variant_a: str,
        variant_b: str,
        metric: str,
        confidence_level: float = 0.95
    ) -> Tuple[bool, float]:
        """Calculate statistical significance between variants."""
        history_a = self.metrics_history.get(variant_a, [])
        history_b = self.metrics_history.get(variant_b, [])
        
        if not history_a or not history_b:
            return False, 0.0
            
        # Extract metric values
        values_a = [r['metrics'].get(metric, 0) for r in history_a]
        values_b = [r['metrics'].get(metric, 0) for r in history_b]
        
        if len(values_a) < 2 or len(values_b) < 2:
            return False, 0.0
            
        # Perform t-test
        t_stat, p_value = stats.ttest_ind(values_a, values_b)
        
        # Check significance
        is_significant = p_value < (1 - confidence_level)
        
        return is_significant, p_value


class LearningIntegrator:
    """Integrates A/B test results into learning models."""
    
    def __init__(self):
        self.learning_history: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(__name__)
        
    def integrate_results(
        self,
        test_result: DurationTestResult,
        duration_learner: Any  # Reference to main duration learner
    ):
        """Integrate test results into learning system."""
        # Store test result
        self.learning_history.append({
            'timestamp': datetime.now().isoformat(),
            'test_id': test_result.test_id,
            'winner': test_result.winner,
            'confidence': test_result.confidence_level,
            'insights': test_result.insights
        })
        
        # Update duration learner with winning variant
        if test_result.winner and test_result.statistical_significance:
            winning_variant = next(
                (v for v in test_result.variants if v.variant_id == test_result.winner),
                None
            )
            
            if winning_variant:
                # Feed back to learner
                performance_metrics = test_result.metrics.get(test_result.winner, {})
                
                duration_learner.learn_from_performance(
                    duration=winning_variant.duration,
                    performance_metrics=performance_metrics,
                    video_features={'ab_test': True, 'variant_info': winning_variant.modifications},
                    platform=winning_variant.platform
                )
                
    def get_optimization_insights(self) -> Dict[str, Any]:
        """Get insights from A/B testing history."""
        if not self.learning_history:
            return {'total_tests': 0, 'insights': []}
            
        insights = {
            'total_tests': len(self.learning_history),
            'successful_tests': sum(1 for t in self.learning_history if t['winner']),
            'average_confidence': np.mean([t['confidence'] for t in self.learning_history]),
            'common_winners': self._analyze_common_patterns(),
            'platform_insights': self._analyze_by_platform()
        }
        
        return insights
        
    def _analyze_common_patterns(self) -> List[str]:
        """Analyze common patterns in winning variants."""
        patterns = []
        
        # Analyze modifications in winning variants
        modifications_count = defaultdict(int)
        for test in self.learning_history:
            if test['winner']:
                # Count modification types
                for insight in test['insights']:
                    if 'shorter' in insight.lower():
                        modifications_count['shorter'] += 1
                    elif 'longer' in insight.lower():
                        modifications_count['longer'] += 1
                    elif 'loop' in insight.lower():
                        modifications_count['loop'] += 1
                        
        # Report common patterns
        for mod, count in modifications_count.items():
            if count > len(self.learning_history) * 0.3:  # 30% of tests
                patterns.append(f"{mod} variants win {count/len(self.learning_history)*100:.0f}% of the time")
                
        return patterns
        
    def _analyze_by_platform(self) -> Dict[str, List[str]]:
        """Analyze insights by platform."""
        # This would analyze platform-specific patterns
        return {}


class OptimizationCycleManager:
    """Manages iterative optimization cycles."""
    
    def __init__(self):
        self.cycles: List[Dict[str, Any]] = []
        self.current_cycle: Optional[Dict[str, Any]] = None
        self.logger = logging.getLogger(__name__)
        
    def start_cycle(self, video_id: str, initial_duration: float) -> str:
        """Start a new optimization cycle."""
        cycle_id = f"cycle_{uuid.uuid4().hex[:8]}"
        
        self.current_cycle = {
            'cycle_id': cycle_id,
            'video_id': video_id,
            'start_time': datetime.now(),
            'initial_duration': initial_duration,
            'iterations': [],
            'status': 'active'
        }
        
        self.cycles.append(self.current_cycle)
        return cycle_id
        
    def add_iteration(
        self,
        test_result: DurationTestResult,
        next_action: str
    ):
        """Add iteration to current cycle."""
        if not self.current_cycle:
            return
            
        iteration = {
            'iteration_number': len(self.current_cycle['iterations']) + 1,
            'test_id': test_result.test_id,
            'winner': test_result.winner,
            'improvement': self._calculate_improvement(test_result),
            'next_action': next_action,
            'timestamp': datetime.now().isoformat()
        }
        
        self.current_cycle['iterations'].append(iteration)
        
    def should_continue_optimization(self) -> bool:
        """Determine if optimization should continue."""
        if not self.current_cycle:
            return False
            
        iterations = self.current_cycle['iterations']
        
        # Stop conditions
        if len(iterations) >= 5:  # Max 5 iterations
            return False
            
        if len(iterations) >= 2:
            # Check if improvements are diminishing
            recent_improvements = [it['improvement'] for it in iterations[-2:]]
            if all(imp < 0.05 for imp in recent_improvements):  # Less than 5% improvement
                return False
                
        return True
        
    def complete_cycle(self) -> Dict[str, Any]:
        """Complete current optimization cycle."""
        if not self.current_cycle:
            return {}
            
        self.current_cycle['end_time'] = datetime.now()
        self.current_cycle['status'] = 'completed'
        
        # Calculate overall improvement
        if self.current_cycle['iterations']:
            final_iteration = self.current_cycle['iterations'][-1]
            self.current_cycle['total_improvement'] = final_iteration['improvement']
            
        cycle_summary = self.current_cycle.copy()
        self.current_cycle = None
        
        return cycle_summary
        
    def _calculate_improvement(self, test_result: DurationTestResult) -> float:
        """Calculate improvement from test result."""
        if not test_result.winner or not test_result.metrics:
            return 0.0
            
        # Compare winner metrics to control
        control_variant = test_result.variants[0]  # First variant is control
        winner_metrics = test_result.metrics.get(test_result.winner, {})
        control_metrics = test_result.metrics.get(control_variant.variant_id, {})
        
        if not winner_metrics or not control_metrics:
            return 0.0
            
        # Calculate average improvement across key metrics
        improvements = []
        for metric in ['completion_rate', 'engagement_score', 'virality_score']:
            if metric in winner_metrics and metric in control_metrics:
                control_val = control_metrics[metric]
                winner_val = winner_metrics[metric]
                if control_val > 0:
                    improvement = (winner_val - control_val) / control_val
                    improvements.append(improvement)
                    
        return np.mean(improvements) if improvements else 0.0


class BestPracticeEvolver:
    """Evolves best practices based on test results."""
    
    def __init__(self):
        self.best_practices: Dict[str, Dict[str, Any]] = {}
        self.practice_history: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(__name__)
        
    def update_best_practices(self, test_result: DurationTestResult):
        """Update best practices based on test results."""
        if not test_result.winner or not test_result.statistical_significance:
            return
            
        # Find winning variant
        winning_variant = next(
            (v for v in test_result.variants if v.variant_id == test_result.winner),
            None
        )
        
        if not winning_variant:
            return
            
        # Create practice key
        practice_key = f"{winning_variant.platform}_{winning_variant.modifications.get('type', 'general')}"
        
        # Update or create best practice
        if practice_key not in self.best_practices:
            self.best_practices[practice_key] = {
                'platform': winning_variant.platform,
                'modification_type': winning_variant.modifications,
                'recommended_duration': winning_variant.duration,
                'success_count': 0,
                'average_improvement': 0.0,
                'last_updated': datetime.now()
            }
            
        practice = self.best_practices[practice_key]
        practice['success_count'] += 1
        practice['last_updated'] = datetime.now()
        
        # Update recommended duration with weighted average
        weight = 0.3  # Weight for new result
        practice['recommended_duration'] = (
            (1 - weight) * practice['recommended_duration'] +
            weight * winning_variant.duration
        )
        
        # Record history
        self.practice_history.append({
            'timestamp': datetime.now().isoformat(),
            'practice_key': practice_key,
            'test_id': test_result.test_id,
            'variant': winning_variant
        })
        
    def get_recommendation(
        self,
        platform: str,
        video_metadata: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Get best practice recommendation."""
        # Find relevant practices
        relevant_practices = [
            (key, practice) for key, practice in self.best_practices.items()
            if practice['platform'] == platform
        ]
        
        if not relevant_practices:
            return None
            
        # Sort by success count and recency
        relevant_practices.sort(
            key=lambda x: (x[1]['success_count'], x[1]['last_updated']),
            reverse=True
        )
        
        # Return top recommendation
        best_key, best_practice = relevant_practices[0]
        
        return {
            'recommended_duration': best_practice['recommended_duration'],
            'confidence': min(best_practice['success_count'] / 10, 1.0),
            'rationale': f"Based on {best_practice['success_count']} successful tests",
            'modification_type': best_practice['modification_type']
        }


class DurationABTestingFramework:
    """Main A/B testing framework for duration optimization."""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.variant_generator = VariantGenerator(config)
        self.performance_tracker = PerformanceTracker()
        self.learning_integrator = LearningIntegrator()
        self.cycle_manager = OptimizationCycleManager()
        self.best_practice_evolver = BestPracticeEvolver()
        
        # Active tests
        self.active_tests: Dict[str, Dict[str, Any]] = {}
        
    def create_test(
        self,
        video_id: str,
        base_duration: float,
        video_metadata: Dict[str, Any],
        target_platforms: List[str],
        num_variants: int = 3
    ) -> Tuple[str, List[DurationVariant]]:
        """Create a new A/B test."""
        test_id = f"test_{uuid.uuid4().hex[:8]}"
        
        # Generate variants for primary platform
        primary_platform = target_platforms[0] if target_platforms else 'youtube'
        variants = self.variant_generator.generate_variants(
            base_duration, video_metadata, primary_platform, num_variants
        )
        
        # Store test info
        self.active_tests[test_id] = {
            'test_id': test_id,
            'video_id': video_id,
            'variants': variants,
            'platforms': target_platforms,
            'created_at': datetime.now(),
            'status': 'active'
        }
        
        return test_id, variants
        
    def record_performance(
        self,
        test_id: str,
        variant_id: str,
        performance_metrics: Dict[str, float]
    ):
        """Record performance metrics for a variant."""
        if test_id not in self.active_tests:
            self.logger.warning(f"Test {test_id} not found")
            return
            
        self.performance_tracker.track_performance(
            variant_id, performance_metrics
        )
        
    def analyze_test(
        self,
        test_id: str,
        confidence_level: float = 0.95
    ) -> DurationTestResult:
        """Analyze test results and determine winner."""
        if test_id not in self.active_tests:
            raise ValueError(f"Test {test_id} not found")
            
        test_info = self.active_tests[test_id]
        variants = test_info['variants']
        
        # Get metrics for all variants
        all_metrics = {}
        for variant in variants:
            all_metrics[variant.variant_id] = self.performance_tracker.get_aggregated_metrics(
                variant.variant_id
            )
            
        # Determine winner based on key metrics
        winner, significance = self._determine_winner(
            variants, all_metrics, confidence_level
        )
        
        # Generate insights
        insights = self._generate_insights(variants, all_metrics, winner)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            variants, all_metrics, winner, test_info['platforms']
        )
        
        result = DurationTestResult(
            test_id=test_id,
            variants=variants,
            metrics=all_metrics,
            winner=winner,
            confidence_level=confidence_level,
            statistical_significance=significance,
            insights=insights,
            recommendations=recommendations
        )
        
        # Update best practices
        self.best_practice_evolver.update_best_practices(result)
        
        return result
        
    def complete_test(
        self,
        test_id: str,
        duration_learner: Any
    ) -> Dict[str, Any]:
        """Complete test and integrate learnings."""
        # Analyze final results
        result = self.analyze_test(test_id)
        
        # Integrate with learning system
        self.learning_integrator.integrate_results(result, duration_learner)
        
        # Mark test as completed
        if test_id in self.active_tests:
            self.active_tests[test_id]['status'] = 'completed'
            self.active_tests[test_id]['completed_at'] = datetime.now()
            
        return {
            'test_id': test_id,
            'winner': result.winner,
            'insights': result.insights,
            'recommendations': result.recommendations
        }
        
    def _determine_winner(
        self,
        variants: List[DurationVariant],
        metrics: Dict[str, Dict[str, Any]],
        confidence_level: float
    ) -> Tuple[Optional[str], bool]:
        """Determine winning variant."""
        if len(variants) < 2:
            return None, False
            
        # Score each variant
        scores = {}
        for variant in variants:
            variant_metrics = metrics.get(variant.variant_id, {})
            
            # Calculate composite score
            score = 0.0
            weights = {
                'completion_rate': 0.3,
                'engagement_score': 0.3,
                'virality_score': 0.2,
                'retention_rate': 0.2
            }
            
            for metric, weight in weights.items():
                if metric in variant_metrics and 'mean' in variant_metrics[metric]:
                    score += variant_metrics[metric]['mean'] * weight
                    
            scores[variant.variant_id] = score
            
        # Find best performer
        if not scores:
            return None, False
            
        best_variant = max(scores, key=scores.get)
        control_variant = variants[0].variant_id
        
        # Check statistical significance against control
        is_significant = False
        if best_variant != control_variant:
            for metric in ['completion_rate', 'engagement_score']:
                sig, p_value = self.performance_tracker.calculate_statistical_significance(
                    control_variant, best_variant, metric, confidence_level
                )
                if sig:
                    is_significant = True
                    break
                    
        return best_variant if is_significant else None, is_significant
        
    def _generate_insights(
        self,
        variants: List[DurationVariant],
        metrics: Dict[str, Dict[str, Any]],
        winner: Optional[str]
    ) -> List[str]:
        """Generate insights from test results."""
        insights = []
        
        if not winner:
            insights.append("No statistically significant winner found")
            return insights
            
        # Find winning variant
        winning_variant = next((v for v in variants if v.variant_id == winner), None)
        control_variant = variants[0]
        
        if winning_variant and winning_variant != control_variant:
            # Duration comparison
            duration_diff = winning_variant.duration - control_variant.duration
            if duration_diff > 0:
                insights.append(
                    f"Longer duration ({winning_variant.duration:.0f}s) performed better than control ({control_variant.duration:.0f}s)"
                )
            else:
                insights.append(
                    f"Shorter duration ({winning_variant.duration:.0f}s) performed better than control ({control_variant.duration:.0f}s)"
                )
                
            # Modification insights
            if winning_variant.modifications:
                insights.append(f"Winning strategy: {winning_variant.rationale}")
                
        # Metric insights
        if winner in metrics:
            winner_metrics = metrics[winner]
            for metric, values in winner_metrics.items():
                if 'mean' in values and values['mean'] > 0.8:
                    insights.append(f"High {metric}: {values['mean']:.2f}")
                    
        return insights
        
    def _generate_recommendations(
        self,
        variants: List[DurationVariant],
        metrics: Dict[str, Dict[str, Any]],
        winner: Optional[str],
        platforms: List[str]
    ) -> List[str]:
        """Generate recommendations from test results."""
        recommendations = []
        
        if winner:
            winning_variant = next((v for v in variants if v.variant_id == winner), None)
            if winning_variant:
                recommendations.append(
                    f"Use {winning_variant.duration:.0f}s duration for {winning_variant.platform}"
                )
                
                # Platform-specific recommendations
                for platform in platforms:
                    if platform != winning_variant.platform:
                        recommendations.append(
                            f"Test similar duration optimization for {platform}"
                        )
                        
        # Best practice recommendations
        for platform in platforms:
            best_practice = self.best_practice_evolver.get_recommendation(
                platform, {}
            )
            if best_practice:
                recommendations.append(
                    f"Consider {best_practice['recommended_duration']:.0f}s for {platform} "
                    f"(confidence: {best_practice['confidence']:.0%})"
                )
                
        return recommendations
        
    def get_test_history(self) -> List[Dict[str, Any]]:
        """Get history of all tests."""
        history = []
        
        for test_id, test_info in self.active_tests.items():
            history.append({
                'test_id': test_id,
                'video_id': test_info['video_id'],
                'created_at': test_info['created_at'].isoformat(),
                'status': test_info['status'],
                'variant_count': len(test_info['variants']),
                'platforms': test_info['platforms']
            })
            
        return history