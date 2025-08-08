"""
Great Expectations Data Quality Monitoring (Checkpoint 6.3)
Phase 6 Infrastructure - Claude #4

Comprehensive data quality monitoring and validation system using Great Expectations
methodology for ensuring data integrity across all Auriel AI systems.
"""

import asyncio
import json
import logging
import time
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import uuid
import sqlite3
from collections import defaultdict, deque
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class ExpectationResult(Enum):
    """Data quality expectation results"""
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"
    ERROR = "error"


class DataQualitySeverity(Enum):
    """Data quality issue severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error" 
    CRITICAL = "critical"


@dataclass
class ExpectationConfig:
    """Configuration for data quality expectation"""
    expectation_type: str
    column: Optional[str]
    parameters: Dict[str, Any]
    severity: DataQualitySeverity
    enabled: bool = True
    description: str = ""
    
    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class ValidationResult:
    """Result of data quality validation"""
    expectation_id: str
    expectation_type: str
    column: Optional[str]
    result: ExpectationResult
    observed_value: Any
    expected_value: Any
    details: Dict[str, Any]
    timestamp: float
    severity: DataQualitySeverity
    success_percentage: float = 100.0
    
    def to_dict(self) -> Dict:
        result_dict = asdict(self)
        result_dict['result'] = self.result.value
        result_dict['severity'] = self.severity.value
        return result_dict


@dataclass
class DataQualityReport:
    """Comprehensive data quality report"""
    dataset_name: str
    validation_timestamp: float
    total_expectations: int
    successful_expectations: int
    failed_expectations: int
    partial_expectations: int
    error_expectations: int
    overall_success_rate: float
    validation_results: List[ValidationResult]
    metadata: Dict[str, Any]
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics"""
        severity_counts = defaultdict(int)
        for result in self.validation_results:
            severity_counts[result.severity.value] += 1
            
        return {
            "dataset": self.dataset_name,
            "timestamp": self.validation_timestamp,
            "success_rate": self.overall_success_rate,
            "total_checks": self.total_expectations,
            "passed": self.successful_expectations,
            "failed": self.failed_expectations,
            "severity_breakdown": dict(severity_counts),
            "issues_by_type": self._get_issues_by_type()
        }
        
    def _get_issues_by_type(self) -> Dict[str, int]:
        """Get issues grouped by expectation type"""
        issues = defaultdict(int)
        for result in self.validation_results:
            if result.result != ExpectationResult.SUCCESS:
                issues[result.expectation_type] += 1
        return dict(issues)


class DataQualityExpectation:
    """Base class for data quality expectations"""
    
    def __init__(self, expectation_id: str, config: ExpectationConfig):
        self.expectation_id = expectation_id
        self.config = config
        
    async def validate(self, data: Union[pd.DataFrame, Dict, List]) -> ValidationResult:
        """Validate data against expectation"""
        raise NotImplementedError("Subclasses must implement validate method")
        
    def _create_result(self, result: ExpectationResult, observed_value: Any,
                      expected_value: Any, details: Dict = None, 
                      success_percentage: float = None) -> ValidationResult:
        """Create validation result"""
        return ValidationResult(
            expectation_id=self.expectation_id,
            expectation_type=self.config.expectation_type,
            column=self.config.column,
            result=result,
            observed_value=observed_value,
            expected_value=expected_value,
            details=details or {},
            timestamp=time.time(),
            severity=self.config.severity,
            success_percentage=success_percentage or (100.0 if result == ExpectationResult.SUCCESS else 0.0)
        )


