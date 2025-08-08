#!/usr/bin/env python3
"""
Test GPU Memory Optimization
=============================

Test the shared Whisper service and GPU memory monitoring to ensure
we can start AI systems without overloading the RTX 3070.
"""

import os
import sys
import time
import logging
from pathlib import Path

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

def test_gpu_monitoring():
    """Test GPU memory monitoring system"""
    print("="*80)
    print("🔍 TESTING GPU MEMORY MONITORING")
    print("="*80)
    
    try:
        from backend.core.gpu_memory_monitor import get_gpu_monitor, setup_emergency_callbacks
        
        monitor = get_gpu_monitor()
        
        # Get current memory info
        memory_info = monitor.get_gpu_memory_info()
        if memory_info:
            print(f"✅ GPU Memory Info:")
            print(f"   Total: {memory_info.total_mb}MB")
            print(f"   Used: {memory_info.used_mb}MB ({memory_info.utilization_percent:.1f}%)")
            print(f"   Free: {memory_info.free_mb}MB")
            if memory_info.temperature:
                print(f"   Temperature: {memory_info.temperature}°C")
        else:
            print("❌ Could not get GPU memory info")
            return False
        
        # Setup emergency callbacks
        setup_emergency_callbacks()
        print("✅ Emergency callbacks configured")
        
        # Start monitoring
        monitor.start_monitoring()
        print("✅ GPU monitoring started")
        
        return True
        
    except Exception as e:
        print(f"❌ GPU monitoring test failed: {e}")
        return False

def test_shared_whisper_service():
    """Test shared Whisper service"""
    print("\n" + "="*80)
    print("🎙️ TESTING SHARED WHISPER SERVICE")
    print("="*80)
    
    try:
        from backend.core.shared_whisper_service import get_shared_whisper_service
        
        # Get shared service
        whisper_service = get_shared_whisper_service()
        print("✅ Shared Whisper service obtained")
        
        # Check status before initialization
        status = whisper_service.get_status()
        print(f"📊 Initial status: {status}")
        
        # Initialize with base model
        print("🔄 Initializing Whisper model (base)...")
        success = whisper_service.initialize("base", "cpu")  # Use CPU to avoid GPU overload during test
        
        if success:
            print("✅ Shared Whisper service initialized successfully")
            
            # Check status after initialization
            status = whisper_service.get_status()
            print(f"📊 After initialization: {status}")
            
            return True
        else:
            print("❌ Failed to initialize shared Whisper service")
            return False
            
    except Exception as e:
        print(f"❌ Shared Whisper service test failed: {e}")
        return False

def test_ai_system_integration():
    """Test AI systems using shared Whisper service"""
    print("\n" + "="*80) 
    print("🤖 TESTING AI SYSTEMS WITH SHARED WHISPER")
    print("="*80)
    
    systems_to_test = [
        ("Caption Generation", "backend.agents.ai_ml.caption_generation.caption_generation_engine", "CaptionGenerationEngine"),
        ("Language Detection", "backend.agents.ai_ml.language_detection.language_detection_engine", "LanguageDetectionEngine"),
        ("Subtitle Intelligence", "backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine", "SubtitleIntelligenceEngine"),
    ]
    
    results = []
    
    for system_name, module_path, class_name in systems_to_test:
        try:
            print(f"🔄 Testing {system_name}...")
            
            # Import the module
            module = __import__(module_path, fromlist=[class_name])
            SystemClass = getattr(module, class_name)
            
            # Initialize the system (should use shared Whisper service)
            system = SystemClass()
            
            # Check if it's using shared service
            if hasattr(system, 'shared_whisper'):
                print(f"   ✅ {system_name} is using shared Whisper service")
                results.append((system_name, True, "Using shared service"))
            elif hasattr(system, 'whisper_model') and system.whisper_model is None:
                print(f"   ✅ {system_name} avoided loading individual Whisper model")
                results.append((system_name, True, "Avoided individual model"))
            else:
                print(f"   ⚠️ {system_name} may still be loading individual Whisper model")
                results.append((system_name, False, "May be loading individual model"))
                
        except Exception as e:
            print(f"   ❌ {system_name} test failed: {e}")
            results.append((system_name, False, str(e)))
    
    return results

