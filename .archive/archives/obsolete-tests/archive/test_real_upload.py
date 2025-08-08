#!/usr/bin/env python3
"""Test upload with the actual video file"""
import requests
import os

def test_real_upload():
    """Test upload with the Jeff Bezos video"""
    video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
    
    # Check if file exists
    if not os.path.exists(video_path):
        print(f"Video file not found at: {video_path}")
        return
    
    print(f"Found video file: {os.path.basename(video_path)}")
    print(f"File size: {os.path.getsize(video_path) / (1024*1024):.2f} MB")
    
    # Test upload
    try:
        with open(video_path, "rb") as f:
            files = {"file": (os.path.basename(video_path), f, "video/mp4")}
            response = requests.post("http://localhost:8000/api/v1/storage/upload/direct", files=files)
        
        print(f"\nUpload status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Success: {data.get('success', False)}")
            print(f"Upload ID: {data.get('upload_id', 'N/A')}")
            print(f"Message: {data.get('message', 'N/A')}")
            print(f"AI Processing: {data.get('ai_processing', False)}")
        else:
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"Upload failed: {e}")

if __name__ == "__main__":
    test_real_upload()