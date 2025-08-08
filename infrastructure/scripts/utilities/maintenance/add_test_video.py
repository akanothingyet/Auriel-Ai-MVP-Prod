"""
Add test training video to the system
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

# Create a test training video
print("Adding test training video...")
try:
    # Prepare performance metrics
    performance_metrics = {
        'views': 100000,
        'likes': 15000,
        'shares': 2000,
        'engagement_rate': 15.5,
        'viral_score': 85.0
    }
    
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
        print(f"  - {video.get('title', 'Untitled')} (Viral Score: {video.get('viral_score', 0)})")
        
except Exception as e:
    print(f"❌ Failed to add training video: {str(e)}")
    import traceback
    traceback.print_exc()