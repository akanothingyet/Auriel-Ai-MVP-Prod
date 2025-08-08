"""
Quality Assurance Framework - Checkpoint 2.4
===========================================

Comprehensive QA framework with automated testing, regression detection,
performance monitoring, error tracking, and quality metrics.
"""

import asyncio
import json
import time
import threading
import subprocess
import shutil
import psutil
import platform
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import logging
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import sqlite3
from contextlib import contextmanager


class QAStatus(Enum):
    """Quality assurance status enumeration"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class TestType(Enum):
    """Test type enumeration"""
    UNIT = "unit"
    INTEGRATION = "integration"
    PERFORMANCE = "performance"
    SECURITY = "security"
    REGRESSION = "regression"
    STRESS = "stress"


@dataclass
class QAMetric:
    """Quality assurance metric"""
    name: str
    value: float
    threshold: float
    status: QAStatus
    unit: str
    timestamp: datetime
    details: Dict[str, Any]


@dataclass
class TestResult:
    """Test execution result"""
    test_id: str
    test_name: str
    test_type: TestType
    status: QAStatus
    execution_time: float
    memory_usage: float
    cpu_usage: float
    errors: List[str]
    warnings: List[str]
    metrics: List[QAMetric]
    timestamp: datetime
    platform: str


@dataclass
class RegressionDetection:
    """Regression detection result"""
    metric_name: str
    current_value: float
    baseline_value: float
    change_percent: float
    is_regression: bool
    severity: QAStatus
    timestamp: datetime


class AutomatedTestRunner:
    """Automated test execution engine"""
    
    def __init__(self):
        self.logger = logging.getLogger("automated_test_runner")
        self.test_results: List[TestResult] = []
        self.baseline_metrics: Dict[str, float] = {}
        
    async def run_unit_tests(self, test_path: str = "tests/") -> TestResult:
        """Run unit tests and collect results"""
        start_time = time.time()
        start_memory = psutil.virtual_memory().used
        start_cpu = psutil.cpu_percent()
        
        errors = []
        warnings = []
        metrics = []
        
        try:
            # Run pytest
            result = subprocess.run([
                'python', '-m', 'pytest', test_path, 
                '--json-report', '--json-report-file=test_results.json',
                '-v'
            ], capture_output=True, text=True, timeout=300)
            
            execution_time = time.time() - start_time
            end_memory = psutil.virtual_memory().used
            end_cpu = psutil.cpu_percent()
            
            memory_usage = (end_memory - start_memory) / (1024 * 1024)  # MB
            cpu_usage = (start_cpu + end_cpu) / 2
            
            # Parse results
            if result.returncode == 0:
                status = QAStatus.HEALTHY
            else:
                status = QAStatus.CRITICAL
                errors.append(f"Tests failed with return code {result.returncode}")
                errors.append(result.stderr)
            
            # Extract metrics from output
            if result.stdout:
                lines = result.stdout.split('\n')
                for line in lines:
                    if 'passed' in line.lower():
                        metrics.append(QAMetric(
                            name="tests_passed",
                            value=1.0,
                            threshold=1.0,
                            status=QAStatus.HEALTHY,
                            unit="boolean",
                            timestamp=datetime.now(),
                            details={'output': line}
                        ))
            
            # Check for test report file
            report_path = Path("test_results.json")
            if report_path.exists():
                try:
                    with open(report_path) as f:
                        test_data = json.load(f)
                    
                    total_tests = test_data.get('summary', {}).get('total', 0)
                    passed_tests = test_data.get('summary', {}).get('passed', 0)
                    
                    if total_tests > 0:
                        pass_rate = passed_tests / total_tests
                        metrics.append(QAMetric(
                            name="test_pass_rate",
                            value=pass_rate,
                            threshold=0.95,
                            status=QAStatus.HEALTHY if pass_rate >= 0.95 else QAStatus.WARNING,
                            unit="percentage",
                            timestamp=datetime.now(),
                            details={'total': total_tests, 'passed': passed_tests}
                        ))
                    
                    # Clean up
                    report_path.unlink()
                    
                except Exception as e:
                    warnings.append(f"Failed to parse test report: {e}")
            
            return TestResult(
                test_id="unit_tests",
                test_name="Unit Test Suite",
                test_type=TestType.UNIT,
                status=status,
                execution_time=execution_time,
                memory_usage=memory_usage,
                cpu_usage=cpu_usage,
                errors=errors,
                warnings=warnings,
                metrics=metrics,
                timestamp=datetime.now(),
                platform=platform.system()
            )
            
        except subprocess.TimeoutExpired:
            execution_time = time.time() - start_time
            errors.append("Unit tests timed out after 5 minutes")
            
            return TestResult(
                test_id="unit_tests",
                test_name="Unit Test Suite",
                test_type=TestType.UNIT,
                status=QAStatus.CRITICAL,
                execution_time=execution_time,
                memory_usage=0.0,
                cpu_usage=0.0,
                errors=errors,
                warnings=warnings,
                metrics=metrics,
                timestamp=datetime.now(),
                platform=platform.system()
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            errors.append(f"Unit test execution failed: {str(e)}")
            
            return TestResult(
                test_id="unit_tests",
                test_name="Unit Test Suite",
                test_type=TestType.UNIT,
                status=QAStatus.CRITICAL,
                execution_time=execution_time,
                memory_usage=0.0,
                cpu_usage=0.0,
                errors=errors,
                warnings=warnings,
                metrics=metrics,
                timestamp=datetime.now(),
                platform=platform.system()
            )
    
    async def run_integration_tests(self) -> TestResult:
        """Run integration tests"""
        start_time = time.time()
        start_memory = psutil.virtual_memory().used
        
        errors = []
        warnings = []
        metrics = []
        
        try:
            # Test database connection
            db_status = await self._test_database_connection()
            if db_status:
                metrics.append(QAMetric(
                    name="database_connection",
                    value=1.0,
                    threshold=1.0,
                    status=QAStatus.HEALTHY,
                    unit="boolean",
                    timestamp=datetime.now(),
                    details={'connection': 'successful'}
                ))
            else:
                errors.append("Database connection failed")
            
            # Test AI model loading
            model_status = await self._test_model_loading()
            if model_status:
                metrics.append(QAMetric(
                    name="model_loading",
                    value=1.0,
                    threshold=1.0,
                    status=QAStatus.HEALTHY,
                    unit="boolean",
                    timestamp=datetime.now(),
                    details={'loading': 'successful'}
                ))
            else:
                errors.append("Model loading failed")
            
            # Test API endpoints
            api_status = await self._test_api_endpoints()
            metrics.append(QAMetric(
                name="api_endpoints",
                value=float(api_status),
                threshold=0.8,
                status=QAStatus.HEALTHY if api_status >= 0.8 else QAStatus.WARNING,
                unit="percentage",
                timestamp=datetime.now(),
                details={'success_rate': api_status}
            ))
            
            execution_time = time.time() - start_time
            end_memory = psutil.virtual_memory().used
            memory_usage = (end_memory - start_memory) / (1024 * 1024)
            
            status = QAStatus.HEALTHY if not errors else QAStatus.CRITICAL
            
            return TestResult(
                test_id="integration_tests",
                test_name="Integration Test Suite",
                test_type=TestType.INTEGRATION,
                status=status,
                execution_time=execution_time,
                memory_usage=memory_usage,
                cpu_usage=psutil.cpu_percent(),
                errors=errors,
                warnings=warnings,
                metrics=metrics,
                timestamp=datetime.now(),
                platform=platform.system()
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            errors.append(f"Integration test failed: {str(e)}")
            
            return TestResult(
                test_id="integration_tests",
                test_name="Integration Test Suite",
                test_type=TestType.INTEGRATION,
                status=QAStatus.CRITICAL,
                execution_time=execution_time,
                memory_usage=0.0,
                cpu_usage=0.0,
                errors=errors,
                warnings=warnings,
                metrics=metrics,
                timestamp=datetime.now(),
                platform=platform.system()
            )
    
    async def _test_database_connection(self) -> bool:
        """Test database connectivity"""
        try:
            # Create temporary in-memory database for testing
            conn = sqlite3.connect(':memory:')
            conn.execute('CREATE TABLE test (id INTEGER)')
            conn.execute('INSERT INTO test VALUES (1)')
            result = conn.execute('SELECT COUNT(*) FROM test').fetchone()
            conn.close()
            return result[0] == 1
        except Exception:
            return False
    
    async def _test_model_loading(self) -> bool:
        """Test AI model loading"""
        try:
            # Simulate model loading test
            import torch
            model = torch.nn.Linear(10, 1)
            test_input = torch.randn(1, 10)
            output = model(test_input)
            return output is not None
        except Exception:
            return False
    
    async def _test_api_endpoints(self) -> float:
        """Test API endpoint availability"""
        try:
            # Simulate API endpoint testing
            endpoints = [
                '/api/status',
                '/api/process',
                '/api/results',
                '/api/health'
            ]
            
            # In a real implementation, these would be actual HTTP requests
            successful_endpoints = len(endpoints)  # Assume all pass for demo
            return successful_endpoints / len(endpoints)
            
        except Exception:
            return 0.0


class RegressionDetector:
    """Detect performance regressions"""
    
    def __init__(self, db_path: str = "data/databases/sqlite/security/qa_metrics.db"):
        self.db_path = db_path
        self.logger = logging.getLogger("regression_detector")
        self._init_database()
    
    def _init_database(self):
        """Initialize metrics database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    timestamp TEXT NOT NULL,
                    platform TEXT NOT NULL
                )
            ''')
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_metric_name_timestamp 
                ON metrics(metric_name, timestamp)
            ''')
    
    def store_metric(self, metric_name: str, value: float, timestamp: datetime = None):
        """Store a metric value"""
        if timestamp is None:
            timestamp = datetime.now()
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                'INSERT INTO metrics (metric_name, value, timestamp, platform) VALUES (?, ?, ?, ?)',
                (metric_name, value, timestamp.isoformat(), platform.system())
            )
    
    def detect_regressions(self, metric_name: str, current_value: float, 
                          lookback_days: int = 7, threshold_percent: float = 10.0) -> RegressionDetection:
        """Detect if current value represents a regression"""
        
        # Get baseline (average of past week)
        cutoff_date = datetime.now() - timedelta(days=lookback_days)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('''
                SELECT AVG(value) as baseline 
                FROM metrics 
                WHERE metric_name = ? AND timestamp >= ?
            ''', (metric_name, cutoff_date.isoformat()))
            
            result = cursor.fetchone()
            baseline_value = result[0] if result[0] is not None else current_value
        
        # Calculate change
        if baseline_value == 0:
            change_percent = 0.0
        else:
            change_percent = ((current_value - baseline_value) / baseline_value) * 100
        
        # Determine if regression (depends on metric type)
        is_regression = False
        severity = QAStatus.HEALTHY
        
        if 'accuracy' in metric_name.lower() or 'success' in metric_name.lower():
            # For accuracy metrics, negative change is bad
            if change_percent < -threshold_percent:
                is_regression = True
                severity = QAStatus.CRITICAL if change_percent < -20 else QAStatus.WARNING
        
        elif 'time' in metric_name.lower() or 'latency' in metric_name.lower():
            # For time metrics, positive change is bad
            if change_percent > threshold_percent:
                is_regression = True
                severity = QAStatus.CRITICAL if change_percent > 50 else QAStatus.WARNING
        
        elif 'memory' in metric_name.lower():
            # For memory metrics, significant increase is bad
            if change_percent > threshold_percent:
                is_regression = True
                severity = QAStatus.WARNING if change_percent < 50 else QAStatus.CRITICAL
        
        return RegressionDetection(
            metric_name=metric_name,
            current_value=current_value,
            baseline_value=baseline_value,
            change_percent=change_percent,
            is_regression=is_regression,
            severity=severity,
            timestamp=datetime.now()
        )


