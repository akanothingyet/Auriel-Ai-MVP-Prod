"""
AI Edge Case Testing Runner
Checkpoint 15.1.3: Build edge case testing for AI model failures and edge conditions

This runner executes comprehensive edge case testing for all AI models including:
- Model failure simulation and recovery testing
- Edge condition testing and boundary validation  
- Error handling and graceful degradation validation
- Extreme input testing and adversarial conditions
"""

import asyncio
import json
import sys
import time
from pathlib import Path
from datetime import datetime
from test_ai_edge_case_testing import AIEdgeCaseTestFramework

class EdgeCaseTestRunner:
    """
    Comprehensive test runner for AI edge case testing
    Orchestrates all edge case tests and generates detailed reports
    """
    
    def __init__(self):
        self.framework = AIEdgeCaseTestFramework()
        self.start_time = None
        self.end_time = None
        self.results = {}
        
    async def run_all_tests(self):
        """Run all edge case tests with comprehensive reporting"""
        print("=" * 80)
        print("🧪 AI EDGE CASE TESTING FRAMEWORK")
        print("Checkpoint 15.1.3: AI Model Failures and Edge Conditions")
        print("=" * 80)
        print()
        
        self.start_time = time.time()
        
        try:
            # Run comprehensive edge case tests
            print("🔬 Running comprehensive edge case testing suite...")
            self.results = await self.framework.run_comprehensive_edge_case_tests()
            
            self.end_time = time.time()
            
            # Generate comprehensive report
            await self._generate_report()
            
            # Print summary
            self._print_summary()
            
            return self.results
            
        except Exception as e:
            print(f"❌ Error during edge case testing: {e}")
            self.end_time = time.time()
            return {"error": str(e)}
    
    async def _generate_report(self):
        """Generate comprehensive test report"""
        report = {
            "test_session": {
                "timestamp": datetime.now().isoformat(),
                "duration_seconds": self.end_time - self.start_time,
                "framework_version": "1.0.0",
                "test_type": "AI Edge Case Testing"
            },
            "test_summary": self.results,
            "detailed_analysis": await self._analyze_results(),
            "recommendations": await self._generate_recommendations(),
            "edge_case_patterns": await self._identify_patterns()
        }
        
        # Save report
        report_path = Path("ai_edge_case_test_report.json")
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"📊 Detailed report saved to: {report_path}")
    
    async def _analyze_results(self) -> dict:
        """Analyze test results for patterns and insights"""
        if not self.results.get("test_results"):
            return {"error": "No test results to analyze"}
        
        test_results = self.results["test_results"]
        
        # Failure analysis
        failed_tests = [r for r in test_results if r["status"] == "failed"]
        error_tests = [r for r in test_results if r["status"] == "error"]
        
        # Recovery analysis
        recovery_successful = [r for r in test_results if r.get("recovery_successful")]
        failure_reproduced = [r for r in test_results if r.get("failure_reproduced")]
        
        # Performance analysis
        execution_times = [r["execution_time_ms"] for r in test_results if r.get("execution_time_ms")]
        avg_execution_time = sum(execution_times) / len(execution_times) if execution_times else 0
        
        return {
            "failure_analysis": {
                "total_failures": len(failed_tests),
                "total_errors": len(error_tests),
                "failure_rate": len(failed_tests) / len(test_results) if test_results else 0,
                "error_rate": len(error_tests) / len(test_results) if test_results else 0,
                "common_failure_reasons": self._extract_failure_reasons(failed_tests)
            },
            "recovery_analysis": {
                "successful_recoveries": len(recovery_successful),
                "recovery_rate": len(recovery_successful) / len(test_results) if test_results else 0,
                "failures_reproduced": len(failure_reproduced),
                "reproduction_rate": len(failure_reproduced) / len(test_results) if test_results else 0
            },
            "performance_analysis": {
                "average_execution_time_ms": avg_execution_time,
                "slowest_test_ms": max(execution_times) if execution_times else 0,
                "fastest_test_ms": min(execution_times) if execution_times else 0,
                "performance_variance": self._calculate_variance(execution_times)
            },
            "edge_case_coverage": {
                "model_failures_tested": len([r for r in test_results if "fail" in r.get("scenario_id", "")]),
                "boundary_conditions_tested": len([r for r in test_results if "boundary" in r.get("test_id", "")]),
                "resource_exhaustion_tested": len([r for r in test_results if "resource" in r.get("test_id", "")]),
                "timeout_scenarios_tested": len([r for r in test_results if "timeout" in r.get("test_id", "")])
            }
        }
    
    def _extract_failure_reasons(self, failed_tests: list) -> dict:
        """Extract common failure reasons from failed tests"""
        failure_reasons = {}
        for test in failed_tests:
            error_detail = test.get("error_details", "unknown")
            if error_detail:
                # Categorize failure reasons
                if "timeout" in error_detail.lower():
                    failure_reasons["timeout"] = failure_reasons.get("timeout", 0) + 1
                elif "memory" in error_detail.lower():
                    failure_reasons["memory"] = failure_reasons.get("memory", 0) + 1
                elif "gpu" in error_detail.lower():
                    failure_reasons["gpu"] = failure_reasons.get("gpu", 0) + 1
                elif "network" in error_detail.lower():
                    failure_reasons["network"] = failure_reasons.get("network", 0) + 1
                elif "validation" in error_detail.lower():
                    failure_reasons["validation"] = failure_reasons.get("validation", 0) + 1
                else:
                    failure_reasons["other"] = failure_reasons.get("other", 0) + 1
        return failure_reasons
    
    def _calculate_variance(self, values: list) -> float:
        """Calculate variance of execution times"""
        if not values:
            return 0
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance
    
    async def _generate_recommendations(self) -> dict:
        """Generate recommendations based on test results"""
        if not self.results.get("test_results"):
            return {"error": "No test results for recommendations"}
        
        recommendations = {
            "high_priority": [],
            "medium_priority": [],
            "low_priority": [],
            "optimization_opportunities": []
        }
        
        # Analyze failure patterns for recommendations
        success_rate = self.results.get("success_rate", 0)
        recovery_rate = self.results.get("recoveries_successful", 0) / self.results.get("total_tests", 1)
        
        # High priority recommendations
        if success_rate < 0.8:
            recommendations["high_priority"].append({
                "issue": "Low overall success rate",
                "recommendation": "Improve error handling and graceful degradation mechanisms",
                "priority_score": 10
            })
        
        if recovery_rate < 0.7:
            recommendations["high_priority"].append({
                "issue": "Poor recovery rate from failures",
                "recommendation": "Enhance recovery strategies and fallback mechanisms",
                "priority_score": 9
            })
        
        # Medium priority recommendations
        avg_time = self.results.get("average_execution_time_ms", 0)
        if avg_time > 5000:
            recommendations["medium_priority"].append({
                "issue": "High average execution time",
                "recommendation": "Optimize edge case handling performance",
                "priority_score": 6
            })
        
        # Low priority recommendations
        if self.results.get("errors", 0) > 0:
            recommendations["low_priority"].append({
                "issue": "Some tests resulted in errors",
                "recommendation": "Review and fix test framework edge cases",
                "priority_score": 3
            })
        
        # Optimization opportunities
        failure_repro_rate = self.results.get("failures_reproduced", 0) / self.results.get("total_tests", 1)
        if failure_repro_rate > 0.8:
            recommendations["optimization_opportunities"].append({
                "opportunity": "High failure reproduction rate",
                "suggestion": "Use failure scenarios for proactive system hardening",
                "impact": "high"
            })
        
        return recommendations
    
    async def _identify_patterns(self) -> dict:
        """Identify patterns in edge case test results"""
        if not self.results.get("test_results"):
            return {"error": "No test results for pattern analysis"}
        
        test_results = self.results["test_results"]
        
        patterns = {
            "failure_patterns": {},
            "recovery_patterns": {},
            "performance_patterns": {},
            "temporal_patterns": {}
        }
        
        # Analyze failure patterns
        for test in test_results:
            if test["status"] == "failed":
                test_type = test.get("test_id", "unknown")[:8]  # First 8 chars as pattern
                patterns["failure_patterns"][test_type] = patterns["failure_patterns"].get(test_type, 0) + 1
        
        # Analyze recovery patterns
        for test in test_results:
            if test.get("recovery_successful"):
                scenario_type = test.get("scenario_id", "unknown")[:8]
                patterns["recovery_patterns"][scenario_type] = patterns["recovery_patterns"].get(scenario_type, 0) + 1
        
        # Analyze performance patterns
        execution_times = [(r["test_id"][:8], r["execution_time_ms"]) for r in test_results if r.get("execution_time_ms")]
        for test_type, exec_time in execution_times:
            if test_type not in patterns["performance_patterns"]:
                patterns["performance_patterns"][test_type] = []
            patterns["performance_patterns"][test_type].append(exec_time)
        
        # Calculate averages for performance patterns
        for test_type, times in patterns["performance_patterns"].items():
            patterns["performance_patterns"][test_type] = {
                "average_ms": sum(times) / len(times),
                "min_ms": min(times),
                "max_ms": max(times),
                "count": len(times)
            }
        
        return patterns
    
    def _print_summary(self):
        """Print comprehensive test summary"""
        print()
        print("=" * 80)
        print("📋 EDGE CASE TESTING SUMMARY")
        print("=" * 80)
        
        if not self.results:
            print("❌ No results available")
            return
        
        # Basic statistics
        total_tests = self.results.get("total_tests", 0)
        passed = self.results.get("passed", 0)
        failed = self.results.get("failed", 0)
        errors = self.results.get("errors", 0)
        success_rate = self.results.get("success_rate", 0)
        
        print(f"📊 Test Statistics:")
        print(f"   Total Tests Run: {total_tests}")
        print(f"   ✅ Passed: {passed}")
        print(f"   ❌ Failed: {failed}")
        print(f"   ⚠️  Errors: {errors}")
        print(f"   📈 Success Rate: {success_rate:.1%}")
        print()
        
        # Edge case coverage
        edge_cases = self.results.get("edge_cases_tested", 0)
        edge_conditions = self.results.get("edge_conditions_tested", 0) 
        failure_scenarios = self.results.get("failure_scenarios_tested", 0)
        
        print(f"🔍 Edge Case Coverage:")
        print(f"   Edge Cases Tested: {edge_cases}")
        print(f"   Edge Conditions Tested: {edge_conditions}")
        print(f"   Failure Scenarios Tested: {failure_scenarios}")
        print()
        
        # Failure and recovery analysis
        failures_reproduced = self.results.get("failures_reproduced", 0)
        recoveries_successful = self.results.get("recoveries_successful", 0)
        
        print(f"🔄 Failure & Recovery Analysis:")
        print(f"   Failures Reproduced: {failures_reproduced}")
        print(f"   Successful Recoveries: {recoveries_successful}")
        if total_tests > 0:
            print(f"   Failure Reproduction Rate: {failures_reproduced/total_tests:.1%}")
            print(f"   Recovery Success Rate: {recoveries_successful/total_tests:.1%}")
        print()
        
        # Performance metrics
        avg_time = self.results.get("average_execution_time_ms", 0)
        total_duration = self.end_time - self.start_time if self.end_time and self.start_time else 0
        
        print(f"⏱️  Performance Metrics:")
        print(f"   Average Test Execution: {avg_time:.0f}ms")
        print(f"   Total Testing Duration: {total_duration:.1f}s")
        print()
        
        # Overall assessment
        print(f"🎯 Overall Assessment:")
        if success_rate >= 0.9:
            print("   🟢 EXCELLENT - AI edge case handling is robust")
        elif success_rate >= 0.8:
            print("   🟡 GOOD - AI edge case handling is adequate with room for improvement")
        elif success_rate >= 0.7:
            print("   🟠 FAIR - AI edge case handling needs attention")
        else:
            print("   🔴 POOR - AI edge case handling requires immediate improvement")
        
        print()
        print("=" * 80)
        print(f"✅ Edge case testing completed in {total_duration:.1f} seconds")
        print("📊 Detailed report saved to: ai_edge_case_test_report.json")
        print("=" * 80)

async def main():
    """Main entry point for edge case testing"""
    runner = EdgeCaseTestRunner()
    
    try:
        results = await runner.run_all_tests()
        
        # Exit with appropriate code
        if results.get("success_rate", 0) >= 0.8:
            sys.exit(0)  # Success
        else:
            sys.exit(1)  # Failure
            
    except KeyboardInterrupt:
        print("\n⏹️  Testing interrupted by user")
        sys.exit(2)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(3)

if __name__ == "__main__":
    asyncio.run(main())