#!/usr/bin/env python3
"""
Quick AI Systems Validation
Test the current AI systems status and report availability
"""

import sys
import os
import time
import json
from datetime import datetime
from pathlib import Path

# Add project paths
sys.path.insert(0, str(Path(__file__).parent))

def test_ai_systems():
    """Test AI systems and report status"""
    print("🔍 QUICK AI SYSTEMS VALIDATION")
    print("=" * 50)
    
    try:
        # Try to import the orchestration engine
        print("📦 Importing AI Orchestration Engine...")
        from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
        
        print("✅ Successfully imported AI Orchestration Engine")
        
        # Create engine instance
        print("🚀 Initializing AI Orchestration Engine...")
        start_time = time.time()
        engine = AIOrchestrationEngine()
        init_time = time.time() - start_time
        
        print(f"✅ AI Orchestration Engine initialized in {init_time:.2f}s")
        
        # Get performance metrics
        print("📊 Getting performance metrics...")
        metrics = engine.get_performance_metrics()
        
        print(f"\n🎯 AI SYSTEMS STATUS:")
        print(f"   • Total Systems: {metrics.get('total_systems', 0)}")
        print(f"   • Available Systems: {metrics.get('available_systems', 0)}")
        print(f"   • Availability: {metrics.get('availability_percentage', 0):.1f}%")
        print(f"   • Average Performance: {metrics.get('average_performance_score', 0):.2f}")
        print(f"   • GPU Utilization: {metrics.get('gpu_utilization', 0):.1f}%")
        print(f"   • Platform: {metrics.get('platform', 'unknown')}")
        
        # Get system status details
        print("\n🔍 Getting detailed system status...")
        system_status = engine.get_system_status()
        
        # Categorize systems
        available_systems = []
        unavailable_systems = []
        
        for system_name, details in system_status.items():
            if details.get('available', False):
                available_systems.append((system_name, details.get('performance_score', 0)))
            else:
                unavailable_systems.append(system_name)
        
        print(f"\n✅ AVAILABLE SYSTEMS ({len(available_systems)}):")
        for system_name, score in sorted(available_systems, key=lambda x: x[1], reverse=True)[:10]:
            print(f"   • {system_name} (score: {score:.2f})")
        if len(available_systems) > 10:
            print(f"   • ... and {len(available_systems) - 10} more")
        
        if unavailable_systems:
            print(f"\n❌ UNAVAILABLE SYSTEMS ({len(unavailable_systems)}):")
            for system_name in unavailable_systems[:10]:
                print(f"   • {system_name}")
            if len(unavailable_systems) > 10:
                print(f"   • ... and {len(unavailable_systems) - 10} more")
        
        # Test health check functionality
        print(f"\n🩺 Running health check...")
        health_check = engine.health_check()
        
        print(f"   • Overall Status: {health_check.get('overall_status', 'unknown').upper()}")
        print(f"   • Healthy Systems: {health_check.get('summary', {}).get('healthy_systems', 0)}")
        print(f"   • Warning Systems: {health_check.get('summary', {}).get('warning_systems', 0)}")
        print(f"   • Critical Systems: {health_check.get('summary', {}).get('critical_systems', 0)}")
        
        # Check if restart is needed
        availability = metrics.get('availability_percentage', 0)
        critical_systems = health_check.get('summary', {}).get('critical_systems', 0)
        
        if availability < 70 or critical_systems > 10:
            print(f"\n🔧 Attempting to restart failed systems...")
            restart_report = engine.restart_failed_systems()
            
            print(f"📊 RESTART RESULTS:")
            print(f"   • Attempted: {restart_report['summary']['total_attempted']}")
            print(f"   • Successful: {restart_report['summary']['successful']}")
            print(f"   • Failed: {restart_report['summary']['failed']}")
            print(f"   • Success Rate: {restart_report['summary']['success_rate']:.1f}%")
            
            # Get updated metrics
            updated_metrics = engine.get_performance_metrics()
            new_availability = updated_metrics.get('availability_percentage', 0)
            improvement = new_availability - availability
            
            print(f"\n📈 POST-RESTART STATUS:")
            print(f"   • Availability: {availability:.1f}% → {new_availability:.1f}%")
            print(f"   • Improvement: {'+' if improvement >= 0 else ''}{improvement:.1f}%")
            
            availability = new_availability
        
        # Final assessment
        print(f"\n🎯 FINAL ASSESSMENT:")
        if availability >= 90:
            print(f"   ✅ EXCELLENT: {availability:.1f}% availability (Target achieved!)")
            status = "excellent"
        elif availability >= 70:
            print(f"   ✅ GOOD: {availability:.1f}% availability (Acceptable performance)")
            status = "good"
        elif availability >= 50:
            print(f"   ⚠️  FAIR: {availability:.1f}% availability (Needs improvement)")
            status = "fair"
        else:
            print(f"   ❌ POOR: {availability:.1f}% availability (Critical attention needed)")
            status = "poor"
        
        # Save results
        results = {
            "timestamp": datetime.now().isoformat(),
            "validation_type": "quick_validation",
            "initialization_time": init_time,
            "metrics": metrics,
            "health_check": health_check,
            "available_systems_count": len(available_systems),
            "unavailable_systems_count": len(unavailable_systems),
            "status_assessment": status,
            "availability_percentage": availability
        }
        
        results_file = f"ai_validation_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n📄 Results saved to: {results_file}")
        print("=" * 50)
        
        return results
        
    except ImportError as e:
        print(f"❌ Failed to import AI systems: {e}")
        print("   • Check if the orchestration engine is properly installed")
        print("   • Verify Python path configuration")
        return {"error": "import_failed", "details": str(e)}
        
    except Exception as e:
        print(f"❌ Validation failed: {e}")
        import traceback
        traceback.print_exc()
        return {"error": "validation_failed", "details": str(e)}

if __name__ == "__main__":
    results = test_ai_systems()
    
    # Exit with appropriate code
    if "error" in results:
        sys.exit(1)
    elif results.get("availability_percentage", 0) >= 90:
        sys.exit(0)  # Success
    else:
        sys.exit(2)  # Partial success