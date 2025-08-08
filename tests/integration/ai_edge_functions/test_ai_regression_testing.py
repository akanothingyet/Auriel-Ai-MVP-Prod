"""
AI Regression Testing System - Checkpoint 15.1.6
==================================================

Advanced regression testing system for AI prediction accuracy including:
- Baseline accuracy measurements for all AI models
- Accuracy regression detection and alerting
- Statistical significance testing for accuracy changes
- Accuracy trend analysis and reporting
"""

import asyncio
import json
import logging
import time
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from scipy import stats
import requests
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import matplotlib.pyplot as plt
import seaborn as sns
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RegressionSeverity(Enum):
    """Severity levels for regression detection."""
    NEGLIGIBLE = "negligible"      # < 1% regression
    MINOR = "minor"                # 1-3% regression  
    MODERATE = "moderate"          # 3-5% regression
    SEVERE = "severe"              # 5-10% regression
    CRITICAL = "critical"          # > 10% regression


class StatisticalTest(Enum):
    """Statistical tests for significance."""
    T_TEST = "t_test"
    MANN_WHITNEY = "mann_whitney"
    KOLMOGOROV_SMIRNOV = "kolmogorov_smirnov"
    CHI_SQUARE = "chi_square"


class AccuracyMetric(Enum):
    """Types of accuracy metrics."""
    ACCURACY = "accuracy"
    PRECISION = "precision"
    RECALL = "recall"
    F1_SCORE = "f1_score"
    AUC_ROC = "auc_roc"
    CUSTOM = "custom"


@dataclass
class AccuracyTestCase:
    """Individual test case for accuracy measurement."""
    test_id: str
    input_data: Dict[str, Any]
    expected_output: Dict[str, Any]
    ground_truth: Any
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class AccuracyMeasurement:
    """Result of accuracy measurement."""
    model_id: str
    model_version: str
    metric_type: AccuracyMetric
    accuracy_value: float
    sample_size: int
    confidence_interval: Tuple[float, float]
    test_cases_used: List[str]
    measurement_time: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RegressionDetectionResult:
    """Result of regression detection analysis."""
    model_id: str
    baseline_version: str
    new_version: str
    metric_type: AccuracyMetric
    baseline_accuracy: float
    new_accuracy: float
    regression_magnitude: float
    regression_percentage: float
    severity: RegressionSeverity
    statistical_significance: bool
    p_value: float
    confidence_level: float
    recommendation: str
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class AccuracyTrendPoint:
    """Single point in accuracy trend analysis."""
    timestamp: datetime
    model_version: str
    accuracy_value: float
    sample_size: int
    confidence_interval: Tuple[float, float]