class ExpectNotNull(DataQualityExpectation):
    """Expect column values to not be null"""
    
    async def validate(self, data: pd.DataFrame) -> ValidationResult:
        """Validate not null expectation"""
        try:
            if self.config.column not in data.columns:
                return self._create_result(
                    ExpectationResult.ERROR,
                    "column_not_found", 
                    "column_exists",
                    {"error": f"Column {self.config.column} not found"}
                )
                
            null_count = data[self.config.column].isnull().sum()
            total_count = len(data)
            success_rate = ((total_count - null_count) / total_count * 100) if total_count > 0 else 100
            
            result = ExpectationResult.SUCCESS if null_count == 0 else ExpectationResult.FAILED
            
            return self._create_result(
                result,
                null_count,
                0,
                {
                    "total_count": total_count,
                    "null_count": null_count,
                    "success_rate": success_rate
                },
                success_rate
            )
            
        except Exception as e:
            return self._create_result(
                ExpectationResult.ERROR,
                "error",
                "success", 
                {"error": str(e)}
            )


class ExpectColumnValuesToBeBetween(DataQualityExpectation):
    """Expect column values to be between min and max"""
    
    async def validate(self, data: pd.DataFrame) -> ValidationResult:
        """Validate range expectation"""
        try:
            if self.config.column not in data.columns:
                return self._create_result(
                    ExpectationResult.ERROR,
                    "column_not_found",
                    "column_exists",
                    {"error": f"Column {self.config.column} not found"}
                )
                
            min_val = self.config.parameters.get("min_value")
            max_val = self.config.parameters.get("max_value")
            
            column_data = data[self.config.column].dropna()
            if len(column_data) == 0:
                return self._create_result(ExpectationResult.ERROR, "no_data", "data_exists")
                
            in_range_count = ((column_data >= min_val) & (column_data <= max_val)).sum()
            total_count = len(column_data)
            success_rate = (in_range_count / total_count * 100) if total_count > 0 else 100
            
            result = ExpectationResult.SUCCESS if in_range_count == total_count else ExpectationResult.FAILED
            
            return self._create_result(
                result,
                {"in_range": in_range_count, "out_of_range": total_count - in_range_count},
                {"min": min_val, "max": max_val},
                {
                    "total_count": total_count,
                    "in_range_count": in_range_count,
                    "success_rate": success_rate,
                    "actual_min": float(column_data.min()),
                    "actual_max": float(column_data.max())
                },
                success_rate
            )
            
        except Exception as e:
            return self._create_result(
                ExpectationResult.ERROR,
                "error",
                "success",
                {"error": str(e)}
            )


class ExpectColumnValuesToBeUnique(DataQualityExpectation):
    """Expect column values to be unique"""
    
    async def validate(self, data: pd.DataFrame) -> ValidationResult:
        """Validate uniqueness expectation"""
        try:
            if self.config.column not in data.columns:
                return self._create_result(
                    ExpectationResult.ERROR,
                    "column_not_found", 
                    "column_exists",
                    {"error": f"Column {self.config.column} not found"}
                )
                
            column_data = data[self.config.column].dropna()
            total_count = len(column_data)
            unique_count = len(column_data.unique())
            duplicate_count = total_count - unique_count
            
            success_rate = (unique_count / total_count * 100) if total_count > 0 else 100
            result = ExpectationResult.SUCCESS if duplicate_count == 0 else ExpectationResult.FAILED
            
            return self._create_result(
                result,
                unique_count,
                total_count,
                {
                    "total_count": total_count,
                    "unique_count": unique_count,
                    "duplicate_count": duplicate_count,
                    "success_rate": success_rate
                },
                success_rate
            )
            
        except Exception as e:
            return self._create_result(
                ExpectationResult.ERROR,
                "error",
                "success",
                {"error": str(e)}
            )


