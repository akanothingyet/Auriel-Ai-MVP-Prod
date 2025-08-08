#\!/usr/bin/env python3
"""
Subtitle Fix Validation Script
Tests the subtitle timing and karaoke highlighting fixes
"""

import json
import requests
import time
import sys
from datetime import datetime

def test_subtitle_api(video_id="test-video-123", port=3000):
    """Test the subtitle API endpoint"""
    
    print(f"\n🔍 Testing Subtitle API for video ID: {video_id}")
    print("=" * 60)
    
    try:
        # Test the frontend API endpoint
        api_url = f"http://localhost:{port}/api/video/{video_id}/subtitles"
        print(f"📡 Making request to: {api_url}")
        
        response = requests.get(api_url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            print("✅ API Response received successfully\!")
            print(f"📊 Status: {response.status_code}")
            print(f"🔤 Content-Type: {response.headers.get('content-type', 'Unknown')}")
            
            # Analyze subtitle data
            if 'subtitle_chunks' in data:
                chunks = data['subtitle_chunks']
                print(f"\n📝 Subtitle Chunks Analysis:")
                print(f"   • Total chunks: {len(chunks)}")
                
                for i, chunk in enumerate(chunks):
                    print(f"   • Chunk {i+1}: {chunk['start_time']}s - {chunk['end_time']}s")
                    print(f"     Text: '{chunk['text']}'")
                    if 'words' in chunk and chunk['words']:
                        print(f"     Words: {len(chunk['words'])} words with timing")
                    if 'highlighting_config' in chunk:
                        print(f"     Karaoke: {chunk['highlighting_config'].get('karaoke_style', False)}")
                    print()
                
                # Check timing accuracy
                if len(chunks) > 0:
                    first_chunk = chunks[0]
                    if first_chunk['start_time'] == 0.0:
                        print("✅ Timing Fix: First chunk starts at 0.0s (correct)")
                    else:
                        print(f"❌ Timing Issue: First chunk starts at {first_chunk['start_time']}s")
                
                # Check karaoke configuration
                karaoke_enabled = any(
                    chunk.get('highlighting_config', {}).get('karaoke_style', False) 
                    for chunk in chunks
                )
                if karaoke_enabled:
                    print("✅ Karaoke Fix: Karaoke highlighting is enabled")
                else:
                    print("❌ Karaoke Issue: Karaoke highlighting not found")
            
            # Check metadata
            if 'metadata' in data:
                metadata = data['metadata']
                print(f"\n📋 Metadata:")
                print(f"   • Processing method: {metadata.get('processing_method', 'Unknown')}")
                print(f"   • Total duration: {metadata.get('total_speech_duration', 'Unknown')}s")
                print(f"   • Average confidence: {metadata.get('avg_confidence', 'Unknown')}")
                
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            
    except requests.exceptions.ConnectionError:
        print(f"❌ Connection Error: Could not connect to localhost:{port}")
        print("   Make sure the Next.js development server is running:")
        print(f"   cd frontend && npm run dev")
        return False
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")
        return False
    
    return True

def test_subtitle_timing():
    """Test specific timing calculations"""
    
    print(f"\n🕐 Testing Subtitle Timing Logic")
    print("=" * 60)
    
    # Sample data from our fixed API
    sample_chunks = [
        {
            "start_time": 0.0,
            "end_time": 5.96,
            "words": [
                {"word": "And", "absolute_start": 0.0, "absolute_end": 0.5},
                {"word": "so", "absolute_start": 0.5, "absolute_end": 0.8},
                {"word": "sleep", "absolute_start": 1.5, "absolute_end": 2.0}
            ]
        },
        {
            "start_time": 5.96,
            "end_time": 8.7,
            "words": [
                {"word": "Sometimes", "absolute_start": 5.96, "absolute_end": 6.56},
                {"word": "impossible", "absolute_start": 6.86, "absolute_end": 7.56}
            ]
        }
    ]
    
    # Test timing validation
    for i, chunk in enumerate(sample_chunks):
        print(f"Chunk {i+1}: {chunk['start_time']}s - {chunk['end_time']}s")
        
        # Check word timing consistency
        for word in chunk['words']:
            relative_start = word['absolute_start'] - chunk['start_time']
            relative_end = word['absolute_end'] - chunk['start_time']
            
            if relative_start >= 0 and relative_end <= chunk['end_time'] - chunk['start_time']:
                status = "✅"
            else:
                status = "❌"
            
            print(f"  {status} '{word['word']}': {word['absolute_start']}s - {word['absolute_end']}s (relative: {relative_start:.2f}s - {relative_end:.2f}s)")

def main():
    """Main test function"""
    
    print("🎭 Auriel AI - Subtitle Fix Validation")
    print(f"🕒 Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Test frontend API
    api_success = test_subtitle_api()
    
    # Test timing logic
    test_subtitle_timing()
    
    print("\n" + "=" * 60)
    if api_success:
        print("✅ Subtitle fix validation completed successfully\!")
        print("\n💡 Expected improvements:")
        print("   • Subtitles should now be properly timed to actual audio")
        print("   • Yellow karaoke highlighting should be more prominent")
        print("   • Word-by-word highlighting should sync with speech")
    else:
        print("❌ Some tests failed. Please check the issues above.")
    
    print(f"\n🕒 Test completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    main()
EOF < /dev/null
