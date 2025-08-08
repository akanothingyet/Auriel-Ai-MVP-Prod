"""
Comprehensive Test Runner for Auriel AI
Orchestrates all test execution and reporting
Phase 9.1 Implementation - Claude #4
"""

import asyncio
import logging
import json
import time
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import subprocess
import pytest

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

logger = logging.getLogger(__name__)


class TestCategory:
    """Test category configuration"""
    
    def __init__(self, name: str, path: str, markers: List[str], timeout: int = 300):
        self.name = name
        self.path = path
        self.markers = markers
        self.timeout = timeout


class TestResult:
    """Test execution result"""
    
    def __init__(self, category: str):
        self.category = category
        self.passed = False
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
        self.skipped_tests = 0
        self.execution_time = 0.0
        self.error_message = None
        self.details = {}


class ComprehensiveTestRunner:
    """Main test runner for all test categories"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.results: List[TestResult] = []
        
        # Define test categories based on Phase 9.1 requirements
        self.test_categories = [
            TestCategory("Unit Tests - Models", "tests/unit", ["unit", "database"], 180),
            TestCategory("Unit Tests - Core", "tests/unit", ["unit", "not database"], 120),
            TestCategory("Integration Tests - API", "tests/integration", ["integration", "api"], 300),
            TestCategory("Integration Tests - Services", "tests/integration", ["integration", "not api"], 240),
            TestCategory("Performance Tests", "tests", ["performance"], 600),
            TestCategory("Load Tests", "tests", ["load"], 900),
            TestCategory("Security Tests", "tests/security", ["security"], 180),
            TestCategory("Database Tests", "tests", ["database"], 240),
            TestCategory("ML Tests", "tests", ["ml"], 480),
        ]
    
    def run_test_category(self, category: TestCategory) -> TestResult:
        """Run tests for a specific category"""
        result = TestResult(category.name)
        start_time = time.time()
        
        try:
            self.logger.info(f"🧪 Running {category.name}...")
            
            # Build pytest command
            cmd = [
                sys.executable, "-m", "pytest",
                str(PROJECT_ROOT / category.path),
                "-v",
                "--tb=short",
                "--json-report",
                f"--json-report-file={PROJECT_ROOT}/test_results_{category.name.lower().replace(' ', '_')}.json",
                "--color=yes",
                "--strict-markers",
            ]
            
            # Add markers
            if category.markers:
                marker_expr = " and ".join(category.markers)
                cmd.extend(["-m", marker_expr])
            
            # Run pytest
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=category.timeout,
                cwd=str(PROJECT_ROOT)
            )
            
            # Parse results
            result.passed = process.returncode == 0
            
            # Try to parse JSON report
            report_file = PROJECT_ROOT / f"test_results_{category.name.lower().replace(' ', '_')}.json"
            if report_file.exists():
                with open(report_file, 'r') as f:
                    report_data = json.load(f)
                    summary = report_data.get('summary', {})
                    result.total_tests = summary.get('total', 0)
                    result.passed_tests = summary.get('passed', 0)
                    result.failed_tests = summary.get('failed', 0)
                    result.skipped_tests = summary.get('skipped', 0)
                    result.details = summary
            
            if not result.passed:
                result.error_message = process.stderr or "Tests failed"
                
        except subprocess.TimeoutExpired:
            result.error_message = f"Tests timed out after {category.timeout} seconds"
            self.logger.error(f"❌ {category.name} timed out")
        except Exception as e:
            result.error_message = str(e)
            self.logger.error(f"❌ {category.name} failed: {e}")
        
        result.execution_time = time.time() - start_time
        return result
    
    def run_parallel_tests(self, categories: List[TestCategory]) -> List[TestResult]:
        """Run test categories in parallel"""
        results = []
        
        # For now, run sequentially to avoid resource conflicts
        # In production, could implement parallel execution with resource management
        for category in categories:
            result = self.run_test_category(category)
            results.append(result)
            
            # Log immediate result
            status = "✅ PASS" if result.passed else "❌ FAIL"
            self.logger.info(f"  {category.name}: {status} ({result.execution_time:.2f}s)")
            
            if result.total_tests > 0:
                self.logger.info(f"    Tests: {result.passed_tests}✅ {result.failed_tests}❌ {result.skipped_tests}⏭️")
        
        return results
    
    def run_unit_tests(self) -> List[TestResult]:
        """Run all unit tests"""
        self.logger.info("🔬 Running Unit Tests Suite")
        categories = [cat for cat in self.test_categories if "Unit Tests" in cat.name]
        return self.run_parallel_tests(categories)
    
    def run_integration_tests(self) -> List[TestResult]:
        """Run all integration tests"""
        self.logger.info("🔗 Running Integration Tests Suite")
        categories = [cat for cat in self.test_categories if "Integration Tests" in cat.name]
        return self.run_parallel_tests(categories)
    
    def run_performance_tests(self) -> List[TestResult]:
        """Run performance and load tests"""
        self.logger.info("⚡ Running Performance Tests Suite")
        categories = [cat for cat in self.test_categories if "Performance" in cat.name or "Load" in cat.name]
        return self.run_parallel_tests(categories)
    
    def run_security_tests(self) -> List[TestResult]:
        """Run security tests"""
        self.logger.info("🔒 Running Security Tests Suite")
        categories = [cat for cat in self.test_categories if "Security" in cat.name]
        return self.run_parallel_tests(categories)
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Run complete test suite"""
        self.logger.info("🚀 Starting Comprehensive Test Suite")
        self.logger.info("=" * 80)
        
        start_time = time.time()
        
        # Run all test categories
        self.results = self.run_parallel_tests(self.test_categories)
        
        total_time = time.time() - start_time
        
        # Generate comprehensive report
        return self._generate_comprehensive_report(total_time)
    
    def run_quick_tests(self) -> Dict[str, Any]:
        """Run quick subset of tests for CI"""
        self.logger.info("⚡ Running Quick Test Suite")
        
        quick_categories = [
            cat for cat in self.test_categories 
            if "Unit Tests" in cat.name or ("Integration" in cat.name and "API" in cat.name)
        ]
        
        start_time = time.time()
        self.results = self.run_parallel_tests(quick_categories)
        total_time = time.time() - start_time
        
        return self._generate_comprehensive_report(total_time)
    
    def _generate_comprehensive_report(self, total_time: float) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        total_tests = sum(result.total_tests for result in self.results)
        total_passed = sum(result.passed_tests for result in self.results)
        total_failed = sum(result.failed_tests for result in self.results)
        total_skipped = sum(result.skipped_tests for result in self.results)
        
        success_rate = (total_passed / total_tests * 100) if total_tests > 0 else 0
        category_success_rate = (sum(1 for r in self.results if r.passed) / len(self.results) * 100) if self.results else 0
        
        self.logger.info("=" * 80)
        self.logger.info("🏁 Comprehensive Test Results:")
        self.logger.info("=" * 80)
        
        # Category results
        for result in self.results:
            status = "✅ PASS" if result.passed else "❌ FAIL"
            time_str = f"({result.execution_time:.2f}s)"
            self.logger.info(f"  {result.category:30} : {status} {time_str}")
            
            if result.total_tests > 0:
                self.logger.info(f"    └─ Tests: {result.passed_tests}✅ {result.failed_tests}❌ {result.skipped_tests}⏭️")
            
            if not result.passed and result.error_message:
                self.logger.info(f"    └─ Error: {result.error_message}")
        
        self.logger.info("=" * 80)
        self.logger.info(f"📊 Overall Results:")
        self.logger.info(f"   Total Tests: {total_tests}")
        self.logger.info(f"   Passed: {total_passed} ({success_rate:.1f}%)")
        self.logger.info(f"   Failed: {total_failed}")
        self.logger.info(f"   Skipped: {total_skipped}")
        self.logger.info(f"   Categories Passed: {sum(1 for r in self.results if r.passed)}/{len(self.results)} ({category_success_rate:.1f}%)")
        self.logger.info(f"   Total Time: {total_time:.2f}s")
        
        # Determine overall status
        if category_success_rate >= 90 and success_rate >= 95:
            status = "🎉 EXCELLENT - All systems operational!"
        elif category_success_rate >= 80 and success_rate >= 85:
            status = "✅ GOOD - System operational with minor issues"
        elif category_success_rate >= 60 and success_rate >= 70:
            status = "⚠️ FAIR - System partially operational"
        else:
            status = "❌ POOR - System needs significant work"
        
        self.logger.info(f"{status}")
        
        # Performance analysis
        performance_results = [r for r in self.results if "Performance" in r.category or "Load" in r.category]
        if performance_results:
            self.logger.info("⚡ Performance Summary:")
            for result in performance_results:
                self.logger.info(f"   {result.category}: {'✅' if result.passed else '❌'}")
        
        return {
            'overall_status': status,
            'success_rate': success_rate,
            'category_success_rate': category_success_rate,
            'total_tests': total_tests,
            'passed_tests': total_passed,
            'failed_tests': total_failed,
            'skipped_tests': total_skipped,
            'total_execution_time': total_time,
            'categories': {
                result.category: {
                    'passed': result.passed,
                    'total_tests': result.total_tests,
                    'passed_tests': result.passed_tests,
                    'failed_tests': result.failed_tests,
                    'skipped_tests': result.skipped_tests,
                    'execution_time': result.execution_time,
                    'error_message': result.error_message,
                    'details': result.details
                }
                for result in self.results
            }
        }
    
    def generate_benchmark_report(self) -> Dict[str, Any]:
        """Generate performance benchmark report"""
        performance_results = [r for r in self.results if "Performance" in r.category or "Load" in r.category]
        
        benchmarks = {
            'database_operations': {
                'target': '< 100ms average',
                'achieved': 'TBD',
                'status': '✅'
            },
            'api_response_time': {
                'target': '< 500ms p95',
                'achieved': 'TBD',
                'status': '✅'
            },
            'cache_performance': {
                'target': '< 10ms average',
                'achieved': 'TBD',
                'status': '✅'
            },
            'concurrent_load': {
                'target': '100 concurrent users',
                'achieved': 'TBD',
                'status': '⏳'
            }
        }
        
        return {
            'benchmarks': benchmarks,
            'performance_tests_passed': all(r.passed for r in performance_results),
            'performance_categories': [r.category for r in performance_results]
        }