class ExpectColumnMeanToBeBetween(DataQualityExpectation):
    """Expect column mean to be between min and max"""
    
    async def validate(self, data: pd.DataFrame) -> ValidationResult:
        """Validate mean range expectation"""
        try:
            if self.config.column not in data.columns:
                return self._create_result(
                    ExpectationResult.ERROR,
                    "column_not_found",
                    "column_exists",
                    {"error": f"Column {self.config.column} not found"}
                )
                
            min_val = self.config.parameters.get("min_value")
            max_val = self.config.parameters.get("max_value")
            
            column_data = pd.to_numeric(data[self.config.column], errors='coerce').dropna()
            if len(column_data) == 0:
                return self._create_result(ExpectationResult.ERROR, "no_numeric_data", "numeric_data_exists")
                
            actual_mean = float(column_data.mean())
            in_range = min_val <= actual_mean <= max_val
            
            result = ExpectationResult.SUCCESS if in_range else ExpectationResult.FAILED
            
            return self._create_result(
                result,
                actual_mean,
                {"min": min_val, "max": max_val},
                {
                    "actual_mean": actual_mean,
                    "expected_min": min_val,
                    "expected_max": max_val,
                    "sample_size": len(column_data),
                    "std_dev": float(column_data.std())
                }
            )
            
        except Exception as e:
            return self._create_result(
                ExpectationResult.ERROR,
                "error",
                "success",
                {"error": str(e)}
            )


class ExpectTableRowCountToBeBetween(DataQualityExpectation):
    """Expect table row count to be between min and max"""
    
    async def validate(self, data: pd.DataFrame) -> ValidationResult:
        """Validate row count expectation"""
        try:
            min_rows = self.config.parameters.get("min_value", 0)
            max_rows = self.config.parameters.get("max_value", float('inf'))
            
            actual_count = len(data)
            in_range = min_rows <= actual_count <= max_rows
            
            result = ExpectationResult.SUCCESS if in_range else ExpectationResult.FAILED
            
            return self._create_result(
                result,
                actual_count,
                {"min": min_rows, "max": max_rows},
                {
                    "actual_count": actual_count,
                    "expected_min": min_rows,
                    "expected_max": max_rows
                }
            )
            
        except Exception as e:
            return self._create_result(
                ExpectationResult.ERROR,
                "error",
                "success",
                {"error": str(e)}
            )


class ExpectCustomValidation(DataQualityExpectation):
    """Custom validation expectation"""
    
    def __init__(self, expectation_id: str, config: ExpectationConfig, 
                 validation_func: Callable[[pd.DataFrame], Dict]):
        super().__init__(expectation_id, config)
        self.validation_func = validation_func
        
    async def validate(self, data: pd.DataFrame) -> ValidationResult:
        """Validate using custom function"""
        try:
            result_data = self.validation_func(data)
            
            success = result_data.get("success", False)
            result = ExpectationResult.SUCCESS if success else ExpectationResult.FAILED
            
            return self._create_result(
                result,
                result_data.get("observed_value", "unknown"),
                result_data.get("expected_value", "custom_criteria"),
                result_data.get("details", {}),
                result_data.get("success_percentage", 100.0 if success else 0.0)
            )
            
        except Exception as e:
            return self._create_result(
                ExpectationResult.ERROR,
                "error",
                "success",
                {"error": str(e)}
            )


class ExpectationSuite:
    """Collection of data quality expectations"""
    
    def __init__(self, suite_name: str, description: str = ""):
        self.suite_name = suite_name
        self.description = description
        self.expectations = {}
        
    def add_expectation(self, expectation: DataQualityExpectation):
        """Add expectation to suite"""
        self.expectations[expectation.expectation_id] = expectation
        
    def remove_expectation(self, expectation_id: str):
        """Remove expectation from suite"""
        if expectation_id in self.expectations:
            del self.expectations[expectation_id]
            
    async def validate_data(self, data: pd.DataFrame) -> DataQualityReport:
        """Validate data against all expectations"""
        validation_results = []
        
        for expectation in self.expectations.values():
            if expectation.config.enabled:
                result = await expectation.validate(data)
                validation_results.append(result)
                
        # Calculate summary statistics
        total = len(validation_results)
        successful = sum(1 for r in validation_results if r.result == ExpectationResult.SUCCESS)
        failed = sum(1 for r in validation_results if r.result == ExpectationResult.FAILED)
        partial = sum(1 for r in validation_results if r.result == ExpectationResult.PARTIAL)
        error = sum(1 for r in validation_results if r.result == ExpectationResult.ERROR)
        
        success_rate = (successful / total * 100) if total > 0 else 100.0
        
        return DataQualityReport(
            dataset_name=self.suite_name,
            validation_timestamp=time.time(),
            total_expectations=total,
            successful_expectations=successful,
            failed_expectations=failed,
            partial_expectations=partial,
            error_expectations=error,
            overall_success_rate=success_rate,
            validation_results=validation_results,
            metadata={
                "suite_description": self.description,
                "data_shape": data.shape if hasattr(data, 'shape') else None,
                "validation_duration": time.time()  # Would calculate actual duration
            }
        )
        
    def get_expectations_config(self) -> List[Dict]:
        """Get all expectation configurations"""
        return [exp.config.to_dict() for exp in self.expectations.values()]


