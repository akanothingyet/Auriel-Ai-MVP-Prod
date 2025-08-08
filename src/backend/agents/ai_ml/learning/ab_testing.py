"""
A/B Testing Framework
=====================

Framework for comparing model performance through A/B testing.
"""

from typing import Dict, List, Any, Optional, Tuple, Callable
import numpy as np
from scipy import stats
from datetime import datetime, timedelta
from collections import defaultdict
import json
from pathlib import Path
import threading
import uuid
import hashlib
from enum import Enum

from ..core.base_model import BaseModel
from .performance_monitor import PerformanceMonitor
import logging

logger = logging.getLogger(__name__)


class TestResult:
    """Result of an A/B test."""
    
    def __init__(self, test_id: str, variant_a_score: float, variant_b_score: float, 
                 p_value: float, confidence: float, winner: str):
        self.test_id = test_id
        self.variant_a_score = variant_a_score
        self.variant_b_score = variant_b_score
        self.p_value = p_value
        self.confidence = confidence
        self.winner = winner
        self.timestamp = datetime.now()


class BaseABTest:
    """Base class for A/B testing."""
    
    def __init__(self, test_id: str, config: Dict[str, Any]):
        self.test_id = test_id
        self.config = config
        self.status = TestStatus.CREATED
        self.results = []
        self.created_at = datetime.now()
        self.started_at = None
        self.completed_at = None
    
    def start_test(self) -> None:
        """Start the A/B test."""
        self.status = TestStatus.RUNNING
        self.started_at = datetime.now()
    
    def stop_test(self) -> None:
        """Stop the A/B test."""
        self.status = TestStatus.COMPLETED
        self.completed_at = datetime.now()
    
    def add_result(self, result: TestResult) -> None:
        """Add a test result."""
        self.results.append(result)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get test summary."""
        return {
            'test_id': self.test_id,
            'status': self.status.value,
            'results_count': len(self.results),
            'created_at': self.created_at.isoformat(),
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }


class TestStatus(Enum):
    """A/B test status."""
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TrafficSplitStrategy(Enum):
    """Traffic splitting strategies."""
    RANDOM = "random"
    HASH_BASED = "hash_based"
    GRADUAL_ROLLOUT = "gradual_rollout"
    USER_BASED = "user_based"


class ABTestingFramework:
    """Manages A/B tests for model comparison."""
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize A/B testing framework.
        
        Args:
            config_path: Path to configuration
        """
        self.config_path = config_path or Path("config/ab_testing.json")
        self.config = self._load_config()
        
        # Test registry
        self.active_tests = {}
        self.test_history = []
        
        # Model registry
        self.models = {}
        
        # Performance monitor
        self.performance_monitor = PerformanceMonitor()
        
        # Test results
        self.test_results = defaultdict(lambda: {
            'variant_a': defaultdict(list),
            'variant_b': defaultdict(list),
            'metadata': defaultdict(list)
        })
        
        # Statistical calculations
        self.statistical_cache = {}
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Load saved tests
        self._load_tests()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration."""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return json.load(f)
        
        # Default configuration
        return {
            'min_sample_size': 100,
            'confidence_level': 0.95,
            'power': 0.8,
            'minimum_detectable_effect': 0.05,
            'max_test_duration_days': 30,
            'early_stopping': {
                'enabled': True,
                'check_interval_hours': 6,
                'significance_threshold': 0.001
            },
            'traffic_allocation': {
                'default_split': 0.5,
                'gradual_rollout_steps': [0.1, 0.2, 0.3, 0.4, 0.5]
            }
        }
    
    def create_test(self,
                   test_name: str,
                   model_a_name: str,
                   model_b_name: str,
                   metrics: List[str],
                   traffic_split: float = 0.5,
                   split_strategy: TrafficSplitStrategy = TrafficSplitStrategy.RANDOM,
                   metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Create a new A/B test.
        
        Args:
            test_name: Test identifier
            model_a_name: Control model name
            model_b_name: Treatment model name
            metrics: Metrics to track
            traffic_split: Fraction of traffic for variant B
            split_strategy: Traffic splitting strategy
            metadata: Additional test metadata
            
        Returns:
            Test ID
        """
        with self.lock:
            # Validate models exist
            if model_a_name not in self.models or model_b_name not in self.models:
                raise ValueError("Both models must be registered")
            
            # Generate test ID
            test_id = f"test_{uuid.uuid4().hex[:8]}"
            
            # Create test configuration
            test_config = {
                'test_id': test_id,
                'test_name': test_name,
                'model_a': model_a_name,
                'model_b': model_b_name,
                'metrics': metrics,
                'traffic_split': traffic_split,
                'split_strategy': split_strategy.value,
                'status': TestStatus.CREATED.value,
                'created_at': datetime.now().isoformat(),
                'metadata': metadata or {},
                'sample_sizes': {'variant_a': 0, 'variant_b': 0}
            }
            
            # Calculate required sample size
            test_config['required_sample_size'] = self._calculate_required_sample_size()
            
            # Store test
            self.active_tests[test_id] = test_config
            
            # Initialize performance tracking
            self.performance_monitor.register_model(f"{test_id}_variant_a")
            self.performance_monitor.register_model(f"{test_id}_variant_b")
            
            # Save tests
            self._save_tests()
            
            logger.info(
                f"Created A/B test '{test_name}' comparing "
                f"{model_a_name} vs {model_b_name}"
            )
            
            return test_id
    
    def register_model(self, model_name: str, model: BaseModel):
        """Register a model for A/B testing."""
        self.models[model_name] = model
        logger.info(f"Registered model '{model_name}' for A/B testing")
    
    def start_test(self, test_id: str) -> bool:
        """
        Start an A/B test.
        
        Args:
            test_id: Test identifier
            
        Returns:
            Success status
        """
        with self.lock:
            if test_id not in self.active_tests:
                logger.error(f"Test {test_id} not found")
                return False
            
            test = self.active_tests[test_id]
            
            if test['status'] != TestStatus.CREATED.value:
                logger.error(f"Test {test_id} cannot be started from status {test['status']}")
                return False
            
            test['status'] = TestStatus.RUNNING.value
            test['started_at'] = datetime.now().isoformat()
            
            # Initialize gradual rollout if needed
            if test['split_strategy'] == TrafficSplitStrategy.GRADUAL_ROLLOUT.value:
                test['current_rollout_step'] = 0
                test['traffic_split'] = self.config['traffic_allocation']['gradual_rollout_steps'][0]
            
            self._save_tests()
            
            logger.info(f"Started A/B test {test_id}")
            
            return True
    
    def route_request(self, test_id: str, request_id: str) -> str:
        """
        Route a request to appropriate model variant.
        
        Args:
            test_id: Test identifier
            request_id: Unique request identifier
            
        Returns:
            Model variant ('variant_a' or 'variant_b')
        """
        with self.lock:
            if test_id not in self.active_tests:
                raise ValueError(f"Test {test_id} not found")
            
            test = self.active_tests[test_id]
            
            if test['status'] != TestStatus.RUNNING.value:
                raise ValueError(f"Test {test_id} is not running")
            
            # Determine variant based on strategy
            strategy = TrafficSplitStrategy(test['split_strategy'])
            traffic_split = test['traffic_split']
            
            if strategy == TrafficSplitStrategy.RANDOM:
                variant = 'variant_b' if np.random.random() < traffic_split else 'variant_a'
            
            elif strategy == TrafficSplitStrategy.HASH_BASED:
                # Deterministic routing based on request ID
                hash_value = int(hashlib.md5(request_id.encode()).hexdigest(), 16)
                variant = 'variant_b' if (hash_value % 100) / 100 < traffic_split else 'variant_a'
            
            elif strategy == TrafficSplitStrategy.USER_BASED:
                # Similar to hash-based but typically uses user ID
                variant = 'variant_b' if hash(request_id) % 100 < traffic_split * 100 else 'variant_a'
            
            else:  # GRADUAL_ROLLOUT
                variant = 'variant_b' if np.random.random() < traffic_split else 'variant_a'
            
            # Update sample size
            test['sample_sizes'][variant] += 1
            
            return variant
    
    def record_result(self,
                     test_id: str,
                     variant: str,
                     metric_values: Dict[str, float],
                     metadata: Optional[Dict[str, Any]] = None):
        """
        Record test result.
        
        Args:
            test_id: Test identifier
            variant: Model variant used
            metric_values: Metric measurements
            metadata: Additional metadata
        """
        with self.lock:
            if test_id not in self.active_tests:
                logger.error(f"Test {test_id} not found")
                return
            
            test = self.active_tests[test_id]
            
            # Store results
            results = self.test_results[test_id]
            
            for metric, value in metric_values.items():
                if metric in test['metrics']:
                    results[variant][metric].append(value)
            
            if metadata:
                results['metadata'][variant].append({
                    'timestamp': datetime.now().isoformat(),
                    'data': metadata
                })
            
            # Record in performance monitor
            model_name = test[f"model_{variant[-1]}"]
            self.performance_monitor.record_prediction(
                model_name=f"{test_id}_{variant}",
                prediction=metric_values.get('prediction'),
                actual=metric_values.get('actual'),
                latency_ms=metric_values.get('latency_ms')
            )
            
            # Check for early stopping
            if self.config['early_stopping']['enabled']:
                self._check_early_stopping(test_id)
    
    def _check_early_stopping(self, test_id: str):
        """Check if test should be stopped early."""
        test = self.active_tests[test_id]
        results = self.test_results[test_id]
        
        # Check if we have enough samples
        min_samples = min(
            test['sample_sizes']['variant_a'],
            test['sample_sizes']['variant_b']
        )
        
        if min_samples < self.config['min_sample_size']:
            return
        
        # Check each metric
        for metric in test['metrics']:
            if metric not in results['variant_a'] or metric not in results['variant_b']:
                continue
            
            # Perform statistical test
            p_value = self._perform_statistical_test(
                results['variant_a'][metric],
                results['variant_b'][metric]
            )
            
            # Check for early stopping
            if p_value < self.config['early_stopping']['significance_threshold']:
                logger.info(
                    f"Early stopping triggered for test {test_id}: "
                    f"p-value {p_value:.4f} for metric {metric}"
                )
                
                self._complete_test(test_id, reason='early_stopping')
                break
    
    def _perform_statistical_test(self, 
                                 sample_a: List[float],
                                 sample_b: List[float]) -> float:
        """Perform statistical significance test."""
        if not sample_a or not sample_b:
            return 1.0
        
        # Convert to arrays
        a = np.array(sample_a)
        b = np.array(sample_b)
        
        # Perform t-test
        _, p_value = stats.ttest_ind(a, b, equal_var=False)
        
        return p_value
    
    def analyze_test(self, test_id: str) -> Dict[str, Any]:
        """
        Analyze test results.
        
        Args:
            test_id: Test identifier
            
        Returns:
            Analysis results
        """
        with self.lock:
            if test_id not in self.active_tests:
                raise ValueError(f"Test {test_id} not found")
            
            test = self.active_tests[test_id]
            results = self.test_results[test_id]
            
            analysis = {
                'test_id': test_id,
                'test_name': test['test_name'],
                'status': test['status'],
                'sample_sizes': test['sample_sizes'].copy(),
                'metrics': {}
            }
            
            # Analyze each metric
            for metric in test['metrics']:
                metric_analysis = self._analyze_metric(
                    results['variant_a'][metric],
                    results['variant_b'][metric],
                    metric
                )
                
                analysis['metrics'][metric] = metric_analysis
            
            # Overall recommendation
            analysis['recommendation'] = self._generate_recommendation(analysis)
            
            # Power analysis
            analysis['statistical_power'] = self._calculate_statistical_power(
                test['sample_sizes']
            )
            
            return analysis
    
    def _analyze_metric(self, 
                       sample_a: List[float],
                       sample_b: List[float],
                       metric_name: str) -> Dict[str, Any]:
        """Analyze a single metric."""
        if not sample_a or not sample_b:
            return {
                'status': 'insufficient_data',
                'sample_size_a': len(sample_a),
                'sample_size_b': len(sample_b)
            }
        
        # Convert to arrays
        a = np.array(sample_a)
        b = np.array(sample_b)
        
        # Calculate statistics
        mean_a, mean_b = np.mean(a), np.mean(b)
        std_a, std_b = np.std(a), np.std(b)
        
        # Effect size (Cohen's d)
        pooled_std = np.sqrt((std_a**2 + std_b**2) / 2)
        effect_size = (mean_b - mean_a) / pooled_std if pooled_std > 0 else 0
        
        # Statistical test
        statistic, p_value = stats.ttest_ind(a, b, equal_var=False)
        
        # Confidence intervals
        ci_a = stats.t.interval(
            self.config['confidence_level'],
            len(a) - 1,
            loc=mean_a,
            scale=stats.sem(a)
        )
        
        ci_b = stats.t.interval(
            self.config['confidence_level'],
            len(b) - 1,
            loc=mean_b,
            scale=stats.sem(b)
        )
        
        # Relative improvement
        relative_improvement = ((mean_b - mean_a) / mean_a * 100) if mean_a != 0 else 0
        
        return {
            'variant_a': {
                'mean': float(mean_a),
                'std': float(std_a),
                'confidence_interval': [float(ci_a[0]), float(ci_a[1])],
                'sample_size': len(a)
            },
            'variant_b': {
                'mean': float(mean_b),
                'std': float(std_b),
                'confidence_interval': [float(ci_b[0]), float(ci_b[1])],
                'sample_size': len(b)
            },
            'statistical_test': {
                'statistic': float(statistic),
                'p_value': float(p_value),
                'significant': p_value < (1 - self.config['confidence_level'])
            },
            'effect_size': float(effect_size),
            'relative_improvement': float(relative_improvement),
            'winner': 'variant_b' if mean_b > mean_a and p_value < 0.05 else (
                'variant_a' if mean_a > mean_b and p_value < 0.05 else 'no_winner'
            )
        }
    
    def _calculate_required_sample_size(self) -> int:
        """Calculate required sample size for test."""
        # Simplified sample size calculation
        # In practice, would use more sophisticated power analysis
        
        alpha = 1 - self.config['confidence_level']
        power = self.config['power']
        effect_size = self.config['minimum_detectable_effect']
        
        # Using approximation for two-sample t-test
        z_alpha = stats.norm.ppf(1 - alpha/2)
        z_beta = stats.norm.ppf(power)
        
        n = 2 * ((z_alpha + z_beta) ** 2) / (effect_size ** 2)
        
        return int(np.ceil(n))
    
    def _calculate_statistical_power(self, sample_sizes: Dict[str, int]) -> float:
        """Calculate achieved statistical power."""
        n_a = sample_sizes['variant_a']
        n_b = sample_sizes['variant_b']
        
        if n_a == 0 or n_b == 0:
            return 0.0
        
        # Harmonic mean of sample sizes
        n = 2 * n_a * n_b / (n_a + n_b)
        
        # Calculate power
        effect_size = self.config['minimum_detectable_effect']
        alpha = 1 - self.config['confidence_level']
        
        # Simplified power calculation
        z_alpha = stats.norm.ppf(1 - alpha/2)
        ncp = effect_size * np.sqrt(n / 2)  # Non-centrality parameter
        
        power = 1 - stats.norm.cdf(z_alpha - ncp)
        
        return float(min(1.0, max(0.0, power)))
    
    def _generate_recommendation(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate recommendation based on analysis."""
        recommendations = {
            'action': 'continue_testing',
            'confidence': 'low',
            'reasoning': []
        }
        
        # Check statistical power
        if analysis['statistical_power'] < self.config['power']:
            recommendations['reasoning'].append(
                f"Statistical power is low ({analysis['statistical_power']:.2f}). "
                "More data needed."
            )
            return recommendations
        
        # Analyze metrics
        winners = {'variant_a': 0, 'variant_b': 0, 'no_winner': 0}
        significant_differences = []
        
        for metric_name, metric_data in analysis['metrics'].items():
            if metric_data.get('status') == 'insufficient_data':
                continue
            
            winner = metric_data.get('winner', 'no_winner')
            winners[winner] += 1
            
            if metric_data['statistical_test']['significant']:
                significant_differences.append({
                    'metric': metric_name,
                    'winner': winner,
                    'improvement': metric_data['relative_improvement']
                })
        
        # Generate recommendation
        if winners['variant_b'] > winners['variant_a']:
            recommendations['action'] = 'deploy_variant_b'
            recommendations['confidence'] = 'high' if winners['variant_b'] >= 2 else 'medium'
            recommendations['reasoning'].append(
                f"Variant B wins on {winners['variant_b']} metrics"
            )
        
        elif winners['variant_a'] > winners['variant_b']:
            recommendations['action'] = 'keep_variant_a'
            recommendations['confidence'] = 'high' if winners['variant_a'] >= 2 else 'medium'
            recommendations['reasoning'].append(
                f"Variant A wins on {winners['variant_a']} metrics"
            )
        
        else:
            recommendations['reasoning'].append(
                "No clear winner. Consider practical significance."
            )
        
        # Add significant differences
        for diff in significant_differences:
            recommendations['reasoning'].append(
                f"{diff['metric']}: {diff['winner']} shows "
                f"{abs(diff['improvement']):.1f}% improvement"
            )
        
        return recommendations
    
    def update_traffic_split(self, test_id: str, new_split: float) -> bool:
        """
        Update traffic split for a test.
        
        Args:
            test_id: Test identifier
            new_split: New traffic split for variant B
            
        Returns:
            Success status
        """
        with self.lock:
            if test_id not in self.active_tests:
                return False
            
            test = self.active_tests[test_id]
            
            if test['status'] != TestStatus.RUNNING.value:
                logger.error(f"Cannot update traffic split for test in status {test['status']}")
                return False
            
            test['traffic_split'] = new_split
            test['split_updated_at'] = datetime.now().isoformat()
            
            self._save_tests()
            
            logger.info(f"Updated traffic split for test {test_id} to {new_split:.2%}")
            
            return True
    
    def _complete_test(self, test_id: str, reason: str = 'manual'):
        """Complete a test."""
        test = self.active_tests[test_id]
        
        test['status'] = TestStatus.COMPLETED.value
        test['completed_at'] = datetime.now().isoformat()
        test['completion_reason'] = reason
        
        # Generate final analysis
        test['final_analysis'] = self.analyze_test(test_id)
        
        # Move to history
        self.test_history.append(test)
        
        # Clean up active test
        del self.active_tests[test_id]
        
        self._save_tests()
        
        logger.info(f"Completed test {test_id}: {reason}")
    
    def stop_test(self, test_id: str) -> bool:
        """
        Stop a running test.
        
        Args:
            test_id: Test identifier
            
        Returns:
            Success status
        """
        with self.lock:
            if test_id not in self.active_tests:
                return False
            
            self._complete_test(test_id, reason='manual_stop')
            
            return True
    
    def get_test_status(self, test_id: str) -> Optional[Dict[str, Any]]:
        """Get current test status."""
        with self.lock:
            if test_id in self.active_tests:
                test = self.active_tests[test_id].copy()
                
                # Add current metrics
                if test_id in self.test_results:
                    test['current_metrics'] = {}
                    
                    for metric in test['metrics']:
                        if (metric in self.test_results[test_id]['variant_a'] and
                            metric in self.test_results[test_id]['variant_b']):
                            
                            test['current_metrics'][metric] = {
                                'variant_a_mean': np.mean(self.test_results[test_id]['variant_a'][metric])
                                if self.test_results[test_id]['variant_a'][metric] else 0,
                                'variant_b_mean': np.mean(self.test_results[test_id]['variant_b'][metric])
                                if self.test_results[test_id]['variant_b'][metric] else 0
                            }
                
                return test
            
            # Check history
            for test in self.test_history:
                if test['test_id'] == test_id:
                    return test
            
            return None
    
    def get_active_tests(self) -> List[Dict[str, Any]]:
        """Get all active tests."""
        with self.lock:
            return [
                {
                    'test_id': test['test_id'],
                    'test_name': test['test_name'],
                    'status': test['status'],
                    'models': f"{test['model_a']} vs {test['model_b']}",
                    'sample_sizes': test['sample_sizes'],
                    'created_at': test['created_at']
                }
                for test in self.active_tests.values()
            ]
    
    def _save_tests(self):
        """Save tests to disk."""
        save_path = self.config_path.parent / "ab_tests.json"
        
        data = {
            'active_tests': self.active_tests,
            'test_history': self.test_history[-100:],  # Keep last 100
            'updated_at': datetime.now().isoformat()
        }
        
        try:
            with open(save_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save tests: {e}")
    
    def _load_tests(self):
        """Load tests from disk."""
        load_path = self.config_path.parent / "ab_tests.json"
        
        if load_path.exists():
            try:
                with open(load_path, 'r') as f:
                    data = json.load(f)
                
                self.active_tests = data.get('active_tests', {})
                self.test_history = data.get('test_history', [])
                
                logger.info(f"Loaded {len(self.active_tests)} active tests")
                
            except Exception as e:
                logger.error(f"Failed to load tests: {e}")
    
    def export_test_results(self, test_id: str, export_path: Path) -> bool:
        """
        Export test results to file.
        
        Args:
            test_id: Test identifier
            export_path: Export destination
            
        Returns:
            Success status
        """
        try:
            # Get test data
            test_data = self.get_test_status(test_id)
            if not test_data:
                logger.error(f"Test {test_id} not found")
                return False
            
            # Get results
            results = self.test_results.get(test_id, {})
            
            # Get analysis
            analysis = self.analyze_test(test_id)
            
            # Prepare export data
            export_data = {
                'test_info': test_data,
                'results': {
                    'variant_a': {
                        metric: values
                        for metric, values in results.get('variant_a', {}).items()
                    },
                    'variant_b': {
                        metric: values
                        for metric, values in results.get('variant_b', {}).items()
                    }
                },
                'analysis': analysis,
                'exported_at': datetime.now().isoformat()
            }
            
            # Save to file
            export_path = Path(export_path)
            export_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(export_path, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            logger.info(f"Exported test results to {export_path}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to export test results: {e}")
            return False