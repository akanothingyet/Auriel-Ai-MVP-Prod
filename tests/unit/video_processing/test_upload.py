#!/usr/bin/env python3
"""Test upload endpoint to diagnose issues"""
import requests
import os

def test_upload():
    """Test the upload endpoint"""
    # First check if server is running
    try:
        health = requests.get("http://localhost:8000/health")
        print(f"Health check status: {health.status_code}")
        print(f"Health response: {health.json()}")
    except Exception as e:
        print(f"Server not running: {e}")
        return
    
    # Test upload endpoint exists
    try:
        # Create a small test file
        test_file_path = "test_video.mp4"
        with open(test_file_path, "wb") as f:
            f.write(b"Test video content")
        
        # Try upload
        with open(test_file_path, "rb") as f:
            files = {"file": ("test_video.mp4", f, "video/mp4")}
            response = requests.post("http://localhost:8000/api/v1/storage/upload/direct", files=files)
        
        print(f"Upload status: {response.status_code}")
        print(f"Upload response: {response.text}")
        
        # Cleanup
        os.remove(test_file_path)
        
    except Exception as e:
        print(f"Upload test failed: {e}")

if __name__ == "__main__":
    test_upload()