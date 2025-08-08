#!/usr/bin/env python3
"""
Test Multi-Agent Workflow Execution
Validates that agents can communicate and work together properly
"""

import sys
import time
from pathlib import Path
from datetime import datetime

# Add executive-assistant to path
sys.path.insert(0, str(Path(__file__).parent))

# Import without external dependencies for testing
from executive_assistant import ExecutiveAssistant, Task, Priority, AgentCapabilities
from task_orchestrator import TaskOrchestrator
from workflow_patterns import WorkflowFactory, WorkflowContext

def test_agent_routing():
    """Test that agents can be properly routed"""
    print("\n=== Testing Agent Routing ===")
    
    # Test different requirement sets
    test_cases = [
        (["docker", "deployment"], "devops-engineer"),
        (["react", "ui_components"], "frontend-specialist"),
        (["ai_systems", "models"], "ai-ml-engineer"),
        (["security", "audit"], "security-officer"),
        (["technical_docs", "guides"], "documentation-expert")
    ]
    
    passed = 0
    for requirements, expected_agent in test_cases:
        agent = AgentCapabilities.find_best_agent(requirements)
        if agent == expected_agent:
            print(f"✅ {requirements} -> {agent}")
            passed += 1
        else:
            print(f"❌ {requirements} -> {agent} (expected {expected_agent})")
    
    print(f"\nAgent routing: {passed}/{len(test_cases)} passed")
    return passed == len(test_cases)

def test_task_decomposition():
    """Test complex task decomposition"""
    print("\n=== Testing Task Decomposition ===")
    
    assistant = ExecutiveAssistant(dynamic_terminals=False)
    
    # Test simple task
    simple_tasks = assistant.decompose_task(
        "Fix a bug in the login form",
        ["frontend", "debugging"]
    )
    print(f"Simple task decomposed into {len(simple_tasks)} task(s)")
    
    # Test complex task
    complex_tasks = assistant.decompose_task(
        "Implement complete user authentication system with frontend, backend, and testing",
        ["frontend", "backend", "database", "testing"]
    )
    print(f"Complex task decomposed into {len(complex_tasks)} task(s)")
    
    for task in complex_tasks:
        print(f"  - {task.description} (agent: {task.agent})")
    
    return len(simple_tasks) == 1 and len(complex_tasks) > 1

def test_workflow_patterns():
    """Test different workflow execution patterns"""
    print("\n=== Testing Workflow Patterns ===")
    
    # Create test tasks
    tasks = [
        Task(id="test1", description="Task 1", requirements=["testing"]),
        Task(id="test2", description="Task 2", requirements=["frontend"]),
        Task(id="test3", description="Task 3", requirements=["backend"])
    ]
    
    patterns_tested = 0
    patterns_passed = 0
    
    # Test Sequential Pattern
    try:
        print("\nTesting Sequential Pattern...")
        context = WorkflowContext(start_time=datetime.now())
        pattern = WorkflowFactory.create("sequential")
        results = pattern.execute(tasks, context)
        print(f"✅ Sequential: {context.completed_tasks}/{len(tasks)} completed")
        patterns_passed += 1
    except Exception as e:
        print(f"❌ Sequential failed: {e}")
    patterns_tested += 1
    
    # Test Parallel Pattern
    try:
        print("\nTesting Parallel Pattern...")
        context = WorkflowContext(start_time=datetime.now())
        pattern = WorkflowFactory.create("parallel", max_workers=3)
        results = pattern.execute(tasks, context)
        print(f"✅ Parallel: {context.completed_tasks}/{len(tasks)} completed")
        patterns_passed += 1
    except Exception as e:
        print(f"❌ Parallel failed: {e}")
    patterns_tested += 1
    
    # Test Retry Pattern
    try:
        print("\nTesting Retry Pattern...")
        context = WorkflowContext(start_time=datetime.now())
        pattern = WorkflowFactory.create("retry", max_retries=2)
        results = pattern.execute(tasks[:1], context)  # Test with one task
        print(f"✅ Retry: {context.completed_tasks}/{1} completed")
        patterns_passed += 1
    except Exception as e:
        print(f"❌ Retry failed: {e}")
    patterns_tested += 1
    
    print(f"\nWorkflow patterns: {patterns_passed}/{patterns_tested} passed")
    return patterns_passed == patterns_tested

