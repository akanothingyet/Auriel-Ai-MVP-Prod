#!/usr/bin/env python3
"""
Quick verification that System 30 is properly implemented
"""

import sys
from pathlib import Path

# Add project paths
project_root = Path(__file__).parent
sys.path.append(str(project_root))
sys.path.append(str(project_root / "src"))

def verify_system_30():
    """Verify System 30 is properly implemented"""
    
    print("🔍 Verifying System 30: Duration Intelligence Engine")
    print("=" * 55)
    
    # Check 1: Directory structure
    print("\n📁 Checking directory structure...")
    system_dir = project_root / "src" / "backend" / "systems" / "system_30_duration_intelligence"
    
    required_files = [
        "__init__.py",
        "main_engine.py", 
        "system_config.yaml"
    ]
    
    all_files_exist = True
    for file_name in required_files:
        file_path = system_dir / file_name
        if file_path.exists():
            print(f"✅ {file_name}")
        else:
            print(f"❌ {file_name} - MISSING")
            all_files_exist = False
    
    if not all_files_exist:
        print("❌ Missing required files!")
        return False
    
    # Check 2: Import test
    print("\n📦 Testing imports...")
    try:
        from src.backend.systems.system_30_duration_intelligence import DurationIntelligenceEngine
        print("✅ DurationIntelligenceEngine import successful")
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False
    
    # Check 3: Configuration validation
    print("\n⚙️  Validating configuration...")
    try:
        import yaml
        config_path = system_dir / "system_config.yaml"
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        required_config_fields = [
            'system_id', 'name', 'version', 'module_path', 'class_name'
        ]
        
        config_valid = True
        for field in required_config_fields:
            if field in config:
                print(f"✅ {field}: {config[field]}")
            else:
                print(f"❌ {field} - MISSING")
                config_valid = False
        
        if not config_valid:
            return False
            
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        return False
    
    # Check 4: Basic instantiation
    print("\n🏗️  Testing engine instantiation...")
    try:
        engine = DurationIntelligenceEngine()
        print("✅ Engine instantiation successful")
        
        # Check system info
        info = engine.get_system_info()
        print(f"   System ID: {info['system_id']}")
        print(f"   Version: {info['version']}")
        print(f"   Type: {info['system_type']}")
        
    except Exception as e:
        print(f"❌ Engine instantiation failed: {e}")
        return False
    
    # Check 5: Dependencies
    print("\n📚 Checking dependencies...")
    try:
        import numpy
        print(f"✅ numpy {numpy.__version__}")
    except ImportError:
        print("❌ numpy - MISSING")
        return False
    
    try:
        import scipy
        print(f"✅ scipy {scipy.__version__}")
    except ImportError:
        print("❌ scipy - MISSING")
        return False
    
    try:
        import yaml
        print(f"✅ PyYAML available")
    except ImportError:
        print("❌ PyYAML - MISSING")
        return False
    
    print("\n" + "=" * 55)
    print("🎉 System 30 verification PASSED!")
    print("\n📋 Summary:")
    print("   ✅ All required files present")
    print("   ✅ Engine imports correctly")
    print("   ✅ Configuration is valid")
    print("   ✅ Engine instantiates successfully")
    print("   ✅ All dependencies available")
    print("\n🚀 System 30 is ready for auto-registration!")
    
    return True

if __name__ == "__main__":
    success = verify_system_30()
    sys.exit(0 if success else 1)