"""
Predictive Scaling Patterns - Checkpoint 15.4.3
=================================================

Implements advanced predictive scaling based on usage patterns and historical data.
This system uses machine learning to identify patterns in AI workload demand and
proactively scales resources before demand spikes occur.
"""

import logging
import time
import statistics
import math
from typing import Dict, Any, Optional, List, Tuple, Set
from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict, deque
import json
import sqlite3
import uuid
import numpy as np
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
import pickle

from .ai_auto_scaler import ScalingMetrics, DemandPrediction, WorkloadType

logger = logging.getLogger(__name__)


class PatternType(Enum):
    """Types of scaling patterns."""
    DAILY_CYCLE = "daily_cycle"
    WEEKLY_CYCLE = "weekly_cycle"
    HOURLY_PEAK = "hourly_peak"
    WORKLOAD_BURST = "workload_burst"
    SEASONAL_TREND = "seasonal_trend"
    GRADUAL_GROWTH = "gradual_growth"
    EVENT_DRIVEN = "event_driven"
    ANOMALY = "anomaly"


class PredictionModel(Enum):
    """Types of prediction models."""
    STATISTICAL = "statistical"
    MACHINE_LEARNING = "machine_learning"
    TIME_SERIES = "time_series"
    HYBRID = "hybrid"
    PATTERN_MATCHING = "pattern_matching"


@dataclass
class ScalingPattern:
    """Represents a discovered scaling pattern."""
    pattern_id: str
    pattern_type: PatternType
    confidence: float
    frequency: float  # How often this pattern occurs
    amplitude: float  # Strength of the pattern
    duration_minutes: int
    trigger_conditions: Dict[str, Any]
    historical_accuracy: float
    last_occurrence: datetime
    next_predicted_occurrence: Optional[datetime]
    affected_workloads: Set[WorkloadType]
    resource_impact: Dict[str, float]  # cpu, memory, gpu impact
    cost_impact: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PredictionFeatures:
    """Features used for prediction models."""
    timestamp: datetime
    hour_of_day: int
    day_of_week: int
    day_of_month: int
    month: int
    is_weekend: bool
    is_business_hour: bool
    time_since_last_peak: float  # hours
    recent_trend: float  # growth rate
    seasonal_factor: float
    workload_mix: Dict[WorkloadType, float]
    historical_average: float
    moving_average_5min: float
    moving_average_15min: float
    moving_average_1hour: float
    volatility: float
    external_factors: Dict[str, float] = field(default_factory=dict)


@dataclass
class PredictionResult:
    """Result of pattern-based prediction."""
    timestamp: datetime
    prediction_horizon: int  # minutes
    predicted_metrics: Dict[str, float]
    confidence: float
    contributing_patterns: List[str]
    model_used: PredictionModel
    feature_importance: Dict[str, float]
    prediction_interval_lower: Dict[str, float]
    prediction_interval_upper: Dict[str, float]
    anomaly_probability: float
    recommended_action: str
    risk_assessment: str


