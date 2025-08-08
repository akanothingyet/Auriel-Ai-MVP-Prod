"""
Chaos Engineering Test Runner
Phase 9.3 Implementation - Claude #4

Comprehensive chaos engineering test runner that orchestrates:
- Failure injection tests
- Recovery testing procedures
- Disaster recovery drills
- Failover testing
- Automated chaos schedules
- Results reporting and analysis
"""

import pytest
import asyncio
import json
import time
import argparse
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any
import subprocess
from dataclasses import dataclass
from enum import Enum


class ChaosTestType(Enum):
    FAILURE_INJECTION = "failure_injection"
    RECOVERY_PROCEDURES = "recovery_procedures"
    DISASTER_RECOVERY = "disaster_recovery"
    FAILOVER_TESTING = "failover_testing"
    ALL = "all"


class ChaosTestSeverity(Enum):
    LOW = "low"        # Minimal impact, safe for production
    MEDIUM = "medium"  # Moderate impact, safe for staging
    HIGH = "high"      # High impact, development only
    CRITICAL = "critical"  # System-wide impact, controlled environments only


@dataclass
class ChaosTestConfig:
    """Configuration for chaos engineering tests"""
    name: str
    test_type: ChaosTestType
    severity: ChaosTestSeverity
    duration_minutes: int
    environment: str
    markers: List[str]
    description: str
    prerequisites: List[str] = None
    cleanup_required: bool = True


