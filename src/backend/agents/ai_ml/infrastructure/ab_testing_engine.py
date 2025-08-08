"""
A/B Testing Engine for Model Performance Comparison
Provides statistical significance testing and automated experiment management
"""

import asyncio
import logging
import time
import json
import hashlib
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
from enum import Enum

# Statistical testing
try:
    from scipy import stats
    from scipy.stats import chi2_contingency, fisher_exact, mannwhitneyu, ttest_ind
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

logger = logging.getLogger(__name__)


class TestStatus(Enum):
    """Status of A/B test."""
    DRAFT = "draft"
    RUNNING = "running"
    COMPLETED = "completed"
    PAUSED = "paused"
    CANCELLED = "cancelled"


class TestResult(Enum):
    """Result of A/B test."""
    VARIANT_A_WINS = "variant_a_wins"
    VARIANT_B_WINS = "variant_b_wins"
    NO_SIGNIFICANT_DIFFERENCE = "no_significant_difference"
    INCONCLUSIVE = "inconclusive"


@dataclass
class ABTestConfig:
    """Configuration for A/B test."""
    test_id: str
    name: str
    description: str
    variant_a_model_id: str
    variant_b_model_id: str
    primary_metric: str
    secondary_metrics: List[str]
    significance_level: float = 0.05
    minimum_sample_size: int = 100
    traffic_allocation: Dict[str, float] = None  # {'A': 0.5, 'B': 0.5}
    max_duration_hours: int = 168  # 1 week default
    power_analysis: bool = True
    effect_size_threshold: float = 0.05  # 5% minimum meaningful difference
    
    def __post_init__(self):
        if self.traffic_allocation is None:
            self.traffic_allocation = {'A': 0.5, 'B': 0.5}


@dataclass
class TestObservation:
    """Single observation in an A/B test."""
    test_id: str
    variant: str  # 'A' or 'B'
    user_id: str
    timestamp: datetime
    metrics: Dict[str, float]
    metadata: Dict[str, Any] = None


