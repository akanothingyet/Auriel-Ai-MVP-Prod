"""
Data Quality Monitoring Dashboard (Phase 9.2.4)
Claude #4 - Data Quality Framework

Provides comprehensive data profiling and quality monitoring dashboards
for real-time visibility into data quality metrics and trends.
"""

import asyncio
import logging
import json
import time
import statistics
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from collections import defaultdict, deque
from enum import Enum
import pandas as pd

from .validation_rules import get_validation_registry, ValidationSeverity
from .consistency_checks import get_consistency_orchestrator, ConsistencyLevel
from .referential_integrity import get_integrity_orchestrator, IntegrityLevel

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of data quality metrics"""
    VALIDATION_RATE = "validation_rate"
    CONSISTENCY_SCORE = "consistency_score"
    INTEGRITY_SCORE = "integrity_score"
    COMPLETENESS_RATE = "completeness_rate"
    ACCURACY_SCORE = "accuracy_score"
    TIMELINESS_SCORE = "timeliness_score"
    UNIQUENESS_RATE = "uniqueness_rate"
    VOLUME_TREND = "volume_trend"


class AlertLevel(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class DataQualityMetric:
    """Individual data quality metric"""
    metric_id: str
    metric_name: str
    metric_type: MetricType
    value: float
    target_value: float
    threshold_warning: float
    threshold_critical: float
    timestamp: datetime = field(default_factory=datetime.now)
    entity_type: str = ""
    entity_id: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def status(self) -> AlertLevel:
        """Determine metric status based on thresholds"""
        if self.value <= self.threshold_critical:
            return AlertLevel.CRITICAL
        elif self.value <= self.threshold_warning:
            return AlertLevel.WARNING
        else:
            return AlertLevel.INFO
    
    @property
    def variance_from_target(self) -> float:
        """Calculate variance from target value"""
        return abs(self.value - self.target_value)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            **asdict(self),
            "metric_type": self.metric_type.value,
            "timestamp": self.timestamp.isoformat(),
            "status": self.status.value,
            "variance_from_target": self.variance_from_target
        }


@dataclass
class DataQualityAlert:
    """Data quality alert"""
    alert_id: str
    alert_level: AlertLevel
    metric_id: str
    metric_name: str
    entity_type: str
    entity_id: str
    message: str
    current_value: float
    threshold_value: float
    timestamp: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    resolved: bool = False
    resolution_note: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            **asdict(self),
            "alert_level": self.alert_level.value,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class DataProfile:
    """Data profile for a dataset/table"""
    entity_name: str
    entity_type: str
    profile_timestamp: datetime
    record_count: int
    column_count: int
    data_quality_score: float
    completeness_score: float
    accuracy_score: float
    consistency_score: float
    uniqueness_score: float
    timeliness_score: float
    column_profiles: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    quality_trends: List[Dict[str, Any]] = field(default_factory=list)
    anomalies_detected: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            **asdict(self),
            "profile_timestamp": self.profile_timestamp.isoformat()
        }


class DataProfiler:
    """Advanced data profiling engine"""
    
    def __init__(self):
        self.profile_cache: Dict[str, DataProfile] = {}
        self.profile_history: List[DataProfile] = []
    
    async def profile_dataset(self, entity_name: str, data: pd.DataFrame) -> DataProfile:
        """Create comprehensive data profile for dataset"""
        start_time = time.time()
        
        if data.empty:
            return self._create_empty_profile(entity_name)
        
        # Basic metrics
        record_count = len(data)
        column_count = len(data.columns)
        
        # Column-level profiling
        column_profiles = {}
        for column in data.columns:
            column_profiles[column] = await self._profile_column(data[column])
        
        # Calculate quality scores
        completeness_score = self._calculate_completeness_score(data)
        accuracy_score = self._calculate_accuracy_score(data, column_profiles)
        consistency_score = self._calculate_consistency_score(data, column_profiles)
        uniqueness_score = self._calculate_uniqueness_score(data, column_profiles)
        timeliness_score = self._calculate_timeliness_score(data)
        
        # Overall data quality score (weighted average)
        data_quality_score = (
            completeness_score * 0.25 +
            accuracy_score * 0.25 +
            consistency_score * 0.25 +
            uniqueness_score * 0.15 +
            timeliness_score * 0.10
        )
        
        # Detect anomalies
        anomalies = await self._detect_anomalies(data, column_profiles)
        
        # Quality trends (if previous profiles exist)
        quality_trends = self._calculate_quality_trends(entity_name)
        
        profile = DataProfile(
            entity_name=entity_name,
            entity_type="table",
            profile_timestamp=datetime.now(),
            record_count=record_count,
            column_count=column_count,
            data_quality_score=data_quality_score,
            completeness_score=completeness_score,
            accuracy_score=accuracy_score,
            consistency_score=consistency_score,
            uniqueness_score=uniqueness_score,
            timeliness_score=timeliness_score,
            column_profiles=column_profiles,
            quality_trends=quality_trends,
            anomalies_detected=anomalies
        )
        
        # Cache and store in history
        self.profile_cache[entity_name] = profile
        self.profile_history.append(profile)
        
        # Keep only last 100 profiles in history
        if len(self.profile_history) > 100:
            self.profile_history = self.profile_history[-100:]
        
        execution_time = (time.time() - start_time) * 1000
        logger.info(f"Profiled {entity_name}: {record_count} records, "
                   f"quality score {data_quality_score:.2f}, "
                   f"execution time {execution_time:.2f}ms")
        
        return profile
    
    async def _profile_column(self, series: pd.Series) -> Dict[str, Any]:
        """Profile individual column"""
        profile = {
            "column_name": series.name,
            "dtype": str(series.dtype),
            "count": len(series),
            "non_null_count": series.count(),
            "null_count": series.isnull().sum(),
            "null_percentage": (series.isnull().sum() / len(series) * 100) if len(series) > 0 else 0,
            "unique_count": series.nunique(),
            "unique_percentage": (series.nunique() / len(series) * 100) if len(series) > 0 else 0,
            "memory_usage": series.memory_usage(deep=True)
        }
        
        # Type-specific profiling
        if pd.api.types.is_numeric_dtype(series):
            numeric_series = pd.to_numeric(series, errors='coerce').dropna()
            if len(numeric_series) > 0:
                profile.update({
                    "min": float(numeric_series.min()),
                    "max": float(numeric_series.max()),
                    "mean": float(numeric_series.mean()),
                    "median": float(numeric_series.median()),
                    "std": float(numeric_series.std()),
                    "q1": float(numeric_series.quantile(0.25)),
                    "q3": float(numeric_series.quantile(0.75)),
                    "outliers_iqr": self._detect_outliers_iqr(numeric_series),
                    "outliers_zscore": self._detect_outliers_zscore(numeric_series)
                })
        
        elif pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series):
            string_series = series.dropna().astype(str)
            if len(string_series) > 0:
                lengths = string_series.str.len()
                profile.update({
                    "avg_length": lengths.mean(),
                    "min_length": lengths.min(),
                    "max_length": lengths.max(),
                    "most_common": string_series.value_counts().head(5).to_dict(),
                    "pattern_analysis": self._analyze_string_patterns(string_series)
                })
        
        elif pd.api.types.is_datetime64_any_dtype(series):
            datetime_series = pd.to_datetime(series, errors='coerce').dropna()
            if len(datetime_series) > 0:
                profile.update({
                    "min_date": datetime_series.min().isoformat(),
                    "max_date": datetime_series.max().isoformat(),
                    "date_range_days": (datetime_series.max() - datetime_series.min()).days,
                    "future_dates": (datetime_series > datetime.now()).sum(),
                    "past_dates": (datetime_series < datetime.now()).sum()
                })
        
        # Data quality indicators
        profile.update({
            "completeness_score": (1 - profile["null_percentage"] / 100) * 100,
            "uniqueness_score": profile["unique_percentage"],
            "quality_flags": self._identify_quality_flags(profile, series)
        })
        
        return profile
    
    def _detect_outliers_iqr(self, series: pd.Series) -> Dict[str, Any]:
        """Detect outliers using IQR method"""
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        outliers = series[(series < lower_bound) | (series > upper_bound)]
        
        return {
            "count": len(outliers),
            "percentage": (len(outliers) / len(series) * 100) if len(series) > 0 else 0,
            "lower_bound": float(lower_bound),
            "upper_bound": float(upper_bound),
            "outlier_values": outliers.tolist()[:20]  # Limit to 20 examples
        }
    
    def _detect_outliers_zscore(self, series: pd.Series, threshold: float = 3) -> Dict[str, Any]:
        """Detect outliers using Z-score method"""
        z_scores = abs((series - series.mean()) / series.std())
        outliers = series[z_scores > threshold]
        
        return {
            "count": len(outliers),
            "percentage": (len(outliers) / len(series) * 100) if len(series) > 0 else 0,
            "threshold": threshold,
            "outlier_values": outliers.tolist()[:20]  # Limit to 20 examples
        }
    
    def _analyze_string_patterns(self, series: pd.Series) -> Dict[str, Any]:
        """Analyze string patterns and formats"""
        patterns = {
            "email_like": series.str.contains(r'^[^@]+@[^@]+\.[^@]+$', na=False).sum(),
            "url_like": series.str.contains(r'^https?://', na=False).sum(),
            "phone_like": series.str.contains(r'^\+?[\d\-\(\)\s]{10,}$', na=False).sum(),
            "uuid_like": series.str.contains(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', na=False, case=False).sum(),
            "numeric_like": series.str.contains(r'^\d+$', na=False).sum(),
            "alpha_only": series.str.contains(r'^[a-zA-Z]+$', na=False).sum(),
            "alphanumeric_only": series.str.contains(r'^[a-zA-Z0-9]+$', na=False).sum()
        }
        
        total = len(series)
        return {pattern: {"count": count, "percentage": (count / total * 100) if total > 0 else 0}
                for pattern, count in patterns.items()}
    
    def _identify_quality_flags(self, profile: Dict[str, Any], series: pd.Series) -> List[str]:
        """Identify potential data quality issues"""
        flags = []
        
        # High null percentage
        if profile["null_percentage"] > 20:
            flags.append("high_null_percentage")
        
        # Low uniqueness (except for categorical fields)
        if profile["unique_percentage"] < 10 and profile["unique_count"] > 1:
            flags.append("low_uniqueness")
        
        # Suspicious string lengths
        if "avg_length" in profile:
            if profile["max_length"] > profile["avg_length"] * 5:
                flags.append("inconsistent_string_lengths")
        
        # Potential duplicates
        if profile["unique_count"] < profile["non_null_count"]:
            duplicate_percentage = (1 - profile["unique_count"] / profile["non_null_count"]) * 100
            if duplicate_percentage > 10:
                flags.append("high_duplicate_rate")
        
        # Outliers
        if "outliers_iqr" in profile and profile["outliers_iqr"]["percentage"] > 5:
            flags.append("high_outlier_rate")
        
        return flags
    
    def _calculate_completeness_score(self, data: pd.DataFrame) -> float:
        """Calculate overall completeness score"""
        if data.empty:
            return 0.0
        
        total_cells = data.size
        non_null_cells = data.count().sum()
        
        return (non_null_cells / total_cells * 100) if total_cells > 0 else 0.0
    
    def _calculate_accuracy_score(self, data: pd.DataFrame, column_profiles: Dict[str, Dict[str, Any]]) -> float:
        """Calculate accuracy score based on data types and formats"""
        if data.empty:
            return 0.0
        
        accuracy_scores = []
        
        for column, profile in column_profiles.items():
            column_score = 100.0  # Start with perfect score
            
            # Penalize for quality flags
            quality_flags = profile.get("quality_flags", [])
            for flag in quality_flags:
                if flag == "inconsistent_string_lengths":
                    column_score -= 10
                elif flag == "high_outlier_rate":
                    column_score -= 15
                elif flag == "low_uniqueness" and column != "category":
                    column_score -= 5
            
            # Check for format consistency
            if "pattern_analysis" in profile:
                patterns = profile["pattern_analysis"]
                # If majority follows a pattern, that's good
                max_pattern_pct = max([p["percentage"] for p in patterns.values()] + [0])
                if max_pattern_pct < 50:  # No dominant pattern
                    column_score -= 10
            
            accuracy_scores.append(max(0, column_score))
        
        return statistics.mean(accuracy_scores) if accuracy_scores else 0.0
    
    def _calculate_consistency_score(self, data: pd.DataFrame, column_profiles: Dict[str, Dict[str, Any]]) -> float:
        """Calculate consistency score"""
        if data.empty:
            return 0.0
        
        consistency_scores = []
        
        for column, profile in column_profiles.items():
            column_score = 100.0
            
            # Check for data type consistency
            if profile["dtype"] == "object":
                # For object columns, check if values are consistently typed
                series = data[column].dropna()
                if len(series) > 0:
                    type_consistency = len(set(type(val).__name__ for val in series.head(100))) == 1
                    if not type_consistency:
                        column_score -= 20
            
            # Check for format consistency in string columns
            if "pattern_analysis" in profile:
                patterns = profile["pattern_analysis"]
                total_categorized = sum(p["count"] for p in patterns.values())
                total_values = profile["non_null_count"]
                
                if total_values > 0:
                    categorization_rate = total_categorized / total_values
                    if categorization_rate < 0.8:  # Less than 80% follow patterns
                        column_score -= 15
            
            consistency_scores.append(max(0, column_score))
        
        return statistics.mean(consistency_scores) if consistency_scores else 0.0
    
    def _calculate_uniqueness_score(self, data: pd.DataFrame, column_profiles: Dict[str, Dict[str, Any]]) -> float:
        """Calculate uniqueness score"""
        if data.empty:
            return 0.0
        
        # Calculate based on expected uniqueness for different column types
        uniqueness_scores = []
        
        for column, profile in column_profiles.items():
            expected_uniqueness = self._determine_expected_uniqueness(column, profile)
            actual_uniqueness = profile["unique_percentage"]
            
            # Score based on how close actual is to expected
            if expected_uniqueness > 0:
                score = min(100, (actual_uniqueness / expected_uniqueness) * 100)
            else:
                score = 100  # If no expectation, assume perfect
            
            uniqueness_scores.append(score)
        
        return statistics.mean(uniqueness_scores) if uniqueness_scores else 0.0
    
    def _determine_expected_uniqueness(self, column: str, profile: Dict[str, Any]) -> float:
        """Determine expected uniqueness for column"""
        column_lower = column.lower()
        
        # ID columns should be 100% unique
        if any(keyword in column_lower for keyword in ["id", "uuid", "key"]):
            return 100.0
        
        # Email, phone should be highly unique
        if any(keyword in column_lower for keyword in ["email", "phone", "username"]):
            return 95.0
        
        # Names should be fairly unique
        if any(keyword in column_lower for keyword in ["name", "title"]):
            return 60.0
        
        # Status, category fields can have low uniqueness
        if any(keyword in column_lower for keyword in ["status", "category", "type", "state"]):
            return 10.0
        
        # Default expectation
        return 50.0
    
    def _calculate_timeliness_score(self, data: pd.DataFrame) -> float:
        """Calculate timeliness score based on timestamp columns"""
        datetime_columns = data.select_dtypes(include=['datetime64']).columns
        
        if len(datetime_columns) == 0:
            return 100.0  # No timestamps, assume timely
        
        timeliness_scores = []
        current_time = datetime.now()
        
        for column in datetime_columns:
            series = pd.to_datetime(data[column], errors='coerce').dropna()
            
            if len(series) == 0:
                continue
            
            # Calculate how recent the data is
            max_timestamp = series.max()
            age_days = (current_time - max_timestamp).days
            
            # Score based on recency (100 for today, decreasing)
            if age_days == 0:
                score = 100
            elif age_days <= 1:
                score = 95
            elif age_days <= 7:
                score = 85
            elif age_days <= 30:
                score = 70
            elif age_days <= 90:
                score = 50
            else:
                score = 25
            
            timeliness_scores.append(score)
        
        return statistics.mean(timeliness_scores) if timeliness_scores else 100.0
    
    async def _detect_anomalies(self, data: pd.DataFrame, column_profiles: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Detect data anomalies"""
        anomalies = []
        
        for column, profile in column_profiles.items():
            # Volume anomalies
            if profile["null_percentage"] > 50:
                anomalies.append({
                    "type": "high_null_rate",
                    "column": column,
                    "severity": "warning",
                    "description": f"Column {column} has {profile['null_percentage']:.1f}% null values",
                    "value": profile["null_percentage"]
                })
            
            # Uniqueness anomalies
            if "id" in column.lower() and profile["unique_percentage"] < 99:
                anomalies.append({
                    "type": "id_not_unique",
                    "column": column,
                    "severity": "error",
                    "description": f"ID column {column} has only {profile['unique_percentage']:.1f}% unique values",
                    "value": profile["unique_percentage"]
                })
            
            # Outlier anomalies
            if "outliers_iqr" in profile and profile["outliers_iqr"]["percentage"] > 10:
                anomalies.append({
                    "type": "high_outlier_rate",
                    "column": column,
                    "severity": "warning",
                    "description": f"Column {column} has {profile['outliers_iqr']['percentage']:.1f}% outliers",
                    "value": profile["outliers_iqr"]["percentage"]
                })
        
        return anomalies
    
    def _calculate_quality_trends(self, entity_name: str) -> List[Dict[str, Any]]:
        """Calculate quality trends from historical profiles"""
        historical_profiles = [
            profile for profile in self.profile_history 
            if profile.entity_name == entity_name
        ]
        
        if len(historical_profiles) < 2:
            return []
        
        # Sort by timestamp
        historical_profiles.sort(key=lambda x: x.profile_timestamp)
        
        trends = []
        metrics = ["data_quality_score", "completeness_score", "accuracy_score", "consistency_score"]
        
        for metric in metrics:
            values = [getattr(profile, metric) for profile in historical_profiles[-10:]]  # Last 10 profiles
            
            if len(values) >= 2:
                trend_direction = "stable"
                if values[-1] > values[0] + 5:
                    trend_direction = "improving"
                elif values[-1] < values[0] - 5:
                    trend_direction = "declining"
                
                trends.append({
                    "metric": metric,
                    "trend_direction": trend_direction,
                    "current_value": values[-1],
                    "previous_value": values[0],
                    "change": values[-1] - values[0],
                    "data_points": len(values)
                })
        
        return trends
    
    def _create_empty_profile(self, entity_name: str) -> DataProfile:
        """Create profile for empty dataset"""
        return DataProfile(
            entity_name=entity_name,
            entity_type="table",
            profile_timestamp=datetime.now(),
            record_count=0,
            column_count=0,
            data_quality_score=0.0,
            completeness_score=0.0,
            accuracy_score=0.0,
            consistency_score=0.0,
            uniqueness_score=0.0,
            timeliness_score=0.0,
            anomalies_detected=[{
                "type": "empty_dataset",
                "severity": "critical",
                "description": "Dataset is empty",
                "value": 0
            }]
        )
    
    def get_profile_history(self, entity_name: str = None, limit: int = 10) -> List[DataProfile]:
        """Get profile history"""
        profiles = self.profile_history
        
        if entity_name:
            profiles = [p for p in profiles if p.entity_name == entity_name]
        
        return sorted(profiles, key=lambda x: x.profile_timestamp, reverse=True)[:limit]