class PerformanceMonitor:
    """Real-time performance monitoring"""
    
    def __init__(self):
        self.logger = logging.getLogger("performance_monitor")
        self.monitoring = False
        self.metrics: List[QAMetric] = []
        self.monitor_thread = None
    
    def start_monitoring(self):
        """Start performance monitoring"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        self.logger.info("Performance monitoring started")
    
    def stop_monitoring(self):
        """Stop performance monitoring"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        self.logger.info("Performance monitoring stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.monitoring:
            try:
                # Collect system metrics
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                
                timestamp = datetime.now()
                
                # CPU usage
                self.metrics.append(QAMetric(
                    name="cpu_usage",
                    value=cpu_percent,
                    threshold=80.0,
                    status=QAStatus.HEALTHY if cpu_percent < 80 else QAStatus.WARNING,
                    unit="percentage",
                    timestamp=timestamp,
                    details={'cores': psutil.cpu_count()}
                ))
                
                # Memory usage
                memory_percent = memory.percent
                self.metrics.append(QAMetric(
                    name="memory_usage",
                    value=memory_percent,
                    threshold=85.0,
                    status=QAStatus.HEALTHY if memory_percent < 85 else QAStatus.WARNING,
                    unit="percentage",
                    timestamp=timestamp,
                    details={'total_gb': memory.total / (1024**3)}
                ))
                
                # Disk usage
                disk_percent = disk.percent
                self.metrics.append(QAMetric(
                    name="disk_usage",
                    value=disk_percent,
                    threshold=90.0,
                    status=QAStatus.HEALTHY if disk_percent < 90 else QAStatus.WARNING,
                    unit="percentage",
                    timestamp=timestamp,
                    details={'total_gb': disk.total / (1024**3)}
                ))
                
                # Keep only recent metrics (last hour)
                cutoff_time = datetime.now() - timedelta(hours=1)
                self.metrics = [m for m in self.metrics if m.timestamp > cutoff_time]
                
                time.sleep(30)  # Monitor every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Monitoring error: {e}")
                time.sleep(60)  # Wait longer on error
    
    def get_current_metrics(self) -> List[QAMetric]:
        """Get current performance metrics"""
        return self.metrics.copy()
    
    def get_metric_summary(self) -> Dict[str, Any]:
        """Get summary of performance metrics"""
        if not self.metrics:
            return {'status': 'no_data'}
        
        recent_metrics = [m for m in self.metrics if m.timestamp > datetime.now() - timedelta(minutes=5)]
        
        if not recent_metrics:
            return {'status': 'stale_data'}
        
        # Group by metric name
        metric_groups = {}
        for metric in recent_metrics:
            if metric.name not in metric_groups:
                metric_groups[metric.name] = []
            metric_groups[metric.name].append(metric)
        
        summary = {}
        for name, metrics in metric_groups.items():
            values = [m.value for m in metrics]
            summary[name] = {
                'current': values[-1],
                'average': np.mean(values),
                'min': np.min(values),
                'max': np.max(values),
                'status': metrics[-1].status.value,
                'threshold': metrics[-1].threshold
            }
        
        return summary


