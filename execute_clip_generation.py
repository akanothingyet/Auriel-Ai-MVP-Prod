#!/usr/bin/env python3
"""
Execute Clip Generation - Run the Iowa Bar clip generator
"""

import subprocess
import sys
import os
from pathlib import Path

def main():
    """Execute the clip generation"""
    
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    print("✂️ Executing Iowa Bar Clip Generation")
    print("=" * 50)
    
    try:
        # Run the clip generator
        result = subprocess.run([
            sys.executable, 'generate_iowa_clips.py'
        ], check=False)
        
        print(f"📊 Clip generation exit code: {result.returncode}")
        
        # Check if clips were generated
        clips_dir = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with"
        
        # Look for generated clips
        clip_files = []
        if os.path.exists(clips_dir):
            for file in os.listdir(clips_dir):
                if file.endswith('.mp4') and 'iowa_bar' in file.lower():
                    full_path = os.path.join(clips_dir, file)
                    if os.path.getsize(full_path) > 1000:  # At least 1KB
                        clip_files.append(full_path)
        
        print(f"📹 Found {len(clip_files)} generated clips:")
        for clip in clip_files:
            size = os.path.getsize(clip)
            print(f"  - {os.path.basename(clip)} ({size:,} bytes)")
        
        if clip_files:
            print("✅ Clip generation successful!")
            return 0
        else:
            print("❌ No valid clips generated!")
            return 1
            
    except Exception as e:
        print(f"💥 Failed to execute clip generation: {e}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)