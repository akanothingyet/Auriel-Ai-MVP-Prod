#!/usr/bin/env python3
"""
Comprehensive Test Runner for AI Edge Functions
Checkpoint 15.1.1: Complete end-to-end testing framework integration

This script provides a unified interface for running all AI Edge Function tests
with comprehensive reporting, data generation, and orchestration capabilities.
"""

import asyncio
import argparse
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import json

# Add the tests directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from test_e2e_ai_edge_functions import AIEdgeFunctionTestFramework, run_basic_e2e_tests, run_full_e2e_test_suite
from test_orchestration_engine import TestOrchestrationEngine, run_all_validation_workflows
from test_data_generator import AIEdgeFunctionDataGenerator, generate_comprehensive_test_suite
from test_reporting_engine import TestReportingEngine, generate_report_from_results


class ComprehensiveTestRunner:
    """
    Main test runner that coordinates all testing components
    """
    
    def __init__(self, base_url: str = "http://localhost:54321/functions/v1", 
                 output_dir: str = "tests/results", auth_token: str = None):
        self.base_url = base_url
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.auth_token = auth_token
        
        # Initialize components
        self.test_framework = AIEdgeFunctionTestFramework(base_url, auth_token)
        self.orchestration_engine = TestOrchestrationEngine()
        self.data_generator = AIEdgeFunctionDataGenerator()
        self.reporting_engine = TestReportingEngine(str(self.output_dir))
        
        # Test results storage
        self.test_results: List[Dict[str, Any]] = []
        self.test_metadata: Dict[str, Any] = {}
    
    async def run_basic_tests(self, functions: List[str] = None) -> Dict[str, Any]:
        """Run basic functionality tests for specified functions"""
        print("🎯 Running Basic Functionality Tests...")
        
        functions = functions or list(self.test_framework.edge_functions.keys())
        
        results = await self.test_framework.run_comprehensive_test_suite(
            include_functions=functions
        )
        
        self.test_results.extend(results["results"])
        
        print(f"✅ Basic tests completed: {results['summary']['passed']} passed, "
              f"{results['summary']['failed']} failed")
        
        return results
    
    async def run_orchestrated_tests(self, workflow_ids: List[str] = None) -> Dict[str, Any]:
        """Run orchestrated test workflows"""
        print("🔄 Running Orchestrated Test Workflows...")
        
        if workflow_ids:
            jobs = await self.orchestration_engine.execute_parallel_workflows(workflow_ids)
        else:
            # Run all built-in workflows
            jobs = await run_all_validation_workflows()
        
        # Convert orchestration results to standard format
        orchestration_results = []
        for workflow_id, job in jobs.items():
            if hasattr(job, 'results') and job.results:
                for step_id, step_result in job.results.items():
                    if 'function_results' in step_result:
                        for func_result in step_result['function_results']:
                            orchestration_results.append({
                                'test_id': f"{workflow_id}_{step_id}_{func_result['function']}",
                                'scenario_id': f"{workflow_id}_{step_id}",
                                'function_name': func_result['function'],
                                'status': func_result['status'],
                                'execution_time_ms': func_result['execution_time_ms'],
                                'validation_results': func_result['validation_results'],
                                'timestamp': datetime.now().isoformat(),
                                'workflow_id': workflow_id,
                                'step_id': step_id
                            })
        
        self.test_results.extend(orchestration_results)
        
        completed_jobs = len([j for j in jobs.values() if hasattr(j, 'status') and j.status.value == 'completed'])
        print(f"✅ Orchestrated tests completed: {completed_jobs}/{len(jobs)} workflows successful")
        
        return {'jobs': jobs, 'results': orchestration_results}
    
    async def run_performance_tests(self, functions: List[str] = None) -> Dict[str, Any]:
        """Run performance and load tests"""
        print("📊 Running Performance and Load Tests...")
        
        functions = functions or ["predict-viral-score", "recognize-patterns", "moderate-content"]
        performance_results = []
        
        for function_name in functions:
            print(f"  📈 Testing {function_name} performance...")
            
            # Generate performance test data
            test_datasets = self.data_generator.generate_dataset(
                function_name, 
                self.data_generator.DataGenerationConfig(
                    complexity=self.data_generator.DataComplexity.STANDARD,
                    data_type=self.data_generator.TestDataType.PERFORMANCE
                ),
                count=5  # Run 5 performance tests per function
            )
            
            for dataset in test_datasets:
                result = await self.test_framework.execute_single_test(
                    function_name, 
                    dataset.data,
                    f"perf_{dataset.dataset_id}"
                )
                
                performance_results.append({
                    'test_id': result.test_id,
                    'scenario_id': result.scenario_id,
                    'function_name': result.function_name,
                    'status': result.status,
                    'execution_time_ms': result.execution_time_ms,
                    'validation_results': result.validation_results,
                    'error_message': result.error_message,
                    'timestamp': result.timestamp,
                    'test_type': 'performance'
                })
        
        self.test_results.extend(performance_results)
        
        passed_tests = len([r for r in performance_results if r['status'] == 'passed'])
        print(f"✅ Performance tests completed: {passed_tests}/{len(performance_results)} passed")
        
        return {'results': performance_results}
    
    async def run_edge_case_tests(self, functions: List[str] = None) -> Dict[str, Any]:
        """Run edge case and error condition tests"""
        print("🎲 Running Edge Case and Error Condition Tests...")
        
        functions = functions or list(self.test_framework.edge_functions.keys())
        edge_case_results = []
        
        for function_name in functions:
            print(f"  🔍 Testing {function_name} edge cases...")
            
            # Generate edge case test data
            test_datasets = self.data_generator.generate_dataset(
                function_name,
                self.data_generator.DataGenerationConfig(
                    complexity=self.data_generator.DataComplexity.MINIMAL,
                    data_type=self.data_generator.TestDataType.EDGE_CASE
                ),
                count=3  # Run 3 edge case tests per function
            )
            
            for dataset in test_datasets:
                result = await self.test_framework.execute_single_test(
                    function_name,
                    dataset.data,
                    f"edge_{dataset.dataset_id}"
                )
                
                edge_case_results.append({
                    'test_id': result.test_id,
                    'scenario_id': result.scenario_id,
                    'function_name': result.function_name,
                    'status': result.status,
                    'execution_time_ms': result.execution_time_ms,
                    'validation_results': result.validation_results,
                    'error_message': result.error_message,
                    'timestamp': result.timestamp,
                    'test_type': 'edge_case'
                })
        
        self.test_results.extend(edge_case_results)
        
        # Edge case tests are expected to have some failures
        completed_tests = len([r for r in edge_case_results if r['status'] in ['passed', 'failed']])
        print(f"✅ Edge case tests completed: {completed_tests}/{len(edge_case_results)} executed successfully")
        
        return {'results': edge_case_results}
    
    def generate_comprehensive_report(self) -> str:
        """Generate comprehensive test report"""
        print("📄 Generating Comprehensive Test Report...")
        
        # Add test metadata
        self.test_metadata = {
            'suite_name': 'Comprehensive AI Edge Functions Test Suite',
            'environment': {
                'base_url': self.base_url,
                'test_framework_version': '1.0.0',
                'execution_timestamp': datetime.now().isoformat(),
                'total_tests_executed': len(self.test_results),
                'test_types': list(set(r.get('test_type', 'functional') for r in self.test_results))
            }
        }
        
        # Generate report
        report_path = generate_report_from_results(
            self.test_results,
            str(self.output_dir),
            include_visualizations=True
        )
        
        return report_path
    
    def save_test_results(self) -> str:
        """Save raw test results to JSON file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = self.output_dir / f"comprehensive_test_results_{timestamp}.json"
        
        output_data = {
            'metadata': self.test_metadata,
            'results': self.test_results,
            'summary': {
                'total_tests': len(self.test_results),
                'passed_tests': len([r for r in self.test_results if r['status'] == 'passed']),
                'failed_tests': len([r for r in self.test_results if r['status'] == 'failed']),
                'error_tests': len([r for r in self.test_results if r['status'] == 'error']),
                'timeout_tests': len([r for r in self.test_results if r['status'] == 'timeout']),
                'functions_tested': len(set(r['function_name'] for r in self.test_results)),
                'test_types': list(set(r.get('test_type', 'functional') for r in self.test_results))
            }
        }
        
        with open(results_file, 'w') as f:
            json.dump(output_data, f, indent=2, default=str)
        
        print(f"💾 Test results saved: {results_file}")
        return str(results_file)
    
    async def run_all_tests(self, test_types: List[str] = None) -> Dict[str, Any]:
        """Run all test types"""
        test_types = test_types or ['basic', 'orchestrated', 'performance', 'edge_case']
        
        print(f"🚀 Starting Comprehensive AI Edge Functions Test Suite")
        print(f"📋 Test types: {', '.join(test_types)}")
        print(f"🌐 Target URL: {self.base_url}")
        print(f"📁 Output directory: {self.output_dir}")
        print("=" * 80)
        
        start_time = datetime.now()
        results_summary = {}
        
        try:
            # Run basic tests
            if 'basic' in test_types:
                basic_results = await self.run_basic_tests()
                results_summary['basic'] = basic_results['summary']
            
            # Run orchestrated tests  
            if 'orchestrated' in test_types:
                orchestrated_results = await self.run_orchestrated_tests()
                results_summary['orchestrated'] = {
                    'workflows_executed': len(orchestrated_results['jobs']),
                    'tests_executed': len(orchestrated_results['results'])
                }
            
            # Run performance tests
            if 'performance' in test_types:
                performance_results = await self.run_performance_tests()
                results_summary['performance'] = {
                    'tests_executed': len(performance_results['results'])
                }
            
            # Run edge case tests
            if 'edge_case' in test_types:
                edge_case_results = await self.run_edge_case_tests()
                results_summary['edge_case'] = {
                    'tests_executed': len(edge_case_results['results'])
                }
            
            # Generate reports
            results_file = self.save_test_results()
            report_file = self.generate_comprehensive_report()
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            print("=" * 80)
            print(f"🏁 Test Suite Completed in {duration:.1f} seconds")
            print(f"📊 Total tests executed: {len(self.test_results)}")
            print(f"📄 Report generated: {report_file}")
            print(f"💾 Results saved: {results_file}")
            
            return {
                'success': True,
                'duration_seconds': duration,
                'total_tests': len(self.test_results),
                'results_summary': results_summary,
                'report_file': report_file,
                'results_file': results_file
            }
            
        except Exception as e:
            print(f"❌ Test suite failed: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'duration_seconds': (datetime.now() - start_time).total_seconds()
            }


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Comprehensive AI Edge Functions Test Runner')
    
    parser.add_argument('--base-url', default='http://localhost:54321/functions/v1',
                       help='Base URL for Edge Functions (default: http://localhost:54321/functions/v1)')
    parser.add_argument('--output-dir', default='tests/results',
                       help='Output directory for test results (default: tests/results)')
    parser.add_argument('--auth-token', 
                       help='Authentication token for Edge Functions')
    parser.add_argument('--test-types', nargs='+', 
                       choices=['basic', 'orchestrated', 'performance', 'edge_case', 'all'],
                       default=['all'],
                       help='Types of tests to run (default: all)')
    parser.add_argument('--functions', nargs='+',
                       help='Specific functions to test (default: all)')
    parser.add_argument('--workflows', nargs='+',
                       help='Specific workflows to run for orchestrated tests')
    
    args = parser.parse_args()
    
    # Handle 'all' test types
    if 'all' in args.test_types:
        args.test_types = ['basic', 'orchestrated', 'performance', 'edge_case']
    
    # Initialize test runner
    runner = ComprehensiveTestRunner(
        base_url=args.base_url,
        output_dir=args.output_dir,
        auth_token=args.auth_token
    )
    
    # Run tests
    if args.functions or args.workflows:
        # Run specific tests
        if args.functions and 'basic' in args.test_types:
            await runner.run_basic_tests(args.functions)
        if args.workflows and 'orchestrated' in args.test_types:
            await runner.run_orchestrated_tests(args.workflows)
        if args.functions and 'performance' in args.test_types:
            await runner.run_performance_tests(args.functions)
        if args.functions and 'edge_case' in args.test_types:
            await runner.run_edge_case_tests(args.functions)
        
        # Generate reports
        runner.save_test_results()
        runner.generate_comprehensive_report()
    else:
        # Run full test suite
        results = await runner.run_all_tests(args.test_types)
        
        # Exit with appropriate code
        if results['success']:
            print("✅ All tests completed successfully")
            sys.exit(0)
        else:
            print("❌ Test suite failed")
            sys.exit(1)


# Utility functions for different test scenarios
async def quick_health_check():
    """Quick health check for all Edge Functions"""
    runner = ComprehensiveTestRunner()
    results = await runner.run_basic_tests()
    
    passed = results['summary']['passed']
    total = results['summary']['total_tests']
    
    print(f"🏥 Health Check Results: {passed}/{total} functions healthy")
    return passed == total

async def performance_benchmark():
    """Performance benchmark for critical functions"""
    runner = ComprehensiveTestRunner()
    critical_functions = ['predict-viral-score', 'recognize-patterns', 'moderate-content']
    
    await runner.run_performance_tests(critical_functions)
    report = runner.generate_comprehensive_report()
    
    print(f"📊 Performance benchmark completed: {report}")
    return report

async def production_readiness_check():
    """Complete production readiness assessment"""
    runner = ComprehensiveTestRunner()
    results = await runner.run_all_tests()
    
    # Determine production readiness
    success_rate = (results['total_tests'] - len([r for r in runner.test_results if r['status'] in ['failed', 'error']])) / results['total_tests'] * 100
    
    if success_rate >= 95:
        print("✅ PRODUCTION READY: All tests passed with excellent success rate")
        return "READY"
    elif success_rate >= 85:
        print("⚠️ CONDITIONALLY READY: Good success rate, minor issues to address")
        return "CONDITIONAL"
    else:
        print("❌ NOT READY: Significant issues require resolution")
        return "NOT_READY"


if __name__ == "__main__":
    # Check if running as script or being imported
    import sys
    
    if len(sys.argv) > 1:
        # Running with command line arguments
        asyncio.run(main())
    else:
        # Interactive mode - show available options
        print("🤖 AI Edge Functions Comprehensive Test Runner")
        print("=" * 50)
        print("Available test scenarios:")
        print("1. Quick Health Check: python run_comprehensive_tests.py --test-types basic")
        print("2. Performance Benchmark: python run_comprehensive_tests.py --test-types performance")
        print("3. Full Test Suite: python run_comprehensive_tests.py --test-types all")
        print("4. Specific Functions: python run_comprehensive_tests.py --functions predict-viral-score recognize-patterns")
        print("5. Help: python run_comprehensive_tests.py --help")
        print("")
        print("For production readiness check, run:")
        print("python -c \"import asyncio; from run_comprehensive_tests import production_readiness_check; asyncio.run(production_readiness_check())\"")