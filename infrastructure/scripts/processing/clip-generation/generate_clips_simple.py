#!/usr/bin/env python3
"""
Generate Actual Clip Files - Simple Version
"""

import subprocess
import os
import json
import requests
import time
from pathlib import Path

# Configuration
DIRECTUS_URL = "http://localhost:8055"
DIRECTUS_EMAIL = "os.getenv('LEGACY_ADMIN_EMAIL')"
DIRECTUS_PASSWORD = os.getenv("LEGACY_ADMIN_PASSWORD")
SOURCE_VIDEO_ID = "fad278b8-5fc2-420a-adf8-2844ffe43424"

# Clip definitions
CLIPS = [
    {
        "title": "Best Golf Hole-in-One Attempt",
        "platform": "tiktok",
        "start_time": 15.5,
        "end_time": 75.8,
        "duration": 60.3,
        "viral_score": 0.87
    },
    {
        "title": "Golf Bar Challenge Reaction",
        "platform": "youtube", 
        "start_time": 45.2,
        "end_time": 105.7,
        "duration": 60.5,
        "viral_score": 0.92
    },
    {
        "title": "Hole-in-One Setup",
        "platform": "instagram",
        "start_time": 78.3,
        "end_time": 108.9,
        "duration": 30.6,
        "viral_score": 0.81
    }
]

def login_directus():
    """Login to Directus"""
    response = requests.post(f"{DIRECTUS_URL}/auth/login", json={
        "email": DIRECTUS_EMAIL,
        "password": DIRECTUS_PASSWORD
    })
    
    if response.status_code == 200:
        data = response.json()
        token = data["data"]["access_token"]
        print("SUCCESS: Logged into Directus")
        return token
    else:
        print(f"ERROR: Failed to login: {response.text}")
        return None

def download_video(token, file_id, output_path):
    """Download video from Directus"""
    print("Downloading source video...")
    
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{DIRECTUS_URL}/assets/{file_id}", headers=headers)
    
    if response.status_code == 200:
        with open(output_path, 'wb') as f:
            f.write(response.content)
        
        file_size = os.path.getsize(output_path) / (1024 * 1024)
        print(f"SUCCESS: Downloaded video ({file_size:.1f} MB)")
        return True
    else:
        print(f"ERROR: Failed to download: {response.text}")
        return False

def check_ffmpeg():
    """Check if FFmpeg is available"""
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        print("SUCCESS: FFmpeg is available")
        return True
    except:
        print("ERROR: FFmpeg not found")
        return False

def generate_clip(source_video, clip_data, output_dir):
    """Generate clip with FFmpeg"""
    safe_title = "".join(c for c in clip_data["title"] if c.isalnum() or c in (' ', '-', '_')).rstrip()
    safe_title = safe_title.replace(' ', '_').lower()
    
    output_file = output_dir / f"{safe_title}_{clip_data['platform']}.mp4"
    
    cmd = [
        'ffmpeg',
        '-i', str(source_video),
        '-ss', str(clip_data["start_time"]),
        '-t', str(clip_data["duration"]),
        '-c:v', 'libx264',
        '-preset', 'fast',
        '-crf', '23',
        '-c:a', 'aac',
        '-b:a', '128k',
        '-y',
        str(output_file)
    ]
    
    print(f"Generating {clip_data['platform']} clip: {clip_data['title']}")
    print(f"  Duration: {clip_data['duration']:.1f}s | Viral Score: {clip_data['viral_score']*100:.1f}%")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0 and output_file.exists():
            file_size = output_file.stat().st_size / (1024 * 1024)
            print(f"  SUCCESS: Generated {output_file.name} ({file_size:.1f} MB)")
            return output_file
        else:
            print(f"  ERROR: FFmpeg failed")
            return None
            
    except Exception as e:
        print(f"  ERROR: {e}")
        return None

def upload_clip(token, file_path, clip_data):
    """Upload clip to Directus"""
    title = f"{clip_data['title']} ({clip_data['platform'].upper()})"
    print(f"Uploading: {title}")
    
    with open(file_path, 'rb') as f:
        files = {'file': (os.path.basename(file_path), f, 'video/mp4')}
        data = {
            'title': title,
            'description': f"AI-generated {clip_data['platform']} clip",
            'metadata': json.dumps({
                "platform": clip_data["platform"],
                "viral_score": clip_data["viral_score"],
                "duration": clip_data["duration"]
            })
        }
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.post(f"{DIRECTUS_URL}/files", headers=headers, files=files, data=data)
        
        if response.status_code == 200:
            file_data = response.json()["data"]
            print(f"  SUCCESS: Uploaded (ID: {file_data['id']})")
            return file_data
        else:
            print(f"  ERROR: Upload failed: {response.text}")
            return None

def main():
    print("Auriel AI - Clip Generator")
    print("=" * 40)
    
    # Check FFmpeg
    if not check_ffmpeg():
        return
    
    # Login
    token = login_directus()
    if not token:
        return
    
    # Setup directories
    project_dir = Path(__file__).parent
    temp_dir = project_dir / "temp_clips"
    temp_dir.mkdir(exist_ok=True)
    
    source_video_path = temp_dir / "source_video.mp4"
    
    # Download source video
    if not download_video(token, SOURCE_VIDEO_ID, source_video_path):
        return
    
    print("\nGenerating clips...")
    print("-" * 20)
    
    # Generate clips
    generated_clips = []
    
    for i, clip_data in enumerate(CLIPS, 1):
        print(f"\n[{i}/{len(CLIPS)}] Processing {clip_data['platform']} clip...")
        
        output_file = generate_clip(source_video_path, clip_data, temp_dir)
        if output_file:
            generated_clips.append((output_file, clip_data))
    
    if not generated_clips:
        print("\nERROR: No clips generated")
        return
    
    print(f"\nUploading to Directus...")
    print("-" * 20)
    
    # Upload clips
    uploaded_files = []
    
    for output_file, clip_data in generated_clips:
        uploaded_file = upload_clip(token, output_file, clip_data)
        if uploaded_file:
            uploaded_files.append((uploaded_file, clip_data))
    
    # Results
    print(f"\n" + "=" * 40)
    print("WORKFLOW COMPLETE!")
    
    if uploaded_files:
        print(f"SUCCESS: Generated {len(uploaded_files)} clips")
        print(f"View at: {DIRECTUS_URL}/admin/files")
        
        print(f"\nGenerated clips:")
        for uploaded_file, clip_data in uploaded_files:
            file_size = uploaded_file.get('filesize', 0) / (1024 * 1024)
            print(f"  - {clip_data['title']} ({clip_data['platform']})")
            print(f"    Viral Score: {clip_data['viral_score']*100:.1f}%")
            print(f"    Size: {file_size:.1f} MB")
            print(f"    Download: {DIRECTUS_URL}/assets/{uploaded_file['id']}")
            print()
        
        avg_score = sum(c['viral_score'] for _, c in uploaded_files) / len(uploaded_files)
        print(f"Average viral score: {avg_score*100:.1f}%")
    
    # Cleanup
    print("Cleaning up...")
    try:
        if source_video_path.exists():
            source_video_path.unlink()
        for output_file, _ in generated_clips:
            if output_file.exists():
                output_file.unlink()
        if temp_dir.exists() and not any(temp_dir.iterdir()):
            temp_dir.rmdir()
        print("Cleanup complete")
    except Exception as e:
        print(f"Cleanup warning: {e}")

if __name__ == "__main__":
    main()