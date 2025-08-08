"""
Test Orchestration Engine for AI Edge Functions
Checkpoint 15.1.1: Test orchestration and execution engine

This module provides advanced test orchestration capabilities including
parallel execution, dependency management, workflow testing, and real-time monitoring.
"""

import asyncio
import json
import time
import uuid
from typing import Dict, List, Any, Optional, Set, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import concurrent.futures
from pathlib import Path
import threading
import queue

class TestPriority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

class TestStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"

@dataclass
class TestDependency:
    """Test dependency definition"""
    test_id: str
    dependency_type: str  # "requires", "blocks", "enhances"
    condition: Optional[str] = None  # Optional condition for dependency

@dataclass
class TestWorkflow:
    """Test workflow definition"""
    workflow_id: str
    name: str
    description: str
    test_steps: List[Dict[str, Any]]
    dependencies: List[TestDependency] = field(default_factory=list)
    parallel_execution: bool = False
    timeout_minutes: int = 30
    retry_count: int = 0
    
@dataclass
class OrchestrationJob:
    """Orchestration job tracking"""
    job_id: str
    workflow_id: str
    status: TestStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress: float = 0.0
    current_step: Optional[str] = None
    results: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None

class TestOrchestrationEngine:
    """
    Advanced test orchestration engine for AI Edge Functions
    Manages complex test workflows, dependencies, and parallel execution
    """
    
    def __init__(self, max_concurrent_jobs: int = 5, max_workers: int = 10):
        self.max_concurrent_jobs = max_concurrent_jobs
        self.max_workers = max_workers
        self.active_jobs: Dict[str, OrchestrationJob] = {}
        self.job_queue = asyncio.Queue()
        self.result_callbacks: List[Callable] = []
        self.workflow_registry: Dict[str, TestWorkflow] = {}
        self.test_cache: Dict[str, Any] = {}
        
        # Initialize built-in workflows
        self._register_built_in_workflows()
    
    def _register_built_in_workflows(self):
        """Register built-in test workflows"""
        
        # Comprehensive AI Edge Function validation workflow
        self.register_workflow(TestWorkflow(
            workflow_id="comprehensive_ai_validation",
            name="Comprehensive AI Edge Function Validation",
            description="Full validation of all AI Edge Functions with interdependencies",
            test_steps=[
                {
                    "step_id": "step_1_basic_health",
                    "name": "Basic Health Checks",
                    "function_tests": ["predict-viral-score", "recognize-patterns", "moderate-content"],
                    "scenario": "minimal",
                    "parallel": True
                },
                {
                    "step_id": "step_2_core_functionality",
                    "name": "Core Functionality Tests",
                    "function_tests": ["predict-viral-score", "recognize-patterns", "moderate-content", "process-video"],
                    "scenario": "standard",
                    "parallel": True,
                    "requires": ["step_1_basic_health"]
                },
                {
                    "step_id": "step_3_integration_tests",
                    "name": "Integration Tests",
                    "function_tests": ["process-video"],
                    "scenario": "comprehensive",
                    "parallel": False,
                    "requires": ["step_2_core_functionality"]
                },
                {
                    "step_id": "step_4_advanced_features",
                    "name": "Advanced Feature Tests", 
                    "function_tests": ["ml-inference", "adaptive-learning", "batch-process"],
                    "scenario": "comprehensive",
                    "parallel": True,
                    "requires": ["step_3_integration_tests"]
                },
                {
                    "step_id": "step_5_workflow_tests",
                    "name": "End-to-End Workflow Tests",
                    "function_tests": ["webhook-handler", "scheduled-jobs"],
                    "scenario": "standard",
                    "parallel": False,
                    "requires": ["step_4_advanced_features"]
                }
            ],
            timeout_minutes=45,
            retry_count=1
        ))
        
        # Performance validation workflow
        self.register_workflow(TestWorkflow(
            workflow_id="performance_validation",
            name="Performance Validation Workflow",
            description="Performance and load testing for AI Edge Functions",
            test_steps=[
                {
                    "step_id": "baseline_performance",
                    "name": "Baseline Performance Tests",
                    "function_tests": ["predict-viral-score", "recognize-patterns", "moderate-content"],
                    "scenario": "performance_baseline",
                    "parallel": True
                },
                {
                    "step_id": "load_testing",
                    "name": "Load Testing",
                    "function_tests": ["predict-viral-score", "recognize-patterns"],
                    "scenario": "load_test",
                    "parallel": False,
                    "requires": ["baseline_performance"]
                },
                {
                    "step_id": "stress_testing",
                    "name": "Stress Testing",
                    "function_tests": ["process-video", "batch-process"],
                    "scenario": "stress_test",
                    "parallel": False,
                    "requires": ["load_testing"]
                }
            ],
            timeout_minutes=60,
            retry_count=0
        ))
        
        # Edge case and resilience workflow
        self.register_workflow(TestWorkflow(
            workflow_id="edge_case_resilience",
            name="Edge Case and Resilience Testing",
            description="Testing edge cases, error conditions, and system resilience",
            test_steps=[
                {
                    "step_id": "input_validation",
                    "name": "Input Validation Tests",
                    "function_tests": ["predict-viral-score", "recognize-patterns", "moderate-content"],
                    "scenario": "edge_case",
                    "parallel": True
                },
                {
                    "step_id": "error_handling",
                    "name": "Error Handling Tests",
                    "function_tests": ["process-video", "ml-inference"],
                    "scenario": "error_conditions",
                    "parallel": True,
                    "requires": ["input_validation"]
                },
                {
                    "step_id": "timeout_resilience",
                    "name": "Timeout and Resilience Tests",
                    "function_tests": ["batch-process", "adaptive-learning"],
                    "scenario": "timeout_test",
                    "parallel": False,
                    "requires": ["error_handling"]
                }
            ],
            timeout_minutes=30,
            retry_count=2
        ))
    
    def register_workflow(self, workflow: TestWorkflow):
        """Register a test workflow"""
        self.workflow_registry[workflow.workflow_id] = workflow
        print(f"📋 Registered workflow: {workflow.name} ({workflow.workflow_id})")
    
    async def execute_workflow(self, workflow_id: str, job_id: str = None) -> OrchestrationJob:
        """Execute a test workflow"""
        if workflow_id not in self.workflow_registry:
            raise ValueError(f"Unknown workflow: {workflow_id}")
        
        workflow = self.workflow_registry[workflow_id]
        job_id = job_id or str(uuid.uuid4())
        
        job = OrchestrationJob(
            job_id=job_id,
            workflow_id=workflow_id,
            status=TestStatus.PENDING,
            created_at=datetime.now()
        )
        
        self.active_jobs[job_id] = job
        
        try:
            print(f"🚀 Starting workflow execution: {workflow.name} (Job: {job_id})")
            job.status = TestStatus.RUNNING
            job.started_at = datetime.now()
            
            # Execute workflow steps
            await self._execute_workflow_steps(workflow, job)
            
            job.status = TestStatus.COMPLETED
            job.completed_at = datetime.now()
            job.progress = 1.0
            
            print(f"✅ Workflow completed: {workflow.name} (Job: {job_id})")
            
        except Exception as e:
            job.status = TestStatus.FAILED
            job.completed_at = datetime.now()
            job.error_message = str(e)
            print(f"❌ Workflow failed: {workflow.name} (Job: {job_id}) - {str(e)}")
            
            if workflow.retry_count > 0:
                print(f"🔄 Retrying workflow {workflow.retry_count} more times...")
                # Implement retry logic here
        
        # Notify callbacks
        for callback in self.result_callbacks:
            try:
                callback(job)
            except Exception as e:
                print(f"⚠️ Callback error: {e}")
        
        return job
    
    async def _execute_workflow_steps(self, workflow: TestWorkflow, job: OrchestrationJob):
        """Execute workflow steps with dependency management"""
        completed_steps: Set[str] = set()
        step_results: Dict[str, Any] = {}
        
        # Create dependency graph
        dependency_graph = self._build_dependency_graph(workflow.test_steps)
        
        while len(completed_steps) < len(workflow.test_steps):
            # Find steps ready to execute
            ready_steps = []
            for step in workflow.test_steps:
                step_id = step["step_id"]
                if step_id not in completed_steps:
                    dependencies_met = self._check_dependencies(step, completed_steps)
                    if dependencies_met:
                        ready_steps.append(step)
            
            if not ready_steps:
                raise Exception("Dependency deadlock - no steps can be executed")
            
            # Execute ready steps
            if workflow.parallel_execution:
                # Execute all ready steps in parallel
                tasks = [self._execute_workflow_step(step, job, step_results) for step in ready_steps]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        raise result
                    step_id = ready_steps[i]["step_id"]
                    step_results[step_id] = result
                    completed_steps.add(step_id)
                    
            else:
                # Execute steps one by one
                for step in ready_steps:
                    result = await self._execute_workflow_step(step, job, step_results)
                    step_id = step["step_id"]
                    step_results[step_id] = result
                    completed_steps.add(step_id)
            
            # Update progress
            job.progress = len(completed_steps) / len(workflow.test_steps)
            job.current_step = f"Completed {len(completed_steps)}/{len(workflow.test_steps)} steps"
        
        job.results = step_results
    
    def _build_dependency_graph(self, steps: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Build dependency graph from workflow steps"""
        graph = {}
        for step in steps:
            step_id = step["step_id"]
            dependencies = step.get("requires", [])
            graph[step_id] = dependencies
        return graph
    
    def _check_dependencies(self, step: Dict[str, Any], completed_steps: Set[str]) -> bool:
        """Check if step dependencies are satisfied"""
        required_steps = step.get("requires", [])
        return all(req_step in completed_steps for req_step in required_steps)
    
    async def _execute_workflow_step(self, step: Dict[str, Any], job: OrchestrationJob, 
                                   step_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single workflow step"""
        step_id = step["step_id"]
        step_name = step["name"]
        function_tests = step["function_tests"]
        scenario = step["scenario"]
        parallel = step.get("parallel", True)
        
        print(f"🔧 Executing step: {step_name} ({step_id})")
        job.current_step = step_name
        
        # Import test framework
        from .test_e2e_ai_edge_functions import AIEdgeFunctionTestFramework
        
        framework = AIEdgeFunctionTestFramework()
        step_start_time = time.time()
        
        if parallel:
            # Execute function tests in parallel
            tasks = []
            for function_name in function_tests:
                test_data = framework.generate_test_data(function_name, scenario)
                task = framework.execute_single_test(function_name, test_data, f"{step_id}_{function_name}")
                tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            step_result = {
                "step_id": step_id,
                "step_name": step_name,
                "execution_time_ms": int((time.time() - step_start_time) * 1000),
                "function_results": [],
                "success": True,
                "errors": []
            }
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    step_result["errors"].append(str(result))
                    step_result["success"] = False
                else:
                    step_result["function_results"].append({
                        "function": function_tests[i],
                        "status": result.status,
                        "execution_time_ms": result.execution_time_ms,
                        "validation_results": result.validation_results
                    })
                    if result.status != "passed":
                        step_result["success"] = False
        else:
            # Execute function tests sequentially
            step_result = {
                "step_id": step_id,
                "step_name": step_name,
                "execution_time_ms": 0,
                "function_results": [],
                "success": True,
                "errors": []
            }
            
            for function_name in function_tests:
                try:
                    test_data = framework.generate_test_data(function_name, scenario)
                    result = await framework.execute_single_test(function_name, test_data, f"{step_id}_{function_name}")
                    
                    step_result["function_results"].append({
                        "function": function_name,
                        "status": result.status,
                        "execution_time_ms": result.execution_time_ms,
                        "validation_results": result.validation_results
                    })
                    
                    if result.status != "passed":
                        step_result["success"] = False
                        
                except Exception as e:
                    step_result["errors"].append(f"{function_name}: {str(e)}")
                    step_result["success"] = False
            
            step_result["execution_time_ms"] = int((time.time() - step_start_time) * 1000)
        
        if not step_result["success"]:
            raise Exception(f"Step {step_name} failed: {step_result['errors']}")
        
        print(f"✅ Step completed: {step_name} ({step_result['execution_time_ms']}ms)")
        return step_result
    
    async def execute_parallel_workflows(self, workflow_ids: List[str]) -> Dict[str, OrchestrationJob]:
        """Execute multiple workflows in parallel"""
        tasks = []
        job_ids = []
        
        for workflow_id in workflow_ids:
            job_id = str(uuid.uuid4())
            job_ids.append(job_id)
            task = self.execute_workflow(workflow_id, job_id)
            tasks.append(task)
        
        print(f"🔄 Executing {len(workflow_ids)} workflows in parallel...")
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        job_results = {}
        for i, result in enumerate(results):
            job_id = job_ids[i]
            workflow_id = workflow_ids[i]
            
            if isinstance(result, Exception):
                # Create failed job
                job_results[workflow_id] = OrchestrationJob(
                    job_id=job_id,
                    workflow_id=workflow_id,
                    status=TestStatus.FAILED,
                    created_at=datetime.now(),
                    completed_at=datetime.now(),
                    error_message=str(result)
                )
            else:
                job_results[workflow_id] = result
        
        return job_results
    
    def get_job_status(self, job_id: str) -> Optional[OrchestrationJob]:
        """Get status of a specific job"""
        return self.active_jobs.get(job_id)
    
    def list_active_jobs(self) -> List[OrchestrationJob]:
        """List all active jobs"""
        return list(self.active_jobs.values())
    
    def list_available_workflows(self) -> List[TestWorkflow]:
        """List all registered workflows"""
        return list(self.workflow_registry.values())
    
    def add_result_callback(self, callback: Callable[[OrchestrationJob], None]):
        """Add callback for job completion notifications"""
        self.result_callbacks.append(callback)
    
    def generate_orchestration_report(self, job_ids: List[str] = None) -> Dict[str, Any]:
        """Generate comprehensive orchestration report"""
        jobs_to_analyze = job_ids or list(self.active_jobs.keys())
        jobs = [self.active_jobs[job_id] for job_id in jobs_to_analyze if job_id in self.active_jobs]
        
        if not jobs:
            return {"error": "No jobs found for analysis"}
        
        total_jobs = len(jobs)
        completed_jobs = len([j for j in jobs if j.status == TestStatus.COMPLETED])
        failed_jobs = len([j for j in jobs if j.status == TestStatus.FAILED])
        
        # Calculate success rate
        success_rate = (completed_jobs / total_jobs) * 100 if total_jobs > 0 else 0
        
        # Workflow statistics
        workflow_stats = {}
        for job in jobs:
            workflow_id = job.workflow_id
            if workflow_id not in workflow_stats:
                workflow_stats[workflow_id] = {
                    "total_executions": 0,
                    "successful_executions": 0,
                    "failed_executions": 0,
                    "avg_duration_minutes": 0
                }
            
            stats = workflow_stats[workflow_id]
            stats["total_executions"] += 1
            
            if job.status == TestStatus.COMPLETED:
                stats["successful_executions"] += 1
            elif job.status == TestStatus.FAILED:
                stats["failed_executions"] += 1
            
            # Calculate duration
            if job.completed_at and job.started_at:
                duration = (job.completed_at - job.started_at).total_seconds() / 60
                current_avg = stats["avg_duration_minutes"]
                stats["avg_duration_minutes"] = (current_avg * (stats["total_executions"] - 1) + duration) / stats["total_executions"]
        
        # Performance analysis
        performance_analysis = {
            "fastest_workflow": None,
            "slowest_workflow": None,
            "most_reliable_workflow": None,
            "recommendations": []
        }
        
        if workflow_stats:
            # Find fastest workflow
            fastest = min(workflow_stats.items(), key=lambda x: x[1]["avg_duration_minutes"])
            performance_analysis["fastest_workflow"] = {
                "workflow_id": fastest[0],
                "avg_duration_minutes": fastest[1]["avg_duration_minutes"]
            }
            
            # Find slowest workflow
            slowest = max(workflow_stats.items(), key=lambda x: x[1]["avg_duration_minutes"])
            performance_analysis["slowest_workflow"] = {
                "workflow_id": slowest[0],
                "avg_duration_minutes": slowest[1]["avg_duration_minutes"]
            }
            
            # Find most reliable workflow
            most_reliable = max(workflow_stats.items(), 
                              key=lambda x: x[1]["successful_executions"] / max(x[1]["total_executions"], 1))
            performance_analysis["most_reliable_workflow"] = {
                "workflow_id": most_reliable[0],
                "success_rate": (most_reliable[1]["successful_executions"] / most_reliable[1]["total_executions"]) * 100
            }
        
        # Generate recommendations
        recommendations = []
        if success_rate < 80:
            recommendations.append("🚨 Low success rate - investigate failing workflows and improve reliability")
        if failed_jobs > 0:
            recommendations.append(f"⚠️ {failed_jobs} workflows failed - review failure patterns and root causes")
        if success_rate >= 95:
            recommendations.append("✅ Excellent workflow reliability - system is production ready")
        
        performance_analysis["recommendations"] = recommendations
        
        return {
            "summary": {
                "total_jobs": total_jobs,
                "completed_jobs": completed_jobs,
                "failed_jobs": failed_jobs,
                "success_rate_percent": round(success_rate, 2),
                "workflows_analyzed": len(workflow_stats)
            },
            "workflow_statistics": workflow_stats,
            "performance_analysis": performance_analysis,
            "job_details": [
                {
                    "job_id": job.job_id,
                    "workflow_id": job.workflow_id,
                    "status": job.status.value,
                    "progress": job.progress,
                    "duration_minutes": (job.completed_at - job.started_at).total_seconds() / 60 
                                      if job.completed_at and job.started_at else None,
                    "error_message": job.error_message
                }
                for job in jobs
            ]
        }
    
    def save_orchestration_report(self, file_path: str, job_ids: List[str] = None):
        """Save orchestration report to file"""
        report = self.generate_orchestration_report(job_ids)
        
        output_path = Path(file_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"📊 Orchestration report saved to: {output_path}")

# Utility Functions
async def run_comprehensive_validation():
    """Run comprehensive validation workflow"""
    engine = TestOrchestrationEngine()
    
    job = await engine.execute_workflow("comprehensive_ai_validation")
    
    # Generate and save report
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    engine.save_orchestration_report(
        f"tests/results/orchestration_comprehensive_{timestamp}.json",
        [job.job_id]
    )
    
    return job

async def run_performance_validation():
    """Run performance validation workflow"""
    engine = TestOrchestrationEngine()
    
    job = await engine.execute_workflow("performance_validation")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    engine.save_orchestration_report(
        f"tests/results/orchestration_performance_{timestamp}.json",
        [job.job_id]
    )
    
    return job

async def run_all_validation_workflows():
    """Run all validation workflows in parallel"""
    engine = TestOrchestrationEngine()
    
    workflows = ["comprehensive_ai_validation", "performance_validation", "edge_case_resilience"]
    jobs = await engine.execute_parallel_workflows(workflows)
    
    # Generate combined report
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    engine.save_orchestration_report(
        f"tests/results/orchestration_all_workflows_{timestamp}.json",
        [job.job_id for job in jobs.values()]
    )
    
    return jobs

if __name__ == "__main__":
    # Run comprehensive validation
    asyncio.run(run_all_validation_workflows())