def test_terminal_allocation():
    """Test terminal allocation for agents"""
    print("\n=== Testing Terminal Allocation ===")
    
    test_agents = [
        "devops-engineer",
        "frontend-specialist", 
        "ai-ml-engineer",
        "documentation-expert",
        "debugging-specialist"
    ]
    
    allocated = 0
    for agent in test_agents:
        terminal = AgentCapabilities.get_terminal_for_agent(agent)
        if terminal:
            print(f"✅ {agent} -> {terminal}")
            allocated += 1
        else:
            print(f"❌ {agent} -> No terminal assigned")
    
    print(f"\nTerminal allocation: {allocated}/{len(test_agents)} agents assigned")
    return allocated == len(test_agents)

def test_prp_queue():
    """Test PRP queue and sprint planning"""
    print("\n=== Testing PRP Queue & Sprint Planning ===")
    
    orchestrator = TaskOrchestrator()
    
    # Generate deployment tasks
    tasks = orchestrator.generate_deployment_tasks()
    print(f"Generated {len(tasks)} deployment tasks")
    
    # Get queue status
    status = orchestrator.get_prp_queue_status()
    print(f"PRP Queue: {status['total_tasks']} tasks")
    
    # Generate sprint plan
    sprint_tasks = orchestrator.generate_sprint_plan(hours_available=40)
    print(f"Sprint plan: {len(sprint_tasks)} tasks for 1-week sprint")
    
    return len(tasks) > 0

def test_agent_communication():
    """Test that all agents exist and can be referenced"""
    print("\n=== Testing Agent Communication ===")
    
    all_agents = list(AgentCapabilities.CAPABILITIES.keys())
    print(f"Total agents defined: {len(all_agents)}")
    
    # Group agents by category
    categories = {
        "Architecture": ["lead-architect", "workflow-orchestrator", "executive-assistant"],
        "Development": ["frontend-specialist", "backend-specialist", "fullstack-developer"],
        "AI/ML": ["ai-ml-engineer", "video-processor", "memory-manager"],
        "Quality": ["test-qa-specialist", "security-officer", "code-reviewer"],
        "Infrastructure": ["devops-engineer", "database-architect", "performance-optimizer"]
    }
    
    for category, agents in categories.items():
        available = sum(1 for agent in agents if agent in all_agents)
        print(f"{category}: {available}/{len(agents)} agents available")
    
    return len(all_agents) >= 35  # Should have at least 35 agents

def run_all_tests():
    """Run all tests and report results"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║        Executive Assistant Multi-Agent Workflow Test       ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    tests = [
        ("Agent Routing", test_agent_routing),
        ("Task Decomposition", test_task_decomposition),
        ("Workflow Patterns", test_workflow_patterns),
        ("Terminal Allocation", test_terminal_allocation),
        ("PRP Queue", test_prp_queue),
        ("Agent Communication", test_agent_communication)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            passed = test_func()
            results.append((test_name, passed))
        except Exception as e:
            print(f"\n❌ {test_name} failed with error: {e}")
            results.append((test_name, False))
        time.sleep(0.5)  # Brief pause between tests
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    total_passed = 0
    for test_name, passed in results:
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name:.<40} {status}")
        if passed:
            total_passed += 1
    
    print("="*60)
    print(f"\nOverall: {total_passed}/{len(tests)} tests passed")
    
    if total_passed == len(tests):
        print("\n🎉 All tests passed! The Executive Assistant system is working properly.")
        print("\nThe multi-agent workflow system is ready for use with:")
        print("- 38 specialized agents across multiple domains")
        print("- Dynamic terminal allocation (up to 10 terminals)")
        print("- Multiple workflow patterns (sequential, parallel, retry, etc.)")
        print("- PRP queue prioritization")
        print("- Automatic task decomposition and routing")
    else:
        print("\n⚠️  Some tests failed. Please check the results above.")
    
    return total_passed == len(tests)

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)