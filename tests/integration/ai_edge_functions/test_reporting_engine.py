"""
Comprehensive Test Reporting Engine for AI Edge Functions
Checkpoint 15.1.1: Test reporting and analysis capabilities

This module provides advanced test reporting, analytics, and visualization capabilities
for AI Edge Function testing results with detailed insights and recommendations.
"""

import json
import time
import uuid
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
import statistics
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from jinja2 import Template
import base64
import io

@dataclass
class TestMetrics:
    """Test execution metrics"""
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    error_tests: int = 0
    timeout_tests: int = 0
    skipped_tests: int = 0
    
    @property
    def success_rate(self) -> float:
        return (self.passed_tests / self.total_tests * 100) if self.total_tests > 0 else 0
    
    @property
    def failure_rate(self) -> float:
        return ((self.failed_tests + self.error_tests) / self.total_tests * 100) if self.total_tests > 0 else 0

@dataclass
class PerformanceMetrics:
    """Performance metrics for test execution"""
    min_response_time: float = float('inf')
    max_response_time: float = 0
    avg_response_time: float = 0
    median_response_time: float = 0
    p95_response_time: float = 0
    p99_response_time: float = 0
    total_execution_time: float = 0
    throughput_tests_per_second: float = 0

@dataclass
class FunctionReport:
    """Individual function test report"""
    function_name: str
    test_metrics: TestMetrics
    performance_metrics: PerformanceMetrics
    test_results: List[Dict[str, Any]]
    validation_summary: Dict[str, int]
    issues_found: List[str]
    recommendations: List[str]

@dataclass
class ComprehensiveTestReport:
    """Comprehensive test execution report"""
    report_id: str
    test_suite_name: str
    execution_start: str
    execution_end: str
    total_duration_minutes: float
    overall_metrics: TestMetrics
    overall_performance: PerformanceMetrics
    function_reports: Dict[str, FunctionReport]
    environment_info: Dict[str, Any]
    summary_insights: List[str]
    critical_issues: List[str]
    production_readiness: str

