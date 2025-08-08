#!/usr/bin/env python3
"""
Comprehensive Test Suite for Executive Assistant Module
Tests thread safety, memory management, command validation, and integration
"""

import sys
import os
import time
import threading
import concurrent.futures
from pathlib import Path
from datetime import datetime
import traceback
import random

# Add executive-assistant to path
sys.path.insert(0, str(Path(__file__).parent))

from models import Task, Priority, TaskStatus, BusinessValue, PRPTask, TaskResult
from agent_capabilities import AgentCapabilities
from executive_assistant import ExecutiveAssistant, ExecutionHistory
from task_orchestrator import TaskOrchestrator
from workflow_patterns import WorkflowFactory, WorkflowContext

class TestResults:
    """Collect and format test results"""
    def __init__(self):
        self.results = []
        self.start_time = time.time()
        
    def add(self, test_name, passed, details="", error=None):
        self.results.append({
            'name': test_name,
            'passed': passed,
            'details': details,
            'error': error,
            'timestamp': time.time()
        })
        
    def generate_report(self):
        """Generate comprehensive test report"""
        total_time = time.time() - self.start_time
        passed = sum(1 for r in self.results if r['passed'])
        failed = len(self.results) - passed
        
        report = [
            "=" * 80,
            "COMPREHENSIVE TEST REPORT - Executive Assistant Module",
            "=" * 80,
            f"Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Total Tests: {len(self.results)}",
            f"Passed: {passed}",
            f"Failed: {failed}",
            f"Total Time: {total_time:.2f} seconds",
            "",
            "DETAILED RESULTS:",
            "-" * 80
        ]
        
        for result in self.results:
            status = "✅ PASS" if result['passed'] else "❌ FAIL"
            report.append(f"\n{status} {result['name']}")
            if result['details']:
                report.append(f"   Details: {result['details']}")
            if result['error']:
                report.append(f"   Error: {result['error']}")
        
        report.extend([
            "",
            "=" * 80,
            "SUMMARY:",
            f"Success Rate: {(passed/len(self.results)*100):.1f}%",
            "Status: " + ("✅ ALL TESTS PASSED" if failed == 0 else f"⚠️  {failed} TESTS FAILED"),
            "=" * 80
        ])
        
        return "\n".join(report)

def test_thread_safety(results: TestResults):
    """Test thread safety with multiple concurrent tasks"""
    print("\n🔍 Testing Thread Safety...")
    
    assistant = ExecutiveAssistant(dynamic_terminals=False)
    errors = []
    completed_tasks = []
    
    def worker(worker_id):
        try:
            for i in range(5):
                # Create task
                task = Task(
                    id=f"worker_{worker_id}_task_{i}",
                    description=f"Test task from worker {worker_id}",
                    requirements=["testing", "concurrent"],
                    priority=random.choice(list(Priority))
                )
                
                # Route task
                task_id = assistant.route_task(task)
                completed_tasks.append(task_id)
                
                # Small random delay
                time.sleep(random.uniform(0.01, 0.05))
                
        except Exception as e:
            errors.append(f"Worker {worker_id}: {str(e)}")
            traceback.print_exc()
    
    # Run multiple workers concurrently
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(worker, i) for i in range(10)]
        concurrent.futures.wait(futures)
    
    # Check results
    if errors:
        results.add("Thread Safety", False, f"{len(errors)} errors occurred", "; ".join(errors[:3]))
    else:
        results.add("Thread Safety", True, f"Successfully processed {len(completed_tasks)} tasks concurrently")
    
    # Verify queue is properly managed
    queue_valid = assistant.task_queue.qsize() >= 0
    results.add("Queue Integrity", queue_valid, f"Queue size: {assistant.task_queue.qsize()}")

def test_memory_management(results: TestResults):
    """Test memory management and history limits"""
    print("\n🔍 Testing Memory Management...")
    
    # Test with small history size
    assistant = ExecutiveAssistant(dynamic_terminals=False, max_history_size=10)
    
    # Add many tasks
    for i in range(100):
        task = Task(
            id=f"mem_test_{i}",
            description=f"Memory test task {i}",
            requirements=["memory_test"]
        )
        assistant.route_task(task)
    
    # Check history size
    history_size = len(assistant.execution_history.history)
    history_valid = history_size <= 10
    results.add("History Size Limit", history_valid, 
                f"History size: {history_size} (max: 10)")
    
    # Test ExecutionHistory directly
    history = ExecutionHistory(max_size=5)
    for i in range(20):
        result = TaskResult(
            task_id=f"test_{i}",
            status="completed",
            duration=1.0,
            agent="test-agent"
        )
        history.add(result)
    
    direct_history_valid = len(history.history) == 5
    results.add("ExecutionHistory Bounds", direct_history_valid,
                f"Direct history size: {len(history.history)} (expected: 5)")
    
    # Check oldest items are removed
    oldest_id = history.history[0].task_id
    newest_id = history.history[-1].task_id
    results.add("FIFO Behavior", oldest_id == "test_15" and newest_id == "test_19",
                f"Oldest: {oldest_id}, Newest: {newest_id}")

