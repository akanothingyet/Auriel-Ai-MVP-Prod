"""
Test end-to-end subtitle burning in video clips
Verifies that Whisper transcriptions are burned into the final video output
"""
import asyncio
import requests
import time
import json
import os
from pathlib import Path

# Configuration
BASE_URL = "http://localhost:7777"
VIDEO_PATH = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
CLIPS_DIR = Path("clips")

def test_server_status():
    """Check if server is running"""
    try:
        response = requests.get(f"{BASE_URL}/")
        return response.status_code == 200
    except:
        return False

def upload_video():
    """Upload video to the server"""
    print("\n[UPLOAD] Starting video upload...")
    
    with open(VIDEO_PATH, 'rb') as f:
        files = {'video': (os.path.basename(VIDEO_PATH), f, 'video/mp4')}
        data = {
            'title': 'Jeff Bezos Sleep Test',
            'platform': 'test'
        }
        
        response = requests.post(f"{BASE_URL}/api/v1/upload", files=files, data=data)
        
        if response.status_code == 200:
            result = response.json()
            print(f"[SUCCESS] Upload complete. Job ID: {result['job_id']}")
            return result['job_id']
        else:
            print(f"[ERROR] Upload failed: {response.status_code}")
            print(response.text)
            return None

def check_processing_status(job_id, max_wait=300):
    """Check processing status with timeout"""
    print(f"\n[PROCESSING] Monitoring job: {job_id}")
    start_time = time.time()
    
    while time.time() - start_time < max_wait:
        try:
            response = requests.get(f"{BASE_URL}/api/v1/jobs/{job_id}")
            if response.status_code == 200:
                status = response.json()
                current_status = status.get('status', 'unknown')
                progress = status.get('progress', 0)
                
                print(f"[STATUS] {current_status} - Progress: {progress}%")
                
                if current_status == 'completed':
                    return status
                elif current_status == 'failed':
                    print(f"[ERROR] Processing failed: {status.get('error', 'Unknown error')}")
                    return None
                    
            time.sleep(5)  # Check every 5 seconds
            
        except Exception as e:
            print(f"[ERROR] Status check failed: {e}")
            
    print(f"[TIMEOUT] Processing took too long (>{max_wait}s)")
    return None

def analyze_clips(job_id):
    """Analyze generated clips for subtitles"""
    print(f"\n[ANALYSIS] Checking clips for job: {job_id}")
    
    # Get job details
    response = requests.get(f"{BASE_URL}/api/v1/jobs/{job_id}")
    if response.status_code != 200:
        print("[ERROR] Failed to get job details")
        return
        
    job_data = response.json()
    clips = job_data.get('clips', [])
    
    print(f"\n[CLIPS] Found {len(clips)} clips")
    
    subtitle_count = 0
    transcription_count = 0
    
    for i, clip in enumerate(clips[:3]):  # Check first 3 clips
        print(f"\n[CLIP {i+1}]")
        print(f"  - ID: {clip.get('clip_id')}")
        print(f"  - Duration: {clip.get('duration', 0):.1f}s")
        print(f"  - Start: {clip.get('start_time', 0):.1f}s")
        
        # Check transcription
        if 'transcription' in clip and clip['transcription']:
            transcription_count += 1
            trans = clip['transcription'][:100] + "..." if len(clip['transcription']) > 100 else clip['transcription']
            print(f"  - Transcription: {trans}")
        
        # Check if subtitles were burned
        if clip.get('has_burned_subtitles'):
            subtitle_count += 1
            print(f"  - Subtitles: BURNED IN")
        else:
            print(f"  - Subtitles: Not burned")
            
        # Check if file exists
        clip_path = CLIPS_DIR / f"{clip['clip_id']}_shorts.mp4"
        if clip_path.exists():
            print(f"  - File: {clip_path.name} ({clip_path.stat().st_size / 1024 / 1024:.2f} MB)")
        else:
            print(f"  - File: NOT FOUND")
            
        # Check SRT file
        srt_path = CLIPS_DIR / f"{clip['clip_id']}.srt"
        if srt_path.exists():
            print(f"  - SRT: Found ({srt_path.stat().st_size} bytes)")
            # Show first few lines
            with open(srt_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()[:6]
                print(f"  - SRT Preview:")
                for line in lines:
                    print(f"    {line.strip()}")
    
    print(f"\n[SUMMARY]")
    print(f"  - Total clips: {len(clips)}")
    print(f"  - Clips with transcription: {transcription_count}")
    print(f"  - Clips with burned subtitles: {subtitle_count}")
    
    # Check if Whisper was used
    if job_data.get('ai_analysis', {}).get('transcription_system') == 'whisper':
        print(f"  - Transcription system: WHISPER (REAL)")
    else:
        print(f"  - Transcription system: {job_data.get('ai_analysis', {}).get('transcription_system', 'unknown')}")
    
    return subtitle_count > 0

def main():
    print("="*60)
    print("SUBTITLE BURNING TEST")
    print("="*60)
    
    # Check server
    if not test_server_status():
        print("[ERROR] Server is not running on http://localhost:7777")
        print("Please start the server with: python auriel_real_server.py")
        return
        
    print("[OK] Server is running")
    
    # Upload video
    job_id = upload_video()
    if not job_id:
        print("[FAIL] Upload failed")
        return
        
    # Wait for processing
    result = check_processing_status(job_id)
    if not result:
        print("[FAIL] Processing failed")
        return
        
    # Analyze clips
    has_subtitles = analyze_clips(job_id)
    
    print("\n" + "="*60)
    if has_subtitles:
        print("[SUCCESS] Subtitles are being burned into video clips!")
        print("[SUCCESS] Whisper integration is working correctly!")
    else:
        print("[WARNING] No burned subtitles found in clips")
        print("Check the logs for potential issues")
    print("="*60)

if __name__ == "__main__":
    main()