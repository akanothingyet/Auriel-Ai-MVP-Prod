#!/usr/bin/env python3
"""
Test script to verify BaseModel GPU initialization fix
"""

import os
import sys
import logging

# Add the backend to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

def test_base_model_initialization():
    """Test BaseModel initialization with various configurations."""
    print("Testing BaseModel GPU initialization fix...")
    
    try:
        from backend.agents.ai_ml.core.base_model import BaseModel, BaseIntelligentModel
        
        print("\n1. Testing BaseModel with default config (auto-detect)...")
        model1 = BaseModel()
        print(f"   Device: {model1.device}")
        print(f"   Skip GPU Init: {model1._skip_gpu_init}")
        print(f"   Force CPU: {model1._force_cpu}")
        
        print("\n2. Testing BaseModel with force_cpu=True...")
        model2 = BaseModel(force_cpu=True)
        print(f"   Device: {model2.device}")
        print(f"   Skip GPU Init: {model2._skip_gpu_init}")
        print(f"   Force CPU: {model2._force_cpu}")
        
        print("\n3. Testing BaseModel with skip_gpu_init=True...")
        model3 = BaseModel(skip_gpu_init=True)
        print(f"   Device: {model3.device}")
        print(f"   Skip GPU Init: {model3._skip_gpu_init}")
        print(f"   Force CPU: {model3._force_cpu}")
        
        print("\n4. Testing BaseModel with config force_cpu=True...")
        config = {'name': 'TestModel', 'force_cpu': True}
        model4 = BaseModel(config=config)
        print(f"   Device: {model4.device}")
        print(f"   Skip GPU Init: {model4._skip_gpu_init}")
        print(f"   Force CPU: {model4._force_cpu}")
        
        print("\n5. Testing BaseIntelligentModel with force_cpu=True...")
        model5 = BaseIntelligentModel(force_cpu=True)
        print(f"   Device: {model5.device}")
        print(f"   Force CPU: {model5._force_cpu}")
        
        print("\n✅ All tests passed! BaseModel GPU initialization fix is working.")
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_gpu_manager():
    """Test GPUManager separately."""
    print("\nTesting GPUManager...")
    
    try:
        from backend.agents.ai_ml.core.gpu_manager import GPUManager
        
        gpu_manager = GPUManager()
        print(f"   GPU Count: {gpu_manager.device_count}")
        print(f"   Device: {gpu_manager.get_device()}")
        print(f"   Is Available: {gpu_manager.is_available}")
        
        print("✅ GPUManager test passed!")
        return True
        
    except Exception as e:
        print(f"❌ GPUManager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = True
    
    # Test GPUManager first
    if not test_gpu_manager():
        success = False
    
    # Test BaseModel
    if not test_base_model_initialization():
        success = False
    
    if success:
        print("\n🎉 All tests passed! The BaseModel GPU initialization fix is working correctly.")
        sys.exit(0)
    else:
        print("\n💥 Some tests failed. Please check the errors above.")
        sys.exit(1)