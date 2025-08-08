#!/usr/bin/env python3
"""
Test AI Systems Activation
========================

This script tests whether all 52 AI systems are properly activated
and provides a detailed report on system status.
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.agents.ai_ml.orchestration.ai_orchestration_engine_v2 import AIOrchestrationEngineV2
from backend.agents.ai_ml.orchestration.ai_systems_registry import ai_systems_registry
from backend.agents.ai_ml.ai_systems_integration import AISystemsIntegrationCoordinator
from backend.core.database.postgres_config import get_database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_ai_systems_activation():
    """Test AI systems activation and provide detailed report."""
    print("\n" + "="*80)
    print("AI SYSTEMS ACTIVATION TEST")
    print("="*80 + "\n")
    
    # Test 1: Registry Configuration
    print("1. Testing AI Systems Registry...")
    print("-" * 60)
    
    registry_stats = ai_systems_registry.get_system_stats()
    print(f"Total Registered Systems: {registry_stats['total_systems']}")
    print(f"Implemented Systems: {registry_stats['implemented_systems']}")
    print(f"Implementation Rate: {registry_stats['implementation_rate']:.1f}%")
    print(f"GPU Required Systems: {registry_stats['gpu_required_systems']}")
    
    print("\nSystems by Category:")
    for category, count in registry_stats['categories'].items():
        print(f"  - {category.upper()}: {count} systems")
    
    # Test 2: Orchestration Engine V2
    print("\n2. Testing AI Orchestration Engine V2...")
    print("-" * 60)
    
    try:
        engine = AIOrchestrationEngineV2()
        system_status = engine.get_system_status()
        
        print(f"System Ready: {system_status['system_ready']}")
        print(f"Total Systems Target: {system_status['total_systems_target']}")
        print(f"Systems Loaded: {system_status['systems_loaded']}")
        print(f"Systems Available: {system_status['systems_available']}")
        print(f"System Health: {system_status['system_health']:.1f}%")
        print(f"Batch Processing: {system_status['batch_processing_available']}")
        print(f"Production Pipeline: {system_status['production_pipeline_available']}")
        print(f"GPU Available: {system_status['gpu_available']}")
        
        print("\nCategory Status:")
        for category, status in system_status['category_status'].items():
            print(f"  - {category.upper()}: {status['loaded']}/{status['total']} ({status['percentage']:.1f}%)")
        
        # Test 3: AI Health Check
        print("\n3. Testing AI Systems Health...")
        print("-" * 60)
        
        health_report = engine.get_ai_systems_health()
        print(f"Overall Health: {health_report['overall_health'].upper()}")
        print(f"Issues Found: {len(health_report['issues'])}")
        
        if health_report['issues']:
            print("\nIssues:")
            for issue in health_report['issues'][:5]:  # Show first 5 issues
                print(f"  - {issue}")
        
        # Count system states
        states = {'healthy': 0, 'degraded': 0, 'unhealthy': 0, 'offline': 0}
        for system, info in health_report['systems'].items():
            states[info['status']] += 1
        
        print("\nSystem States:")
        for state, count in states.items():
            print(f"  - {state.upper()}: {count} systems")
        
    except Exception as e:
        print(f"ERROR: Failed to initialize Orchestration Engine V2: {e}")
        print("Falling back to original engine...")
    
    # Test 4: Integration Coordinator
    print("\n4. Testing AI Systems Integration Coordinator...")
    print("-" * 60)
    
    try:
        database = get_database()
        coordinator = AISystemsIntegrationCoordinator(database_client=database)
        coordinator_status = coordinator.get_system_status()
        
        print(f"Integration Status: {coordinator_status['integration_status']}")
        print(f"AI Systems Count: {coordinator_status['ai_systems_count']}")
        print(f"Active Jobs: {coordinator_status['active_jobs']}")
        
        ai_health = coordinator_status['performance_metrics']['ai_systems_health']
        print(f"\nAI Systems Health:")
        print(f"  - Total Systems: {ai_health['total_systems']}")
        print(f"  - Active Systems: {ai_health['active_systems']}")
        print(f"  - System Availability: {ai_health['system_availability']:.1f}%")
        
        print("\nCapabilities:")
        for capability, enabled in coordinator_status['capabilities'].items():
            status = "✓" if enabled else "✗"
            print(f"  {status} {capability}")
        
    except Exception as e:
        print(f"ERROR: Failed to initialize Integration Coordinator: {e}")
    
    # Test 5: Performance Metrics
    print("\n5. Performance Summary...")
    print("-" * 60)
    
    if 'engine' in locals():
        perf_metrics = engine.performance_metrics
        if perf_metrics:
            print("Performance Metrics:")
            for metric, value in perf_metrics.items():
                print(f"  - {metric}: {value}")
    
    # Final Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    if 'system_status' in locals():
        success_rate = (system_status['systems_available'] / system_status['total_systems_target']) * 100
        
        if success_rate >= 90:
            print("✅ EXCELLENT: AI systems are properly activated!")
            print(f"   {system_status['systems_available']}/{system_status['total_systems_target']} systems active ({success_rate:.1f}%)")
        elif success_rate >= 70:
            print("🟨 GOOD: Most AI systems are activated")
            print(f"   {system_status['systems_available']}/{system_status['total_systems_target']} systems active ({success_rate:.1f}%)")
        elif success_rate >= 50:
            print("🟧 FAIR: Many AI systems are activated but some are missing")
            print(f"   {system_status['systems_available']}/{system_status['total_systems_target']} systems active ({success_rate:.1f}%)")
        else:
            print("❌ POOR: Most AI systems are not properly activated")
            print(f"   {system_status['systems_available']}/{system_status['total_systems_target']} systems active ({success_rate:.1f}%)")
        
        print("\nRecommendations:")
        if success_rate < 100:
            missing = system_status['total_systems_target'] - system_status['systems_available']
            print(f"  - {missing} systems are using functional mocks")
            print("  - Check implementation status of missing systems")
            print("  - Review load errors in logs for specific issues")
            print("  - Ensure all dependencies are installed")
    else:
        print("❌ ERROR: Could not complete system activation test")
    
    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    # Run the test
    asyncio.run(test_ai_systems_activation())