class StatisticalAnalyzer:
    """Performs statistical analysis for A/B tests."""
    
    def __init__(self, significance_level: float = 0.05):
        self.significance_level = significance_level
    
    def calculate_sample_size(self, baseline_rate: float, effect_size: float,
                            alpha: float = 0.05, power: float = 0.8) -> int:
        """Calculate required sample size for A/B test."""
        if not SCIPY_AVAILABLE:
            # Simple heuristic if scipy not available
            return max(100, int(16 / (effect_size ** 2)))
        
        # For proportion tests
        if 0 < baseline_rate < 1:
            p1 = baseline_rate
            p2 = baseline_rate * (1 + effect_size)
            p2 = min(max(p2, 0.01), 0.99)  # Keep within bounds
            
            # Pooled standard error
            p_pool = (p1 + p2) / 2
            se = np.sqrt(2 * p_pool * (1 - p_pool))
            
            # Z-scores
            z_alpha = stats.norm.ppf(1 - alpha / 2)
            z_beta = stats.norm.ppf(power)
            
            # Sample size calculation
            n = ((z_alpha + z_beta) * se / (p2 - p1)) ** 2
            return int(np.ceil(n))
        
        # For continuous metrics - use Cohen's d
        cohen_d = effect_size / 2  # Convert relative effect to Cohen's d
        z_alpha = stats.norm.ppf(1 - alpha / 2)
        z_beta = stats.norm.ppf(power)
        
        n = 2 * ((z_alpha + z_beta) / cohen_d) ** 2
        return int(np.ceil(n))
    
    def perform_significance_test(self, variant_a_data: List[float], 
                                variant_b_data: List[float],
                                metric_type: str = "continuous") -> Dict[str, Any]:
        """Perform appropriate significance test based on data type."""
        if not SCIPY_AVAILABLE:
            return self._simple_significance_test(variant_a_data, variant_b_data)
        
        n_a, n_b = len(variant_a_data), len(variant_b_data)
        
        if n_a < 10 or n_b < 10:
            return {
                'test_type': 'insufficient_data',
                'p_value': 1.0,
                'significant': False,
                'warning': 'Insufficient data for reliable testing'
            }
        
        try:
            if metric_type == "binary" or all(x in [0, 1] for x in variant_a_data + variant_b_data):
                # Chi-square test for binary/categorical data
                successes_a = sum(variant_a_data)
                successes_b = sum(variant_b_data)
                failures_a = n_a - successes_a
                failures_b = n_b - successes_b
                
                # Use Fisher's exact test for small samples
                if min(successes_a, successes_b, failures_a, failures_b) < 5:
                    odds_ratio, p_value = fisher_exact([[successes_a, failures_a], 
                                                       [successes_b, failures_b]])
                    test_type = "fisher_exact"
                else:
                    chi2, p_value, _, _ = chi2_contingency([[successes_a, failures_a], 
                                                           [successes_b, failures_b]])
                    test_type = "chi_square"
                    
            else:
                # Check for normality assumption
                shapiro_a = stats.shapiro(variant_a_data[:50])  # Sample for large datasets
                shapiro_b = stats.shapiro(variant_b_data[:50])
                
                if shapiro_a.pvalue > 0.05 and shapiro_b.pvalue > 0.05:
                    # Use t-test for normal data
                    t_stat, p_value = ttest_ind(variant_a_data, variant_b_data, 
                                               equal_var=False)  # Welch's t-test
                    test_type = "welch_t_test"
                else:
                    # Use Mann-Whitney U test for non-normal data
                    u_stat, p_value = mannwhitneyu(variant_a_data, variant_b_data, 
                                                  alternative='two-sided')
                    test_type = "mann_whitney_u"
            
            # Calculate effect size
            effect_size = self._calculate_effect_size(variant_a_data, variant_b_data, test_type)
            
            return {
                'test_type': test_type,
                'p_value': float(p_value),
                'significant': p_value < self.significance_level,
                'effect_size': effect_size,
                'sample_sizes': {'A': n_a, 'B': n_b},
                'means': {
                    'A': float(np.mean(variant_a_data)),
                    'B': float(np.mean(variant_b_data))
                },
                'confidence_interval': self._calculate_confidence_interval(
                    variant_a_data, variant_b_data
                )
            }
            
        except Exception as e:
            logger.error(f"Statistical test failed: {e}")
            return {
                'test_type': 'error',
                'p_value': 1.0,
                'significant': False,
                'error': str(e)
            }
    
    def _simple_significance_test(self, variant_a_data: List[float], 
                                variant_b_data: List[float]) -> Dict[str, Any]:
        """Simple significance test without scipy."""
        n_a, n_b = len(variant_a_data), len(variant_b_data)
        
        if n_a < 10 or n_b < 10:
            return {
                'test_type': 'insufficient_data',
                'p_value': 1.0,
                'significant': False
            }
        
        mean_a = np.mean(variant_a_data)
        mean_b = np.mean(variant_b_data)
        var_a = np.var(variant_a_data, ddof=1)
        var_b = np.var(variant_b_data, ddof=1)
        
        # Simple t-test approximation
        pooled_se = np.sqrt(var_a / n_a + var_b / n_b)
        t_stat = (mean_b - mean_a) / pooled_se
        
        # Rough p-value approximation
        # For large samples, t-distribution approaches normal
        p_value = 2 * (1 - self._norm_cdf(abs(t_stat)))
        
        return {
            'test_type': 'simple_t_test',
            'p_value': p_value,
            'significant': p_value < self.significance_level,
            'effect_size': abs(mean_b - mean_a) / max(abs(mean_a), 1e-6),
            'means': {'A': mean_a, 'B': mean_b}
        }
    
    def _norm_cdf(self, x: float) -> float:
        """Approximate normal CDF."""
        # Abramowitz and Stegun approximation
        if x < 0:
            return 1 - self._norm_cdf(-x)
        
        t = 1 / (1 + 0.2316419 * x)
        y = t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + 
                                                       t * (-1.821255978 + 1.330274429 * t))))
        return 1 - y * np.exp(-x * x / 2) / np.sqrt(2 * np.pi)
    
    def _calculate_effect_size(self, data_a: List[float], data_b: List[float], 
                              test_type: str) -> float:
        """Calculate appropriate effect size metric."""
        mean_a = np.mean(data_a)
        mean_b = np.mean(data_b)
        
        if test_type in ["welch_t_test", "simple_t_test"]:
            # Cohen's d
            pooled_std = np.sqrt((np.var(data_a, ddof=1) + np.var(data_b, ddof=1)) / 2)
            return abs(mean_b - mean_a) / max(pooled_std, 1e-6)
        elif test_type in ["chi_square", "fisher_exact"]:
            # Relative difference for proportions
            return abs(mean_b - mean_a) / max(abs(mean_a), 1e-6)
        else:
            # Default relative difference
            return abs(mean_b - mean_a) / max(abs(mean_a), 1e-6)
    
    def _calculate_confidence_interval(self, data_a: List[float], data_b: List[float],
                                     confidence: float = 0.95) -> Dict[str, float]:
        """Calculate confidence interval for difference in means."""
        mean_a = np.mean(data_a)
        mean_b = np.mean(data_b)
        diff = mean_b - mean_a
        
        n_a, n_b = len(data_a), len(data_b)
        var_a = np.var(data_a, ddof=1) / n_a
        var_b = np.var(data_b, ddof=1) / n_b
        se_diff = np.sqrt(var_a + var_b)
        
        # Use t-distribution critical value (approximate for large samples)
        z_critical = 1.96  # 95% confidence
        margin = z_critical * se_diff
        
        return {
            'lower': diff - margin,
            'upper': diff + margin,
            'difference': diff
        }


