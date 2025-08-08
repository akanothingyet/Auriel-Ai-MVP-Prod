"""
Batch upload videos from a folder
"""
import sys
sys.path.append('.')

from backend.core.mcp_client import AurielMCPClient
import os
from pathlib import Path
import uuid

# Initialize client
client = AurielMCPClient()

# Supported video formats
VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.webm', '.m4v', '.mpg', '.mpeg', '.wmv'}

def upload_videos_from_folder(folder_path, user_id, platforms=['tiktok', 'instagram', 'youtube']):
    """Upload all videos from a folder"""
    
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        print(f"❌ Error: Folder not found: {folder_path}")
        return
    
    # Find all video files
    video_files = []
    for file in folder.rglob('*'):
        if file.is_file() and file.suffix.lower() in VIDEO_EXTENSIONS:
            video_files.append(file)
    
    if not video_files:
        print(f"❌ No video files found in {folder_path}")
        return
    
    print(f"📁 Found {len(video_files)} video files")
    print(f"🎯 Target platforms: {', '.join(platforms)}\n")
    
    uploaded = 0
    failed = 0
    
    for i, video_path in enumerate(video_files, 1):
        print(f"\n[{i}/{len(video_files)}] Processing: {video_path.name}")
        
        try:
            # Get file info
            file_size_mb = video_path.stat().st_size / (1024 * 1024)
            storage_path = f"videos/{user_id}/{uuid.uuid4().hex}_{video_path.name}"
            
            # Upload video record
            result = client.upload_video_record(
                user_id=user_id,
                original_filename=video_path.name,
                storage_path=storage_path,
                file_size_mb=file_size_mb,
                duration_seconds=0,  # Would be extracted from video
                platforms=platforms
            )
            
            print(f"   ✅ Uploaded - ID: {result['id']}")
            uploaded += 1
            
        except Exception as e:
            print(f"   ❌ Failed: {str(e)}")
            failed += 1
    
    print(f"\n📊 Upload Summary:")
    print(f"   ✅ Successful: {uploaded}")
    print(f"   ❌ Failed: {failed}")
    print(f"   📁 Total: {len(video_files)}")

def main():
    print("=== Auriel AI Batch Video Upload ===")
    print("Upload all videos from a folder\n")
    
    # Use the test user ID (replace with your actual user ID)
    user_id = "123e4567-e89b-12d3-a456-426614174000"
    
    # Get folder path
    folder_path = input("Enter folder path containing videos: ").strip()
    folder_path = folder_path.strip('"\'')
    
    if not folder_path:
        print("❌ No folder path provided")
        return
    
    # Get platforms
    print("\nSelect target platforms (comma separated):")
    print("Options: tiktok, instagram, youtube, twitter, linkedin")
    platforms_input = input("Platforms (default: tiktok,instagram,youtube): ").strip()
    
    if platforms_input:
        platforms = [p.strip() for p in platforms_input.split(',')]
    else:
        platforms = ['tiktok', 'instagram', 'youtube']
    
    # Confirm before uploading
    folder = Path(folder_path)
    if folder.exists():
        video_count = len([f for f in folder.rglob('*') 
                          if f.is_file() and f.suffix.lower() in VIDEO_EXTENSIONS])
        
        print(f"\n📋 Ready to upload {video_count} videos")
        confirm = input("Continue? (y/n): ").strip().lower()
        
        if confirm == 'y':
            upload_videos_from_folder(folder_path, user_id, platforms)
        else:
            print("❌ Upload cancelled")
    else:
        print(f"❌ Folder not found: {folder_path}")

if __name__ == "__main__":
    main()