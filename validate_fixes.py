#!/usr/bin/env python3
"""
Quick Validation Script
======================

This script validates our fixes before running the full test.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def validate_imports():
    """Validate that all our new modules can be imported"""
    print("Validating imports...")
    
    try:
        from backend.core.ai_system_adapter import AISystemAdapter
        print("✓ AISystemAdapter imported")
        
        from backend.core.system_registrar import register_all_systems
        print("✓ SystemRegistrar imported")
        
        from backend.core.mock_engine import MockAIEngine
        print("✓ MockAIEngine imported")
        
        from backend.core.clip_generator import ClipGenerator
        print("✓ ClipGenerator imported")
        
        from backend.core.ai_system_registry import AISystemRegistry, SystemStatus, SystemType, SystemPriority
        print("✓ AISystemRegistry imported")
        
        from backend.core.ai_orchestrator import AIOrchestrator, get_orchestrator
        print("✓ AIOrchestrator imported")
        
        return True
        
    except ImportError as e:
        print(f"✗ Import failed: {e}")
        return False

def validate_orchestrator_creation():
    """Validate orchestrator can be created"""
    print("\nValidating orchestrator creation...")
    
    try:
        from backend.core.ai_orchestrator import get_orchestrator
        orchestrator = get_orchestrator()
        print("✓ Orchestrator created")
        
        status = orchestrator.get_orchestrator_status()
        print(f"✓ Status retrieved: {len(status)} fields")
        
        return True
        
    except Exception as e:
        print(f"✗ Orchestrator creation failed: {e}")
        return False

def validate_mock_engine():
    """Validate mock engine works"""
    print("\nValidating mock engine...")
    
    try:
        from backend.core.mock_engine import MockAIEngine
        
        engine = MockAIEngine("Test Engine")
        print("✓ Mock engine created")
        
        status = engine.get_status()
        print(f"✓ Status retrieved: {status['system_name']}")
        
        return True
        
    except Exception as e:
        print(f"✗ Mock engine validation failed: {e}")
        return False

def validate_video_file():
    """Validate test video exists"""
    print("\nValidating test video...")
    
    video_path = Path(r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4")
    
    if video_path.exists():
        size_mb = video_path.stat().st_size / (1024 * 1024)
        print(f"✓ Test video found: {video_path.name}")
        print(f"✓ Size: {size_mb:.1f} MB")
        return True
    else:
        print(f"✗ Test video not found: {video_path}")
        return False

def validate_ffmpeg():
    """Check if ffmpeg is available for clip generation"""
    print("\nValidating ffmpeg...")
    
    try:
        import subprocess
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True, timeout=5)
        
        if result.returncode == 0:
            version_line = result.stdout.split('\n')[0]
            print(f"✓ ffmpeg found: {version_line}")
            return True
        else:
            print("✗ ffmpeg not working properly")
            return False
            
    except FileNotFoundError:
        print("✗ ffmpeg not found - clips may not generate")
        print("  Install ffmpeg or clips will be skipped")
        return False
    except subprocess.TimeoutExpired:
        print("✗ ffmpeg timeout")
        return False
    except Exception as e:
        print(f"✗ ffmpeg check failed: {e}")
        return False

def main():
    """Run all validations"""
    print("=" * 50)
    print("AURIEL AI - FIXES VALIDATION")
    print("=" * 50)
    
    validations = [
        ("Imports", validate_imports),
        ("Orchestrator", validate_orchestrator_creation),
        ("Mock Engine", validate_mock_engine),
        ("Test Video", validate_video_file),
        ("FFmpeg", validate_ffmpeg)
    ]
    
    passed = 0
    total = len(validations)
    
    for name, validator in validations:
        if validator():
            passed += 1
    
    print("\n" + "=" * 50)
    print(f"VALIDATION RESULTS: {passed}/{total} passed")
    
    if passed == total:
        print("✓ ALL VALIDATIONS PASSED - Ready to test!")
    elif passed >= 4:
        print("✓ CORE VALIDATIONS PASSED - Should work (ffmpeg optional)")
    else:
        print("✗ Critical validations failed - needs fixes")
    
    print("=" * 50)
    
    return passed >= 4  # ffmpeg is optional

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\nValidation failed with exception: {e}")
        sys.exit(1)