class PatternDetector:
    """Detects recurring patterns in scaling metrics."""
    
    def __init__(self):
        self.historical_data = deque(maxlen=50000)  # Large buffer for pattern detection
        self.detected_patterns = {}
        self.pattern_accuracy = defaultdict(list)
        self.feature_extractors = self._initialize_feature_extractors()
        
    def _initialize_feature_extractors(self) -> Dict[str, Callable]:
        """Initialize feature extraction functions."""
        return {
            'fourier_features': self._extract_fourier_features,
            'statistical_features': self._extract_statistical_features,
            'time_features': self._extract_time_features,
            'workload_features': self._extract_workload_features,
            'trend_features': self._extract_trend_features
        }
    
    def add_data_point(self, metrics: ScalingMetrics):
        """Add new data point for pattern analysis."""
        data_point = {
            'timestamp': metrics.timestamp,
            'cpu_utilization': metrics.cpu_utilization,
            'memory_utilization': metrics.memory_utilization,
            'gpu_utilization': metrics.gpu_utilization,
            'request_rate': metrics.request_rate,
            'response_time': metrics.response_time,
            'throughput': metrics.throughput,
            'node_count': metrics.node_count,
            'cost_per_hour': metrics.cost_per_hour,
            'workload_distribution': dict(metrics.workload_distribution)
        }
        
        self.historical_data.append(data_point)
        
        # Trigger pattern detection if we have enough data
        if len(self.historical_data) >= 1000:  # Need substantial data for pattern detection
            self._detect_patterns()
    
    def _detect_patterns(self):
        """Detect patterns in historical data."""
        if len(self.historical_data) < 100:
            return
        
        # Convert to time series data
        data_array = self._prepare_time_series_data()
        
        # Detect different types of patterns
        daily_patterns = self._detect_daily_patterns(data_array)
        weekly_patterns = self._detect_weekly_patterns(data_array)
        hourly_patterns = self._detect_hourly_patterns(data_array)
        workload_patterns = self._detect_workload_patterns(data_array)
        trend_patterns = self._detect_trend_patterns(data_array)
        
        # Update pattern registry
        all_patterns = {
            **daily_patterns,
            **weekly_patterns,
            **hourly_patterns,
            **workload_patterns,
            **trend_patterns
        }
        
        # Update detected patterns with validation
        for pattern_id, pattern in all_patterns.items():
            if self._validate_pattern(pattern):
                self.detected_patterns[pattern_id] = pattern
                logger.info(f"Detected pattern: {pattern.pattern_type.value} "
                           f"(confidence: {pattern.confidence:.2f})")
    
    def _prepare_time_series_data(self) -> np.ndarray:
        """Prepare time series data for pattern analysis."""
        data = list(self.historical_data)
        
        # Extract key metrics as features
        features = []
        for point in data:
            feature_vector = [
                point['cpu_utilization'],
                point['memory_utilization'],
                point['gpu_utilization'],
                point['request_rate'],
                point['response_time'],
                point['throughput'],
                point['node_count']
            ]
            features.append(feature_vector)
        
        return np.array(features)
    
    def _detect_daily_patterns(self, data: np.ndarray) -> Dict[str, ScalingPattern]:
        """Detect daily recurring patterns."""
        patterns = {}
        
        if len(data) < 24 * 7:  # Need at least a week of hourly data
            return patterns
        
        # Analyze hourly patterns within days
        hourly_data = defaultdict(list)
        
        for i, point in enumerate(self.historical_data):
            hour = point['timestamp'].hour
            hourly_data[hour].append(point['cpu_utilization'])
        
        # Find hours with consistent high utilization
        for hour, utilizations in hourly_data.items():
            if len(utilizations) >= 7:  # At least a week of data
                avg_util = statistics.mean(utilizations)
                std_util = statistics.stdev(utilizations)
                
                # Check if this hour consistently shows high utilization
                if avg_util > 0.7 and std_util < 0.2:  # High and consistent
                    pattern_id = f"daily_peak_{hour}"
                    confidence = 1.0 - (std_util / avg_util)  # Lower std = higher confidence
                    
                    patterns[pattern_id] = ScalingPattern(
                        pattern_id=pattern_id,
                        pattern_type=PatternType.DAILY_CYCLE,
                        confidence=confidence,
                        frequency=1.0,  # Daily
                        amplitude=avg_util,
                        duration_minutes=60,  # Assume 1 hour duration
                        trigger_conditions={'hour': hour, 'min_utilization': 0.6},
                        historical_accuracy=0.8,  # Initial estimate
                        last_occurrence=max([p['timestamp'] for p in self.historical_data 
                                           if p['timestamp'].hour == hour]),
                        next_predicted_occurrence=self._predict_next_occurrence(hour, 'daily'),
                        affected_workloads=set(WorkloadType),
                        resource_impact={'cpu': avg_util, 'memory': avg_util * 0.8, 'gpu': avg_util * 1.1},
                        cost_impact=avg_util * 10.0  # Rough estimate
                    )
        
        return patterns
    
    def _detect_weekly_patterns(self, data: np.ndarray) -> Dict[str, ScalingPattern]:
        """Detect weekly recurring patterns."""
        patterns = {}
        
        if len(self.historical_data) < 7 * 24:  # Need at least a week of data
            return patterns
        
        # Analyze patterns by day of week
        daily_data = defaultdict(list)
        
        for point in self.historical_data:
            day_of_week = point['timestamp'].weekday()
            daily_data[day_of_week].append(point['request_rate'])
        
        # Calculate weekly pattern strength
        daily_averages = {}
        for day, rates in daily_data.items():
            if len(rates) >= 3:  # At least 3 weeks of data
                daily_averages[day] = statistics.mean(rates)
        
        if len(daily_averages) >= 5:  # Have data for most days
            overall_avg = statistics.mean(daily_averages.values())
            
            # Find days with significantly different patterns
            for day, avg_rate in daily_averages.items():
                if abs(avg_rate - overall_avg) > overall_avg * 0.3:  # 30% difference
                    pattern_type = "high_weekly" if avg_rate > overall_avg else "low_weekly"
                    pattern_id = f"weekly_{pattern_type}_{day}"
                    
                    confidence = min(0.9, abs(avg_rate - overall_avg) / overall_avg)
                    
                    patterns[pattern_id] = ScalingPattern(
                        pattern_id=pattern_id,
                        pattern_type=PatternType.WEEKLY_CYCLE,
                        confidence=confidence,
                        frequency=1/7,  # Weekly
                        amplitude=avg_rate,
                        duration_minutes=24 * 60,  # Full day
                        trigger_conditions={'day_of_week': day},
                        historical_accuracy=0.75,
                        last_occurrence=max([p['timestamp'] for p in self.historical_data 
                                           if p['timestamp'].weekday() == day]),
                        next_predicted_occurrence=self._predict_next_occurrence(day, 'weekly'),
                        affected_workloads=set(WorkloadType),
                        resource_impact={'cpu': avg_rate/100, 'memory': avg_rate/120, 'gpu': avg_rate/80},
                        cost_impact=avg_rate * 0.1
                    )
        
        return patterns
    
    def _detect_hourly_patterns(self, data: np.ndarray) -> Dict[str, ScalingPattern]:
        """Detect intra-hour patterns and peaks."""
        patterns = {}
        
        # Look for consistent peaks at specific times
        peak_times = []
        
        # Group data by 15-minute intervals
        interval_data = defaultdict(list)
        
        for point in self.historical_data:
            # Create 15-minute interval key
            minute_interval = (point['timestamp'].minute // 15) * 15
            interval_key = f"{point['timestamp'].hour:02d}:{minute_interval:02d}"
            interval_data[interval_key].append(point['cpu_utilization'])
        
        # Find intervals with consistent high utilization
        for interval, utilizations in interval_data.items():
            if len(utilizations) >= 10:  # Sufficient samples
                avg_util = statistics.mean(utilizations)
                
                if avg_util > 0.8:  # High utilization threshold
                    pattern_id = f"hourly_peak_{interval.replace(':', '_')}"
                    
                    patterns[pattern_id] = ScalingPattern(
                        pattern_id=pattern_id,
                        pattern_type=PatternType.HOURLY_PEAK,
                        confidence=min(0.8, avg_util),
                        frequency=24,  # Can occur multiple times per day
                        amplitude=avg_util,
                        duration_minutes=15,
                        trigger_conditions={'time_interval': interval},
                        historical_accuracy=0.7,
                        last_occurrence=datetime.now() - timedelta(hours=1),  # Estimate
                        next_predicted_occurrence=None,  # Complex to predict
                        affected_workloads=set(WorkloadType),
                        resource_impact={'cpu': avg_util, 'memory': avg_util * 0.9, 'gpu': avg_util * 1.2},
                        cost_impact=avg_util * 5.0
                    )
        
        return patterns
    
    def _detect_workload_patterns(self, data: np.ndarray) -> Dict[str, ScalingPattern]:
        """Detect patterns specific to workload types."""
        patterns = {}
        
        # Analyze workload-specific patterns
        workload_metrics = defaultdict(lambda: defaultdict(list))
        
        for point in self.historical_data:
            for workload_str, count in point['workload_distribution'].items():
                try:
                    workload = WorkloadType(workload_str)
                    workload_metrics[workload]['count'].append(count)
                    workload_metrics[workload]['cpu'].append(point['cpu_utilization'])
                    workload_metrics[workload]['timestamp'].append(point['timestamp'])
                except ValueError:
                    continue
        
        # Detect patterns for each workload type
        for workload, metrics in workload_metrics.items():
            if len(metrics['count']) >= 20:
                counts = metrics['count']
                
                # Look for burst patterns (sudden increases in workload)
                if len(counts) > 10:
                    recent_avg = statistics.mean(counts[-10:])
                    historical_avg = statistics.mean(counts[:-10])
                    
                    if recent_avg > historical_avg * 1.5:  # 50% increase
                        pattern_id = f"workload_burst_{workload.value}"
                        
                        patterns[pattern_id] = ScalingPattern(
                            pattern_id=pattern_id,
                            pattern_type=PatternType.WORKLOAD_BURST,
                            confidence=min(0.9, (recent_avg - historical_avg) / historical_avg),
                            frequency=0.1,  # Irregular
                            amplitude=recent_avg,
                            duration_minutes=30,  # Assume 30 minute bursts
                            trigger_conditions={'workload_type': workload.value, 'threshold_multiplier': 1.5},
                            historical_accuracy=0.6,
                            last_occurrence=max(metrics['timestamp']),
                            next_predicted_occurrence=None,
                            affected_workloads={workload},
                            resource_impact={'cpu': 0.8, 'memory': 0.7, 'gpu': 0.9},
                            cost_impact=recent_avg * 0.05
                        )
        
        return patterns
    
    def _detect_trend_patterns(self, data: np.ndarray) -> Dict[str, ScalingPattern]:
        """Detect long-term trend patterns."""
        patterns = {}
        
        if len(self.historical_data) < 100:
            return patterns
        
        # Calculate trend in key metrics
        timestamps = [p['timestamp'].timestamp() for p in self.historical_data]
        cpu_utils = [p['cpu_utilization'] for p in self.historical_data]
        request_rates = [p['request_rate'] for p in self.historical_data]
        
        # Linear regression for trend detection
        cpu_slope, cpu_intercept, cpu_r_value, _, _ = stats.linregress(timestamps, cpu_utils)
        rate_slope, rate_intercept, rate_r_value, _, _ = stats.linregress(timestamps, request_rates)
        
        # Detect significant trends
        if abs(cpu_r_value) > 0.3 and abs(cpu_slope) > 1e-8:  # Significant correlation and slope
            trend_type = "growth" if cpu_slope > 0 else "decline"
            pattern_id = f"cpu_trend_{trend_type}"
            
            patterns[pattern_id] = ScalingPattern(
                pattern_id=pattern_id,
                pattern_type=PatternType.GRADUAL_GROWTH if cpu_slope > 0 else PatternType.SEASONAL_TREND,
                confidence=abs(cpu_r_value),
                frequency=0.01,  # Very long term
                amplitude=abs(cpu_slope) * 86400,  # Slope per day
                duration_minutes=24 * 60 * 7,  # Week-long trends
                trigger_conditions={'metric': 'cpu_utilization', 'slope_threshold': 1e-8},
                historical_accuracy=0.8,
                last_occurrence=datetime.now(),
                next_predicted_occurrence=None,
                affected_workloads=set(WorkloadType),
                resource_impact={'cpu': abs(cpu_slope) * 1000, 'memory': 0.1, 'gpu': 0.1},
                cost_impact=abs(cpu_slope) * 100
            )
        
        return patterns
    
    def _validate_pattern(self, pattern: ScalingPattern) -> bool:
        """Validate that a detected pattern is reliable."""
        # Basic validation criteria
        if pattern.confidence < 0.3:
            return False
        
        if pattern.amplitude <= 0:
            return False
        
        if pattern.duration_minutes <= 0:
            return False
        
        # Pattern-specific validation
        if pattern.pattern_type == PatternType.DAILY_CYCLE:
            # Daily patterns should have reasonable hour ranges
            if 'hour' in pattern.trigger_conditions:
                hour = pattern.trigger_conditions['hour']
                if not (0 <= hour <= 23):
                    return False
        
        return True
    
    def _predict_next_occurrence(self, identifier: int, pattern_type: str) -> Optional[datetime]:
        """Predict when a pattern will next occur."""
        now = datetime.now()
        
        if pattern_type == 'daily':
            # Next occurrence at the same hour tomorrow
            next_occurrence = now.replace(hour=identifier, minute=0, second=0, microsecond=0)
            if next_occurrence <= now:
                next_occurrence += timedelta(days=1)
            return next_occurrence
        
        elif pattern_type == 'weekly':
            # Next occurrence on the same day of week
            days_ahead = identifier - now.weekday()
            if days_ahead <= 0:  # Target day already happened this week
                days_ahead += 7
            return now + timedelta(days=days_ahead)
        
        return None
    
    def get_active_patterns(self, horizon_minutes: int = 60) -> List[ScalingPattern]:
        """Get patterns that are likely to be active in the prediction horizon."""
        active_patterns = []
        current_time = datetime.now()
        target_time = current_time + timedelta(minutes=horizon_minutes)
        
        for pattern in self.detected_patterns.values():
            if self._is_pattern_active(pattern, current_time, target_time):
                active_patterns.append(pattern)
        
        return active_patterns
    
    def _is_pattern_active(self, pattern: ScalingPattern, current_time: datetime, target_time: datetime) -> bool:
        """Check if a pattern is likely to be active in the given time range."""
        if pattern.pattern_type == PatternType.DAILY_CYCLE:
            if 'hour' in pattern.trigger_conditions:
                target_hour = target_time.hour
                pattern_hour = pattern.trigger_conditions['hour']
                return abs(target_hour - pattern_hour) <= 1  # Within 1 hour
        
        elif pattern.pattern_type == PatternType.WEEKLY_CYCLE:
            if 'day_of_week' in pattern.trigger_conditions:
                target_day = target_time.weekday()
                pattern_day = pattern.trigger_conditions['day_of_week']
                return target_day == pattern_day
        
        elif pattern.pattern_type == PatternType.HOURLY_PEAK:
            if 'time_interval' in pattern.trigger_conditions:
                interval = pattern.trigger_conditions['time_interval']
                target_interval = f"{target_time.hour:02d}:{(target_time.minute // 15) * 15:02d}"
                return interval == target_interval
        
        # For other pattern types, use more complex logic or default to active
        return pattern.confidence > 0.5
    
    def get_pattern_insights(self) -> Dict[str, Any]:
        """Get insights about detected patterns."""
        if not self.detected_patterns:
            return {'status': 'no_patterns_detected'}
        
        pattern_types = defaultdict(int)
        total_confidence = 0
        high_confidence_patterns = 0
        
        for pattern in self.detected_patterns.values():
            pattern_types[pattern.pattern_type.value] += 1
            total_confidence += pattern.confidence
            if pattern.confidence > 0.7:
                high_confidence_patterns += 1
        
        return {
            'total_patterns': len(self.detected_patterns),
            'pattern_types': dict(pattern_types),
            'average_confidence': total_confidence / len(self.detected_patterns),
            'high_confidence_patterns': high_confidence_patterns,
            'data_points_analyzed': len(self.historical_data),
            'most_confident_pattern': max(self.detected_patterns.values(), 
                                        key=lambda p: p.confidence).pattern_id
        }


class MLPredictor:
    """Machine learning-based demand predictor."""
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.feature_importance = {}
        self.prediction_history = deque(maxlen=1000)
        self.training_data = deque(maxlen=10000)
        self.is_trained = False
        
    def add_training_data(self, features: PredictionFeatures, target_metrics: Dict[str, float]):
        """Add training data point."""
        training_point = {
            'features': asdict(features),
            'targets': target_metrics,
            'timestamp': features.timestamp
        }
        self.training_data.append(training_point)
        
        # Retrain periodically
        if len(self.training_data) % 100 == 0 and len(self.training_data) >= 500:
            self._train_models()
    
    def _train_models(self):
        """Train ML models for prediction."""
        if len(self.training_data) < 100:
            logger.warning("Insufficient training data for ML models")
            return
        
        try:
            # Prepare training data
            X, y_dict = self._prepare_training_data()
            
            if X.shape[0] < 50:
                logger.warning("Insufficient prepared training data")
                return
            
            # Train models for different target metrics
            target_metrics = ['cpu_utilization', 'memory_utilization', 'gpu_utilization', 'request_rate']
            
            for metric in target_metrics:
                if metric in y_dict and len(y_dict[metric]) > 0:
                    self._train_single_model(metric, X, y_dict[metric])
            
            self.is_trained = True
            logger.info(f"ML models trained with {X.shape[0]} samples")
            
        except Exception as e:
            logger.error(f"Error training ML models: {e}")
    
    def _prepare_training_data(self) -> Tuple[np.ndarray, Dict[str, np.ndarray]]:
        """Prepare training data for ML models."""
        features_list = []
        targets_dict = defaultdict(list)
        
        for point in self.training_data:
            # Extract numerical features
            features = point['features']
            feature_vector = [
                features['hour_of_day'],
                features['day_of_week'],
                features['day_of_month'],
                features['month'],
                1.0 if features['is_weekend'] else 0.0,
                1.0 if features['is_business_hour'] else 0.0,
                features['time_since_last_peak'],
                features['recent_trend'],
                features['seasonal_factor'],
                features['historical_average'],
                features['moving_average_5min'],
                features['moving_average_15min'],
                features['moving_average_1hour'],
                features['volatility']
            ]
            
            # Add workload mix features
            for workload in WorkloadType:
                workload_prop = features['workload_mix'].get(workload, 0.0)
                feature_vector.append(workload_prop)
            
            features_list.append(feature_vector)
            
            # Extract targets
            targets = point['targets']
            for metric, value in targets.items():
                if isinstance(value, (int, float)) and not math.isnan(value):
                    targets_dict[metric].append(value)
                else:
                    targets_dict[metric].append(0.0)  # Fill missing with 0
        
        X = np.array(features_list)
        y_dict = {metric: np.array(values) for metric, values in targets_dict.items()}
        
        return X, y_dict
    
    def _train_single_model(self, metric: str, X: np.ndarray, y: np.ndarray):
        """Train a single ML model for a specific metric."""
        try:
            # Scale features
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            self.scalers[metric] = scaler
            
            # Train Random Forest model
            model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42
            )
            
            model.fit(X_scaled, y)
            self.models[metric] = model
            
            # Store feature importance
            feature_names = self._get_feature_names()
            importance_dict = dict(zip(feature_names, model.feature_importances_))
            self.feature_importance[metric] = importance_dict
            
            # Validate model
            predictions = model.predict(X_scaled)
            mae = mean_absolute_error(y, predictions)
            mse = mean_squared_error(y, predictions)
            
            logger.info(f"Trained {metric} model - MAE: {mae:.4f}, MSE: {mse:.4f}")
            
        except Exception as e:
            logger.error(f"Error training model for {metric}: {e}")
    
    def _get_feature_names(self) -> List[str]:
        """Get feature names for ML models."""
        base_features = [
            'hour_of_day', 'day_of_week', 'day_of_month', 'month',
            'is_weekend', 'is_business_hour', 'time_since_last_peak',
            'recent_trend', 'seasonal_factor', 'historical_average',
            'moving_average_5min', 'moving_average_15min', 'moving_average_1hour',
            'volatility'
        ]
        
        workload_features = [f'workload_{wt.value}' for wt in WorkloadType]
        
        return base_features + workload_features
    
    def predict(self, features: PredictionFeatures) -> Dict[str, float]:
        """Make predictions using trained ML models."""
        if not self.is_trained or not self.models:
            return {}
        
        try:
            # Prepare feature vector
            feature_vector = self._features_to_vector(features)
            
            predictions = {}
            
            for metric, model in self.models.items():
                if metric in self.scalers:
                    # Scale features
                    X_scaled = self.scalers[metric].transform([feature_vector])
                    
                    # Make prediction
                    prediction = model.predict(X_scaled)[0]
                    predictions[metric] = max(0.0, min(1.0, prediction))  # Clamp to [0, 1]
            
            return predictions
            
        except Exception as e:
            logger.error(f"Error making ML predictions: {e}")
            return {}
    
    def _features_to_vector(self, features: PredictionFeatures) -> List[float]:
        """Convert features to numerical vector."""
        feature_vector = [
            features.hour_of_day,
            features.day_of_week,
            features.day_of_month,
            features.month,
            1.0 if features.is_weekend else 0.0,
            1.0 if features.is_business_hour else 0.0,
            features.time_since_last_peak,
            features.recent_trend,
            features.seasonal_factor,
            features.historical_average,
            features.moving_average_5min,
            features.moving_average_15min,
            features.moving_average_1hour,
            features.volatility
        ]
        
        # Add workload mix features
        for workload in WorkloadType:
            workload_prop = features.workload_mix.get(workload, 0.0)
            feature_vector.append(workload_prop)
        
        return feature_vector
    
    def get_feature_importance(self, metric: str) -> Dict[str, float]:
        """Get feature importance for a specific metric."""
        return self.feature_importance.get(metric, {})
    
    def get_model_stats(self) -> Dict[str, Any]:
        """Get ML model statistics."""
        return {
            'is_trained': self.is_trained,
            'models_available': list(self.models.keys()),
            'training_data_points': len(self.training_data),
            'prediction_history': len(self.prediction_history),
            'feature_count': len(self._get_feature_names())
        }


