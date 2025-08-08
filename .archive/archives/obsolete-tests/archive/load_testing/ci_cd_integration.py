#!/usr/bin/env python3
"""
CI/CD Integration for AI Edge Functions Load Testing
Checkpoint 15.1.2: Build load testing automation and CI/CD integration

This module provides comprehensive CI/CD integration for automated load testing,
including GitHub Actions integration, automated reporting, and performance regression detection.

Created: 2025-01-26
Author: Claude 4 - Integration Testing & Production Optimization Specialist
"""

import asyncio
import json
import os
import sys
import time
import yaml
import subprocess
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
import logging
import sqlite3
import statistics
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
import tempfile

# Import our load testing components
from ai_load_testing_framework import AILoadTestingFramework, LoadTestScenario
from concurrent_user_simulator import ConcurrentUserSimulator
from performance_bottleneck_analyzer import PerformanceBottleneckAnalyzer

logger = logging.getLogger(__name__)

@dataclass
class CIPipelineConfig:
    """Configuration for CI/CD pipeline integration."""
    pipeline_name: str
    target_environment: str  # dev, staging, production
    load_test_scenarios: List[str]
    performance_thresholds: Dict[str, float]
    notification_channels: List[str]
    artifacts_retention_days: int = 30
    parallel_execution: bool = True
    max_execution_time_minutes: int = 60

@dataclass
class PerformanceThresholds:
    """Performance thresholds for CI/CD gates."""
    max_avg_response_time_ms: float = 2000
    min_success_rate: float = 0.95
    max_p95_response_time_ms: float = 5000
    min_throughput_rps: float = 10
    max_error_rate: float = 0.05
    max_cpu_utilization: float = 80.0
    max_memory_utilization: float = 85.0

@dataclass
class TestResults:
    """Test results for CI/CD reporting."""
    pipeline_id: str
    environment: str
    timestamp: str
    duration_seconds: int
    total_requests: int
    success_rate: float
    avg_response_time_ms: float
    p95_response_time_ms: float
    throughput_rps: float
    bottlenecks_detected: int
    health_score: float
    passed_thresholds: bool
    test_artifacts: List[str] = None

