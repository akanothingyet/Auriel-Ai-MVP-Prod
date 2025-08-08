"""
A/B Testing Framework

Provides systematic A/B testing capabilities for clip variations
and performance optimization.
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from scipy import stats
import json

@dataclass
class ABTestResult:
    """A/B test result data"""
    test_id: str
    variant_a_id: str
    variant_b_id: str
    metric: str
    variant_a_score: float
    variant_b_score: float
    p_value: float
    confidence_level: float
    is_significant: bool
    winner: str
    improvement: float
    sample_size: int

class ABTestingFramework:
    """A/B testing framework for clip optimization"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.active_tests = {}
        self.completed_tests = []
        self.logger.info("ABTestingFramework initialized")
    
    def create_ab_test(self, test_id: str, variant_a_data: Dict[str, Any], 
                      variant_b_data: Dict[str, Any], metrics: List[str]) -> Dict[str, Any]:
        """Create a new A/B test"""
        
        test_config = {
            'test_id': test_id,
            'variant_a': variant_a_data,
            'variant_b': variant_b_data,
            'metrics': metrics,
            'start_time': datetime.now(),
            'results': []
        }
        
        self.active_tests[test_id] = test_config
        
        return {
            'test_id': test_id,
            'status': 'active',
            'metrics_tracked': metrics,
            'start_time': test_config['start_time'].isoformat()
        }
    
    def analyze_ab_test(self, test_id: str, variant_a_results: List[float], 
                       variant_b_results: List[float], metric: str = 'viral_score') -> ABTestResult:
        """Analyze A/B test results"""
        
        if len(variant_a_results) < 2 or len(variant_b_results) < 2:
            self.logger.warning(f"Insufficient data for A/B test {test_id}")
            return None
        
        # Calculate statistics
        mean_a = np.mean(variant_a_results)
        mean_b = np.mean(variant_b_results)
        
        # Perform t-test
        t_stat, p_value = stats.ttest_ind(variant_a_results, variant_b_results)
        
        # Determine significance
        confidence_level = 0.95
        alpha = 1 - confidence_level
        is_significant = p_value < alpha
        
        # Determine winner
        if is_significant:
            winner = 'variant_b' if mean_b > mean_a else 'variant_a'
            improvement = abs(mean_b - mean_a) / mean_a * 100
        else:
            winner = 'no_significant_difference'
            improvement = 0
        
        result = ABTestResult(
            test_id=test_id,
            variant_a_id=f"{test_id}_a",
            variant_b_id=f"{test_id}_b",
            metric=metric,
            variant_a_score=mean_a,
            variant_b_score=mean_b,
            p_value=p_value,
            confidence_level=confidence_level,
            is_significant=is_significant,
            winner=winner,
            improvement=improvement,
            sample_size=len(variant_a_results) + len(variant_b_results)
        )
        
        self.completed_tests.append(result)
        
        if test_id in self.active_tests:
            del self.active_tests[test_id]
        
        return result
    
    def get_test_recommendations(self, test_results: List[ABTestResult]) -> List[str]:
        """Generate recommendations based on test results"""
        recommendations = []
        
        significant_tests = [t for t in test_results if t.is_significant]
        
        if significant_tests:
            recommendations.append(f"Found {len(significant_tests)} significant improvements")
            
            # Identify most effective optimizations
            best_improvement = max(significant_tests, key=lambda t: t.improvement)
            recommendations.append(f"Best optimization: {best_improvement.improvement:.1f}% improvement in {best_improvement.metric}")
        
        return recommendations
    
    def export_test_results(self, format: str = 'json') -> str:
        """Export test results"""
        export_data = {
            'export_timestamp': datetime.now().isoformat(),
            'active_tests': len(self.active_tests),
            'completed_tests': len(self.completed_tests),
            'test_results': [
                {
                    'test_id': result.test_id,
                    'metric': result.metric,
                    'variant_a_score': result.variant_a_score,
                    'variant_b_score': result.variant_b_score,
                    'p_value': result.p_value,
                    'is_significant': result.is_significant,
                    'winner': result.winner,
                    'improvement': result.improvement,
                    'sample_size': result.sample_size
                }
                for result in self.completed_tests
            ]
        }
        
        if format == 'json':
            return json.dumps(export_data, indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")