class TestReportingEngine:
    """
    Advanced test reporting engine for AI Edge Function testing
    Provides comprehensive analytics, visualizations, and insights
    """
    
    def __init__(self, output_dir: str = "tests/reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure visualization settings
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
    def generate_comprehensive_report(self, test_results: List[Dict[str, Any]], 
                                    test_metadata: Dict[str, Any] = None) -> ComprehensiveTestReport:
        """Generate comprehensive test report from test results"""
        
        report_id = str(uuid.uuid4())
        test_metadata = test_metadata or {}
        
        # Parse test results
        parsed_results = self._parse_test_results(test_results)
        
        # Calculate overall metrics
        overall_metrics = self._calculate_overall_metrics(parsed_results)
        overall_performance = self._calculate_overall_performance(parsed_results)
        
        # Generate function-specific reports
        function_reports = self._generate_function_reports(parsed_results)
        
        # Generate insights and recommendations
        summary_insights = self._generate_summary_insights(overall_metrics, overall_performance, function_reports)
        critical_issues = self._identify_critical_issues(function_reports)
        production_readiness = self._assess_production_readiness(overall_metrics, overall_performance, critical_issues)
        
        # Determine execution timeframe
        start_time = min([r.get('timestamp', datetime.now().isoformat()) for r in test_results])
        end_time = max([r.get('timestamp', datetime.now().isoformat()) for r in test_results])
        
        if isinstance(start_time, str):
            start_time = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
        if isinstance(end_time, str):
            end_time = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
        
        duration_minutes = (end_time - start_time).total_seconds() / 60
        
        report = ComprehensiveTestReport(
            report_id=report_id,
            test_suite_name=test_metadata.get('suite_name', 'AI Edge Functions Test Suite'),
            execution_start=start_time.isoformat(),
            execution_end=end_time.isoformat(),
            total_duration_minutes=duration_minutes,
            overall_metrics=overall_metrics,
            overall_performance=overall_performance,
            function_reports=function_reports,
            environment_info=test_metadata.get('environment', {}),
            summary_insights=summary_insights,
            critical_issues=critical_issues,
            production_readiness=production_readiness
        )
        
        return report
    
    def _parse_test_results(self, test_results: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Parse test results by function"""
        parsed = {}
        
        for result in test_results:
            function_name = result.get('function_name', 'unknown')
            if function_name not in parsed:
                parsed[function_name] = []
            parsed[function_name].append(result)
        
        return parsed
    
    def _calculate_overall_metrics(self, parsed_results: Dict[str, List[Dict[str, Any]]]) -> TestMetrics:
        """Calculate overall test metrics"""
        metrics = TestMetrics()
        
        for function_results in parsed_results.values():
            for result in function_results:
                metrics.total_tests += 1
                status = result.get('status', 'unknown')
                
                if status == 'passed':
                    metrics.passed_tests += 1
                elif status == 'failed':
                    metrics.failed_tests += 1
                elif status == 'error':
                    metrics.error_tests += 1
                elif status == 'timeout':
                    metrics.timeout_tests += 1
                elif status == 'skipped':
                    metrics.skipped_tests += 1
        
        return metrics
    
    def _calculate_overall_performance(self, parsed_results: Dict[str, List[Dict[str, Any]]]) -> PerformanceMetrics:
        """Calculate overall performance metrics"""
        all_response_times = []
        total_start_time = time.time()
        
        for function_results in parsed_results.values():
            for result in function_results:
                response_time = result.get('execution_time_ms', 0)
                if response_time > 0:
                    all_response_times.append(response_time)
        
        if not all_response_times:
            return PerformanceMetrics()
        
        performance = PerformanceMetrics(
            min_response_time=min(all_response_times),
            max_response_time=max(all_response_times),
            avg_response_time=statistics.mean(all_response_times),
            median_response_time=statistics.median(all_response_times),
            total_execution_time=sum(all_response_times),
            throughput_tests_per_second=len(all_response_times) / (sum(all_response_times) / 1000) if sum(all_response_times) > 0 else 0
        )
        
        # Calculate percentiles
        sorted_times = sorted(all_response_times)
        performance.p95_response_time = sorted_times[int(len(sorted_times) * 0.95)] if len(sorted_times) > 0 else 0
        performance.p99_response_time = sorted_times[int(len(sorted_times) * 0.99)] if len(sorted_times) > 0 else 0
        
        return performance
    
    def _generate_function_reports(self, parsed_results: Dict[str, List[Dict[str, Any]]]) -> Dict[str, FunctionReport]:
        """Generate individual function reports"""
        function_reports = {}
        
        for function_name, results in parsed_results.items():
            # Calculate function metrics
            metrics = TestMetrics()
            response_times = []
            validation_summary = {}
            issues_found = []
            recommendations = []
            
            for result in results:
                metrics.total_tests += 1
                status = result.get('status', 'unknown')
                
                if status == 'passed':
                    metrics.passed_tests += 1
                elif status == 'failed':
                    metrics.failed_tests += 1
                    if result.get('error_message'):
                        issues_found.append(f"Failed test: {result['error_message']}")
                elif status == 'error':
                    metrics.error_tests += 1
                    if result.get('error_message'):
                        issues_found.append(f"Error: {result['error_message']}")
                elif status == 'timeout':
                    metrics.timeout_tests += 1
                    issues_found.append(f"Timeout after {result.get('execution_time_ms', 0)}ms")
                
                # Collect response times
                if result.get('execution_time_ms'):
                    response_times.append(result['execution_time_ms'])
                
                # Analyze validation results
                validations = result.get('validation_results', {})
                for validation, passed in validations.items():
                    if validation not in validation_summary:
                        validation_summary[validation] = {'passed': 0, 'failed': 0}
                    
                    if passed:
                        validation_summary[validation]['passed'] += 1
                    else:
                        validation_summary[validation]['failed'] += 1
                        issues_found.append(f"Validation failed: {validation}")
            
            # Calculate performance metrics
            performance = PerformanceMetrics()
            if response_times:
                performance.min_response_time = min(response_times)
                performance.max_response_time = max(response_times)
                performance.avg_response_time = statistics.mean(response_times)
                performance.median_response_time = statistics.median(response_times)
                performance.total_execution_time = sum(response_times)
                performance.throughput_tests_per_second = len(response_times) / (sum(response_times) / 1000)
                
                sorted_times = sorted(response_times)
                performance.p95_response_time = sorted_times[int(len(sorted_times) * 0.95)]
                performance.p99_response_time = sorted_times[int(len(sorted_times) * 0.99)]
            
            # Generate recommendations
            recommendations = self._generate_function_recommendations(function_name, metrics, performance, issues_found)
            
            function_reports[function_name] = FunctionReport(
                function_name=function_name,
                test_metrics=metrics,
                performance_metrics=performance,
                test_results=results,
                validation_summary=validation_summary,
                issues_found=issues_found,
                recommendations=recommendations
            )
        
        return function_reports
    
    def _generate_function_recommendations(self, function_name: str, metrics: TestMetrics, 
                                         performance: PerformanceMetrics, issues: List[str]) -> List[str]:
        """Generate function-specific recommendations"""
        recommendations = []
        
        # Success rate recommendations
        if metrics.success_rate < 80:
            recommendations.append(f"🚨 Critical: {function_name} has low success rate ({metrics.success_rate:.1f}%) - investigate failures")
        elif metrics.success_rate < 95:
            recommendations.append(f"⚠️ Warning: {function_name} success rate ({metrics.success_rate:.1f}%) below target - address failing tests")
        
        # Performance recommendations
        expected_times = {
            'predict-viral-score': 2000,
            'recognize-patterns': 3000,
            'moderate-content': 1500,
            'process-video': 5000,
            'ml-inference': 1000,
            'adaptive-learning': 2500,
            'batch-process': 10000,
            'webhook-handler': 500,
            'scheduled-jobs': 1000
        }
        
        expected_time = expected_times.get(function_name, 2000)
        if performance.avg_response_time > expected_time * 1.5:
            recommendations.append(f"🐌 Performance: {function_name} response time ({performance.avg_response_time:.0f}ms) exceeds target ({expected_time}ms)")
        
        # Timeout recommendations
        if metrics.timeout_tests > 0:
            recommendations.append(f"⏱️ Timeouts: {function_name} had {metrics.timeout_tests} timeout(s) - increase timeout or optimize performance")
        
        # Error-specific recommendations
        if "validation failed" in str(issues).lower():
            recommendations.append(f"🔍 Validation: {function_name} has validation failures - review API contract compliance")
        
        if "http" in str(issues).lower():
            recommendations.append(f"🌐 HTTP: {function_name} has HTTP-related issues - check connectivity and authentication")
        
        return recommendations
    
    def _generate_summary_insights(self, metrics: TestMetrics, performance: PerformanceMetrics, 
                                 function_reports: Dict[str, FunctionReport]) -> List[str]:
        """Generate summary insights"""
        insights = []
        
        # Overall success insights
        if metrics.success_rate >= 95:
            insights.append(f"✅ Excellent overall success rate: {metrics.success_rate:.1f}% - system demonstrates high reliability")
        elif metrics.success_rate >= 80:
            insights.append(f"⚡ Good overall success rate: {metrics.success_rate:.1f}% - minor issues need attention")
        else:
            insights.append(f"🚨 Poor overall success rate: {metrics.success_rate:.1f}% - significant issues require immediate attention")
        
        # Performance insights
        avg_time_seconds = performance.avg_response_time / 1000
        if avg_time_seconds <= 2:
            insights.append(f"🚀 Excellent performance: Average response time {avg_time_seconds:.1f}s meets SLA requirements")
        elif avg_time_seconds <= 5:
            insights.append(f"📊 Acceptable performance: Average response time {avg_time_seconds:.1f}s within acceptable range")
        else:
            insights.append(f"🐌 Performance concern: Average response time {avg_time_seconds:.1f}s exceeds recommended thresholds")
        
        # Function-specific insights
        best_performing = min(function_reports.items(), key=lambda x: x[1].performance_metrics.avg_response_time)
        worst_performing = max(function_reports.items(), key=lambda x: x[1].performance_metrics.avg_response_time)
        
        insights.append(f"🏆 Best performing function: {best_performing[0]} ({best_performing[1].performance_metrics.avg_response_time:.0f}ms avg)")
        insights.append(f"📈 Slowest function: {worst_performing[0]} ({worst_performing[1].performance_metrics.avg_response_time:.0f}ms avg)")
        
        # Error pattern insights
        total_errors = metrics.failed_tests + metrics.error_tests + metrics.timeout_tests
        if total_errors == 0:
            insights.append("🎯 Perfect execution: No errors, failures, or timeouts detected")
        else:
            insights.append(f"⚠️ {total_errors} issues detected across all functions - review detailed function reports")
        
        return insights
    
    def _identify_critical_issues(self, function_reports: Dict[str, FunctionReport]) -> List[str]:
        """Identify critical issues requiring immediate attention"""
        critical_issues = []
        
        for function_name, report in function_reports.items():
            # Critical success rate issues
            if report.test_metrics.success_rate < 70:
                critical_issues.append(f"🚨 CRITICAL: {function_name} success rate ({report.test_metrics.success_rate:.1f}%) below minimum threshold")
            
            # Critical performance issues
            if report.performance_metrics.avg_response_time > 10000:  # 10 seconds
                critical_issues.append(f"🚨 CRITICAL: {function_name} average response time ({report.performance_metrics.avg_response_time:.0f}ms) extremely high")
            
            # Multiple timeouts
            if report.test_metrics.timeout_tests >= 3:
                critical_issues.append(f"🚨 CRITICAL: {function_name} has {report.test_metrics.timeout_tests} timeouts - indicates stability issues")
            
            # All tests failing
            if report.test_metrics.total_tests > 0 and report.test_metrics.passed_tests == 0:
                critical_issues.append(f"🚨 CRITICAL: {function_name} all tests failed - function may be completely broken")
        
        return critical_issues
    
    def _assess_production_readiness(self, metrics: TestMetrics, performance: PerformanceMetrics, 
                                   critical_issues: List[str]) -> str:
        """Assess overall production readiness"""
        if critical_issues:
            return "NOT_READY - Critical issues must be resolved"
        
        if metrics.success_rate >= 95 and performance.avg_response_time <= 3000:
            return "PRODUCTION_READY - All criteria met"
        elif metrics.success_rate >= 85 and performance.avg_response_time <= 5000:
            return "CONDITIONALLY_READY - Minor improvements recommended"
        else:
            return "NEEDS_IMPROVEMENT - Address performance and reliability issues"
    
    def create_visualizations(self, report: ComprehensiveTestReport) -> Dict[str, str]:
        """Create comprehensive visualizations"""
        visualizations = {}
        
        # Success rate by function
        fig, ax = plt.subplots(figsize=(12, 6))
        functions = list(report.function_reports.keys())
        success_rates = [report.function_reports[f].test_metrics.success_rate for f in functions]
        
        bars = ax.bar(functions, success_rates, color=['green' if sr >= 95 else 'orange' if sr >= 80 else 'red' for sr in success_rates])
        ax.set_ylabel('Success Rate (%)')
        ax.set_title('Test Success Rate by Function')
        ax.set_ylim(0, 100)
        
        # Add target line
        ax.axhline(y=95, color='green', linestyle='--', alpha=0.7, label='Target (95%)')
        ax.legend()
        
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        # Save to base64
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        visualizations['success_rate_chart'] = base64.b64encode(img_buffer.getvalue()).decode()
        plt.close()
        
        # Response time distribution
        fig, ax = plt.subplots(figsize=(12, 6))
        response_times = []
        function_labels = []
        
        for function_name, function_report in report.function_reports.items():
            for result in function_report.test_results:
                if result.get('execution_time_ms'):
                    response_times.append(result['execution_time_ms'])
                    function_labels.append(function_name)
        
        if response_times:
            df = pd.DataFrame({'Function': function_labels, 'Response_Time': response_times})
            sns.boxplot(data=df, x='Function', y='Response_Time', ax=ax)
            ax.set_ylabel('Response Time (ms)')
            ax.set_title('Response Time Distribution by Function')
            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()
            
            img_buffer = io.BytesIO()
            plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
            img_buffer.seek(0)
            visualizations['response_time_chart'] = base64.b64encode(img_buffer.getvalue()).decode()
            plt.close()
        
        # Overall metrics pie chart
        fig, ax = plt.subplots(figsize=(8, 8))
        metrics = report.overall_metrics
        labels = ['Passed', 'Failed', 'Error', 'Timeout']
        sizes = [metrics.passed_tests, metrics.failed_tests, metrics.error_tests, metrics.timeout_tests]
        colors = ['green', 'red', 'orange', 'yellow']
        
        # Only include non-zero values
        filtered_data = [(label, size, color) for label, size, color in zip(labels, sizes, colors) if size > 0]
        if filtered_data:
            labels, sizes, colors = zip(*filtered_data)
            
            ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
            ax.set_title('Overall Test Results Distribution')
            
            img_buffer = io.BytesIO()
            plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
            img_buffer.seek(0)
            visualizations['metrics_pie_chart'] = base64.b64encode(img_buffer.getvalue()).decode()
            plt.close()
        
        return visualizations
    
    def generate_html_report(self, report: ComprehensiveTestReport, include_visualizations: bool = True) -> str:
        """Generate comprehensive HTML report"""
        
        # Create visualizations if requested
        visualizations = {}
        if include_visualizations:
            try:
                visualizations = self.create_visualizations(report)
            except Exception as e:
                print(f"Warning: Could not generate visualizations: {e}")
        
        # HTML template
        html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Edge Functions Test Report</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
            color: #333;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 {
            margin: 0;
            font-size: 2.5em;
        }
        .header p {
            margin: 10px 0 0 0;
            opacity: 0.9;
        }
        .content {
            padding: 30px;
        }
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .metric-card {
            background: #f8f9fa;
            border-left: 4px solid #007bff;
            padding: 20px;
            border-radius: 5px;
        }
        .metric-card.success { border-left-color: #28a745; }
        .metric-card.warning { border-left-color: #ffc107; }
        .metric-card.danger { border-left-color: #dc3545; }
        .metric-value {
            font-size: 2em;
            font-weight: bold;
            margin-bottom: 5px;
        }
        .metric-label {
            color: #666;
            font-size: 0.9em;
        }
        .section {
            margin-bottom: 40px;
        }
        .section h2 {
            color: #333;
            border-bottom: 2px solid #eee;
            padding-bottom: 10px;
        }
        .insights-list {
            list-style: none;
            padding: 0;
        }
        .insights-list li {
            background: #f8f9fa;
            margin: 10px 0;
            padding: 15px;
            border-radius: 5px;
            border-left: 4px solid #17a2b8;
        }
        .critical-issue {
            background: #f8d7da;
            border-left-color: #dc3545;
            color: #721c24;
        }
        .function-report {
            background: #f8f9fa;
            margin: 20px 0;
            padding: 20px;
            border-radius: 10px;
            border: 1px solid #dee2e6;
        }
        .function-header {
            display: flex;
            justify-content: between;
            align-items: center;
            margin-bottom: 15px;
        }
        .function-name {
            font-size: 1.3em;
            font-weight: bold;
            color: #495057;
        }
        .status-badge {
            padding: 5px 10px;
            border-radius: 20px;
            font-size: 0.8em;
            font-weight: bold;
            text-transform: uppercase;
        }
        .status-ready { background: #d4edda; color: #155724; }
        .status-warning { background: #fff3cd; color: #856404; }
        .status-danger { background: #f8d7da; color: #721c24; }
        .visualization {
            text-align: center;
            margin: 20px 0;
        }
        .visualization img {
            max-width: 100%;
            height: auto;
            border-radius: 5px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .recommendations {
            background: #fff3cd;
            border: 1px solid #ffeaa7;
            border-radius: 5px;
            padding: 15px;
            margin: 15px 0;
        }
        .recommendations h4 {
            margin: 0 0 10px 0;
            color: #856404;
        }
        .footer {
            background: #343a40;
            color: white;
            text-align: center;
            padding: 20px;
            font-size: 0.9em;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
        }
        th, td {
            border: 1px solid #dee2e6;
            padding: 12px;
            text-align: left;
        }
        th {
            background: #f8f9fa;
            font-weight: bold;
        }
        .production-status {
            text-align: center;
            padding: 20px;
            margin: 20px 0;
            border-radius: 10px;
            font-size: 1.2em;
            font-weight: bold;
        }
        .ready { background: #d4edda; color: #155724; border: 2px solid #c3e6cb; }
        .conditional { background: #fff3cd; color: #856404; border: 2px solid #ffeaa7; }
        .not-ready { background: #f8d7da; color: #721c24; border: 2px solid #f5c6cb; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 AI Edge Functions Test Report</h1>
            <p>{{ report.test_suite_name }}</p>
            <p>Generated: {{ report.execution_end }} | Duration: {{ "%.1f"|format(report.total_duration_minutes) }} minutes</p>
        </div>
        
        <div class="content">
            <!-- Production Readiness Status -->
            <div class="production-status {% if 'READY' in report.production_readiness %}ready{% elif 'CONDITIONAL' in report.production_readiness %}conditional{% else %}not-ready{% endif %}">
                🎯 Production Readiness: {{ report.production_readiness }}
            </div>
            
            <!-- Summary Metrics -->
            <div class="section">
                <h2>📊 Executive Summary</h2>
                <div class="summary-grid">
                    <div class="metric-card {% if report.overall_metrics.success_rate >= 95 %}success{% elif report.overall_metrics.success_rate >= 80 %}warning{% else %}danger{% endif %}">
                        <div class="metric-value">{{ "%.1f"|format(report.overall_metrics.success_rate) }}%</div>
                        <div class="metric-label">Success Rate</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{{ report.overall_metrics.total_tests }}</div>
                        <div class="metric-label">Total Tests</div>
                    </div>
                    <div class="metric-card {% if report.overall_performance.avg_response_time <= 2000 %}success{% elif report.overall_performance.avg_response_time <= 5000 %}warning{% else %}danger{% endif %}">
                        <div class="metric-value">{{ "%.0f"|format(report.overall_performance.avg_response_time) }}ms</div>
                        <div class="metric-label">Avg Response Time</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">{{ report.function_reports|length }}</div>
                        <div class="metric-label">Functions Tested</div>
                    </div>
                </div>
            </div>
            
            <!-- Visualizations -->
            {% if visualizations %}
            <div class="section">
                <h2>📈 Performance Visualizations</h2>
                {% if visualizations.success_rate_chart %}
                <div class="visualization">
                    <h3>Success Rate by Function</h3>
                    <img src="data:image/png;base64,{{ visualizations.success_rate_chart }}" alt="Success Rate Chart">
                </div>
                {% endif %}
                
                {% if visualizations.response_time_chart %}
                <div class="visualization">
                    <h3>Response Time Distribution</h3>
                    <img src="data:image/png;base64,{{ visualizations.response_time_chart }}" alt="Response Time Chart">
                </div>
                {% endif %}
                
                {% if visualizations.metrics_pie_chart %}
                <div class="visualization">
                    <h3>Test Results Distribution</h3>
                    <img src="data:image/png;base64,{{ visualizations.metrics_pie_chart }}" alt="Metrics Pie Chart">
                </div>
                {% endif %}
            </div>
            {% endif %}
            
            <!-- Summary Insights -->
            <div class="section">
                <h2>💡 Key Insights</h2>
                <ul class="insights-list">
                    {% for insight in report.summary_insights %}
                    <li>{{ insight }}</li>
                    {% endfor %}
                </ul>
            </div>
            
            <!-- Critical Issues -->
            {% if report.critical_issues %}
            <div class="section">
                <h2>🚨 Critical Issues</h2>
                <ul class="insights-list">
                    {% for issue in report.critical_issues %}
                    <li class="critical-issue">{{ issue }}</li>
                    {% endfor %}
                </ul>
            </div>
            {% endif %}
            
            <!-- Function Reports -->
            <div class="section">
                <h2>🔧 Function-Level Reports</h2>
                {% for function_name, function_report in report.function_reports.items() %}
                <div class="function-report">
                    <div class="function-header">
                        <div class="function-name">{{ function_name }}</div>
                        <div class="status-badge {% if function_report.test_metrics.success_rate >= 95 %}status-ready{% elif function_report.test_metrics.success_rate >= 80 %}status-warning{% else %}status-danger{% endif %}">
                            {{ "%.1f"|format(function_report.test_metrics.success_rate) }}% Success
                        </div>
                    </div>
                    
                    <table>
                        <tr>
                            <th>Metric</th>
                            <th>Value</th>
                            <th>Status</th>
                        </tr>
                        <tr>
                            <td>Tests Executed</td>
                            <td>{{ function_report.test_metrics.total_tests }}</td>
                            <td>✅</td>
                        </tr>
                        <tr>
                            <td>Success Rate</td>
                            <td>{{ "%.1f"|format(function_report.test_metrics.success_rate) }}%</td>
                            <td>{% if function_report.test_metrics.success_rate >= 95 %}✅{% elif function_report.test_metrics.success_rate >= 80 %}⚠️{% else %}❌{% endif %}</td>
                        </tr>
                        <tr>
                            <td>Avg Response Time</td>
                            <td>{{ "%.0f"|format(function_report.performance_metrics.avg_response_time) }}ms</td>
                            <td>{% if function_report.performance_metrics.avg_response_time <= 2000 %}✅{% elif function_report.performance_metrics.avg_response_time <= 5000 %}⚠️{% else %}❌{% endif %}</td>
                        </tr>
                        <tr>
                            <td>Failed Tests</td>
                            <td>{{ function_report.test_metrics.failed_tests }}</td>
                            <td>{% if function_report.test_metrics.failed_tests == 0 %}✅{% else %}❌{% endif %}</td>
                        </tr>
                    </table>
                    
                    {% if function_report.recommendations %}
                    <div class="recommendations">
                        <h4>💡 Recommendations</h4>
                        <ul>
                            {% for recommendation in function_report.recommendations %}
                            <li>{{ recommendation }}</li>
                            {% endfor %}
                        </ul>
                    </div>
                    {% endif %}
                </div>
                {% endfor %}
            </div>
            
            <!-- Environment Info -->
            {% if report.environment_info %}
            <div class="section">
                <h2>🌍 Test Environment</h2>
                <table>
                    {% for key, value in report.environment_info.items() %}
                    <tr>
                        <td>{{ key }}</td>
                        <td>{{ value }}</td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
            {% endif %}
        </div>
        
        <div class="footer">
            Report ID: {{ report.report_id }} | Generated by AI Edge Functions Test Reporting Engine
        </div>
    </div>
</body>
</html>
        """
        
        template = Template(html_template)
        return template.render(report=report, visualizations=visualizations)
    
    def save_report(self, report: ComprehensiveTestReport, format: str = "html") -> str:
        """Save report to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format.lower() == "html":
            html_content = self.generate_html_report(report)
            filename = f"ai_edge_functions_report_{timestamp}.html"
            filepath = self.output_dir / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
                
        elif format.lower() == "json":
            filename = f"ai_edge_functions_report_{timestamp}.json"
            filepath = self.output_dir / filename
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(asdict(report), f, indent=2, default=str)
        
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        print(f"📄 Report saved: {filepath}")
        return str(filepath)
    
    def generate_executive_summary(self, report: ComprehensiveTestReport) -> str:
        """Generate executive summary for stakeholders"""
        
        summary = f"""
# AI Edge Functions Test Executive Summary

## 🎯 Production Readiness Assessment
**Status: {report.production_readiness}**

## 📊 Key Metrics
- **Success Rate:** {report.overall_metrics.success_rate:.1f}% ({report.overall_metrics.passed_tests}/{report.overall_metrics.total_tests} tests passed)
- **Average Response Time:** {report.overall_performance.avg_response_time:.0f}ms
- **Functions Tested:** {len(report.function_reports)}
- **Test Duration:** {report.total_duration_minutes:.1f} minutes

## 🚨 Critical Issues ({len(report.critical_issues)})
"""
        
        if report.critical_issues:
            for issue in report.critical_issues:
                summary += f"- {issue}\n"
        else:
            summary += "- No critical issues identified ✅\n"
        
        summary += f"""
## 💡 Key Insights
"""
        for insight in report.summary_insights[:3]:  # Top 3 insights
            summary += f"- {insight}\n"
        
        summary += f"""
## 📈 Function Performance Summary
"""
        for function_name, function_report in report.function_reports.items():
            status_emoji = "✅" if function_report.test_metrics.success_rate >= 95 else "⚠️" if function_report.test_metrics.success_rate >= 80 else "❌"
            summary += f"- **{function_name}**: {function_report.test_metrics.success_rate:.1f}% success, {function_report.performance_metrics.avg_response_time:.0f}ms avg {status_emoji}\n"
        
        return summary

# Utility functions for report generation
def generate_report_from_results(test_results: List[Dict[str, Any]], 
                                output_dir: str = "tests/reports",
                                include_visualizations: bool = True) -> str:
    """Generate comprehensive report from test results"""
    engine = TestReportingEngine(output_dir)
    
    # Add environment information
    test_metadata = {
        'suite_name': 'AI Edge Functions Integration Test Suite',
        'environment': {
            'test_framework_version': '1.0.0',
            'python_version': '3.9+',
            'execution_timestamp': datetime.now().isoformat(),
            'test_runner': 'pytest'
        }
    }
    
    report = engine.generate_comprehensive_report(test_results, test_metadata)
    
    # Save in multiple formats
    html_path = engine.save_report(report, "html")
    json_path = engine.save_report(report, "json")
    
    # Generate executive summary
    summary = engine.generate_executive_summary(report)
    summary_path = engine.output_dir / f"executive_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(summary)
    
    print(f"📊 Comprehensive report generated:")
    print(f"   📄 HTML Report: {html_path}")
    print(f"   📄 JSON Report: {json_path}")
    print(f"   📄 Executive Summary: {summary_path}")
    
    return html_path

if __name__ == "__main__":
    # Example usage with mock data
    mock_results = [
        {
            'test_id': '1',
            'function_name': 'predict-viral-score',
            'status': 'passed',
            'execution_time_ms': 1500,
            'validation_results': {'http_status_ok': True, 'response_time_acceptable': True},
            'timestamp': datetime.now().isoformat()
        },
        {
            'test_id': '2',
            'function_name': 'recognize-patterns',
            'status': 'failed',
            'execution_time_ms': 4500,
            'validation_results': {'http_status_ok': False, 'response_time_acceptable': False},
            'error_message': 'HTTP 500: Internal Server Error',
            'timestamp': datetime.now().isoformat()
        }
    ]
    
    generate_report_from_results(mock_results)