#!/usr/bin/env python3
"""
Pipeline Test Runner - Execute the complete video processing test
"""

import subprocess
import sys
import os
from pathlib import Path

def main():
    """Run the pipeline test"""
    
    # Change to project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    print("🚀 Starting Auriel AI Video Processing Pipeline Test")
    print("=" * 60)
    
    try:
        # Run the test script
        result = subprocess.run([
            sys.executable, 'test_complete_video_pipeline.py'
        ], capture_output=False, text=True)
        
        if result.returncode == 0:
            print("✅ Pipeline test completed successfully!")
        else:
            print("❌ Pipeline test failed!")
            
        return result.returncode
        
    except Exception as e:
        print(f"💥 Failed to run pipeline test: {e}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)