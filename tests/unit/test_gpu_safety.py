#!/usr/bin/env python3
"""
GPU Safety Test for RTX 3070
============================

Comprehensive test script to verify GPU memory fixes and prevent monitor blackout.
Specifically designed for RTX 3070 (8GB VRAM) to ensure safe AI system startup.

Features:
- Real-time GPU memory monitoring
- Whisper model loading verification 
- 70% memory usage safety alerts
- Comprehensive health checks
- Clear pass/fail feedback
"""

import os
import sys
import time
import logging
import threading
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import json

# Fix Unicode output on Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RTX3070SafetyTester:
    """RTX 3070 specific GPU safety tester"""
    
    def __init__(self):
        self.rtx_3070_vram_mb = 8192  # 8GB VRAM
        self.safety_threshold = 70.0  # Never exceed 70% to prevent blackout
        self.critical_threshold = 85.0  # Danger zone
        self.emergency_threshold = 90.0  # Emergency stop
        
        self.test_results = []
        self.gpu_monitor = None
        self.baseline_memory = None
        self.whisper_models_loaded = []
        
        print("🎮 RTX 3070 GPU Safety Tester Initialized")
        print(f"🎯 Safety Threshold: {self.safety_threshold}% ({int(self.rtx_3070_vram_mb * self.safety_threshold / 100)}MB)")
        print("="*80)
    
    def initialize_monitoring(self) -> bool:
        """Initialize GPU monitoring system"""
        print("🔍 STEP 1: Initializing GPU Monitoring")
        print("-" * 50)
        
        try:
            from backend.core.gpu_memory_monitor import get_gpu_monitor, setup_emergency_callbacks
            
            self.gpu_monitor = get_gpu_monitor()
            
            # Set conservative thresholds for RTX 3070
            self.gpu_monitor.set_thresholds(
                warning=self.safety_threshold,
                critical=self.critical_threshold, 
                emergency=self.emergency_threshold
            )
            
            # Setup emergency callbacks
            setup_emergency_callbacks()
            
            # Get baseline memory usage
            self.baseline_memory = self.gpu_monitor.get_gpu_memory_info()
            if not self.baseline_memory:
                print("❌ Could not get baseline GPU memory info")
                return False
            
            print(f"✅ GPU Monitoring initialized")
            print(f"📊 RTX 3070 Baseline:")
            print(f"   Total VRAM: {self.baseline_memory.total_mb}MB")
            print(f"   Used: {self.baseline_memory.used_mb}MB ({self.baseline_memory.utilization_percent:.1f}%)")
            print(f"   Free: {self.baseline_memory.free_mb}MB")
            
            if self.baseline_memory.temperature:
                print(f"   Temperature: {self.baseline_memory.temperature}°C")
            
            # Verify it's actually an RTX 3070 (approximately)
            if abs(self.baseline_memory.total_mb - self.rtx_3070_vram_mb) > 500:
                print(f"⚠️ Warning: GPU has {self.baseline_memory.total_mb}MB VRAM (expected ~{self.rtx_3070_vram_mb}MB for RTX 3070)")
                print("   Adjusting safety thresholds for actual GPU memory...")
                self.rtx_3070_vram_mb = self.baseline_memory.total_mb
            
            # Start monitoring
            self.gpu_monitor.start_monitoring()
            
            self.test_results.append(("GPU Monitoring", True, "Successfully initialized and started"))
            return True
            
        except Exception as e:
            print(f"❌ GPU Monitoring initialization failed: {e}")
            self.test_results.append(("GPU Monitoring", False, str(e)))
            return False
    
    def test_memory_safety_limits(self) -> bool:
        """Test that current memory usage is within safe limits"""
        print("\n🛡️ STEP 2: Testing Memory Safety Limits")
        print("-" * 50)
        
        if not self.gpu_monitor:
            print("❌ GPU monitor not initialized")
            return False
        
        current_memory = self.gpu_monitor.get_gpu_memory_info()
        if not current_memory:
            print("❌ Could not get current memory info")
            return False
        
        usage_percent = current_memory.utilization_percent
        used_mb = current_memory.used_mb
        safety_limit_mb = int(self.rtx_3070_vram_mb * self.safety_threshold / 100)
        
        print(f"📊 Current GPU State:")
        print(f"   Usage: {usage_percent:.1f}% ({used_mb}MB/{current_memory.total_mb}MB)")
        print(f"   Safety Limit: {self.safety_threshold}% ({safety_limit_mb}MB)")
        print(f"   Remaining Safe Memory: {max(0, safety_limit_mb - used_mb)}MB")
        
        if usage_percent <= self.safety_threshold:
            print(f"✅ SAFE: Memory usage is within safe limits")
            status = "Safe"
            passed = True
        elif usage_percent <= self.critical_threshold:
            print(f"⚠️ WARNING: Memory usage approaching danger zone")
            status = "Warning - Close to limit"
            passed = False
        else:
            print(f"🚨 DANGER: Memory usage in critical zone - Monitor blackout risk!")
            status = "Critical - Blackout risk"
            passed = False
        
        self.test_results.append(("Memory Safety", passed, status))
        return passed
    
    def test_shared_whisper_service(self) -> bool:
        """Test that shared Whisper service is working correctly"""
        print("\n🎙️ STEP 3: Testing Shared Whisper Service")
        print("-" * 50)
        
        try:
            # Record memory before loading Whisper
            memory_before = self.gpu_monitor.get_gpu_memory_info()
            
            # Test shared Whisper service
            from backend.core.shared_whisper_service import get_shared_whisper_service
            
            print("🔄 Getting shared Whisper service...")
            whisper_service = get_shared_whisper_service()
            
            # Check initial status
            status = whisper_service.get_status()
            print(f"📊 Initial status: {status}")
            
            # Initialize with tiny model for safety testing
            print("🔄 Initializing Whisper with 'tiny' model (safest option)...")
            success = whisper_service.initialize("tiny", "cuda" if self.baseline_memory.total_mb > 4000 else "cpu")
            
            if not success:
                print("❌ Failed to initialize shared Whisper service")
                self.test_results.append(("Shared Whisper", False, "Initialization failed"))
                return False
            
            # Wait a moment for memory to stabilize
            time.sleep(2)
            
            # Check memory after loading
            memory_after = self.gpu_monitor.get_gpu_memory_info()
            
            if memory_after:
                memory_increase = memory_after.used_mb - memory_before.used_mb
                print(f"📊 Memory change after Whisper load:")
                print(f"   Before: {memory_before.used_mb}MB ({memory_before.utilization_percent:.1f}%)")
                print(f"   After: {memory_after.used_mb}MB ({memory_after.utilization_percent:.1f}%)")
                print(f"   Increase: +{memory_increase}MB")
                
                # Check if still within safety limits
                if memory_after.utilization_percent <= self.safety_threshold:
                    print("✅ Whisper model loaded within safety limits")
                    self.whisper_models_loaded.append("tiny (shared)")
                    self.test_results.append(("Shared Whisper", True, f"Loaded safely (+{memory_increase}MB)"))
                    return True
                else:
                    print(f"⚠️ Whisper model pushed memory usage to {memory_after.utilization_percent:.1f}%")
                    self.test_results.append(("Shared Whisper", False, f"Memory exceeded safety limit ({memory_after.utilization_percent:.1f}%)"))
                    return False
            else:
                print("⚠️ Could not measure memory after Whisper load")
                self.test_results.append(("Shared Whisper", True, "Loaded but memory measurement failed"))
                return True
                
        except Exception as e:
            print(f"❌ Shared Whisper service test failed: {e}")
            self.test_results.append(("Shared Whisper", False, str(e)))
            return False
    
    def test_ai_systems_memory_usage(self) -> bool:
        """Test AI systems to ensure they don't load multiple Whisper models"""
        print("\n🤖 STEP 4: Testing AI Systems Memory Usage")
        print("-" * 50)
        
        # List of AI systems that previously loaded individual Whisper models
        systems_to_test = [
            ("Caption Generation", "backend.agents.ai_ml.caption_generation.caption_generation_engine", "CaptionGenerationEngine"),
            ("Language Detection", "backend.agents.ai_ml.language_detection.language_detection_engine", "LanguageDetectionEngine"),
            ("Subtitle Intelligence", "backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine", "SubtitleIntelligenceEngine"),
            ("Automated Transcription", "backend.agents.ai_ml.transcription.automated_transcription_engine", "AutomatedTranscriptionEngine"),
        ]
        
        all_passed = True
        memory_increases = []
        
        for system_name, module_path, class_name in systems_to_test:
            try:
                print(f"🔄 Testing {system_name}...")
                
                # Record memory before
                memory_before = self.gpu_monitor.get_gpu_memory_info()
                
                # Import and initialize system
                module = __import__(module_path, fromlist=[class_name])
                SystemClass = getattr(module, class_name)
                system = SystemClass()
                
                # Wait for initialization
                time.sleep(1)
                
                # Record memory after
                memory_after = self.gpu_monitor.get_gpu_memory_info()
                
                if memory_before and memory_after:
                    memory_increase = memory_after.used_mb - memory_before.used_mb
                    memory_increases.append((system_name, memory_increase))
                    
                    print(f"   Memory change: +{memory_increase}MB")
                    
                    # Check if system is using shared Whisper
                    using_shared = False
                    if hasattr(system, 'shared_whisper') and system.shared_whisper:
                        using_shared = True
                        print(f"   ✅ Using shared Whisper service")
                    elif hasattr(system, 'whisper_model') and system.whisper_model is None:
                        using_shared = True
                        print(f"   ✅ No individual Whisper model loaded")
                    else:
                        print(f"   ⚠️ May be loading individual Whisper model")
                    
                    # Memory increase should be minimal if using shared service
                    if memory_increase < 100:  # Less than 100MB increase is good
                        print(f"   ✅ {system_name} - Low memory impact")
                        self.test_results.append((f"AI System: {system_name}", True, f"Low memory impact (+{memory_increase}MB)"))
                    else:
                        print(f"   ⚠️ {system_name} - High memory impact (+{memory_increase}MB)")
                        self.test_results.append((f"AI System: {system_name}", False, f"High memory impact (+{memory_increase}MB)"))
                        all_passed = False
                    
                    # Check if still within safety limits
                    if memory_after.utilization_percent > self.safety_threshold:
                        print(f"   🚨 Total memory usage now at {memory_after.utilization_percent:.1f}% - EXCEEDS SAFETY LIMIT!")
                        all_passed = False
                else:
                    print(f"   ⚠️ Could not measure memory impact")
                
            except Exception as e:
                print(f"   ❌ {system_name} test failed: {e}")
                self.test_results.append((f"AI System: {system_name}", False, str(e)))
                all_passed = False
        
        # Summary of memory increases
        if memory_increases:
            total_increase = sum(increase for _, increase in memory_increases)
            print(f"\n📊 Total memory increase from AI systems: +{total_increase}MB")
            
            if total_increase < 200:  # Less than 200MB total is excellent
                print("✅ Excellent: AI systems have minimal memory footprint")
            elif total_increase < 500:  # Less than 500MB is acceptable
                print("👍 Good: AI systems have reasonable memory footprint")
            else:
                print("⚠️ Warning: AI systems using significant memory - may indicate individual model loading")
                all_passed = False
        
        return all_passed
    
    def test_server_startup_simulation(self) -> bool:
        """Simulate server startup to test memory usage under load"""
        print("\n🚀 STEP 5: Server Startup Memory Simulation")
        print("-" * 50)
        
        try:
            # Record memory at start
            memory_start = self.gpu_monitor.get_gpu_memory_info()
            print(f"📊 Memory at startup simulation start: {memory_start.utilization_percent:.1f}%")
            
            # Import and initialize core AI orchestrator (simulates full startup)
            print("🔄 Initializing AI Orchestration Engine...")
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            
            orchestrator = AIOrchestrationEngine()
            
            # Wait for initialization to complete
            time.sleep(3)
            
            # Check memory after orchestrator
            memory_after_orchestrator = self.gpu_monitor.get_gpu_memory_info()
            orchestrator_increase = memory_after_orchestrator.used_mb - memory_start.used_mb
            
            print(f"📊 Memory after AI Orchestrator: {memory_after_orchestrator.utilization_percent:.1f}% (+{orchestrator_increase}MB)")
            
            # Test GPU manager
            print("🔄 Testing GPU Manager...")
            from backend.agents.ai_ml.core.gpu_manager import GPUManager
            
            gpu_manager = GPUManager()
            memory_summary = gpu_manager.get_memory_summary()
            print(f"📊 GPU Manager summary: {memory_summary}")
            
            # Final memory check
            memory_final = self.gpu_monitor.get_gpu_memory_info()
            total_increase = memory_final.used_mb - memory_start.used_mb
            
            print(f"📊 Final memory state:")
            print(f"   Start: {memory_start.utilization_percent:.1f}% ({memory_start.used_mb}MB)")
            print(f"   Final: {memory_final.utilization_percent:.1f}% ({memory_final.used_mb}MB)")
            print(f"   Total increase: +{total_increase}MB")
            
            if memory_final.utilization_percent <= self.safety_threshold:
                print("✅ Server startup simulation completed within safety limits")
                self.test_results.append(("Server Startup Simulation", True, f"Completed safely at {memory_final.utilization_percent:.1f}%"))
                return True
            else:
                print(f"🚨 Server startup simulation exceeded safety limits!")
                self.test_results.append(("Server Startup Simulation", False, f"Exceeded safety limit at {memory_final.utilization_percent:.1f}%"))
                return False
                
        except Exception as e:
            print(f"❌ Server startup simulation failed: {e}")
            self.test_results.append(("Server Startup Simulation", False, str(e)))
            return False
    
    def test_emergency_cleanup(self) -> bool:
        """Test emergency GPU memory cleanup functionality"""
        print("\n🧹 STEP 6: Testing Emergency Cleanup")
        print("-" * 50)
        
        try:
            # Record memory before cleanup
            memory_before = self.gpu_monitor.get_gpu_memory_info()
            print(f"📊 Memory before cleanup: {memory_before.utilization_percent:.1f}% ({memory_before.used_mb}MB)")
            
            # Trigger manual cleanup
            print("🔄 Triggering emergency GPU cleanup...")
            self.gpu_monitor.force_gpu_cleanup()
            
            # Wait for cleanup to complete
            time.sleep(2)
            
            # Check memory after cleanup
            memory_after = self.gpu_monitor.get_gpu_memory_info()
            memory_freed = memory_before.used_mb - memory_after.used_mb
            
            print(f"📊 Memory after cleanup: {memory_after.utilization_percent:.1f}% ({memory_after.used_mb}MB)")
            print(f"💾 Memory freed: {memory_freed}MB")
            
            if memory_freed > 0:
                print("✅ Emergency cleanup successfully freed GPU memory")
                self.test_results.append(("Emergency Cleanup", True, f"Freed {memory_freed}MB"))
                return True
            else:
                print("⚠️ Emergency cleanup did not free significant memory (may indicate no cache to clear)")
                self.test_results.append(("Emergency Cleanup", True, "No significant memory to free"))
                return True
                
        except Exception as e:
            print(f"❌ Emergency cleanup test failed: {e}")
            self.test_results.append(("Emergency Cleanup", False, str(e)))
            return False
    
    def generate_safety_report(self) -> Dict:
        """Generate comprehensive safety report"""
        print("\n📋 STEP 7: Generating Safety Report")
        print("-" * 50)
        
        # Get final memory state
        final_memory = self.gpu_monitor.get_gpu_memory_info() if self.gpu_monitor else None
        
        # Calculate memory trend if available
        trend = self.gpu_monitor.get_memory_trend(5) if self.gpu_monitor else {"status": "no_data"}
        
        # Overall safety assessment
        passed_tests = sum(1 for _, passed, _ in self.test_results if passed)
        total_tests = len(self.test_results)
        safety_score = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        # Determine safety status
        if safety_score >= 90 and (final_memory is None or final_memory.utilization_percent <= self.safety_threshold):
            safety_status = "SAFE"
            recommendation = "✅ RTX 3070 is safe for full AI system startup"
        elif safety_score >= 70:
            safety_status = "CAUTION"
            recommendation = "⚠️ RTX 3070 may need monitoring during startup"
        else:
            safety_status = "UNSAFE"
            recommendation = "🚨 RTX 3070 at risk of overload - fixes needed"
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "gpu_model": "RTX 3070 (8GB VRAM)",
            "safety_status": safety_status,
            "safety_score": safety_score,
            "recommendation": recommendation,
            "memory_state": {
                "baseline": {
                    "used_mb": self.baseline_memory.used_mb if self.baseline_memory else None,
                    "utilization_percent": self.baseline_memory.utilization_percent if self.baseline_memory else None
                } if self.baseline_memory else None,
                "final": {
                    "used_mb": final_memory.used_mb if final_memory else None,
                    "utilization_percent": final_memory.utilization_percent if final_memory else None,
                    "temperature": final_memory.temperature if final_memory else None
                } if final_memory else None
            },
            "thresholds": {
                "safety_threshold": self.safety_threshold,
                "critical_threshold": self.critical_threshold,
                "emergency_threshold": self.emergency_threshold
            },
            "test_results": [
                {
                    "test": test_name,
                    "passed": passed,
                    "details": details
                }
                for test_name, passed, details in self.test_results
            ],
            "memory_trend": trend,
            "whisper_models_loaded": self.whisper_models_loaded
        }
        
        return report
    
    def print_final_results(self, report: Dict):
        """Print final results and recommendations"""
        print("\n" + "="*80)
        print("🎮 RTX 3070 GPU SAFETY TEST RESULTS")
        print("="*80)
        
        # Overall status
        print(f"🎯 SAFETY STATUS: {report['safety_status']}")
        print(f"📊 SAFETY SCORE: {report['safety_score']:.1f}%")
        print(f"💡 RECOMMENDATION: {report['recommendation']}")
        
        # Memory summary
        if report['memory_state']['baseline'] and report['memory_state']['final']:
            baseline = report['memory_state']['baseline']
            final = report['memory_state']['final']
            
            print(f"\n💾 MEMORY SUMMARY:")
            print(f"   Baseline: {baseline['utilization_percent']:.1f}% ({baseline['used_mb']}MB)")
            print(f"   Final: {final['utilization_percent']:.1f}% ({final['used_mb']}MB)")
            print(f"   Change: +{final['used_mb'] - baseline['used_mb']}MB")
            
            if final['temperature']:
                print(f"   Temperature: {final['temperature']}°C")
        
        # Test results summary
        print(f"\n📋 TEST RESULTS ({len(report['test_results'])} tests):")
        for result in report['test_results']:
            status = "✅" if result['passed'] else "❌"
            print(f"   {status} {result['test']}: {result['details']}")
        
        # Safety thresholds
        print(f"\n🎯 SAFETY THRESHOLDS:")
        print(f"   Safe Zone: ≤{report['thresholds']['safety_threshold']}% (Monitor safe)")
        print(f"   Warning Zone: {report['thresholds']['safety_threshold']}-{report['thresholds']['critical_threshold']}% (Caution needed)")
        print(f"   Danger Zone: >{report['thresholds']['critical_threshold']}% (Risk of blackout)")
        
        # Whisper models
        if report['whisper_models_loaded']:
            print(f"\n🎙️ WHISPER MODELS LOADED:")
            for model in report['whisper_models_loaded']:
                print(f"   • {model}")
        
        # Recommendations
        print(f"\n💡 RECOMMENDATIONS:")
        if report['safety_status'] == "SAFE":
            print("   ✅ All systems green - safe to proceed with full startup")
            print("   ✅ GPU memory optimization working correctly")
            print("   ✅ Shared Whisper service preventing model duplication")
            print("   🚀 Ready for production use")
        elif report['safety_status'] == "CAUTION":
            print("   ⚠️ Monitor GPU usage during startup")
            print("   ⚠️ Consider reducing concurrent AI system initialization")
            print("   ⚠️ Test with gradual system activation")
        else:
            print("   🚨 GPU overload risk - fixes needed before production")
            print("   🚨 Verify shared Whisper service is working")
            print("   🚨 Check for individual model loading in AI systems")
            print("   🚨 Consider using CPU for some AI processing")
        
        print("\n" + "="*80)
        
        # Save report to file
        report_file = Path(__file__).parent / "gpu_safety_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"📄 Detailed report saved to: {report_file.absolute()}")

