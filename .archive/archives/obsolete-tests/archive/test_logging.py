#\!/usr/bin/env python3
"""
Test script to verify upload and analyze logging is working
"""
import requests
import time
import json
from pathlib import Path

SERVER_URL = "http://localhost:8000"

def test_upload_and_analyze():
    """Test the upload and analyze endpoints"""
    print("🧪 Testing Upload and Analyze Logging...")
    
    # Create a small test video file if it doesn't exist
    test_video_path = Path("test_video.mp4")
    if not test_video_path.exists():
        print("📁 Creating test video file...")
        with open(test_video_path, "wb") as f:
            # Create a very small dummy MP4 file (this won't be a real video but will test the upload)
            f.write(b'\x00\x00\x00\x20ftypmp41\x00\x00\x00\x00mp41isom\x00\x00\x00\x08free')
    
    try:
        # Test upload
        print("📤 Testing upload endpoint...")
        with open(test_video_path, 'rb') as f:
            files = {'file': ('test_video.mp4', f, 'video/mp4')}
            response = requests.post(f"{SERVER_URL}/api/v1/storage/upload/direct", files=files)
        
        if response.status_code == 200:
            upload_data = response.json()
            upload_id = upload_data['upload_id']
            print(f"✅ Upload successful\! Upload ID: {upload_id}")
            
            # Test analyze
            print("🤖 Testing analyze endpoint...")
            analyze_response = requests.post(f"{SERVER_URL}/api/v1/ai/analyze/{upload_id}")
            
            if analyze_response.status_code == 200:
                analyze_data = analyze_response.json()
                job_id = analyze_data['job_id']
                print(f"✅ Analyze started\! Job ID: {job_id}")
                
                # Monitor progress for a few seconds
                print("📊 Monitoring progress...")
                for i in range(10):
                    time.sleep(2)
                    status_response = requests.get(f"{SERVER_URL}/api/v1/ai/job/{job_id}")
                    if status_response.status_code == 200:
                        status_data = status_response.json()
                        print(f"🔄 Progress: {status_data['progress']:.1f}% | System: {status_data.get('current_system', 'N/A')}")
                        
                        if status_data['status'] in ['completed', 'failed']:
                            print(f"🏁 Processing {status_data['status']}\!")
                            break
                    else:
                        print(f"❌ Failed to get job status: {status_response.status_code}")
                        break
                        
            else:
                print(f"❌ Analyze failed: {analyze_response.status_code} - {analyze_response.text}")
                
        else:
            print(f"❌ Upload failed: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
    
    finally:
        # Clean up test file
        if test_video_path.exists():
            test_video_path.unlink()
            print("🧹 Cleaned up test file")

if __name__ == "__main__":
    test_upload_and_analyze()
EOF < /dev/null
