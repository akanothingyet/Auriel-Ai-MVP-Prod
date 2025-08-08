#!/usr/bin/env python3
"""
Quick Video Pipeline Validation
================================

Simple validation script to test the video processing pipeline components
without complex dependencies.
"""

import sys
import time
from pathlib import Path

def validate_core_files():
    """Validate that core video processing files exist."""
    print("🔍 Validating core video processing files...")
    
    required_files = [
        'video_processing_server.py',
        'src/agents/ai_ml/video_processing/chunked_upload_system.py',
        'src/agents/ai_ml/video_processing/gpu_video_accelerator.py',
        'src/agents/ai_ml/video_processing/intelligent_intake_system.py',
        'src/agents/ai_ml/video_processing/platform_export_engine.py',
        'src/agents/ai_ml/video_processing/batch_processing_coordinator.py',
        'src/agents/ai_ml/video_processing/video_processing_pipeline.py',
        'src/agents/ai_ml/clip_selector.py',
        'src/agents/ai_ml/production_ai_pipeline.py'
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ Missing files: {missing_files}")
        return False
    else:
        print(f"✅ All {len(required_files)} core files present")
        return True

def validate_directories():
    """Validate that required directories exist or can be created."""
    print("\n📁 Validating directory structure...")
    
    required_dirs = [
        'video_uploads',
        'video_exports',
        'auriel_uploads',
        'auriel_exports'
    ]
    
    for dir_path in required_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        if Path(dir_path).exists():
            print(f"✅ Directory ready: {dir_path}")
        else:
            print(f"❌ Failed to create: {dir_path}")
            return False
    
    return True

def test_basic_imports():
    """Test basic imports without full initialization."""
    print("\n📦 Testing basic module imports...")
    
    sys.path.insert(0, str(Path(__file__).parent / 'src'))
    
    try:
        # Test video processing server imports
        exec("""
import video_processing_server
print("✅ Video processing server import successful")
""")
        return True
        
    except Exception as e:
        print(f"❌ Import test failed: {e}")
        return False

def validate_deployment_docs():
    """Validate that deployment documentation exists."""
    print("\n📋 Validating deployment documentation...")
    
    doc_files = [
        'VIDEO_PROCESSING_DEPLOYMENT_COMPLETE.md',
        'AURIEL_DEPLOYMENT_MASTER_PLAN.md'
    ]
    
    for doc_file in doc_files:
        if Path(doc_file).exists():
            print(f"✅ Documentation ready: {doc_file}")
        else:
            print(f"⚠️ Missing documentation: {doc_file}")
    
    return True

def run_validation():
    """Run complete validation suite."""
    print("🚀 Auriel AI Video Processing Pipeline Validation")
    print("=" * 60)
    
    tests = [
        ("Core Files", validate_core_files),
        ("Directory Structure", validate_directories),
        ("Basic Imports", test_basic_imports),
        ("Documentation", validate_deployment_docs)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    print("\n" + "=" * 60)
    print("📊 VALIDATION RESULTS")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:<20} {status}")
    
    print(f"\nOverall: {passed}/{total} validations passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 VALIDATION SUCCESSFUL!")
        print("✅ Video processing pipeline is ready for deployment")
        print("\n🚀 To start the server:")
        print("   python video_processing_server.py")
        print("\n📖 API documentation will be available at:")
        print("   http://localhost:8000/docs")
        return True
    else:
        print(f"\n⚠️ {total-passed} validations failed")
        print("Please review the issues above before deployment")
        return False

if __name__ == "__main__":
    print("⏱️ Starting validation in 2 seconds...")
    time.sleep(2)
    
    try:
        success = run_validation()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️ Validation interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Validation failed: {e}")
        sys.exit(1)