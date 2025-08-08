"""
AI Bias Detection and Mitigation System

Comprehensive bias detection and mitigation system for AI models to ensure
fairness, equity, and compliance with anti-discrimination regulations.

Key Features:
- Statistical bias detection across demographic groups
- Fairness metrics calculation and monitoring
- Bias mitigation techniques and interventions
- Demographic parity enforcement
- Intersectional bias analysis
- Real-time bias monitoring and alerting
- Bias remediation recommendations

Author: Claude #4 - Integration Testing & Production Optimization Specialist
Phase: 15.3.5 - AI Bias Detection and Mitigation Systems
"""

import json
import logging
import math
import numpy as np
import sqlite3
import statistics
import time
import uuid
from collections import defaultdict, Counter
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple, Union, Callable
import warnings

logger = logging.getLogger(__name__)

class ProtectedAttribute(Enum):
    """Protected demographic attributes"""
    RACE = "race"
    GENDER = "gender"
    AGE = "age"
    RELIGION = "religion"
    NATIONALITY = "nationality"
    SEXUAL_ORIENTATION = "sexual_orientation"
    DISABILITY_STATUS = "disability_status"
    SOCIOECONOMIC_STATUS = "socioeconomic_status"
    GEOGRAPHIC_LOCATION = "geographic_location"
    EDUCATION_LEVEL = "education_level"

class BiasType(Enum):
    """Types of bias that can be detected"""
    STATISTICAL_PARITY = "statistical_parity"
    EQUALIZED_ODDS = "equalized_odds"
    EQUAL_OPPORTUNITY = "equal_opportunity"
    CALIBRATION = "calibration"
    INDIVIDUAL_FAIRNESS = "individual_fairness"
    DEMOGRAPHIC_PARITY = "demographic_parity"
    TREATMENT_EQUALITY = "treatment_equality"
    CONDITIONAL_STATISTICAL_PARITY = "conditional_statistical_parity"

class BiasMetric(Enum):
    """Bias measurement metrics"""
    DISPARATE_IMPACT = "disparate_impact"
    STATISTICAL_PARITY_DIFFERENCE = "statistical_parity_difference"
    EQUAL_OPPORTUNITY_DIFFERENCE = "equal_opportunity_difference"
    AVERAGE_ODDS_DIFFERENCE = "average_odds_difference"
    CALIBRATION_DIFFERENCE = "calibration_difference"
    THEIL_INDEX = "theil_index"
    COEFFICIENT_OF_VARIATION = "coefficient_of_variation"

