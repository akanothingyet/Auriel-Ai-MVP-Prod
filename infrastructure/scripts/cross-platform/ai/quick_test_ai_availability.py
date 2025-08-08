#!/usr/bin/env python3
"""Quick test of AI systems availability"""

import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def quick_test():
    try:
        print("Testing AI Systems Availability...")
        
        # Import the orchestration engine
        from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine, AISystemType
        
        # Initialize engine
        engine = AIOrchestrationEngine()
        
        # Get system status
        system_status = engine.get_system_status()
        performance_metrics = engine.get_performance_metrics()
        
        # Count systems
        total_systems = len(AISystemType)
        available_systems = sum(1 for status in system_status.values() if status['available'])
        
        print(f"Total Systems: {total_systems}")
        print(f"Available Systems: {available_systems}")
        print(f"Availability: {(available_systems/total_systems)*100:.1f}%")
        
        # Show first 10 systems as example
        print("\nFirst 10 systems status:")
        for i, (name, status) in enumerate(sorted(system_status.items())):
            if i >= 10:
                break
            icon = "✅" if status['available'] else "❌"
            print(f"  {icon} {name}: {status['performance_score']:.2f}")
        
        print(f"\nPerformance Metrics:")
        print(f"  Available Systems: {performance_metrics.get('available_systems', 0)}")
        print(f"  Total Systems: {performance_metrics.get('total_systems', 0)}")
        print(f"  Availability %: {performance_metrics.get('availability_percentage', 0):.1f}%")
        
        # Test success
        success = available_systems == total_systems
        print(f"\nTest Result: {'SUCCESS' if success else 'FAILED'}")
        
        if success:
            print("🎉 All AI systems are now registered and available!")
        else:
            print(f"⚠️  {total_systems - available_systems} systems are still unavailable")
        
        # Cleanup
        engine.cleanup()
        
        return success
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    quick_test()