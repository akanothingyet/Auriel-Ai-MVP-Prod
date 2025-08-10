#!/usr/bin/env python3
"""
Test full video processing flow from upload to clip generation
"""

import os
import time
import requests
import json
from pathlib import Path

# Server configuration
SERVER_URL = "http://localhost:7777"
TEST_VIDEO = None  # Will find an existing video

def find_test_video():
    """Find an existing test video in storage/uploads"""
    uploads_dir = Path("storage/uploads")
    if uploads_dir.exists():
        for video_file in uploads_dir.glob("*.mp4"):
            print(f"Found test video: {video_file.name}")
            return str(video_file)
    return None

def test_server_health():
    """Test server is healthy"""
    print("\n=== Testing Server Health ===")
    response = requests.get(f"{SERVER_URL}/health")
    if response.status_code == 200:
        data = response.json()
        ai_systems = data.get("ai_systems", {})
        available = ai_systems.get("available_systems", 0)
        print(f"✅ Server healthy - {available}/5 AI systems ready")
        return True
    else:
        print(f"❌ Server unhealthy: {response.status_code}")
        return False

def upload_video(video_path):
    """Upload a video file"""
    print("\n=== Uploading Video ===")
    
    with open(video_path, 'rb') as f:
        files = {'file': (os.path.basename(video_path), f, 'video/mp4')}
        response = requests.post(f"{SERVER_URL}/api/v1/storage/upload/direct", files=files)
    
    if response.status_code == 200:
        data = response.json()
        upload_id = data.get("upload_id")
        print(f"✅ Video uploaded: {upload_id}")
        return upload_id
    else:
        print(f"❌ Upload failed: {response.status_code}")
        return None

def start_ai_analysis(upload_id):
    """Start AI analysis on uploaded video"""
    print("\n=== Starting AI Analysis ===")
    
    response = requests.post(f"{SERVER_URL}/api/v1/ai/analyze/{upload_id}")
    
    if response.status_code == 200:
        data = response.json()
        job_id = data.get("job_id")
        print(f"✅ AI analysis started: {job_id}")
        return job_id
    else:
        print(f"❌ AI analysis failed: {response.status_code}")
        return None

def check_job_status(job_id):
    """Check processing job status"""
    response = requests.get(f"{SERVER_URL}/api/v1/ai/job/{job_id}")
    
    if response.status_code == 200:
        return response.json()
    return None

def wait_for_processing(job_id, timeout=120):
    """Wait for video processing to complete"""
    print("\n=== Processing Video ===")
    
    start_time = time.time()
    last_progress = -1
    
    while time.time() - start_time < timeout:
        status = check_job_status(job_id)
        
        if status:
            progress = status.get("progress", 0)
            state = status.get("status", "unknown")
            
            # Show progress updates
            if progress != last_progress:
                print(f"⏳ Progress: {progress:.1f}% - {state}")
                last_progress = progress
            
            if state == "completed":
                print("✅ Processing completed!")
                return status
            elif state == "failed":
                print(f"❌ Processing failed: {status.get('error', 'Unknown error')}")
                return None
        
        time.sleep(2)
    
    print("❌ Processing timeout")
    return None

def check_clips(upload_id):
    """Check if clips were generated"""
    print("\n=== Checking Generated Clips ===")
    
    clips_dir = Path(f"storage/clips/{upload_id}")
    
    if clips_dir.exists():
        clips = list(clips_dir.glob("*.mp4"))
        print(f"✅ Found {len(clips)} clips:")
        for clip in clips:
            size_mb = clip.stat().st_size / (1024 * 1024)
            print(f"   - {clip.name}: {size_mb:.2f} MB")
        return len(clips) > 0
    else:
        print(f"❌ No clips directory found at {clips_dir}")
        return False

def main():
    """Run full video processing test"""
    print("=" * 60)
    print("AURIEL AI - FULL VIDEO PROCESSING TEST")
    print("=" * 60)
    
    # Check server health
    if not test_server_health():
        print("\n❌ Server is not healthy. Please start the server first.")
        return
    
    # Find test video
    test_video = find_test_video()
    if not test_video:
        print("\n❌ No test video found. Please upload a video first.")
        return
    
    # Upload video
    upload_id = upload_video(test_video)
    if not upload_id:
        return
    
    # Start AI analysis
    job_id = start_ai_analysis(upload_id)
    if not job_id:
        return
    
    # Wait for processing
    result = wait_for_processing(job_id)
    if not result:
        return
    
    # Check clips
    clips_generated = check_clips(upload_id)
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    if clips_generated:
        print("✅ SUCCESS: Video processed and clips generated!")
        print(f"   Upload ID: {upload_id}")
        print(f"   View clips at: {SERVER_URL}/clips")
    else:
        print("❌ FAILED: No clips were generated")
        print("   Check server logs for errors")

if __name__ == "__main__":
    main()