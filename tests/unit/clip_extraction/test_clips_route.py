#!/usr/bin/env python3
"""
Test script to verify the /clips route is working and debug fallback clips issue
"""

import requests
import sys
import asyncio
import os

def test_clips_route():
    """Test if the /clips route is accessible"""
    try:
        # Test the clips route
        print("Testing /clips route...")
        response = requests.get("http://localhost:8000/clips")
        
        if response.status_code == 200:
            print("✅ /clips route is working!")
            print(f"Response length: {len(response.text)} characters")
            return True
        else:
            print(f"❌ /clips route failed with status: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Server is not running on localhost:8000")
        return False
    except Exception as e:
        print(f"❌ Error testing clips route: {e}")
        return False

def test_clips_api():
    """Test the clips API endpoint"""
    try:
        # Test the API endpoint
        print("\nTesting /api/v1/clips API...")
        response = requests.get("http://localhost:8000/api/v1/clips")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Clips API is working!")
            print(f"Total clips: {data.get('total', 0)}")
            print(f"Source videos: {data.get('videos', 0)}")
            return True
        else:
            print(f"❌ Clips API failed with status: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing clips API: {e}")
        return False

def test_upload_page():
    """Test if upload page exists"""
    try:
        print("\nTesting /upload page...")
        response = requests.get("http://localhost:8000/upload")
        
        if response.status_code == 200:
            print("✅ Upload page is working!")
            # Check if clips button exists in upload page
            if 'View Clips Gallery' in response.text:
                print("✅ Upload page has clips gallery button!")
            else:
                print("⚠️  Upload page missing clips gallery button")
            return True
        else:
            print(f"❌ Upload page failed with status: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing upload page: {e}")
        return False

async def test_clip_generation_with_transcription():
    """Test specifically for the fallback clips issue"""
    print("\n" + "="*80)
    print("🔧 TESTING CLIP GENERATION WITH TRANSCRIPTION DEBUG")
    print("="*80)
    
    try:
        # Test with a small video file
        test_video = "test_file.txt"  # This would be replaced with actual video path
        if not os.path.exists(test_video):
            print("❌ Test video not found - create a small test video first")
            return
        
        from enhanced_ai_orchestrator import EnhancedAIOrchestrator
        
        # Initialize orchestrator
        orchestrator = EnhancedAIOrchestrator()
        
        print(f"📹 Testing clip generation with: {test_video}")
        
        # Process video and monitor for clip types
        result = await orchestrator.process_video(test_video)
        
        print(f"\n📊 Processing Results:")
        print(f"✅ Success: {result.get('success', False)}")
        print(f"📽️ Total clips: {len(result.get('all_clips', []))}")
        
        # Analyze clip types
        clips = result.get('all_clips', [])
        ai_clips = [c for c in clips if 'ai_clip' in c.get('clip_id', '')]
        smart_clips = [c for c in clips if 'smart' in c.get('clip_id', '')]
        fallback_clips = [c for c in clips if 'fallback' in c.get('clip_id', '')]
        
        print(f"🤖 AI-generated clips: {len(ai_clips)}")
        print(f"🧠 Smart algorithmic clips: {len(smart_clips)}")
        print(f"⚠️ Fallback clips: {len(fallback_clips)}")
        
        # Check transcription status
        clips_with_transcription = [c for c in clips if c.get('has_burned_subtitles', False)]
        print(f"📝 Clips with transcription: {len(clips_with_transcription)}")
        
        if fallback_clips:
            print("\n⚠️ WARNING: Still generating fallback clips!")
            for clip in fallback_clips:
                print(f"   - {clip.get('clip_id')}: {clip.get('start_time')}s-{clip.get('end_time')}s")
        else:
            print("\n✅ SUCCESS: No fallback clips generated!")
            
        return result
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    print("=" * 50)
    print("Auriel AI Clips Route Test")
    print("=" * 50)
    
    # Test all endpoints
    clips_ok = test_clips_route()
    api_ok = test_clips_api()
    upload_ok = test_upload_page()
    
    print("\n" + "=" * 50)
    print("Test Summary:")
    print(f"  Clips page: {'✅ Working' if clips_ok else '❌ Failed'}")
    print(f"  Clips API: {'✅ Working' if api_ok else '❌ Failed'}")
    print(f"  Upload page: {'✅ Working' if upload_ok else '❌ Failed'}")
    
    if all([clips_ok, api_ok, upload_ok]):
        print("\n🎉 All tests passed! Clips functionality is working.")
    else:
        print("\n⚠️  Some tests failed. Check the output above.")
        
    print("=" * 50)

if __name__ == "__main__":
    # Run both tests
    main()
    print("\n" + "-"*80)
    asyncio.run(test_clip_generation_with_transcription())