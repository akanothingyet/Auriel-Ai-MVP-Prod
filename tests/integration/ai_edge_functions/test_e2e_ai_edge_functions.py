"""
End-to-End Testing Framework for AI Edge Functions
Checkpoint 15.1.1: Comprehensive test framework architecture for all AI Edge Functions

This module provides comprehensive end-to-end testing for all AI-powered Edge Functions
including viral prediction, pattern recognition, content moderation, and video processing.
"""

import pytest
import asyncio
import json
import time
import uuid
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import httpx
import random
import numpy as np
from pathlib import Path

# Test Configuration
@dataclass
class EdgeFunctionConfig:
    """Configuration for Edge Function testing"""
    function_name: str
    endpoint_url: str
    timeout: int = 30
    expected_response_time_ms: int = 2000
    required_fields: List[str] = None
    auth_required: bool = True
    
@dataclass
class TestScenario:
    """Test scenario definition"""
    scenario_id: str
    name: str
    description: str
    test_data: Dict[str, Any]
    expected_outcomes: Dict[str, Any]
    validation_rules: List[str]
    priority: str = "medium"  # low, medium, high, critical
    
@dataclass
class TestResult:
    """Test execution result"""
    test_id: str
    scenario_id: str
    function_name: str
    status: str  # passed, failed, error, timeout
    execution_time_ms: int
    response_data: Dict[str, Any]
    validation_results: Dict[str, bool]
    error_message: Optional[str] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

