#!/usr/bin/env python3
"""
Visual Learning Test Suite Runner
=================================

Comprehensive test runner for the Visual Learning System with support for
different test categories, platforms, and reporting options.
"""

import sys
import os
import argparse
import time
import json
import unittest
import platform
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Import test modules
from test_visual_learning_system import TestSuiteRunner
from test_cross_platform_visual_learning import CrossPlatformTestRunner


class VisualLearningTestRunner:
    """Main test runner for Visual Learning System."""
    
    def __init__(self):
        """Initialize test runner."""
        self.start_time = None
        self.test_results = {}
        self.platform_info = self._get_platform_info()
        
    def _get_platform_info(self):
        """Get platform information."""
        return {
            'system': platform.system(),
            'release': platform.release(),
            'version': platform.version(),
            'machine': platform.machine(),
            'processor': platform.processor(),
            'python_version': sys.version.split()[0],
            'architecture': platform.architecture()[0]
        }
    
    def run_unit_tests(self, verbose=True):
        """Run unit tests."""
        print(f"\n{'='*60}")
        print("RUNNING UNIT TESTS")
        print(f"{'='*60}")
        
        runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
        suite = TestSuiteRunner.run_unit_tests()
        result = runner.run(suite)
        
        self.test_results['unit_tests'] = {
            'tests_run': result.testsRun,
            'failures': len(result.failures),
            'errors': len(result.errors),
            'success_rate': ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100) if result.testsRun > 0 else 0
        }
        
        return len(result.failures) == 0 and len(result.errors) == 0
    
    def run_integration_tests(self, verbose=True):
        """Run integration tests."""
        print(f"\n{'='*60}")
        print("RUNNING INTEGRATION TESTS")
        print(f"{'='*60}")
        
        runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
        suite = TestSuiteRunner.run_integration_tests()
        result = runner.run(suite)
        
        self.test_results['integration_tests'] = {
            'tests_run': result.testsRun,
            'failures': len(result.failures),
            'errors': len(result.errors),
            'success_rate': ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100) if result.testsRun > 0 else 0
        }
        
        return len(result.failures) == 0 and len(result.errors) == 0
    
    def run_cross_platform_tests(self, verbose=True):
        """Run cross-platform tests."""
        print(f"\n{'='*60}")
        print("RUNNING CROSS-PLATFORM TESTS")
        print(f"{'='*60}")
        
        success = CrossPlatformTestRunner.run_cross_platform_tests()
        
        # Note: CrossPlatformTestRunner doesn't return detailed results
        # This is a simplified tracking
        self.test_results['cross_platform_tests'] = {
            'success': success
        }
        
        return success
    
    def run_performance_tests(self, verbose=True):
        """Run performance tests."""
        print(f"\n{'='*60}")
        print("RUNNING PERFORMANCE TESTS")
        print(f"{'='*60}")
        
        runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
        suite = TestSuiteRunner.run_cross_platform_tests()
        result = runner.run(suite)
        
        self.test_results['performance_tests'] = {
            'tests_run': result.testsRun,
            'failures': len(result.failures),
            'errors': len(result.errors),
            'success_rate': ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100) if result.testsRun > 0 else 0
        }
        
        return len(result.failures) == 0 and len(result.errors) == 0
    
    def run_all_tests(self, verbose=True):
        """Run complete test suite."""
        self.start_time = time.time()
        
        print(f"{'='*80}")
        print(f"VISUAL LEARNING SYSTEM - COMPREHENSIVE TEST SUITE")
        print(f"{'='*80}")
        print(f"Platform: {self.platform_info['system']} {self.platform_info['release']}")
        print(f"Architecture: {self.platform_info['architecture']}")
        print(f"Python: {self.platform_info['python_version']}")
        print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*80}")
        
        # Run all test categories
        results = {
            'unit_tests': self.run_unit_tests(verbose),
            'integration_tests': self.run_integration_tests(verbose),
            'cross_platform_tests': self.run_cross_platform_tests(verbose),
            'performance_tests': self.run_performance_tests(verbose)
        }
        
        # Generate final report
        self._generate_final_report(results)
        
        # Return overall success
        return all(results.values())
    
    def run_quick_tests(self, verbose=True):
        """Run quick test suite (unit + basic integration)."""
        self.start_time = time.time()
        
        print(f"{'='*60}")
        print(f"VISUAL LEARNING SYSTEM - QUICK TEST SUITE")
        print(f"{'='*60}")
        
        results = {
            'unit_tests': self.run_unit_tests(verbose),
            'integration_tests': self.run_integration_tests(verbose)
        }
        
        self._generate_final_report(results, quick=True)
        
        return all(results.values())
    
    def _generate_final_report(self, results, quick=False):
        """Generate final test report."""
        end_time = time.time()
        total_time = end_time - self.start_time if self.start_time else 0
        
        print(f"\n{'='*80}")
        print(f"FINAL TEST REPORT")
        print(f"{'='*80}")
        print(f"Test Suite: {'Quick' if quick else 'Comprehensive'}")
        print(f"Platform: {self.platform_info['system']} {self.platform_info['release']}")
        print(f"Total Time: {total_time:.2f} seconds")
        print(f"{'='*80}")
        
        # Test category results
        total_passed = 0
        total_failed = 0
        
        for category, success in results.items():
            status = "✅ PASSED" if success else "❌ FAILED"
            print(f"{category.replace('_', ' ').title()}: {status}")
            
            if success:
                total_passed += 1
            else:
                total_failed += 1
                
            # Add detailed results if available
            if category in self.test_results:
                details = self.test_results[category]
                if 'tests_run' in details:
                    print(f"  Tests Run: {details['tests_run']}")
                    print(f"  Failures: {details['failures']}")
                    print(f"  Errors: {details['errors']}")
                    print(f"  Success Rate: {details['success_rate']:.1f}%")
        
        print(f"{'='*80}")
        overall_success = total_failed == 0
        overall_status = "✅ ALL TESTS PASSED" if overall_success else f"❌ {total_failed} TEST CATEGORIES FAILED"
        print(f"OVERALL RESULT: {overall_status}")
        print(f"Categories Passed: {total_passed}/{total_passed + total_failed}")
        print(f"{'='*80}")
        
        # Save detailed report
        self._save_test_report(results, total_time, overall_success)
        
        return overall_success
    
    def _save_test_report(self, results, total_time, overall_success):
        """Save detailed test report to file."""
        report = {
            'timestamp': datetime.now().isoformat(),
            'platform': self.platform_info,
            'total_time_seconds': total_time,
            'overall_success': overall_success,
            'results': results,
            'detailed_results': self.test_results
        }
        
        # Create reports directory
        reports_dir = Path(__file__).parent / "reports"
        reports_dir.mkdir(exist_ok=True)
        
        # Generate report filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = reports_dir / f"visual_learning_test_report_{timestamp}.json"
        
        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"Detailed report saved to: {report_file}")
        except Exception as e:
            print(f"Warning: Could not save report to file: {e}")


