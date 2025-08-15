#!/usr/bin/env python3
"""
Setup Verification Script
Verify all components are ready for Iowa Bar video processing
"""

import os
import sys
from pathlib import Path

def verify_setup():
    """Verify all components are ready"""
    print("=" * 60)
    print("AURIEL AI SETUP VERIFICATION")
    print("=" * 60)
    
    checks = []
    
    # Check 1: Video file exists
    video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
    if os.path.exists(video_path):
        file_size = os.path.getsize(video_path)
        print(f"✅ Video file found: {file_size:,} bytes ({file_size/1024/1024:.1f} MB)")
        checks.append(True)
    else:
        print(f"❌ Video file not found: {video_path}")
        checks.append(False)
    
    # Check 2: Target directory exists
    target_dir = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with"
    if os.path.exists(target_dir):
        print(f"✅ Target directory exists: {target_dir}")
        checks.append(True)
    else:
        print(f"❌ Target directory not found: {target_dir}")
        checks.append(False)
    
    # Check 3: Server file exists
    server_path = "infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py"
    if os.path.exists(server_path):
        print(f"✅ Server file found: {server_path}")
        checks.append(True)
    else:
        print(f"❌ Server file not found: {server_path}")
        checks.append(False)
    
    # Check 4: Python modules
    required_modules = ['requests', 'fastapi', 'uvicorn']
    for module in required_modules:
        try:
            __import__(module)
            print(f"✅ Python module available: {module}")
            checks.append(True)
        except ImportError:
            print(f"❌ Python module missing: {module}")
            checks.append(False)
    
    # Check 5: Orchestration scripts
    scripts = [
        'orchestrate_iowa_bar_processing.py',
        'upload_iowa_bar_video.py',
        'check_server_health.py'
    ]
    
    for script in scripts:
        if os.path.exists(script):
            print(f"✅ Script ready: {script}")
            checks.append(True)
        else:
            print(f"❌ Script missing: {script}")
            checks.append(False)
    
    print("=" * 60)
    
    if all(checks):
        print("🎉 ALL CHECKS PASSED - READY FOR PROCESSING!")
        print("\nTo start processing, run:")
        print("  python orchestrate_iowa_bar_processing.py")
        print("  OR")
        print("  RUN_IOWA_BAR_PROCESSING.bat")
    else:
        print(f"❌ {len([c for c in checks if not c])} checks failed")
        print("Please fix the issues above before proceeding")
    
    print("=" * 60)
    return all(checks)

if __name__ == "__main__":
    verify_setup()