class DataQualityProfiler:
    """Automatic data profiling and expectation generation"""
    
    @staticmethod
    def profile_dataframe(data: pd.DataFrame) -> Dict[str, Any]:
        """Profile DataFrame and return statistics"""
        profile = {
            "shape": data.shape,
            "columns": list(data.columns),
            "dtypes": data.dtypes.to_dict(),
            "memory_usage": data.memory_usage(deep=True).sum(),
            "column_profiles": {}
        }
        
        for column in data.columns:
            col_profile = DataQualityProfiler._profile_column(data[column])
            profile["column_profiles"][column] = col_profile
            
        return profile
        
    @staticmethod
    def _profile_column(series: pd.Series) -> Dict[str, Any]:
        """Profile individual column"""
        profile = {
            "dtype": str(series.dtype),
            "count": len(series),
            "null_count": series.isnull().sum(),
            "null_percentage": (series.isnull().sum() / len(series) * 100) if len(series) > 0 else 0,
            "unique_count": series.nunique(),
            "unique_percentage": (series.nunique() / len(series) * 100) if len(series) > 0 else 0
        }
        
        # Numeric column statistics
        if pd.api.types.is_numeric_dtype(series):
            numeric_series = pd.to_numeric(series, errors='coerce').dropna()
            if len(numeric_series) > 0:
                profile.update({
                    "min": float(numeric_series.min()),
                    "max": float(numeric_series.max()),
                    "mean": float(numeric_series.mean()),
                    "std": float(numeric_series.std()),
                    "median": float(numeric_series.median()),
                    "q1": float(numeric_series.quantile(0.25)),
                    "q3": float(numeric_series.quantile(0.75))
                })
                
        # String column statistics
        elif pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series):
            string_series = series.dropna().astype(str)
            if len(string_series) > 0:
                profile.update({
                    "avg_length": string_series.str.len().mean(),
                    "min_length": string_series.str.len().min(),
                    "max_length": string_series.str.len().max(),
                    "most_common": string_series.value_counts().head(5).to_dict()
                })
                
        return profile
        
    @staticmethod
    def generate_basic_expectations(data: pd.DataFrame) -> ExpectationSuite:
        """Generate basic expectations from data profiling"""
        suite = ExpectationSuite(
            suite_name="auto_generated_basic",
            description="Automatically generated basic expectations"
        )
        
        profile = DataQualityProfiler.profile_dataframe(data)
        
        # Table-level expectations
        row_count = profile["shape"][0]
        suite.add_expectation(
            ExpectTableRowCountToBeBetween(
                f"table_row_count_{uuid.uuid4().hex[:8]}",
                ExpectationConfig(
                    expectation_type="expect_table_row_count_to_be_between",
                    column=None,
                    parameters={"min_value": max(1, int(row_count * 0.8)), "max_value": int(row_count * 1.2)},
                    severity=DataQualitySeverity.WARNING
                )
            )
        )
        
        # Column-level expectations
        for column, col_profile in profile["column_profiles"].items():
            # Not null expectation for columns with low null percentage
            if col_profile["null_percentage"] < 10:
                suite.add_expectation(
                    ExpectNotNull(
                        f"not_null_{column}_{uuid.uuid4().hex[:8]}",
                        ExpectationConfig(
                            expectation_type="expect_column_values_to_not_be_null",
                            column=column,
                            parameters={},
                            severity=DataQualitySeverity.WARNING
                        )
                    )
                )
                
            # Uniqueness expectation for highly unique columns
            if col_profile["unique_percentage"] > 95:
                suite.add_expectation(
                    ExpectColumnValuesToBeUnique(
                        f"unique_{column}_{uuid.uuid4().hex[:8]}",
                        ExpectationConfig(
                            expectation_type="expect_column_values_to_be_unique",
                            column=column,
                            parameters={},
                            severity=DataQualitySeverity.ERROR
                        )
                    )
                )
                
            # Range expectations for numeric columns
            if "min" in col_profile and "max" in col_profile:
                range_buffer = (col_profile["max"] - col_profile["min"]) * 0.1
                suite.add_expectation(
                    ExpectColumnValuesToBeBetween(
                        f"range_{column}_{uuid.uuid4().hex[:8]}",
                        ExpectationConfig(
                            expectation_type="expect_column_values_to_be_between",
                            column=column,
                            parameters={
                                "min_value": col_profile["min"] - range_buffer,
                                "max_value": col_profile["max"] + range_buffer
                            },
                            severity=DataQualitySeverity.WARNING
                        )
                    )
                )
                
        return suite