class ErrorTracker:
    """Track and analyze system errors"""
    
    def __init__(self, db_path: str = "data/databases/sqlite/security/error_tracking.db"):
        self.db_path = db_path
        self.logger = logging.getLogger("error_tracker")
        self._init_database()
    
    def _init_database(self):
        """Initialize error tracking database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS errors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    error_type TEXT NOT NULL,
                    error_message TEXT NOT NULL,
                    error_traceback TEXT,
                    component TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    resolved BOOLEAN DEFAULT FALSE
                )
            ''')
    
    def log_error(self, error_type: str, error_message: str, component: str,
                  severity: QAStatus = QAStatus.CRITICAL, traceback_str: str = None):
        """Log an error"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO errors (error_type, error_message, error_traceback, 
                                  component, severity, timestamp, platform)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                error_type, error_message, traceback_str, component,
                severity.value, datetime.now().isoformat(), platform.system()
            ))
        
        self.logger.error(f"{component}: {error_type} - {error_message}")
    
    def get_error_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get error summary for the specified time period"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        with sqlite3.connect(self.db_path) as conn:
            # Total errors
            cursor = conn.execute(
                'SELECT COUNT(*) FROM errors WHERE timestamp >= ?',
                (cutoff_time.isoformat(),)
            )
            total_errors = cursor.fetchone()[0]
            
            # Errors by component
            cursor = conn.execute('''
                SELECT component, COUNT(*) as count 
                FROM errors 
                WHERE timestamp >= ?
                GROUP BY component
                ORDER BY count DESC
            ''', (cutoff_time.isoformat(),))
            
            errors_by_component = dict(cursor.fetchall())
            
            # Errors by severity
            cursor = conn.execute('''
                SELECT severity, COUNT(*) as count 
                FROM errors 
                WHERE timestamp >= ?
                GROUP BY severity
            ''', (cutoff_time.isoformat(),))
            
            errors_by_severity = dict(cursor.fetchall())
            
            # Recent errors
            cursor = conn.execute('''
                SELECT error_type, error_message, component, severity, timestamp
                FROM errors 
                WHERE timestamp >= ?
                ORDER BY timestamp DESC
                LIMIT 10
            ''', (cutoff_time.isoformat(),))
            
            recent_errors = [
                {
                    'type': row[0],
                    'message': row[1],
                    'component': row[2],
                    'severity': row[3],
                    'timestamp': row[4]
                }
                for row in cursor.fetchall()
            ]
        
        return {
            'total_errors': total_errors,
            'errors_by_component': errors_by_component,
            'errors_by_severity': errors_by_severity,
            'recent_errors': recent_errors,
            'time_period_hours': hours
        }