class PredictiveScalingEngine:
    """Main engine for predictive scaling based on patterns."""
    
    def __init__(self, db_path: str = "predictive_scaling.db"):
        self.db_path = db_path
        self.pattern_detector = PatternDetector()
        self.ml_predictor = MLPredictor()
        self.feature_calculator = FeatureCalculator()
        
        # Initialize database
        self._init_database()
        
        logger.info("Predictive Scaling Engine initialized")
    
    def _init_database(self):
        """Initialize predictive scaling database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Patterns table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scaling_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pattern_id TEXT UNIQUE NOT NULL,
                    pattern_type TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    frequency REAL,
                    amplitude REAL,
                    duration_minutes INTEGER,
                    historical_accuracy REAL,
                    last_occurrence TIMESTAMP,
                    next_predicted_occurrence TIMESTAMP,
                    pattern_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Predictions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pattern_predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP NOT NULL,
                    prediction_horizon INTEGER,
                    model_used TEXT,
                    confidence REAL,
                    predicted_metrics TEXT,
                    contributing_patterns TEXT,
                    feature_importance TEXT,
                    anomaly_probability REAL,
                    prediction_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
    
    def add_metrics(self, metrics: ScalingMetrics):
        """Add new metrics for pattern analysis and ML training."""
        # Add to pattern detector
        self.pattern_detector.add_data_point(metrics)
        
        # Calculate features for ML training
        features = self.feature_calculator.calculate_features(metrics)
        
        # Add to ML training data
        target_metrics = {
            'cpu_utilization': metrics.cpu_utilization,
            'memory_utilization': metrics.memory_utilization,
            'gpu_utilization': metrics.gpu_utilization,
            'request_rate': metrics.request_rate,
            'response_time': metrics.response_time,
            'throughput': metrics.throughput
        }
        
        self.ml_predictor.add_training_data(features, target_metrics)
    
    def predict_demand(self, horizon_minutes: int = 30) -> PredictionResult:
        """Make comprehensive demand prediction using patterns and ML."""
        current_time = datetime.now()
        target_time = current_time + timedelta(minutes=horizon_minutes)
        
        # Get active patterns for the prediction horizon
        active_patterns = self.pattern_detector.get_active_patterns(horizon_minutes)
        
        # Calculate features for prediction
        features = self.feature_calculator.calculate_prediction_features(target_time)
        
        # Get ML predictions
        ml_predictions = self.ml_predictor.predict(features)
        
        # Combine pattern-based and ML-based predictions
        combined_predictions = self._combine_predictions(active_patterns, ml_predictions, features)
        
        # Calculate confidence
        confidence = self._calculate_prediction_confidence(active_patterns, ml_predictions)
        
        # Get feature importance
        feature_importance = {}
        if ml_predictions:
            for metric in ml_predictions.keys():
                importance = self.ml_predictor.get_feature_importance(metric)
                if importance:
                    feature_importance.update(importance)
        
        # Calculate prediction intervals (confidence bounds)
        prediction_intervals = self._calculate_prediction_intervals(combined_predictions, confidence)
        
        # Assess anomaly probability
        anomaly_probability = self._assess_anomaly_probability(combined_predictions, features)
        
        # Generate recommendation
        recommendation = self._generate_recommendation(combined_predictions, confidence, anomaly_probability)
        
        # Create prediction result
        result = PredictionResult(
            timestamp=current_time,
            prediction_horizon=horizon_minutes,
            predicted_metrics=combined_predictions,
            confidence=confidence,
            contributing_patterns=[p.pattern_id for p in active_patterns],
            model_used=PredictionModel.HYBRID,
            feature_importance=feature_importance,
            prediction_interval_lower=prediction_intervals['lower'],
            prediction_interval_upper=prediction_intervals['upper'],
            anomaly_probability=anomaly_probability,
            recommended_action=recommendation,
            risk_assessment=self._assess_risk(combined_predictions, confidence)
        )
        
        # Store prediction
        self._store_prediction(result)
        
        return result
    
    def _combine_predictions(self, patterns: List[ScalingPattern], 
                           ml_predictions: Dict[str, float],
                           features: PredictionFeatures) -> Dict[str, float]:
        """Combine pattern-based and ML-based predictions."""
        combined = {}
        
        # Start with ML predictions if available
        if ml_predictions:
            combined.update(ml_predictions)
        
        # Apply pattern adjustments
        for pattern in patterns:
            pattern_impact = self._calculate_pattern_impact(pattern, features)
            
            for metric, impact in pattern_impact.items():
                if metric in combined:
                    # Weighted combination based on pattern confidence
                    weight = pattern.confidence * 0.3  # Pattern influence
                    combined[metric] = combined[metric] * (1 - weight) + impact * weight
                else:
                    combined[metric] = impact * pattern.confidence
        
        # Ensure reasonable bounds
        for metric, value in combined.items():
            combined[metric] = max(0.0, min(1.0, value))
        
        # Fill missing metrics with baseline estimates
        baseline_metrics = {
            'cpu_utilization': features.historical_average,
            'memory_utilization': features.historical_average * 0.8,
            'gpu_utilization': features.historical_average * 1.1,
            'request_rate': features.moving_average_1hour * features.seasonal_factor,
            'response_time': 1.0,  # Default 1 second
            'throughput': features.moving_average_1hour * 0.8
        }
        
        for metric, baseline in baseline_metrics.items():
            if metric not in combined:
                combined[metric] = baseline
        
        return combined
    
    def _calculate_pattern_impact(self, pattern: ScalingPattern, 
                                features: PredictionFeatures) -> Dict[str, float]:
        """Calculate the impact of a pattern on predictions."""
        impact = {}
        
        base_impact = pattern.amplitude * pattern.confidence
        
        # Apply pattern-specific logic
        if pattern.pattern_type == PatternType.DAILY_CYCLE:
            # Daily patterns affect CPU/memory/GPU similarly
            impact['cpu_utilization'] = base_impact
            impact['memory_utilization'] = base_impact * 0.8
            impact['gpu_utilization'] = base_impact * 1.2
            
        elif pattern.pattern_type == PatternType.WORKLOAD_BURST:
            # Workload bursts primarily affect request rate and CPU
            impact['request_rate'] = base_impact * 2.0
            impact['cpu_utilization'] = base_impact * 1.5
            
        elif pattern.pattern_type == PatternType.HOURLY_PEAK:
            # Hourly peaks are typically short and intense
            impact['cpu_utilization'] = base_impact * 1.3
            impact['gpu_utilization'] = base_impact * 1.4
            
        else:
            # Default impact based on pattern resource impact
            for resource, resource_impact in pattern.resource_impact.items():
                if resource == 'cpu':
                    impact['cpu_utilization'] = resource_impact * pattern.confidence
                elif resource == 'memory':
                    impact['memory_utilization'] = resource_impact * pattern.confidence
                elif resource == 'gpu':
                    impact['gpu_utilization'] = resource_impact * pattern.confidence
        
        return impact
    
    def _calculate_prediction_confidence(self, patterns: List[ScalingPattern], 
                                       ml_predictions: Dict[str, float]) -> float:
        """Calculate overall prediction confidence."""
        confidence_factors = []
        
        # ML confidence (based on training data size and model performance)
        if ml_predictions:
            ml_confidence = min(0.8, len(self.ml_predictor.training_data) / 1000)
            confidence_factors.append(ml_confidence)
        
        # Pattern confidence
        if patterns:
            pattern_confidence = statistics.mean([p.confidence for p in patterns])
            confidence_factors.append(pattern_confidence)
        
        # Data recency confidence
        data_recency = min(0.9, len(self.pattern_detector.historical_data) / 1000)
        confidence_factors.append(data_recency)
        
        if confidence_factors:
            return statistics.mean(confidence_factors)
        else:
            return 0.3  # Low confidence without data
    
    def _calculate_prediction_intervals(self, predictions: Dict[str, float], 
                                      confidence: float) -> Dict[str, Dict[str, float]]:
        """Calculate prediction confidence intervals."""
        uncertainty = 1.0 - confidence
        interval_width = uncertainty * 0.5  # 50% of uncertainty as interval width
        
        intervals = {
            'lower': {},
            'upper': {}
        }
        
        for metric, value in predictions.items():
            intervals['lower'][metric] = max(0.0, value - interval_width)
            intervals['upper'][metric] = min(1.0, value + interval_width)
        
        return intervals
    
    def _assess_anomaly_probability(self, predictions: Dict[str, float], 
                                  features: PredictionFeatures) -> float:
        """Assess probability of anomalous conditions."""
        anomaly_score = 0.0
        
        # Check for extreme predictions
        for metric, value in predictions.items():
            if value > 0.9 or value < 0.1:
                anomaly_score += 0.2
        
        # Check for unusual time patterns
        if features.is_weekend and features.is_business_hour:
            anomaly_score += 0.1  # Unusual for business hours on weekend
        
        # Check volatility
        if features.volatility > 0.5:
            anomaly_score += 0.3
        
        # Check recent trend
        if abs(features.recent_trend) > 0.2:
            anomaly_score += 0.2
        
        return min(1.0, anomaly_score)
    
    def _generate_recommendation(self, predictions: Dict[str, float], 
                               confidence: float, anomaly_probability: float) -> str:
        """Generate scaling recommendation based on predictions."""
        max_utilization = max([
            predictions.get('cpu_utilization', 0),
            predictions.get('memory_utilization', 0),
            predictions.get('gpu_utilization', 0)
        ])
        
        if anomaly_probability > 0.7:
            return "Monitor closely - anomalous conditions predicted"
        elif max_utilization > 0.8 and confidence > 0.7:
            return "Scale up proactively - high utilization predicted"
        elif max_utilization < 0.3 and confidence > 0.6:
            return "Consider scaling down - low utilization predicted"
        elif confidence < 0.5:
            return "Maintain current scale - low prediction confidence"
        else:
            return "Maintain current scale - normal conditions predicted"
    
    def _assess_risk(self, predictions: Dict[str, float], confidence: float) -> str:
        """Assess risk level of predictions."""
        max_util = max(predictions.get('cpu_utilization', 0),
                      predictions.get('memory_utilization', 0),
                      predictions.get('gpu_utilization', 0))
        
        if confidence < 0.4:
            return "high"  # High risk due to low confidence
        elif max_util > 0.9:
            return "high"  # High risk due to predicted overload
        elif max_util > 0.7:
            return "medium"
        else:
            return "low"
    
    def _store_prediction(self, result: PredictionResult):
        """Store prediction result in database."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO pattern_predictions 
                (timestamp, prediction_horizon, model_used, confidence,
                 predicted_metrics, contributing_patterns, feature_importance,
                 anomaly_probability, prediction_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result.timestamp,
                result.prediction_horizon,
                result.model_used.value,
                result.confidence,
                json.dumps(result.predicted_metrics),
                json.dumps(result.contributing_patterns),
                json.dumps(result.feature_importance),
                result.anomaly_probability,
                json.dumps(asdict(result), default=str)
            ))
            conn.commit()
    
    def get_prediction_insights(self) -> Dict[str, Any]:
        """Get insights about predictive scaling performance."""
        pattern_insights = self.pattern_detector.get_pattern_insights()
        ml_stats = self.ml_predictor.get_model_stats()
        
        return {
            'pattern_detection': pattern_insights,
            'ml_models': ml_stats,
            'total_data_points': len(self.pattern_detector.historical_data),
            'prediction_capabilities': {
                'pattern_based': len(self.pattern_detector.detected_patterns) > 0,
                'ml_based': ml_stats['is_trained'],
                'hybrid': ml_stats['is_trained'] and len(self.pattern_detector.detected_patterns) > 0
            }
        }


