#!/usr/bin/env python3
"""
Iowa Bar Video Upload and Processing Script
Orchestrated by workflow-orchestrator for test-qa-specialist
"""

import requests
import time
import json
import os
from pathlib import Path

class IowaBarVideoProcessor:
    def __init__(self):
        self.base_url = "http://localhost:7777"
        self.video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
        self.target_dir = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with"
        self.upload_id = None
        
    def check_server_health(self):
        """Verify server is running"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                print("✅ Server is healthy and responding")
                return True
            else:
                print(f"❌ Server health check failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Server connection failed: {e}")
            return False
    
    def upload_video(self):
        """Upload the Iowa Bar video to the server"""
        print("=" * 60)
        print("UPLOADING IOWA BAR VIDEO")
        print("=" * 60)
        
        if not os.path.exists(self.video_path):
            print(f"❌ Video file not found: {self.video_path}")
            return False
            
        file_size = os.path.getsize(self.video_path)
        print(f"Video file: {self.video_path}")
        print(f"File size: {file_size:,} bytes ({file_size / 1024 / 1024:.1f} MB)")
        
        try:
            with open(self.video_path, 'rb') as video_file:
                files = {'video': ('iowa_bar_video.mp4', video_file, 'video/mp4')}
                
                print("Uploading video to server...")
                response = requests.post(
                    f"{self.base_url}/upload",
                    files=files,
                    timeout=300  # 5 minute timeout for upload
                )
                
                if response.status_code == 200:
                    result = response.json()
                    self.upload_id = result.get('upload_id')
                    print(f"✅ Upload successful!")
                    print(f"Upload ID: {self.upload_id}")
                    print(f"Response: {json.dumps(result, indent=2)}")
                    return True
                else:
                    print(f"❌ Upload failed: {response.status_code}")
                    print(f"Response: {response.text}")
                    return False
                    
        except Exception as e:
            print(f"❌ Upload error: {e}")
            return False
    
    def monitor_processing(self):
        """Monitor the video processing progress"""
        print("\n" + "=" * 60)
        print("MONITORING VIDEO PROCESSING")
        print("=" * 60)
        
        if not self.upload_id:
            print("❌ No upload ID available")
            return False
        
        start_time = time.time()
        max_wait = 600  # 10 minutes max wait
        
        while time.time() - start_time < max_wait:
            try:
                # Check processing status
                response = requests.get(f"{self.base_url}/api/v1/videos/{self.upload_id}/status")
                
                if response.status_code == 200:
                    status = response.json()
                    print(f"Processing status: {json.dumps(status, indent=2)}")
                    
                    if status.get('status') == 'completed':
                        print("✅ Video processing completed!")
                        return True
                    elif status.get('status') == 'failed':
                        print("❌ Video processing failed!")
                        return False
                else:
                    print(f"Status check failed: {response.status_code}")
                
                # Check AI systems status
                ai_response = requests.get(f"{self.base_url}/api/v1/ai-systems/status")
                if ai_response.status_code == 200:
                    ai_status = ai_response.json()
                    active_systems = ai_status.get('active_systems', 0)
                    print(f"Active AI systems: {active_systems}")
                
                print(f"Elapsed time: {time.time() - start_time:.1f}s")
                print("-" * 40)
                time.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                print(f"Error monitoring: {e}")
                time.sleep(5)
        
        print("❌ Processing timeout reached")
        return False
    
    def check_clips(self):
        """Check for generated clips"""
        print("\n" + "=" * 60)
        print("CHECKING FOR GENERATED CLIPS")
        print("=" * 60)
        
        try:
            response = requests.get(f"{self.base_url}/clips")
            
            if response.status_code == 200:
                clips = response.json()
                print(f"Found {len(clips)} clips:")
                
                for i, clip in enumerate(clips):
                    print(f"  Clip {i+1}: {clip}")
                    
                return clips
            else:
                print(f"Failed to get clips: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"Error checking clips: {e}")
            return []
    
    def download_clips(self, clips):
        """Download clips to target directory"""
        print("\n" + "=" * 60)
        print("DOWNLOADING CLIPS TO TARGET DIRECTORY")
        print("=" * 60)
        
        target_path = Path(self.target_dir)
        target_path.mkdir(exist_ok=True)
        
        downloaded_clips = []
        
        for i, clip in enumerate(clips):
            try:
                clip_name = f"iowa_bar_clip_{i+1}.mp4"
                clip_path = target_path / clip_name
                
                # Try to download the clip
                if isinstance(clip, dict) and 'url' in clip:
                    clip_url = clip['url']
                else:
                    clip_url = f"{self.base_url}/clips/{clip}"
                
                print(f"Downloading: {clip_url}")
                response = requests.get(clip_url, stream=True)
                
                if response.status_code == 200:
                    with open(clip_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                    
                    file_size = os.path.getsize(clip_path)
                    print(f"✅ Downloaded: {clip_path} ({file_size:,} bytes)")
                    downloaded_clips.append(str(clip_path))
                else:
                    print(f"❌ Failed to download clip: {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Error downloading clip {i+1}: {e}")
        
        return downloaded_clips
    
    def process_video(self):
        """Complete video processing workflow"""
        print("=" * 60)
        print("IOWA BAR VIDEO PROCESSING WORKFLOW")
        print("=" * 60)
        
        # Step 1: Check server health
        if not self.check_server_health():
            return False
        
        # Step 2: Upload video
        if not self.upload_video():
            return False
        
        # Step 3: Monitor processing
        if not self.monitor_processing():
            return False
        
        # Step 4: Check for clips
        clips = self.check_clips()
        if not clips:
            print("❌ No clips generated")
            return False
        
        # Step 5: Download clips
        downloaded_clips = self.download_clips(clips)
        
        print("\n" + "=" * 60)
        print("PROCESSING COMPLETE")
        print("=" * 60)
        print(f"✅ Downloaded {len(downloaded_clips)} clips to:")
        for clip in downloaded_clips:
            print(f"  • {clip}")
        print("=" * 60)
        
        return True

if __name__ == "__main__":
    processor = IowaBarVideoProcessor()
    success = processor.process_video()
    
    if success:
        print("🎉 Iowa Bar video processing completed successfully!")
    else:
        print("❌ Iowa Bar video processing failed")