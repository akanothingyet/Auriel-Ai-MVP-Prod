#!/usr/bin/env python3
"""Test the upload logic directly to find the actual error"""
import sys
import os
from pathlib import Path
import asyncio
from datetime import datetime
import uuid

# Add project root to Python path
project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

async def test_direct_upload_logic():
    """Test the upload logic directly"""
    video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
    
    if not os.path.exists(video_path):
        print(f"Video file not found at: {video_path}")
        return
    
    print(f"Testing with video: {os.path.basename(video_path)}")
    
    # Read file
    with open(video_path, 'rb') as f:
        content = f.read()
    
    file_size = len(content)
    print(f"File size: {file_size / (1024*1024):.2f} MB")
    
    # Test the upload logic
    try:
        # Generate storage info
        upload_id = f"upload_{uuid.uuid4().hex[:12]}"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = "".join(c for c in os.path.basename(video_path) if c.isalnum() or c in "._-")
        storage_filename = f"{timestamp}_{upload_id}_{safe_filename}"
        
        # Create uploads directory
        uploads_dir = os.path.join(os.getcwd(), "uploads")
        os.makedirs(uploads_dir, exist_ok=True)
        
        file_path = os.path.join(uploads_dir, storage_filename)
        
        print(f"\nWriting to: {file_path}")
        
        # Write file
        with open(file_path, 'wb') as f:
            f.write(content)
        
        print(f"[OK] File written successfully")
        print(f"[OK] File exists: {os.path.exists(file_path)}")
        print(f"[OK] File size on disk: {os.path.getsize(file_path) / (1024*1024):.2f} MB")
        
        # Test AI processing trigger
        print("\nTesting AI processing trigger...")
        try:
            from backend.api.endpoints.supabase_upload import trigger_ai_processing
            
            # Run the async function
            result = await trigger_ai_processing(
                upload_id=upload_id,
                video_path=file_path,
                user_id="test_user",
                target_platform=None,
                target_duration=None
            )
            
            print(f"AI processing result: {result}")
            
        except Exception as e:
            print(f"AI processing error: {e}")
            import traceback
            traceback.print_exc()
        
    except Exception as e:
        print(f"Error during test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_direct_upload_logic())