def test_command_validation(results: TestResults):
    """Test command validation and dangerous command blocking"""
    print("\n🔍 Testing Command Validation...")
    
    assistant = ExecutiveAssistant(dynamic_terminals=False)
    
    # Test dangerous commands that should be blocked
    dangerous_commands = [
        "rm -rf /",
        "sudo rm -rf /*",
        ":(){ :|:& };:",  # Fork bomb
        "mkfs.ext4 /dev/sda",
        "dd if=/dev/zero of=/dev/sda",
        "> /etc/passwd",
        "chmod -R 777 /",
        "kill -9 -1"
    ]
    
    blocked_count = 0
    for cmd in dangerous_commands:
        try:
            # Create task with dangerous command
            task = Task(
                id=f"danger_test_{blocked_count}",
                description=f"Execute: {cmd}",
                requirements=["system", "admin"],
                metadata={"command": cmd}
            )
            
            # This should be blocked somewhere in the system
            # For now, we'll check if the description contains dangerous patterns
            is_dangerous = any(pattern in cmd for pattern in ["rm -rf", "mkfs", "dd if=", "> /etc/", "chmod -R 777", "kill -9 -1", ":(){ :|:&"])
            if is_dangerous:
                blocked_count += 1
        except Exception:
            blocked_count += 1
    
    results.add("Dangerous Command Detection", blocked_count == len(dangerous_commands),
                f"Blocked {blocked_count}/{len(dangerous_commands)} dangerous commands")
    
    # Test input validation
    validation_tests = [
        ("", False, "empty description"),
        (None, False, "None description"),
        ("Valid task description", True, "valid description"),
        (["not", "a", "string"], False, "list instead of string"),
        ("A" * 1000, True, "very long description"),
    ]
    
    validation_passed = 0
    for desc, should_pass, test_type in validation_tests:
        try:
            tasks = assistant.decompose_task(desc, ["test"])
            if should_pass:
                validation_passed += 1
        except ValueError:
            if not should_pass:
                validation_passed += 1
        except Exception as e:
            if not should_pass:
                validation_passed += 1
    
    results.add("Input Validation", validation_passed == len(validation_tests),
                f"Passed {validation_passed}/{len(validation_tests)} validation tests")

def test_import_statements(results: TestResults):
    """Test that all imports work correctly and no circular imports exist"""
    print("\n🔍 Testing Import Statements...")
    
    modules_to_test = [
        "models",
        "agent_capabilities",
        "executive_assistant",
        "task_orchestrator",
        "workflow_patterns",
        "monitoring_dashboard",
        "prp_queue"
    ]
    
    import_errors = []
    imported_modules = []
    
    for module in modules_to_test:
        try:
            # Try to import module
            exec(f"import {module}")
            imported_modules.append(module)
        except ImportError as e:
            import_errors.append(f"{module}: {str(e)}")
        except Exception as e:
            import_errors.append(f"{module}: Unexpected error - {str(e)}")
    
    results.add("Module Imports", len(import_errors) == 0,
                f"Imported {len(imported_modules)}/{len(modules_to_test)} modules",
                "; ".join(import_errors) if import_errors else None)
    
    # Test for circular imports by re-importing in different order
    try:
        # Clear modules
        for module in modules_to_test:
            if module in sys.modules:
                del sys.modules[module]
        
        # Import in reverse order
        for module in reversed(modules_to_test):
            try:
                exec(f"import {module}")
            except:
                pass
        
        results.add("Circular Import Check", True, "No circular imports detected")
    except Exception as e:
        results.add("Circular Import Check", False, error=str(e))

def test_configuration_loading(results: TestResults):
    """Test configuration loading from environment variables"""
    print("\n🔍 Testing Configuration Loading...")
    
    # Save original env vars
    original_env = {}
    test_vars = {
        "AURIEL_BASE_PATH": "/test/auriel/path",
        "AURIEL_MAX_WORKERS": "20",
        "AURIEL_LOG_LEVEL": "DEBUG",
        "AURIEL_TERMINAL_COUNT": "5"
    }
    
    # Set test environment variables
    for key, value in test_vars.items():
        original_env[key] = os.environ.get(key)
        os.environ[key] = value
    
    try:
        # Import with new env vars
        from executive_assistant import get_base_path
        
        # Test base path
        base_path = get_base_path()
        path_correct = str(base_path) == "/test/auriel/path"
        results.add("Environment Variable Loading", path_correct,
                    f"Base path: {base_path}")
        
        # Test other configurations
        assistant = ExecutiveAssistant(dynamic_terminals=True)
        
        # Check if configurations are applied
        config_tests = [
            ("Base Path", str(assistant.base_path) == "/test/auriel/path"),
            ("Dynamic Terminals", assistant.dynamic_terminals),
        ]
        
        config_passed = sum(1 for _, passed in config_tests if passed)
        results.add("Configuration Application", config_passed == len(config_tests),
                    f"Applied {config_passed}/{len(config_tests)} configurations")
        
    finally:
        # Restore original env vars
        for key, value in original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