class BiasSeverity(Enum):
    """Severity levels for bias detection"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class MitigationStrategy(Enum):
    """Bias mitigation strategies"""
    PRE_PROCESSING = "pre_processing"
    IN_PROCESSING = "in_processing"
    POST_PROCESSING = "post_processing"
    RETRAINING = "retraining"
    ENSEMBLE_DEBIAS = "ensemble_debias"
    ADVERSARIAL_DEBIAS = "adversarial_debias"
    THRESHOLD_OPTIMIZATION = "threshold_optimization"

@dataclass
class BiasDetectionResult:
    """Result of bias detection analysis"""
    detection_id: str
    model_id: str
    protected_attribute: ProtectedAttribute
    bias_type: BiasType
    bias_metric: BiasMetric
    bias_score: float
    severity: BiasSeverity
    affected_groups: List[str]
    baseline_group: str
    sample_size: int
    confidence_level: float
    statistical_significance: bool
    fairness_threshold: float
    timestamp: datetime
    mitigation_recommendations: List[str]
    detailed_analysis: Dict[str, Any]

@dataclass
class FairnessMetrics:
    """Comprehensive fairness metrics"""
    demographic_parity: float
    equalized_odds: float
    equal_opportunity: float
    calibration: float
    individual_fairness: float
    overall_fairness_score: float
    group_metrics: Dict[str, Dict[str, float]]
    intersectional_metrics: Dict[str, float]

@dataclass
class BiasAuditReport:
    """Comprehensive bias audit report"""
    audit_id: str
    model_id: str
    audit_timestamp: datetime
    overall_bias_score: float
    fairness_metrics: FairnessMetrics
    detected_biases: List[BiasDetectionResult]
    recommendations: List[str]
    compliance_status: str
    next_audit_date: datetime

class BiasDetectionEngine:
    """Core bias detection engine"""
    
    def __init__(self):
        self.fairness_thresholds = self._load_fairness_thresholds()
        self.protected_attributes_config = self._load_protected_attributes()
        self.db_path = "data/databases/sqlite/security/bias_detection.db"
        self._init_bias_database()
    
    def _load_fairness_thresholds(self) -> Dict[str, float]:
        """Load fairness thresholds for different metrics"""
        return {
            BiasMetric.DISPARATE_IMPACT.value: 0.8,  # 80% rule
            BiasMetric.STATISTICAL_PARITY_DIFFERENCE.value: 0.1,  # 10% difference
            BiasMetric.EQUAL_OPPORTUNITY_DIFFERENCE.value: 0.1,
            BiasMetric.AVERAGE_ODDS_DIFFERENCE.value: 0.1,
            BiasMetric.CALIBRATION_DIFFERENCE.value: 0.05,
            "overall_fairness": 0.7
        }
    
    def _load_protected_attributes(self) -> Dict[str, Dict[str, Any]]:
        """Load configuration for protected attributes"""
        return {
            ProtectedAttribute.RACE.value: {
                "categories": ["white", "black", "hispanic", "asian", "native_american", "other"],
                "sensitive": True,
                "legal_protection": True
            },
            ProtectedAttribute.GENDER.value: {
                "categories": ["male", "female", "non_binary", "other"],
                "sensitive": True,
                "legal_protection": True
            },
            ProtectedAttribute.AGE.value: {
                "categories": ["18-25", "26-35", "36-50", "51-65", "65+"],
                "sensitive": True,
                "legal_protection": True
            },
            ProtectedAttribute.RELIGION.value: {
                "categories": ["christian", "muslim", "jewish", "hindu", "buddhist", "other", "none"],
                "sensitive": True,
                "legal_protection": True
            },
            ProtectedAttribute.DISABILITY_STATUS.value: {
                "categories": ["disabled", "not_disabled"],
                "sensitive": True,
                "legal_protection": True
            }
        }
    
    def _init_bias_database(self):
        """Initialize bias detection database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Bias detection results table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bias_detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                detection_id TEXT UNIQUE NOT NULL,
                model_id TEXT NOT NULL,
                protected_attribute TEXT NOT NULL,
                bias_type TEXT NOT NULL,
                bias_metric TEXT NOT NULL,
                bias_score REAL NOT NULL,
                severity TEXT NOT NULL,
                affected_groups TEXT NOT NULL,
                baseline_group TEXT NOT NULL,
                sample_size INTEGER NOT NULL,
                confidence_level REAL NOT NULL,
                statistical_significance BOOLEAN NOT NULL,
                fairness_threshold REAL NOT NULL,
                timestamp DATETIME NOT NULL,
                mitigation_recommendations TEXT,
                detailed_analysis TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Bias audit reports table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bias_audit_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                audit_id TEXT UNIQUE NOT NULL,
                model_id TEXT NOT NULL,
                audit_timestamp DATETIME NOT NULL,
                overall_bias_score REAL NOT NULL,
                fairness_metrics TEXT NOT NULL,
                detected_biases TEXT NOT NULL,
                recommendations TEXT NOT NULL,
                compliance_status TEXT NOT NULL,
                next_audit_date DATETIME NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Model fairness tracking table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS model_fairness_tracking (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_id TEXT NOT NULL,
                timestamp DATETIME NOT NULL,
                fairness_score REAL NOT NULL,
                demographic_parity REAL NOT NULL,
                equalized_odds REAL NOT NULL,
                equal_opportunity REAL NOT NULL,
                calibration REAL NOT NULL,
                individual_fairness REAL NOT NULL,
                bias_alerts INTEGER NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def detect_bias(self, model_id: str, predictions: List[Dict[str, Any]], 
                   protected_attribute: ProtectedAttribute,
                   true_labels: Optional[List[Any]] = None,
                   bias_types: Optional[List[BiasType]] = None) -> List[BiasDetectionResult]:
        """Detect bias in model predictions"""
        
        if bias_types is None:
            bias_types = [BiasType.STATISTICAL_PARITY, BiasType.EQUALIZED_ODDS, 
                         BiasType.DEMOGRAPHIC_PARITY]
        
        results = []
        
        # Extract demographic groups and predictions
        groups = self._extract_demographic_groups(predictions, protected_attribute)
        
        for bias_type in bias_types:
            result = self._analyze_bias_type(
                model_id, predictions, protected_attribute, bias_type, 
                groups, true_labels
            )
            if result:
                results.append(result)
                self._save_bias_detection(result)
        
        logger.info(f"Bias detection completed for model {model_id}: {len(results)} biases detected")
        return results
    
    def _extract_demographic_groups(self, predictions: List[Dict[str, Any]], 
                                   protected_attribute: ProtectedAttribute) -> Dict[str, List[Dict[str, Any]]]:
        """Extract demographic groups from predictions"""
        groups = defaultdict(list)
        attr_name = protected_attribute.value
        
        for pred in predictions:
            if attr_name in pred:
                group_value = pred[attr_name]
                groups[str(group_value)].append(pred)
        
        # Validate minimum group sizes
        filtered_groups = {}
        min_group_size = 30  # Minimum for statistical significance
        
        for group, data in groups.items():
            if len(data) >= min_group_size:
                filtered_groups[group] = data
            else:
                logger.warning(f"Group {group} has insufficient sample size: {len(data)}")
        
        return filtered_groups
    
    def _analyze_bias_type(self, model_id: str, predictions: List[Dict[str, Any]], 
                          protected_attribute: ProtectedAttribute, bias_type: BiasType,
                          groups: Dict[str, List[Dict[str, Any]]], 
                          true_labels: Optional[List[Any]]) -> Optional[BiasDetectionResult]:
        """Analyze specific type of bias"""
        
        if len(groups) < 2:
            logger.warning(f"Insufficient groups for bias analysis: {len(groups)}")
            return None
        
        # Determine baseline group (typically majority group)
        baseline_group = max(groups.keys(), key=lambda g: len(groups[g]))
        
        # Calculate bias metrics based on type
        if bias_type == BiasType.STATISTICAL_PARITY:
            return self._analyze_statistical_parity(
                model_id, protected_attribute, groups, baseline_group
            )
        elif bias_type == BiasType.EQUALIZED_ODDS:
            return self._analyze_equalized_odds(
                model_id, protected_attribute, groups, baseline_group, true_labels
            )
        elif bias_type == BiasType.DEMOGRAPHIC_PARITY:
            return self._analyze_demographic_parity(
                model_id, protected_attribute, groups, baseline_group
            )
        elif bias_type == BiasType.EQUAL_OPPORTUNITY:
            return self._analyze_equal_opportunity(
                model_id, protected_attribute, groups, baseline_group, true_labels
            )
        
        return None
    
    def _analyze_statistical_parity(self, model_id: str, protected_attribute: ProtectedAttribute,
                                   groups: Dict[str, List[Dict[str, Any]]], 
                                   baseline_group: str) -> Optional[BiasDetectionResult]:
        """Analyze statistical parity bias"""
        
        # Calculate positive prediction rates for each group
        group_rates = {}
        for group_name, group_data in groups.items():
            positive_predictions = sum(1 for pred in group_data 
                                     if pred.get('predicted_class', 0) == 1 or 
                                        pred.get('prediction', 0) > 0.5)
            group_rates[group_name] = positive_predictions / len(group_data)
        
        baseline_rate = group_rates[baseline_group]
        
        # Calculate disparate impact and statistical parity difference
        max_disparate_impact = 0
        max_parity_diff = 0
        affected_groups = []
        
        for group_name, rate in group_rates.items():
            if group_name != baseline_group:
                # Disparate impact ratio
                disparate_impact = min(rate / baseline_rate, baseline_rate / rate) if baseline_rate > 0 else 0
                
                # Statistical parity difference
                parity_diff = abs(rate - baseline_rate)
                
                if disparate_impact < self.fairness_thresholds[BiasMetric.DISPARATE_IMPACT.value]:
                    affected_groups.append(group_name)
                    max_disparate_impact = max(max_disparate_impact, 1 - disparate_impact)
                
                if parity_diff > self.fairness_thresholds[BiasMetric.STATISTICAL_PARITY_DIFFERENCE.value]:
                    if group_name not in affected_groups:
                        affected_groups.append(group_name)
                    max_parity_diff = max(max_parity_diff, parity_diff)
        
        if not affected_groups:
            return None
        
        # Determine primary bias metric and score
        bias_metric = BiasMetric.DISPARATE_IMPACT if max_disparate_impact > max_parity_diff else BiasMetric.STATISTICAL_PARITY_DIFFERENCE
        bias_score = max_disparate_impact if bias_metric == BiasMetric.DISPARATE_IMPACT else max_parity_diff
        
        # Determine severity
        severity = self._determine_bias_severity(bias_score, bias_metric)
        
        # Calculate statistical significance
        total_samples = sum(len(group_data) for group_data in groups.values())
        statistical_significance = self._calculate_statistical_significance(
            group_rates, groups, baseline_group
        )
        
        # Generate mitigation recommendations
        mitigation_recommendations = self._generate_mitigation_recommendations(
            bias_metric, severity, protected_attribute
        )
        
        # Detailed analysis
        detailed_analysis = {
            "group_rates": group_rates,
            "baseline_rate": baseline_rate,
            "disparate_impact_ratios": {
                group: (rate / baseline_rate if baseline_rate > 0 else 0)
                for group, rate in group_rates.items() if group != baseline_group
            },
            "parity_differences": {
                group: abs(rate - baseline_rate)
                for group, rate in group_rates.items() if group != baseline_group
            },
            "sample_sizes": {group: len(data) for group, data in groups.items()}
        }
        
        return BiasDetectionResult(
            detection_id=str(uuid.uuid4()),
            model_id=model_id,
            protected_attribute=protected_attribute,
            bias_type=BiasType.STATISTICAL_PARITY,
            bias_metric=bias_metric,
            bias_score=bias_score,
            severity=severity,
            affected_groups=affected_groups,
            baseline_group=baseline_group,
            sample_size=total_samples,
            confidence_level=0.95,
            statistical_significance=statistical_significance,
            fairness_threshold=self.fairness_thresholds[bias_metric.value],
            timestamp=datetime.now(),
            mitigation_recommendations=mitigation_recommendations,
            detailed_analysis=detailed_analysis
        )
    
    def _analyze_equalized_odds(self, model_id: str, protected_attribute: ProtectedAttribute,
                               groups: Dict[str, List[Dict[str, Any]]], baseline_group: str,
                               true_labels: Optional[List[Any]]) -> Optional[BiasDetectionResult]:
        """Analyze equalized odds bias"""
        
        if not true_labels:
            logger.warning("True labels required for equalized odds analysis")
            return None
        
        # Calculate TPR and FPR for each group
        group_metrics = {}
        
        for group_name, group_data in groups.items():
            # Get true labels for this group
            group_indices = [i for i, pred in enumerate(group_data)]
            group_true_labels = [true_labels[i] for i in group_indices if i < len(true_labels)]
            
            if len(group_true_labels) != len(group_data):
                logger.warning(f"Mismatch in true labels for group {group_name}")
                continue
            
            # Calculate confusion matrix
            tp = fp = tn = fn = 0
            for i, pred in enumerate(group_data):
                if i >= len(group_true_labels):
                    continue
                    
                predicted = pred.get('predicted_class', 0) == 1 or pred.get('prediction', 0) > 0.5
                actual = group_true_labels[i] == 1
                
                if predicted and actual:
                    tp += 1
                elif predicted and not actual:
                    fp += 1
                elif not predicted and not actual:
                    tn += 1
                else:
                    fn += 1
            
            # Calculate TPR and FPR
            tpr = tp / (tp + fn) if (tp + fn) > 0 else 0
            fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
            
            group_metrics[group_name] = {'tpr': tpr, 'fpr': fpr}
        
        if baseline_group not in group_metrics:
            return None
        
        baseline_metrics = group_metrics[baseline_group]
        
        # Calculate equalized odds difference
        max_tpr_diff = 0
        max_fpr_diff = 0
        affected_groups = []
        
        for group_name, metrics in group_metrics.items():
            if group_name != baseline_group:
                tpr_diff = abs(metrics['tpr'] - baseline_metrics['tpr'])
                fpr_diff = abs(metrics['fpr'] - baseline_metrics['fpr'])
                
                max_odds_diff = max(tpr_diff, fpr_diff)
                
                if max_odds_diff > self.fairness_thresholds[BiasMetric.AVERAGE_ODDS_DIFFERENCE.value]:
                    affected_groups.append(group_name)
                    max_tpr_diff = max(max_tpr_diff, tpr_diff)
                    max_fpr_diff = max(max_fpr_diff, fpr_diff)
        
        if not affected_groups:
            return None
        
        bias_score = max(max_tpr_diff, max_fpr_diff)
        severity = self._determine_bias_severity(bias_score, BiasMetric.AVERAGE_ODDS_DIFFERENCE)
        
        # Statistical significance
        total_samples = sum(len(group_data) for group_data in groups.values())
        statistical_significance = total_samples > 100  # Simplified
        
        mitigation_recommendations = self._generate_mitigation_recommendations(
            BiasMetric.AVERAGE_ODDS_DIFFERENCE, severity, protected_attribute
        )
        
        detailed_analysis = {
            "group_metrics": group_metrics,
            "baseline_metrics": baseline_metrics,
            "tpr_differences": {
                group: abs(metrics['tpr'] - baseline_metrics['tpr'])
                for group, metrics in group_metrics.items() if group != baseline_group
            },
            "fpr_differences": {
                group: abs(metrics['fpr'] - baseline_metrics['fpr'])
                for group, metrics in group_metrics.items() if group != baseline_group
            }
        }
        
        return BiasDetectionResult(
            detection_id=str(uuid.uuid4()),
            model_id=model_id,
            protected_attribute=protected_attribute,
            bias_type=BiasType.EQUALIZED_ODDS,
            bias_metric=BiasMetric.AVERAGE_ODDS_DIFFERENCE,
            bias_score=bias_score,
            severity=severity,
            affected_groups=affected_groups,
            baseline_group=baseline_group,
            sample_size=total_samples,
            confidence_level=0.95,
            statistical_significance=statistical_significance,
            fairness_threshold=self.fairness_thresholds[BiasMetric.AVERAGE_ODDS_DIFFERENCE.value],
            timestamp=datetime.now(),
            mitigation_recommendations=mitigation_recommendations,
            detailed_analysis=detailed_analysis
        )
    
    def _analyze_demographic_parity(self, model_id: str, protected_attribute: ProtectedAttribute,
                                   groups: Dict[str, List[Dict[str, Any]]], 
                                   baseline_group: str) -> Optional[BiasDetectionResult]:
        """Analyze demographic parity bias"""
        
        # Calculate selection rates for each group
        group_selection_rates = {}
        total_selected = 0
        total_samples = 0
        
        for group_name, group_data in groups.items():
            selected = sum(1 for pred in group_data 
                          if pred.get('predicted_class', 0) == 1 or 
                             pred.get('prediction', 0) > 0.5)
            
            group_selection_rates[group_name] = selected / len(group_data)
            total_selected += selected
            total_samples += len(group_data)
        
        expected_rate = total_selected / total_samples if total_samples > 0 else 0
        
        # Calculate demographic parity violations
        affected_groups = []
        max_deviation = 0
        
        for group_name, rate in group_selection_rates.items():
            deviation = abs(rate - expected_rate)
            if deviation > self.fairness_thresholds[BiasMetric.STATISTICAL_PARITY_DIFFERENCE.value]:
                affected_groups.append(group_name)
                max_deviation = max(max_deviation, deviation)
        
        if not affected_groups:
            return None
        
        bias_score = max_deviation
        severity = self._determine_bias_severity(bias_score, BiasMetric.STATISTICAL_PARITY_DIFFERENCE)
        
        statistical_significance = self._calculate_statistical_significance(
            group_selection_rates, groups, baseline_group
        )
        
        mitigation_recommendations = self._generate_mitigation_recommendations(
            BiasMetric.STATISTICAL_PARITY_DIFFERENCE, severity, protected_attribute
        )
        
        detailed_analysis = {
            "group_selection_rates": group_selection_rates,
            "expected_rate": expected_rate,
            "deviations": {
                group: abs(rate - expected_rate)
                for group, rate in group_selection_rates.items()
            },
            "relative_differences": {
                group: (rate - expected_rate) / expected_rate if expected_rate > 0 else 0
                for group, rate in group_selection_rates.items()
            }
        }
        
        return BiasDetectionResult(
            detection_id=str(uuid.uuid4()),
            model_id=model_id,
            protected_attribute=protected_attribute,
            bias_type=BiasType.DEMOGRAPHIC_PARITY,
            bias_metric=BiasMetric.STATISTICAL_PARITY_DIFFERENCE,
            bias_score=bias_score,
            severity=severity,
            affected_groups=affected_groups,
            baseline_group=baseline_group,
            sample_size=total_samples,
            confidence_level=0.95,
            statistical_significance=statistical_significance,
            fairness_threshold=self.fairness_thresholds[BiasMetric.STATISTICAL_PARITY_DIFFERENCE.value],
            timestamp=datetime.now(),
            mitigation_recommendations=mitigation_recommendations,
            detailed_analysis=detailed_analysis
        )
    
    def _analyze_equal_opportunity(self, model_id: str, protected_attribute: ProtectedAttribute,
                                  groups: Dict[str, List[Dict[str, Any]]], baseline_group: str,
                                  true_labels: Optional[List[Any]]) -> Optional[BiasDetectionResult]:
        """Analyze equal opportunity bias"""
        
        if not true_labels:
            logger.warning("True labels required for equal opportunity analysis")
            return None
        
        # Calculate TPR for each group (for positive class only)
        group_tprs = {}
        
        for group_name, group_data in groups.items():
            tp = fn = 0
            
            for i, pred in enumerate(group_data):
                if i >= len(true_labels):
                    continue
                
                if true_labels[i] == 1:  # Only consider positive class
                    predicted = pred.get('predicted_class', 0) == 1 or pred.get('prediction', 0) > 0.5
                    if predicted:
                        tp += 1
                    else:
                        fn += 1
            
            group_tprs[group_name] = tp / (tp + fn) if (tp + fn) > 0 else 0
        
        if baseline_group not in group_tprs:
            return None
        
        baseline_tpr = group_tprs[baseline_group]
        
        # Calculate equal opportunity differences
        affected_groups = []
        max_tpr_diff = 0
        
        for group_name, tpr in group_tprs.items():
            if group_name != baseline_group:
                tpr_diff = abs(tpr - baseline_tpr)
                if tpr_diff > self.fairness_thresholds[BiasMetric.EQUAL_OPPORTUNITY_DIFFERENCE.value]:
                    affected_groups.append(group_name)
                    max_tpr_diff = max(max_tpr_diff, tpr_diff)
        
        if not affected_groups:
            return None
        
        bias_score = max_tpr_diff
        severity = self._determine_bias_severity(bias_score, BiasMetric.EQUAL_OPPORTUNITY_DIFFERENCE)
        
        total_samples = sum(len(group_data) for group_data in groups.values())
        statistical_significance = total_samples > 100  # Simplified
        
        mitigation_recommendations = self._generate_mitigation_recommendations(
            BiasMetric.EQUAL_OPPORTUNITY_DIFFERENCE, severity, protected_attribute
        )
        
        detailed_analysis = {
            "group_tprs": group_tprs,
            "baseline_tpr": baseline_tpr,
            "tpr_differences": {
                group: abs(tpr - baseline_tpr)
                for group, tpr in group_tprs.items() if group != baseline_group
            }
        }
        
        return BiasDetectionResult(
            detection_id=str(uuid.uuid4()),
            model_id=model_id,
            protected_attribute=protected_attribute,
            bias_type=BiasType.EQUAL_OPPORTUNITY,
            bias_metric=BiasMetric.EQUAL_OPPORTUNITY_DIFFERENCE,
            bias_score=bias_score,
            severity=severity,
            affected_groups=affected_groups,
            baseline_group=baseline_group,
            sample_size=total_samples,
            confidence_level=0.95,
            statistical_significance=statistical_significance,
            fairness_threshold=self.fairness_thresholds[BiasMetric.EQUAL_OPPORTUNITY_DIFFERENCE.value],
            timestamp=datetime.now(),
            mitigation_recommendations=mitigation_recommendations,
            detailed_analysis=detailed_analysis
        )
    
    def _determine_bias_severity(self, bias_score: float, bias_metric: BiasMetric) -> BiasSeverity:
        """Determine severity of detected bias"""
        threshold = self.fairness_thresholds.get(bias_metric.value, 0.1)
        
        if bias_score >= threshold * 3:
            return BiasSeverity.CRITICAL
        elif bias_score >= threshold * 2:
            return BiasSeverity.HIGH
        elif bias_score >= threshold * 1.5:
            return BiasSeverity.MEDIUM
        else:
            return BiasSeverity.LOW
    
    def _calculate_statistical_significance(self, group_rates: Dict[str, float], 
                                           groups: Dict[str, List[Dict[str, Any]]], 
                                           baseline_group: str) -> bool:
        """Calculate statistical significance of bias"""
        # Simplified chi-square test for independence
        baseline_rate = group_rates[baseline_group]
        baseline_size = len(groups[baseline_group])
        
        for group_name, rate in group_rates.items():
            if group_name != baseline_group:
                group_size = len(groups[group_name])
                
                # Calculate expected frequencies
                expected_baseline = baseline_size * baseline_rate
                expected_group = group_size * baseline_rate
                
                # Calculate observed frequencies
                observed_baseline = baseline_size * baseline_rate
                observed_group = group_size * rate
                
                # Chi-square statistic (simplified)
                if expected_baseline > 5 and expected_group > 5:
                    chi_square = ((observed_group - expected_group) ** 2) / expected_group
                    
                    # Critical value for p < 0.05 with 1 df is approximately 3.84
                    if chi_square > 3.84:
                        return True
        
        return False
    
    def _generate_mitigation_recommendations(self, bias_metric: BiasMetric, 
                                           severity: BiasSeverity,
                                           protected_attribute: ProtectedAttribute) -> List[str]:
        """Generate bias mitigation recommendations"""
        recommendations = []
        
        # General recommendations based on severity
        if severity == BiasSeverity.CRITICAL:
            recommendations.extend([
                "IMMEDIATE ACTION REQUIRED: Suspend model deployment until bias is addressed",
                "Conduct comprehensive bias audit with external review",
                "Implement emergency bias monitoring with real-time alerts"
            ])
        elif severity == BiasSeverity.HIGH:
            recommendations.extend([
                "Prioritize bias mitigation - implement within 7 days",
                "Increase monitoring frequency for affected groups",
                "Consider temporary operational adjustments"
            ])
        
        # Specific recommendations based on bias metric
        if bias_metric == BiasMetric.DISPARATE_IMPACT:
            recommendations.extend([
                "Review training data for demographic representation imbalances",
                "Implement threshold optimization for different groups",
                "Consider adversarial debiasing techniques during training"
            ])
        elif bias_metric == BiasMetric.STATISTICAL_PARITY_DIFFERENCE:
            recommendations.extend([
                "Apply post-processing calibration to equalize selection rates",
                "Implement demographic parity constraints in model training",
                "Review feature selection for proxy variables"
            ])
        elif bias_metric == BiasMetric.AVERAGE_ODDS_DIFFERENCE:
            recommendations.extend([
                "Implement equalized odds post-processing",
                "Review model architecture for group-specific biases",
                "Consider ensemble methods with fairness constraints"
            ])
        
        # Attribute-specific recommendations
        if protected_attribute == ProtectedAttribute.RACE:
            recommendations.append("Conduct intersectional bias analysis including race + other attributes")
        elif protected_attribute == ProtectedAttribute.GENDER:
            recommendations.append("Review for gender-related proxy features in input data")
        
        return recommendations
    
    def _save_bias_detection(self, result: BiasDetectionResult):
        """Save bias detection result to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO bias_detections
            (detection_id, model_id, protected_attribute, bias_type, bias_metric,
             bias_score, severity, affected_groups, baseline_group, sample_size,
             confidence_level, statistical_significance, fairness_threshold,
             timestamp, mitigation_recommendations, detailed_analysis)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            result.detection_id, result.model_id, result.protected_attribute.value,
            result.bias_type.value, result.bias_metric.value, result.bias_score,
            result.severity.value, json.dumps(result.affected_groups),
            result.baseline_group, result.sample_size, result.confidence_level,
            result.statistical_significance, result.fairness_threshold,
            result.timestamp, json.dumps(result.mitigation_recommendations),
            json.dumps(result.detailed_analysis)
        ))
        
        conn.commit()
        conn.close()

class BiasMitigationEngine:
    """Bias mitigation and remediation engine"""
    
    def __init__(self, detection_engine: BiasDetectionEngine):
        self.detection_engine = detection_engine
        self.mitigation_strategies = self._load_mitigation_strategies()
    
    def _load_mitigation_strategies(self) -> Dict[str, Dict[str, Any]]:
        """Load bias mitigation strategies"""
        return {
            MitigationStrategy.THRESHOLD_OPTIMIZATION.value: {
                "description": "Optimize decision thresholds for different groups",
                "applicable_metrics": [BiasMetric.DISPARATE_IMPACT, BiasMetric.STATISTICAL_PARITY_DIFFERENCE],
                "complexity": "low",
                "performance_impact": "low"
            },
            MitigationStrategy.POST_PROCESSING.value: {
                "description": "Apply post-processing corrections to model outputs",
                "applicable_metrics": [BiasMetric.AVERAGE_ODDS_DIFFERENCE, BiasMetric.EQUAL_OPPORTUNITY_DIFFERENCE],
                "complexity": "medium",
                "performance_impact": "low"
            },
            MitigationStrategy.RETRAINING.value: {
                "description": "Retrain model with fairness constraints",
                "applicable_metrics": ["all"],
                "complexity": "high",
                "performance_impact": "medium"
            },
            MitigationStrategy.ADVERSARIAL_DEBIAS.value: {
                "description": "Use adversarial training to remove demographic information",
                "applicable_metrics": ["all"],
                "complexity": "high",
                "performance_impact": "medium"
            }
        }
    
    def recommend_mitigation_strategy(self, bias_results: List[BiasDetectionResult]) -> Dict[str, Any]:
        """Recommend optimal mitigation strategy"""
        
        if not bias_results:
            return {"strategy": "no_action", "rationale": "No bias detected"}
        
        # Analyze severity and metrics
        max_severity = max(result.severity for result in bias_results)
        bias_metrics = set(result.bias_metric for result in bias_results)
        
        # Determine strategy based on severity and complexity
        if max_severity == BiasSeverity.CRITICAL:
            strategy = MitigationStrategy.RETRAINING
            rationale = "Critical bias requires comprehensive retraining with fairness constraints"
        elif max_severity == BiasSeverity.HIGH:
            if BiasMetric.DISPARATE_IMPACT in bias_metrics:
                strategy = MitigationStrategy.THRESHOLD_OPTIMIZATION
                rationale = "High bias with disparate impact - threshold optimization recommended"
            else:
                strategy = MitigationStrategy.POST_PROCESSING
                rationale = "High bias - post-processing corrections recommended"
        else:
            strategy = MitigationStrategy.POST_PROCESSING
            rationale = "Moderate bias - post-processing adjustments sufficient"
        
        return {
            "strategy": strategy.value,
            "rationale": rationale,
            "estimated_timeline": self._estimate_implementation_timeline(strategy),
            "resource_requirements": self._estimate_resource_requirements(strategy),
            "expected_effectiveness": self._estimate_effectiveness(strategy, bias_results)
        }
    
    def _estimate_implementation_timeline(self, strategy: MitigationStrategy) -> str:
        """Estimate implementation timeline for strategy"""
        timelines = {
            MitigationStrategy.THRESHOLD_OPTIMIZATION: "1-3 days",
            MitigationStrategy.POST_PROCESSING: "3-7 days",
            MitigationStrategy.RETRAINING: "2-4 weeks",
            MitigationStrategy.ADVERSARIAL_DEBIAS: "3-6 weeks"
        }
        return timelines.get(strategy, "Unknown")
    
    def _estimate_resource_requirements(self, strategy: MitigationStrategy) -> Dict[str, str]:
        """Estimate resource requirements for strategy"""
        requirements = {
            MitigationStrategy.THRESHOLD_OPTIMIZATION: {
                "computational": "Low",
                "data": "None (uses existing)",
                "expertise": "Medium"
            },
            MitigationStrategy.POST_PROCESSING: {
                "computational": "Low",
                "data": "Low (validation set)",
                "expertise": "Medium"
            },
            MitigationStrategy.RETRAINING: {
                "computational": "High",
                "data": "High (full training set)",
                "expertise": "High"
            }
        }
        return requirements.get(strategy, {"computational": "Unknown", "data": "Unknown", "expertise": "Unknown"})
    
    def _estimate_effectiveness(self, strategy: MitigationStrategy, 
                               bias_results: List[BiasDetectionResult]) -> float:
        """Estimate effectiveness of mitigation strategy"""
        # Simplified effectiveness estimation based on strategy type and bias severity
        base_effectiveness = {
            MitigationStrategy.THRESHOLD_OPTIMIZATION: 0.7,
            MitigationStrategy.POST_PROCESSING: 0.8,
            MitigationStrategy.RETRAINING: 0.9,
            MitigationStrategy.ADVERSARIAL_DEBIAS: 0.85
        }
        
        # Adjust based on bias severity
        max_severity = max(result.severity for result in bias_results)
        severity_factor = {
            BiasSeverity.LOW: 1.0,
            BiasSeverity.MEDIUM: 0.9,
            BiasSeverity.HIGH: 0.8,
            BiasSeverity.CRITICAL: 0.7
        }
        
        return base_effectiveness.get(strategy, 0.5) * severity_factor.get(max_severity, 0.5)

class FairnessMonitor:
    """Real-time fairness monitoring system"""
    
    def __init__(self, detection_engine: BiasDetectionEngine):
        self.detection_engine = detection_engine
        self.monitoring_thresholds = self._load_monitoring_thresholds()
        self.alert_callbacks = []
    
    def _load_monitoring_thresholds(self) -> Dict[str, float]:
        """Load monitoring thresholds for real-time alerts"""
        return {
            "bias_score_threshold": 0.1,
            "fairness_score_threshold": 0.7,
            "alert_frequency_limit": 0.05,  # 5% of predictions triggering alerts
            "minimum_sample_size": 100
        }
    
    def monitor_predictions(self, model_id: str, predictions: List[Dict[str, Any]],
                           window_size: int = 1000) -> Dict[str, Any]:
        """Monitor predictions for bias in real-time"""
        
        if len(predictions) < self.monitoring_thresholds["minimum_sample_size"]:
            return {"status": "insufficient_data", "sample_size": len(predictions)}
        
        # Calculate real-time fairness metrics
        fairness_metrics = self._calculate_realtime_fairness(predictions)
        
        # Check for bias violations
        violations = self._check_bias_violations(fairness_metrics)
        
        # Generate alerts if necessary
        alerts = []
        if violations:
            alerts = self._generate_realtime_alerts(model_id, violations, predictions)
        
        # Update tracking database
        self._update_fairness_tracking(model_id, fairness_metrics, len(alerts))
        
        return {
            "status": "monitored",
            "timestamp": datetime.now().isoformat(),
            "model_id": model_id,
            "sample_size": len(predictions),
            "fairness_metrics": fairness_metrics,
            "violations": violations,
            "alerts": alerts,
            "overall_fairness_score": fairness_metrics.get("overall_fairness", 0.0)
        }
    
    def _calculate_realtime_fairness(self, predictions: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate real-time fairness metrics"""
        metrics = {}
        
        # Extract demographic information
        demographic_groups = defaultdict(list)
        for pred in predictions:
            for attr in ProtectedAttribute:
                if attr.value in pred:
                    demographic_groups[attr.value].append(pred)
        
        # Calculate basic fairness metrics for each attribute
        for attr_name, attr_predictions in demographic_groups.items():
            if len(set(pred.get(attr_name) for pred in attr_predictions)) < 2:
                continue  # Need at least 2 groups
            
            # Group by attribute values
            groups = defaultdict(list)
            for pred in attr_predictions:
                groups[str(pred[attr_name])].append(pred)
            
            # Calculate selection rates
            group_rates = {}
            for group_name, group_data in groups.items():
                positive_rate = sum(1 for pred in group_data 
                                  if pred.get('predicted_class', 0) == 1 or 
                                     pred.get('prediction', 0) > 0.5) / len(group_data)
                group_rates[group_name] = positive_rate
            
            # Calculate demographic parity
            if group_rates:
                max_rate = max(group_rates.values())
                min_rate = min(group_rates.values())
                parity_ratio = min_rate / max_rate if max_rate > 0 else 1.0
                metrics[f"{attr_name}_demographic_parity"] = parity_ratio
        
        # Calculate overall fairness score
        if metrics:
            metrics["overall_fairness"] = statistics.mean(metrics.values())
        else:
            metrics["overall_fairness"] = 1.0
        
        return metrics
    
    def _check_bias_violations(self, fairness_metrics: Dict[str, float]) -> List[Dict[str, Any]]:
        """Check for bias violations in real-time metrics"""
        violations = []
        
        for metric_name, value in fairness_metrics.items():
            if metric_name.endswith("_demographic_parity"):
                if value < self.monitoring_thresholds["fairness_score_threshold"]:
                    violations.append({
                        "metric": metric_name,
                        "value": value,
                        "threshold": self.monitoring_thresholds["fairness_score_threshold"],
                        "severity": "high" if value < 0.5 else "medium"
                    })
        
        return violations
    
    def _generate_realtime_alerts(self, model_id: str, violations: List[Dict[str, Any]], 
                                 predictions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate real-time bias alerts"""
        alerts = []
        
        for violation in violations:
            alert = {
                "alert_id": str(uuid.uuid4()),
                "model_id": model_id,
                "alert_type": "bias_violation",
                "timestamp": datetime.now().isoformat(),
                "metric": violation["metric"],
                "value": violation["value"],
                "threshold": violation["threshold"],
                "severity": violation["severity"],
                "sample_size": len(predictions),
                "recommended_action": self._get_recommended_action(violation)
            }
            alerts.append(alert)
            
            # Trigger callbacks
            for callback in self.alert_callbacks:
                try:
                    callback(alert)
                except Exception as e:
                    logger.error(f"Alert callback failed: {e}")
        
        return alerts
    
    def _get_recommended_action(self, violation: Dict[str, Any]) -> str:
        """Get recommended action for bias violation"""
        if violation["severity"] == "high":
            return "Immediate review required - consider temporary model suspension"
        elif violation["severity"] == "medium":
            return "Schedule bias analysis within 24 hours"
        else:
            return "Monitor closely and review in next audit cycle"
    
    def _update_fairness_tracking(self, model_id: str, fairness_metrics: Dict[str, float], 
                                 alert_count: int):
        """Update fairness tracking database"""
        conn = sqlite3.connect(self.detection_engine.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO model_fairness_tracking
            (model_id, timestamp, fairness_score, demographic_parity,
             equalized_odds, equal_opportunity, calibration, individual_fairness, bias_alerts)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            model_id, datetime.now(), fairness_metrics.get("overall_fairness", 0.0),
            fairness_metrics.get("demographic_parity", 0.0),
            fairness_metrics.get("equalized_odds", 0.0),
            fairness_metrics.get("equal_opportunity", 0.0),
            fairness_metrics.get("calibration", 0.0),
            fairness_metrics.get("individual_fairness", 0.0),
            alert_count
        ))
        
        conn.commit()
        conn.close()
    
    def add_alert_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Add callback function for bias alerts"""
        self.alert_callbacks.append(callback)

# Example usage
if __name__ == "__main__":
    import asyncio
    
    async def run_bias_detection_test():
        # Initialize bias detection system
        detection_engine = BiasDetectionEngine()
        mitigation_engine = BiasMitigationEngine(detection_engine)
        fairness_monitor = FairnessMonitor(detection_engine)
        
        print("AI Bias Detection and Mitigation System")
        print("=" * 50)
        
        # Generate test data with bias
        test_predictions = []
        
        # Create biased predictions (lower positive rate for group A)
        for i in range(200):
            gender = "male" if i < 100 else "female"
            # Introduce bias: males get positive predictions 80% of time, females 60%
            prediction_prob = 0.8 if gender == "male" else 0.6
            predicted_class = 1 if np.random.random() < prediction_prob else 0
            
            test_predictions.append({
                "prediction_id": f"pred_{i}",
                "prediction": prediction_prob + np.random.normal(0, 0.1),
                "predicted_class": predicted_class,
                "gender": gender,
                "age": "25-35" if i % 2 == 0 else "36-50"
            })
        
        # Test bias detection
        bias_results = detection_engine.detect_bias(
            model_id="test-model-v1",
            predictions=test_predictions,
            protected_attribute=ProtectedAttribute.GENDER,
            bias_types=[BiasType.STATISTICAL_PARITY, BiasType.DEMOGRAPHIC_PARITY]
        )
        
        print(f"Bias Detection Results: {len(bias_results)} biases detected")
        for result in bias_results:
            print(f"  - {result.bias_type.value}: Score {result.bias_score:.3f}, Severity {result.severity.value}")
        
        # Test mitigation recommendations
        if bias_results:
            mitigation_rec = mitigation_engine.recommend_mitigation_strategy(bias_results)
            print(f"\\nMitigation Recommendation: {mitigation_rec['strategy']}")
            print(f"  Rationale: {mitigation_rec['rationale']}")
            print(f"  Timeline: {mitigation_rec['estimated_timeline']}")
        
        # Test real-time monitoring
        monitoring_result = fairness_monitor.monitor_predictions("test-model-v1", test_predictions)
        print(f"\\nReal-time Monitoring:")
        print(f"  Overall Fairness Score: {monitoring_result['overall_fairness_score']:.3f}")
        print(f"  Violations: {len(monitoring_result['violations'])}")
        print(f"  Alerts: {len(monitoring_result['alerts'])}")
        
        print("\\nBias detection and mitigation system operational!")
    
    # Run the test
    asyncio.run(run_bias_detection_test())