class DataQualityDashboard:
    """Main data quality monitoring dashboard"""
    
    def __init__(self):
        self.profiler = DataProfiler()
        self.metrics_history: deque = deque(maxlen=10000)
        self.alerts: List[DataQualityAlert] = []
        self.dashboard_config = self._load_default_config()
    
    def _load_default_config(self) -> Dict[str, Any]:
        """Load default dashboard configuration"""
        return {
            "refresh_interval_minutes": 15,
            "alert_retention_days": 30,
            "metric_retention_days": 90,
            "quality_thresholds": {
                "data_quality_score": {"warning": 70, "critical": 50},
                "completeness_score": {"warning": 80, "critical": 60},
                "accuracy_score": {"warning": 85, "critical": 70},
                "consistency_score": {"warning": 80, "critical": 65},
                "uniqueness_score": {"warning": 75, "critical": 50},
                "timeliness_score": {"warning": 70, "critical": 40}
            },
            "monitored_entities": [],
            "alert_channels": ["dashboard", "log"]
        }
    
    async def refresh_dashboard(self, data_context: Dict[str, Any]) -> Dict[str, Any]:
        """Refresh entire dashboard with latest data"""
        start_time = time.time()
        
        dashboard_data = {
            "refresh_timestamp": datetime.now().isoformat(),
            "overall_health": {},
            "entity_profiles": {},
            "quality_metrics": {},
            "alerts": [],
            "trends": {},
            "recommendations": []
        }
        
        # Profile all entities
        entity_profiles = {}
        for entity_name, data in data_context.items():
            if isinstance(data, list) and data:
                # Convert to DataFrame for profiling
                df = pd.DataFrame(data)
                profile = await self.profiler.profile_dataset(entity_name, df)
                entity_profiles[entity_name] = profile.to_dict()
                
                # Generate metrics
                await self._generate_metrics_from_profile(profile)
        
        dashboard_data["entity_profiles"] = entity_profiles
        
        # Run integrated quality checks
        quality_check_results = await self._run_integrated_quality_checks(data_context)
        dashboard_data["quality_metrics"] = quality_check_results
        
        # Calculate overall health
        dashboard_data["overall_health"] = self._calculate_overall_health(entity_profiles, quality_check_results)
        
        # Get recent alerts
        dashboard_data["alerts"] = [alert.to_dict() for alert in self.alerts[-50:]]
        
        # Calculate trends
        dashboard_data["trends"] = self._calculate_dashboard_trends()
        
        # Generate recommendations
        dashboard_data["recommendations"] = self._generate_recommendations(entity_profiles, quality_check_results)
        
        execution_time = (time.time() - start_time) * 1000
        dashboard_data["execution_time_ms"] = execution_time
        
        logger.info(f"Dashboard refreshed in {execution_time:.2f}ms")
        
        return dashboard_data
    
    async def _generate_metrics_from_profile(self, profile: DataProfile):
        """Generate metrics from data profile"""
        timestamp = datetime.now()
        
        # Core quality metrics
        metrics_to_generate = [
            ("data_quality_score", MetricType.VALIDATION_RATE, profile.data_quality_score),
            ("completeness_score", MetricType.COMPLETENESS_RATE, profile.completeness_score),
            ("accuracy_score", MetricType.ACCURACY_SCORE, profile.accuracy_score),
            ("consistency_score", MetricType.CONSISTENCY_SCORE, profile.consistency_score),
            ("uniqueness_score", MetricType.UNIQUENESS_RATE, profile.uniqueness_score),
            ("timeliness_score", MetricType.TIMELINESS_SCORE, profile.timeliness_score)
        ]
        
        for metric_name, metric_type, value in metrics_to_generate:
            thresholds = self.dashboard_config["quality_thresholds"].get(metric_name, {"warning": 70, "critical": 50})
            
            metric = DataQualityMetric(
                metric_id=f"{profile.entity_name}_{metric_name}",
                metric_name=metric_name,
                metric_type=metric_type,
                value=value,
                target_value=90.0,  # Default target
                threshold_warning=thresholds["warning"],
                threshold_critical=thresholds["critical"],
                timestamp=timestamp,
                entity_type=profile.entity_type,
                entity_id=profile.entity_name,
                metadata={"record_count": profile.record_count, "column_count": profile.column_count}
            )
            
            self.metrics_history.append(metric)
            
            # Generate alerts if thresholds breached
            if metric.status in [AlertLevel.WARNING, AlertLevel.CRITICAL]:
                await self._generate_alert(metric)
    
    async def _run_integrated_quality_checks(self, data_context: Dict[str, Any]) -> Dict[str, Any]:
        """Run integrated validation, consistency, and integrity checks"""
        results = {
            "validation_results": {},
            "consistency_results": {},
            "integrity_results": {},
            "summary": {}
        }
        
        try:
            # Run consistency checks
            consistency_orchestrator = get_consistency_orchestrator()
            consistency_results = await consistency_orchestrator.run_all_checks(data_context)
            results["consistency_results"] = consistency_results
            
            # Run integrity checks
            integrity_orchestrator = get_integrity_orchestrator()
            integrity_results = await integrity_orchestrator.perform_full_integrity_check(data_context)
            results["integrity_results"] = integrity_results
            
            # Calculate summary scores
            consistency_score = max(0, 100 - (consistency_results["total_violations"] * 5))  # Penalize 5 points per violation
            integrity_score = max(0, 100 - (integrity_results["total_violations"] * 5))
            
            results["summary"] = {
                "consistency_score": consistency_score,
                "integrity_score": integrity_score,
                "total_violations": consistency_results["total_violations"] + integrity_results["total_violations"],
                "critical_violations": len([
                    v for v in consistency_results.get("violations", [])
                    if v.get("severity") == "critical"
                ]) + len([
                    v for v in integrity_results.get("violations", [])
                    if v.get("severity") == "critical"
                ])
            }
            
        except Exception as e:
            logger.error(f"Error running integrated quality checks: {e}")
            results["error"] = str(e)
        
        return results
    
    def _calculate_overall_health(self, entity_profiles: Dict[str, Any], quality_results: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate overall system health score"""
        if not entity_profiles:
            return {"score": 0, "status": "critical", "message": "No data to analyze"}
        
        # Collect all quality scores
        quality_scores = []
        
        for profile in entity_profiles.values():
            quality_scores.extend([
                profile["data_quality_score"],
                profile["completeness_score"],
                profile["accuracy_score"],
                profile["consistency_score"],
                profile["uniqueness_score"],
                profile["timeliness_score"]
            ])
        
        # Add integrated check scores
        if "summary" in quality_results:
            quality_scores.extend([
                quality_results["summary"].get("consistency_score", 0),
                quality_results["summary"].get("integrity_score", 0)
            ])
        
        # Calculate overall score
        overall_score = statistics.mean(quality_scores) if quality_scores else 0
        
        # Determine status
        if overall_score >= 85:
            status = "excellent"
        elif overall_score >= 75:
            status = "good"
        elif overall_score >= 60:
            status = "fair"
        elif overall_score >= 40:
            status = "poor"
        else:
            status = "critical"
        
        # Count issues
        total_violations = quality_results.get("summary", {}).get("total_violations", 0)
        critical_violations = quality_results.get("summary", {}).get("critical_violations", 0)
        
        return {
            "score": round(overall_score, 2),
            "status": status,
            "total_entities": len(entity_profiles),
            "total_violations": total_violations,
            "critical_violations": critical_violations,
            "health_indicators": self._get_health_indicators(entity_profiles, quality_results)
        }
    
    def _get_health_indicators(self, entity_profiles: Dict[str, Any], quality_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get key health indicators"""
        indicators = []
        
        # Data volume indicator
        total_records = sum(profile["record_count"] for profile in entity_profiles.values())
        indicators.append({
            "name": "Total Records",
            "value": total_records,
            "type": "volume",
            "status": "good" if total_records > 1000 else "warning"
        })
        
        # Quality score distribution
        quality_scores = [profile["data_quality_score"] for profile in entity_profiles.values()]
        avg_quality = statistics.mean(quality_scores) if quality_scores else 0
        indicators.append({
            "name": "Average Quality Score",
            "value": round(avg_quality, 1),
            "type": "quality",
            "status": "good" if avg_quality >= 75 else "warning" if avg_quality >= 60 else "critical"
        })
        
        # Violation indicator
        total_violations = quality_results.get("summary", {}).get("total_violations", 0)
        indicators.append({
            "name": "Data Quality Violations",
            "value": total_violations,
            "type": "violations",
            "status": "good" if total_violations == 0 else "warning" if total_violations < 10 else "critical"
        })
        
        # Freshness indicator
        timeliness_scores = [profile["timeliness_score"] for profile in entity_profiles.values()]
        avg_timeliness = statistics.mean(timeliness_scores) if timeliness_scores else 0
        indicators.append({
            "name": "Data Freshness",
            "value": round(avg_timeliness, 1),
            "type": "freshness",
            "status": "good" if avg_timeliness >= 80 else "warning" if avg_timeliness >= 60 else "critical"
        })
        
        return indicators
    
    def _calculate_dashboard_trends(self) -> Dict[str, Any]:
        """Calculate quality trends over time"""
        if len(self.metrics_history) < 10:
            return {"message": "Insufficient data for trend analysis"}
        
        # Group metrics by type
        trends = {}
        recent_metrics = list(self.metrics_history)[-1000:]  # Last 1000 metrics
        
        for metric_type in MetricType:
            type_metrics = [m for m in recent_metrics if m.metric_type == metric_type]
            
            if len(type_metrics) >= 5:
                values = [m.value for m in type_metrics[-20:]]  # Last 20 values
                
                trend_direction = "stable"
                if len(values) >= 2:
                    if values[-1] > values[0] + 5:
                        trend_direction = "improving"
                    elif values[-1] < values[0] - 5:
                        trend_direction = "declining"
                
                trends[metric_type.value] = {
                    "direction": trend_direction,
                    "current_avg": statistics.mean(values[-5:]) if len(values) >= 5 else values[-1],
                    "previous_avg": statistics.mean(values[:5]) if len(values) >= 10 else values[0],
                    "data_points": len(values)
                }
        
        return trends
    
    def _generate_recommendations(self, entity_profiles: Dict[str, Any], quality_results: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # Analyze profiles for common issues
        for entity_name, profile in entity_profiles.items():
            if profile["completeness_score"] < 80:
                recommendations.append(
                    f"Improve data completeness for {entity_name} - currently {profile['completeness_score']:.1f}%"
                )
            
            if profile["consistency_score"] < 75:
                recommendations.append(
                    f"Address data consistency issues in {entity_name}"
                )
            
            if len(profile["anomalies_detected"]) > 0:
                critical_anomalies = [a for a in profile["anomalies_detected"] if a["severity"] == "critical"]
                if critical_anomalies:
                    recommendations.append(
                        f"Resolve {len(critical_anomalies)} critical anomalies in {entity_name}"
                    )
        
        # Analyze integrated check results
        if "summary" in quality_results:
            summary = quality_results["summary"]
            
            if summary.get("critical_violations", 0) > 0:
                recommendations.append(
                    f"Address {summary['critical_violations']} critical data integrity violations"
                )
            
            if summary.get("consistency_score", 100) < 70:
                recommendations.append("Review data consistency checks and resolve failing validations")
            
            if summary.get("integrity_score", 100) < 70:
                recommendations.append("Fix referential integrity violations to prevent data corruption")
        
        # General recommendations based on trends
        trends = self._calculate_dashboard_trends()
        for metric_type, trend_data in trends.items():
            if isinstance(trend_data, dict) and trend_data.get("direction") == "declining":
                recommendations.append(f"Address declining trend in {metric_type.replace('_', ' ')}")
        
        return recommendations[:10]  # Limit to top 10 recommendations
    
    async def _generate_alert(self, metric: DataQualityMetric):
        """Generate alert for metric threshold breach"""
        alert = DataQualityAlert(
            alert_id=f"alert_{metric.metric_id}_{int(time.time())}",
            alert_level=metric.status,
            metric_id=metric.metric_id,
            metric_name=metric.metric_name,
            entity_type=metric.entity_type,
            entity_id=metric.entity_id,
            message=f"{metric.metric_name} for {metric.entity_id} is {metric.value:.1f} (threshold: {metric.threshold_warning if metric.status == AlertLevel.WARNING else metric.threshold_critical})",
            current_value=metric.value,
            threshold_value=metric.threshold_warning if metric.status == AlertLevel.WARNING else metric.threshold_critical
        )
        
        self.alerts.append(alert)
        
        # Keep only recent alerts
        cutoff_time = datetime.now() - timedelta(days=self.dashboard_config["alert_retention_days"])
        self.alerts = [alert for alert in self.alerts if alert.timestamp >= cutoff_time]
        
        logger.warning(f"Data Quality Alert: {alert.message}")
    
    def get_dashboard_summary(self) -> Dict[str, Any]:
        """Get high-level dashboard summary"""
        recent_metrics = list(self.metrics_history)[-100:]  # Last 100 metrics
        recent_alerts = [alert for alert in self.alerts if not alert.resolved]
        
        return {
            "last_updated": datetime.now().isoformat(),
            "total_metrics": len(self.metrics_history),
            "recent_metrics": len(recent_metrics),
            "active_alerts": len(recent_alerts),
            "critical_alerts": len([a for a in recent_alerts if a.alert_level == AlertLevel.CRITICAL]),
            "monitored_entities": len(set(m.entity_id for m in recent_metrics)),
            "average_quality_score": statistics.mean([m.value for m in recent_metrics if m.metric_type == MetricType.VALIDATION_RATE]) if recent_metrics else 0,
            "config": self.dashboard_config
        }


# Global dashboard instance
_data_quality_dashboard = None

def get_data_quality_dashboard() -> DataQualityDashboard:
    """Get global data quality dashboard instance"""
    global _data_quality_dashboard
    if _data_quality_dashboard is None:
        _data_quality_dashboard = DataQualityDashboard()
    return _data_quality_dashboard

# Convenience functions
async def refresh_quality_dashboard(data_context: Dict[str, Any]) -> Dict[str, Any]:
    """Refresh data quality dashboard"""
    dashboard = get_data_quality_dashboard()
    return await dashboard.refresh_dashboard(data_context)

async def profile_dataset(entity_name: str, data: pd.DataFrame) -> Dict[str, Any]:
    """Profile a specific dataset"""
    dashboard = get_data_quality_dashboard()
    profile = await dashboard.profiler.profile_dataset(entity_name, data)
    return profile.to_dict()

def get_quality_dashboard_summary() -> Dict[str, Any]:
    """Get dashboard summary"""
    dashboard = get_data_quality_dashboard()
    return dashboard.get_dashboard_summary()