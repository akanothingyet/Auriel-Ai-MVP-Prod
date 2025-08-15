#!/usr/bin/env python3
"""
Validate Clip Generation Requirements
====================================

Check that we have everything needed to generate clips from the Iowa Bar video.
"""

import os
import subprocess
import sys
from pathlib import Path

def check_ffmpeg():
    """Check if ffmpeg is available"""
    print("🔍 Checking ffmpeg availability...")
    
    try:
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            # Extract version info
            first_line = result.stdout.split('\n')[0]
            print(f"✅ ffmpeg found: {first_line}")
            return True
        else:
            print("❌ ffmpeg not working properly")
            return False
    except FileNotFoundError:
        print("❌ ffmpeg not found in PATH")
        print("💡 Install ffmpeg: https://ffmpeg.org/download.html")
        return False
    except Exception as e:
        print(f"❌ Error checking ffmpeg: {e}")
        return False

def check_video_file():
    """Check if the test video exists"""
    video_path = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
    
    print(f"🔍 Checking test video...")
    print(f"📍 Path: {video_path}")
    
    if os.path.exists(video_path):
        size = os.path.getsize(video_path)
        size_mb = size / (1024 * 1024)
        print(f"✅ Video found: {size_mb:.1f} MB")
        return True, video_path
    else:
        print("❌ Video file not found")
        return False, video_path

def check_output_directory():
    """Check if output directory is accessible"""
    output_dir = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with"
    
    print(f"🔍 Checking output directory...")
    print(f"📂 Path: {output_dir}")
    
    try:
        os.makedirs(output_dir, exist_ok=True)
        
        # Test write access
        test_file = os.path.join(output_dir, 'test_write.tmp')
        with open(test_file, 'w') as f:
            f.write('test')
        os.remove(test_file)
        
        print("✅ Output directory accessible")
        return True
    except Exception as e:
        print(f"❌ Output directory not accessible: {e}")
        return False

def test_basic_clip_creation(video_path):
    """Test creating a very basic clip"""
    print("🧪 Testing basic clip creation...")
    
    output_dir = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with"
    test_clip = os.path.join(output_dir, "test_clip_validation.mp4")
    
    try:
        # Create a 5-second clip from the beginning
        cmd = [
            'ffmpeg', '-y', '-i', video_path,
            '-t', '5', '-c', 'copy', test_clip
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0 and os.path.exists(test_clip):
            size = os.path.getsize(test_clip)
            print(f"✅ Test clip created: {size:,} bytes")
            
            # Clean up test clip
            try:
                os.remove(test_clip)
                print("🧹 Test clip cleaned up")
            except:
                pass
                
            return True
        else:
            print(f"❌ Test clip creation failed: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Test clip creation error: {e}")
        return False

def main():
    """Run all validation checks"""
    print("🔧 Validating Clip Generation Requirements")
    print("=" * 50)
    
    checks = []
    
    # Check ffmpeg
    checks.append(("ffmpeg", check_ffmpeg()))
    
    # Check video file
    video_exists, video_path = check_video_file()
    checks.append(("video_file", video_exists))
    
    # Check output directory
    checks.append(("output_directory", check_output_directory()))
    
    # Test basic clip creation if prerequisites met
    if all(check[1] for check in checks):
        checks.append(("clip_creation", test_basic_clip_creation(video_path)))
    
    print("\n📊 Validation Results:")
    print("-" * 25)
    
    all_passed = True
    for check_name, passed in checks:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{check_name:20} {status}")
        if not passed:
            all_passed = False
    
    print("-" * 25)
    
    if all_passed:
        print("🎉 ALL CHECKS PASSED - Ready for clip generation!")
        return 0
    else:
        print("❌ SOME CHECKS FAILED - Fix issues before proceeding")
        return 1

if __name__ == "__main__":
    sys.exit(main())