#!/usr/bin/env python3
"""
Test Whisper Integration in Full System
======================================

Verifies that Whisper transcription works in the integrated auriel_real_server.py
"""

import sys
import time
import requests
import json
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

def test_integration():
    """Test Whisper in the integrated system"""
    
    print("TESTING WHISPER IN INTEGRATED SYSTEM")
    print("=" * 50)
    
    # Check if server is running
    try:
        response = requests.get("http://localhost:8000/api/v1/ai/health")
        if response.status_code != 200:
            print("ERROR: Server not running. Start with: python auriel_real_server.py")
            return False
    except:
        print("ERROR: Cannot connect to server. Start with: python auriel_real_server.py")
        return False
    
    print("✅ Server is running")
    
    # Get system status
    response = requests.get("http://localhost:8000/api/v1/ai/systems/status")
    if response.status_code == 200:
        data = response.json()
        real_ai_systems = []
        for system_name, info in data.get('systems', {}).items():
            if info.get('is_real_ai'):
                real_ai_systems.append(system_name)
        
        print(f"✅ Real AI Systems Active: {real_ai_systems}")
        
        if 'contextual_transcription' in real_ai_systems:
            print("✅ Contextual Transcription (Whisper) is ACTIVE!")
        else:
            print("❌ Contextual Transcription NOT active - Whisper not initialized")
            return False
    
    # Test video processing
    test_video = Path("uploads/20250805_082830_upload_1459d14ffefc_WhatJeffBezosSaysAboutSleep-SleepGods1080ph264.mp4")
    if not test_video.exists():
        print(f"ERROR: Test video not found: {test_video}")
        return False
    
    print(f"\nProcessing video: {test_video.name}")
    
    # Create processing job
    job_data = {
        "video_path": str(test_video),
        "platform": "tiktok",
        "ai_systems": ["contextual_transcription"]
    }
    
    response = requests.post(
        "http://localhost:8000/api/v1/ai/process", 
        json=job_data
    )
    
    if response.status_code != 200:
        print(f"ERROR: Failed to start job: {response.text}")
        return False
    
    job_info = response.json()
    job_id = job_info.get('job_id')
    print(f"✅ Job started: {job_id}")
    
    # Monitor job progress
    print("\nMonitoring transcription...")
    for i in range(30):  # 30 second timeout
        response = requests.get(f"http://localhost:8000/api/v1/ai/job/{job_id}")
        if response.status_code == 200:
            status = response.json()
            if status.get('status') == 'completed':
                print("\n✅ Job completed!")
                
                # Check for real transcription
                clips = status.get('clips', [])
                if clips:
                    first_clip = clips[0]
                    subtitles = first_clip.get('subtitles', {})
                    has_transcription = subtitles.get('has_transcription', False)
                    subtitle_text = subtitles.get('subtitle_entries', [{}])[0].get('text', '')
                    
                    print(f"\nTranscription Status:")
                    print(f"- has_transcription: {has_transcription}")
                    print(f"- First subtitle: '{subtitle_text}'")
                    
                    if has_transcription and 'sleep' in subtitle_text.lower():
                        print("\n✅ SUCCESS: Real Whisper transcription working!")
                        return True
                    else:
                        print("\n❌ FAIL: Still using mock transcription")
                        return False
                break
            else:
                print(f"\rProgress: {status.get('progress', 0):.1f}%", end='')
        
        time.sleep(1)
    
    print("\n❌ Job timed out")
    return False

if __name__ == "__main__":
    success = test_integration()
    sys.exit(0 if success else 1)