class FeatureCalculator:
    """Calculates features for prediction models."""
    
    def __init__(self):
        self.metrics_history = deque(maxlen=1000)
    
    def calculate_features(self, metrics: ScalingMetrics) -> PredictionFeatures:
        """Calculate features from current metrics."""
        self.metrics_history.append(metrics)
        
        return self.calculate_prediction_features(metrics.timestamp)
    
    def calculate_prediction_features(self, target_time: datetime) -> PredictionFeatures:
        """Calculate features for a specific prediction time."""
        # Time features
        hour_of_day = target_time.hour
        day_of_week = target_time.weekday()
        day_of_month = target_time.day
        month = target_time.month
        is_weekend = day_of_week >= 5
        is_business_hour = 9 <= hour_of_day <= 17
        
        # Historical analysis
        historical_average = 0.5  # Default
        moving_averages = {'5min': 0.5, '15min': 0.5, '1hour': 0.5}
        volatility = 0.1
        recent_trend = 0.0
        time_since_last_peak = 12.0  # Default 12 hours
        
        if len(self.metrics_history) > 0:
            recent_data = list(self.metrics_history)
            
            # Calculate historical average
            cpu_utils = [m.cpu_utilization for m in recent_data]
            if cpu_utils:
                historical_average = statistics.mean(cpu_utils)
                volatility = statistics.stdev(cpu_utils) if len(cpu_utils) > 1 else 0.1
            
            # Calculate moving averages (simplified)
            if len(recent_data) >= 5:
                moving_averages['5min'] = statistics.mean([m.cpu_utilization for m in recent_data[-5:]])
            if len(recent_data) >= 15:
                moving_averages['15min'] = statistics.mean([m.cpu_utilization for m in recent_data[-15:]])
            if len(recent_data) >= 60:
                moving_averages['1hour'] = statistics.mean([m.cpu_utilization for m in recent_data[-60:]])
            
            # Calculate recent trend
            if len(recent_data) >= 10:
                recent_cpu = [m.cpu_utilization for m in recent_data[-10:]]
                older_cpu = [m.cpu_utilization for m in recent_data[-20:-10]] if len(recent_data) >= 20 else recent_cpu
                
                if older_cpu:
                    recent_trend = statistics.mean(recent_cpu) - statistics.mean(older_cpu)
        
        # Seasonal factor (simplified)
        seasonal_factor = 1.0
        if 9 <= hour_of_day <= 11 or 14 <= hour_of_day <= 16:
            seasonal_factor = 1.3  # Peak hours
        elif 0 <= hour_of_day <= 6:
            seasonal_factor = 0.7  # Off hours
        
        # Workload mix (simplified - even distribution)
        workload_mix = {wt: 1.0 / len(WorkloadType) for wt in WorkloadType}
        
        return PredictionFeatures(
            timestamp=target_time,
            hour_of_day=hour_of_day,
            day_of_week=day_of_week,
            day_of_month=day_of_month,
            month=month,
            is_weekend=is_weekend,
            is_business_hour=is_business_hour,
            time_since_last_peak=time_since_last_peak,
            recent_trend=recent_trend,
            seasonal_factor=seasonal_factor,
            workload_mix=workload_mix,
            historical_average=historical_average,
            moving_average_5min=moving_averages['5min'],
            moving_average_15min=moving_averages['15min'],
            moving_average_1hour=moving_averages['1hour'],
            volatility=volatility
        )


