"""
Create test user and add training video
"""
import sys
sys.path.append('.')

from backend.core.mcp_client import AurielMCPClient
import uuid
from datetime import datetime

# Initialize client
client = AurielMCPClient()

# Use a consistent test user ID
test_user_id = "123e4567-e89b-12d3-a456-426614174000"

# First, create a test user
print("Creating test user...")
try:
    # Insert user directly using SQL (simpler for testing)
    from backend.core.mcp_client import get_mcp_client
    import subprocess
    import json
    
    # Create user through direct Supabase call
    user_result = client.call_tool('upload_video_record', {
        'user_id': test_user_id,
        'original_filename': 'dummy.mp4',
        'storage_path': 'dummy/path',
        'file_size_mb': 0.1,
        'duration_seconds': 1,
        'platforms': []
    })
    print("User might have been created through video upload")
except:
    print("User creation through video failed, trying direct approach...")

# Create a test training video
print("\nAdding test training video...")
try:
    # Add video_url to the parameters
    result = client.call_tool('upload_training_video', {
        'user_id': test_user_id,
        'video_url': 'https://example.com/videos/test_viral.mp4',  # Required field
        'storage_path': 'test/videos/test_viral.mp4',
        'original_filename': 'test_viral.mp4',
        'platform': 'youtube',
        'views': 100000,
        'likes': 15000,
        'shares': 2000,
        'engagement_rate': 15.5,
        'viral_score': 85.0
    })
    print(f"✓ Training video added successfully: {result}")
    
    # Now retrieve it
    print("\nRetrieving training videos...")
    videos = client.get_training_videos(user_id=test_user_id)
    print(f"Found {len(videos)} training videos:")
    for video in videos:
        print(f"  - {video.get('video_url', 'No URL')} (Viral Score: {video.get('viral_score', 0)})")
        
except Exception as e:
    print(f"❌ Failed to add training video: {str(e)}")
    print("\nTip: You may need to create a user first in Supabase:")
    print(f"INSERT INTO users (id, email) VALUES ('{test_user_id}', 'test@example.com');")