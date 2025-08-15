#!/usr/bin/env python3
"""
ML_DTYPES Compatibility Test
============================

Tests the ml_dtypes fix to ensure float8_e3m4 is available and transformers can import.
This resolves the "module 'ml_dtypes' has no attribute 'float8_e3m4'" error.
"""

import sys
import subprocess
from pathlib import Path

def test_import(name: str, import_statement: str) -> bool:
    """Test if an import statement works."""
    try:
        exec(import_statement)
        print(f"✅ {name}: OK")
        return True
    except Exception as e:
        print(f"❌ {name}: {e}")
        return False

def get_version(package: str) -> str:
    """Get installed version of a package."""
    try:
        import pkg_resources
        return pkg_resources.get_distribution(package).version
    except:
        return "Not installed"

def main():
    """Test the ml_dtypes fix."""
    print("🔧 Testing ml_dtypes compatibility fix...")
    print("=" * 50)
    
    # Check versions
    print("\n📦 Package Versions:")
    print(f"   TensorFlow: {get_version('tensorflow')}")
    print(f"   ml-dtypes: {get_version('ml-dtypes')}")
    print(f"   transformers: {get_version('transformers')}")
    
    # Test critical imports
    print("\n🧪 Testing Critical Imports:")
    
    tests = [
        ("TensorFlow", "import tensorflow as tf"),
        ("ml_dtypes", "import ml_dtypes"),
        ("float8_e3m4", "from ml_dtypes import float8_e3m4"),
        ("transformers", "from transformers import pipeline"),
        ("transformers.models", "from transformers.models.bert import BertModel"),
    ]
    
    all_passed = True
    for name, import_stmt in tests:
        if not test_import(name, import_stmt):
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("🎉 SUCCESS: All imports working!")
        print("✅ ml_dtypes fix resolved the compatibility issue")
        print("✅ Transformers can now import without float8_e3m4 error")
        print("\n💡 Next steps:")
        print("   1. Run: pip install -r requirements.txt --upgrade")
        print("   2. Start the AI orchestrator server")
        print("   3. Verify all 52 AI systems load")
        return True
    else:
        print("❌ FAILED: Some imports still failing")
        print("\n💡 To fix:")
        print("   1. Run: pip install -r requirements.txt --upgrade --force-reinstall")
        print("   2. Restart your Python environment")
        print("   3. Run this test again")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)