#!/usr/bin/env python3
"""
TensorFlow Diagnostic Script for Auriel AI
==========================================

Diagnoses TensorFlow installation issues, specifically the 'tensorflow.data' attribute error.
This script will identify:
1. TensorFlow version and installation status
2. Whether tf.data module is accessible
3. Conflicting dependencies
4. Recommended fixes
"""

import sys
import subprocess
import importlib.util
from typing import Dict, List, Tuple, Any

def run_command(cmd: List[str]) -> Tuple[bool, str, str]:
    """Run a command and return success, stdout, stderr."""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"
    except Exception as e:
        return False, "", str(e)

def check_tensorflow_installation():
    """Check TensorFlow installation status."""
    print("🔍 TENSORFLOW INSTALLATION DIAGNOSTICS")
    print("=" * 50)
    
    # 1. Check if TensorFlow is installed via pip
    print("\n1. Checking pip installation...")
    success, stdout, stderr = run_command([sys.executable, "-m", "pip", "show", "tensorflow"])
    if success:
        print("✅ TensorFlow is installed via pip")
        print("Version info:")
        for line in stdout.split('\n'):
            if line.startswith(('Name:', 'Version:', 'Location:')):
                print(f"   {line}")
    else:
        print("❌ TensorFlow not found in pip")
        
    # 2. Check if TensorFlow can be imported
    print("\n2. Testing TensorFlow import...")
    try:
        import tensorflow as tf
        print(f"✅ TensorFlow imported successfully")
        print(f"   Version: {tf.__version__}")
        print(f"   Location: {tf.__file__}")
    except ImportError as e:
        print(f"❌ TensorFlow import failed: {e}")
        return False
    except Exception as e:
        print(f"❌ TensorFlow import error: {e}")
        return False
    
    # 3. Check tf.data specifically
    print("\n3. Testing tf.data module...")
    try:
        import tensorflow as tf
        data_module = tf.data
        print(f"✅ tf.data module accessible")
        print(f"   tf.data location: {data_module}")
        
        # Test creating a simple dataset
        dataset = tf.data.Dataset.from_tensor_slices([1, 2, 3])
        print(f"✅ tf.data.Dataset creation successful")
        
    except AttributeError as e:
        print(f"❌ tf.data attribute error: {e}")
        print("   This suggests TensorFlow installation is incomplete or corrupted")
        return False
    except Exception as e:
        print(f"❌ tf.data test failed: {e}")
        return False
    
    # 4. Check TensorFlow build info
    print("\n4. TensorFlow build information...")
    try:
        import tensorflow as tf
        print(f"   Built with CUDA: {tf.test.is_built_with_cuda()}")
        print(f"   GPU available: {len(tf.config.list_physical_devices('GPU')) > 0}")
        
        # Check for common compatibility issues
        if hasattr(tf, 'keras'):
            print(f"   Keras integrated: ✅")
        else:
            print(f"   Keras integrated: ❌")
            
    except Exception as e:
        print(f"   Build info unavailable: {e}")
    
    return True

def check_conflicting_dependencies():
    """Check for dependencies that might conflict with TensorFlow."""
    print("\n\n🔍 DEPENDENCY CONFLICT ANALYSIS")
    print("=" * 50)
    
    # Known problematic combinations
    problematic_packages = [
        'tf-keras',
        'keras', 
        'tensorflow-gpu',
        'tensorflow-cpu',
        'protobuf'
    ]
    
    for package in problematic_packages:
        success, stdout, stderr = run_command([sys.executable, "-m", "pip", "show", package])
        if success:
            version_line = [line for line in stdout.split('\n') if line.startswith('Version:')]
            version = version_line[0].split(': ')[1] if version_line else "unknown"
            print(f"⚠️  {package} installed (version: {version})")
            
            if package == 'protobuf':
                # Check protobuf version compatibility
                try:
                    major_version = int(version.split('.')[0])
                    if major_version >= 4:
                        print(f"   ⚠️  Protobuf {version} may cause compatibility issues")
                        print(f"   💡 Consider: pip install 'protobuf<4.0.0'")
                except:
                    pass
        else:
            print(f"✅ {package} not installed (good)")

def check_sentence_transformers():
    """Check sentence-transformers compatibility."""
    print("\n\n🔍 SENTENCE-TRANSFORMERS COMPATIBILITY")
    print("=" * 50)
    
    try:
        from sentence_transformers import SentenceTransformer
        print("✅ sentence-transformers imported successfully")
        
        # Try to load a model to see if it triggers tf.data usage
        print("   Testing model loading...")
        try:
            # This might be where the tf.data error occurs
            model = SentenceTransformer('all-MiniLM-L6-v2')
            print("✅ SentenceTransformer model loaded successfully")
        except Exception as e:
            print(f"❌ SentenceTransformer model loading failed: {e}")
            if "tensorflow" in str(e).lower() or "tf.data" in str(e):
                print("   🎯 This is likely the source of the tf.data error!")
                return False
        
    except ImportError as e:
        print(f"❌ sentence-transformers import failed: {e}")
        return False
    
    return True

def generate_fix_recommendations():
    """Generate fix recommendations based on findings."""
    print("\n\n💡 FIX RECOMMENDATIONS")
    print("=" * 50)
    
    print("1. Completely reinstall TensorFlow:")
    print("   pip uninstall tensorflow tf-keras keras tensorflow-gpu tensorflow-cpu -y")
    print("   pip install tensorflow>=2.15.0")
    print()
    
    print("2. Fix protobuf compatibility (if needed):")
    print("   pip install 'protobuf<4.0.0'")
    print()
    
    print("3. Reinstall sentence-transformers:")
    print("   pip uninstall sentence-transformers -y")
    print("   pip install sentence-transformers>=2.2.2")
    print()
    
    print("4. Kill processes on port 7777:")
    print("   # Windows:")
    print("   netstat -ano | findstr :7777")
    print("   taskkill /PID <PID_NUMBER> /F")
    print()
    print("   # Linux/Mac:")
    print("   lsof -ti:7777 | xargs kill -9")
    print()
    
    print("5. Full dependency refresh (nuclear option):")
    print("   pip freeze > old_requirements.txt")
    print("   pip uninstall -r old_requirements.txt -y")
    print("   pip install -r requirements.txt")

def main():
    """Main diagnostic function."""
    print("Auriel AI TensorFlow Diagnostic Tool")
    print("=" * 50)
    print(f"Python version: {sys.version}")
    print(f"Python executable: {sys.executable}")
    print()
    
    # Run diagnostics
    tf_ok = check_tensorflow_installation()
    check_conflicting_dependencies()
    st_ok = check_sentence_transformers()
    
    # Summary
    print("\n\n📋 DIAGNOSTIC SUMMARY")
    print("=" * 50)
    
    if tf_ok and st_ok:
        print("✅ TensorFlow appears to be working correctly")
        print("   The tf.data error might be intermittent or context-specific")
    elif not tf_ok:
        print("❌ TensorFlow installation issues detected")
        print("   Primary focus: Fix TensorFlow installation")
    elif not st_ok:
        print("❌ sentence-transformers compatibility issues detected")
        print("   Primary focus: Fix sentence-transformers and TensorFlow interaction")
    
    generate_fix_recommendations()
    
    return tf_ok and st_ok

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)