class ABTestManager:
    """Manages A/B tests for model comparison."""
    
    def __init__(self, storage_path: str = "./ab_tests"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.active_tests: Dict[str, ABTestConfig] = {}
        self.test_data: Dict[str, List[TestObservation]] = {}
        self.analyzer = StatisticalAnalyzer()
        
        self._load_tests()
    
    def _load_tests(self) -> None:
        """Load existing tests from storage."""
        tests_file = self.storage_path / "active_tests.json"
        
        if tests_file.exists():
            try:
                with open(tests_file, 'r') as f:
                    tests_data = json.load(f)
                
                for test_id, test_config_data in tests_data.items():
                    # Reconstruct ABTestConfig
                    config = ABTestConfig(**test_config_data)
                    self.active_tests[test_id] = config
                
                logger.info(f"Loaded {len(self.active_tests)} active A/B tests")
                
            except Exception as e:
                logger.error(f"Failed to load A/B tests: {e}")
        
        # Load test data
        for test_id in self.active_tests:
            data_file = self.storage_path / f"{test_id}_data.json"
            if data_file.exists():
                try:
                    with open(data_file, 'r') as f:
                        observations_data = json.load(f)
                    
                    observations = []
                    for obs_data in observations_data:
                        obs = TestObservation(
                            test_id=obs_data['test_id'],
                            variant=obs_data['variant'],
                            user_id=obs_data['user_id'],
                            timestamp=datetime.fromisoformat(obs_data['timestamp']),
                            metrics=obs_data['metrics'],
                            metadata=obs_data.get('metadata', {})
                        )
                        observations.append(obs)
                    
                    self.test_data[test_id] = observations
                    
                except Exception as e:
                    logger.error(f"Failed to load test data for {test_id}: {e}")
    
    def _save_tests(self) -> None:
        """Save tests to storage."""
        # Save active tests configuration
        tests_data = {}
        for test_id, config in self.active_tests.items():
            tests_data[test_id] = {
                'test_id': config.test_id,
                'name': config.name,
                'description': config.description,
                'variant_a_model_id': config.variant_a_model_id,
                'variant_b_model_id': config.variant_b_model_id,
                'primary_metric': config.primary_metric,
                'secondary_metrics': config.secondary_metrics,
                'significance_level': config.significance_level,
                'minimum_sample_size': config.minimum_sample_size,
                'traffic_allocation': config.traffic_allocation,
                'max_duration_hours': config.max_duration_hours,
                'power_analysis': config.power_analysis,
                'effect_size_threshold': config.effect_size_threshold
            }
        
        tests_file = self.storage_path / "active_tests.json"
        try:
            with open(tests_file, 'w') as f:
                json.dump(tests_data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save A/B tests: {e}")
    
    def _save_test_data(self, test_id: str) -> None:
        """Save test data for specific test."""
        if test_id not in self.test_data:
            return
        
        observations_data = []
        for obs in self.test_data[test_id]:
            obs_data = {
                'test_id': obs.test_id,
                'variant': obs.variant,
                'user_id': obs.user_id,
                'timestamp': obs.timestamp.isoformat(),
                'metrics': obs.metrics,
                'metadata': obs.metadata or {}
            }
            observations_data.append(obs_data)
        
        data_file = self.storage_path / f"{test_id}_data.json"
        try:
            with open(data_file, 'w') as f:
                json.dump(observations_data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save test data for {test_id}: {e}")
    
    async def create_ab_test(self, config: ABTestConfig) -> Dict[str, Any]:
        """Create a new A/B test."""
        if config.test_id in self.active_tests:
            return {
                'success': False,
                'error': f'Test {config.test_id} already exists'
            }
        
        # Validate configuration
        if config.variant_a_model_id == config.variant_b_model_id:
            return {
                'success': False,
                'error': 'Variant models must be different'
            }
        
        if sum(config.traffic_allocation.values()) != 1.0:
            return {
                'success': False,
                'error': 'Traffic allocation must sum to 1.0'
            }
        
        # Power analysis if requested
        power_analysis_result = None
        if config.power_analysis:
            # Estimate baseline conversion rate (simplified)
            baseline_rate = 0.1  # Default assumption
            required_sample_size = self.analyzer.calculate_sample_size(
                baseline_rate=baseline_rate,
                effect_size=config.effect_size_threshold,
                alpha=config.significance_level
            )
            
            power_analysis_result = {
                'estimated_baseline': baseline_rate,
                'required_sample_size_per_variant': required_sample_size,
                'estimated_test_duration_days': required_sample_size / (100 * min(config.traffic_allocation.values())),
                'minimum_detectable_effect': config.effect_size_threshold
            }
        
        # Store test configuration
        self.active_tests[config.test_id] = config
        self.test_data[config.test_id] = []
        
        self._save_tests()
        
        logger.info(f"Created A/B test: {config.test_id}")
        
        return {
            'success': True,
            'test_id': config.test_id,
            'status': TestStatus.DRAFT.value,
            'power_analysis': power_analysis_result,
            'message': 'A/B test created successfully'
        }
    
    async def start_ab_test(self, test_id: str) -> Dict[str, Any]:
        """Start an A/B test."""
        if test_id not in self.active_tests:
            return {
                'success': False,
                'error': f'Test {test_id} not found'
            }
        
        # Mark test as running (in practice, you'd update a status field)
        logger.info(f"Started A/B test: {test_id}")
        
        return {
            'success': True,
            'test_id': test_id,
            'status': TestStatus.RUNNING.value,
            'started_at': datetime.now().isoformat()
        }
    
    async def record_observation(self, observation: TestObservation) -> Dict[str, Any]:
        """Record a single observation for an A/B test."""
        if observation.test_id not in self.active_tests:
            return {
                'success': False,
                'error': f'Test {observation.test_id} not found'
            }
        
        if observation.test_id not in self.test_data:
            self.test_data[observation.test_id] = []
        
        self.test_data[observation.test_id].append(observation)
        
        # Save periodically (every 100 observations or every hour)
        if len(self.test_data[observation.test_id]) % 100 == 0:
            self._save_test_data(observation.test_id)
        
        return {
            'success': True,
            'total_observations': len(self.test_data[observation.test_id])
        }
    
    async def assign_variant(self, test_id: str, user_id: str) -> Dict[str, Any]:
        """Assign a user to a test variant."""
        if test_id not in self.active_tests:
            return {
                'success': False,
                'error': f'Test {test_id} not found'
            }
        
        config = self.active_tests[test_id]
        
        # Simple hash-based assignment for consistency
        hash_value = int(hashlib.md5(f"{test_id}_{user_id}".encode()).hexdigest(), 16)
        assignment_value = (hash_value % 100) / 100.0
        
        # Assign based on traffic allocation
        if assignment_value < config.traffic_allocation['A']:
            variant = 'A'
            model_id = config.variant_a_model_id
        else:
            variant = 'B'
            model_id = config.variant_b_model_id
        
        return {
            'success': True,
            'test_id': test_id,
            'user_id': user_id,
            'variant': variant,
            'model_id': model_id
        }
    
    async def analyze_test_results(self, test_id: str) -> Dict[str, Any]:
        """Analyze current A/B test results."""
        if test_id not in self.active_tests or test_id not in self.test_data:
            return {
                'success': False,
                'error': f'Test {test_id} not found or has no data'
            }
        
        config = self.active_tests[test_id]
        observations = self.test_data[test_id]
        
        if len(observations) < config.minimum_sample_size:
            return {
                'success': True,
                'status': 'insufficient_data',
                'current_observations': len(observations),
                'required_observations': config.minimum_sample_size,
                'message': 'Insufficient data for analysis'
            }
        
        # Separate observations by variant
        variant_a_observations = [obs for obs in observations if obs.variant == 'A']
        variant_b_observations = [obs for obs in observations if obs.variant == 'B']
        
        if not variant_a_observations or not variant_b_observations:
            return {
                'success': True,
                'status': 'insufficient_data',
                'message': 'Need observations from both variants'
            }
        
        # Analyze primary metric
        primary_metric = config.primary_metric
        
        variant_a_values = [obs.metrics.get(primary_metric, 0) for obs in variant_a_observations
                           if primary_metric in obs.metrics]
        variant_b_values = [obs.metrics.get(primary_metric, 0) for obs in variant_b_observations  
                           if primary_metric in obs.metrics]
        
        if not variant_a_values or not variant_b_values:
            return {
                'success': False,
                'error': f'Primary metric {primary_metric} not found in observations'
            }
        
        # Perform statistical test
        primary_test_result = self.analyzer.perform_significance_test(
            variant_a_values, variant_b_values
        )
        
        # Analyze secondary metrics
        secondary_results = {}
        for metric in config.secondary_metrics:
            a_values = [obs.metrics.get(metric, 0) for obs in variant_a_observations
                       if metric in obs.metrics]
            b_values = [obs.metrics.get(metric, 0) for obs in variant_b_observations
                       if metric in obs.metrics]
            
            if a_values and b_values:
                secondary_results[metric] = self.analyzer.perform_significance_test(
                    a_values, b_values
                )
        
        # Determine test result
        if primary_test_result['significant']:
            if primary_test_result['means']['B'] > primary_test_result['means']['A']:
                test_result = TestResult.VARIANT_B_WINS.value
                winner = 'B'
            else:
                test_result = TestResult.VARIANT_A_WINS.value
                winner = 'A'
        else:
            test_result = TestResult.NO_SIGNIFICANT_DIFFERENCE.value
            winner = None
        
        # Check if effect size is practically significant
        effect_size = primary_test_result.get('effect_size', 0)
        practically_significant = effect_size >= config.effect_size_threshold
        
        # Generate recommendations
        recommendations = []
        if primary_test_result['significant'] and practically_significant:
            recommendations.append(f"Variant {winner} shows statistically and practically significant improvement")
            recommendations.append(f"Consider promoting model {config.variant_a_model_id if winner == 'A' else config.variant_b_model_id}")
        elif primary_test_result['significant'] and not practically_significant:
            recommendations.append("Statistically significant but effect size is small")
            recommendations.append("Consider longer test duration for more reliable results")
        else:
            recommendations.append("No significant difference detected")
            recommendations.append("Continue testing or investigate test setup")
        
        return {
            'success': True,
            'test_id': test_id,
            'test_result': test_result,
            'winner': winner,
            'primary_metric_analysis': primary_test_result,
            'secondary_metrics_analysis': secondary_results,
            'sample_sizes': {
                'A': len(variant_a_observations),
                'B': len(variant_b_observations)
            },
            'effect_size_threshold': config.effect_size_threshold,
            'practically_significant': practically_significant,
            'recommendations': recommendations,
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    async def get_test_status(self, test_id: str) -> Dict[str, Any]:
        """Get current status of an A/B test."""
        if test_id not in self.active_tests:
            return {
                'success': False,
                'error': f'Test {test_id} not found'
            }
        
        config = self.active_tests[test_id]
        observations = self.test_data.get(test_id, [])
        
        # Calculate variant distribution
        variant_distribution = {'A': 0, 'B': 0}
        for obs in observations:
            if obs.variant in variant_distribution:
                variant_distribution[obs.variant] += 1
        
        # Estimate progress
        progress_percentage = min(100, (len(observations) / config.minimum_sample_size) * 100)
        
        return {
            'success': True,
            'test_id': test_id,
            'name': config.name,
            'total_observations': len(observations),
            'variant_distribution': variant_distribution,
            'progress_percentage': progress_percentage,
            'minimum_required_samples': config.minimum_sample_size,
            'configuration': {
                'primary_metric': config.primary_metric,
                'secondary_metrics': config.secondary_metrics,
                'significance_level': config.significance_level,
                'traffic_allocation': config.traffic_allocation
            }
        }
    
    async def list_active_tests(self) -> Dict[str, Any]:
        """List all active A/B tests."""
        tests_summary = []
        
        for test_id, config in self.active_tests.items():
            observations_count = len(self.test_data.get(test_id, []))
            progress = min(100, (observations_count / config.minimum_sample_size) * 100)
            
            tests_summary.append({
                'test_id': test_id,
                'name': config.name,
                'variant_a_model': config.variant_a_model_id,
                'variant_b_model': config.variant_b_model_id,
                'observations': observations_count,
                'progress_percentage': progress,
                'primary_metric': config.primary_metric
            })
        
        return {
            'success': True,
            'active_tests_count': len(self.active_tests),
            'tests': tests_summary
        }


# Global A/B testing manager instance
ab_test_manager: Optional[ABTestManager] = None

def get_ab_test_manager() -> ABTestManager:
    """Get global A/B testing manager instance."""
    global ab_test_manager
    if ab_test_manager is None:
        ab_test_manager = ABTestManager()
    return ab_test_manager


# Integration API for other Claude instances
async def create_model_ab_test_for_claude(test_name: str, model_a_id: str, model_b_id: str,
                                        primary_metric: str, claude_instance: str,
                                        traffic_split: float = 0.5) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to create A/B tests.
    
    Args:
        test_name: Descriptive name for the test
        model_a_id: ID of the control model
        model_b_id: ID of the variant model  
        primary_metric: Primary metric to optimize for
        claude_instance: Which Claude instance is creating the test
        traffic_split: Fraction of traffic for model A (0.0 to 1.0)
    
    Returns:
        Test creation result with test ID and configuration
    """
    manager = get_ab_test_manager()
    
    test_id = f"test_{claude_instance}_{int(time.time())}_{hashlib.md5(test_name.encode()).hexdigest()[:8]}"
    
    config = ABTestConfig(
        test_id=test_id,
        name=test_name,
        description=f"A/B test for {model_a_id} vs {model_b_id} created by {claude_instance}",
        variant_a_model_id=model_a_id,
        variant_b_model_id=model_b_id,
        primary_metric=primary_metric,
        secondary_metrics=['accuracy', 'latency', 'engagement'],
        traffic_allocation={'A': traffic_split, 'B': 1.0 - traffic_split}
    )
    
    result = await manager.create_ab_test(config)
    if result['success']:
        # Auto-start the test
        await manager.start_ab_test(test_id)
        result['auto_started'] = True
    
    return result


async def record_model_performance_for_claude(test_id: str, user_id: str, 
                                            performance_metrics: Dict[str, float],
                                            claude_instance: str) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to record A/B test observations.
    
    Args:
        test_id: ID of the A/B test
        user_id: Unique user identifier
        performance_metrics: Performance metrics (accuracy, latency, etc.)
        claude_instance: Which Claude instance is recording
    
    Returns:
        Recording result and variant assignment
    """
    manager = get_ab_test_manager()
    
    # Get variant assignment
    assignment_result = await manager.assign_variant(test_id, user_id)
    
    if not assignment_result['success']:
        return assignment_result
    
    # Record observation
    observation = TestObservation(
        test_id=test_id,
        variant=assignment_result['variant'],
        user_id=user_id,
        timestamp=datetime.now(),
        metrics=performance_metrics,
        metadata={'claude_instance': claude_instance}
    )
    
    record_result = await manager.record_observation(observation)
    
    if record_result['success']:
        record_result.update({
            'assigned_variant': assignment_result['variant'],
            'model_id': assignment_result['model_id']
        })
    
    return record_result


async def get_ab_test_winner_for_claude(test_id: str) -> Dict[str, Any]:
    """
    Simplified API for other Claude instances to check A/B test results.
    
    Args:
        test_id: ID of the A/B test
    
    Returns:
        Test results with winner information and statistical significance
    """
    manager = get_ab_test_manager()
    
    analysis_result = await manager.analyze_test_results(test_id)
    
    if analysis_result['success']:
        # Simplify the response for easier integration
        simplified_result = {
            'test_complete': analysis_result.get('test_result') != 'insufficient_data',
            'winner_variant': analysis_result.get('winner'),
            'statistically_significant': analysis_result.get('primary_metric_analysis', {}).get('significant', False),
            'p_value': analysis_result.get('primary_metric_analysis', {}).get('p_value'),
            'effect_size': analysis_result.get('primary_metric_analysis', {}).get('effect_size'),
            'recommendations': analysis_result.get('recommendations', [])
        }
        analysis_result['simplified_result'] = simplified_result
    
    return analysis_result


if __name__ == "__main__":
    # Test the A/B testing system
    import asyncio
    
    async def test_ab_testing():
        manager = ABTestManager()
        
        # Create test configuration
        config = ABTestConfig(
            test_id="test_model_comparison",
            name="Caption Generator A vs B",
            description="Testing new caption generation model",
            variant_a_model_id="caption_gen_v1",
            variant_b_model_id="caption_gen_v2",
            primary_metric="engagement_rate",
            secondary_metrics=["click_through_rate", "watch_time"]
        )
        
        # Create and start test
        result = await manager.create_ab_test(config)
        print(f"Created test: {result}")
        
        if result['success']:
            await manager.start_ab_test(config.test_id)
            
            # Simulate some observations
            for i in range(50):
                user_id = f"user_{i}"
                assignment = await manager.assign_variant(config.test_id, user_id)
                
                if assignment['success']:
                    # Simulate performance metrics
                    engagement_rate = 0.15 if assignment['variant'] == 'A' else 0.18
                    engagement_rate += np.random.normal(0, 0.02)  # Add noise
                    
                    observation = TestObservation(
                        test_id=config.test_id,
                        variant=assignment['variant'],
                        user_id=user_id,
                        timestamp=datetime.now(),
                        metrics={
                            "engagement_rate": max(0, engagement_rate),
                            "click_through_rate": np.random.uniform(0.02, 0.08)
                        }
                    )
                    
                    await manager.record_observation(observation)
            
            # Analyze results
            analysis = await manager.analyze_test_results(config.test_id)
            print(f"Analysis results: {analysis}")
    
    asyncio.run(test_ab_testing())