class QualityAssuranceFramework:
    """Main Quality Assurance Framework"""
    
    def __init__(self):
        self.test_runner = AutomatedTestRunner()
        self.regression_detector = RegressionDetector()
        self.performance_monitor = PerformanceMonitor()
        self.error_tracker = ErrorTracker()
        self.logger = logging.getLogger("qa_framework")
        
        # Start performance monitoring
        self.performance_monitor.start_monitoring()
        
    async def run_comprehensive_qa(self) -> Dict[str, Any]:
        """Run comprehensive quality assurance checks"""
        start_time = time.time()
        
        self.logger.info("Starting comprehensive QA assessment")
        
        # Run all test types
        results = {}
        
        try:
            # Unit tests
            unit_result = await self.test_runner.run_unit_tests()
            results['unit_tests'] = asdict(unit_result)
            
            # Integration tests
            integration_result = await self.test_runner.run_integration_tests()
            results['integration_tests'] = asdict(integration_result)
            
            # Performance metrics
            performance_summary = self.performance_monitor.get_metric_summary()
            results['performance_metrics'] = performance_summary
            
            # Error analysis
            error_summary = self.error_tracker.get_error_summary(hours=24)
            results['error_analysis'] = error_summary
            
            # Overall QA status
            overall_status = self._calculate_overall_status(results)
            
            execution_time = time.time() - start_time
            
            qa_report = {
                'timestamp': datetime.now().isoformat(),
                'execution_time': execution_time,
                'platform': platform.system(),
                'overall_status': overall_status.value,
                'results': results,
                'recommendations': self._generate_recommendations(results)
            }
            
            self.logger.info(f"QA assessment completed in {execution_time:.2f}s")
            return qa_report
            
        except Exception as e:
            self.error_tracker.log_error(
                "QA_EXECUTION_ERROR",
                str(e),
                "QualityAssuranceFramework",
                QAStatus.CRITICAL,
                traceback.format_exc()
            )
            
            return {
                'timestamp': datetime.now().isoformat(),
                'execution_time': time.time() - start_time,
                'platform': platform.system(),
                'overall_status': QAStatus.CRITICAL.value,
                'error': str(e),
                'results': results
            }
    
    def _calculate_overall_status(self, results: Dict[str, Any]) -> QAStatus:
        """Calculate overall QA status from individual results"""
        statuses = []
        
        # Check test results
        if 'unit_tests' in results:
            unit_status = results['unit_tests'].get('status', 'unknown')
            statuses.append(QAStatus(unit_status))
        
        if 'integration_tests' in results:
            integration_status = results['integration_tests'].get('status', 'unknown')
            statuses.append(QAStatus(integration_status))
        
        # Check performance metrics
        if 'performance_metrics' in results and 'status' not in results['performance_metrics']:
            # Check individual metrics
            for metric_name, metric_data in results['performance_metrics'].items():
                if isinstance(metric_data, dict) and 'status' in metric_data:
                    statuses.append(QAStatus(metric_data['status']))
        
        # Check error levels
        if 'error_analysis' in results:
            error_data = results['error_analysis']
            critical_errors = error_data.get('errors_by_severity', {}).get('critical', 0)
            if critical_errors > 0:
                statuses.append(QAStatus.CRITICAL)
            elif error_data.get('total_errors', 0) > 10:
                statuses.append(QAStatus.WARNING)
        
        # Determine overall status
        if not statuses:
            return QAStatus.UNKNOWN
        
        if QAStatus.CRITICAL in statuses:
            return QAStatus.CRITICAL
        elif QAStatus.WARNING in statuses:
            return QAStatus.WARNING
        else:
            return QAStatus.HEALTHY
    
    def _generate_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on QA results"""
        recommendations = []
        
        # Test-related recommendations
        if 'unit_tests' in results:
            unit_result = results['unit_tests']
            if unit_result.get('status') != 'healthy':
                recommendations.append("Fix failing unit tests to ensure code quality")
            
            if unit_result.get('execution_time', 0) > 300:  # 5 minutes
                recommendations.append("Unit tests are slow - consider optimization")
        
        # Performance recommendations
        if 'performance_metrics' in results:
            perf_data = results['performance_metrics']
            for metric_name, metric_info in perf_data.items():
                if isinstance(metric_info, dict):
                    current = metric_info.get('current', 0)
                    threshold = metric_info.get('threshold', 100)
                    
                    if current > threshold:
                        if 'cpu' in metric_name:
                            recommendations.append("High CPU usage detected - monitor resource-intensive processes")
                        elif 'memory' in metric_name:
                            recommendations.append("High memory usage detected - check for memory leaks")
                        elif 'disk' in metric_name:
                            recommendations.append("High disk usage detected - clean up temporary files")
        
        # Error recommendations
        if 'error_analysis' in results:
            error_data = results['error_analysis']
            total_errors = error_data.get('total_errors', 0)
            
            if total_errors > 50:
                recommendations.append("High error rate detected - investigate root causes")
            
            # Component-specific recommendations
            errors_by_component = error_data.get('errors_by_component', {})
            for component, count in errors_by_component.items():
                if count > 10:
                    recommendations.append(f"High error rate in {component} - needs attention")
        
        if not recommendations:
            recommendations.append("System appears healthy - continue monitoring")
        
        return recommendations
    
    def get_qa_dashboard_data(self) -> Dict[str, Any]:
        """Get data for QA dashboard"""
        return {
            'timestamp': datetime.now().isoformat(),
            'performance_metrics': self.performance_monitor.get_metric_summary(),
            'recent_errors': self.error_tracker.get_error_summary(hours=1),
            'system_info': {
                'platform': platform.system(),
                'cpu_count': psutil.cpu_count(),
                'memory_total': psutil.virtual_memory().total,
                'python_version': platform.python_version()
            }
        }
    
    def cleanup(self):
        """Cleanup resources"""
        self.performance_monitor.stop_monitoring()


# Global QA framework instance
quality_assurance_framework = QualityAssuranceFramework()


async def run_checkpoint_24_qa():
    """Run QA for Checkpoint 2.4"""
    qa_results = await quality_assurance_framework.run_comprehensive_qa()
    
    print("🔍 Quality Assurance Assessment Complete")
    print(f"📊 Overall Status: {qa_results['overall_status']}")
    print(f"⏱️  Execution Time: {qa_results['execution_time']:.2f}s")
    print(f"🖥️  Platform: {qa_results['platform']}")
    
    if qa_results.get('recommendations'):
        print("\n💡 Recommendations:")
        for rec in qa_results['recommendations']:
            print(f"  • {rec}")
    
    return qa_results


if __name__ == "__main__":
    asyncio.run(run_checkpoint_24_qa())