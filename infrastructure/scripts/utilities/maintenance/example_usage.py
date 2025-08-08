"""
Simple Example: How to Use Auriel AI Learning System
===================================================

This example shows how to:
1. Upload your successful videos as training data
2. Process new videos using what the AI learned
"""

import asyncio
from backend.video_processing.ai_learning_integration import AILearningIntegration


async def main():
    # Initialize the AI learning system
    ai_system = AILearningIntegration()
    
    # Your user ID (replace with your actual user ID from Supabase)
    MY_USER_ID = "your-user-id-here"  # <-- CHANGE THIS!
    
    print("Step 1: Initialize the AI system for your user...")
    result = await ai_system.initialize(MY_USER_ID)
    print(f"Initialization: {result['message']}")
    
    # Step 2: Add your successful videos for the AI to learn from
    print("\nStep 2: Adding successful videos to learn from...")
    
    # Example: Add a viral TikTok video
    successful_video = {
        'storage_path': 'path/to/your/viral-tiktok.mp4',  # <-- CHANGE THIS!
        'filename': 'viral-tiktok.mp4',
        'platform': 'tiktok',
        'views': 2000000,      # 2 million views
        'likes': 400000,       # 400k likes
        'shares': 80000,       # 80k shares
        'engagement_rate': 0.24,  # 24% engagement rate
        'viral_score': 0.9     # Very viral!
    }
    
    add_result = await ai_system.add_successful_video(MY_USER_ID, successful_video)
    print(f"Added video: {add_result}")
    
    # You can add more successful videos here...
    
    # Step 3: Process a new video using what the AI learned
    print("\nStep 3: Processing a new video with AI learning...")
    
    NEW_VIDEO_PATH = "path/to/your/new-video.mp4"  # <-- CHANGE THIS!
    TARGET_PLATFORM = "tiktok"  # Can be: tiktok, instagram, youtube, twitter
    
    process_result = await ai_system.process_video_with_learning(
        user_id=MY_USER_ID,
        video_path=NEW_VIDEO_PATH,
        platform=TARGET_PLATFORM,
        options={
            'max_clips': 5,  # Generate up to 5 clips
            'optimization_level': 'high'
        }
    )
    
    # Show the results
    if process_result['status'] == 'success':
        print(f"\nSuccess! Generated {len(process_result['result']['clips'])} optimized clips:")
        
        for i, clip in enumerate(process_result['result']['clips'], 1):
            print(f"\nClip {i}:")
            print(f"  Duration: {clip['duration']} seconds")
            print(f"  Score: {clip.get('final_score', 0):.0%}")
            print(f"  Type: {clip.get('optimization_type')}")
            print(f"  Start: {clip['start_time']}s, End: {clip['end_time']}s")
    
    # Step 4: Check learning statistics
    print("\nStep 4: Checking what the AI has learned...")
    stats = ai_system.get_learning_stats(MY_USER_ID)
    print(f"Total patterns learned: {stats['total_patterns']}")
    print(f"Pattern types: {stats['pattern_breakdown']}")
    print(f"Best platforms: {[p['platform'] for p in stats['top_performing_platforms']]}")


# Run the example
if __name__ == "__main__":
    print("="*60)
    print("AURIEL AI - SIMPLE EXAMPLE")
    print("="*60)
    print("\nBefore running this example:")
    print("1. Update MY_USER_ID with your actual user ID")
    print("2. Update video paths with your actual video files")
    print("3. Make sure your MCP server is running")
    print("\nPress Ctrl+C to cancel, or wait 5 seconds to continue...")
    
    import time
    time.sleep(5)
    
    asyncio.run(main())