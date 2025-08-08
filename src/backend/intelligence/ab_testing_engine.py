"""
Advanced A/B Testing Framework for Auriel AI
Systematic testing of improvements and variations with statistical validation
"""

import asyncio
import json
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import numpy as np
from scipy import stats
import torch
import torch.nn as nn
from concurrent.futures import ThreadPoolExecutor
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestStatus(Enum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TestType(Enum):
    CONTENT_VARIANT = "content_variant"
    MODEL_COMPARISON = "model_comparison"
    FEATURE_ABLATION = "feature_ablation"
    PARAMETER_OPTIMIZATION = "parameter_optimization"
    ARCHITECTURE_TESTING = "architecture_testing"

@dataclass
class TestVariant:
    """Represents a single test variant"""
    variant_id: str
    name: str
    description: str
    parameters: Dict[str, Any]
    metrics: Dict[str, float] = None
    sample_size: int = 0
    performance_data: List[float] = None
    
    def __post_init__(self):
        if self.metrics is None:
            self.metrics = {}
        if self.performance_data is None:
            self.performance_data = []

@dataclass
class ABTest:
    """Represents a complete A/B test"""
    test_id: str
    name: str
    description: str
    test_type: TestType
    variants: List[TestVariant]
    status: TestStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    confidence_level: float = 0.95
    statistical_power: float = 0.8
    minimum_sample_size: int = 100
    results: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.results is None:
            self.results = {}

class StatisticalAnalyzer:
    """Advanced statistical analysis for A/B tests"""
    
    def __init__(self):
        self.confidence_levels = {
            0.90: 1.645,
            0.95: 1.96,
            0.99: 2.576
        }
    
    def calculate_sample_size(self, effect_size: float, alpha: float = 0.05, power: float = 0.8) -> int:
        """Calculate required sample size for statistical significance"""
        try:
            # Using Cohen's d for effect size calculation
            z_alpha = stats.norm.ppf(1 - alpha/2)
            z_beta = stats.norm.ppf(power)
            
            # Sample size calculation
            n = 2 * ((z_alpha + z_beta) / effect_size) ** 2
            return max(int(np.ceil(n)), 30)  # Minimum 30 samples
        except Exception as e:
            logger.error(f"Error calculating sample size: {e}")
            return 100  # Default fallback
    
    def perform_t_test(self, variant_a: List[float], variant_b: List[float]) -> Dict[str, Any]:
        """Perform independent t-test between two variants"""
        try:
            # Ensure we have enough data
            if len(variant_a) < 10 or len(variant_b) < 10:
                return {
                    "significant": False,
                    "p_value": 1.0,
                    "t_statistic": 0.0,
                    "effect_size": 0.0,
                    "confidence_interval": (0.0, 0.0),
                    "error": "Insufficient sample size"
                }
            
            # Perform t-test
            t_stat, p_value = stats.ttest_ind(variant_a, variant_b)
            
            # Calculate effect size (Cohen's d)
            pooled_std = np.sqrt(((len(variant_a) - 1) * np.var(variant_a, ddof=1) + 
                                 (len(variant_b) - 1) * np.var(variant_b, ddof=1)) / 
                                (len(variant_a) + len(variant_b) - 2))
            
            effect_size = (np.mean(variant_a) - np.mean(variant_b)) / pooled_std if pooled_std > 0 else 0
            
            # Calculate confidence interval
            se = pooled_std * np.sqrt(1/len(variant_a) + 1/len(variant_b))
            margin_error = stats.t.ppf(0.975, len(variant_a) + len(variant_b) - 2) * se
            mean_diff = np.mean(variant_a) - np.mean(variant_b)
            
            return {
                "significant": p_value < 0.05,
                "p_value": float(p_value),
                "t_statistic": float(t_stat),
                "effect_size": float(effect_size),
                "confidence_interval": (float(mean_diff - margin_error), float(mean_diff + margin_error)),
                "mean_difference": float(mean_diff),
                "statistical_power": self.calculate_power(effect_size, len(variant_a), len(variant_b))
            }
        except Exception as e:
            logger.error(f"Error performing t-test: {e}")
            return {
                "significant": False,
                "p_value": 1.0,
                "t_statistic": 0.0,
                "effect_size": 0.0,
                "confidence_interval": (0.0, 0.0),
                "error": str(e)
            }
    
    def calculate_power(self, effect_size: float, n1: int, n2: int, alpha: float = 0.05) -> float:
        """Calculate statistical power of the test"""
        try:
            # Degrees of freedom
            df = n1 + n2 - 2
            
            # Non-centrality parameter
            ncp = effect_size * np.sqrt((n1 * n2) / (n1 + n2))
            
            # Critical value
            t_crit = stats.t.ppf(1 - alpha/2, df)
            
            # Power calculation
            power = 1 - stats.t.cdf(t_crit, df, ncp) + stats.t.cdf(-t_crit, df, ncp)
            
            return float(np.clip(power, 0.0, 1.0))
        except Exception as e:
            logger.error(f"Error calculating power: {e}")
            return 0.0
    
    def bayesian_analysis(self, variant_a: List[float], variant_b: List[float]) -> Dict[str, Any]:
        """Perform Bayesian analysis for more robust results"""
        try:
            # Convert to numpy arrays
            a_data = np.array(variant_a)
            b_data = np.array(variant_b)
            
            # Prior parameters (uninformative priors)
            alpha_prior = 1.0
            beta_prior = 1.0
            
            # Posterior parameters
            alpha_a = alpha_prior + np.sum(a_data)
            beta_a = beta_prior + len(a_data)
            alpha_b = alpha_prior + np.sum(b_data)
            beta_b = beta_prior + len(b_data)
            
            # Sample from posterior distributions
            samples = 10000
            posterior_a = np.random.beta(alpha_a, beta_a, samples)
            posterior_b = np.random.beta(alpha_b, beta_b, samples)
            
            # Calculate probability that A > B
            prob_a_better = np.mean(posterior_a > posterior_b)
            
            # Calculate expected difference
            expected_diff = np.mean(posterior_a - posterior_b)
            
            # Calculate credible interval
            diff_samples = posterior_a - posterior_b
            credible_interval = (
                float(np.percentile(diff_samples, 2.5)),
                float(np.percentile(diff_samples, 97.5))
            )
            
            return {
                "probability_a_better": float(prob_a_better),
                "expected_difference": float(expected_diff),
                "credible_interval": credible_interval,
                "posterior_mean_a": float(np.mean(posterior_a)),
                "posterior_mean_b": float(np.mean(posterior_b))
            }
        except Exception as e:
            logger.error(f"Error in Bayesian analysis: {e}")
            return {
                "probability_a_better": 0.5,
                "expected_difference": 0.0,
                "credible_interval": (0.0, 0.0),
                "error": str(e)
            }

class VariantGenerator:
    """Intelligent variant generation for A/B tests"""
    
    def __init__(self):
        self.generation_strategies = {
            "parameter_sweep": self._parameter_sweep,
            "random_sampling": self._random_sampling,
            "grid_search": self._grid_search,
            "bayesian_optimization": self._bayesian_optimization,
            "genetic_algorithm": self._genetic_algorithm
        }
    
    def generate_variants(self, base_config: Dict[str, Any], variant_count: int = 4, 
                         strategy: str = "parameter_sweep") -> List[TestVariant]:
        """Generate test variants using specified strategy"""
        try:
            if strategy not in self.generation_strategies:
                strategy = "parameter_sweep"
            
            return self.generation_strategies[strategy](base_config, variant_count)
        except Exception as e:
            logger.error(f"Error generating variants: {e}")
            return self._create_default_variants(base_config, variant_count)
    
    def _parameter_sweep(self, base_config: Dict[str, Any], variant_count: int) -> List[TestVariant]:
        """Generate variants by systematically varying parameters"""
        variants = []
        
        # Control variant (baseline)
        variants.append(TestVariant(
            variant_id=str(uuid.uuid4()),
            name="Control",
            description="Baseline configuration",
            parameters=base_config.copy()
        ))
        
        # Generate parameter variations
        numeric_params = {k: v for k, v in base_config.items() if isinstance(v, (int, float))}
        
        for i in range(1, variant_count):
            variant_params = base_config.copy()
            
            # Vary a subset of parameters
            for param_name, param_value in numeric_params.items():
                if isinstance(param_value, float):
                    # For float parameters, vary by ±20%
                    variation = np.random.uniform(-0.2, 0.2)
                    variant_params[param_name] = param_value * (1 + variation)
                elif isinstance(param_value, int):
                    # For int parameters, vary by ±10%
                    variation = np.random.randint(-max(1, int(param_value * 0.1)), 
                                                max(1, int(param_value * 0.1)))
                    variant_params[param_name] = max(1, param_value + variation)
            
            variants.append(TestVariant(
                variant_id=str(uuid.uuid4()),
                name=f"Variant_{i}",
                description=f"Parameter variation {i}",
                parameters=variant_params
            ))
        
        return variants
    
    def _random_sampling(self, base_config: Dict[str, Any], variant_count: int) -> List[TestVariant]:
        """Generate variants using random sampling"""
        variants = []
        
        # Control variant
        variants.append(TestVariant(
            variant_id=str(uuid.uuid4()),
            name="Control",
            description="Baseline configuration",
            parameters=base_config.copy()
        ))
        
        # Random variations
        for i in range(1, variant_count):
            variant_params = base_config.copy()
            
            # Randomly modify parameters
            for param_name, param_value in variant_params.items():
                if isinstance(param_value, float):
                    variant_params[param_name] = np.random.uniform(
                        param_value * 0.5, param_value * 1.5
                    )
                elif isinstance(param_value, int):
                    variant_params[param_name] = np.random.randint(
                        max(1, int(param_value * 0.5)), 
                        int(param_value * 1.5)
                    )
            
            variants.append(TestVariant(
                variant_id=str(uuid.uuid4()),
                name=f"Random_{i}",
                description=f"Random variation {i}",
                parameters=variant_params
            ))
        
        return variants
    
    def _grid_search(self, base_config: Dict[str, Any], variant_count: int) -> List[TestVariant]:
        """Generate variants using grid search approach"""
        variants = []
        
        # Control variant
        variants.append(TestVariant(
            variant_id=str(uuid.uuid4()),
            name="Control",
            description="Baseline configuration",
            parameters=base_config.copy()
        ))
        
        # Grid search variations
        numeric_params = {k: v for k, v in base_config.items() if isinstance(v, (int, float))}
        param_names = list(numeric_params.keys())
        
        if param_names:
            # Create grid combinations
            grid_size = min(variant_count - 1, len(param_names))
            
            for i in range(1, grid_size + 1):
                variant_params = base_config.copy()
                param_name = param_names[i - 1]
                param_value = numeric_params[param_name]
                
                # Create systematic variations
                if isinstance(param_value, float):
                    multipliers = [0.8, 1.2, 1.5]
                    variant_params[param_name] = param_value * multipliers[i % len(multipliers)]
                elif isinstance(param_value, int):
                    additions = [-2, 2, 5]
                    variant_params[param_name] = max(1, param_value + additions[i % len(additions)])
                
                variants.append(TestVariant(
                    variant_id=str(uuid.uuid4()),
                    name=f"Grid_{i}",
                    description=f"Grid search variation {i}",
                    parameters=variant_params
                ))
        
        return variants
    
    def _bayesian_optimization(self, base_config: Dict[str, Any], variant_count: int) -> List[TestVariant]:
        """Generate variants using Bayesian optimization principles"""
        # For now, use intelligent sampling based on expected improvement
        return self._parameter_sweep(base_config, variant_count)
    
    def _genetic_algorithm(self, base_config: Dict[str, Any], variant_count: int) -> List[TestVariant]:
        """Generate variants using genetic algorithm approach"""
        # For now, use parameter sweep with mutation-like variations
        return self._parameter_sweep(base_config, variant_count)
    
    def _create_default_variants(self, base_config: Dict[str, Any], variant_count: int) -> List[TestVariant]:
        """Create default variants if other strategies fail"""
        variants = []
        
        for i in range(variant_count):
            variants.append(TestVariant(
                variant_id=str(uuid.uuid4()),
                name=f"Default_{i}",
                description=f"Default variant {i}",
                parameters=base_config.copy()
            ))
        
        return variants

class ABTestingEngine:
    """Core A/B Testing Engine with advanced capabilities"""
    
    def __init__(self):
        self.analyzer = StatisticalAnalyzer()
        self.generator = VariantGenerator()
        self.active_tests: Dict[str, ABTest] = {}
        self.test_history: List[ABTest] = []
        self.executor = ThreadPoolExecutor(max_workers=4)
        
    def create_test(self, name: str, description: str, test_type: TestType,
                   base_config: Dict[str, Any], variant_count: int = 4,
                   confidence_level: float = 0.95, minimum_sample_size: int = 100) -> str:
        """Create a new A/B test"""
        try:
            test_id = str(uuid.uuid4())
            
            # Generate variants
            variants = self.generator.generate_variants(base_config, variant_count)
            
            # Create test
            test = ABTest(
                test_id=test_id,
                name=name,
                description=description,
                test_type=test_type,
                variants=variants,
                status=TestStatus.CREATED,
                created_at=datetime.now(),
                confidence_level=confidence_level,
                minimum_sample_size=minimum_sample_size
            )
            
            self.active_tests[test_id] = test
            logger.info(f"Created A/B test: {name} ({test_id})")
            
            return test_id
        except Exception as e:
            logger.error(f"Error creating test: {e}")
            raise
    
    def start_test(self, test_id: str) -> bool:
        """Start an A/B test"""
        try:
            if test_id not in self.active_tests:
                return False
            
            test = self.active_tests[test_id]
            test.status = TestStatus.RUNNING
            test.started_at = datetime.now()
            
            logger.info(f"Started A/B test: {test.name} ({test_id})")
            return True
        except Exception as e:
            logger.error(f"Error starting test: {e}")
            return False
    
    def add_result(self, test_id: str, variant_id: str, result: float) -> bool:
        """Add a result to a test variant"""
        try:
            if test_id not in self.active_tests:
                return False
            
            test = self.active_tests[test_id]
            
            # Find the variant
            variant = None
            for v in test.variants:
                if v.variant_id == variant_id:
                    variant = v
                    break
            
            if variant is None:
                return False
            
            # Add result
            variant.performance_data.append(result)
            variant.sample_size += 1
            
            # Update metrics
            variant.metrics = {
                'mean': float(np.mean(variant.performance_data)),
                'std': float(np.std(variant.performance_data)),
                'min': float(np.min(variant.performance_data)),
                'max': float(np.max(variant.performance_data)),
                'sample_size': variant.sample_size
            }
            
            return True
        except Exception as e:
            logger.error(f"Error adding result: {e}")
            return False
    
    def analyze_test(self, test_id: str) -> Dict[str, Any]:
        """Analyze A/B test results"""
        try:
            if test_id not in self.active_tests:
                return {"error": "Test not found"}
            
            test = self.active_tests[test_id]
            
            # Check if we have enough data
            variants_with_data = [v for v in test.variants if len(v.performance_data) >= 10]
            
            if len(variants_with_data) < 2:
                return {
                    "status": "insufficient_data",
                    "message": "Need at least 10 samples per variant",
                    "variants": len(variants_with_data)
                }
            
            # Perform pairwise comparisons
            results = {
                "test_id": test_id,
                "test_name": test.name,
                "status": test.status.value,
                "variants": [],
                "comparisons": [],
                "recommendations": []
            }
            
            # Add variant summaries
            for variant in test.variants:
                if len(variant.performance_data) > 0:
                    results["variants"].append({
                        "variant_id": variant.variant_id,
                        "name": variant.name,
                        "description": variant.description,
                        "metrics": variant.metrics,
                        "sample_size": variant.sample_size
                    })
            
            # Pairwise statistical comparisons
            for i in range(len(variants_with_data)):
                for j in range(i + 1, len(variants_with_data)):
                    variant_a = variants_with_data[i]
                    variant_b = variants_with_data[j]
                    
                    # Perform t-test
                    t_test_result = self.analyzer.perform_t_test(
                        variant_a.performance_data, 
                        variant_b.performance_data
                    )
                    
                    # Bayesian analysis
                    bayesian_result = self.analyzer.bayesian_analysis(
                        variant_a.performance_data, 
                        variant_b.performance_data
                    )
                    
                    comparison = {
                        "variant_a": variant_a.name,
                        "variant_b": variant_b.name,
                        "statistical_test": t_test_result,
                        "bayesian_analysis": bayesian_result
                    }
                    
                    results["comparisons"].append(comparison)
            
            # Generate recommendations
            best_variant = max(variants_with_data, key=lambda v: np.mean(v.performance_data))
            results["recommendations"].append({
                "type": "best_performer",
                "variant": best_variant.name,
                "mean_performance": float(np.mean(best_variant.performance_data)),
                "confidence": "high" if best_variant.sample_size >= test.minimum_sample_size else "moderate"
            })
            
            return results
        except Exception as e:
            logger.error(f"Error analyzing test: {e}")
            return {"error": str(e)}
    
    def complete_test(self, test_id: str) -> bool:
        """Complete an A/B test"""
        try:
            if test_id not in self.active_tests:
                return False
            
            test = self.active_tests[test_id]
            test.status = TestStatus.COMPLETED
            test.completed_at = datetime.now()
            
            # Generate final results
            test.results = self.analyze_test(test_id)
            
            # Move to history
            self.test_history.append(test)
            
            logger.info(f"Completed A/B test: {test.name} ({test_id})")
            return True
        except Exception as e:
            logger.error(f"Error completing test: {e}")
            return False
    
    def get_test_status(self, test_id: str) -> Dict[str, Any]:
        """Get current status of a test"""
        try:
            if test_id in self.active_tests:
                test = self.active_tests[test_id]
            else:
                # Check history
                test = None
                for t in self.test_history:
                    if t.test_id == test_id:
                        test = t
                        break
                
                if test is None:
                    return {"error": "Test not found"}
            
            return {
                "test_id": test.test_id,
                "name": test.name,
                "status": test.status.value,
                "created_at": test.created_at.isoformat(),
                "started_at": test.started_at.isoformat() if test.started_at else None,
                "completed_at": test.completed_at.isoformat() if test.completed_at else None,
                "variant_count": len(test.variants),
                "total_samples": sum(v.sample_size for v in test.variants),
                "progress": self._calculate_progress(test)
            }
        except Exception as e:
            logger.error(f"Error getting test status: {e}")
            return {"error": str(e)}
    
    def _calculate_progress(self, test: ABTest) -> float:
        """Calculate test progress as percentage"""
        try:
            if test.status == TestStatus.COMPLETED:
                return 100.0
            
            total_samples = sum(v.sample_size for v in test.variants)
            target_samples = test.minimum_sample_size * len(test.variants)
            
            return min(100.0, (total_samples / target_samples) * 100.0)
        except Exception as e:
            logger.error(f"Error calculating progress: {e}")
            return 0.0
    
    def list_tests(self, include_history: bool = False) -> List[Dict[str, Any]]:
        """List all tests"""
        try:
            tests = []
            
            # Active tests
            for test in self.active_tests.values():
                tests.append({
                    "test_id": test.test_id,
                    "name": test.name,
                    "status": test.status.value,
                    "created_at": test.created_at.isoformat(),
                    "progress": self._calculate_progress(test)
                })
            
            # Historical tests
            if include_history:
                for test in self.test_history:
                    tests.append({
                        "test_id": test.test_id,
                        "name": test.name,
                        "status": test.status.value,
                        "created_at": test.created_at.isoformat(),
                        "completed_at": test.completed_at.isoformat() if test.completed_at else None,
                        "progress": 100.0
                    })
            
            return tests
        except Exception as e:
            logger.error(f"Error listing tests: {e}")
            return []

# Global instance
ab_testing_engine = ABTestingEngine()