#!/usr/bin/env python3
"""
Generate Actual Clip Files and Add to Directus File Library
This script demonstrates the complete workflow from video analysis to file export.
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

# Clip definitions from AI analysis
CLIPS = [
    {
        "title": "Best Golf Hole-in-One Attempt",
        "platform": "tiktok",
        "start_time": 15.5,
        "end_time": 75.8,
        "duration": 60.3,
        "viral_score": 0.87,
        "description": "Epic golf bar challenge - viral potential high",
        "hashtags": ["#golf", "#challenge", "#viral", "#epic"]
    },
    {
        "title": "Golf Bar Challenge Reaction",
        "platform": "youtube", 
        "start_time": 45.2,
        "end_time": 105.7,
        "duration": 60.5,
        "viral_score": 0.92,
        "description": "Perfect reaction moment for YouTube Shorts",
        "hashtags": ["#shorts", "#golf", "#reaction", "#funny"]
    },
    {
        "title": "Hole-in-One Setup",
        "platform": "instagram",
        "start_time": 78.3,
        "end_time": 108.9,
        "duration": 30.6,
        "viral_score": 0.81,
        "description": "The perfect setup shot for Instagram Reels", 
        "hashtags": ["#reels", "#golf", "#setup", "#satisfying"]
    }
]

class DirectusAPI:
    def __init__(self, base_url, email, password):
        self.base_url = base_url
        self.token = None
        self.login(email, password)
    
    def login(self, email, password):
        """Login to Directus and get access token"""
        response = requests.post(f"{self.base_url}/auth/login", json={
            "email": email,
            "password": password
        })
        
        if response.status_code == 200:
            data = response.json()
            self.token = data["data"]["access_token"]
            print(f"[OK] Logged into Directus successfully")
        else:
            raise Exception(f"Failed to login to Directus: {response.text}")
    
    def get_headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def get_file(self, file_id):
        """Get file information from Directus"""
        response = requests.get(f"{self.base_url}/files/{file_id}", headers=self.get_headers())
        if response.status_code == 200:
            return response.json()["data"]
        else:
            raise Exception(f"Failed to get file: {response.text}")
    
    def download_file(self, file_id, output_path):
        """Download file from Directus"""
        print(f"📥 Downloading source video...")
        
        response = requests.get(f"{self.base_url}/assets/{file_id}", headers=self.get_headers())
        if response.status_code == 200:
            with open(output_path, 'wb') as f:
                f.write(response.content)
            print(f"✅ Downloaded: {output_path}")
            return True
        else:
            print(f"❌ Failed to download file: {response.text}")
            return False
    
    def upload_file(self, file_path, title, description=None, metadata=None):
        """Upload file to Directus file library"""
        print(f"📤 Uploading {title} to Directus...")
        
        with open(file_path, 'rb') as f:
            files = {'file': (os.path.basename(file_path), f, 'video/mp4')}
            data = {
                'title': title,
                'description': description or '',
                'metadata': json.dumps(metadata) if metadata else '{}'
            }
            
            # Remove Authorization header for file upload
            headers = {"Authorization": f"Bearer {self.token}"}
            
            response = requests.post(f"{self.base_url}/files", headers=headers, files=files, data=data)
            
            if response.status_code == 200:
                file_data = response.json()["data"]
                print(f"✅ Uploaded: {title} (ID: {file_data['id']})")
                return file_data
            else:
                print(f"❌ Failed to upload {title}: {response.text}")
                return None

def check_ffmpeg():
    """Check if FFmpeg is available"""
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        print("✅ FFmpeg is available")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ FFmpeg not found. Please install FFmpeg first.")
        print("   Windows: Download from https://ffmpeg.org/")
        print("   Mac: brew install ffmpeg")
        print("   Linux: sudo apt install ffmpeg")
        return False

def generate_clip(source_video, clip_data, output_dir):
    """Generate a clip using FFmpeg"""
    safe_title = "".join(c for c in clip_data["title"] if c.isalnum() or c in (' ', '-', '_')).rstrip()
    safe_title = safe_title.replace(' ', '_').lower()
    
    output_file = output_dir / f"{safe_title}_{clip_data['platform']}.mp4"
    
    # Platform-specific encoding settings
    settings = {
        "tiktok": {
            "scale": "1080:1920", 
            "crf": "23",
            "preset": "fast"
        },
        "youtube": {
            "scale": "1920:1080",
            "crf": "21", 
            "preset": "medium"
        },
        "instagram": {
            "scale": "1080:1920",
            "crf": "23",
            "preset": "fast"
        }
    }
    
    setting = settings.get(clip_data["platform"], settings["youtube"])
    
    cmd = [
        'ffmpeg',
        '-i', str(source_video),
        '-ss', str(clip_data["start_time"]),
        '-t', str(clip_data["duration"]),
        '-vf', f'scale={setting["scale"]}:force_original_aspect_ratio=decrease,pad={setting["scale"]}:(ow-iw)/2:(oh-ih)/2:black',
        '-c:v', 'libx264',
        '-preset', setting["preset"],
        '-crf', setting["crf"],
        '-c:a', 'aac',
        '-b:a', '128k',
        '-movflags', '+faststart',
        '-y',  # Overwrite output file
        str(output_file)
    ]
    
    print(f"🎬 Generating {clip_data['platform'].upper()} clip: {clip_data['title']}")
    print(f"   📏 Duration: {clip_data['duration']:.1f}s | 🔥 Viral Score: {clip_data['viral_score']*100:.1f}%")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0 and output_file.exists():
            file_size = output_file.stat().st_size / (1024 * 1024)  # MB
            print(f"   ✅ Generated: {output_file.name} ({file_size:.1f} MB)")
            return output_file
        else:
            print(f"   ❌ FFmpeg failed: {result.stderr}")
            return None
            
    except subprocess.TimeoutExpired:
        print(f"   ❌ FFmpeg timeout for {clip_data['title']}")
        return None
    except Exception as e:
        print(f"   ❌ Error generating clip: {e}")
        return None

def main():
    print("Auriel AI - Complete Workflow Demo")
    print("=" * 50)
    
    # Check requirements
    if not check_ffmpeg():
        return
    
    # Initialize Directus API
    try:
        api = DirectusAPI(DIRECTUS_URL, DIRECTUS_EMAIL, DIRECTUS_PASSWORD)
    except Exception as e:
        print(f"❌ Failed to connect to Directus: {e}")
        return
    
    # Setup directories
    project_dir = Path(__file__).parent
    temp_dir = project_dir / "temp_clips"
    temp_dir.mkdir(exist_ok=True)
    
    source_video_path = temp_dir / "source_video.mp4"
    
    print(f"\n📥 Step 1: Downloading source video")
    print("-" * 30)
    
    # Download source video
    if not api.download_file(SOURCE_VIDEO_ID, source_video_path):
        print("❌ Failed to download source video")
        return
    
    # Verify source video
    if not source_video_path.exists():
        print("❌ Source video file not found")
        return
    
    file_size = source_video_path.stat().st_size / (1024 * 1024)
    print(f"✅ Source video ready: {file_size:.1f} MB")
    
    print(f"\n🎬 Step 2: Generating viral clips")
    print("-" * 30)
    
    # Generate clips
    generated_clips = []
    total_clips = len(CLIPS)
    
    for i, clip_data in enumerate(CLIPS, 1):
        print(f"\n[{i}/{total_clips}] Processing {clip_data['platform'].upper()} clip...")
        
        output_file = generate_clip(source_video_path, clip_data, temp_dir)
        if output_file:
            generated_clips.append((output_file, clip_data))
    
    if not generated_clips:
        print("❌ No clips were generated successfully")
        return
    
    print(f"\n📤 Step 3: Uploading to Directus file library")
    print("-" * 30)
    
    # Upload clips to Directus
    uploaded_files = []
    
    for output_file, clip_data in generated_clips:
        title = f"{clip_data['title']} ({clip_data['platform'].upper()})"
        description = f"AI-generated clip: {clip_data['description']}"
        
        metadata = {
            "platform": clip_data["platform"],
            "start_time": clip_data["start_time"],
            "end_time": clip_data["end_time"],
            "duration": clip_data["duration"],
            "viral_score": clip_data["viral_score"],
            "hashtags": clip_data["hashtags"],
            "generated_by": "auriel_ai",
            "source_video_id": SOURCE_VIDEO_ID,
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        uploaded_file = api.upload_file(output_file, title, description, metadata)
        if uploaded_file:
            uploaded_files.append((uploaded_file, clip_data))
    
    print(f"\n🎉 Step 4: Complete workflow summary")
    print("=" * 50)
    
    if uploaded_files:
        print(f"✅ Successfully processed {len(uploaded_files)} viral clips!")
        print(f"📁 All clips are now available in your Directus file library")
        print(f"🌐 Access at: {DIRECTUS_URL}/admin/files")
        
        print(f"\n📊 Generated Clips:")
        total_size = 0
        total_viral_score = 0
        
        for uploaded_file, clip_data in uploaded_files:
            file_size = uploaded_file.get('filesize', 0) / (1024 * 1024)
            total_size += file_size
            total_viral_score += clip_data['viral_score']
            
            print(f"   🎬 {clip_data['title']}")
            print(f"      Platform: {clip_data['platform'].upper()}")
            print(f"      Duration: {clip_data['duration']:.1f}s")
            print(f"      Viral Score: {clip_data['viral_score']*100:.1f}%")
            print(f"      File Size: {file_size:.1f} MB")
            print(f"      Download: {DIRECTUS_URL}/assets/{uploaded_file['id']}")
            print()
        
        avg_viral_score = total_viral_score / len(uploaded_files)
        print(f"📈 Statistics:")
        print(f"   Total clips: {len(uploaded_files)}")
        print(f"   Total size: {total_size:.1f} MB")
        print(f"   Average viral score: {avg_viral_score*100:.1f}%")
        print(f"   Best performer: {max(CLIPS, key=lambda x: x['viral_score'])['title']} ({max(CLIPS, key=lambda x: x['viral_score'])['viral_score']*100:.1f}%)")
        
        print(f"\n🎯 Next Steps:")
        print(f"   1. View clips in Directus: {DIRECTUS_URL}/admin/files")
        print(f"   2. Download clips for social media upload")
        print(f"   3. Open clip-preview.html for video playback")
        print(f"   4. Use hashtags provided for optimal reach")
        
    else:
        print("❌ No clips were uploaded successfully")
    
    # Cleanup
    print(f"\n🧹 Cleaning up temporary files...")
    try:
        source_video_path.unlink()
        for output_file, _ in generated_clips:
            if output_file.exists():
                output_file.unlink()
        if temp_dir.exists() and not any(temp_dir.iterdir()):
            temp_dir.rmdir()
        print("✅ Cleanup complete")
    except Exception as e:
        print(f"⚠️ Cleanup warning: {e}")

if __name__ == "__main__":
    main()