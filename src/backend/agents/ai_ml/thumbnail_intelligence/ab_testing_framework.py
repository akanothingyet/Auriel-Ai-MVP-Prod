"""
A/B Thumbnail Testing Framework
Advanced statistical testing framework for thumbnail performance optimization
"""

import numpy as np
import pandas as pd
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from scipy import stats
from scipy.stats import chi2_contingency, ttest_ind, mannwhitneyu
import json
import uuid
import asyncio
import sqlite3

logger = logging.getLogger(__name__)

@dataclass
class ThumbnailVariant:
    """A/B test thumbnail variant"""
    variant_id: str
    name: str
    image_path: str
    thumbnail_data: Dict[str, Any]
    metadata: Dict[str, Any] = field(default_factory=dict)
    
@dataclass
class TestMetrics:
    """Performance metrics for a thumbnail variant"""
    impressions: int = 0
    clicks: int = 0
    ctr: float = 0.0
    engagement_time: float = 0.0
    bounce_rate: float = 0.0
    conversion_rate: float = 0.0
    revenue: float = 0.0
    
@dataclass
class ABTestResult:
    """Statistical test result"""
    test_id: str
    winner: Optional[str]
    confidence_level: float
    p_value: float
    effect_size: float
    statistical_power: float
    test_type: str
    significance_reached: bool
    recommendation: str
    detailed_results: Dict[str, Any]
    
@dataclass
class TestConfiguration:
    """A/B test configuration"""
    test_name: str
    platform: str
    target_audience: Dict[str, Any]
    success_metrics: List[str]
    test_duration: int  # days
    minimum_sample_size: int
    significance_level: float = 0.05
    power: float = 0.8
    expected_effect_size: float = 0.1