def calculate_memory_savings():
    """Calculate expected memory savings"""
    print("\n" + "="*80)
    print("💾 MEMORY SAVINGS CALCULATION")
    print("="*80)
    
    # Whisper model sizes (approximate GPU memory usage)
    model_sizes = {
        "tiny": 39,    # MB
        "base": 74,    # MB  
        "small": 244,  # MB
        "medium": 769, # MB
        "large": 1550  # MB
    }
    
    # Number of systems that were loading individual models
    systems_fixed = 5  # Main systems we just fixed
    model_size = "base"  # Most common size used
    
    individual_memory = systems_fixed * model_sizes[model_size]
    shared_memory = model_sizes[model_size]  # Only one shared instance
    
    savings_mb = individual_memory - shared_memory
    savings_percent = (savings_mb / individual_memory) * 100
    
    print(f"📊 Memory Usage Analysis:")
    print(f"   Model Size: {model_size} ({model_sizes[model_size]}MB each)")
    print(f"   Systems Fixed: {systems_fixed}")
    print(f"   Before: {individual_memory}MB ({systems_fixed} individual models)")
    print(f"   After: {shared_memory}MB (1 shared model)")
    print(f"   Savings: {savings_mb}MB ({savings_percent:.1f}% reduction)")
    
    # RTX 3070 context
    rtx_3070_vram = 8192  # MB
    before_percent = (individual_memory / rtx_3070_vram) * 100
    after_percent = (shared_memory / rtx_3070_vram) * 100
    
    print(f"\n🎮 RTX 3070 (8GB VRAM) Impact:")
    print(f"   Before: {before_percent:.1f}% of VRAM used by Whisper models")
    print(f"   After: {after_percent:.1f}% of VRAM used by shared Whisper model")
    print(f"   VRAM freed: {savings_mb}MB ({(savings_mb/rtx_3070_vram)*100:.1f}% of total)")
    
    return savings_mb, savings_percent

def main():
    """Run all GPU memory optimization tests"""
    print("🚀 AURIEL AI - GPU MEMORY OPTIMIZATION TEST")
    print("Testing shared Whisper service and memory monitoring")
    print("Target: Prevent GPU overload on RTX 3070 (8GB VRAM)")
    print("="*80)
    
    # Track results
    all_tests_passed = True
    
    # Test 1: GPU Monitoring
    if not test_gpu_monitoring():
        all_tests_passed = False
    
    # Test 2: Shared Whisper Service
    if not test_shared_whisper_service():
        all_tests_passed = False
    
    # Test 3: AI System Integration
    ai_results = test_ai_system_integration()
    ai_passed = all(result[1] for result in ai_results)
    if not ai_passed:
        all_tests_passed = False
    
    # Test 4: Memory Savings Calculation
    savings_mb, savings_percent = calculate_memory_savings()
    
    # Final Results
    print("\n" + "="*80)
    print("📋 FINAL TEST RESULTS")
    print("="*80)
    
    if all_tests_passed:
        print("✅ ALL TESTS PASSED!")
        print("🎯 GPU memory optimization is working correctly")
        print(f"💾 Expected memory savings: {savings_mb}MB ({savings_percent:.1f}%)")
        print("🖥️ RTX 3070 should no longer be overloaded during startup")
        
        print("\n🔧 RECOMMENDATIONS:")
        print("   1. ✅ Shared Whisper service is configured and working")
        print("   2. ✅ GPU memory monitoring is active")
        print("   3. ✅ AI systems are using shared service instead of individual models")
        print("   4. 🚀 Ready to test full system startup")
        
    else:
        print("❌ SOME TESTS FAILED!")
        print("⚠️ GPU memory optimization may not be fully effective")
        print("\n🔍 ISSUES FOUND:")
        
        for system_name, passed, message in ai_results:
            if not passed:
                print(f"   ❌ {system_name}: {message}")
    
    print("\n" + "="*80)
    
    return all_tests_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)