class GitHubActionsIntegration:
    """Integration with GitHub Actions for automated testing."""
    
    def __init__(self, repo_path: str = None):
        self.repo_path = repo_path or os.getcwd()
        self.workflows_path = Path(self.repo_path) / '.github' / 'workflows'
        self.workflows_path.mkdir(parents=True, exist_ok=True)
    
    def create_load_test_workflow(self, config: CIPipelineConfig) -> str:
        """Create GitHub Actions workflow for load testing."""
        workflow_content = self._generate_workflow_yaml(config)
        
        workflow_file = self.workflows_path / f'load-test-{config.target_environment}.yml'
        with open(workflow_file, 'w') as f:
            f.write(workflow_content)
        
        logger.info(f"Created GitHub Actions workflow: {workflow_file}")
        return str(workflow_file)
    
    def _generate_workflow_yaml(self, config: CIPipelineConfig) -> str:
        """Generate GitHub Actions workflow YAML."""
        workflow = {
            'name': f'AI Load Testing - {config.target_environment.title()}',
            'on': {
                'push': {
                    'branches': ['main', 'develop']
                },
                'pull_request': {
                    'branches': ['main']
                },
                'schedule': [
                    {'cron': '0 2 * * *'}  # Daily at 2 AM
                ],
                'workflow_dispatch': {
                    'inputs': {
                        'test_scenarios': {
                            'description': 'Test scenarios to run (comma-separated)',
                            'required': False,
                            'default': ','.join(config.load_test_scenarios)
                        },
                        'duration_minutes': {
                            'description': 'Test duration in minutes',
                            'required': False,
                            'default': '10'
                        }
                    }
                }
            },
            'env': {
                'ENVIRONMENT': config.target_environment,
                'SUPABASE_URL': '${{ secrets.SUPABASE_URL }}',
                'SUPABASE_KEY': '${{ secrets.SUPABASE_KEY }}',
                'NOTIFICATION_WEBHOOK': '${{ secrets.NOTIFICATION_WEBHOOK }}'
            },
            'jobs': {
                'load-test': {
                    'runs-on': 'ubuntu-latest',
                    'timeout-minutes': config.max_execution_time_minutes,
                    'steps': [
                        {
                            'name': 'Checkout code',
                            'uses': 'actions/checkout@v4'
                        },
                        {
                            'name': 'Set up Python',
                            'uses': 'actions/setup-python@v4',
                            'with': {
                                'python-version': '3.11'
                            }
                        },
                        {
                            'name': 'Install dependencies',
                            'run': '''
                                python -m pip install --upgrade pip
                                pip install -r tests/load_testing/requirements.txt
                            '''
                        },
                        {
                            'name': 'Wait for environment readiness',
                            'run': '''
                                python tests/load_testing/ci_cd_integration.py wait-for-readiness \\
                                  --url ${{ env.SUPABASE_URL }} \\
                                  --timeout 300
                            '''
                        },
                        {
                            'name': 'Run load tests',
                            'run': f'''
                                python tests/load_testing/ci_cd_integration.py run-ci-tests \\
                                  --environment ${{{{ env.ENVIRONMENT }}}} \\
                                  --scenarios "${{{{ github.event.inputs.test_scenarios || '{",".join(config.load_test_scenarios)}' }}}}" \\
                                  --duration ${{{{ github.event.inputs.duration_minutes || '10' }}}} \\
                                  --output-dir load_test_results \\
                                  --artifacts-dir artifacts
                            '''
                        },
                        {
                            'name': 'Upload test results',
                            'uses': 'actions/upload-artifact@v3',
                            'if': 'always()',
                            'with': {
                                'name': f'load-test-results-{config.target_environment}',
                                'path': 'load_test_results/',
                                'retention-days': config.artifacts_retention_days
                            }
                        },
                        {
                            'name': 'Upload performance artifacts',
                            'uses': 'actions/upload-artifact@v3',
                            'if': 'always()',
                            'with': {
                                'name': f'performance-artifacts-{config.target_environment}',
                                'path': 'artifacts/',
                                'retention-days': config.artifacts_retention_days
                            }
                        },
                        {
                            'name': 'Check performance thresholds',
                            'run': '''
                                python tests/load_testing/ci_cd_integration.py check-thresholds \\
                                  --results-file load_test_results/test_results.json \\
                                  --thresholds-file tests/load_testing/performance_thresholds.json
                            '''
                        },
                        {
                            'name': 'Generate performance report',
                            'run': '''
                                python tests/load_testing/ci_cd_integration.py generate-report \\
                                  --results-file load_test_results/test_results.json \\
                                  --output artifacts/performance_report.html \\
                                  --format html
                            '''
                        },
                        {
                            'name': 'Send notifications',
                            'if': 'always()',
                            'run': '''
                                python tests/load_testing/ci_cd_integration.py send-notifications \\
                                  --results-file load_test_results/test_results.json \\
                                  --channels slack,email \\
                                  --webhook-url ${{ env.NOTIFICATION_WEBHOOK }}
                            '''
                        }
                    ]
                }
            }
        }
        
        return yaml.dump(workflow, default_flow_style=False, sort_keys=False)
    
    def create_performance_thresholds_file(self, thresholds: PerformanceThresholds) -> str:
        """Create performance thresholds configuration file."""
        thresholds_file = Path(self.repo_path) / 'tests' / 'load_testing' / 'performance_thresholds.json'
        thresholds_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(thresholds_file, 'w') as f:
            json.dump(asdict(thresholds), f, indent=2)
        
        return str(thresholds_file)
    
    def create_requirements_file(self) -> str:
        """Create requirements.txt for load testing dependencies."""
        requirements = [
            'asyncio',
            'aiohttp>=3.8.0',
            'pandas>=1.5.0',
            'numpy>=1.24.0',
            'psutil>=5.9.0',
            'pyyaml>=6.0',
            'requests>=2.28.0',
            'sqlite3',  # Built-in
            'jinja2>=3.1.0',  # For HTML report generation
            'matplotlib>=3.6.0',  # For performance charts
            'seaborn>=0.12.0'  # For advanced visualizations
        ]
        
        requirements_file = Path(self.repo_path) / 'tests' / 'load_testing' / 'requirements.txt'
        requirements_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(requirements_file, 'w') as f:
            f.write('\n'.join(requirements))
        
        return str(requirements_file)