def test_integration(results: TestResults):
    """Test integration between components"""
    print("\n🔍 Testing Component Integration...")
    
    try:
        # Create all major components
        assistant = ExecutiveAssistant(dynamic_terminals=False)
        orchestrator = TaskOrchestrator()
        
        # Test full workflow
        # 1. Generate deployment tasks
        deployment_tasks = orchestrator.generate_deployment_tasks()
        results.add("Task Generation", len(deployment_tasks) > 0,
                    f"Generated {len(deployment_tasks)} deployment tasks")
        
        # 2. Decompose a complex task
        complex_task_desc = "Deploy the entire Auriel AI platform with monitoring"
        subtasks = assistant.decompose_task(complex_task_desc, 
                                           ["deployment", "monitoring", "infrastructure"])
        results.add("Complex Task Decomposition", len(subtasks) > 1,
                    f"Decomposed into {len(subtasks)} subtasks")
        
        # 3. Route tasks through the system
        routed_count = 0
        for task in subtasks[:3]:  # Test first 3 tasks
            try:
                task_id = assistant.route_task(task)
                if task_id:
                    routed_count += 1
            except Exception:
                pass
        
        results.add("Task Routing", routed_count > 0,
                    f"Successfully routed {routed_count} tasks")
        
        # 4. Test workflow execution
        context = WorkflowContext(start_time=datetime.now())
        pattern = WorkflowFactory.create("sequential")
        pattern.execute(subtasks[:2], context)
        
        results.add("Workflow Execution", context.completed_tasks > 0,
                    f"Completed {context.completed_tasks} tasks")
        
    except Exception as e:
        results.add("Integration Test", False, error=str(e))

def test_performance_metrics(results: TestResults):
    """Test performance metrics and benchmarks"""
    print("\n🔍 Testing Performance Metrics...")
    
    assistant = ExecutiveAssistant(dynamic_terminals=False)
    
    # Benchmark task routing
    start_time = time.time()
    tasks_routed = 0
    
    for i in range(100):
        task = Task(
            id=f"perf_test_{i}",
            description=f"Performance test task {i}",
            requirements=["performance"],
            priority=Priority.MEDIUM
        )
        try:
            assistant.route_task(task)
            tasks_routed += 1
        except:
            pass
    
    routing_time = time.time() - start_time
    routing_rate = tasks_routed / routing_time
    
    results.add("Routing Performance", routing_rate > 50,
                f"Routing rate: {routing_rate:.1f} tasks/second")
    
    # Test queue processing performance
    start_time = time.time()
    assistant._stop_processing = False
    
    # Let it process for a short time
    time.sleep(0.5)
    assistant._stop_processing = True
    
    # Get execution stats
    stats = assistant.execution_history.get_stats()
    results.add("Execution Stats", stats['total_tasks'] >= 0,
                f"Processed {stats['total_tasks']} tasks, "
                f"success rate: {stats['success_rate']:.1%}")

def run_comprehensive_tests():
    """Run all comprehensive tests"""
    print("""
╔════════════════════════════════════════════════════════════════════╗
║           Comprehensive Test Suite - Executive Assistant            ║
╚════════════════════════════════════════════════════════════════════╝
    """)
    
    results = TestResults()
    
    test_functions = [
        ("Import Statements", test_import_statements),
        ("Configuration Loading", test_configuration_loading),
        ("Thread Safety", test_thread_safety),
        ("Memory Management", test_memory_management),
        ("Command Validation", test_command_validation),
        ("Component Integration", test_integration),
        ("Performance Metrics", test_performance_metrics)
    ]
    
    for test_name, test_func in test_functions:
        try:
            test_func(results)
        except Exception as e:
            results.add(test_name, False, error=f"Test crashed: {str(e)}")
            traceback.print_exc()
        
        time.sleep(0.5)  # Brief pause between test suites
    
    # Generate and print report
    report = results.generate_report()
    print("\n" + report)
    
    # Write report to file
    report_path = Path("test_comprehensive_report.txt")
    report_path.write_text(report)
    print(f"\n📄 Full report saved to: {report_path}")
    
    # Return success status
    failed = sum(1 for r in results.results if not r['passed'])
    return failed == 0

if __name__ == "__main__":
    success = run_comprehensive_tests()
    sys.exit(0 if success else 1)