class DataQualityAlerting:
    """Data quality alerting system"""
    
    def __init__(self):
        self.alert_rules = []
        self.alert_history = deque(maxlen=1000)
        
    def add_alert_rule(self, rule_name: str, condition_func: Callable[[DataQualityReport], bool],
                      severity: DataQualitySeverity = DataQualitySeverity.WARNING,
                      cooldown_minutes: int = 30):
        """Add alert rule"""
        self.alert_rules.append({
            "name": rule_name,
            "condition": condition_func,
            "severity": severity,
            "cooldown": cooldown_minutes,
            "last_fired": 0
        })
        
    def check_alerts(self, report: DataQualityReport):
        """Check alert rules against report"""
        current_time = time.time()
        
        for rule in self.alert_rules:
            # Check cooldown
            if current_time - rule["last_fired"] < rule["cooldown"] * 60:
                continue
                
            try:
                if rule["condition"](report):
                    self._fire_alert(rule, report)
                    rule["last_fired"] = current_time
            except Exception as e:
                logger.error(f"Error checking alert rule {rule['name']}: {e}")
                
    def _fire_alert(self, rule: Dict, report: DataQualityReport):
        """Fire data quality alert"""
        alert = {
            "rule_name": rule["name"],
            "severity": rule["severity"].value,
            "timestamp": time.time(),
            "dataset": report.dataset_name,
            "success_rate": report.overall_success_rate,
            "failed_expectations": report.failed_expectations,
            "report_summary": report.get_summary()
        }
        
        self.alert_history.append(alert)
        logger.warning(f"DATA QUALITY ALERT: {rule['name']} - {alert['dataset']} success rate: {alert['success_rate']:.1f}%")