def main():
    """Main entry point for test runner."""
    parser = argparse.ArgumentParser(
        description="Visual Learning System Test Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_visual_learning_tests.py --all           # Run all tests
  python run_visual_learning_tests.py --quick         # Run quick test suite
  python run_visual_learning_tests.py --unit          # Run unit tests only
  python run_visual_learning_tests.py --integration   # Run integration tests only
  python run_visual_learning_tests.py --cross-platform # Run cross-platform tests only
  python run_visual_learning_tests.py --performance   # Run performance tests only
        """
    )
    
    # Test suite options
    parser.add_argument('--all', action='store_true',
                       help='Run complete test suite (default)')
    parser.add_argument('--quick', action='store_true',
                       help='Run quick test suite (unit + integration)')
    parser.add_argument('--unit', action='store_true',
                       help='Run unit tests only')
    parser.add_argument('--integration', action='store_true',
                       help='Run integration tests only')
    parser.add_argument('--cross-platform', action='store_true',
                       help='Run cross-platform tests only')
    parser.add_argument('--performance', action='store_true',
                       help='Run performance tests only')
    
    # Output options
    parser.add_argument('--quiet', '-q', action='store_true',
                       help='Reduce output verbosity')
    parser.add_argument('--report-only', action='store_true',
                       help='Generate report without running tests')
    
    args = parser.parse_args()
    
    # Initialize test runner
    runner = VisualLearningTestRunner()
    verbose = not args.quiet
    
    # Determine which tests to run
    if args.unit:
        success = runner.run_unit_tests(verbose)
    elif args.integration:
        success = runner.run_integration_tests(verbose)
    elif args.cross_platform:
        success = runner.run_cross_platform_tests(verbose)
    elif args.performance:
        success = runner.run_performance_tests(verbose)
    elif args.quick:
        success = runner.run_quick_tests(verbose)
    else:
        # Default: run all tests
        success = runner.run_all_tests(verbose)
    
    # Exit with appropriate code
    if success:
        print("\n🎉 All requested tests completed successfully!")
        sys.exit(0)
    else:
        print("\n💥 Some tests failed. Please review the output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()