# Example usage
if __name__ == "__main__":
    import random
    
    # Create predictive scaling engine
    engine = PredictiveScalingEngine()
    
    # Simulate historical data
    for i in range(200):
        metrics = ScalingMetrics(
            timestamp=datetime.now() - timedelta(minutes=i*5),
            cpu_utilization=random.uniform(0.2, 0.9),
            memory_utilization=random.uniform(0.3, 0.8),
            gpu_utilization=random.uniform(0.1, 0.95),
            network_utilization=random.uniform(0.1, 0.6),
            disk_utilization=random.uniform(0.1, 0.5),
            request_rate=random.uniform(10, 100),
            response_time=random.uniform(0.5, 3.0),
            queue_depth=random.randint(0, 20),
            error_rate=random.uniform(0.0, 0.1),
            throughput=random.uniform(20, 80),
            active_connections=random.randint(50, 200),
            pending_requests=random.randint(0, 10),
            cost_per_hour=random.uniform(10, 50),
            efficiency_score=random.uniform(0.6, 0.95),
            workload_distribution={
                WorkloadType.VIRAL_PREDICTION: random.randint(10, 50),
                WorkloadType.CONTENT_MODERATION: random.randint(10, 40)
            },
            node_count=random.randint(3, 8),
            healthy_nodes=random.randint(2, 8),
            degraded_nodes=random.randint(0, 2),
            failed_nodes=random.randint(0, 1)
        )
        
        engine.add_metrics(metrics)
    
    # Make prediction
    prediction = engine.predict_demand(horizon_minutes=30)
    
    print("Predictive Scaling Prediction:")
    print(json.dumps(asdict(prediction), indent=2, default=str))
    
    # Get insights
    insights = engine.get_prediction_insights()
    print("\nPrediction Insights:")
    print(json.dumps(insights, indent=2))