class ABTestingFramework:
    """Advanced A/B testing framework for thumbnails"""
    
    def __init__(self, database_path: str = "thumbnail_ab_tests.db", config: Dict = None):
        self.config = config or {}
        self.database_path = database_path
        self.setup_database()
        self.active_tests = {}
        
    def setup_database(self):
        """Setup SQLite database for test data storage"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            # Tests table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ab_tests (
                    test_id TEXT PRIMARY KEY,
                    test_name TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'active',
                    configuration TEXT,
                    results TEXT
                )
            ''')
            
            # Variants table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS test_variants (
                    variant_id TEXT PRIMARY KEY,
                    test_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    image_path TEXT,
                    thumbnail_data TEXT,
                    metadata TEXT,
                    FOREIGN KEY (test_id) REFERENCES ab_tests (test_id)
                )
            ''')
            
            # Metrics table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS variant_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    variant_id TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    impressions INTEGER DEFAULT 0,
                    clicks INTEGER DEFAULT 0,
                    engagement_time REAL DEFAULT 0.0,
                    bounce_rate REAL DEFAULT 0.0,
                    conversion_rate REAL DEFAULT 0.0,
                    revenue REAL DEFAULT 0.0,
                    FOREIGN KEY (variant_id) REFERENCES test_variants (variant_id)
                )
            ''')
            
            # Individual events for detailed analysis
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS test_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    variant_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    user_id TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    properties TEXT,
                    FOREIGN KEY (variant_id) REFERENCES test_variants (variant_id)
                )
            ''')
            
            conn.commit()
            conn.close()
            logger.info("Database initialized successfully")
            
        except Exception as e:
            logger.error(f"Database setup failed: {e}")
    
    def create_ab_test(self, config: TestConfiguration, variants: List[ThumbnailVariant]) -> str:
        """Create a new A/B test"""
        try:
            test_id = str(uuid.uuid4())
            
            # Store test configuration
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO ab_tests (test_id, test_name, platform, configuration)
                VALUES (?, ?, ?, ?)
            ''', (
                test_id,
                config.test_name,
                config.platform,
                json.dumps(config.__dict__)
            ))
            
            # Store variants
            for variant in variants:
                cursor.execute('''
                    INSERT INTO test_variants (variant_id, test_id, name, image_path, thumbnail_data, metadata)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    variant.variant_id,
                    test_id,
                    variant.name,
                    variant.image_path,
                    json.dumps(variant.thumbnail_data),
                    json.dumps(variant.metadata)
                ))
                
                # Initialize metrics
                cursor.execute('''
                    INSERT INTO variant_metrics (variant_id) VALUES (?)
                ''', (variant.variant_id,))
            
            conn.commit()
            conn.close()
            
            # Add to active tests
            self.active_tests[test_id] = {
                'config': config,
                'variants': variants,
                'created_at': datetime.now()
            }
            
            logger.info(f"Created A/B test {test_id} with {len(variants)} variants")
            return test_id
            
        except Exception as e:
            logger.error(f"A/B test creation failed: {e}")
            return ""
    
    def record_impression(self, variant_id: str, user_id: str = None, 
                         properties: Dict = None) -> bool:
        """Record a thumbnail impression"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            # Record event
            cursor.execute('''
                INSERT INTO test_events (variant_id, event_type, user_id, properties)
                VALUES (?, ?, ?, ?)
            ''', (
                variant_id,
                'impression',
                user_id,
                json.dumps(properties or {})
            ))
            
            # Update metrics
            cursor.execute('''
                UPDATE variant_metrics 
                SET impressions = impressions + 1,
                    timestamp = CURRENT_TIMESTAMP
                WHERE variant_id = ?
            ''', (variant_id,))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Impression recording failed: {e}")
            return False
    
    def record_click(self, variant_id: str, user_id: str = None,
                    properties: Dict = None) -> bool:
        """Record a thumbnail click"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            # Record event
            cursor.execute('''
                INSERT INTO test_events (variant_id, event_type, user_id, properties)
                VALUES (?, ?, ?, ?)
            ''', (
                variant_id,
                'click',
                user_id,
                json.dumps(properties or {})
            ))
            
            # Update metrics
            cursor.execute('''
                UPDATE variant_metrics 
                SET clicks = clicks + 1,
                    timestamp = CURRENT_TIMESTAMP
                WHERE variant_id = ?
            ''', (variant_id,))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Click recording failed: {e}")
            return False
    
    def record_engagement(self, variant_id: str, engagement_time: float,
                         user_id: str = None, properties: Dict = None) -> bool:
        """Record engagement metrics"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            # Record event
            event_properties = properties or {}
            event_properties['engagement_time'] = engagement_time
            
            cursor.execute('''
                INSERT INTO test_events (variant_id, event_type, user_id, properties)
                VALUES (?, ?, ?, ?)
            ''', (
                variant_id,
                'engagement',
                user_id,
                json.dumps(event_properties)
            ))
            
            # Update average engagement time
            cursor.execute('''
                SELECT engagement_time FROM variant_metrics WHERE variant_id = ?
            ''', (variant_id,))
            
            result = cursor.fetchone()
            if result:
                current_avg = result[0]
                # Simple moving average update (could be improved)
                new_avg = (current_avg * 0.9) + (engagement_time * 0.1)
                
                cursor.execute('''
                    UPDATE variant_metrics 
                    SET engagement_time = ?,
                        timestamp = CURRENT_TIMESTAMP
                    WHERE variant_id = ?
                ''', (new_avg, variant_id))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Engagement recording failed: {e}")
            return False
    
    def get_variant_metrics(self, variant_id: str) -> Optional[TestMetrics]:
        """Get current metrics for a variant"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT impressions, clicks, engagement_time, bounce_rate, 
                       conversion_rate, revenue
                FROM variant_metrics
                WHERE variant_id = ?
            ''', (variant_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                impressions, clicks, engagement_time, bounce_rate, conversion_rate, revenue = result
                ctr = clicks / impressions if impressions > 0 else 0.0
                
                return TestMetrics(
                    impressions=impressions,
                    clicks=clicks,
                    ctr=ctr,
                    engagement_time=engagement_time,
                    bounce_rate=bounce_rate,
                    conversion_rate=conversion_rate,
                    revenue=revenue
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Metrics retrieval failed: {e}")
            return None
    
    def analyze_test_results(self, test_id: str, 
                           primary_metric: str = 'ctr') -> ABTestResult:
        """Analyze A/B test results with statistical significance"""
        try:
            # Get test configuration
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT configuration FROM ab_tests WHERE test_id = ?
            ''', (test_id,))
            
            config_result = cursor.fetchone()
            if not config_result:
                raise ValueError(f"Test {test_id} not found")
            
            config_data = json.loads(config_result[0])
            
            # Get all variants for this test
            cursor.execute('''
                SELECT variant_id, name FROM test_variants WHERE test_id = ?
            ''', (test_id,))
            
            variants = cursor.fetchall()
            conn.close()
            
            if len(variants) < 2:
                raise ValueError("Need at least 2 variants for A/B test analysis")
            
            # Collect metrics for each variant
            variant_data = {}
            for variant_id, name in variants:
                metrics = self.get_variant_metrics(variant_id)
                if metrics:
                    variant_data[name] = {
                        'variant_id': variant_id,
                        'metrics': metrics
                    }
            
            # Perform statistical analysis
            if primary_metric == 'ctr':
                return self._analyze_ctr_test(test_id, variant_data, config_data)
            elif primary_metric == 'engagement_time':
                return self._analyze_continuous_metric_test(
                    test_id, variant_data, config_data, 'engagement_time'
                )
            elif primary_metric == 'conversion_rate':
                return self._analyze_conversion_test(test_id, variant_data, config_data)
            else:
                return self._analyze_ctr_test(test_id, variant_data, config_data)  # Default
            
        except Exception as e:
            logger.error(f"Test analysis failed: {e}")
            return self._default_ab_result(test_id, str(e))
    
    def _analyze_ctr_test(self, test_id: str, variant_data: Dict, 
                         config: Dict) -> ABTestResult:
        """Analyze CTR-based A/B test"""
        try:
            significance_level = config.get('significance_level', 0.05)
            
            # Prepare data for chi-square test
            variant_names = list(variant_data.keys())
            clicks = [variant_data[name]['metrics'].clicks for name in variant_names]
            impressions = [variant_data[name]['metrics'].impressions for name in variant_names]
            non_clicks = [imp - clk for imp, clk in zip(impressions, clicks)]
            
            # Check minimum sample size
            min_sample_size = config.get('minimum_sample_size', 1000)
            if any(imp < min_sample_size for imp in impressions):
                return ABTestResult(
                    test_id=test_id,
                    winner=None,
                    confidence_level=0.0,
                    p_value=1.0,
                    effect_size=0.0,
                    statistical_power=0.0,
                    test_type='chi_square_ctr',
                    significance_reached=False,
                    recommendation="Insufficient sample size. Continue collecting data.",
                    detailed_results=self._format_detailed_results(variant_data)
                )
            
            # Chi-square test for independence
            contingency_table = np.array([clicks, non_clicks])
            chi2, p_value, dof, expected = chi2_contingency(contingency_table)
            
            # Calculate effect size (Cramér's V)
            total_n = sum(impressions)
            effect_size = np.sqrt(chi2 / (total_n * (min(len(variant_names), 2) - 1)))
            
            # Determine winner
            ctrs = [clk/imp if imp > 0 else 0 for clk, imp in zip(clicks, impressions)]
            best_ctr_idx = np.argmax(ctrs)
            winner = variant_names[best_ctr_idx]
            
            # Calculate confidence level
            confidence_level = 1 - p_value
            significance_reached = p_value < significance_level
            
            # Statistical power calculation (simplified)
            statistical_power = self._calculate_statistical_power(
                impressions, clicks, significance_level
            )
            
            # Generate recommendation
            if significance_reached:
                ctr_improvement = (max(ctrs) - min(ctrs)) / max(min(ctrs), 0.001) * 100
                recommendation = f"Winner: {winner}. CTR improvement: {ctr_improvement:.1f}%"
            else:
                recommendation = "No significant difference detected. Consider longer test duration."
            
            return ABTestResult(
                test_id=test_id,
                winner=winner if significance_reached else None,
                confidence_level=confidence_level,
                p_value=p_value,
                effect_size=effect_size,
                statistical_power=statistical_power,
                test_type='chi_square_ctr',
                significance_reached=significance_reached,
                recommendation=recommendation,
                detailed_results=self._format_detailed_results(variant_data)
            )
            
        except Exception as e:
            logger.error(f"CTR analysis failed: {e}")
            return self._default_ab_result(test_id, str(e))
    
    def _analyze_continuous_metric_test(self, test_id: str, variant_data: Dict,
                                      config: Dict, metric_name: str) -> ABTestResult:
        """Analyze continuous metric (e.g., engagement time) A/B test"""
        try:
            significance_level = config.get('significance_level', 0.05)
            variant_names = list(variant_data.keys())
            
            if len(variant_names) != 2:
                raise ValueError("Continuous metric analysis currently supports only 2 variants")
            
            # Get raw data for t-test
            variant_a_data = self._get_engagement_data(variant_data[variant_names[0]]['variant_id'])
            variant_b_data = self._get_engagement_data(variant_data[variant_names[1]]['variant_id'])
            
            if len(variant_a_data) < 30 or len(variant_b_data) < 30:
                # Use Mann-Whitney U test for small samples
                statistic, p_value = mannwhitneyu(variant_a_data, variant_b_data, alternative='two-sided')
                test_type = 'mann_whitney_u'
            else:
                # Use t-test for larger samples
                statistic, p_value = ttest_ind(variant_a_data, variant_b_data)
                test_type = 'independent_t_test'
            
            # Calculate effect size (Cohen's d for t-test)
            mean_a = np.mean(variant_a_data)
            mean_b = np.mean(variant_b_data)
            pooled_std = np.sqrt(((np.std(variant_a_data, ddof=1)**2 * (len(variant_a_data)-1)) + 
                                (np.std(variant_b_data, ddof=1)**2 * (len(variant_b_data)-1))) /
                               (len(variant_a_data) + len(variant_b_data) - 2))
            effect_size = abs(mean_a - mean_b) / pooled_std if pooled_std > 0 else 0
            
            # Determine winner
            winner = variant_names[0] if mean_a > mean_b else variant_names[1]
            significance_reached = p_value < significance_level
            confidence_level = 1 - p_value
            
            # Statistical power (simplified calculation)
            statistical_power = 0.8 if significance_reached else 0.5  # Placeholder
            
            # Generate recommendation
            if significance_reached:
                improvement = abs(mean_a - mean_b) / max(min(mean_a, mean_b), 0.001) * 100
                recommendation = f"Winner: {winner}. {metric_name} improvement: {improvement:.1f}%"
            else:
                recommendation = f"No significant difference in {metric_name}. Continue testing."
            
            return ABTestResult(
                test_id=test_id,
                winner=winner if significance_reached else None,
                confidence_level=confidence_level,
                p_value=p_value,
                effect_size=effect_size,
                statistical_power=statistical_power,
                test_type=test_type,
                significance_reached=significance_reached,
                recommendation=recommendation,
                detailed_results=self._format_detailed_results(variant_data)
            )
            
        except Exception as e:
            logger.error(f"Continuous metric analysis failed: {e}")
            return self._default_ab_result(test_id, str(e))
    
    def _analyze_conversion_test(self, test_id: str, variant_data: Dict,
                               config: Dict) -> ABTestResult:
        """Analyze conversion rate A/B test"""
        try:
            # Similar to CTR test but using conversion events
            significance_level = config.get('significance_level', 0.05)
            
            variant_names = list(variant_data.keys())
            conversions = [int(variant_data[name]['metrics'].conversion_rate * 
                             variant_data[name]['metrics'].impressions) 
                          for name in variant_names]
            impressions = [variant_data[name]['metrics'].impressions for name in variant_names]
            non_conversions = [imp - conv for imp, conv in zip(impressions, conversions)]
            
            # Chi-square test
            contingency_table = np.array([conversions, non_conversions])
            chi2, p_value, dof, expected = chi2_contingency(contingency_table)
            
            # Effect size
            total_n = sum(impressions)
            effect_size = np.sqrt(chi2 / (total_n * (min(len(variant_names), 2) - 1)))
            
            # Winner determination
            conversion_rates = [conv/imp if imp > 0 else 0 
                              for conv, imp in zip(conversions, impressions)]
            best_conversion_idx = np.argmax(conversion_rates)
            winner = variant_names[best_conversion_idx]
            
            significance_reached = p_value < significance_level
            confidence_level = 1 - p_value
            statistical_power = 0.8 if significance_reached else 0.5
            
            if significance_reached:
                improvement = ((max(conversion_rates) - min(conversion_rates)) / 
                             max(min(conversion_rates), 0.001) * 100)
                recommendation = f"Winner: {winner}. Conversion improvement: {improvement:.1f}%"
            else:
                recommendation = "No significant difference in conversion rate."
            
            return ABTestResult(
                test_id=test_id,
                winner=winner if significance_reached else None,
                confidence_level=confidence_level,
                p_value=p_value,
                effect_size=effect_size,
                statistical_power=statistical_power,
                test_type='chi_square_conversion',
                significance_reached=significance_reached,
                recommendation=recommendation,
                detailed_results=self._format_detailed_results(variant_data)
            )
            
        except Exception as e:
            logger.error(f"Conversion analysis failed: {e}")
            return self._default_ab_result(test_id, str(e))
    
    def _get_engagement_data(self, variant_id: str) -> List[float]:
        """Get raw engagement time data for statistical tests"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT properties FROM test_events 
                WHERE variant_id = ? AND event_type = 'engagement'
            ''', (variant_id,))
            
            results = cursor.fetchall()
            conn.close()
            
            engagement_times = []
            for row in results:
                properties = json.loads(row[0])
                if 'engagement_time' in properties:
                    engagement_times.append(float(properties['engagement_time']))
            
            return engagement_times
            
        except Exception as e:
            logger.error(f"Engagement data retrieval failed: {e}")
            return []
    
    def _calculate_statistical_power(self, impressions: List[int], clicks: List[int],
                                   significance_level: float) -> float:
        """Calculate statistical power (simplified)"""
        try:
            # This is a simplified power calculation
            # In practice, you'd want to use proper power analysis libraries
            
            total_impressions = sum(impressions)
            total_clicks = sum(clicks)
            overall_ctr = total_clicks / total_impressions if total_impressions > 0 else 0
            
            # Power increases with sample size and effect size
            power_from_sample_size = min(0.95, total_impressions / 10000.0)
            power_from_effect = min(0.95, abs(max(clicks) - min(clicks)) / max(max(clicks), 1) * 10)
            
            statistical_power = (power_from_sample_size * 0.7 + power_from_effect * 0.3)
            return max(0.1, min(0.99, statistical_power))
            
        except Exception as e:
            logger.error(f"Power calculation failed: {e}")
            return 0.5
    
    def _format_detailed_results(self, variant_data: Dict) -> Dict[str, Any]:
        """Format detailed results for each variant"""
        results = {}
        
        for name, data in variant_data.items():
            metrics = data['metrics']
            results[name] = {
                'variant_id': data['variant_id'],
                'impressions': metrics.impressions,
                'clicks': metrics.clicks,
                'ctr': metrics.ctr,
                'engagement_time': metrics.engagement_time,
                'bounce_rate': metrics.bounce_rate,
                'conversion_rate': metrics.conversion_rate,
                'revenue': metrics.revenue
            }
        
        return results
    
    def _default_ab_result(self, test_id: str, error_msg: str) -> ABTestResult:
        """Create default A/B test result for error cases"""
        return ABTestResult(
            test_id=test_id,
            winner=None,
            confidence_level=0.0,
            p_value=1.0,
            effect_size=0.0,
            statistical_power=0.0,
            test_type='error',
            significance_reached=False,
            recommendation=f"Analysis failed: {error_msg}",
            detailed_results={}
        )
    
    def get_active_tests(self) -> List[Dict[str, Any]]:
        """Get list of active A/B tests"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT test_id, test_name, platform, created_at, status
                FROM ab_tests
                WHERE status = 'active'
                ORDER BY created_at DESC
            ''')
            
            results = cursor.fetchall()
            conn.close()
            
            active_tests = []
            for row in results:
                test_id, test_name, platform, created_at, status = row
                active_tests.append({
                    'test_id': test_id,
                    'test_name': test_name,
                    'platform': platform,
                    'created_at': created_at,
                    'status': status
                })
            
            return active_tests
            
        except Exception as e:
            logger.error(f"Active tests retrieval failed: {e}")
            return []
    
    def stop_test(self, test_id: str, reason: str = "Manual stop") -> bool:
        """Stop an active A/B test"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            # Get final results
            final_results = self.analyze_test_results(test_id)
            
            # Update test status
            cursor.execute('''
                UPDATE ab_tests
                SET status = 'completed',
                    updated_at = CURRENT_TIMESTAMP,
                    results = ?
                WHERE test_id = ?
            ''', (json.dumps(final_results.__dict__), test_id))
            
            conn.commit()
            conn.close()
            
            # Remove from active tests
            if test_id in self.active_tests:
                del self.active_tests[test_id]
            
            logger.info(f"Stopped A/B test {test_id}: {reason}")
            return True
            
        except Exception as e:
            logger.error(f"Test stopping failed: {e}")
            return False
    
    def calculate_sample_size(self, baseline_ctr: float, minimum_detectable_effect: float,
                            significance_level: float = 0.05, power: float = 0.8) -> int:
        """Calculate required sample size for A/B test"""
        try:
            # Simplified sample size calculation for CTR tests
            # This uses the normal approximation formula
            
            from scipy.stats import norm
            
            # Z-scores for significance level and power
            z_alpha = norm.ppf(1 - significance_level/2)
            z_beta = norm.ppf(power)
            
            # Expected CTRs
            ctr_a = baseline_ctr
            ctr_b = baseline_ctr * (1 + minimum_detectable_effect)
            
            # Pooled standard deviation
            p_pooled = (ctr_a + ctr_b) / 2
            
            # Sample size formula
            numerator = (z_alpha + z_beta)**2 * 2 * p_pooled * (1 - p_pooled)
            denominator = (ctr_b - ctr_a)**2
            
            sample_size_per_group = int(np.ceil(numerator / denominator))
            
            # Minimum sample size safeguard
            sample_size_per_group = max(sample_size_per_group, 1000)
            
            return sample_size_per_group
            
        except Exception as e:
            logger.error(f"Sample size calculation failed: {e}")
            return 5000  # Default safe sample size
    
    def generate_test_report(self, test_id: str) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        try:
            # Get test details
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT test_name, platform, created_at, configuration, status
                FROM ab_tests WHERE test_id = ?
            ''', (test_id,))
            
            test_info = cursor.fetchone()
            if not test_info:
                raise ValueError(f"Test {test_id} not found")
            
            test_name, platform, created_at, configuration, status = test_info
            config = json.loads(configuration)
            
            # Get variants
            cursor.execute('''
                SELECT variant_id, name, image_path FROM test_variants WHERE test_id = ?
            ''', (test_id,))
            
            variants = cursor.fetchall()
            conn.close()
            
            # Analyze results
            results = self.analyze_test_results(test_id)
            
            # Create comprehensive report
            report = {
                'test_info': {
                    'test_id': test_id,
                    'test_name': test_name,
                    'platform': platform,
                    'created_at': created_at,
                    'status': status,
                    'configuration': config
                },
                'variants': [
                    {
                        'variant_id': vid,
                        'name': name,
                        'image_path': image_path,
                        'metrics': self.get_variant_metrics(vid).__dict__ if self.get_variant_metrics(vid) else {}
                    }
                    for vid, name, image_path in variants
                ],
                'statistical_analysis': results.__dict__,
                'recommendations': self._generate_recommendations(results, config),
                'generated_at': datetime.now().isoformat()
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            return {'error': str(e)}
    
    def _generate_recommendations(self, results: ABTestResult, config: Dict) -> List[str]:
        """Generate actionable recommendations based on test results"""
        recommendations = []
        
        try:
            if results.significance_reached:
                recommendations.append(f"Implement {results.winner} as the primary thumbnail")
                
                if results.effect_size > 0.2:
                    recommendations.append("Large effect size detected - significant business impact expected")
                elif results.effect_size > 0.1:
                    recommendations.append("Medium effect size - moderate improvement expected")
                else:
                    recommendations.append("Small effect size - marginal improvement")
            
            else:
                recommendations.append("Continue test or increase sample size")
                
                if results.statistical_power < 0.6:
                    recommendations.append("Low statistical power - consider increasing sample size")
                
                if results.p_value > 0.2:
                    recommendations.append("Large p-value suggests minimal difference between variants")
            
            # Additional recommendations based on config
            platform = config.get('platform', '')
            if platform == 'youtube' and results.significance_reached:
                recommendations.append("Consider testing similar thumbnails for other YouTube content")
            elif platform == 'tiktok':
                recommendations.append("Test mobile-optimized versions for better performance")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Recommendations generation failed: {e}")
            return ["Unable to generate recommendations due to analysis error"]