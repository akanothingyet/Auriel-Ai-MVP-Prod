#!/usr/bin/env python3
"""Validate pyproject.toml configuration"""

import tomllib
import sys
from pathlib import Path

def validate_pyproject():
    """Validate the pyproject.toml file"""
    pyproject_path = Path(__file__).parent / "pyproject.toml"
    
    try:
        with open(pyproject_path, 'rb') as f:
            data = tomllib.load(f)
        
        print("✅ pyproject.toml is valid TOML")
        
        # Check required sections
        required_sections = ['build-system', 'project']
        for section in required_sections:
            if section in data:
                print(f"✅ Found required section: {section}")
            else:
                print(f"❌ Missing required section: {section}")
                return False
        
        # Check build-system
        if 'requires' in data['build-system']:
            print(f"✅ Build requirements: {data['build-system']['requires']}")
        
        # Check project metadata
        project = data['project']
        print(f"✅ Package name: {project.get('name', 'NOT SET')}")
        print(f"✅ Version: {project.get('version', 'NOT SET')}")
        print(f"✅ Python requirement: {project.get('requires-python', 'NOT SET')}")
        
        # Check dependencies
        deps = project.get('dependencies', [])
        print(f"✅ Dependencies: {len(deps)} packages")
        for dep in deps:
            print(f"   - {dep}")
        
        # Check setuptools config
        if 'tool' in data and 'setuptools' in data['tool']:
            setuptools = data['tool']['setuptools']
            print(f"✅ Packages: {setuptools.get('packages', [])}")
            
            # Check package-dir separately
            if 'package-dir' in data['tool']['setuptools']:
                print(f"✅ Package directory mapping: {data['tool']['setuptools']['package-dir']}")
            elif 'tool' in data and 'setuptools' in data['tool'] and 'package-dir' in data['tool']['setuptools']:
                print(f"✅ Package directory mapping found")
        
        print("\n✅ All validation checks passed!")
        return True
        
    except tomllib.TOMLDecodeError as e:
        print(f"❌ TOML parsing error: {e}")
        print(f"   Line {e.lineno}, Column {e.colno}: {e.msg}")
        return False
    except Exception as e:
        print(f"❌ Validation error: {e}")
        return False

if __name__ == "__main__":
    success = validate_pyproject()
    sys.exit(0 if success else 1)