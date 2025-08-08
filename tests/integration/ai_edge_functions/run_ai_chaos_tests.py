"""
AI Chaos Engineering Test Runner
Checkpoint 15.1.7: Create chaos engineering tests for AI service resilience

This runner executes comprehensive chaos engineering tests including:
- Network partition, resource exhaustion, and service failure testing
- Resilience validation and recovery testing
- Chaos experiment automation and scheduling
- AI service fault injection and recovery validation
"""

import asyncio
import json
import sys
import time
from pathlib import Path
from datetime import datetime
from test_ai_chaos_engineering import AIChaosEngineeringFramework

class ChaosEngineeringTestRunner:
    """
    Comprehensive runner for AI chaos engineering tests
    Orchestrates all chaos experiments and generates resilience analysis
    """
    
    def __init__(self):
        self.framework = AIChaosEngineeringFramework()
        self.start_time = None
        self.end_time = None
        self.results = {}
        
    async def run_all_chaos_tests(self):
        """Run all chaos engineering tests with comprehensive analysis"""
        print("=" * 80)
        print("🔥 AI CHAOS ENGINEERING TESTING FRAMEWORK")
        print("Checkpoint 15.1.7: AI Service Resilience Testing")
        print("=" * 80)
        print()
        
        self.start_time = time.time()
        
        try:
            # Run comprehensive chaos engineering tests
            print("💥 Running comprehensive chaos engineering test suite...")
            self.results = await self.framework.run_comprehensive_chaos_tests()
            
            self.end_time = time.time()
            
            # Generate comprehensive report
            await self._generate_report()
            
            # Print summary
            self._print_summary()
            
            return self.results
            
        except Exception as e:
            print(f"❌ Error during chaos engineering testing: {e}")
            self.end_time = time.time()
            return {"error": str(e)}
    
    async def _generate_report(self):
        """Generate comprehensive chaos engineering report"""
        report = {
            "test_session": {
                "timestamp": datetime.now().isoformat(),
                "duration_seconds": self.end_time - self.start_time,
                "framework_version": "1.0.0",
                "test_type": "AI Chaos Engineering"
            },
            "chaos_summary": self.results,
            "resilience_analysis": await self._analyze_resilience(),
            "failure_patterns": await self._identify_failure_patterns(),
            "recovery_strategies": await self._analyze_recovery_strategies(),
            "recommendations": await self._generate_improvement_plan()
        }
        
        # Save report
        report_path = Path("ai_chaos_engineering_report.json")
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"📊 Detailed report saved to: {report_path}")
    
    async def _analyze_resilience(self) -> dict:
        """Analyze system resilience from chaos test results"""
        if not self.results.get("detailed_experiment_results"):
            return {"error": "No chaos experiment results to analyze"}
        
        experiment_results = self.results["detailed_experiment_results"]
        resilience_results = self.results.get("detailed_resilience_results", [])
        
        # Overall resilience metrics
        total_experiments = len(experiment_results)
        successful_recoveries = len([r for r in experiment_results if r.get("recovery_successful")])
        failure_injections = len([r for r in experiment_results if r.get("failure_injected")])
        
        # Recovery time analysis
        recovery_times = [r.get("recovery_time_seconds", 0) for r in experiment_results if r.get("recovery_successful")]
        avg_recovery_time = sum(recovery_times) / len(recovery_times) if recovery_times else 0
        
        # SLA impact analysis
        sla_impacts = [r.get("sla_impact", 0) for r in experiment_results]
        avg_sla_impact = sum(sla_impacts) / len(sla_impacts) if sla_impacts else 0
        max_sla_impact = max(sla_impacts) if sla_impacts else 0
        
        # Service availability analysis
        service_availability_data = {}
        for result in experiment_results:
            service_avail = result.get("service_availability", {})
            for service, availability in service_avail.items():
                if service not in service_availability_data:
                    service_availability_data[service] = []
                service_availability_data[service].append(availability)
        
        # Calculate average availability per service
        avg_service_availability = {}
        for service, availabilities in service_availability_data.items():
            avg_service_availability[service] = sum(availabilities) / len(availabilities) if availabilities else 0
        
        # Resilience score analysis
        resilience_scores = [r.get("resilience_score", 0) for r in resilience_results if r.get("resilience_score")]
        avg_resilience_score = sum(resilience_scores) / len(resilience_scores) if resilience_scores else 0
        
        return {
            "overall_metrics": {
                "total_experiments": total_experiments,
                "successful_failure_injections": failure_injections,
                "successful_recoveries": successful_recoveries,
                "injection_success_rate": failure_injections / total_experiments if total_experiments > 0 else 0,
                "recovery_success_rate": successful_recoveries / total_experiments if total_experiments > 0 else 0,
                "overall_resilience_score": avg_resilience_score
            },
            "recovery_analysis": {
                "average_recovery_time_seconds": avg_recovery_time,
                "fastest_recovery_seconds": min(recovery_times) if recovery_times else 0,
                "slowest_recovery_seconds": max(recovery_times) if recovery_times else 0,
                "recovery_time_variance": self._calculate_variance(recovery_times),
                "recovery_time_distribution": self._calculate_distribution(recovery_times)
            },
            "sla_impact_analysis": {
                "average_sla_impact": avg_sla_impact,
                "maximum_sla_impact": max_sla_impact,
                "sla_impact_variance": self._calculate_variance(sla_impacts),
                "experiments_high_impact": len([i for i in sla_impacts if i > 0.3]),  # >30% impact
                "experiments_low_impact": len([i for i in sla_impacts if i < 0.1])   # <10% impact
            },
            "service_availability": {
                "average_availability_per_service": avg_service_availability,
                "lowest_availability_service": min(avg_service_availability.items(), key=lambda x: x[1])[0] if avg_service_availability else None,
                "highest_availability_service": max(avg_service_availability.items(), key=lambda x: x[1])[0] if avg_service_availability else None,
                "services_below_90_percent": [s for s, a in avg_service_availability.items() if a < 0.9]
            },
            "chaos_type_effectiveness": self._analyze_chaos_type_effectiveness(),
            "service_weakness_analysis": self._analyze_service_weaknesses()
        }
    
    def _calculate_variance(self, values: list) -> float:
        """Calculate variance of values"""
        if not values:
            return 0
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance
    
    def _calculate_distribution(self, values: list) -> dict:
        """Calculate distribution of values into ranges"""
        if not values:
            return {}
        
        # Define time ranges for recovery time distribution
        ranges = {
            "0-30s": 0,
            "30-60s": 0,
            "60-120s": 0,
            "120-300s": 0,
            "300s+": 0
        }
        
        for value in values:
            if value <= 30:
                ranges["0-30s"] += 1
            elif value <= 60:
                ranges["30-60s"] += 1
            elif value <= 120:
                ranges["60-120s"] += 1
            elif value <= 300:
                ranges["120-300s"] += 1
            else:
                ranges["300s+"] += 1
        
        return ranges
    
    def _analyze_chaos_type_effectiveness(self) -> dict:
        """Analyze effectiveness of different chaos types"""
        chaos_analysis = self.results.get("chaos_type_analysis", {})
        effectiveness = {}
        
        for chaos_type, data in chaos_analysis.items():
            effectiveness[chaos_type] = {
                "injection_effectiveness": data.get("injection_rate", 0),
                "recovery_challenge": 1 - data.get("recovery_rate", 0),  # Higher is more challenging
                "sla_impact_severity": data.get("avg_sla_impact", 0),
                "overall_effectiveness_score": self._calculate_chaos_effectiveness_score(data)
            }
        
        return effectiveness
    
    def _calculate_chaos_effectiveness_score(self, data: dict) -> float:
        """Calculate effectiveness score for chaos type"""
        # Effectiveness = ability to inject failure + difficulty to recover + SLA impact
        injection_score = data.get("injection_rate", 0) * 0.3
        recovery_difficulty = (1 - data.get("recovery_rate", 0)) * 0.4
        sla_impact_score = min(1.0, data.get("avg_sla_impact", 0) * 2) * 0.3
        
        return injection_score + recovery_difficulty + sla_impact_score
    
    def _analyze_service_weaknesses(self) -> dict:
        """Analyze service-specific weaknesses"""
        service_analysis = self.results.get("service_resilience_analysis", {})
        weaknesses = {}
        
        for service, data in service_analysis.items():
            weakness_score = 0
            weakness_factors = []
            
            # Low recovery rate
            if data.get("recovery_rate", 0) < 0.8:
                weakness_score += 0.3
                weakness_factors.append("low_recovery_rate")
            
            # High average SLA impact
            if data.get("avg_sla_impact", 0) > 0.2:
                weakness_score += 0.3
                weakness_factors.append("high_sla_impact")
            
            # Slow recovery time
            if data.get("avg_recovery_time", 0) > 120:
                weakness_score += 0.2
                weakness_factors.append("slow_recovery")
            
            # Limited chaos type coverage
            if len(data.get("chaos_types_tested", [])) < 3:
                weakness_score += 0.2
                weakness_factors.append("limited_test_coverage")
            
            weaknesses[service] = {
                "weakness_score": weakness_score,
                "weakness_factors": weakness_factors,
                "priority": "high" if weakness_score > 0.6 else "medium" if weakness_score > 0.3 else "low"
            }
        
        return weaknesses
    
    async def _identify_failure_patterns(self) -> dict:
        """Identify patterns in failure and recovery behavior"""
        if not self.results.get("detailed_experiment_results"):
            return {"error": "No experiment results for pattern analysis"}
        
        experiment_results = self.results["detailed_experiment_results"]
        
        patterns = {
            "common_failure_scenarios": {},
            "recovery_patterns": {},
            "cascade_failure_risks": {},
            "temporal_patterns": {}
        }
        
        # Identify common failure scenarios
        failure_scenarios = {}
        for result in experiment_results:
            if not result.get("recovery_successful"):
                chaos_type = result.get("chaos_type", "unknown")
                services = tuple(sorted(result.get("target_services", [])))
                scenario_key = f"{chaos_type}_{services}"
                
                if scenario_key not in failure_scenarios:
                    failure_scenarios[scenario_key] = {
                        "count": 0,
                        "chaos_type": chaos_type,
                        "affected_services": list(services),
                        "avg_sla_impact": 0,
                        "sla_impacts": []
                    }
                
                failure_scenarios[scenario_key]["count"] += 1
                sla_impact = result.get("sla_impact", 0)
                failure_scenarios[scenario_key]["sla_impacts"].append(sla_impact)
        
        # Calculate averages for failure scenarios
        for scenario, data in failure_scenarios.items():
            if data["sla_impacts"]:
                data["avg_sla_impact"] = sum(data["sla_impacts"]) / len(data["sla_impacts"])
        
        patterns["common_failure_scenarios"] = failure_scenarios
        
        # Identify recovery patterns
        recovery_patterns = {}
        for result in experiment_results:
            if result.get("recovery_successful"):
                chaos_type = result.get("chaos_type", "unknown")
                recovery_time = result.get("recovery_time_seconds", 0)
                
                if chaos_type not in recovery_patterns:
                    recovery_patterns[chaos_type] = {
                        "successful_recoveries": 0,
                        "total_recovery_time": 0,
                        "recovery_times": []
                    }
                
                recovery_patterns[chaos_type]["successful_recoveries"] += 1
                recovery_patterns[chaos_type]["total_recovery_time"] += recovery_time
                recovery_patterns[chaos_type]["recovery_times"].append(recovery_time)
        
        # Calculate recovery pattern statistics
        for chaos_type, data in recovery_patterns.items():
            if data["recovery_times"]:
                data["avg_recovery_time"] = data["total_recovery_time"] / data["successful_recoveries"]
                data["min_recovery_time"] = min(data["recovery_times"])
                data["max_recovery_time"] = max(data["recovery_times"])
        
        patterns["recovery_patterns"] = recovery_patterns
        
        # Identify cascade failure risks
        service_dependencies = {}
        for result in experiment_results:
            for service in result.get("target_services", []):
                if service not in service_dependencies:
                    service_dependencies[service] = {
                        "failure_count": 0,
                        "impact_on_others": 0,
                        "dependent_services": set()
                    }
                
                if not result.get("recovery_successful"):
                    service_dependencies[service]["failure_count"] += 1
                    # In real implementation, analyze which other services were affected
                    service_dependencies[service]["impact_on_others"] += len(result.get("target_services", [])) - 1
        
        patterns["cascade_failure_risks"] = {
            service: {
                "failure_frequency": data["failure_count"],
                "cascade_potential": data["impact_on_others"] / max(data["failure_count"], 1),
                "risk_level": "high" if data["failure_count"] > 3 and data["impact_on_others"] > 5 else "medium" if data["failure_count"] > 1 else "low"
            }
            for service, data in service_dependencies.items()
        }
        
        return patterns
    
    async def _analyze_recovery_strategies(self) -> dict:
        """Analyze effectiveness of different recovery strategies"""
        if not self.results.get("detailed_experiment_results"):
            return {"error": "No experiment results for recovery analysis"}
        
        experiment_results = self.results["detailed_experiment_results"]
        
        # Group results by chaos type to analyze recovery strategies
        recovery_strategies = {}
        
        for result in experiment_results:
            chaos_type = result.get("chaos_type", "unknown")
            if chaos_type not in recovery_strategies:
                recovery_strategies[chaos_type] = {
                    "total_attempts": 0,
                    "successful_recoveries": 0,
                    "recovery_times": [],
                    "sla_impacts": [],
                    "recommended_strategies": []
                }
            
            strategy_data = recovery_strategies[chaos_type]
            strategy_data["total_attempts"] += 1
            
            if result.get("recovery_successful"):
                strategy_data["successful_recoveries"] += 1
                strategy_data["recovery_times"].append(result.get("recovery_time_seconds", 0))
            
            strategy_data["sla_impacts"].append(result.get("sla_impact", 0))
        
        # Analyze and recommend strategies for each chaos type
        for chaos_type, data in recovery_strategies.items():
            success_rate = data["successful_recoveries"] / data["total_attempts"] if data["total_attempts"] > 0 else 0
            avg_recovery_time = sum(data["recovery_times"]) / len(data["recovery_times"]) if data["recovery_times"] else 0
            avg_sla_impact = sum(data["sla_impacts"]) / len(data["sla_impacts"]) if data["sla_impacts"] else 0
            
            # Generate recommendations based on performance
            recommendations = []
            
            if success_rate < 0.8:
                recommendations.append("Improve automated recovery mechanisms")
            if avg_recovery_time > 120:
                recommendations.append("Optimize recovery procedures for faster response")
            if avg_sla_impact > 0.3:
                recommendations.append("Implement better graceful degradation")
            
            # Chaos-type specific recommendations
            if chaos_type == "network_partition":
                recommendations.extend([
                    "Implement circuit breaker patterns",
                    "Add retry mechanisms with exponential backoff",
                    "Configure connection pooling and timeouts"
                ])
            elif chaos_type == "resource_exhaustion":
                recommendations.extend([
                    "Implement resource monitoring and throttling",
                    "Add auto-scaling capabilities",
                    "Configure resource limits and quotas"
                ])
            elif chaos_type == "service_failure":
                recommendations.extend([
                    "Implement health checks and auto-restart",
                    "Add load balancing and failover",
                    "Configure service mesh for resilience"
                ])
            elif chaos_type == "dependency_failure":
                recommendations.extend([
                    "Implement fallback mechanisms",
                    "Add caching for critical dependencies",
                    "Configure bulkhead pattern for isolation"
                ])
            
            data["success_rate"] = success_rate
            data["avg_recovery_time"] = avg_recovery_time
            data["avg_sla_impact"] = avg_sla_impact
            data["recommended_strategies"] = recommendations
            data["effectiveness_score"] = self._calculate_recovery_effectiveness(success_rate, avg_recovery_time, avg_sla_impact)
        
        return recovery_strategies
    
    def _calculate_recovery_effectiveness(self, success_rate: float, avg_recovery_time: float, avg_sla_impact: float) -> float:
        """Calculate recovery effectiveness score"""
        # Higher success rate is better
        success_score = success_rate * 0.4
        
        # Lower recovery time is better (normalize to 0-1, assuming 300s is maximum acceptable)
        time_score = max(0, 1 - (avg_recovery_time / 300)) * 0.3
        
        # Lower SLA impact is better (normalize assuming 1.0 is maximum impact)
        impact_score = max(0, 1 - avg_sla_impact) * 0.3
        
        return success_score + time_score + impact_score
    
    async def _generate_improvement_plan(self) -> dict:
        """Generate comprehensive improvement plan based on chaos test results"""
        if not self.results:
            return {"error": "No results available for improvement planning"}
        
        improvement_plan = {
            "immediate_actions": [],
            "short_term_improvements": [],
            "long_term_investments": [],
            "monitoring_enhancements": [],
            "process_improvements": []
        }
        
        # Analyze results for improvement opportunities
        chaos_experiments = self.results.get("chaos_experiments", {})
        resilience_tests = self.results.get("resilience_tests", {})
        
        # Immediate actions for critical issues
        experiment_success_rate = chaos_experiments.get("success_rate", 0)
        if experiment_success_rate < 0.7:
            improvement_plan["immediate_actions"].append({
                "priority": "critical",
                "area": "Recovery Mechanisms",
                "issue": f"Low experiment success rate: {experiment_success_rate:.1%}",
                "action": "Implement automated recovery procedures for failed experiments",
                "timeline": "1-2 weeks",
                "impact": "high"
            })
        
        resilience_success_rate = resilience_tests.get("success_rate", 0)
        if resilience_success_rate < 0.8:
            improvement_plan["immediate_actions"].append({
                "priority": "critical",
                "area": "System Resilience",
                "issue": f"Low resilience test success rate: {resilience_success_rate:.1%}",
                "action": "Review and strengthen resilience patterns across all services",
                "timeline": "2-3 weeks",
                "impact": "high"
            })
        
        # Short-term improvements
        avg_recovery_time = chaos_experiments.get("average_recovery_time", 0)
        if avg_recovery_time > 60:
            improvement_plan["short_term_improvements"].append({
                "priority": "high",
                "area": "Recovery Speed",
                "issue": f"High average recovery time: {avg_recovery_time:.1f}s",
                "action": "Optimize recovery procedures and implement faster detection mechanisms",
                "timeline": "1-2 months",
                "impact": "medium"
            })
        
        avg_sla_impact = chaos_experiments.get("average_sla_impact", 0)
        if avg_sla_impact > 0.2:
            improvement_plan["short_term_improvements"].append({
                "priority": "high",
                "area": "SLA Protection",
                "issue": f"High average SLA impact: {avg_sla_impact:.1%}",
                "action": "Implement better graceful degradation and circuit breaker patterns",
                "timeline": "1-2 months",
                "impact": "high"
            })
        
        # Long-term investments
        improvement_plan["long_term_investments"].append({
            "priority": "medium",
            "area": "Chaos Engineering Maturity",
            "opportunity": "Automated chaos testing in CI/CD pipeline",
            "action": "Integrate chaos experiments into continuous deployment process",
            "timeline": "3-6 months",
            "impact": "high"
        })
        
        improvement_plan["long_term_investments"].append({
            "priority": "medium",
            "area": "Observability",
            "opportunity": "Enhanced monitoring and alerting for resilience metrics",
            "action": "Implement comprehensive resilience monitoring dashboard",
            "timeline": "2-4 months",
            "impact": "medium"
        })
        
        # Monitoring enhancements
        improvement_plan["monitoring_enhancements"].extend([
            {
                "area": "Recovery Time Monitoring",
                "enhancement": "Implement real-time recovery time tracking with alerting",
                "priority": "high"
            },
            {
                "area": "SLA Impact Tracking",
                "enhancement": "Add SLA impact measurement to all service monitoring",
                "priority": "high"
            },
            {
                "area": "Cascade Failure Detection",
                "enhancement": "Implement cascade failure pattern detection and alerting",
                "priority": "medium"
            }
        ])
        
        # Process improvements
        improvement_plan["process_improvements"].extend([
            {
                "area": "Incident Response",
                "improvement": "Develop chaos-informed incident response playbooks",
                "priority": "high"
            },
            {
                "area": "Testing Cadence",
                "improvement": "Establish regular chaos testing schedule (weekly/monthly)",
                "priority": "medium"
            },
            {
                "area": "Team Training",
                "improvement": "Provide chaos engineering training for development teams",
                "priority": "medium"
            }
        ])
        
        # Service-specific improvements
        service_analysis = self.results.get("service_resilience_analysis", {})
        for service, data in service_analysis.items():
            if data.get("recovery_rate", 0) < 0.8:
                improvement_plan["short_term_improvements"].append({
                    "priority": "high",
                    "area": f"Service Resilience - {service}",
                    "issue": f"Low recovery rate for {service}: {data.get('recovery_rate', 0):.1%}",
                    "action": f"Implement service-specific resilience improvements for {service}",
                    "timeline": "2-4 weeks",
                    "impact": "medium"
                })
        
        return improvement_plan
    
    def _print_summary(self):
        """Print comprehensive chaos engineering test summary"""
        print()
        print("=" * 80)
        print("🔥 CHAOS ENGINEERING TEST SUMMARY")
        print("=" * 80)
        
        if not self.results:
            print("❌ No results available")
            return
        
        # Chaos experiments summary
        chaos_experiments = self.results.get("chaos_experiments", {})
        total_experiments = chaos_experiments.get("total_experiments", 0)
        successful_experiments = chaos_experiments.get("successful_experiments", 0)
        failed_experiments = chaos_experiments.get("failed_experiments", 0)
        experiment_success_rate = chaos_experiments.get("success_rate", 0)
        
        print(f"🧪 Chaos Experiments:")
        print(f"   Total Experiments: {total_experiments}")
        print(f"   ✅ Successful: {successful_experiments}")
        print(f"   ❌ Failed: {failed_experiments}")
        print(f"   📈 Success Rate: {experiment_success_rate:.1%}")
        
        avg_recovery_time = chaos_experiments.get("average_recovery_time", 0)
        avg_sla_impact = chaos_experiments.get("average_sla_impact", 0)
        print(f"   ⏱️ Average Recovery Time: {avg_recovery_time:.1f}s")
        print(f"   📊 Average SLA Impact: {avg_sla_impact:.1%}")
        print()
        
        # Resilience tests summary
        resilience_tests = self.results.get("resilience_tests", {})
        total_resilience_tests = resilience_tests.get("total_tests", 0)
        successful_resilience_tests = resilience_tests.get("successful_tests", 0)
        resilience_success_rate = resilience_tests.get("success_rate", 0)
        avg_resilience_score = resilience_tests.get("average_resilience_score", 0)
        
        print(f"🛡️ Resilience Tests:")
        print(f"   Total Tests: {total_resilience_tests}")
        print(f"   ✅ Successful: {successful_resilience_tests}")
        print(f"   📈 Success Rate: {resilience_success_rate:.1%}")
        print(f"   🏆 Average Resilience Score: {avg_resilience_score:.1f}/100")
        print()
        
        # Service resilience analysis
        service_analysis = self.results.get("service_resilience_analysis", {})
        if service_analysis:
            print(f"🔧 Service Resilience Analysis:")
            for service, data in list(service_analysis.items())[:5]:  # Show top 5
                recovery_rate = data.get("recovery_rate", 0)
                avg_recovery = data.get("avg_recovery_time", 0)
                print(f"   {service}: {recovery_rate:.1%} recovery rate, {avg_recovery:.1f}s avg recovery")
            
            if len(service_analysis) > 5:
                print(f"   ... and {len(service_analysis) - 5} more services")
            print()
        
        # Chaos type analysis
        chaos_type_analysis = self.results.get("chaos_type_analysis", {})
        if chaos_type_analysis:
            print(f"💥 Chaos Type Effectiveness:")
            for chaos_type, data in chaos_type_analysis.items():
                injection_rate = data.get("injection_rate", 0)
                recovery_rate = data.get("recovery_rate", 0)
                print(f"   {chaos_type}: {injection_rate:.1%} injection, {recovery_rate:.1%} recovery")
            print()
        
        # Recommendations summary
        recommendations = self.results.get("recommendations", [])
        high_priority = len([r for r in recommendations if r.get("priority") == "high"])
        medium_priority = len([r for r in recommendations if r.get("priority") == "medium"])
        
        print(f"💡 Improvement Recommendations:")
        print(f"   Total Recommendations: {len(recommendations)}")
        print(f"   🚨 High Priority: {high_priority}")
        print(f"   ⚠️ Medium Priority: {medium_priority}")
        print()
        
        # Overall resilience assessment
        print(f"🎯 Overall Resilience Assessment:")
        
        if experiment_success_rate >= 0.9 and resilience_success_rate >= 0.9:
            print("   🟢 EXCELLENT - System demonstrates exceptional resilience")
        elif experiment_success_rate >= 0.8 and resilience_success_rate >= 0.8:
            print("   🟡 GOOD - System shows good resilience with minor improvements needed")
        elif experiment_success_rate >= 0.7 and resilience_success_rate >= 0.7:
            print("   🟠 FAIR - System resilience needs attention and improvement")
        elif experiment_success_rate >= 0.5 and resilience_success_rate >= 0.5:
            print("   🔴 POOR - System resilience requires immediate improvement")
        else:
            print("   ⚫ CRITICAL - System resilience is inadequate, urgent action required")
        
        # Recovery time assessment
        if avg_recovery_time <= 30:
            print("   ⚡ Recovery Speed: Excellent (<30s average)")
        elif avg_recovery_time <= 60:
            print("   🟡 Recovery Speed: Good (<60s average)")
        elif avg_recovery_time <= 120:
            print("   🟠 Recovery Speed: Acceptable (<2min average)")
        else:
            print("   🔴 Recovery Speed: Needs improvement (>2min average)")
        
        # SLA impact assessment
        if avg_sla_impact <= 0.1:
            print("   ✅ SLA Protection: Excellent (<10% impact)")
        elif avg_sla_impact <= 0.2:
            print("   🟡 SLA Protection: Good (<20% impact)")
        elif avg_sla_impact <= 0.3:
            print("   🟠 SLA Protection: Needs attention (<30% impact)")
        else:
            print("   🔴 SLA Protection: Critical (>30% impact)")
        
        print()
        print("=" * 80)
        total_duration = self.end_time - self.start_time if self.end_time and self.start_time else 0
        print(f"✅ Chaos engineering testing completed in {total_duration:.1f} seconds")
        print("📊 Detailed report saved to: ai_chaos_engineering_report.json")
        print("=" * 80)

async def main():
    """Main entry point for chaos engineering testing"""
    runner = ChaosEngineeringTestRunner()
    
    try:
        results = await runner.run_all_chaos_tests()
        
        # Exit with appropriate code based on resilience
        chaos_success_rate = results.get("chaos_experiments", {}).get("success_rate", 0)
        resilience_success_rate = results.get("resilience_tests", {}).get("success_rate", 0)
        
        overall_success = (chaos_success_rate + resilience_success_rate) / 2
        
        if overall_success >= 0.8:
            sys.exit(0)  # Success
        elif overall_success >= 0.6:
            sys.exit(1)  # Warning - needs attention
        else:
            sys.exit(2)  # Critical - needs immediate action
            
    except KeyboardInterrupt:
        print("\n⏹️ Chaos testing interrupted by user")
        sys.exit(3)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(4)

if __name__ == "__main__":
    asyncio.run(main())