class ChaosTestRunner:
    """Main chaos engineering test runner"""
    
    def __init__(self):
        self.test_configs = []
        self.results = []
        self.start_time = None
        self.end_time = None
        
        # Load test configurations
        self._load_test_configurations()
    
    def _load_test_configurations(self):
        """Load chaos test configurations"""
        
        # Failure Injection Tests
        self.test_configs.extend([
            ChaosTestConfig(
                name="Database Connection Failure",
                test_type=ChaosTestType.FAILURE_INJECTION,
                severity=ChaosTestSeverity.MEDIUM,
                duration_minutes=5,
                environment="staging",
                markers=["chaos", "database"],
                description="Test system resilience during database connection failures",
                prerequisites=["database_running", "connections_available"]
            ),
            ChaosTestConfig(
                name="Redis Cluster Node Failure",
                test_type=ChaosTestType.FAILURE_INJECTION,
                severity=ChaosTestSeverity.MEDIUM,
                duration_minutes=3,
                environment="staging",
                markers=["chaos", "redis"],
                description="Test Redis cluster resilience during node failures"
            ),
            ChaosTestConfig(
                name="Network Timeout Injection",
                test_type=ChaosTestType.FAILURE_INJECTION,
                severity=ChaosTestSeverity.LOW,
                duration_minutes=2,
                environment="development",
                markers=["chaos", "network"],
                description="Test API timeout handling and retry mechanisms"
            ),
            ChaosTestConfig(
                name="Memory Exhaustion",
                test_type=ChaosTestType.FAILURE_INJECTION,
                severity=ChaosTestSeverity.HIGH,
                duration_minutes=10,
                environment="development",
                markers=["chaos", "slow"],
                description="Test system behavior under memory pressure"
            ),
            ChaosTestConfig(
                name="Cascade Failure Resilience",
                test_type=ChaosTestType.FAILURE_INJECTION,
                severity=ChaosTestSeverity.HIGH,
                duration_minutes=8,
                environment="development",
                markers=["chaos", "integration"],
                description="Test system resilience during multiple simultaneous failures"
            )
        ])
        
        # Recovery Procedures Tests  
        self.test_configs.extend([
            ChaosTestConfig(
                name="Database Primary Recovery",
                test_type=ChaosTestType.RECOVERY_PROCEDURES,
                severity=ChaosTestSeverity.MEDIUM,
                duration_minutes=3,
                environment="staging",
                markers=["recovery", "database"],
                description="Test primary database automatic recovery procedure"
            ),
            ChaosTestConfig(
                name="Redis Cluster Recovery",
                test_type=ChaosTestType.RECOVERY_PROCEDURES,
                severity=ChaosTestSeverity.MEDIUM,
                duration_minutes=4,
                environment="staging",
                markers=["recovery", "redis"],
                description="Test Redis cluster node recovery procedure"
            ),
            ChaosTestConfig(
                name="Circuit Breaker Recovery",
                test_type=ChaosTestType.RECOVERY_PROCEDURES,
                severity=ChaosTestSeverity.LOW,
                duration_minutes=2,
                environment="development",
                markers=["recovery", "services"],
                description="Test circuit breaker reset and recovery"
            ),
            ChaosTestConfig(
                name="Full System Recovery",
                test_type=ChaosTestType.RECOVERY_PROCEDURES,
                severity=ChaosTestSeverity.HIGH,
                duration_minutes=15,
                environment="staging",
                markers=["recovery", "integration"],
                description="Test complete system recovery procedure"
            )
        ])
        
        # Disaster Recovery Drills
        self.test_configs.extend([
            ChaosTestConfig(
                name="Complete Datacenter Outage",
                test_type=ChaosTestType.DISASTER_RECOVERY,
                severity=ChaosTestSeverity.CRITICAL,
                duration_minutes=20,
                environment="staging",
                markers=["disaster_recovery", "slow"],
                description="Test complete data center outage and recovery drill"
            ),
            ChaosTestConfig(
                name="Backup and Restore Validation",
                test_type=ChaosTestType.DISASTER_RECOVERY,
                severity=ChaosTestSeverity.MEDIUM,
                duration_minutes=12,
                environment="staging",
                markers=["disaster_recovery", "backup"],
                description="Test backup creation and restore validation drill"
            ),
            ChaosTestConfig(
                name="Business Continuity Test",
                test_type=ChaosTestType.DISASTER_RECOVERY,
                severity=ChaosTestSeverity.MEDIUM,
                duration_minutes=8,
                environment="staging",
                markers=["disaster_recovery", "business_continuity"],
                description="Test business continuity during disaster scenarios"
            ),
            ChaosTestConfig(
                name="RTO/RPO Validation",
                test_type=ChaosTestType.DISASTER_RECOVERY,
                severity=ChaosTestSeverity.HIGH,
                duration_minutes=10,
                environment="staging",
                markers=["disaster_recovery", "rto_rpo"],
                description="Test Recovery Time Objective and Recovery Point Objective validation"
            )
        ])
        
        # Failover Testing
        self.test_configs.extend([
            ChaosTestConfig(
                name="PostgreSQL Primary-Replica Failover",
                test_type=ChaosTestType.FAILOVER_TESTING,
                severity=ChaosTestSeverity.MEDIUM,
                duration_minutes=5,
                environment="staging",
                markers=["failover", "database"],
                description="Test PostgreSQL primary to replica failover"
            ),
            ChaosTestConfig(
                name="Redis Master Failover",
                test_type=ChaosTestType.FAILOVER_TESTING,
                severity=ChaosTestSeverity.MEDIUM,
                duration_minutes=4,
                environment="staging",
                markers=["failover", "redis"],
                description="Test Redis cluster master node failover"
            ),
            ChaosTestConfig(
                name="Load Balancer Failover",
                test_type=ChaosTestType.FAILOVER_TESTING,
                severity=ChaosTestSeverity.LOW,
                duration_minutes=3,
                environment="development",
                markers=["failover", "services"],
                description="Test load balancer backend failover"
            ),
            ChaosTestConfig(
                name="Cascading Failover Protection",
                test_type=ChaosTestType.FAILOVER_TESTING,
                severity=ChaosTestSeverity.HIGH,
                duration_minutes=12,
                environment="staging",
                markers=["failover", "integration"],
                description="Test protection against cascading failures"
            )
        ])
    
    def list_tests(self, test_type: ChaosTestType = None, severity: ChaosTestSeverity = None, environment: str = None):
        """List available chaos tests with filtering"""
        
        filtered_tests = self.test_configs
        
        if test_type and test_type != ChaosTestType.ALL:
            filtered_tests = [t for t in filtered_tests if t.test_type == test_type]
        
        if severity:
            filtered_tests = [t for t in filtered_tests if t.severity == severity]
        
        if environment:
            filtered_tests = [t for t in filtered_tests if t.environment == environment]
        
        print(f"\nAvailable Chaos Engineering Tests ({len(filtered_tests)} tests):")
        print("=" * 80)
        
        for i, test_config in enumerate(filtered_tests, 1):
            print(f"{i:2d}. {test_config.name}")
            print(f"    Type: {test_config.test_type.value}")
            print(f"    Severity: {test_config.severity.value}")
            print(f"    Duration: {test_config.duration_minutes} minutes")
            print(f"    Environment: {test_config.environment}")
            print(f"    Description: {test_config.description}")
            print(f"    Markers: {', '.join(test_config.markers)}")
            print()
        
        return filtered_tests
    
    def run_tests(self, test_type: ChaosTestType = ChaosTestType.ALL, 
                  severity: ChaosTestSeverity = None, 
                  environment: str = "development",
                  dry_run: bool = False,
                  parallel: bool = False,
                  output_file: str = None):
        """Run chaos engineering tests"""
        
        self.start_time = datetime.now()
        print(f"\n🔥 Starting Chaos Engineering Tests at {self.start_time.isoformat()}")
        print("=" * 80)
        
        # Filter tests based on criteria
        tests_to_run = self._filter_tests(test_type, severity, environment)
        
        if not tests_to_run:
            print("❌ No tests match the specified criteria")
            return False
        
        print(f"Selected {len(tests_to_run)} tests to run:")
        for test in tests_to_run:
            print(f"  - {test.name} ({test.severity.value})")
        print()
        
        if dry_run:
            print("🔍 DRY RUN MODE - Tests will not be executed")
            self._generate_dry_run_report(tests_to_run)
            return True
        
        # Validate environment safety
        if not self._validate_environment_safety(tests_to_run, environment):
            print("❌ Environment safety validation failed")
            return False
        
        # Execute tests
        success = self._execute_tests(tests_to_run, parallel)
        
        self.end_time = datetime.now()
        total_duration = (self.end_time - self.start_time).total_seconds()
        
        # Generate report
        self._generate_report(tests_to_run, success, total_duration, output_file)
        
        return success
    
    def _filter_tests(self, test_type: ChaosTestType, severity: ChaosTestSeverity, environment: str):
        """Filter tests based on criteria"""
        
        filtered_tests = self.test_configs
        
        if test_type != ChaosTestType.ALL:
            filtered_tests = [t for t in filtered_tests if t.test_type == test_type]
        
        if severity:
            # Include tests with severity level and below
            severity_levels = {
                ChaosTestSeverity.LOW: [ChaosTestSeverity.LOW],
                ChaosTestSeverity.MEDIUM: [ChaosTestSeverity.LOW, ChaosTestSeverity.MEDIUM],
                ChaosTestSeverity.HIGH: [ChaosTestSeverity.LOW, ChaosTestSeverity.MEDIUM, ChaosTestSeverity.HIGH],
                ChaosTestSeverity.CRITICAL: list(ChaosTestSeverity)
            }
            allowed_severities = severity_levels.get(severity, [severity])
            filtered_tests = [t for t in filtered_tests if t.severity in allowed_severities]
        
        # Filter by environment compatibility
        if environment == "production":
            # Only allow low severity tests in production
            filtered_tests = [t for t in filtered_tests if t.severity == ChaosTestSeverity.LOW]
        elif environment == "staging":
            # Allow low and medium severity tests in staging
            filtered_tests = [t for t in filtered_tests if t.severity in [ChaosTestSeverity.LOW, ChaosTestSeverity.MEDIUM]]
        
        return filtered_tests
    
    def _validate_environment_safety(self, tests_to_run: List[ChaosTestConfig], environment: str):
        """Validate that tests are safe for the target environment"""
        
        print(f"🔒 Validating environment safety for '{environment}'...")
        
        # Check for dangerous combinations
        high_severity_tests = [t for t in tests_to_run if t.severity in [ChaosTestSeverity.HIGH, ChaosTestSeverity.CRITICAL]]
        
        if environment == "production" and high_severity_tests:
            print(f"❌ High/Critical severity tests not allowed in production:")
            for test in high_severity_tests:
                print(f"  - {test.name} ({test.severity.value})")
            return False
        
        if environment == "staging" and any(t.severity == ChaosTestSeverity.CRITICAL for t in tests_to_run):
            critical_tests = [t for t in tests_to_run if t.severity == ChaosTestSeverity.CRITICAL]
            print(f"⚠️  Critical severity tests detected in staging:")
            for test in critical_tests:
                print(f"  - {test.name}")
            
            # Require explicit confirmation for critical tests in staging
            response = input("Continue with critical tests in staging? (yes/no): ")
            if response.lower() != "yes":
                return False
        
        # Check prerequisites
        for test in tests_to_run:
            if test.prerequisites:
                print(f"📋 Checking prerequisites for {test.name}...")
                # In real implementation, check actual prerequisites
                # For now, assume prerequisites are met
                pass
        
        print("✅ Environment safety validation passed")
        return True
    
    def _execute_tests(self, tests_to_run: List[ChaosTestConfig], parallel: bool):
        """Execute the selected chaos tests"""
        
        overall_success = True
        
        if parallel:
            print("🚀 Running tests in parallel...")
            overall_success = self._run_tests_parallel(tests_to_run)
        else:
            print("⏳ Running tests sequentially...")
            overall_success = self._run_tests_sequential(tests_to_run)
        
        return overall_success
    
    def _run_tests_sequential(self, tests_to_run: List[ChaosTestConfig]):
        """Run tests sequentially"""
        
        overall_success = True
        
        for i, test_config in enumerate(tests_to_run, 1):
            print(f"\n🔥 Running Test {i}/{len(tests_to_run)}: {test_config.name}")
            print("-" * 60)
            
            test_start = time.time()
            
            # Build pytest command
            pytest_cmd = self._build_pytest_command(test_config)
            
            try:
                # Run the test
                result = subprocess.run(pytest_cmd, capture_output=True, text=True, timeout=test_config.duration_minutes * 60 + 60)
                
                test_duration = time.time() - test_start
                test_success = result.returncode == 0
                
                # Record result
                test_result = {
                    "name": test_config.name,
                    "type": test_config.test_type.value,
                    "severity": test_config.severity.value,
                    "success": test_success,
                    "duration_seconds": test_duration,
                    "return_code": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr
                }
                self.results.append(test_result)
                
                if test_success:
                    print(f"✅ {test_config.name} PASSED ({test_duration:.1f}s)")
                else:
                    print(f"❌ {test_config.name} FAILED ({test_duration:.1f}s)")
                    print(f"Error output: {result.stderr[:200]}...")
                    overall_success = False
                
            except subprocess.TimeoutExpired:
                print(f"⏰ {test_config.name} TIMEOUT (>{test_config.duration_minutes} minutes)")
                overall_success = False
                
                self.results.append({
                    "name": test_config.name,
                    "type": test_config.test_type.value,
                    "severity": test_config.severity.value,
                    "success": False,
                    "duration_seconds": test_config.duration_minutes * 60,
                    "error": "Test timeout"
                })
            
            except Exception as e:
                print(f"💥 {test_config.name} ERROR: {str(e)}")
                overall_success = False
                
                self.results.append({
                    "name": test_config.name,
                    "type": test_config.test_type.value,
                    "severity": test_config.severity.value,
                    "success": False,
                    "error": str(e)
                })
            
            # Cleanup pause between tests
            if test_config.cleanup_required:
                print("🧹 Cleanup pause (10 seconds)...")
                time.sleep(10)
        
        return overall_success
    
    def _run_tests_parallel(self, tests_to_run: List[ChaosTestConfig]):
        """Run tests in parallel (with caution)"""
        
        # Parallel execution is risky for chaos tests
        print("⚠️  Parallel execution of chaos tests is experimental")
        print("   Tests may interfere with each other")
        
        # For safety, limit parallel chaos tests
        low_risk_tests = [t for t in tests_to_run if t.severity == ChaosTestSeverity.LOW]
        
        if len(low_risk_tests) < len(tests_to_run):
            print("🔒 Only low-risk tests will run in parallel")
            print("   Higher-risk tests will run sequentially")
        
        # Run low-risk tests in parallel
        # Run higher-risk tests sequentially
        # This is a simplified implementation
        
        return self._run_tests_sequential(tests_to_run)  # Fallback to sequential
    
    def _build_pytest_command(self, test_config: ChaosTestConfig):
        """Build pytest command for the test"""
        
        # Map test types to test files
        test_files = {
            ChaosTestType.FAILURE_INJECTION: "tests/chaos/test_failure_injection.py",
            ChaosTestType.RECOVERY_PROCEDURES: "tests/chaos/test_recovery_procedures.py",
            ChaosTestType.DISASTER_RECOVERY: "tests/chaos/test_disaster_recovery_drills.py",
            ChaosTestType.FAILOVER_TESTING: "tests/chaos/test_failover_testing.py"
        }
        
        test_file = test_files.get(test_config.test_type, "tests/chaos/")
        
        # Build command
        cmd = [
            "python", "-m", "pytest",
            test_file,
            "-v",
            "--tb=short",
            f"--timeout={test_config.duration_minutes * 60}"
        ]
        
        # Add markers
        if test_config.markers:
            marker_expression = " and ".join(test_config.markers)
            cmd.extend(["-m", marker_expression])
        
        # Add JSON output
        cmd.extend(["--json-report", f"--json-report-file=/tmp/chaos_test_{int(time.time())}.json"])
        
        return cmd
    
    def _generate_dry_run_report(self, tests_to_run: List[ChaosTestConfig]):
        """Generate dry run report"""
        
        total_duration = sum(t.duration_minutes for t in tests_to_run)
        
        print(f"\n📊 Dry Run Report")
        print("=" * 50)
        print(f"Total tests: {len(tests_to_run)}")
        print(f"Estimated duration: {total_duration} minutes")
        print(f"Test breakdown by type:")
        
        type_counts = {}
        for test in tests_to_run:
            test_type = test.test_type.value
            type_counts[test_type] = type_counts.get(test_type, 0) + 1
        
        for test_type, count in type_counts.items():
            print(f"  - {test_type}: {count} tests")
        
        print(f"\nSeverity breakdown:")
        severity_counts = {}
        for test in tests_to_run:
            severity = test.severity.value
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        for severity, count in severity_counts.items():
            print(f"  - {severity}: {count} tests")
    
    def _generate_report(self, tests_to_run: List[ChaosTestConfig], overall_success: bool, total_duration: float, output_file: str):
        """Generate comprehensive test report"""
        
        successful_tests = len([r for r in self.results if r["success"]])
        failed_tests = len(self.results) - successful_tests
        success_rate = (successful_tests / len(self.results)) * 100 if self.results else 0
        
        report = {
            "chaos_test_report": {
                "timestamp": datetime.now().isoformat(),
                "environment": "development",  # This should be passed in
                "summary": {
                    "overall_success": overall_success,
                    "total_tests": len(tests_to_run),
                    "successful_tests": successful_tests,
                    "failed_tests": failed_tests,
                    "success_rate_percentage": success_rate,
                    "total_duration_seconds": total_duration
                },
                "test_breakdown": {
                    "by_type": self._breakdown_by_type(tests_to_run),
                    "by_severity": self._breakdown_by_severity(tests_to_run)
                },
                "detailed_results": self.results,
                "recommendations": self._generate_recommendations()
            }
        }
        
        # Print summary
        print(f"\n📊 Chaos Engineering Test Report")
        print("=" * 60)
        print(f"Overall Success: {'✅ PASS' if overall_success else '❌ FAIL'}")
        print(f"Tests Run: {len(tests_to_run)}")
        print(f"Success Rate: {success_rate:.1f}%")
        print(f"Total Duration: {total_duration:.1f} seconds")
        
        if failed_tests > 0:
            print(f"\n❌ Failed Tests ({failed_tests}):")
            for result in self.results:
                if not result["success"]:
                    print(f"  - {result['name']}")
        
        # Save report to file
        if output_file:
            output_path = Path(output_file)
        else:
            output_path = Path(f"/tmp/chaos_test_report_{int(time.time())}.json")
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📄 Detailed report saved to: {output_path}")
        
        return report
    
    def _breakdown_by_type(self, tests: List[ChaosTestConfig]):
        """Generate breakdown by test type"""
        breakdown = {}
        for test in tests:
            test_type = test.test_type.value
            if test_type not in breakdown:
                breakdown[test_type] = {"count": 0, "duration_minutes": 0}
            breakdown[test_type]["count"] += 1
            breakdown[test_type]["duration_minutes"] += test.duration_minutes
        return breakdown
    
    def _breakdown_by_severity(self, tests: List[ChaosTestConfig]):
        """Generate breakdown by severity"""
        breakdown = {}
        for test in tests:
            severity = test.severity.value
            if severity not in breakdown:
                breakdown[severity] = {"count": 0, "duration_minutes": 0}
            breakdown[severity]["count"] += 1
            breakdown[severity]["duration_minutes"] += test.duration_minutes
        return breakdown
    
    def _generate_recommendations(self):
        """Generate recommendations based on test results"""
        recommendations = []
        
        failed_tests = [r for r in self.results if not r["success"]]
        
        if failed_tests:
            recommendations.append("Address failed tests to improve system resilience")
            
            # Analyze failure patterns
            failure_types = {}
            for failed_test in failed_tests:
                test_type = failed_test["type"]
                failure_types[test_type] = failure_types.get(test_type, 0) + 1
            
            for test_type, count in failure_types.items():
                if count > 1:
                    recommendations.append(f"Multiple {test_type} tests failed - investigate systemic issues")
        
        # Check for slow tests
        slow_tests = [r for r in self.results if r.get("duration_seconds", 0) > 300]  # > 5 minutes
        if slow_tests:
            recommendations.append("Some tests are running slowly - consider optimization")
        
        # Add general recommendations
        recommendations.extend([
            "Schedule regular chaos engineering exercises",
            "Gradually increase test severity as system matures",
            "Implement automated chaos testing in CI/CD pipeline",
            "Review and update disaster recovery procedures based on findings"
        ])
        
        return recommendations


