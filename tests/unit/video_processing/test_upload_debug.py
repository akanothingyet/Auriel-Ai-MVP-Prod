#!/usr/bin/env python3
"""Debug upload issue by testing file write directly"""
import os
import uuid
from datetime import datetime

def test_file_write():
    """Test if we can write files to the uploads directory"""
    # Create uploads directory
    uploads_dir = os.path.join(os.getcwd(), "uploads")
    print(f"Uploads directory: {uploads_dir}")
    
    try:
        os.makedirs(uploads_dir, exist_ok=True)
        print("[OK] Created uploads directory")
    except Exception as e:
        print(f"[FAIL] Failed to create uploads directory: {e}")
        return
    
    # Test write permission
    test_file = os.path.join(uploads_dir, "test_write.txt")
    try:
        with open(test_file, 'w') as f:
            f.write("Test write successful")
        print("[OK] Can write to uploads directory")
        os.remove(test_file)
    except Exception as e:
        print(f"[FAIL] Cannot write to uploads directory: {e}")
        return
    
    # Test the exact upload logic
    upload_id = f"upload_{uuid.uuid4().hex[:12]}"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = "test_video.mp4"
    safe_filename = "".join(c for c in filename if c.isalnum() or c in "._-")
    storage_filename = f"{timestamp}_{upload_id}_{safe_filename}"
    
    file_path = os.path.join(uploads_dir, storage_filename)
    print(f"\nTest file path: {file_path}")
    
    try:
        with open(file_path, 'wb') as f:
            f.write(b"Test video content")
        print("[OK] Successfully wrote test file")
        
        # Check if file exists
        if os.path.exists(file_path):
            print(f"[OK] File exists with size: {os.path.getsize(file_path)} bytes")
            os.remove(file_path)
        else:
            print("[FAIL] File does not exist after write")
            
    except Exception as e:
        print(f"[FAIL] Failed to write test file: {e}")

if __name__ == "__main__":
    test_file_write()