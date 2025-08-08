#!/usr/bin/env python3
"""
Emergency AI Systems Diagnostic Script
Quickly diagnose and attempt to fix the failing AI systems
"""

import os
import sys
import json
import time
import asyncio
import logging
from datetime import datetime
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def diagnose_ai_systems():
    """Run emergency AI systems diagnosis."""
    print("=" * 60)
    print("AURIEL AI SYSTEMS EMERGENCY DIAGNOSTIC")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()

    try:
        # Import the health monitor
        from backend.agents.ai_ml.ai_systems_health_monitor import AISystemsHealthMonitor
        
        # Create health monitor instance
        monitor = AISystemsHealthMonitor()
        
        print("🔍 Initializing AI health monitor...")
        
        # Run comprehensive health check
        health_data = await monitor.run_single_check()
        
        if 'error' in health_data:
            print(f"❌ Failed to run health check: {health_data['error']}")
            return False
        
        # Generate and display report
        report = monitor.generate_health_report(health_data)
        print(report)
        
        # Save detailed report
        report_file = f"ai_systems_emergency_diagnostic_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(health_data, f, indent=2)
        
        print(f"📄 Detailed diagnostic report saved to: {report_file}")
        
        # Check if we need emergency restart
        availability = health_data['summary']['availability_percentage']
        critical_systems = health_data['summary']['critical_systems']
        
        print(f"\n🎯 DIAGNOSIS SUMMARY:")
        print(f"   • Availability: {availability:.1f}%")
        print(f"   • Critical Systems: {critical_systems}")
        print(f"   • Overall Status: {health_data['overall_status'].upper()}")
        
        # Emergency restart if needed
        if availability < 50 or critical_systems > 20:
            print(f"\n🚨 CRITICAL CONDITION DETECTED!")
            print(f"   • Only {availability:.1f}% of AI systems are available")
            print(f"   • {critical_systems} systems are in critical state")
            print(f"\n🔧 Attempting emergency restart of failed systems...")
            
            restart_report = await monitor.restart_failed_systems()
            
            print(f"\n📊 RESTART RESULTS:")
            print(f"   • Attempted: {restart_report['summary']['total_attempted']}")
            print(f"   • Successful: {restart_report['summary']['successful']}")
            print(f"   • Failed: {restart_report['summary']['failed']}")
            print(f"   • Success Rate: {restart_report['summary']['success_rate']:.1f}%")
            
            # Run another health check to see improvement
            print(f"\n🔍 Running post-restart health check...")
            time.sleep(3)  # Give systems time to initialize
            
            post_restart_health = await monitor.perform_comprehensive_health_check()
            new_availability = post_restart_health['summary']['availability_percentage']
            new_critical = post_restart_health['summary']['critical_systems']
            
            print(f"\n📈 POST-RESTART STATUS:")
            print(f"   • Availability: {availability:.1f}% → {new_availability:.1f}%")
            print(f"   • Critical Systems: {critical_systems} → {new_critical}")
            
            improvement = new_availability - availability
            if improvement > 0:
                print(f"   • ✅ Improvement: +{improvement:.1f}%")
            else:
                print(f"   • ❌ No improvement detected")
        
        else:
            print(f"\n✅ SYSTEMS STATUS ACCEPTABLE")
            print(f"   • Availability ({availability:.1f}%) is above critical threshold")
            
        # Specific failing systems analysis
        if 'system_details' in health_data:
            critical_systems_list = []
            warning_systems_list = []
            
            for system_name, details in health_data['system_details'].items():
                if details['status'] == 'critical':
                    critical_systems_list.append(system_name)
                elif details['status'] == 'warning':
                    warning_systems_list.append(system_name)
            
            if critical_systems_list:
                print(f"\n🔴 CRITICAL SYSTEMS ({len(critical_systems_list)}):")
                for system in critical_systems_list[:10]:  # Show first 10
                    print(f"   • {system}")
                if len(critical_systems_list) > 10:
                    print(f"   • ... and {len(critical_systems_list) - 10} more")
            
            if warning_systems_list:
                print(f"\n🟡 WARNING SYSTEMS ({len(warning_systems_list)}):")
                for system in warning_systems_list[:5]:  # Show first 5
                    print(f"   • {system}")
                if len(warning_systems_list) > 5:
                    print(f"   • ... and {len(warning_systems_list) - 5} more")
        
        # Recommendations
        if health_data.get('recommendations'):
            print(f"\n💡 RECOMMENDATIONS:")
            for rec in health_data['recommendations']:
                print(f"   • {rec}")
        
        print("\n" + "=" * 60)
        print("DIAGNOSTIC COMPLETE")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"❌ Diagnostic failed with error: {e}")
        logger.exception("Full error details:")
        return False

async def main():
    """Main diagnostic function."""
    success = await diagnose_ai_systems()
    
    if not success:
        print("\n🆘 EMERGENCY FALLBACK DIAGNOSTIC")
        print("Attempting basic system checks...")
        
        # Basic checks without the health monitor
        try:
            # Check if orchestration engine can be imported
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            print("✅ AI Orchestration Engine import successful")
            
            # Try to create an instance
            engine = AIOrchestrationEngine()
            print("✅ AI Orchestration Engine instance created")
            
            # Get basic status
            status = engine.get_system_status()
            performance = engine.get_performance_metrics()
            
            print(f"\n📊 BASIC STATUS:")
            print(f"   • Total Systems: {performance.get('total_systems', 0)}")
            print(f"   • Available Systems: {performance.get('available_systems', 0)}")
            print(f"   • Availability: {performance.get('availability_percentage', 0):.1f}%")
            
            # Save basic report
            basic_report = {
                'timestamp': datetime.now().isoformat(),
                'type': 'emergency_fallback',
                'system_status': status,
                'performance_metrics': performance
            }
            
            with open(f"ai_systems_basic_diagnostic_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", 'w') as f:
                json.dump(basic_report, f, indent=2)
            
            print("✅ Basic diagnostic completed")
            
        except Exception as e:
            print(f"❌ Even basic diagnostic failed: {e}")
            print("\n🚨 CRITICAL ERROR: AI systems may not be properly initialized")
            print("   • Check if all required dependencies are installed")
            print("   • Verify Docker containers are running")
            print("   • Check system logs for errors")
        
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())