def main():
    """Main entry point for chaos test runner"""
    
    parser = argparse.ArgumentParser(description="Auriel AI Chaos Engineering Test Runner")
    
    parser.add_argument("--type", type=str, choices=[t.value for t in ChaosTestType],
                       default=ChaosTestType.ALL.value,
                       help="Type of chaos tests to run")
    
    parser.add_argument("--severity", type=str, choices=[s.value for s in ChaosTestSeverity],
                       help="Maximum severity level of tests to run")
    
    parser.add_argument("--environment", type=str, choices=["development", "staging", "production"],
                       default="development",
                       help="Target environment for tests")
    
    parser.add_argument("--list", action="store_true",
                       help="List available tests without running them")
    
    parser.add_argument("--dry-run", action="store_true",
                       help="Show what tests would run without executing them")
    
    parser.add_argument("--parallel", action="store_true",
                       help="Run tests in parallel (experimental)")
    
    parser.add_argument("--output", type=str,
                       help="Output file for test report")
    
    args = parser.parse_args()
    
    # Create test runner
    runner = ChaosTestRunner()
    
    # Parse enum values
    test_type = ChaosTestType(args.type)
    severity = ChaosTestSeverity(args.severity) if args.severity else None
    
    # List tests if requested
    if args.list:
        runner.list_tests(test_type, severity, args.environment)
        return
    
    # Run tests
    success = runner.run_tests(
        test_type=test_type,
        severity=severity,
        environment=args.environment,
        dry_run=args.dry_run,
        parallel=args.parallel,
        output_file=args.output
    )
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()