class DataQualityMonitoringStack:
    """
    Complete data quality monitoring system using Great Expectations methodology.
    Ensures data integrity and quality across all Auriel AI systems.
    """
    
    def __init__(self):
        self.expectation_suites = {}
        self.validation_history = deque(maxlen=10000)
        self.profiler = DataQualityProfiler()
        self.alerting = DataQualityAlerting()
        self.running = False
        
        # Setup default alert rules
        self._setup_default_alerts()
        
    def _setup_default_alerts(self):
        """Setup default alert rules"""
        # Low success rate alert
        self.alerting.add_alert_rule(
            "low_success_rate",
            lambda report: report.overall_success_rate < 80,
            DataQualitySeverity.ERROR
        )
        
        # High failure count alert
        self.alerting.add_alert_rule(
            "high_failure_count", 
            lambda report: report.failed_expectations > 5,
            DataQualitySeverity.WARNING
        )
        
        # Critical expectation failures
        self.alerting.add_alert_rule(
            "critical_failures",
            lambda report: any(r.severity == DataQualitySeverity.CRITICAL and r.result == ExpectationResult.FAILED 
                              for r in report.validation_results),
            DataQualitySeverity.CRITICAL
        )
        
    async def initialize(self):
        """Initialize data quality monitoring"""
        try:
            self.running = True
            logger.info("Data Quality Monitoring Stack initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize data quality monitoring: {e}")
            raise
            
    def create_expectation_suite(self, suite_name: str, description: str = "") -> ExpectationSuite:
        """Create new expectation suite"""
        suite = ExpectationSuite(suite_name, description)
        self.expectation_suites[suite_name] = suite
        return suite
        
    def get_expectation_suite(self, suite_name: str) -> Optional[ExpectationSuite]:
        """Get expectation suite by name"""
        return self.expectation_suites.get(suite_name)
        
    async def validate_data(self, data: pd.DataFrame, suite_name: str) -> DataQualityReport:
        """Validate data using specified expectation suite"""
        if suite_name not in self.expectation_suites:
            raise ValueError(f"Expectation suite {suite_name} not found")
            
        suite = self.expectation_suites[suite_name]
        report = await suite.validate_data(data)
        
        # Store validation history
        self.validation_history.append(report)
        
        # Check alerts
        self.alerting.check_alerts(report)
        
        return report
        
    def profile_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Profile data and return statistics"""
        return self.profiler.profile_dataframe(data)
        
    def auto_generate_expectations(self, data: pd.DataFrame, suite_name: str = None) -> ExpectationSuite:
        """Auto-generate expectations from data"""
        suite = self.profiler.generate_basic_expectations(data)
        
        if suite_name:
            suite.suite_name = suite_name
            self.expectation_suites[suite_name] = suite
            
        return suite
        
    def get_validation_history(self, dataset_name: str = None, limit: int = 100) -> List[DataQualityReport]:
        """Get validation history"""
        history = list(self.validation_history)
        
        if dataset_name:
            history = [report for report in history if report.dataset_name == dataset_name]
            
        # Sort by timestamp (most recent first)
        history.sort(key=lambda x: x.validation_timestamp, reverse=True)
        
        return history[:limit]
        
    def get_data_quality_summary(self, time_window_hours: int = 24) -> Dict[str, Any]:
        """Get data quality summary for time window"""
        cutoff_time = time.time() - (time_window_hours * 3600)
        recent_reports = [report for report in self.validation_history 
                         if report.validation_timestamp >= cutoff_time]
        
        if not recent_reports:
            return {"message": "No recent validation reports"}
            
        total_reports = len(recent_reports)
        avg_success_rate = sum(report.overall_success_rate for report in recent_reports) / total_reports
        
        datasets = set(report.dataset_name for report in recent_reports)
        
        return {
            "time_window_hours": time_window_hours,
            "total_validations": total_reports,
            "datasets_validated": len(datasets),
            "average_success_rate": avg_success_rate,
            "datasets": list(datasets),
            "recent_alerts": list(self.alerting.alert_history)[-10:],
            "summary_by_dataset": {
                dataset: {
                    "validations": len([r for r in recent_reports if r.dataset_name == dataset]),
                    "avg_success_rate": statistics.mean([r.overall_success_rate 
                                                       for r in recent_reports if r.dataset_name == dataset])
                }
                for dataset in datasets
            }
        }
        
    async def cleanup(self):
        """Cleanup data quality monitoring"""
        self.running = False
        logger.info("Data Quality Monitoring cleaned up")


# Integration APIs for other Claude instances
class DataQualityAPI:
    """Simplified data quality API for other Claude instances"""
    
    def __init__(self, monitoring_stack: DataQualityMonitoringStack):
        self.monitoring_stack = monitoring_stack
        
    async def validate_data_for_claude(self, claude_instance: str, data: pd.DataFrame,
                                     expectations: List[Dict] = None) -> Dict[str, Any]:
        """Validate data for Claude instance"""
        suite_name = f"{claude_instance}_validation"
        
        # Create or get suite
        if suite_name not in self.monitoring_stack.expectation_suites:
            suite = self.monitoring_stack.create_expectation_suite(
                suite_name, f"Data validation for {claude_instance}"
            )
            
            # Add custom expectations if provided
            if expectations:
                for exp_config in expectations:
                    await self._add_expectation_from_config(suite, exp_config)
            else:
                # Auto-generate basic expectations
                auto_suite = self.monitoring_stack.auto_generate_expectations(data)
                for expectation in auto_suite.expectations.values():
                    suite.add_expectation(expectation)
                    
        # Validate data
        report = await self.monitoring_stack.validate_data(data, suite_name)
        
        return {
            "success": report.overall_success_rate >= 80,  # 80% threshold
            "success_rate": report.overall_success_rate,
            "total_checks": report.total_expectations,
            "passed": report.successful_expectations,
            "failed": report.failed_expectations,
            "summary": report.get_summary(),
            "issues": [
                {
                    "expectation": result.expectation_type,
                    "column": result.column,
                    "severity": result.severity.value,
                    "details": result.details
                }
                for result in report.validation_results 
                if result.result != ExpectationResult.SUCCESS
            ]
        }
        
    async def _add_expectation_from_config(self, suite: ExpectationSuite, config: Dict):
        """Add expectation from configuration"""
        expectation_type = config.get("type")
        expectation_id = f"{expectation_type}_{uuid.uuid4().hex[:8]}"
        
        exp_config = ExpectationConfig(
            expectation_type=expectation_type,
            column=config.get("column"),
            parameters=config.get("parameters", {}),
            severity=DataQualitySeverity(config.get("severity", "warning")),
            description=config.get("description", "")
        )
        
        # Create appropriate expectation class
        if expectation_type == "expect_column_values_to_not_be_null":
            expectation = ExpectNotNull(expectation_id, exp_config)
        elif expectation_type == "expect_column_values_to_be_between":
            expectation = ExpectColumnValuesToBeBetween(expectation_id, exp_config)
        elif expectation_type == "expect_column_values_to_be_unique":
            expectation = ExpectColumnValuesToBeUnique(expectation_id, exp_config)
        elif expectation_type == "expect_column_mean_to_be_between":
            expectation = ExpectColumnMeanToBeBetween(expectation_id, exp_config)
        elif expectation_type == "expect_table_row_count_to_be_between":
            expectation = ExpectTableRowCountToBeBetween(expectation_id, exp_config)
        else:
            logger.warning(f"Unknown expectation type: {expectation_type}")
            return
            
        suite.add_expectation(expectation)
        
    def profile_data_for_claude(self, claude_instance: str, data: pd.DataFrame) -> Dict[str, Any]:
        """Profile data for Claude instance"""
        profile = self.monitoring_stack.profile_data(data)
        
        return {
            "claude_instance": claude_instance,
            "profile": profile,
            "recommendations": self._generate_recommendations(profile)
        }
        
    def _generate_recommendations(self, profile: Dict[str, Any]) -> List[str]:
        """Generate data quality recommendations"""
        recommendations = []
        
        # Check for high null percentages
        for column, col_profile in profile["column_profiles"].items():
            if col_profile["null_percentage"] > 20:
                recommendations.append(f"Column '{column}' has high null percentage ({col_profile['null_percentage']:.1f}%)")
                
        # Check for low uniqueness
        for column, col_profile in profile["column_profiles"].items():
            if col_profile["unique_percentage"] < 50 and col_profile["unique_count"] > 1:
                recommendations.append(f"Column '{column}' has low uniqueness ({col_profile['unique_percentage']:.1f}%)")
                
        # Check for small dataset
        if profile["shape"][0] < 1000:
            recommendations.append(f"Small dataset size ({profile['shape'][0]} rows) - consider more data for reliable analysis")
            
        return recommendations
        
    def get_data_quality_dashboard_for_claude(self, claude_instance: str) -> Dict[str, Any]:
        """Get data quality dashboard for Claude instance"""
        # Get recent validation history for this Claude instance
        recent_reports = [
            report for report in self.monitoring_stack.validation_history
            if claude_instance in report.dataset_name
        ][-10:]  # Last 10 reports
        
        if not recent_reports:
            return {"message": "No validation history available"}
            
        return {
            "claude_instance": claude_instance,
            "recent_validations": len(recent_reports),
            "latest_success_rate": recent_reports[-1].overall_success_rate if recent_reports else 0,
            "trend": self._calculate_trend([r.overall_success_rate for r in recent_reports]),
            "common_issues": self._get_common_issues(recent_reports),
            "recommendations": self._get_data_quality_recommendations(recent_reports)
        }
        
    def _calculate_trend(self, success_rates: List[float]) -> str:
        """Calculate trend from success rates"""
        if len(success_rates) < 2:
            return "stable"
            
        recent_avg = statistics.mean(success_rates[-3:]) if len(success_rates) >= 3 else success_rates[-1]
        overall_avg = statistics.mean(success_rates)
        
        if recent_avg > overall_avg + 5:
            return "improving"
        elif recent_avg < overall_avg - 5:
            return "declining"
        else:
            return "stable"
            
    def _get_common_issues(self, reports: List[DataQualityReport]) -> List[Dict[str, Any]]:
        """Get common data quality issues"""
        issue_counts = defaultdict(int)
        
        for report in reports:
            for result in report.validation_results:
                if result.result != ExpectationResult.SUCCESS:
                    issue_key = f"{result.expectation_type}_{result.column or 'table'}"
                    issue_counts[issue_key] += 1
                    
        # Return top 5 most common issues
        common_issues = sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return [
            {"issue_type": issue, "occurrences": count}
            for issue, count in common_issues
        ]
        
    def _get_data_quality_recommendations(self, reports: List[DataQualityReport]) -> List[str]:
        """Get data quality improvement recommendations"""
        recommendations = []
        
        if reports:
            latest_report = reports[-1]
            
            if latest_report.overall_success_rate < 80:
                recommendations.append("Overall data quality is below 80% - review failed expectations")
                
            if latest_report.failed_expectations > 3:
                recommendations.append("Multiple expectations failing - consider updating expectation thresholds")
                
            critical_failures = sum(1 for r in latest_report.validation_results 
                                  if r.severity == DataQualitySeverity.CRITICAL and r.result == ExpectationResult.FAILED)
            if critical_failures > 0:
                recommendations.append("Critical data quality issues detected - immediate attention required")
                
        return recommendations


# Global data quality monitoring instance
_data_quality_stack = None
_data_quality_api = None

async def get_data_quality_monitoring() -> DataQualityMonitoringStack:
    """Get global data quality monitoring instance"""
    global _data_quality_stack
    if _data_quality_stack is None:
        _data_quality_stack = DataQualityMonitoringStack()
        await _data_quality_stack.initialize()
    return _data_quality_stack

async def get_data_quality_api() -> DataQualityAPI:
    """Get data quality API for Claude instances"""
    global _data_quality_api
    if _data_quality_api is None:
        stack = await get_data_quality_monitoring()
        _data_quality_api = DataQualityAPI(stack)
    return _data_quality_api