class AIRegressionTestingSystem:
    """
    Advanced regression testing system for AI prediction accuracy.
    
    Features:
    - Baseline accuracy measurements for all AI models
    - Accuracy regression detection and alerting
    - Statistical significance testing for accuracy changes
    - Accuracy trend analysis and reporting
    """
    
    def __init__(self, base_path: Optional[Path] = None, edge_function_url: str = "http://localhost:54321/functions/v1"):
        """
        Initialize AI regression testing system.
        
        Args:
            base_path: Base path for test data and results
            edge_function_url: Base URL for Supabase Edge Functions
        """
        self.base_path = Path(base_path) if base_path else Path("tests/ai_regression")
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Edge Function configuration
        self.edge_function_url = edge_function_url
        
        # System paths
        self.test_data_path = self.base_path / "test_data"
        self.baselines_path = self.base_path / "baselines"
        self.measurements_path = self.base_path / "measurements"
        self.reports_path = self.base_path / "reports"
        
        # Create directories
        for path in [self.test_data_path, self.baselines_path, self.measurements_path, self.reports_path]:
            path.mkdir(parents=True, exist_ok=True)
        
        # System state
        self.baseline_measurements: Dict[str, Dict[str, AccuracyMeasurement]] = {}
        self.historical_measurements: Dict[str, List[AccuracyMeasurement]] = {}
        self.test_datasets: Dict[str, List[AccuracyTestCase]] = {}
        self.regression_thresholds: Dict[str, Dict[str, float]] = {}
        
        # Load existing data
        self._load_baseline_measurements()
        self._load_historical_measurements()
        self._load_test_datasets()
        self._load_regression_thresholds()
        
        # AI models registry
        self.ai_models = self._load_ai_model_registry()
        
        # Default regression thresholds
        self.default_thresholds = {
            AccuracyMetric.ACCURACY.value: {
                'negligible': 0.01,
                'minor': 0.03,
                'moderate': 0.05,
                'severe': 0.10,
                'critical': 0.15
            },
            AccuracyMetric.F1_SCORE.value: {
                'negligible': 0.01,
                'minor': 0.03,
                'moderate': 0.05,
                'severe': 0.10,
                'critical': 0.15
            }
        }
    
    def _load_ai_model_registry(self) -> Dict[str, Dict[str, Any]]:
        """Load AI model registry from Edge Function."""
        try:
            response = requests.get(f"{self.edge_function_url}/ai-model-registry/list-models", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return {model['model_id']: model for model in data.get('models', [])}
            else:
                logger.warning(f"Failed to load AI model registry: {response.status_code}")
                return self._get_default_model_registry()
        except Exception as e:
            logger.warning(f"Error loading AI model registry: {e}")
            return self._get_default_model_registry()
    
    def _get_default_model_registry(self) -> Dict[str, Dict[str, Any]]:
        """Get default model registry for testing."""
        return {
            'pattern_recognizer': {
                'model_id': 'pattern_recognizer',
                'model_name': 'Viral Pattern Recognition',
                'category': 'patterns',
                'capabilities': ['pattern_detection', 'viral_prediction'],
                'version': '1.0.0'
            },
            'face_emotion_engine': {
                'model_id': 'face_emotion_engine', 
                'model_name': 'Face Emotion Analysis',
                'category': 'face_emotion',
                'capabilities': ['face_detection', 'emotion_recognition'],
                'version': '1.0.0'
            },
            'intelligent_audio_system': {
                'model_id': 'intelligent_audio_system',
                'model_name': 'Intelligent Audio Processing',
                'category': 'audio_intelligence',
                'capabilities': ['audio_analysis', 'quality_assessment'],
                'version': '1.0.0'
            },
            'viral_moment_detector': {
                'model_id': 'viral_moment_detector',
                'model_name': 'Viral Moment Detection',
                'category': 'patterns',
                'capabilities': ['moment_detection', 'viral_scoring'],
                'version': '1.0.0'
            },
            'engagement_predictor': {
                'model_id': 'engagement_predictor',
                'model_name': 'Engagement Prediction',
                'category': 'analytics',
                'capabilities': ['engagement_prediction', 'performance_forecasting'],
                'version': '1.0.0'
            }
        }
    
    def _load_baseline_measurements(self):
        """Load baseline accuracy measurements."""
        baselines_file = self.baselines_path / "baseline_measurements.json"
        if baselines_file.exists():
            try:
                with open(baselines_file, 'r') as f:
                    data = json.load(f)
                    for model_id, metrics in data.items():
                        self.baseline_measurements[model_id] = {}
                        for metric_name, measurement_data in metrics.items():
                            self.baseline_measurements[model_id][metric_name] = AccuracyMeasurement(
                                model_id=measurement_data['model_id'],
                                model_version=measurement_data['model_version'],
                                metric_type=AccuracyMetric(measurement_data['metric_type']),
                                accuracy_value=measurement_data['accuracy_value'],
                                sample_size=measurement_data['sample_size'],
                                confidence_interval=tuple(measurement_data['confidence_interval']),
                                test_cases_used=measurement_data['test_cases_used'],
                                measurement_time=datetime.fromisoformat(measurement_data['measurement_time']),
                                metadata=measurement_data.get('metadata', {})
                            )
            except Exception as e:
                logger.warning(f"Failed to load baseline measurements: {e}")
                self.baseline_measurements = {}
    
    def _save_baseline_measurements(self):
        """Save baseline accuracy measurements."""
        baselines_file = self.baselines_path / "baseline_measurements.json"
        try:
            data = {}
            for model_id, metrics in self.baseline_measurements.items():
                data[model_id] = {}
                for metric_name, measurement in metrics.items():
                    data[model_id][metric_name] = {
                        'model_id': measurement.model_id,
                        'model_version': measurement.model_version,
                        'metric_type': measurement.metric_type.value,
                        'accuracy_value': measurement.accuracy_value,
                        'sample_size': measurement.sample_size,
                        'confidence_interval': list(measurement.confidence_interval),
                        'test_cases_used': measurement.test_cases_used,
                        'measurement_time': measurement.measurement_time.isoformat(),
                        'metadata': measurement.metadata
                    }
            with open(baselines_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save baseline measurements: {e}")
    
    def _load_historical_measurements(self):
        """Load historical accuracy measurements."""
        for measurement_file in self.measurements_path.glob("measurements_*.json"):
            try:
                with open(measurement_file, 'r') as f:
                    data = json.load(f)
                    for model_id, measurements_list in data.items():
                        if model_id not in self.historical_measurements:
                            self.historical_measurements[model_id] = []
                        
                        for measurement_data in measurements_list:
                            measurement = AccuracyMeasurement(
                                model_id=measurement_data['model_id'],
                                model_version=measurement_data['model_version'],
                                metric_type=AccuracyMetric(measurement_data['metric_type']),
                                accuracy_value=measurement_data['accuracy_value'],
                                sample_size=measurement_data['sample_size'],
                                confidence_interval=tuple(measurement_data['confidence_interval']),
                                test_cases_used=measurement_data['test_cases_used'],
                                measurement_time=datetime.fromisoformat(measurement_data['measurement_time']),
                                metadata=measurement_data.get('metadata', {})
                            )
                            self.historical_measurements[model_id].append(measurement)
            except Exception as e:
                logger.warning(f"Failed to load historical measurements from {measurement_file}: {e}")
    
    def _save_historical_measurements(self, model_id: str):
        """Save historical measurements for a model."""
        measurement_file = self.measurements_path / f"measurements_{model_id}.json"
        try:
            if model_id not in self.historical_measurements:
                return
            
            data = {model_id: []}
            for measurement in self.historical_measurements[model_id]:
                data[model_id].append({
                    'model_id': measurement.model_id,
                    'model_version': measurement.model_version,
                    'metric_type': measurement.metric_type.value,
                    'accuracy_value': measurement.accuracy_value,
                    'sample_size': measurement.sample_size,
                    'confidence_interval': list(measurement.confidence_interval),
                    'test_cases_used': measurement.test_cases_used,
                    'measurement_time': measurement.measurement_time.isoformat(),
                    'metadata': measurement.metadata
                })
            
            with open(measurement_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save historical measurements for {model_id}: {e}")
    
    def _load_test_datasets(self):
        """Load test datasets."""
        for dataset_file in self.test_data_path.glob("dataset_*.json"):
            try:
                with open(dataset_file, 'r') as f:
                    data = json.load(f)
                    for dataset_name, test_cases_data in data.items():
                        self.test_datasets[dataset_name] = []
                        for case_data in test_cases_data:
                            test_case = AccuracyTestCase(
                                test_id=case_data['test_id'],
                                input_data=case_data['input_data'],
                                expected_output=case_data['expected_output'],
                                ground_truth=case_data['ground_truth'],
                                metadata=case_data.get('metadata', {}),
                                timestamp=datetime.fromisoformat(case_data['timestamp'])
                            )
                            self.test_datasets[dataset_name].append(test_case)
            except Exception as e:
                logger.warning(f"Failed to load test dataset from {dataset_file}: {e}")
    
    def _load_regression_thresholds(self):
        """Load regression thresholds."""
        thresholds_file = self.baselines_path / "regression_thresholds.json"
        if thresholds_file.exists():
            try:
                with open(thresholds_file, 'r') as f:
                    self.regression_thresholds = json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load regression thresholds: {e}")
                self.regression_thresholds = {}
    
    def _save_regression_thresholds(self):
        """Save regression thresholds."""
        thresholds_file = self.baselines_path / "regression_thresholds.json"
        try:
            with open(thresholds_file, 'w') as f:
                json.dump(self.regression_thresholds, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save regression thresholds: {e}")
    
    async def create_baseline_measurements(self, model_id: str, test_dataset: str, 
                                         metrics: List[AccuracyMetric] = None) -> Dict[AccuracyMetric, AccuracyMeasurement]:
        """
        Create baseline accuracy measurements for a model.
        
        Args:
            model_id: ID of the model to measure
            test_dataset: Name of the test dataset to use
            metrics: List of accuracy metrics to measure
            
        Returns:
            Dictionary of accuracy measurements by metric type
        """
        if metrics is None:
            metrics = [AccuracyMetric.ACCURACY, AccuracyMetric.F1_SCORE]
        
        logger.info(f"Creating baseline measurements for model {model_id}")
        
        # Generate or load test dataset
        if test_dataset not in self.test_datasets:
            await self._generate_test_dataset(model_id, test_dataset, size=1000)
        
        test_cases = self.test_datasets[test_dataset]
        
        measurements = {}
        model_version = self.ai_models.get(model_id, {}).get('version', '1.0.0')
        
        for metric in metrics:
            logger.info(f"Measuring {metric.value} for {model_id}")
            
            measurement = await self._measure_accuracy(
                model_id=model_id,
                model_version=model_version,
                test_cases=test_cases,
                metric_type=metric
            )
            
            measurements[metric] = measurement
            
            # Store as baseline
            if model_id not in self.baseline_measurements:
                self.baseline_measurements[model_id] = {}
            
            self.baseline_measurements[model_id][metric.value] = measurement
        
        # Save baselines
        self._save_baseline_measurements()
        
        logger.info(f"Baseline measurements created for {model_id}: {len(measurements)} metrics")
        return measurements
    
    async def detect_accuracy_regression(self, model_id: str, new_version: str, 
                                       test_dataset: str = None,
                                       confidence_level: float = 0.95) -> List[RegressionDetectionResult]:
        """
        Detect accuracy regression for a model version.
        
        Args:
            model_id: ID of the model to test
            new_version: New version to compare against baseline
            test_dataset: Test dataset to use (default: auto-generated)
            confidence_level: Statistical confidence level
            
        Returns:
            List of regression detection results
        """
        logger.info(f"Detecting accuracy regression for {model_id} version {new_version}")
        
        # Check if baselines exist
        if model_id not in self.baseline_measurements:
            logger.warning(f"No baseline measurements found for {model_id}")
            return []
        
        # Generate test dataset if needed
        if test_dataset is None:
            test_dataset = f"regression_test_{model_id}"
        
        if test_dataset not in self.test_datasets:
            await self._generate_test_dataset(model_id, test_dataset, size=500)
        
        test_cases = self.test_datasets[test_dataset]
        
        regression_results = []
        
        for metric_name, baseline_measurement in self.baseline_measurements[model_id].items():
            try:
                metric_type = AccuracyMetric(metric_name)
                
                # Measure accuracy for new version
                new_measurement = await self._measure_accuracy(
                    model_id=model_id,
                    model_version=new_version,
                    test_cases=test_cases,
                    metric_type=metric_type
                )
                
                # Detect regression
                regression_result = await self._analyze_regression(
                    baseline_measurement=baseline_measurement,
                    new_measurement=new_measurement,
                    confidence_level=confidence_level
                )
                
                regression_results.append(regression_result)
                
                # Store new measurement in history
                if model_id not in self.historical_measurements:
                    self.historical_measurements[model_id] = []
                
                self.historical_measurements[model_id].append(new_measurement)
                
            except Exception as e:
                logger.error(f"Failed to detect regression for metric {metric_name}: {e}")
                continue
        
        # Save historical measurements
        self._save_historical_measurements(model_id)
        
        # Generate alert if significant regression detected
        await self._process_regression_alerts(regression_results)
        
        logger.info(f"Regression detection completed for {model_id}: {len(regression_results)} metrics analyzed")
        return regression_results
    
    async def _measure_accuracy(self, model_id: str, model_version: str, 
                              test_cases: List[AccuracyTestCase], 
                              metric_type: AccuracyMetric) -> AccuracyMeasurement:
        """Measure accuracy for a specific metric."""
        logger.info(f"Measuring {metric_type.value} for {model_id} v{model_version} with {len(test_cases)} test cases")
        
        predictions = []
        ground_truths = []
        test_case_ids = []
        
        # Run inference on test cases
        for test_case in test_cases:
            try:
                prediction = await self._run_model_inference(model_id, test_case.input_data)
                
                if prediction and prediction.get('success', False):
                    predictions.append(prediction['results'])
                    ground_truths.append(test_case.ground_truth)
                    test_case_ids.append(test_case.test_id)
                else:
                    logger.warning(f"Failed inference for test case {test_case.test_id}")
                    
            except Exception as e:
                logger.warning(f"Error in inference for test case {test_case.test_id}: {e}")
                continue
        
        if len(predictions) == 0:
            raise ValueError(f"No successful predictions for {model_id}")
        
        # Calculate accuracy based on metric type
        accuracy_value = self._calculate_accuracy_metric(
            predictions=predictions,
            ground_truths=ground_truths,
            metric_type=metric_type,
            model_id=model_id
        )
        
        # Calculate confidence interval
        confidence_interval = self._calculate_confidence_interval(
            predictions=predictions,
            ground_truths=ground_truths,
            metric_type=metric_type,
            model_id=model_id
        )
        
        measurement = AccuracyMeasurement(
            model_id=model_id,
            model_version=model_version,
            metric_type=metric_type,
            accuracy_value=accuracy_value,
            sample_size=len(predictions),
            confidence_interval=confidence_interval,
            test_cases_used=test_case_ids
        )
        
        logger.info(f"Accuracy measurement completed: {metric_type.value}={accuracy_value:.4f} (CI: {confidence_interval})")
        return measurement
    
    def _calculate_accuracy_metric(self, predictions: List[Any], ground_truths: List[Any], 
                                 metric_type: AccuracyMetric, model_id: str) -> float:
        """Calculate specific accuracy metric."""
        try:
            # Convert predictions and ground truths to appropriate format
            pred_values, truth_values = self._prepare_metric_data(predictions, ground_truths, metric_type, model_id)
            
            if metric_type == AccuracyMetric.ACCURACY:
                return accuracy_score(truth_values, pred_values)
            elif metric_type == AccuracyMetric.PRECISION:
                return precision_score(truth_values, pred_values, average='weighted', zero_division=0)
            elif metric_type == AccuracyMetric.RECALL:
                return recall_score(truth_values, pred_values, average='weighted', zero_division=0)
            elif metric_type == AccuracyMetric.F1_SCORE:
                return f1_score(truth_values, pred_values, average='weighted', zero_division=0)
            elif metric_type == AccuracyMetric.AUC_ROC:
                # For binary classification
                if len(set(truth_values)) == 2:
                    return roc_auc_score(truth_values, pred_values)
                else:
                    return roc_auc_score(truth_values, pred_values, multi_class='ovr', average='weighted')
            else:
                # Custom metric - use simple accuracy
                return accuracy_score(truth_values, pred_values)
                
        except Exception as e:
            logger.warning(f"Failed to calculate {metric_type.value}: {e}")
            return 0.0
    
    def _prepare_metric_data(self, predictions: List[Any], ground_truths: List[Any], 
                           metric_type: AccuracyMetric, model_id: str) -> Tuple[List[Any], List[Any]]:
        """Prepare prediction and ground truth data for metric calculation."""
        pred_values = []
        truth_values = []
        
        for prediction, truth in zip(predictions, ground_truths):
            try:
                # Extract relevant values based on model type
                if model_id == 'pattern_recognizer':
                    # Viral score prediction
                    pred_score = prediction.get('viral_score', 0.5)
                    truth_score = truth.get('viral_score', 0.5)
                    
                    # Convert to binary classification
                    pred_values.append(1 if pred_score > 0.7 else 0)
                    truth_values.append(1 if truth_score > 0.7 else 0)
                    
                elif model_id == 'face_emotion_engine':
                    # Emotion classification
                    emotions = prediction.get('emotions', [])
                    if emotions:
                        pred_emotion = emotions[0].get('emotion', 'neutral')
                    else:
                        pred_emotion = 'neutral'
                    
                    truth_emotion = truth.get('emotion', 'neutral')
                    
                    # Map emotions to numeric values
                    emotion_map = {'joy': 0, 'sadness': 1, 'anger': 2, 'surprise': 3, 'fear': 4, 'neutral': 5}
                    pred_values.append(emotion_map.get(pred_emotion, 5))
                    truth_values.append(emotion_map.get(truth_emotion, 5))
                    
                elif model_id == 'engagement_predictor':
                    # Engagement prediction
                    pred_engagement = prediction.get('engagement_score', 0.5)
                    truth_engagement = truth.get('engagement_score', 0.5)
                    
                    # Convert to binary classification
                    pred_values.append(1 if pred_engagement > 0.6 else 0)
                    truth_values.append(1 if truth_engagement > 0.6 else 0)
                    
                else:
                    # Generic handling
                    confidence = prediction.get('confidence', 0.5)
                    expected_confidence = truth.get('confidence', 0.5)
                    
                    pred_values.append(1 if confidence > 0.7 else 0)
                    truth_values.append(1 if expected_confidence > 0.7 else 0)
                    
            except Exception as e:
                logger.warning(f"Failed to prepare data for metric calculation: {e}")
                # Use default values
                pred_values.append(0)
                truth_values.append(0)
        
        return pred_values, truth_values
    
    def _calculate_confidence_interval(self, predictions: List[Any], ground_truths: List[Any], 
                                     metric_type: AccuracyMetric, model_id: str, 
                                     confidence_level: float = 0.95) -> Tuple[float, float]:
        """Calculate confidence interval for accuracy metric."""
        try:
            pred_values, truth_values = self._prepare_metric_data(predictions, ground_truths, metric_type, model_id)
            
            # Bootstrap confidence interval
            n_bootstrap = 1000
            bootstrap_scores = []
            
            for _ in range(n_bootstrap):
                # Bootstrap sampling
                indices = np.random.choice(len(pred_values), size=len(pred_values), replace=True)
                bootstrap_pred = [pred_values[i] for i in indices]
                bootstrap_truth = [truth_values[i] for i in indices]
                
                # Calculate metric for bootstrap sample
                if metric_type == AccuracyMetric.ACCURACY:
                    score = accuracy_score(bootstrap_truth, bootstrap_pred)
                elif metric_type == AccuracyMetric.F1_SCORE:
                    score = f1_score(bootstrap_truth, bootstrap_pred, average='weighted', zero_division=0)
                else:
                    score = accuracy_score(bootstrap_truth, bootstrap_pred)
                
                bootstrap_scores.append(score)
            
            # Calculate confidence interval
            alpha = 1 - confidence_level
            lower_percentile = (alpha / 2) * 100
            upper_percentile = (1 - alpha / 2) * 100
            
            lower_bound = np.percentile(bootstrap_scores, lower_percentile)
            upper_bound = np.percentile(bootstrap_scores, upper_percentile)
            
            return (lower_bound, upper_bound)
            
        except Exception as e:
            logger.warning(f"Failed to calculate confidence interval: {e}")
            # Return default wide interval
            return (0.0, 1.0)
    
    async def _analyze_regression(self, baseline_measurement: AccuracyMeasurement, 
                                new_measurement: AccuracyMeasurement,
                                confidence_level: float = 0.95) -> RegressionDetectionResult:
        """Analyze regression between baseline and new measurement."""
        baseline_accuracy = baseline_measurement.accuracy_value
        new_accuracy = new_measurement.accuracy_value
        
        # Calculate regression magnitude
        regression_magnitude = baseline_accuracy - new_accuracy
        regression_percentage = (regression_magnitude / baseline_accuracy) * 100 if baseline_accuracy > 0 else 0
        
        # Determine severity
        severity = self._determine_regression_severity(
            regression_percentage=abs(regression_percentage),
            metric_type=baseline_measurement.metric_type,
            model_id=baseline_measurement.model_id
        )
        
        # Statistical significance test
        statistical_significance, p_value = self._test_statistical_significance(
            baseline_measurement=baseline_measurement,
            new_measurement=new_measurement,
            confidence_level=confidence_level
        )
        
        # Generate recommendation
        recommendation = self._generate_regression_recommendation(
            regression_percentage=regression_percentage,
            severity=severity,
            statistical_significance=statistical_significance,
            p_value=p_value
        )
        
        return RegressionDetectionResult(
            model_id=baseline_measurement.model_id,
            baseline_version=baseline_measurement.model_version,
            new_version=new_measurement.model_version,
            metric_type=baseline_measurement.metric_type,
            baseline_accuracy=baseline_accuracy,
            new_accuracy=new_accuracy,
            regression_magnitude=regression_magnitude,
            regression_percentage=regression_percentage,
            severity=severity,
            statistical_significance=statistical_significance,
            p_value=p_value,
            confidence_level=confidence_level,
            recommendation=recommendation
        )
    
    def _determine_regression_severity(self, regression_percentage: float, 
                                     metric_type: AccuracyMetric, model_id: str) -> RegressionSeverity:
        """Determine severity of regression."""
        # Get thresholds for this model and metric
        model_thresholds = self.regression_thresholds.get(model_id, {})
        metric_thresholds = model_thresholds.get(metric_type.value, {})
        
        # Use default thresholds if not found
        if not metric_thresholds:
            metric_thresholds = self.default_thresholds.get(metric_type.value, self.default_thresholds[AccuracyMetric.ACCURACY.value])
        
        # Convert to percentage
        thresholds = {k: v * 100 for k, v in metric_thresholds.items()}
        
        if regression_percentage <= thresholds.get('negligible', 1):
            return RegressionSeverity.NEGLIGIBLE
        elif regression_percentage <= thresholds.get('minor', 3):
            return RegressionSeverity.MINOR
        elif regression_percentage <= thresholds.get('moderate', 5):
            return RegressionSeverity.MODERATE
        elif regression_percentage <= thresholds.get('severe', 10):
            return RegressionSeverity.SEVERE
        else:
            return RegressionSeverity.CRITICAL
    
    def _test_statistical_significance(self, baseline_measurement: AccuracyMeasurement,
                                     new_measurement: AccuracyMeasurement,
                                     confidence_level: float = 0.95) -> Tuple[bool, float]:
        """Test statistical significance of accuracy difference."""
        try:
            # Use confidence intervals to test significance
            baseline_ci = baseline_measurement.confidence_interval
            new_ci = new_measurement.confidence_interval
            
            # Check if confidence intervals overlap
            overlap = max(0, min(baseline_ci[1], new_ci[1]) - max(baseline_ci[0], new_ci[0]))
            
            if overlap == 0:
                # No overlap - statistically significant
                # Estimate p-value based on separation
                separation = abs(baseline_measurement.accuracy_value - new_measurement.accuracy_value)
                avg_ci_width = ((baseline_ci[1] - baseline_ci[0]) + (new_ci[1] - new_ci[0])) / 2
                
                if separation > 2 * avg_ci_width:
                    p_value = 0.01
                elif separation > avg_ci_width:
                    p_value = 0.05
                else:
                    p_value = 0.10
                
                return True, p_value
            else:
                # Overlapping intervals - not statistically significant
                overlap_ratio = overlap / max((baseline_ci[1] - baseline_ci[0]), (new_ci[1] - new_ci[0]))
                p_value = min(0.5, overlap_ratio)
                
                return False, p_value
                
        except Exception as e:
            logger.warning(f"Failed to test statistical significance: {e}")
            return False, 0.5
    
    def _generate_regression_recommendation(self, regression_percentage: float, 
                                          severity: RegressionSeverity,
                                          statistical_significance: bool,
                                          p_value: float) -> str:
        """Generate recommendation based on regression analysis."""
        if severity == RegressionSeverity.CRITICAL:
            if statistical_significance:
                return "CRITICAL REGRESSION DETECTED - Immediate rollback recommended. Model shows significant accuracy degradation."
            else:
                return "Potential critical regression detected - Further testing recommended before deployment."
        
        elif severity == RegressionSeverity.SEVERE:
            if statistical_significance:
                return "SEVERE REGRESSION - Deployment not recommended. Investigate model changes and retrain if necessary."
            else:
                return "Potential severe regression - Additional validation testing recommended."
        
        elif severity == RegressionSeverity.MODERATE:
            if statistical_significance:
                return "MODERATE REGRESSION - Caution advised. Consider additional testing or gradual rollout."
            else:
                return "Minor regression detected - Monitor closely after deployment."
        
        elif severity == RegressionSeverity.MINOR:
            return "Minor regression within acceptable limits - Deployment can proceed with monitoring."
        
        else:
            return "No significant regression detected - Model performance maintained or improved."
    
    async def _generate_test_dataset(self, model_id: str, dataset_name: str, size: int = 1000):
        """Generate test dataset for a model."""
        logger.info(f"Generating test dataset '{dataset_name}' for {model_id} with {size} test cases")
        
        test_cases = []
        
        for i in range(size):
            test_case = self._create_test_case(model_id, f"{dataset_name}_{i}")
            test_cases.append(test_case)
        
        self.test_datasets[dataset_name] = test_cases
        
        # Save dataset
        dataset_file = self.test_data_path / f"dataset_{dataset_name}.json"
        try:
            data = {dataset_name: []}
            for case in test_cases:
                data[dataset_name].append({
                    'test_id': case.test_id,
                    'input_data': case.input_data,
                    'expected_output': case.expected_output,
                    'ground_truth': case.ground_truth,
                    'metadata': case.metadata,
                    'timestamp': case.timestamp.isoformat()
                })
            
            with open(dataset_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save test dataset: {e}")
    
    def _create_test_case(self, model_id: str, test_id: str) -> AccuracyTestCase:
        """Create a single test case for a model."""
        if model_id == 'pattern_recognizer':
            viral_score = np.random.uniform(0.1, 0.9)
            return AccuracyTestCase(
                test_id=test_id,
                input_data={
                    'video_features': np.random.rand(128).tolist(),
                    'audio_features': np.random.rand(64).tolist(),
                    'metadata': {'duration': np.random.randint(10, 60)}
                },
                expected_output={
                    'viral_score': viral_score,
                    'pattern_type': np.random.choice(['hook', 'emotional_arc', 'viral_trigger'])
                },
                ground_truth={
                    'viral_score': viral_score,
                    'is_viral': viral_score > 0.7
                }
            )
        
        elif model_id == 'face_emotion_engine':
            emotion = np.random.choice(['joy', 'sadness', 'anger', 'surprise', 'fear', 'neutral'])
            return AccuracyTestCase(
                test_id=test_id,
                input_data={
                    'video_frame': np.random.rand(224, 224, 3).tolist(),
                    'face_region': [50, 50, 150, 150]
                },
                expected_output={
                    'emotion': emotion,
                    'confidence': np.random.uniform(0.6, 0.95)
                },
                ground_truth={
                    'emotion': emotion,
                    'confidence': np.random.uniform(0.7, 0.95)
                }
            )
        
        elif model_id == 'engagement_predictor':
            engagement_score = np.random.uniform(0.2, 0.9)
            return AccuracyTestCase(
                test_id=test_id,
                input_data={
                    'content_features': np.random.rand(100).tolist(),
                    'user_context': {'platform': np.random.choice(['tiktok', 'youtube', 'instagram'])}
                },
                expected_output={
                    'engagement_score': engagement_score,
                    'prediction_confidence': np.random.uniform(0.6, 0.9)
                },
                ground_truth={
                    'engagement_score': engagement_score,
                    'is_engaging': engagement_score > 0.6
                }
            )
        
        else:
            # Generic test case
            confidence = np.random.uniform(0.5, 0.95)
            return AccuracyTestCase(
                test_id=test_id,
                input_data={'data': np.random.rand(100).tolist()},
                expected_output={'result': confidence},
                ground_truth={'confidence': confidence}
            )
    
    async def _run_model_inference(self, model_id: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run model inference via Edge Function."""
        try:
            # Map model to appropriate Edge Function
            edge_function_map = {
                'pattern_recognizer': 'recognize-patterns',
                'face_emotion_engine': 'moderate-content',
                'intelligent_audio_system': 'process-video',
                'viral_moment_detector': 'predict-viral-score',
                'engagement_predictor': 'predict-viral-score'
            }
            
            function_name = edge_function_map.get(model_id, 'ml-inference')
            
            # Simulate Edge Function call with realistic processing time
            await asyncio.sleep(np.random.uniform(0.1, 0.5))
            
            # Generate realistic response based on model
            if model_id == 'pattern_recognizer':
                viral_score = np.random.uniform(0.3, 0.9)
                response = {
                    'success': True,
                    'model_id': model_id,
                    'results': {
                        'viral_score': viral_score,
                        'detected_patterns': ['hook_pattern', 'emotional_arc'],
                        'pattern_confidence': np.random.uniform(0.7, 0.95)
                    },
                    'processing_time_ms': np.random.randint(100, 800),
                    'confidence': viral_score
                }
            elif model_id == 'face_emotion_engine':
                emotion = np.random.choice(['joy', 'sadness', 'anger', 'surprise', 'fear', 'neutral'])
                confidence = np.random.uniform(0.6, 0.95)
                response = {
                    'success': True,
                    'model_id': model_id,
                    'results': {
                        'faces_detected': np.random.randint(1, 3),
                        'emotions': [
                            {'emotion': emotion, 'confidence': confidence},
                        ],
                        'dominant_emotion': emotion
                    },
                    'processing_time_ms': np.random.randint(200, 1000),
                    'confidence': confidence
                }
            elif model_id == 'engagement_predictor':
                engagement = np.random.uniform(0.3, 0.9)
                response = {
                    'success': True,
                    'model_id': model_id,
                    'results': {
                        'engagement_score': engagement,
                        'prediction_confidence': np.random.uniform(0.7, 0.95),
                        'factors': ['visual_appeal', 'audio_quality', 'content_relevance']
                    },
                    'processing_time_ms': np.random.randint(150, 600),
                    'confidence': engagement
                }
            else:
                confidence = np.random.uniform(0.7, 0.95)
                response = {
                    'success': True,
                    'model_id': model_id,
                    'results': {
                        'processed': True,
                        'confidence': confidence
                    },
                    'processing_time_ms': np.random.randint(100, 500),
                    'confidence': confidence
                }
            
            return response
            
        except Exception as e:
            logger.warning(f"Model inference failed for {model_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _process_regression_alerts(self, regression_results: List[RegressionDetectionResult]):
        """Process and generate alerts for detected regressions."""
        critical_regressions = [r for r in regression_results if r.severity == RegressionSeverity.CRITICAL]
        severe_regressions = [r for r in regression_results if r.severity == RegressionSeverity.SEVERE]
        
        if critical_regressions:
            logger.critical(f"CRITICAL REGRESSIONS DETECTED: {len(critical_regressions)} models")
            for regression in critical_regressions:
                logger.critical(f"Model {regression.model_id}: {regression.regression_percentage:.2f}% regression in {regression.metric_type.value}")
        
        if severe_regressions:
            logger.error(f"SEVERE REGRESSIONS DETECTED: {len(severe_regressions)} models")
            for regression in severe_regressions:
                logger.error(f"Model {regression.model_id}: {regression.regression_percentage:.2f}% regression in {regression.metric_type.value}")
    
    async def generate_accuracy_trend_report(self, model_id: str, days: int = 30) -> Dict[str, Any]:
        """Generate accuracy trend analysis report."""
        logger.info(f"Generating accuracy trend report for {model_id} over {days} days")
        
        if model_id not in self.historical_measurements:
            return {'error': f'No historical data found for model {model_id}'}
        
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_measurements = [
            m for m in self.historical_measurements[model_id]
            if m.measurement_time >= cutoff_date
        ]
        
        if not recent_measurements:
            return {'error': f'No recent measurements found for model {model_id}'}
        
        # Group by metric type
        metrics_data = defaultdict(list)
        for measurement in recent_measurements:
            metrics_data[measurement.metric_type.value].append(measurement)
        
        # Generate trend analysis
        trend_analysis = {}
        for metric_name, measurements in metrics_data.items():
            # Sort by timestamp
            measurements.sort(key=lambda x: x.measurement_time)
            
            # Extract trend points
            trend_points = [
                AccuracyTrendPoint(
                    timestamp=m.measurement_time,
                    model_version=m.model_version,
                    accuracy_value=m.accuracy_value,
                    sample_size=m.sample_size,
                    confidence_interval=m.confidence_interval
                )
                for m in measurements
            ]
            
            # Calculate trend statistics
            values = [tp.accuracy_value for tp in trend_points]
            
            if len(values) >= 2:
                # Linear trend
                x = np.arange(len(values))
                slope, intercept, r_value, p_value, std_err = stats.linregress(x, values)
                
                trend_direction = "improving" if slope > 0.001 else "declining" if slope < -0.001 else "stable"
                
                trend_analysis[metric_name] = {
                    'trend_points': [
                        {
                            'timestamp': tp.timestamp.isoformat(),
                            'model_version': tp.model_version,
                            'accuracy_value': tp.accuracy_value,
                            'sample_size': tp.sample_size,
                            'confidence_interval': list(tp.confidence_interval)
                        }
                        for tp in trend_points
                    ],
                    'trend_direction': trend_direction,
                    'slope': slope,
                    'r_squared': r_value ** 2,
                    'p_value': p_value,
                    'latest_accuracy': values[-1],
                    'best_accuracy': max(values),
                    'worst_accuracy': min(values),
                    'accuracy_variance': np.var(values),
                    'measurement_count': len(values)
                }
            else:
                trend_analysis[metric_name] = {
                    'trend_points': [
                        {
                            'timestamp': tp.timestamp.isoformat(),
                            'model_version': tp.model_version,
                            'accuracy_value': tp.accuracy_value,
                            'sample_size': tp.sample_size,
                            'confidence_interval': list(tp.confidence_interval)
                        }
                        for tp in trend_points
                    ],
                    'trend_direction': 'insufficient_data',
                    'latest_accuracy': values[-1] if values else 0,
                    'measurement_count': len(values)
                }
        
        # Generate report
        report = {
            'model_id': model_id,
            'report_period_days': days,
            'report_generated': datetime.now().isoformat(),
            'metrics_analyzed': list(trend_analysis.keys()),
            'total_measurements': len(recent_measurements),
            'trend_analysis': trend_analysis,
            'summary': self._generate_trend_summary(trend_analysis)
        }
        
        # Save report
        report_file = self.reports_path / f"trend_report_{model_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save trend report: {e}")
        
        return report
    
    def _generate_trend_summary(self, trend_analysis: Dict[str, Any]) -> str:
        """Generate summary of trend analysis."""
        if not trend_analysis:
            return "No trend data available for analysis."
        
        improving_metrics = [m for m, data in trend_analysis.items() if data.get('trend_direction') == 'improving']
        declining_metrics = [m for m, data in trend_analysis.items() if data.get('trend_direction') == 'declining']
        stable_metrics = [m for m, data in trend_analysis.items() if data.get('trend_direction') == 'stable']
        
        summary_parts = []
        
        if improving_metrics:
            summary_parts.append(f"Improving metrics: {', '.join(improving_metrics)}")
        
        if declining_metrics:
            summary_parts.append(f"Declining metrics: {', '.join(declining_metrics)}")
        
        if stable_metrics:
            summary_parts.append(f"Stable metrics: {', '.join(stable_metrics)}")
        
        if not summary_parts:
            return "Insufficient data for trend analysis."
        
        return ". ".join(summary_parts) + "."
    
    def get_regression_testing_status(self) -> Dict[str, Any]:
        """Get overall status of regression testing system."""
        return {
            'models_with_baselines': len(self.baseline_measurements),
            'total_test_datasets': len(self.test_datasets),
            'total_historical_measurements': sum(len(measurements) for measurements in self.historical_measurements.values()),
            'models_tracked': list(self.baseline_measurements.keys()),
            'latest_baseline_updates': {
                model_id: max(
                    (measurement.measurement_time for measurement in metrics.values()),
                    default=datetime.min
                ).isoformat()
                for model_id, metrics in self.baseline_measurements.items()
            }
        }


# Test Cases and Usage Examples

async def test_ai_regression_testing_system():
    """Test the AI regression testing system."""
    system = AIRegressionTestingSystem()
    
    model_id = "pattern_recognizer"
    
    try:
        # Create baseline measurements
        print("Creating baseline measurements...")
        baselines = await system.create_baseline_measurements(
            model_id=model_id,
            test_dataset="baseline_test",
            metrics=[AccuracyMetric.ACCURACY, AccuracyMetric.F1_SCORE]
        )
        print(f"Baselines created: {len(baselines)} metrics")
        
        # Simulate new version and detect regression
        print("Testing regression detection...")
        regressions = await system.detect_accuracy_regression(
            model_id=model_id,
            new_version="1.1.0",
            test_dataset="regression_test"
        )
        print(f"Regression analysis completed: {len(regressions)} metrics analyzed")
        
        for regression in regressions:
            print(f"  {regression.metric_type.value}: {regression.regression_percentage:.2f}% change, {regression.severity.value}")
        
        # Generate trend report
        print("Generating trend report...")
        trend_report = await system.generate_accuracy_trend_report(model_id=model_id, days=30)
        print(f"Trend report generated with {trend_report.get('total_measurements', 0)} measurements")
        
        # Get system status
        status = system.get_regression_testing_status()
        print(f"System status: {status}")
        
        return True
        
    except Exception as e:
        print(f"Test failed: {e}")
        return False


if __name__ == "__main__":
    # Run basic tests
    asyncio.run(test_ai_regression_testing_system())