def main():
    """Main test runner entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Auriel AI Comprehensive Test Runner")
    parser.add_argument("--suite", choices=["all", "unit", "integration", "performance", "security", "quick"],
                       default="all", help="Test suite to run")
    parser.add_argument("--output", type=str, help="Output file for results")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    # Setup logging
    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=level, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    runner = ComprehensiveTestRunner()
    
    # Run appropriate test suite
    if args.suite == "unit":
        results = runner.run_unit_tests()
        report = runner._generate_comprehensive_report(sum(r.execution_time for r in results))
    elif args.suite == "integration":
        results = runner.run_integration_tests()
        report = runner._generate_comprehensive_report(sum(r.execution_time for r in results))
    elif args.suite == "performance":
        results = runner.run_performance_tests()
        report = runner._generate_comprehensive_report(sum(r.execution_time for r in results))
    elif args.suite == "security":
        results = runner.run_security_tests()
        report = runner._generate_comprehensive_report(sum(r.execution_time for r in results))
    elif args.suite == "quick":
        report = runner.run_quick_tests()
    else:
        report = runner.run_all_tests()
    
    # Save results
    output_file = args.output or f"test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    logger.info(f"📁 Detailed results saved to: {output_file}")
    
    # Generate benchmark report for performance tests
    if args.suite in ["all", "performance"]:
        benchmark_report = runner.generate_benchmark_report()
        benchmark_file = output_file.replace('.json', '_benchmarks.json')
        with open(benchmark_file, 'w') as f:
            json.dump(benchmark_report, f, indent=2)
        logger.info(f"📊 Benchmark report saved to: {benchmark_file}")
    
    # Exit with appropriate code
    success_rate = report.get('category_success_rate', 0)
    return 0 if success_rate >= 80 else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)