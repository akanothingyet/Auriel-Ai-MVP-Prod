"""
AI Performance Benchmarking Runner
Checkpoint 15.1.4: Create performance benchmarking for all AI operations

This runner executes comprehensive performance benchmarking including:
- Baseline performance measurement framework
- Performance regression testing capabilities
- Performance comparison and trend analysis
- Automated performance validation and alerting
"""

import asyncio
import json
import sys
import time
from pathlib import Path
from datetime import datetime
from test_ai_performance_benchmarking import AIPerformanceBenchmarkFramework

class PerformanceBenchmarkRunner:
    """
    Comprehensive runner for AI performance benchmarking
    Orchestrates all performance tests and generates detailed analysis
    """
    
    def __init__(self):
        self.framework = AIPerformanceBenchmarkFramework()
        self.start_time = None
        self.end_time = None
        self.results = {}
        
    async def run_all_benchmarks(self):
        """Run all performance benchmarks with comprehensive analysis"""
        print("=" * 80)
        print("🚀 AI PERFORMANCE BENCHMARKING FRAMEWORK")
        print("Checkpoint 15.1.4: Performance Benchmarking for All AI Operations")
        print("=" * 80)
        print()
        
        self.start_time = time.time()
        
        try:
            # Run comprehensive performance benchmarking
            print("📊 Running comprehensive performance benchmarking suite...")
            self.results = await self.framework.run_comprehensive_benchmarks()
            
            self.end_time = time.time()
            
            # Generate comprehensive report
            await self._generate_report()
            
            # Print summary
            self._print_summary()
            
            return self.results
            
        except Exception as e:
            print(f"❌ Error during performance benchmarking: {e}")
            self.end_time = time.time()
            return {"error": str(e)}
    
    async def _generate_report(self):
        """Generate comprehensive performance report"""
        report = {
            "benchmark_session": {
                "timestamp": datetime.now().isoformat(),
                "duration_seconds": self.end_time - self.start_time,
                "framework_version": "1.0.0",
                "test_type": "AI Performance Benchmarking"
            },
            "benchmark_summary": self.results,
            "performance_analysis": await self._analyze_performance(),
            "optimization_recommendations": await self._generate_optimization_plan(),
            "alerting_analysis": await self._check_performance_alerts()
        }
        
        # Save report
        report_path = Path("ai_performance_benchmark_report.json")
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"📊 Detailed report saved to: {report_path}")
    
    async def _analyze_performance(self) -> dict:
        """Analyze performance benchmark results for insights"""
        if not self.results.get("detailed_results"):
            return {"error": "No benchmark results to analyze"}
        
        detailed_results = self.results["detailed_results"]
        
        # Performance distribution analysis
        performance_scores = [r["performance_score"] for r in detailed_results]
        latencies = [r["avg_latency_ms"] for r in detailed_results]
        throughputs = [r["avg_throughput_ops_per_sec"] for r in detailed_results]
        memory_usage = [r["avg_memory_usage_mb"] for r in detailed_results]
        
        # Resource utilization analysis
        cpu_usage = [r["avg_cpu_usage_percent"] for r in detailed_results]
        gpu_usage = [r.get("avg_gpu_usage_percent", 0) for r in detailed_results]
        
        # SLA compliance analysis
        sla_compliant_count = 0
        total_sla_checks = 0
        
        for result in detailed_results:
            if result.get("sla_compliance"):
                sla_data = result["sla_compliance"]
                if isinstance(sla_data, dict):
                    total_sla_checks += len(sla_data)
                    sla_compliant_count += sum(sla_data.values())
        
        # Operation type analysis
        operation_performance = {}
        for result in detailed_results:
            op_type = result["operation_type"]
            if op_type not in operation_performance:
                operation_performance[op_type] = []
            operation_performance[op_type].append(result["performance_score"])
        
        # Calculate averages for operation types
        for op_type, scores in operation_performance.items():
            operation_performance[op_type] = {
                "average_score": sum(scores) / len(scores),
                "best_score": max(scores),
                "worst_score": min(scores),
                "model_count": len(scores)
            }
        
        return {
            "performance_distribution": {
                "average_performance_score": sum(performance_scores) / len(performance_scores) if performance_scores else 0,
                "best_performance_score": max(performance_scores) if performance_scores else 0,
                "worst_performance_score": min(performance_scores) if performance_scores else 0,
                "performance_variance": self._calculate_variance(performance_scores),
                "scores_above_80": len([s for s in performance_scores if s >= 80]),
                "scores_below_60": len([s for s in performance_scores if s < 60])
            },
            "latency_analysis": {
                "average_latency_ms": sum(latencies) / len(latencies) if latencies else 0,
                "fastest_operation_ms": min(latencies) if latencies else 0,
                "slowest_operation_ms": max(latencies) if latencies else 0,
                "latency_variance": self._calculate_variance(latencies),
                "operations_under_2s": len([l for l in latencies if l < 2000]),
                "operations_over_5s": len([l for l in latencies if l > 5000])
            },
            "throughput_analysis": {
                "average_throughput_ops_per_sec": sum(throughputs) / len(throughputs) if throughputs else 0,
                "highest_throughput_ops_per_sec": max(throughputs) if throughputs else 0,
                "lowest_throughput_ops_per_sec": min(throughputs) if throughputs else 0,
                "throughput_variance": self._calculate_variance(throughputs),
                "high_throughput_operations": len([t for t in throughputs if t > 10])
            },
            "resource_utilization": {
                "average_memory_mb": sum(memory_usage) / len(memory_usage) if memory_usage else 0,
                "peak_memory_mb": max(memory_usage) if memory_usage else 0,
                "average_cpu_percent": sum(cpu_usage) / len(cpu_usage) if cpu_usage else 0,
                "peak_cpu_percent": max(cpu_usage) if cpu_usage else 0,
                "average_gpu_percent": sum(gpu_usage) / len(gpu_usage) if gpu_usage else 0,
                "high_memory_operations": len([m for m in memory_usage if m > 1000]),
                "high_cpu_operations": len([c for c in cpu_usage if c > 80])
            },
            "sla_compliance": {
                "total_sla_checks": total_sla_checks,
                "compliant_checks": sla_compliant_count,
                "compliance_rate": sla_compliant_count / total_sla_checks if total_sla_checks > 0 else 0,
                "non_compliant_operations": len([r for r in detailed_results if r.get("sla_compliance") and not all(r["sla_compliance"].values())])
            },
            "operation_type_performance": operation_performance,
            "regression_impact": {
                "models_with_regressions": len([r for r in detailed_results if r.get("regression_detected")]),
                "regression_rate": len([r for r in detailed_results if r.get("regression_detected")]) / len(detailed_results) if detailed_results else 0
            }
        }
    
    def _calculate_variance(self, values: list) -> float:
        """Calculate variance of a list of values"""
        if not values:
            return 0
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance
    
    async def _generate_optimization_plan(self) -> dict:
        """Generate comprehensive optimization plan based on benchmark results"""
        if not self.results.get("detailed_results"):
            return {"error": "No benchmark results for optimization planning"}
        
        optimization_plan = {
            "immediate_actions": [],
            "short_term_optimizations": [],
            "long_term_improvements": [],
            "resource_optimizations": [],
            "sla_improvements": []
        }
        
        detailed_results = self.results["detailed_results"]
        
        # Immediate actions for critical performance issues
        for result in detailed_results:
            if result["performance_score"] < 50:
                optimization_plan["immediate_actions"].append({
                    "model": result["model_name"],
                    "issue": "Critical performance degradation",
                    "current_score": result["performance_score"],
                    "action": "Emergency performance investigation and optimization required",
                    "priority": "critical"
                })
            
            if result.get("failed_operations", 0) > result.get("total_operations", 1) * 0.1:  # >10% failure rate
                optimization_plan["immediate_actions"].append({
                    "model": result["model_name"],
                    "issue": "High failure rate",
                    "failure_rate": result.get("failed_operations", 0) / result.get("total_operations", 1),
                    "action": "Investigate and fix operation failures",
                    "priority": "high"
                })
        
        # Short-term optimizations for moderate performance issues
        for result in detailed_results:
            if 50 <= result["performance_score"] < 80:
                optimization_plan["short_term_optimizations"].append({
                    "model": result["model_name"],
                    "issue": "Moderate performance degradation",
                    "current_score": result["performance_score"],
                    "target_score": 85,
                    "action": "Performance tuning and optimization",
                    "priority": "medium"
                })
            
            if result["avg_latency_ms"] > result.get("p95_latency_ms", result["avg_latency_ms"]) * 0.8:
                optimization_plan["short_term_optimizations"].append({
                    "model": result["model_name"],
                    "issue": "High average latency relative to P95",
                    "avg_latency": result["avg_latency_ms"],
                    "p95_latency": result.get("p95_latency_ms", 0),
                    "action": "Optimize request processing pipeline",
                    "priority": "medium"
                })
        
        # Long-term improvements for optimization opportunities
        avg_performance = sum(r["performance_score"] for r in detailed_results) / len(detailed_results)
        if avg_performance < 85:
            optimization_plan["long_term_improvements"].append({
                "area": "Overall system performance",
                "current_avg_score": avg_performance,
                "target_avg_score": 90,
                "action": "Comprehensive system architecture review and optimization",
                "timeline": "3-6 months"
            })
        
        # Resource optimizations
        high_memory_models = [r for r in detailed_results if r["avg_memory_usage_mb"] > 1500]
        if high_memory_models:
            optimization_plan["resource_optimizations"].append({
                "area": "Memory optimization",
                "affected_models": [m["model_name"] for m in high_memory_models],
                "action": "Optimize memory usage and implement memory pooling",
                "potential_savings": "20-40% memory reduction"
            })
        
        high_cpu_models = [r for r in detailed_results if r["avg_cpu_usage_percent"] > 80]
        if high_cpu_models:
            optimization_plan["resource_optimizations"].append({
                "area": "CPU optimization",
                "affected_models": [m["model_name"] for m in high_cpu_models],
                "action": "Optimize CPU-intensive operations and implement caching",
                "potential_savings": "15-30% CPU reduction"
            })
        
        # SLA improvements
        sla_violations = []
        for result in detailed_results:
            sla_compliance = result.get("sla_compliance", {})
            if isinstance(sla_compliance, dict):
                non_compliant = [k for k, v in sla_compliance.items() if not v]
                if non_compliant:
                    sla_violations.extend(non_compliant)
        
        if sla_violations:
            optimization_plan["sla_improvements"].append({
                "area": "SLA compliance",
                "violations": list(set(sla_violations)),
                "action": "Address SLA violations through targeted optimizations",
                "target": "100% SLA compliance"
            })
        
        return optimization_plan
    
    async def _check_performance_alerts(self) -> dict:
        """Check for performance alerts and generate alerting analysis"""
        if not self.results.get("detailed_results"):
            return {"error": "No benchmark results for alert analysis"}
        
        alerts = {
            "critical_alerts": [],
            "warning_alerts": [],
            "info_alerts": [],
            "alert_summary": {}
        }
        
        detailed_results = self.results["detailed_results"]
        
        # Critical alerts
        for result in detailed_results:
            # Performance score critical threshold
            if result["performance_score"] < 50:
                alerts["critical_alerts"].append({
                    "type": "critical_performance_degradation",
                    "model": result["model_name"],
                    "metric": "performance_score",
                    "value": result["performance_score"],
                    "threshold": 50,
                    "message": f"Critical performance degradation in {result['model_name']}"
                })
            
            # Latency critical threshold  
            if result["avg_latency_ms"] > 10000:  # 10 seconds
                alerts["critical_alerts"].append({
                    "type": "critical_latency",
                    "model": result["model_name"],
                    "metric": "avg_latency_ms",
                    "value": result["avg_latency_ms"],
                    "threshold": 10000,
                    "message": f"Critical latency in {result['model_name']}: {result['avg_latency_ms']:.0f}ms"
                })
            
            # Failure rate critical threshold
            failure_rate = result.get("failed_operations", 0) / max(result.get("total_operations", 1), 1)
            if failure_rate > 0.2:  # 20% failure rate
                alerts["critical_alerts"].append({
                    "type": "critical_failure_rate",
                    "model": result["model_name"],
                    "metric": "failure_rate",
                    "value": failure_rate,
                    "threshold": 0.2,
                    "message": f"Critical failure rate in {result['model_name']}: {failure_rate:.1%}"
                })
        
        # Warning alerts
        for result in detailed_results:
            # Performance score warning threshold
            if 50 <= result["performance_score"] < 70:
                alerts["warning_alerts"].append({
                    "type": "performance_degradation",
                    "model": result["model_name"],
                    "metric": "performance_score",
                    "value": result["performance_score"],
                    "threshold": 70,
                    "message": f"Performance degradation in {result['model_name']}"
                })
            
            # Memory usage warning
            if result["avg_memory_usage_mb"] > 2000:
                alerts["warning_alerts"].append({
                    "type": "high_memory_usage",
                    "model": result["model_name"],
                    "metric": "avg_memory_usage_mb",
                    "value": result["avg_memory_usage_mb"],
                    "threshold": 2000,
                    "message": f"High memory usage in {result['model_name']}: {result['avg_memory_usage_mb']:.0f}MB"
                })
            
            # CPU usage warning
            if result["avg_cpu_usage_percent"] > 85:
                alerts["warning_alerts"].append({
                    "type": "high_cpu_usage",
                    "model": result["model_name"],
                    "metric": "avg_cpu_usage_percent",
                    "value": result["avg_cpu_usage_percent"],
                    "threshold": 85,
                    "message": f"High CPU usage in {result['model_name']}: {result['avg_cpu_usage_percent']:.1f}%"
                })
        
        # Info alerts
        regression_count = len([r for r in detailed_results if r.get("regression_detected")])
        if regression_count > 0:
            alerts["info_alerts"].append({
                "type": "performance_regressions",
                "metric": "regression_count",
                "value": regression_count,
                "message": f"{regression_count} performance regressions detected"
            })
        
        # SLA compliance info
        sla_compliance_rate = self.results.get("performance_summary", {}).get("sla_compliance_rate", 0)
        if sla_compliance_rate < 0.95:  # <95% SLA compliance
            alerts["info_alerts"].append({
                "type": "sla_compliance",
                "metric": "sla_compliance_rate",
                "value": sla_compliance_rate,
                "threshold": 0.95,
                "message": f"SLA compliance below target: {sla_compliance_rate:.1%}"
            })
        
        # Alert summary
        alerts["alert_summary"] = {
            "total_alerts": len(alerts["critical_alerts"]) + len(alerts["warning_alerts"]) + len(alerts["info_alerts"]),
            "critical_count": len(alerts["critical_alerts"]),
            "warning_count": len(alerts["warning_alerts"]),
            "info_count": len(alerts["info_alerts"]),
            "alert_level": "critical" if alerts["critical_alerts"] else "warning" if alerts["warning_alerts"] else "info" if alerts["info_alerts"] else "none"
        }
        
        return alerts
    
    def _print_summary(self):
        """Print comprehensive performance benchmarking summary"""
        print()
        print("=" * 80)
        print("📊 PERFORMANCE BENCHMARKING SUMMARY")
        print("=" * 80)
        
        if not self.results:
            print("❌ No results available")
            return
        
        # Benchmark session info
        session_info = self.results.get("benchmark_session", {})
        total_benchmarks = session_info.get("total_benchmarks", 0)
        successful_benchmarks = session_info.get("successful_benchmarks", 0)
        failed_benchmarks = session_info.get("failed_benchmarks", 0)
        
        print(f"🎯 Benchmark Statistics:")
        print(f"   Total Benchmarks: {total_benchmarks}")
        print(f"   ✅ Successful: {successful_benchmarks}")
        print(f"   ❌ Failed: {failed_benchmarks}")
        if total_benchmarks > 0:
            print(f"   📈 Success Rate: {successful_benchmarks/total_benchmarks:.1%}")
        print()
        
        # Performance summary
        perf_summary = self.results.get("performance_summary", {})
        avg_score = perf_summary.get("average_performance_score", 0)
        best_model = perf_summary.get("best_performing_model", "N/A")
        worst_model = perf_summary.get("worst_performing_model", "N/A")
        sla_compliance_rate = perf_summary.get("sla_compliance_rate", 0)
        
        print(f"🚀 Performance Summary:")
        print(f"   Average Performance Score: {avg_score:.1f}/100")
        print(f"   🏆 Best Performing Model: {best_model}")
        print(f"   🚨 Worst Performing Model: {worst_model}")
        print(f"   📋 SLA Compliance Rate: {sla_compliance_rate:.1%}")
        print()
        
        # Regression analysis
        regression_analysis = self.results.get("regression_analysis", {})
        regressions_detected = regression_analysis.get("regressions_detected", 0)
        high_severity = regression_analysis.get("high_severity_regressions", 0)
        
        print(f"📉 Regression Analysis:")
        print(f"   Regressions Detected: {regressions_detected}")
        print(f"   🚨 High Severity: {high_severity}")
        if regressions_detected > 0:
            print(f"   📊 Regression Rate: {regressions_detected/total_benchmarks:.1%}")
        print()
        
        # Performance trends
        trends = self.results.get("performance_trends", {})
        trending_models = len(trends)
        
        print(f"📈 Performance Trends:")
        print(f"   Models with Trend Data: {trending_models}")
        
        # Show sample trends
        for model_name, trend_data in list(trends.items())[:3]:  # Show first 3
            latency_trend = trend_data.get("latency_trend", {}).get("direction", "stable")
            performance_trend = trend_data.get("performance_score_trend", {}).get("direction", "stable")
            print(f"   {model_name}: Latency {latency_trend}, Performance {performance_trend}")
        
        if len(trends) > 3:
            print(f"   ... and {len(trends) - 3} more models")
        print()
        
        # Recommendations summary
        recommendations = self.results.get("recommendations", [])
        high_priority = len([r for r in recommendations if r.get("priority") == "high"])
        medium_priority = len([r for r in recommendations if r.get("priority") == "medium"])
        
        print(f"💡 Optimization Recommendations:")
        print(f"   Total Recommendations: {len(recommendations)}")
        print(f"   🚨 High Priority: {high_priority}")
        print(f"   ⚠️ Medium Priority: {medium_priority}")
        print()
        
        # Overall assessment
        print(f"🎯 Overall Assessment:")
        if avg_score >= 90:
            print("   🟢 EXCELLENT - AI operations performing optimally")
        elif avg_score >= 80:
            print("   🟡 GOOD - AI operations performing well with minor optimizations needed")
        elif avg_score >= 70:
            print("   🟠 FAIR - AI operations need performance attention")
        elif avg_score >= 50:
            print("   🔴 POOR - AI operations require immediate optimization")
        else:
            print("   ⚫ CRITICAL - AI operations in critical state, urgent action required")
        
        # SLA assessment
        if sla_compliance_rate >= 0.95:
            print("   ✅ SLA Compliance: Meeting targets")
        elif sla_compliance_rate >= 0.90:
            print("   ⚠️ SLA Compliance: Close to targets, monitoring required")
        else:
            print("   ❌ SLA Compliance: Below targets, immediate action required")
        
        print()
        print("=" * 80)
        total_duration = self.end_time - self.start_time if self.end_time and self.start_time else 0
        print(f"✅ Performance benchmarking completed in {total_duration:.1f} seconds")
        print("📊 Detailed report saved to: ai_performance_benchmark_report.json")
        print("=" * 80)

async def main():
    """Main entry point for performance benchmarking"""
    runner = PerformanceBenchmarkRunner()
    
    try:
        results = await runner.run_all_benchmarks()
        
        # Exit with appropriate code based on performance
        avg_score = results.get("performance_summary", {}).get("average_performance_score", 0)
        
        if avg_score >= 80:
            sys.exit(0)  # Success
        elif avg_score >= 60:
            sys.exit(1)  # Warning - needs attention
        else:
            sys.exit(2)  # Critical - needs immediate action
            
    except KeyboardInterrupt:
        print("\n⏹️ Benchmarking interrupted by user")
        sys.exit(3)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(4)

if __name__ == "__main__":
    asyncio.run(main())