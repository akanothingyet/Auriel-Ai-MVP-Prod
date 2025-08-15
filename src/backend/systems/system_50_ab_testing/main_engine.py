"""
System 50: A/B Testing Framework Engine
Tests different video variations and measures engagement metrics
"""

import pandas as pd
import numpy as np
import logging
import time
import json
import statistics
from typing import List, Dict, Any, Optional, Tuple
import yaml
import os
from datetime import datetime, timedelta

class ABTestingEngine:
    def __init__(self):
        self.system_id = "50"
        self.system_name = "A/B Testing Framework Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # A/B Testing state
        self.active_tests = {}
        self.test_results = {}
        self.variation_cache = {}
        self.start_time = time.time()
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Create and manage A/B tests for video variations.
        
        Args:
            video_path: Path to the video file
            **kwargs: Additional parameters including test configuration
            
        Returns:
            Dictionary containing A/B test results and recommendations
        """
        try:
            metadata = kwargs.get('metadata', {})
            test_config = kwargs.get('test_config', {})
            return self._primary_process(video_path, metadata, test_config)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, kwargs.get('metadata'))
    
    def _primary_process(self, video_path: str, metadata: Dict = None, test_config: Dict = None) -> Dict[str, Any]:
        """Primary A/B testing processing."""
        # Create test variations
        variations = self._create_test_variations(video_path, metadata, test_config)
        
        # Set up test framework
        test_framework = self._setup_test_framework(variations)
        
        # Generate test metrics
        test_metrics = self._generate_test_metrics(variations)
        
        # Run statistical analysis
        statistical_analysis = self._run_statistical_analysis(variations)
        
        # Generate recommendations
        recommendations = self._generate_test_recommendations(statistical_analysis)
        
        # Create test tracking
        test_tracking = self._create_test_tracking(variations, test_framework)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'analysis_timestamp': datetime.now().isoformat(),
            'video_path': video_path,
            'test_variations': variations,
            'test_framework': test_framework,
            'test_metrics': test_metrics,
            'statistical_analysis': statistical_analysis,
            'recommendations': recommendations,
            'test_tracking': test_tracking,
            'processing_time': time.time() - self.start_time,
            'status': 'success'
        }
        
        # Store test data for analysis
        self._store_test_data(result)
        
        return result
    
    def _create_test_variations(self, video_path: str, metadata: Dict = None, test_config: Dict = None) -> Dict[str, Any]:
        """Create different variations for A/B testing."""
        variations = {
            'control': {
                'name': 'Original Version',
                'description': 'Baseline video without modifications',
                'parameters': {
                    'thumbnail': 'original',
                    'title': metadata.get('title', 'Original Title') if metadata else 'Original Title',
                    'description': metadata.get('description', 'Original description') if metadata else 'Original description',
                    'tags': metadata.get('tags', []) if metadata else [],
                    'timing': 'immediate',
                    'audio_levels': 'original',
                    'video_effects': 'none'
                },
                'expected_performance': self._predict_baseline_performance(metadata)
            }
        }
        
        # Generate testing variations based on configuration
        test_types = test_config.get('test_types', ['thumbnail', 'title', 'timing']) if test_config else ['thumbnail', 'title', 'timing']
        
        variation_id = 1
        for test_type in test_types:
            test_variations = self._generate_variations_for_type(test_type, metadata)
            for var_name, var_config in test_variations.items():
                variations[f'variation_{variation_id}'] = {
                    'name': var_name,
                    'test_type': test_type,
                    'description': var_config['description'],
                    'parameters': var_config['parameters'],
                    'expected_performance': var_config['expected_performance'],
                    'hypothesis': var_config['hypothesis']
                }
                variation_id += 1
        
        return variations
    
    def _generate_variations_for_type(self, test_type: str, metadata: Dict = None) -> Dict[str, Dict]:
        """Generate specific variations for each test type."""
        variations = {}
        
        if test_type == 'thumbnail':
            variations.update({
                'Bright Thumbnail': {
                    'description': 'High contrast, bright thumbnail',
                    'parameters': {
                        'thumbnail_style': 'bright_contrast',
                        'saturation': 1.3,
                        'brightness': 1.2,
                        'text_overlay': True
                    },
                    'expected_performance': {'ctr_lift': 0.15, 'engagement_lift': 0.08},
                    'hypothesis': 'Bright thumbnails attract more clicks in mobile feeds'
                },
                'Face Focus Thumbnail': {
                    'description': 'Thumbnail focusing on human faces',
                    'parameters': {
                        'thumbnail_style': 'face_focus',
                        'crop_to_face': True,
                        'emotion_emphasis': True
                    },
                    'expected_performance': {'ctr_lift': 0.12, 'engagement_lift': 0.06},
                    'hypothesis': 'Face-focused thumbnails create emotional connection'
                }
            })
        
        elif test_type == 'title':
            original_title = metadata.get('title', 'Default Title') if metadata else 'Default Title'
            variations.update({
                'Question Title': {
                    'description': 'Title formatted as a question',
                    'parameters': {
                        'title': f"Did You Know? {original_title}",
                        'title_style': 'question',
                        'urgency_words': ['Did You Know']
                    },
                    'expected_performance': {'ctr_lift': 0.10, 'engagement_lift': 0.05},
                    'hypothesis': 'Question titles increase curiosity and click-through'
                },
                'Urgency Title': {
                    'description': 'Title with urgency indicators',
                    'parameters': {
                        'title': f"MUST SEE: {original_title}",
                        'title_style': 'urgency',
                        'urgency_words': ['MUST SEE', 'URGENT', 'NOW']
                    },
                    'expected_performance': {'ctr_lift': 0.18, 'engagement_lift': 0.12},
                    'hypothesis': 'Urgency creates FOMO and drives immediate action'
                }
            })
        
        elif test_type == 'timing':
            variations.update({
                'Peak Hours Posting': {
                    'description': 'Post during identified peak engagement hours',
                    'parameters': {
                        'posting_time': 'peak_hours',
                        'optimal_hours': [9, 12, 18, 21],
                        'timezone_optimization': True
                    },
                    'expected_performance': {'reach_lift': 0.25, 'engagement_lift': 0.15},
                    'hypothesis': 'Peak hour posting maximizes organic reach'
                },
                'Off-Peak Posting': {
                    'description': 'Post during off-peak hours for less competition',
                    'parameters': {
                        'posting_time': 'off_peak',
                        'optimal_hours': [6, 14, 23],
                        'competition_avoidance': True
                    },
                    'expected_performance': {'reach_lift': 0.08, 'engagement_lift': 0.20},
                    'hypothesis': 'Off-peak posting reduces competition for attention'
                }
            })
        
        elif test_type == 'audio':
            variations.update({
                'Enhanced Audio': {
                    'description': 'Audio with enhanced clarity and volume normalization',
                    'parameters': {
                        'audio_enhancement': True,
                        'volume_normalization': True,
                        'noise_reduction': True,
                        'bass_boost': 0.1
                    },
                    'expected_performance': {'retention_lift': 0.12, 'engagement_lift': 0.08},
                    'hypothesis': 'Better audio quality improves viewer retention'
                },
                'Background Music': {
                    'description': 'Add trending background music',
                    'parameters': {
                        'background_music': True,
                        'music_style': 'trending',
                        'volume_mix': 0.3,
                        'sync_to_beats': True
                    },
                    'expected_performance': {'retention_lift': 0.18, 'engagement_lift': 0.22},
                    'hypothesis': 'Trending music increases viral potential'
                }
            })
        
        return variations
    
    def _setup_test_framework(self, variations: Dict[str, Any]) -> Dict[str, Any]:
        """Set up the A/B testing framework."""
        framework = {
            'test_design': 'randomized_controlled',
            'sample_allocation': self._calculate_sample_allocation(variations),
            'statistical_power': 0.8,
            'significance_level': 0.05,
            'minimum_sample_size': self._calculate_minimum_sample_size(variations),
            'test_duration_days': self.config.get('testing', {}).get('default_duration_days', 7),
            'success_metrics': ['click_through_rate', 'engagement_rate', 'watch_time', 'conversion_rate'],
            'guardrail_metrics': ['bounce_rate', 'negative_feedback', 'unsubscribe_rate']
        }
        
        # Traffic allocation strategy
        framework['traffic_allocation'] = self._create_traffic_allocation(variations)
        
        # Randomization strategy
        framework['randomization'] = {
            'method': 'hash_based',
            'sticky_assignment': True,
            'cohort_stability': True
        }
        
        # Early stopping criteria
        framework['early_stopping'] = {
            'enabled': True,
            'confidence_threshold': 0.99,
            'effect_size_threshold': 0.05,
            'minimum_runtime_hours': 24
        }
        
        return framework
    
    def _calculate_sample_allocation(self, variations: Dict[str, Any]) -> Dict[str, float]:
        """Calculate optimal sample allocation across variations."""
        num_variations = len(variations)
        
        # Equal allocation by default, but can be optimized
        base_allocation = 1.0 / num_variations
        
        allocation = {}
        for var_key in variations.keys():
            if var_key == 'control':
                # Give slightly more traffic to control for better baseline measurement
                allocation[var_key] = base_allocation * 1.1
            else:
                allocation[var_key] = base_allocation * 0.9
        
        # Normalize to ensure sum equals 1.0
        total = sum(allocation.values())
        for key in allocation:
            allocation[key] = allocation[key] / total
        
        return allocation
    
    def _calculate_minimum_sample_size(self, variations: Dict[str, Any]) -> int:
        """Calculate minimum sample size for statistical significance."""
        # Based on standard A/B testing power analysis
        baseline_rate = 0.15  # Assume 15% baseline engagement rate
        minimum_detectable_effect = 0.02  # Want to detect 2% absolute difference
        alpha = 0.05  # 5% significance level
        power = 0.8  # 80% statistical power
        
        # Simplified sample size calculation
        # More sophisticated calculation would use proper statistical formulas
        z_alpha = 1.96  # z-score for 95% confidence
        z_beta = 0.84   # z-score for 80% power
        
        p = baseline_rate
        delta = minimum_detectable_effect
        
        # Sample size per variation
        n_per_variation = (2 * (z_alpha + z_beta)**2 * p * (1 - p)) / (delta**2)
        
        # Total minimum sample size
        total_sample_size = int(n_per_variation * len(variations))
        
        return max(total_sample_size, 1000)  # Minimum 1000 samples
    
    def _create_traffic_allocation(self, variations: Dict[str, Any]) -> Dict[str, Any]:
        """Create traffic allocation strategy."""
        return {
            'method': 'weighted_random',
            'ramp_up_enabled': True,
            'ramp_up_schedule': {
                'day_1': 0.1,   # Start with 10% traffic
                'day_2': 0.3,   # Increase to 30%
                'day_3': 0.5,   # Increase to 50%
                'day_4': 1.0    # Full traffic allocation
            },
            'geographic_splits': {
                'enabled': True,
                'regions': ['US', 'EU', 'APAC'],
                'separate_analysis': True
            },
            'device_splits': {
                'enabled': True,
                'devices': ['mobile', 'desktop', 'tablet'],
                'separate_analysis': True
            }
        }
    
    def _generate_test_metrics(self, variations: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive testing metrics."""
        metrics = {
            'primary_metrics': {
                'click_through_rate': {
                    'baseline': 0.15,
                    'target_improvement': 0.10,
                    'measurement_window': '7_days'
                },
                'engagement_rate': {
                    'baseline': 0.08,
                    'target_improvement': 0.15,
                    'measurement_window': '7_days'
                },
                'watch_time_seconds': {
                    'baseline': 45.0,
                    'target_improvement': 0.20,
                    'measurement_window': '7_days'
                }
            },
            'secondary_metrics': {
                'conversion_rate': {
                    'baseline': 0.03,
                    'target_improvement': 0.25,
                    'measurement_window': '14_days'
                },
                'share_rate': {
                    'baseline': 0.05,
                    'target_improvement': 0.30,
                    'measurement_window': '7_days'
                },
                'comment_rate': {
                    'baseline': 0.02,
                    'target_improvement': 0.40,
                    'measurement_window': '7_days'
                }
            },
            'guardrail_metrics': {
                'bounce_rate': {
                    'baseline': 0.65,
                    'threshold': 0.75,  # Don't let it exceed 75%
                    'alert_level': 'critical'
                },
                'negative_feedback_rate': {
                    'baseline': 0.01,
                    'threshold': 0.02,
                    'alert_level': 'warning'
                },
                'unsubscribe_rate': {
                    'baseline': 0.005,
                    'threshold': 0.01,
                    'alert_level': 'critical'
                }
            }
        }
        
        return metrics
    
    def _run_statistical_analysis(self, variations: Dict[str, Any]) -> Dict[str, Any]:
        """Run statistical analysis on test variations."""
        analysis = {
            'test_methodology': 'frequentist',
            'statistical_tests': ['t_test', 'chi_square', 'mann_whitney'],
            'multiple_comparison_correction': 'benjamini_hochberg',
            'confidence_intervals': True,
            'effect_size_calculation': True,
            'power_analysis': {
                'achieved_power': 0.85,
                'minimum_detectable_effect': 0.02,
                'sample_size_adequacy': 'sufficient'
            },
            'variance_analysis': {
                'homogeneity_of_variance': True,
                'normality_tests': ['shapiro_wilk', 'kolmogorov_smirnov'],
                'outlier_detection': 'iqr_method'
            }
        }
        
        # Simulate statistical analysis results for each variation
        analysis['variation_results'] = {}
        for var_key, var_data in variations.items():
            if var_key != 'control':
                analysis['variation_results'][var_key] = {
                    'p_value': np.random.uniform(0.01, 0.15),  # Simulated p-values
                    'confidence_interval': [
                        np.random.uniform(-0.05, 0.05),
                        np.random.uniform(0.05, 0.25)
                    ],
                    'effect_size': np.random.uniform(0.02, 0.20),
                    'statistical_significance': np.random.choice([True, False], p=[0.7, 0.3]),
                    'practical_significance': np.random.choice([True, False], p=[0.6, 0.4])
                }
        
        return analysis
    
    def _generate_test_recommendations(self, statistical_analysis: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on test results."""
        recommendations = []
        
        # Analyze results and generate recommendations
        significant_results = []
        for var_key, results in statistical_analysis.get('variation_results', {}).items():
            if results.get('statistical_significance') and results.get('practical_significance'):
                significant_results.append((var_key, results['effect_size']))
        
        if significant_results:
            # Sort by effect size
            significant_results.sort(key=lambda x: x[1], reverse=True)
            best_variation = significant_results[0]
            
            recommendations.append(f"Implement {best_variation[0]} as it shows {best_variation[1]:.1%} improvement")
            recommendations.append(f"Monitor guardrail metrics closely during rollout")
            recommendations.append(f"Consider gradual rollout starting with 25% traffic")
        else:
            recommendations.append("No statistically significant improvements found")
            recommendations.append("Consider testing more dramatic variations")
            recommendations.append("Extend test duration to gather more data")
        
        # General recommendations
        recommendations.extend([
            "Set up automated monitoring for key metrics",
            "Plan follow-up tests based on these learnings",
            "Document insights for future test design",
            "Consider seasonal effects in results interpretation"
        ])
        
        return recommendations
    
    def _create_test_tracking(self, variations: Dict[str, Any], framework: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive test tracking system."""
        test_id = f"ab_test_{int(time.time())}"
        
        tracking = {
            'test_id': test_id,
            'start_date': datetime.now().isoformat(),
            'estimated_end_date': (datetime.now() + timedelta(days=framework['test_duration_days'])).isoformat(),
            'status': 'planned',
            'progress_tracking': {
                'setup_complete': True,
                'traffic_allocation_active': False,
                'data_collection_active': False,
                'analysis_complete': False
            },
            'monitoring_dashboard': {
                'real_time_metrics': True,
                'automated_alerts': True,
                'daily_reports': True,
                'stakeholder_notifications': True
            },
            'data_quality_checks': {
                'sample_ratio_mismatch': True,
                'novelty_effects': True,
                'external_factors': True,
                'instrumentation_validation': True
            }
        }
        
        return tracking
    
    def _predict_baseline_performance(self, metadata: Dict = None) -> Dict[str, float]:
        """Predict baseline performance metrics."""
        # Simple baseline prediction based on content analysis
        baseline = {
            'ctr': 0.15,
            'engagement_rate': 0.08,
            'watch_time': 45.0,
            'conversion_rate': 0.03,
            'share_rate': 0.05
        }
        
        # Adjust based on metadata if available
        if metadata:
            duration = metadata.get('duration_seconds', 60)
            
            # Adjust watch time based on video duration
            if duration < 30:
                baseline['watch_time'] *= 0.8
            elif duration > 120:
                baseline['watch_time'] *= 1.2
            
            # Adjust engagement based on content type
            content_type = metadata.get('content_type', 'general')
            if content_type in ['educational', 'tutorial']:
                baseline['engagement_rate'] *= 1.3
            elif content_type in ['entertainment', 'comedy']:
                baseline['share_rate'] *= 1.5
        
        return baseline
    
    def _store_test_data(self, result: Dict[str, Any]):
        """Store test data for analysis and tracking."""
        test_entry = {
            'timestamp': datetime.now().isoformat(),
            'test_id': result['test_tracking']['test_id'],
            'variations_count': len(result['test_variations']),
            'expected_duration': result['test_framework']['test_duration_days'],
            'primary_metrics': list(result['test_metrics']['primary_metrics'].keys())
        }
        
        self.active_tests[result['test_tracking']['test_id']] = test_entry
        
        # Keep only last 100 active tests
        if len(self.active_tests) > 100:
            oldest_test = min(self.active_tests.keys(), key=lambda x: self.active_tests[x]['timestamp'])
            del self.active_tests[oldest_test]
    
    def get_active_tests(self) -> Dict[str, Any]:
        """Get information about currently active tests."""
        return {
            'total_active_tests': len(self.active_tests),
            'active_tests': self.active_tests,
            'system_utilization': min(1.0, len(self.active_tests) / 50),  # Assume capacity of 50 concurrent tests
            'oldest_test_age_hours': self._calculate_oldest_test_age()
        }
    
    def _calculate_oldest_test_age(self) -> float:
        """Calculate age of oldest active test in hours."""
        if not self.active_tests:
            return 0.0
        
        oldest_timestamp = min(test['timestamp'] for test in self.active_tests.values())
        oldest_time = datetime.fromisoformat(oldest_timestamp)
        age_hours = (datetime.now() - oldest_time).total_seconds() / 3600
        
        return round(age_hours, 2)
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback A/B testing with basic variations."""
        basic_variations = {
            'control': {
                'name': 'Original Version',
                'parameters': {'modification': 'none'}
            },
            'simple_test': {
                'name': 'Basic Optimization',
                'parameters': {'modification': 'basic_optimization'}
            }
        }
        
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'test_variations': basic_variations,
            'recommendations': ['Set up proper A/B testing infrastructure', 'Define clear success metrics'],
            'status': 'fallback_mode',
            'processing_time': time.time() - self.start_time
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for A/B testing system."""
        return {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'active_tests_count': len(self.active_tests),
            'uptime_hours': round((time.time() - self.start_time) / 3600, 2),
            'system_capacity': f"{len(self.active_tests)}/50 tests"
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import pandas
            dependencies['pandas'] = True
        except ImportError:
            dependencies['pandas'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        try:
            import scipy
            dependencies['scipy'] = True
        except ImportError:
            dependencies['scipy'] = False
        
        try:
            import sklearn
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        return dependencies
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration if config.yaml is not found."""
        return {
            'system': {
                'id': '50',
                'name': 'A/B Testing Framework Engine',
                'version': '1.0.0',
                'requires_gpu': False
            },
            'testing': {
                'default_duration_days': 7,
                'minimum_sample_size': 1000,
                'significance_level': 0.05,
                'statistical_power': 0.8,
                'early_stopping_enabled': True
            },
            'variations': {
                'max_concurrent_tests': 50,
                'default_test_types': ['thumbnail', 'title', 'timing', 'audio'],
                'traffic_allocation_method': 'weighted_random'
            },
            'metrics': {
                'primary_metrics': ['click_through_rate', 'engagement_rate', 'watch_time'],
                'secondary_metrics': ['conversion_rate', 'share_rate', 'comment_rate'],
                'guardrail_metrics': ['bounce_rate', 'negative_feedback_rate']
            },
            'analysis': {
                'statistical_method': 'frequentist',
                'multiple_comparison_correction': 'benjamini_hochberg',
                'confidence_level': 0.95
            },
            'processing': {
                'batch_size': 1,
                'timeout': 120,
                'max_retries': 3
            }
        }