#!/usr/bin/env python3
"""
Final AI Systems Status Report Generator
Generate comprehensive report on AI systems availability and performance
"""

import sys
import os
import time
import json
import asyncio
from datetime import datetime
from pathlib import Path

# Add project paths
sys.path.insert(0, str(Path(__file__).parent))

async def generate_comprehensive_ai_report():
    """Generate comprehensive AI systems report"""
    
    report = {
        "report_timestamp": datetime.now().isoformat(),
        "report_type": "comprehensive_ai_systems_status",
        "version": "1.0.0"
    }
    
    print("📊 COMPREHENSIVE AI SYSTEMS STATUS REPORT")
    print("=" * 60)
    print(f"Generated: {report['report_timestamp']}")
    print("=" * 60)
    
    try:
        # Section 1: AI Systems Import and Initialization
        print("\n🔧 SECTION 1: AI SYSTEMS INITIALIZATION")
        print("-" * 40)
        
        initialization_start = time.time()
        
        try:
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            print("✅ AI Orchestration Engine imported successfully")
            
            engine = AIOrchestrationEngine()
            initialization_time = time.time() - initialization_start
            
            print(f"✅ AI Orchestration Engine initialized in {initialization_time:.2f}s")
            report["initialization"] = {
                "success": True,
                "time_seconds": initialization_time,
                "status": "success"
            }
        except Exception as e:
            print(f"❌ AI Systems initialization failed: {e}")
            report["initialization"] = {
                "success": False,
                "error": str(e),
                "status": "failed"
            }
            return report
        
        # Section 2: Performance Metrics
        print("\n📊 SECTION 2: PERFORMANCE METRICS")
        print("-" * 40)
        
        metrics = engine.get_performance_metrics()
        
        print(f"Total AI Systems: {metrics.get('total_systems', 0)}")
        print(f"Available Systems: {metrics.get('available_systems', 0)}")
        print(f"Availability Percentage: {metrics.get('availability_percentage', 0):.1f}%")
        print(f"Average Performance Score: {metrics.get('average_performance_score', 0):.2f}")
        print(f"Total Processed Requests: {metrics.get('total_processed_requests', 0)}")
        print(f"GPU Utilization: {metrics.get('gpu_utilization', 0):.1f}%")
        print(f"Platform: {metrics.get('platform', 'unknown')}")
        
        report["performance_metrics"] = metrics
        
        # Section 3: Health Check
        print("\n🩺 SECTION 3: HEALTH CHECK")
        print("-" * 40)
        
        health_check = engine.health_check()
        
        print(f"Overall Status: {health_check.get('overall_status', 'unknown').upper()}")
        print(f"Total Systems: {health_check.get('total_systems', 0)}")
        
        summary = health_check.get('summary', {})
        print(f"Healthy Systems: {summary.get('healthy_systems', 0)}")
        print(f"Warning Systems: {summary.get('warning_systems', 0)}")
        print(f"Critical Systems: {summary.get('critical_systems', 0)}")
        print(f"Availability: {summary.get('availability_percentage', 0):.1f}%")
        
        report["health_check"] = health_check
        
        # Section 4: System Details
        print("\n🔍 SECTION 4: SYSTEM STATUS DETAILS")
        print("-" * 40)
        
        system_status = engine.get_system_status()
        
        # Categorize systems
        healthy_systems = []
        warning_systems = []
        critical_systems = []
        
        for system_name, details in system_status.items():
            if details.get('available', False):
                score = details.get('performance_score', 0)
                if score >= 0.8:
                    healthy_systems.append((system_name, score))
                else:
                    warning_systems.append((system_name, score))
            else:
                critical_systems.append(system_name)
        
        print(f"✅ HEALTHY SYSTEMS ({len(healthy_systems)}):")
        for system_name, score in sorted(healthy_systems, key=lambda x: x[1], reverse=True)[:10]:
            print(f"   • {system_name} (score: {score:.2f})")
        if len(healthy_systems) > 10:
            print(f"   • ... and {len(healthy_systems) - 10} more")
        
        if warning_systems:
            print(f"\n⚠️  WARNING SYSTEMS ({len(warning_systems)}):")
            for system_name, score in warning_systems[:5]:
                print(f"   • {system_name} (score: {score:.2f})")
            if len(warning_systems) > 5:
                print(f"   • ... and {len(warning_systems) - 5} more")
        
        if critical_systems:
            print(f"\n❌ CRITICAL SYSTEMS ({len(critical_systems)}):")
            for system_name in critical_systems[:10]:
                print(f"   • {system_name}")
            if len(critical_systems) > 10:
                print(f"   • ... and {len(critical_systems) - 10} more")
        
        report["system_details"] = {
            "healthy_systems": [(name, score) for name, score in healthy_systems],
            "warning_systems": [(name, score) for name, score in warning_systems],
            "critical_systems": critical_systems,
            "total_healthy": len(healthy_systems),
            "total_warning": len(warning_systems),
            "total_critical": len(critical_systems)
        }
        
        # Section 5: Restart Attempt (if needed)
        availability = metrics.get('availability_percentage', 0)
        critical_count = len(critical_systems)
        
        if availability < 80 and critical_count > 0:
            print(f"\n🔧 SECTION 5: SYSTEM RESTART ATTEMPT")
            print("-" * 40)
            print(f"Attempting to restart {critical_count} failed systems...")
            
            restart_report = engine.restart_failed_systems()
            
            print(f"Restart Results:")
            print(f"   • Attempted: {restart_report['summary']['total_attempted']}")
            print(f"   • Successful: {restart_report['summary']['successful']}")
            print(f"   • Failed: {restart_report['summary']['failed']}")
            print(f"   • Success Rate: {restart_report['summary']['success_rate']:.1f}%")
            
            # Get updated metrics
            updated_metrics = engine.get_performance_metrics()
            new_availability = updated_metrics.get('availability_percentage', 0)
            improvement = new_availability - availability
            
            print(f"\nPost-Restart Status:")
            print(f"   • Availability: {availability:.1f}% → {new_availability:.1f}%")
            print(f"   • Improvement: {'+' if improvement >= 0 else ''}{improvement:.1f}%")
            
            report["restart_attempt"] = {
                "performed": True,
                "restart_report": restart_report,
                "before_availability": availability,
                "after_availability": new_availability,
                "improvement": improvement
            }
            
            # Update final metrics
            metrics = updated_metrics
            availability = new_availability
        else:
            report["restart_attempt"] = {
                "performed": False,
                "reason": f"Availability ({availability:.1f}%) acceptable, critical systems ({critical_count}) within limits"
            }
        
        # Section 6: Video Processing Test
        print(f"\n🎬 SECTION 6: VIDEO PROCESSING VALIDATION")
        print("-" * 40)
        
        try:
            # Test comprehensive video processing
            test_video_path = "/tmp/test_video.mp4"
            
            comprehensive_result = await engine.process_video_comprehensive(
                video_path=test_video_path,
                platform_target="tiktok",
                user_preferences={"test_user": True},
                processing_config={"test_mode": True}
            )
            
            processing_time = comprehensive_result.get('processing_time', 0)
            systems_used = comprehensive_result.get('processing_metadata', {}).get('total_ai_systems_utilized', 0)
            success = comprehensive_result.get('processing_metadata', {}).get('success', False)
            
            print(f"✅ Video processing test completed")
            print(f"   • Processing time: {processing_time:.2f}s")
            print(f"   • AI systems utilized: {systems_used}")
            print(f"   • Success: {success}")
            
            report["video_processing_test"] = {
                "success": True,
                "processing_time": processing_time,
                "systems_utilized": systems_used,
                "test_success": success
            }
            
        except Exception as e:
            print(f"⚠️  Video processing test failed: {e}")
            report["video_processing_test"] = {
                "success": False,
                "error": str(e)
            }
        
        # Section 7: Final Assessment
        print(f"\n🎯 SECTION 7: FINAL ASSESSMENT")
        print("-" * 40)
        
        final_availability = metrics.get('availability_percentage', 0)
        final_healthy = len(healthy_systems)
        total_systems = metrics.get('total_systems', 52)
        
        print(f"Final AI Systems Status:")
        print(f"   • Total Systems: {total_systems}")
        print(f"   • Healthy Systems: {final_healthy}")
        print(f"   • Availability: {final_availability:.1f}%")
        
        # Determine overall status
        if final_availability >= 90:
            overall_status = "EXCELLENT"
            status_emoji = "🟢"
            recommendation = "System ready for production deployment"
        elif final_availability >= 70:
            overall_status = "GOOD"  
            status_emoji = "🟡"
            recommendation = "System ready with minor limitations"
        elif final_availability >= 50:
            overall_status = "FAIR"
            status_emoji = "🟠"
            recommendation = "System needs improvement before production"
        else:
            overall_status = "POOR"
            status_emoji = "🔴"
            recommendation = "System requires critical attention"
        
        print(f"\n{status_emoji} OVERALL STATUS: {overall_status}")
        print(f"📝 RECOMMENDATION: {recommendation}")
        
        # Compare with initial problem (28.3% availability)
        initial_availability = 28.3
        initial_healthy = 15
        improvement_percentage = final_availability - initial_availability
        systems_recovered = final_healthy - initial_healthy
        
        print(f"\n📈 IMPROVEMENT FROM INITIAL STATE:")
        print(f"   • Availability: {initial_availability:.1f}% → {final_availability:.1f}% (+{improvement_percentage:.1f}%)")
        print(f"   • Healthy Systems: {initial_healthy} → {final_healthy} (+{systems_recovered})")
        
        if final_availability >= 90:
            print("🎯 TARGET ACHIEVED: 90%+ availability reached!")
        elif improvement_percentage > 40:
            print("📈 SIGNIFICANT IMPROVEMENT: Major progress made")
        elif improvement_percentage > 20:
            print("✅ GOOD PROGRESS: Substantial improvement")
        else:
            print("⚠️  LIMITED PROGRESS: More work needed")
        
        report["final_assessment"] = {
            "overall_status": overall_status,
            "status_emoji": status_emoji,
            "recommendation": recommendation,
            "final_availability": final_availability,
            "final_healthy_systems": final_healthy,
            "improvement_from_initial": improvement_percentage,
            "systems_recovered": systems_recovered,
            "target_achieved": final_availability >= 90
        }
        
        # Success determination
        report["success"] = final_availability >= 70
        
    except Exception as e:
        print(f"❌ Report generation failed: {e}")
        import traceback
        traceback.print_exc()
        report["error"] = str(e)
        report["success"] = False
    
    # Save comprehensive report
    report_filename = f"FINAL_AI_SYSTEMS_STATUS_REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_filename, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\n📄 COMPREHENSIVE REPORT SAVED: {report_filename}")
    print("=" * 60)
    
    return report

async def main():
    """Main report generation function"""
    report = await generate_comprehensive_ai_report()
    
    # Print summary
    if report.get("success"):
        availability = report.get("final_assessment", {}).get("final_availability", 0)
        print(f"✅ REPORT COMPLETE: {availability:.1f}% AI systems availability")
        return 0
    else:
        print("❌ REPORT GENERATION FAILED")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)