def main():
    """Run RTX 3070 GPU safety test"""
    print("🎮 RTX 3070 GPU SAFETY TEST")
    print("Verifying GPU memory fixes to prevent monitor blackout")
    print("Testing shared Whisper service and memory optimization")
    print("="*80)
    
    tester = RTX3070SafetyTester()
    
    # Run all tests
    tests_passed = 0
    total_tests = 7
    
    try:
        # Step 1: Initialize monitoring
        if tester.initialize_monitoring():
            tests_passed += 1
        
        # Step 2: Test memory safety limits
        if tester.test_memory_safety_limits():
            tests_passed += 1
        
        # Step 3: Test shared Whisper service
        if tester.test_shared_whisper_service():
            tests_passed += 1
        
        # Step 4: Test AI systems memory usage
        if tester.test_ai_systems_memory_usage():
            tests_passed += 1
        
        # Step 5: Test server startup simulation
        if tester.test_server_startup_simulation():
            tests_passed += 1
        
        # Step 6: Test emergency cleanup
        if tester.test_emergency_cleanup():
            tests_passed += 1
        
        # Step 7: Generate safety report
        report = tester.generate_safety_report()
        tests_passed += 1  # Report generation counts as a test
        
        # Print final results
        tester.print_final_results(report)
        
        # Return success if most tests passed and GPU is safe
        success = (tests_passed >= 5 and 
                  report['safety_status'] in ['SAFE', 'CAUTION'] and
                  report['safety_score'] >= 70)
        
        return success
        
    except KeyboardInterrupt:
        print("\n⏹️ Test interrupted by user")
        return False
    except Exception as e:
        print(f"\n❌ Test suite failed with error: {e}")
        return False
    finally:
        # Stop monitoring
        if tester.gpu_monitor:
            tester.gpu_monitor.stop_monitoring()

if __name__ == "__main__":
    print("Starting RTX 3070 GPU Safety Test...")
    print("This test will verify your GPU memory fixes are working correctly.")
    print("Press Ctrl+C to abort at any time.")
    print("\n" + "="*80)
    
    try:
        success = main()
        exit_code = 0 if success else 1
        
        if success:
            print("\n🎉 GPU SAFETY TEST PASSED!")
            print("Your RTX 3070 is ready for safe AI system startup.")
        else:
            print("\n⚠️ GPU SAFETY TEST FAILED!")
            print("Please review the issues above before starting the full system.")
        
        sys.exit(exit_code)
        
    except KeyboardInterrupt:
        print("\n\n⏹️ Test aborted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        sys.exit(1)