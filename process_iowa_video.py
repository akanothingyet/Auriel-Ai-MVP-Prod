#!/usr/bin/env python3
"""
Upload Iowa Bar video to Auriel AI server and process it
"""

import requests
import os
import time
import json
import shutil
from pathlib import Path

# Configuration
SERVER_URL = "http://localhost:7777"
VIDEO_PATH = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
TARGET_DIR = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with"
STORAGE_CLIPS_DIR = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\storage\clips"

def check_server_health():
    """Check if server is running"""
    try:
        response = requests.get(f"{SERVER_URL}/health", timeout=5)
        if response.status_code == 200:
            print("[OK] Server is healthy")
            return True
    except Exception as e:
        print(f"[ERROR] Server health check failed: {e}")
    return False

def upload_video():
    """Upload video to the server"""
    print(f"\n[UPLOAD] Uploading video: {os.path.basename(VIDEO_PATH)}")
    
    if not os.path.exists(VIDEO_PATH):
        print(f"[ERROR] Video file not found: {VIDEO_PATH}")
        return None
    
    file_size = os.path.getsize(VIDEO_PATH) / (1024 * 1024)  # MB
    print(f"[INFO] File size: {file_size:.2f} MB")
    
    try:
        with open(VIDEO_PATH, 'rb') as f:
            files = {'file': (os.path.basename(VIDEO_PATH), f, 'video/mp4')}
            
            print("[INFO] Uploading... (this may take a moment)")
            response = requests.post(
                f"{SERVER_URL}/api/v1/storage/upload/direct",
                files=files,
                timeout=300  # 5 minute timeout for large files
            )
            
            if response.status_code == 200:
                result = response.json()
                upload_id = result.get('upload_id')
                print(f"[SUCCESS] Upload complete! Upload ID: {upload_id}")
                
                # Print processing info
                if 'processing' in result:
                    proc = result['processing']
                    print(f"[INFO] Systems used: {proc.get('systems_used', 0)}")
                    print(f"[INFO] Clips generated: {proc.get('clips_generated', 0)}")
                    print(f"[INFO] Processing time: {proc.get('processing_time', 0):.2f}s")
                
                return upload_id
            else:
                print(f"[ERROR] Upload failed: {response.status_code}")
                print(f"Response: {response.text}")
                return None
                
    except Exception as e:
        print(f"[ERROR] Upload error: {e}")
        return None

def find_generated_clips(upload_id):
    """Find any clips that were generated"""
    print(f"\n[SEARCH] Looking for generated clips...")
    
    clips_found = []
    
    # Check upload-specific directory
    upload_clips_dir = os.path.join(STORAGE_CLIPS_DIR, upload_id)
    if os.path.exists(upload_clips_dir):
        clips = [f for f in os.listdir(upload_clips_dir) if f.endswith('.mp4')]
        if clips:
            print(f"[FOUND] {len(clips)} clips in {upload_clips_dir}")
            for clip in clips:
                clips_found.append(os.path.join(upload_clips_dir, clip))
    
    # Check main clips directory
    if os.path.exists(STORAGE_CLIPS_DIR):
        for root, dirs, files in os.walk(STORAGE_CLIPS_DIR):
            for file in files:
                if file.endswith('.mp4') and upload_id in file:
                    full_path = os.path.join(root, file)
                    if full_path not in clips_found:
                        clips_found.append(full_path)
    
    print(f"[INFO] Total clips found: {len(clips_found)}")
    return clips_found

def copy_clips_to_target(clips):
    """Copy generated clips to target directory"""
    if not clips:
        print("[WARNING] No clips to copy")
        return False
    
    print(f"\n[COPY] Copying {len(clips)} clips to target directory")
    
    os.makedirs(TARGET_DIR, exist_ok=True)
    copied = 0
    
    for i, clip_path in enumerate(clips, 1):
        clip_name = f"iowa_bar_clip_{i:02d}.mp4"
        target_path = os.path.join(TARGET_DIR, clip_name)
        
        try:
            shutil.copy2(clip_path, target_path)
            print(f"[COPIED] {clip_name} -> {target_path}")
            copied += 1
        except Exception as e:
            print(f"[ERROR] Failed to copy clip: {e}")
    
    return copied > 0

def generate_fallback_clips():
    """Generate clips using ffmpeg as fallback"""
    print("\n[FALLBACK] Generating clips directly with ffmpeg...")
    
    import subprocess
    
    if not os.path.exists(VIDEO_PATH):
        print("[ERROR] Video file not found")
        return []
    
    os.makedirs(TARGET_DIR, exist_ok=True)
    clips_created = []
    
    # Generate 5 clips at different timestamps
    clip_times = [
        (0, 20, "opening"),
        (30, 20, "approach"),
        (60, 15, "shot"),
        (90, 20, "reaction"),
        (120, 20, "ending")
    ]
    
    for i, (start, duration, name) in enumerate(clip_times, 1):
        output_path = os.path.join(TARGET_DIR, f"iowa_bar_{name}_clip.mp4")
        
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(start),
            "-i", VIDEO_PATH,
            "-t", str(duration),
            "-c", "copy",
            "-avoid_negative_ts", "make_zero",
            output_path
        ]
        
        try:
            print(f"[FFMPEG] Creating {name} clip (start: {start}s, duration: {duration}s)")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                print(f"[SUCCESS] Created: {os.path.basename(output_path)}")
                clips_created.append(output_path)
            else:
                print(f"[WARNING] Failed to create {name} clip")
                
        except Exception as e:
            print(f"[ERROR] FFmpeg error: {e}")
    
    return clips_created

def main():
    """Main execution flow"""
    print("=" * 60)
    print("AURIEL AI VIDEO PROCESSING - IOWA BAR VIDEO")
    print("=" * 60)
    
    # Step 1: Check server health
    if not check_server_health():
        print("[ERROR] Server is not running. Please start the server first.")
        return
    
    # Step 2: Upload video
    upload_id = upload_video()
    if not upload_id:
        print("[ERROR] Failed to upload video")
        return
    
    # Step 3: Wait a bit for processing
    print("\n[WAIT] Giving server time to process...")
    time.sleep(10)
    
    # Step 4: Find generated clips
    clips = find_generated_clips(upload_id)
    
    # Step 5: Copy clips or generate fallback
    if clips:
        success = copy_clips_to_target(clips)
        if success:
            print(f"\n[SUCCESS] Clips have been saved to: {TARGET_DIR}")
    else:
        print("[WARNING] No clips found from server, using fallback generation...")
        fallback_clips = generate_fallback_clips()
        if fallback_clips:
            print(f"\n[SUCCESS] Fallback clips created: {len(fallback_clips)} clips")
            print(f"[SUCCESS] Clips saved to: {TARGET_DIR}")
        else:
            print("[ERROR] Failed to generate any clips")
    
    # List final clips in target directory
    print("\n[FINAL] Clips in target directory:")
    if os.path.exists(TARGET_DIR):
        clips_in_target = [f for f in os.listdir(TARGET_DIR) if f.endswith('.mp4') and 'iowa' in f.lower()]
        for clip in clips_in_target:
            size_mb = os.path.getsize(os.path.join(TARGET_DIR, clip)) / (1024 * 1024)
            print(f"  - {clip} ({size_mb:.2f} MB)")
    
    print("\n" + "=" * 60)
    print("PROCESSING COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()