class AIEdgeFunctionTestFramework:
    """
    Comprehensive testing framework for AI Edge Functions
    Supports test data generation, orchestration, execution, and reporting
    """
    
    def __init__(self, base_url: str = "http://localhost:54321/functions/v1", auth_token: str = None):
        self.base_url = base_url
        self.auth_token = auth_token or "test-auth-token"
        self.test_results: List[TestResult] = []
        self.test_data_cache: Dict[str, Any] = {}
        
        # Edge Function Configurations
        self.edge_functions = {
            "predict-viral-score": EdgeFunctionConfig(
                function_name="predict-viral-score",
                endpoint_url=f"{base_url}/predict-viral-score",
                expected_response_time_ms=2000,
                required_fields=["video_id", "overall_score", "confidence", "viral_probability"],
                timeout=30
            ),
            "recognize-patterns": EdgeFunctionConfig(
                function_name="recognize-patterns", 
                endpoint_url=f"{base_url}/recognize-patterns",
                expected_response_time_ms=3000,
                required_fields=["video_id", "patterns", "pattern_count"],
                timeout=45
            ),
            "moderate-content": EdgeFunctionConfig(
                function_name="moderate-content",
                endpoint_url=f"{base_url}/moderate-content", 
                expected_response_time_ms=1500,
                required_fields=["video_id", "moderation_results", "safety_score"],
                timeout=20
            ),
            "process-video": EdgeFunctionConfig(
                function_name="process-video",
                endpoint_url=f"{base_url}/process-video",
                expected_response_time_ms=5000,
                required_fields=["video_id", "processing_status", "results"],
                timeout=60
            ),
            "ml-inference": EdgeFunctionConfig(
                function_name="ml-inference",
                endpoint_url=f"{base_url}/ml-inference",
                expected_response_time_ms=1000,
                required_fields=["model_id", "inference_result", "confidence"],
                timeout=15
            ),
            "adaptive-learning": EdgeFunctionConfig(
                function_name="adaptive-learning",
                endpoint_url=f"{base_url}/adaptive-learning",
                expected_response_time_ms=2500,
                required_fields=["learning_id", "adaptation_results"],
                timeout=30
            ),
            "batch-process": EdgeFunctionConfig(
                function_name="batch-process",
                endpoint_url=f"{base_url}/batch-process",
                expected_response_time_ms=10000,
                required_fields=["batch_id", "processing_status", "progress"],
                timeout=120
            ),
            "webhook-handler": EdgeFunctionConfig(
                function_name="webhook-handler",
                endpoint_url=f"{base_url}/webhook-handler",
                expected_response_time_ms=500,
                required_fields=["webhook_id", "processing_status"],
                timeout=10
            ),
            "scheduled-jobs": EdgeFunctionConfig(
                function_name="scheduled-jobs",
                endpoint_url=f"{base_url}/scheduled-jobs",
                expected_response_time_ms=1000,
                required_fields=["job_id", "execution_status"],
                timeout=15
            )
        }
    
    def generate_test_data(self, function_name: str, scenario_type: str = "standard") -> Dict[str, Any]:
        """
        Generate comprehensive test data for different Edge Functions and scenarios
        """
        test_id = str(uuid.uuid4())
        
        if function_name == "predict-viral-score":
            return self._generate_viral_prediction_data(test_id, scenario_type)
        elif function_name == "recognize-patterns":
            return self._generate_pattern_recognition_data(test_id, scenario_type)
        elif function_name == "moderate-content":
            return self._generate_content_moderation_data(test_id, scenario_type)
        elif function_name == "process-video":
            return self._generate_video_processing_data(test_id, scenario_type)
        elif function_name == "ml-inference":
            return self._generate_ml_inference_data(test_id, scenario_type)
        elif function_name == "adaptive-learning":
            return self._generate_adaptive_learning_data(test_id, scenario_type)
        elif function_name == "batch-process":
            return self._generate_batch_processing_data(test_id, scenario_type)
        elif function_name == "webhook-handler":
            return self._generate_webhook_handler_data(test_id, scenario_type)
        elif function_name == "scheduled-jobs":
            return self._generate_scheduled_jobs_data(test_id, scenario_type)
        else:
            return {"video_id": test_id, "test_scenario": scenario_type}
    
    def _generate_viral_prediction_data(self, test_id: str, scenario_type: str) -> Dict[str, Any]:
        """Generate test data for viral prediction Edge Function"""
        base_data = {
            "video_id": test_id,
            "platform": random.choice(["youtube", "tiktok", "instagram", "twitter"]),
            "content_features": {
                "audio_features": [random.random() for _ in range(128)],
                "visual_features": [random.random() for _ in range(256)],
                "text_features": [random.random() for _ in range(128)],
                "emotion_features": [random.random() for _ in range(64)],
                "timing_features": [random.random() for _ in range(32)]
            },
            "temporal_context": {
                "target_audience": random.choice(["gen_z", "millennials", "gen_x", "boomers"]),
                "content_category": random.choice(["entertainment", "education", "lifestyle", "comedy"]),
                "cultural_context": "western",
                "timing_context": "prime_time",
                "competitive_landscape": "moderate"
            }
        }
        
        if scenario_type == "comprehensive":
            base_data.update({
                "trend_analysis": {
                    "include_seasonal_factors": True,
                    "trend_alignment_depth": "comprehensive",
                    "seasonal_context": {
                        "month": datetime.now().month,
                        "season": "winter",
                        "holidays": ["New Year"],
                        "cultural_events": ["Awards Season"]
                    }
                },
                "analysis_depth": "comprehensive",
                "include_recommendations": True,
                "enable_tracking": True,
                "validation_mode": True
            })
        elif scenario_type == "minimal":
            base_data = {"video_id": test_id, "platform": "youtube"}
        elif scenario_type == "edge_case":
            base_data.update({
                "platform": "unknown_platform",
                "content_features": None,
                "temporal_context": {}
            })
            
        return base_data
    
    def _generate_pattern_recognition_data(self, test_id: str, scenario_type: str) -> Dict[str, Any]:
        """Generate test data for pattern recognition Edge Function"""
        base_data = {
            "video_id": test_id,
            "analysis_types": ["visual", "audio"]
        }
        
        if scenario_type == "batch":
            base_data.update({
                "batch_processing": True,
                "segment_duration_ms": 30000,
                "include_aggregation": True
            })
        elif scenario_type == "comprehensive":
            base_data.update({
                "analysis_types": ["visual", "audio", "viral"],
                "batch_processing": False,
                "include_aggregation": True
            })
        elif scenario_type == "edge_case":
            base_data.update({
                "analysis_types": [],
                "batch_processing": True,
                "segment_duration_ms": 0
            })
            
        return base_data
    
    def _generate_content_moderation_data(self, test_id: str, scenario_type: str) -> Dict[str, Any]:
        """Generate test data for content moderation Edge Function"""
        base_data = {
            "video_id": test_id,
            "content_data": {
                "video_url": f"https://test.com/video/{test_id}",
                "thumbnail_url": f"https://test.com/thumb/{test_id}",
                "title": "Test Video Title",
                "description": "Test video description for moderation",
                "tags": ["test", "video", "content"]
            },
            "moderation_config": {
                "strict_mode": False,
                "check_nsfw": True,
                "check_violence": True,
                "check_hate_speech": True,
                "check_brand_safety": True
            }
        }
        
        if scenario_type == "strict":
            base_data["moderation_config"]["strict_mode"] = True
        elif scenario_type == "minimal":
            base_data["moderation_config"] = {"check_nsfw": True}
        elif scenario_type == "edge_case":
            base_data["content_data"] = None
            
        return base_data
    
    def _generate_video_processing_data(self, test_id: str, scenario_type: str) -> Dict[str, Any]:
        """Generate test data for video processing Edge Function"""
        base_data = {
            "video_id": test_id,
            "processing_options": {
                "extract_audio": True,
                "analyze_visual": True,
                "detect_faces": True,
                "extract_clips": True,
                "generate_thumbnails": True
            },
            "ai_analysis": {
                "viral_prediction": True,
                "pattern_recognition": True,
                "content_moderation": True,
                "emotion_analysis": True
            }
        }
        
        if scenario_type == "minimal":
            base_data = {"video_id": test_id, "processing_options": {"extract_audio": True}}
        elif scenario_type == "comprehensive":
            base_data["ai_analysis"]["advanced_analytics"] = True
        elif scenario_type == "edge_case":
            base_data["processing_options"] = {}
            
        return base_data
    
    def _generate_ml_inference_data(self, test_id: str, scenario_type: str) -> Dict[str, Any]:
        """Generate test data for ML inference Edge Function"""
        base_data = {
            "model_id": "viral_prediction_v2",
            "input_data": {
                "features": [random.random() for _ in range(512)],
                "metadata": {"video_id": test_id}
            },
            "inference_config": {
                "model_version": "latest",
                "batch_size": 1,
                "return_confidence": True
            }
        }
        
        if scenario_type == "batch":
            base_data["input_data"] = [
                {"features": [random.random() for _ in range(512)], "metadata": {"video_id": f"{test_id}_{i}"}}
                for i in range(5)
            ]
            base_data["inference_config"]["batch_size"] = 5
        elif scenario_type == "edge_case":
            base_data["input_data"]["features"] = []
            
        return base_data
    
    def _generate_adaptive_learning_data(self, test_id: str, scenario_type: str) -> Dict[str, Any]:
        """Generate test data for adaptive learning Edge Function"""
        return {
            "learning_id": test_id,
            "feedback_data": {
                "video_id": test_id,
                "actual_performance": random.random(),
                "predicted_performance": random.random(),
                "user_feedback": random.choice(["positive", "negative", "neutral"])
            },
            "learning_config": {
                "update_model": scenario_type == "comprehensive",
                "learning_rate": 0.001,
                "adaptation_strength": 0.1
            }
        }
    
    def _generate_batch_processing_data(self, test_id: str, scenario_type: str) -> Dict[str, Any]:
        """Generate test data for batch processing Edge Function"""
        return {
            "batch_id": test_id,
            "job_type": "viral_analysis_batch",
            "input_data": [f"video_{i}" for i in range(10 if scenario_type == "large" else 3)],
            "processing_config": {
                "parallel_workers": 3,
                "chunk_size": 5,
                "timeout_per_item": 30
            }
        }
    
    def _generate_webhook_handler_data(self, test_id: str, scenario_type: str) -> Dict[str, Any]:
        """Generate test data for webhook handler Edge Function"""
        return {
            "webhook_id": test_id,
            "webhook_type": random.choice(["video_upload", "processing_complete", "user_feedback"]),
            "payload": {
                "video_id": test_id,
                "status": "completed",
                "metadata": {"platform": "youtube", "duration": 120}
            },
            "source": "youtube_api"
        }
    
    def _generate_scheduled_jobs_data(self, test_id: str, scenario_type: str) -> Dict[str, Any]:
        """Generate test data for scheduled jobs Edge Function"""
        return {
            "job_id": test_id,
            "job_type": random.choice(["cleanup", "analytics_aggregation", "model_retraining"]),
            "schedule_config": {
                "trigger_type": "manual" if scenario_type == "manual" else "scheduled",
                "parameters": {"cleanup_older_than_days": 30}
            }
        }
    
    async def execute_single_test(self, function_name: str, test_data: Dict[str, Any], 
                                scenario_id: str = None) -> TestResult:
        """
        Execute a single test against an Edge Function
        """
        if function_name not in self.edge_functions:
            return TestResult(
                test_id=str(uuid.uuid4()),
                scenario_id=scenario_id or "unknown",
                function_name=function_name,
                status="error",
                execution_time_ms=0,
                response_data={},
                validation_results={},
                error_message=f"Unknown function: {function_name}"
            )
        
        config = self.edge_functions[function_name]
        test_id = str(uuid.uuid4())
        start_time = time.time()
        
        try:
            async with httpx.AsyncClient(timeout=config.timeout) as client:
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.auth_token}"
                } if config.auth_required else {"Content-Type": "application/json"}
                
                response = await client.post(
                    config.endpoint_url,
                    json=test_data,
                    headers=headers
                )
                
                execution_time = int((time.time() - start_time) * 1000)
                
                # Parse response
                try:
                    response_data = response.json()
                except:
                    response_data = {"raw_response": response.text}
                
                # Validate response
                validation_results = self._validate_response(
                    function_name, response, response_data, execution_time
                )
                
                # Determine test status
                status = "passed"
                error_message = None
                
                if response.status_code >= 400:
                    status = "failed"
                    error_message = f"HTTP {response.status_code}: {response.text[:200]}"
                elif execution_time > config.expected_response_time_ms * 2:
                    status = "timeout"
                    error_message = f"Response too slow: {execution_time}ms > {config.expected_response_time_ms * 2}ms"
                elif not all(validation_results.values()):
                    status = "failed"
                    failed_validations = [k for k, v in validation_results.items() if not v]
                    error_message = f"Validation failed: {', '.join(failed_validations)}"
                
                return TestResult(
                    test_id=test_id,
                    scenario_id=scenario_id or "single_test",
                    function_name=function_name,
                    status=status,
                    execution_time_ms=execution_time,
                    response_data=response_data,
                    validation_results=validation_results,
                    error_message=error_message
                )
                
        except asyncio.TimeoutError:
            execution_time = int((time.time() - start_time) * 1000)
            return TestResult(
                test_id=test_id,
                scenario_id=scenario_id or "single_test",
                function_name=function_name,
                status="timeout",
                execution_time_ms=execution_time,
                response_data={},
                validation_results={},
                error_message=f"Request timeout after {config.timeout}s"
            )
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            return TestResult(
                test_id=test_id,
                scenario_id=scenario_id or "single_test",
                function_name=function_name,
                status="error",
                execution_time_ms=execution_time,
                response_data={},
                validation_results={},
                error_message=str(e)
            )
    
    def _validate_response(self, function_name: str, response: httpx.Response, 
                          response_data: Dict[str, Any], execution_time_ms: int) -> Dict[str, bool]:
        """
        Validate Edge Function response according to expected schema and performance
        """
        config = self.edge_functions[function_name]
        validations = {
            "http_status_ok": response.status_code < 400,
            "response_time_acceptable": execution_time_ms <= config.expected_response_time_ms * 1.5,
            "content_type_json": "application/json" in response.headers.get("content-type", ""),
            "response_not_empty": bool(response_data),
        }
        
        # Check required fields
        if config.required_fields and isinstance(response_data, dict):
            for field in config.required_fields:
                validations[f"has_field_{field}"] = field in response_data
        
        # Function-specific validations
        if function_name == "predict-viral-score" and isinstance(response_data, dict):
            validations.update({
                "viral_score_valid": 0 <= response_data.get("overall_score", -1) <= 1,
                "confidence_valid": response_data.get("confidence") in ["low", "medium", "high"],
                "platform_scores_present": "platform_scores" in response_data,
                "viral_factors_present": "success_factors" in response_data
            })
            
        elif function_name == "recognize-patterns" and isinstance(response_data, dict):
            patterns = response_data.get("patterns", [])
            validations.update({
                "patterns_is_list": isinstance(patterns, list),
                "pattern_count_matches": response_data.get("pattern_count") == len(patterns),
                "patterns_have_confidence": all(
                    "confidence_score" in p for p in patterns if isinstance(p, dict)
                )
            })
            
        elif function_name == "moderate-content" and isinstance(response_data, dict):
            validations.update({
                "safety_score_valid": 0 <= response_data.get("safety_score", -1) <= 1,
                "moderation_results_present": "moderation_results" in response_data,
                "content_flags_valid": isinstance(response_data.get("content_flags", {}), dict)
            })
        
        return validations
    
    async def run_comprehensive_test_suite(self, include_functions: List[str] = None) -> Dict[str, Any]:
        """
        Run comprehensive test suite across all Edge Functions
        """
        functions_to_test = include_functions or list(self.edge_functions.keys())
        test_scenarios = ["standard", "comprehensive", "minimal", "edge_case"]
        
        all_results = []
        test_summary = {
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "errors": 0,
            "timeouts": 0,
            "functions_tested": len(functions_to_test),
            "scenarios_per_function": len(test_scenarios),
            "start_time": datetime.now().isoformat(),
            "end_time": None,
            "total_duration_ms": 0
        }
        
        start_time = time.time()
        
        print(f"🚀 Starting comprehensive E2E test suite for {len(functions_to_test)} Edge Functions")
        
        for function_name in functions_to_test:
            print(f"📋 Testing {function_name}...")
            
            for scenario_type in test_scenarios:
                test_data = self.generate_test_data(function_name, scenario_type)
                scenario_id = f"{function_name}_{scenario_type}"
                
                result = await self.execute_single_test(function_name, test_data, scenario_id)
                all_results.append(result)
                self.test_results.append(result)
                
                # Update summary
                test_summary["total_tests"] += 1
                if result.status == "passed":
                    test_summary["passed"] += 1
                elif result.status == "failed":
                    test_summary["failed"] += 1
                elif result.status == "error":
                    test_summary["errors"] += 1
                elif result.status == "timeout":
                    test_summary["timeouts"] += 1
                
                print(f"  ✅ {scenario_type}: {result.status} ({result.execution_time_ms}ms)")
        
        total_duration = int((time.time() - start_time) * 1000)
        test_summary["end_time"] = datetime.now().isoformat()
        test_summary["total_duration_ms"] = total_duration
        
        # Generate detailed report
        report = self.generate_test_report(all_results, test_summary)
        
        print(f"🏁 Test suite completed in {total_duration}ms")
        print(f"📊 Results: {test_summary['passed']} passed, {test_summary['failed']} failed, "
              f"{test_summary['errors']} errors, {test_summary['timeouts']} timeouts")
        
        return {
            "summary": test_summary,
            "results": [asdict(r) for r in all_results],
            "report": report
        }
    
    def generate_test_report(self, results: List[TestResult], summary: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate comprehensive test report with analytics and insights
        """
        function_stats = {}
        scenario_stats = {}
        
        for result in results:
            # Function statistics
            if result.function_name not in function_stats:
                function_stats[result.function_name] = {
                    "total": 0, "passed": 0, "failed": 0, "errors": 0, "timeouts": 0,
                    "avg_response_time": 0, "max_response_time": 0, "min_response_time": float('inf')
                }
            
            stats = function_stats[result.function_name]
            stats["total"] += 1
            stats[result.status] += 1
            stats["max_response_time"] = max(stats["max_response_time"], result.execution_time_ms)
            stats["min_response_time"] = min(stats["min_response_time"], result.execution_time_ms)
            
            # Scenario statistics
            if result.scenario_id not in scenario_stats:
                scenario_stats[result.scenario_id] = {"total": 0, "passed": 0, "failed": 0}
            scenario_stats[result.scenario_id]["total"] += 1
            scenario_stats[result.scenario_id][result.status] += 1
        
        # Calculate average response times
        for func_name, stats in function_stats.items():
            func_results = [r for r in results if r.function_name == func_name]
            if func_results:
                stats["avg_response_time"] = sum(r.execution_time_ms for r in func_results) / len(func_results)
                if stats["min_response_time"] == float('inf'):
                    stats["min_response_time"] = 0
        
        # Identify performance issues
        performance_issues = []
        for func_name, config in self.edge_functions.items():
            if func_name in function_stats:
                avg_time = function_stats[func_name]["avg_response_time"]
                if avg_time > config.expected_response_time_ms:
                    performance_issues.append({
                        "function": func_name,
                        "issue": "slow_response",
                        "expected_ms": config.expected_response_time_ms,
                        "actual_avg_ms": avg_time,
                        "severity": "high" if avg_time > config.expected_response_time_ms * 2 else "medium"
                    })
        
        # Success rate calculation
        success_rate = (summary["passed"] / summary["total_tests"]) * 100 if summary["total_tests"] > 0 else 0
        
        return {
            "test_execution": {
                "success_rate_percent": round(success_rate, 2),
                "total_functions_tested": len(function_stats),
                "total_scenarios_tested": len(scenario_stats),
                "performance_sla_met": len(performance_issues) == 0
            },
            "function_statistics": function_stats,
            "scenario_statistics": scenario_stats,
            "performance_analysis": {
                "issues_found": len(performance_issues),
                "performance_issues": performance_issues,
                "fastest_function": min(function_stats.items(), key=lambda x: x[1]["avg_response_time"])[0] if function_stats else None,
                "slowest_function": max(function_stats.items(), key=lambda x: x[1]["avg_response_time"])[0] if function_stats else None
            },
            "recommendations": self._generate_test_recommendations(function_stats, performance_issues, summary)
        }
    
    def _generate_test_recommendations(self, function_stats: Dict, performance_issues: List, 
                                     summary: Dict) -> List[str]:
        """Generate actionable recommendations based on test results"""
        recommendations = []
        
        if summary["failed"] > 0:
            recommendations.append(f"⚠️ {summary['failed']} tests failed - review failed test details and fix underlying issues")
        
        if summary["timeouts"] > 0:
            recommendations.append(f"⏱️ {summary['timeouts']} tests timed out - investigate performance bottlenecks")
        
        if performance_issues:
            recommendations.append(f"🐌 {len(performance_issues)} functions have performance issues - optimize slow Edge Functions")
        
        if summary["errors"] > 0:
            recommendations.append(f"🚨 {summary['errors']} tests had errors - check Edge Function stability and error handling")
        
        # Success-based recommendations
        success_rate = (summary["passed"] / summary["total_tests"]) * 100
        if success_rate >= 95:
            recommendations.append("✅ Excellent test success rate - system is production ready")
        elif success_rate >= 80:
            recommendations.append("⚡ Good test success rate - address remaining issues for production readiness")
        else:
            recommendations.append("🔧 Low test success rate - significant issues need resolution before production deployment")
        
        return recommendations
    
    def save_test_results(self, file_path: str, results_data: Dict[str, Any]):
        """Save test results to JSON file"""
        output_path = Path(file_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(results_data, f, indent=2, default=str)
        
        print(f"💾 Test results saved to: {output_path}")


# Test Suite Execution Functions
async def run_basic_e2e_tests():
    """Run basic end-to-end tests for all Edge Functions"""
    framework = AIEdgeFunctionTestFramework()
    
    # Test core functions first
    core_functions = ["predict-viral-score", "recognize-patterns", "moderate-content", "process-video"]
    
    results = await framework.run_comprehensive_test_suite(include_functions=core_functions)
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    framework.save_test_results(
        f"tests/results/e2e_basic_tests_{timestamp}.json", 
        results
    )
    
    return results

async def run_full_e2e_test_suite():
    """Run complete end-to-end test suite for all Edge Functions"""
    framework = AIEdgeFunctionTestFramework()
    
    results = await framework.run_comprehensive_test_suite()
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    framework.save_test_results(
        f"tests/results/e2e_full_suite_{timestamp}.json", 
        results
    )
    
    return results

# Pytest Integration
@pytest.fixture
def edge_function_framework():
    """Pytest fixture for Edge Function testing framework"""
    return AIEdgeFunctionTestFramework()

@pytest.mark.asyncio
async def test_viral_prediction_e2e(edge_function_framework):
    """Test viral prediction Edge Function end-to-end"""
    test_data = edge_function_framework.generate_test_data("predict-viral-score", "standard")
    result = await edge_function_framework.execute_single_test("predict-viral-score", test_data)
    
    assert result.status == "passed", f"Test failed: {result.error_message}"
    assert result.execution_time_ms <= 3000, f"Response too slow: {result.execution_time_ms}ms"
    assert "overall_score" in result.response_data

@pytest.mark.asyncio 
async def test_pattern_recognition_e2e(edge_function_framework):
    """Test pattern recognition Edge Function end-to-end"""
    test_data = edge_function_framework.generate_test_data("recognize-patterns", "standard")
    result = await edge_function_framework.execute_single_test("recognize-patterns", test_data)
    
    assert result.status == "passed", f"Test failed: {result.error_message}"
    assert result.execution_time_ms <= 5000, f"Response too slow: {result.execution_time_ms}ms"
    assert "patterns" in result.response_data

@pytest.mark.asyncio
async def test_content_moderation_e2e(edge_function_framework):
    """Test content moderation Edge Function end-to-end"""
    test_data = edge_function_framework.generate_test_data("moderate-content", "standard")
    result = await edge_function_framework.execute_single_test("moderate-content", test_data)
    
    assert result.status == "passed", f"Test failed: {result.error_message}"
    assert result.execution_time_ms <= 2000, f"Response too slow: {result.execution_time_ms}ms"
    assert "safety_score" in result.response_data

@pytest.mark.asyncio
async def test_all_edge_functions_basic():
    """Test all Edge Functions with basic scenarios"""
    results = await run_basic_e2e_tests()
    
    assert results["summary"]["total_tests"] > 0
    assert results["summary"]["passed"] >= results["summary"]["total_tests"] * 0.8  # 80% pass rate minimum
    assert results["report"]["test_execution"]["success_rate_percent"] >= 80

if __name__ == "__main__":
    # Run the comprehensive test suite
    asyncio.run(run_full_e2e_test_suite())