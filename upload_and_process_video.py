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
            print("✅ Server is healthy")
            return True
    except Exception as e:
        print(f"❌ Server health check failed: {e}")
    return False

def upload_video():
    """Upload video to the server"""
    print(f"\n📤 Uploading video: {os.path.basename(VIDEO_PATH)}")
    
    if not os.path.exists(VIDEO_PATH):
        print(f"❌ Video file not found: {VIDEO_PATH}")
        return None
    
    file_size = os.path.getsize(VIDEO_PATH) / (1024 * 1024)  # MB
    print(f"📁 File size: {file_size:.2f} MB")
    
    try:
        with open(VIDEO_PATH, 'rb') as f:
            files = {'file': (os.path.basename(VIDEO_PATH), f, 'video/mp4')}
            
            print("⏳ Uploading... (this may take a moment)")
            response = requests.post(
                f"{SERVER_URL}/api/v1/storage/upload/direct",
                files=files,
                timeout=300  # 5 minute timeout for large files
            )
            
            if response.status_code == 200:
                result = response.json()
                upload_id = result.get('upload_id')
                print(f"✅ Upload successful! Upload ID: {upload_id}")
                print(f"📊 Response: {json.dumps(result, indent=2)}")
                return upload_id
            else:
                print(f"❌ Upload failed: {response.status_code}")
                print(f"Response: {response.text}")
                return None
                
    except Exception as e:
        print(f"❌ Upload error: {e}")
        return None

def monitor_processing(upload_id):
    """Monitor the processing status"""
    print(f"\n🔄 Monitoring processing for upload: {upload_id}")
    
    # Give the server some time to process
    max_wait = 300  # 5 minutes max
    check_interval = 5  # Check every 5 seconds
    elapsed = 0
    
    while elapsed < max_wait:
        print(f"⏳ Processing... ({elapsed}s elapsed)")
        time.sleep(check_interval)
        elapsed += check_interval
        
        # Check if clips directory has been created for this upload
        clips_dir = os.path.join(STORAGE_CLIPS_DIR, upload_id)
        if os.path.exists(clips_dir):
            clips = [f for f in os.listdir(clips_dir) if f.endswith('.mp4')]
            if clips:
                print(f"✅ Found {len(clips)} clips generated!")
                return clips_dir, clips
    
    print("⚠️ Processing timeout - checking for any generated clips")
    return None, []

def copy_clips_to_target(upload_id, clips):
    """Copy generated clips to target directory"""
    print(f"\n📦 Copying clips to target directory")
    
    source_dir = os.path.join(STORAGE_CLIPS_DIR, upload_id)
    
    if not os.path.exists(source_dir):
        print(f"❌ Source directory not found: {source_dir}")
        # Check the main clips directory
        alt_source = STORAGE_CLIPS_DIR
        if os.path.exists(alt_source):
            print(f"📁 Checking alternative location: {alt_source}")
            all_clips = []
            for root, dirs, files in os.walk(alt_source):
                for file in files:
                    if file.endswith('.mp4'):
                        all_clips.append(os.path.join(root, file))
            
            if all_clips:
                print(f"✅ Found {len(all_clips)} clips in storage")
                for clip_path in all_clips[:5]:  # Copy first 5 clips
                    clip_name = os.path.basename(clip_path)
                    target_path = os.path.join(TARGET_DIR, f"iowa_bar_clip_{clip_name}")
                    shutil.copy2(clip_path, target_path)
                    print(f"✅ Copied: {clip_name} -> {target_path}")
                return True
        return False
    
    copied = 0
    for clip in clips:
        source_path = os.path.join(source_dir, clip)
        target_path = os.path.join(TARGET_DIR, f"iowa_bar_{clip}")
        
        try:
            shutil.copy2(source_path, target_path)
            print(f"✅ Copied: {clip} -> {target_path}")
            copied += 1
        except Exception as e:
            print(f"❌ Failed to copy {clip}: {e}")
    
    return copied > 0

def main():
    """Main execution flow"""
    print("=" * 60)
    print("AURIEL AI VIDEO PROCESSING - IOWA BAR VIDEO")
    print("=" * 60)
    
    # Step 1: Check server health
    if not check_server_health():
        print("❌ Server is not running. Please start the server first.")
        return
    
    # Step 2: Upload video
    upload_id = upload_video()
    if not upload_id:
        print("❌ Failed to upload video")
        return
    
    # Step 3: Monitor processing
    clips_dir, clips = monitor_processing(upload_id)
    
    # Step 4: Copy clips to target directory
    if clips:
        success = copy_clips_to_target(upload_id, clips)
        if success:
            print(f"\n🎉 SUCCESS! Clips have been generated and saved to:")
            print(f"📁 {TARGET_DIR}")
        else:
            print("❌ Failed to copy clips to target directory")
    else:
        print("⚠️ No clips were generated - checking for fallback generation...")
        
        # Try to generate clips directly if server processing failed
        print("\n🔧 Attempting direct clip generation as fallback...")
        from generate_iowa_clips import generate_clips_from_video
        
        try:
            clips = generate_clips_from_video(
                VIDEO_PATH,
                TARGET_DIR,
                num_clips=5,
                clip_duration=20
            )
            if clips:
                print(f"✅ Fallback generation successful! Created {len(clips)} clips")
            else:
                print("❌ Fallback generation also failed")
        except Exception as e:
            print(f"❌ Fallback generation error: {e}")
    
    print("\n" + "=" * 60)
    print("PROCESSING COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()