class CICDLoadTestRunner:
    """Main CI/CD load test execution engine."""
    
    def __init__(self, base_url: str = "http://localhost:54321"):
        self.base_url = base_url
        self.results_db = "data/databases/sqlite/deployment/ci_load_test_results.db"
        self._init_database()
    
    def _init_database(self):
        """Initialize CI/CD results database."""
        conn = sqlite3.connect(self.results_db)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ci_test_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pipeline_id TEXT NOT NULL,
                environment TEXT NOT NULL,
                run_timestamp DATETIME NOT NULL,
                duration_seconds INTEGER NOT NULL,
                total_requests INTEGER NOT NULL,
                success_rate REAL NOT NULL,
                avg_response_time_ms REAL NOT NULL,
                p95_response_time_ms REAL NOT NULL,
                throughput_rps REAL NOT NULL,
                bottlenecks_detected INTEGER NOT NULL,
                health_score REAL NOT NULL,
                passed_thresholds BOOLEAN NOT NULL,
                git_commit_hash TEXT,
                git_branch TEXT,
                test_config TEXT,
                detailed_results TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS performance_trends (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                environment TEXT NOT NULL,
                metric_name TEXT NOT NULL,
                metric_value REAL NOT NULL,
                timestamp DATETIME NOT NULL,
                git_commit_hash TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def wait_for_environment_readiness(self, url: str, timeout_seconds: int = 300) -> bool:
        """Wait for the target environment to be ready for testing."""
        logger.info(f"Waiting for environment readiness at {url}")
        
        start_time = time.time()
        while time.time() - start_time < timeout_seconds:
            try:
                # Test basic connectivity
                response = requests.get(f"{url}/health", timeout=10)
                if response.status_code == 200:
                    logger.info("Environment is ready")
                    return True
                    
            except requests.exceptions.RequestException as e:
                logger.debug(f"Environment not ready: {e}")
            
            time.sleep(10)  # Wait 10 seconds between checks
        
        logger.error(f"Environment not ready after {timeout_seconds} seconds")
        return False
    
    async def run_ci_load_tests(self, environment: str, scenarios: List[str], 
                               duration_minutes: int, output_dir: str, 
                               artifacts_dir: str) -> TestResults:
        """Run load tests in CI/CD environment."""
        logger.info(f"Starting CI load tests for {environment} environment")
        
        # Create output directories
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        Path(artifacts_dir).mkdir(parents=True, exist_ok=True)
        
        # Initialize testing components
        framework = AILoadTestingFramework(base_url=self.base_url)
        simulator = ConcurrentUserSimulator(base_url=self.base_url)
        analyzer = PerformanceBottleneckAnalyzer()
        
        # Start monitoring
        analyzer.start_monitoring()
        
        # Get git information
        git_commit = self._get_git_commit_hash()
        git_branch = self._get_git_branch()
        
        pipeline_id = f"{environment}_{git_commit[:8]}_{int(time.time())}"
        
        try:
            # Filter scenarios
            if scenarios:
                framework.scenarios = [s for s in framework.scenarios if any(scenario in s.name for scenario in scenarios)]
            
            # Adjust test duration
            for scenario in framework.scenarios:
                scenario.test_duration = min(scenario.test_duration, duration_minutes * 60)
            
            logger.info(f"Running {len(framework.scenarios)} test scenarios")
            
            # Run load tests
            start_time = time.time()
            load_test_report = await framework.run_all_scenarios()
            end_time = time.time()
            
            # Analyze performance
            analyzer.add_load_test_data(framework.results)
            bottleneck_analysis = analyzer.analyze_performance_bottlenecks()
            
            # Generate comprehensive results
            test_results = TestResults(
                pipeline_id=pipeline_id,
                environment=environment,
                timestamp=datetime.now().isoformat(),
                duration_seconds=int(end_time - start_time),
                total_requests=load_test_report["overall_performance"]["test_summary"]["total_requests"],
                success_rate=load_test_report["overall_performance"]["test_summary"]["success_rate"],
                avg_response_time_ms=load_test_report["overall_performance"]["response_time_metrics"]["average_ms"],
                p95_response_time_ms=load_test_report["overall_performance"]["response_time_metrics"]["p95_ms"],
                throughput_rps=load_test_report["overall_performance"]["test_summary"]["throughput_rps"],
                bottlenecks_detected=bottleneck_analysis["total_bottlenecks_detected"],
                health_score=bottleneck_analysis["overall_health_score"],
                passed_thresholds=False,  # Will be set by threshold check
                test_artifacts=[]
            )
            
            # Save detailed results
            detailed_results = {
                "load_test_report": load_test_report,
                "bottleneck_analysis": bottleneck_analysis,
                "test_metadata": {
                    "git_commit": git_commit,
                    "git_branch": git_branch,
                    "environment": environment,
                    "scenarios_run": scenarios,
                    "duration_minutes": duration_minutes
                }
            }
            
            # Save results files
            results_file = Path(output_dir) / "test_results.json"
            with open(results_file, 'w') as f:
                json.dump(asdict(test_results), f, indent=2)
            
            detailed_file = Path(output_dir) / "detailed_results.json"
            with open(detailed_file, 'w') as f:
                json.dump(detailed_results, f, indent=2)
            
            # Save performance artifacts
            framework.generate_report(str(Path(artifacts_dir) / "load_test_report.json"))
            analyzer.generate_bottleneck_report(str(Path(artifacts_dir) / "bottleneck_report.json"))
            
            test_results.test_artifacts = [
                str(results_file),
                str(detailed_file),
                str(Path(artifacts_dir) / "load_test_report.json"),
                str(Path(artifacts_dir) / "bottleneck_report.json")
            ]
            
            # Store in database
            self._store_test_results(test_results, detailed_results, git_commit, git_branch)
            
            logger.info(f"CI load tests completed: {test_results.total_requests} requests, "
                       f"{test_results.success_rate:.1%} success rate, "
                       f"{test_results.avg_response_time_ms:.0f}ms avg response time")
            
            return test_results
            
        finally:
            analyzer.stop_monitoring()
    
    def check_performance_thresholds(self, results_file: str, thresholds_file: str) -> bool:
        """Check if test results meet performance thresholds."""
        try:
            with open(results_file, 'r') as f:
                results = json.load(f)
            
            with open(thresholds_file, 'r') as f:
                thresholds = json.load(f)
            
            # Convert thresholds dict to PerformanceThresholds object
            threshold_obj = PerformanceThresholds(**thresholds)
            
            # Check each threshold
            failures = []
            
            if results["avg_response_time_ms"] > threshold_obj.max_avg_response_time_ms:
                failures.append(f"Average response time {results['avg_response_time_ms']:.0f}ms exceeds threshold {threshold_obj.max_avg_response_time_ms:.0f}ms")
            
            if results["success_rate"] < threshold_obj.min_success_rate:
                failures.append(f"Success rate {results['success_rate']:.1%} below threshold {threshold_obj.min_success_rate:.1%}")
            
            if results["p95_response_time_ms"] > threshold_obj.max_p95_response_time_ms:
                failures.append(f"P95 response time {results['p95_response_time_ms']:.0f}ms exceeds threshold {threshold_obj.max_p95_response_time_ms:.0f}ms")
            
            if results["throughput_rps"] < threshold_obj.min_throughput_rps:
                failures.append(f"Throughput {results['throughput_rps']:.1f} RPS below threshold {threshold_obj.min_throughput_rps:.1f} RPS")
            
            passed = len(failures) == 0
            
            # Update results file
            results["passed_thresholds"] = passed
            results["threshold_failures"] = failures
            
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            if passed:
                logger.info("All performance thresholds passed ✅")
            else:
                logger.error(f"Performance thresholds failed ❌")
                for failure in failures:
                    logger.error(f"  - {failure}")
                sys.exit(1)  # Fail CI pipeline
            
            return passed
            
        except Exception as e:
            logger.error(f"Error checking thresholds: {e}")
            sys.exit(1)
    
    def generate_html_report(self, results_file: str, output_file: str):
        """Generate HTML performance report."""
        try:
            with open(results_file, 'r') as f:
                results = json.load(f)
            
            html_template = '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>AI Load Testing Report - {{ environment }}</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 40px; }
                    .header { background: #f8f9fa; padding: 20px; border-radius: 8px; margin-bottom: 30px; }
                    .metric-card { background: white; border: 1px solid #dee2e6; border-radius: 8px; padding: 20px; margin: 10px 0; }
                    .success { border-left: 4px solid #28a745; }
                    .warning { border-left: 4px solid #ffc107; }
                    .danger { border-left: 4px solid #dc3545; }
                    .metric-value { font-size: 2em; font-weight: bold; color: #007bff; }
                    .metric-label { color: #6c757d; margin-bottom: 5px; }
                    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; }
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>AI Load Testing Report</h1>
                    <p><strong>Environment:</strong> {{ environment }}</p>
                    <p><strong>Timestamp:</strong> {{ timestamp }}</p>
                    <p><strong>Pipeline ID:</strong> {{ pipeline_id }}</p>
                    <p><strong>Duration:</strong> {{ duration_seconds }}s</p>
                </div>
                
                <div class="grid">
                    <div class="metric-card {{ 'success' if passed_thresholds else 'danger' }}">
                        <div class="metric-label">Overall Status</div>
                        <div class="metric-value">{{ 'PASSED' if passed_thresholds else 'FAILED' }}</div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-label">Total Requests</div>
                        <div class="metric-value">{{ total_requests | number }}</div>
                    </div>
                    
                    <div class="metric-card {{ 'success' if success_rate >= 0.95 else 'danger' }}">
                        <div class="metric-label">Success Rate</div>
                        <div class="metric-value">{{ (success_rate * 100) | round(1) }}%</div>
                    </div>
                    
                    <div class="metric-card {{ 'success' if avg_response_time_ms <= 2000 else 'warning' if avg_response_time_ms <= 5000 else 'danger' }}">
                        <div class="metric-label">Avg Response Time</div>
                        <div class="metric-value">{{ avg_response_time_ms | round(0) }}ms</div>
                    </div>
                    
                    <div class="metric-card {{ 'success' if p95_response_time_ms <= 5000 else 'danger' }}">
                        <div class="metric-label">P95 Response Time</div>
                        <div class="metric-value">{{ p95_response_time_ms | round(0) }}ms</div>
                    </div>
                    
                    <div class="metric-card">
                        <div class="metric-label">Throughput</div>
                        <div class="metric-value">{{ throughput_rps | round(1) }} RPS</div>
                    </div>
                    
                    <div class="metric-card {{ 'success' if bottlenecks_detected == 0 else 'warning' if bottlenecks_detected <= 3 else 'danger' }}">
                        <div class="metric-label">Bottlenecks Detected</div>
                        <div class="metric-value">{{ bottlenecks_detected }}</div>
                    </div>
                    
                    <div class="metric-card {{ 'success' if health_score >= 90 else 'warning' if health_score >= 70 else 'danger' }}">
                        <div class="metric-label">Health Score</div>
                        <div class="metric-value">{{ health_score | round(1) }}/100</div>
                    </div>
                </div>
                
                {% if not passed_thresholds and threshold_failures %}
                <div class="metric-card danger">
                    <h3>Threshold Failures</h3>
                    <ul>
                    {% for failure in threshold_failures %}
                        <li>{{ failure }}</li>
                    {% endfor %}
                    </ul>
                </div>
                {% endif %}
                
                <div class="metric-card">
                    <h3>Test Artifacts</h3>
                    <ul>
                    {% for artifact in test_artifacts %}
                        <li>{{ artifact }}</li>
                    {% endfor %}
                    </ul>
                </div>
            </body>
            </html>
            '''
            
            # Simple template rendering (could use Jinja2 for more complex cases)
            html_content = html_template
            for key, value in results.items():
                placeholder = f"{{{{ {key} }}}}"
                if isinstance(value, float):
                    if key.endswith('_ms') or key == 'health_score':
                        html_content = html_content.replace(placeholder, f"{value:.1f}")
                    elif key == 'success_rate':
                        html_content = html_content.replace(placeholder, f"{value:.1%}")
                    else:
                        html_content = html_content.replace(placeholder, f"{value:.2f}")
                else:
                    html_content = html_content.replace(placeholder, str(value))
            
            # Handle conditionals (simple implementation)
            if results.get("passed_thresholds", False):
                html_content = html_content.replace("{{ 'success' if passed_thresholds else 'danger' }}", "success")
                html_content = html_content.replace("{{ 'PASSED' if passed_thresholds else 'FAILED' }}", "PASSED")
            else:
                html_content = html_content.replace("{{ 'success' if passed_thresholds else 'danger' }}", "danger")
                html_content = html_content.replace("{{ 'PASSED' if passed_thresholds else 'FAILED' }}", "FAILED")
            
            # Handle success rate color
            if results.get("success_rate", 0) >= 0.95:
                html_content = html_content.replace("{{ 'success' if success_rate >= 0.95 else 'danger' }}", "success")
            else:
                html_content = html_content.replace("{{ 'success' if success_rate >= 0.95 else 'danger' }}", "danger")
            
            # Write HTML file
            with open(output_file, 'w') as f:
                f.write(html_content)
            
            logger.info(f"HTML report generated: {output_file}")
            
        except Exception as e:
            logger.error(f"Error generating HTML report: {e}")
    
    def send_notifications(self, results_file: str, channels: List[str], webhook_url: str = None):
        """Send test results notifications."""
        try:
            with open(results_file, 'r') as f:
                results = json.load(f)
            
            status = "PASSED" if results.get("passed_thresholds", False) else "FAILED"
            emoji = "✅" if results.get("passed_thresholds", False) else "❌"
            
            message = f"{emoji} AI Load Test {status}\n"
            message += f"Environment: {results.get('environment', 'unknown')}\n"
            message += f"Success Rate: {results.get('success_rate', 0):.1%}\n"
            message += f"Avg Response Time: {results.get('avg_response_time_ms', 0):.0f}ms\n"
            message += f"Throughput: {results.get('throughput_rps', 0):.1f} RPS\n"
            message += f"Health Score: {results.get('health_score', 0):.1f}/100\n"
            
            if not results.get("passed_thresholds", False):
                failures = results.get("threshold_failures", [])
                if failures:
                    message += "\\nFailures:\\n" + "\\n".join(f"• {f}" for f in failures)
            
            # Send to Slack
            if "slack" in channels and webhook_url:
                self._send_slack_notification(webhook_url, message, results)
            
            # Send email (if configured)
            if "email" in channels:
                self._send_email_notification(message, results)
            
            logger.info(f"Notifications sent to {', '.join(channels)}")
            
        except Exception as e:
            logger.error(f"Error sending notifications: {e}")
    
    def _send_slack_notification(self, webhook_url: str, message: str, results: Dict[str, Any]):
        """Send Slack notification."""
        try:
            payload = {
                "text": message,
                "attachments": [
                    {
                        "color": "good" if results.get("passed_thresholds", False) else "danger",
                        "fields": [
                            {"title": "Pipeline ID", "value": results.get("pipeline_id", "unknown"), "short": True},
                            {"title": "Duration", "value": f"{results.get('duration_seconds', 0)}s", "short": True},
                            {"title": "Total Requests", "value": str(results.get("total_requests", 0)), "short": True},
                            {"title": "Bottlenecks", "value": str(results.get("bottlenecks_detected", 0)), "short": True}
                        ]
                    }
                ]
            }
            
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            
        except Exception as e:
            logger.error(f"Error sending Slack notification: {e}")
    
    def _send_email_notification(self, message: str, results: Dict[str, Any]):
        """Send email notification (requires SMTP configuration)."""
        # This would require SMTP configuration - implement based on your email provider
        logger.info("Email notification would be sent here (SMTP configuration required)")
    
    def _store_test_results(self, results: TestResults, detailed_results: Dict[str, Any], 
                           git_commit: str, git_branch: str):
        """Store test results in database."""
        conn = sqlite3.connect(self.results_db)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO ci_test_runs (
                pipeline_id, environment, run_timestamp, duration_seconds,
                total_requests, success_rate, avg_response_time_ms, p95_response_time_ms,
                throughput_rps, bottlenecks_detected, health_score, passed_thresholds,
                git_commit_hash, git_branch, test_config, detailed_results
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            results.pipeline_id, results.environment, results.timestamp, results.duration_seconds,
            results.total_requests, results.success_rate, results.avg_response_time_ms,
            results.p95_response_time_ms, results.throughput_rps, results.bottlenecks_detected,
            results.health_score, results.passed_thresholds, git_commit, git_branch,
            json.dumps({"scenarios": detailed_results["test_metadata"].get("scenarios_run", [])}),
            json.dumps(detailed_results)
        ))
        
        # Store performance trends
        timestamp = datetime.now().isoformat()
        metrics = [
            ("avg_response_time_ms", results.avg_response_time_ms),
            ("p95_response_time_ms", results.p95_response_time_ms),
            ("success_rate", results.success_rate),
            ("throughput_rps", results.throughput_rps),
            ("health_score", results.health_score)
        ]
        
        for metric_name, metric_value in metrics:
            cursor.execute('''
                INSERT INTO performance_trends (
                    environment, metric_name, metric_value, timestamp, git_commit_hash
                ) VALUES (?, ?, ?, ?, ?)
            ''', (results.environment, metric_name, metric_value, timestamp, git_commit))
        
        conn.commit()
        conn.close()
    
    def _get_git_commit_hash(self) -> str:
        """Get current git commit hash."""
        try:
            result = subprocess.run(['git', 'rev-parse', 'HEAD'], 
                                  capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return "unknown"
    
    def _get_git_branch(self) -> str:
        """Get current git branch."""
        try:
            result = subprocess.run(['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
                                  capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return "unknown"
    
    def analyze_performance_trends(self, environment: str, days: int = 30) -> Dict[str, Any]:
        """Analyze performance trends over time."""
        conn = sqlite3.connect(self.results_db)
        cursor = conn.cursor()
        
        # Get recent test runs
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        cursor.execute('''
            SELECT run_timestamp, avg_response_time_ms, success_rate, throughput_rps, health_score
            FROM ci_test_runs
            WHERE environment = ? AND run_timestamp >= ?
            ORDER BY run_timestamp
        ''', (environment, cutoff_date))
        
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return {"error": "No data available for trend analysis"}
        
        # Calculate trends
        timestamps = [row[0] for row in rows]
        response_times = [row[1] for row in rows]
        success_rates = [row[2] for row in rows]
        throughputs = [row[3] for row in rows]
        health_scores = [row[4] for row in rows]
        
        # Calculate trend direction (simple linear regression slope)
        def calculate_trend(values):
            if len(values) < 2:
                return 0
            x = list(range(len(values)))
            n = len(values)
            x_mean = sum(x) / n
            y_mean = sum(values) / n
            slope = sum((x[i] - x_mean) * (values[i] - y_mean) for i in range(n)) / sum((x[i] - x_mean) ** 2 for i in range(n))
            return slope
        
        return {
            "analysis_period_days": days,
            "total_test_runs": len(rows),
            "trends": {
                "response_time": {
                    "current": response_times[-1] if response_times else 0,
                    "average": statistics.mean(response_times) if response_times else 0,
                    "trend_direction": "improving" if calculate_trend(response_times) < 0 else "degrading",
                    "trend_slope": calculate_trend(response_times)
                },
                "success_rate": {
                    "current": success_rates[-1] if success_rates else 0,
                    "average": statistics.mean(success_rates) if success_rates else 0,
                    "trend_direction": "improving" if calculate_trend(success_rates) > 0 else "degrading",
                    "trend_slope": calculate_trend(success_rates)
                },
                "throughput": {
                    "current": throughputs[-1] if throughputs else 0,
                    "average": statistics.mean(throughputs) if throughputs else 0,
                    "trend_direction": "improving" if calculate_trend(throughputs) > 0 else "degrading",
                    "trend_slope": calculate_trend(throughputs)
                },
                "health_score": {
                    "current": health_scores[-1] if health_scores else 0,
                    "average": statistics.mean(health_scores) if health_scores else 0,
                    "trend_direction": "improving" if calculate_trend(health_scores) > 0 else "degrading",
                    "trend_slope": calculate_trend(health_scores)
                }
            },
            "recent_test_runs": [
                {
                    "timestamp": timestamps[i],
                    "response_time_ms": response_times[i],
                    "success_rate": success_rates[i],
                    "throughput_rps": throughputs[i],
                    "health_score": health_scores[i]
                }
                for i in range(max(0, len(rows) - 10), len(rows))  # Last 10 runs
            ]
        }

def main():
    """Main function for CI/CD integration commands."""
    import argparse
    
    parser = argparse.ArgumentParser(description="CI/CD Integration for AI Load Testing")
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Setup command
    setup_parser = subparsers.add_parser('setup', help='Setup CI/CD integration')
    setup_parser.add_argument('--environment', required=True, help='Target environment')
    setup_parser.add_argument('--repo-path', help='Repository path')
    
    # Wait for readiness command
    wait_parser = subparsers.add_parser('wait-for-readiness', help='Wait for environment readiness')
    wait_parser.add_argument('--url', required=True, help='Environment URL')
    wait_parser.add_argument('--timeout', type=int, default=300, help='Timeout in seconds')
    
    # Run CI tests command
    run_parser = subparsers.add_parser('run-ci-tests', help='Run CI load tests')
    run_parser.add_argument('--environment', required=True, help='Environment name')
    run_parser.add_argument('--scenarios', required=True, help='Comma-separated scenario names')
    run_parser.add_argument('--duration', type=int, default=10, help='Test duration in minutes')
    run_parser.add_argument('--output-dir', required=True, help='Output directory')
    run_parser.add_argument('--artifacts-dir', required=True, help='Artifacts directory')
    
    # Check thresholds command
    threshold_parser = subparsers.add_parser('check-thresholds', help='Check performance thresholds')
    threshold_parser.add_argument('--results-file', required=True, help='Test results JSON file')
    threshold_parser.add_argument('--thresholds-file', required=True, help='Performance thresholds JSON file')
    
    # Generate report command
    report_parser = subparsers.add_parser('generate-report', help='Generate performance report')
    report_parser.add_argument('--results-file', required=True, help='Test results JSON file')
    report_parser.add_argument('--output', required=True, help='Output file path')
    report_parser.add_argument('--format', choices=['html', 'json'], default='html', help='Report format')
    
    # Send notifications command
    notify_parser = subparsers.add_parser('send-notifications', help='Send test notifications')
    notify_parser.add_argument('--results-file', required=True, help='Test results JSON file')
    notify_parser.add_argument('--channels', required=True, help='Comma-separated notification channels')
    notify_parser.add_argument('--webhook-url', help='Webhook URL for notifications')
    
    # Trend analysis command
    trend_parser = subparsers.add_parser('analyze-trends', help='Analyze performance trends')
    trend_parser.add_argument('--environment', required=True, help='Environment name')
    trend_parser.add_argument('--days', type=int, default=30, help='Analysis period in days')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    runner = CICDLoadTestRunner()
    
    if args.command == 'setup':
        # Setup CI/CD integration
        github_integration = GitHubActionsIntegration(args.repo_path)
        
        config = CIPipelineConfig(
            pipeline_name=f"ai-load-test-{args.environment}",
            target_environment=args.environment,
            load_test_scenarios=["light_load", "medium_load"],
            performance_thresholds={},
            notification_channels=["slack"]
        )
        
        workflow_file = github_integration.create_load_test_workflow(config)
        thresholds_file = github_integration.create_performance_thresholds_file(PerformanceThresholds())
        requirements_file = github_integration.create_requirements_file()
        
        print(f"CI/CD setup completed:")
        print(f"  Workflow: {workflow_file}")
        print(f"  Thresholds: {thresholds_file}")
        print(f"  Requirements: {requirements_file}")
    
    elif args.command == 'wait-for-readiness':
        if not runner.wait_for_environment_readiness(args.url, args.timeout):
            sys.exit(1)
    
    elif args.command == 'run-ci-tests':
        scenarios = [s.strip() for s in args.scenarios.split(',') if s.strip()]
        
        async def run_tests():
            results = await runner.run_ci_load_tests(
                args.environment, scenarios, args.duration,
                args.output_dir, args.artifacts_dir
            )
            print(f"Tests completed: {results.pipeline_id}")
        
        asyncio.run(run_tests())
    
    elif args.command == 'check-thresholds':
        runner.check_performance_thresholds(args.results_file, args.thresholds_file)
    
    elif args.command == 'generate-report':
        if args.format == 'html':
            runner.generate_html_report(args.results_file, args.output)
        else:
            # JSON format - just copy the results file
            shutil.copy(args.results_file, args.output)
    
    elif args.command == 'send-notifications':
        channels = [c.strip() for c in args.channels.split(',')]
        runner.send_notifications(args.results_file, channels, args.webhook_url)
    
    elif args.command == 'analyze-trends':
        trends = runner.analyze_performance_trends(args.environment, args.days)
        print(json.dumps(trends, indent=2))

if __name__ == "__main__":
    main()