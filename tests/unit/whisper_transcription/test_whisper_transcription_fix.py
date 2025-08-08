#!/usr/bin/env python3
"""
Test Whisper Transcription Fix
==============================

This script tests the Whisper transcription fix to ensure it's working properly now.
It uses a valid video file and monitors logs for the expected messages.
"""

import sys
import logging
import asyncio
import json
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

# Configure logging to capture all messages
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("whisper_test.log")
    ]
)
logger = logging.getLogger(__name__)

async def test_whisper_transcription():
    """Test the Whisper transcription fix with a valid video file"""
    
    print("TESTING WHISPER TRANSCRIPTION FIX")
    print("=" * 50)
    
    # Use the valid Jeff Bezos video file
    test_video_path = Path("uploads/20250805_082830_upload_1459d14ffefc_WhatJeffBezosSaysAboutSleep-SleepGods1080ph264.mp4")
    
    if not test_video_path.exists():
        print(f"ERROR: Test video file not found: {test_video_path}")
        return False
    
    print(f"SUCCESS: Using test video: {test_video_path.name}")
    print(f"   File size: {test_video_path.stat().st_size / (1024*1024):.1f} MB")
    
    try:
        # Test 1: Direct Whisper transcription
        print("\nTEST 1: Direct Whisper transcription")
        print("-" * 30)
        
        try:
            from backend.core.shared_whisper_service import get_shared_whisper_service
            whisper_service = get_shared_whisper_service()
            
            logger.info("Starting direct Whisper transcription test...")
            result = whisper_service.transcribe(test_video_path)
            
            if result and result.get('text') and result.get('segments'):
                print(f"✅ Direct transcription successful!")
                print(f"   Transcribed text (first 100 chars): '{result['text'][:100]}...'")
                print(f"   Number of segments: {len(result['segments'])}")
                print(f"   Language detected: {result.get('language', 'unknown')}")
                
                # Check for real speech content
                text_content = result['text'].lower()
                if any(word in text_content for word in ['sleep', 'bezos', 'jeff', 'health', 'important']):
                    print("✅ Real speech content detected (related to sleep/Bezos)")
                else:
                    print(f"⚠️  Unexpected content: {text_content[:200]}...")
                    
                direct_transcription_success = True
            else:
                print("❌ Direct transcription failed - no text or segments returned")
                direct_transcription_success = False
                
        except Exception as e:
            print(f"❌ Direct transcription failed with error: {e}")
            direct_transcription_success = False
        
        # Test 2: Test through enhanced AI orchestrator
        print("\n🎯 Test 2: Enhanced AI Orchestrator with transcription fix")
        print("-" * 50)
        
        try:
            from enhanced_ai_orchestrator import EnhancedAISystem
            
            # Create config for AI system with speech capabilities
            config = {
                "name": "Speech Recognition System", 
                "system_id": "speech_recognition_01",
                "accuracy": 0.95,
                "processing_time": 2.0,
                "color_code": "green",
                "capabilities": ["speech_transcription", "subtitle_generation"]
            }
            
            # Initialize AI system
            ai_system = EnhancedAISystem("Speech Recognition System", config, system_id=1)
            
            # Set up the original video path for main video transcription
            ai_system._original_video_path = test_video_path
            
            print("✅ AI system initialized")
            
            # Test clip creation with transcription
            test_clip_info = {
                "clip_id": "test_whisper_clip",
                "start_time": 10.0,  # Start at 10 seconds
                "duration": 15.0,    # 15 second clip
                "type": "speech_segment",
                "quality_score": 0.9
            }
            
            logger.info("Testing clip creation with transcription fix...")
            result = await ai_system.create_intelligent_clip(test_clip_info)
            
            if result:
                print("✅ Clip creation successful!")
                
                # Check for generated subtitles
                subtitle_path = ai_system.clips_directory / f"{test_clip_info['clip_id']}.srt"
                if subtitle_path.exists():
                    print(f"✅ SRT file generated: {subtitle_path}")
                    
                    # Read and analyze subtitle content
                    with open(subtitle_path, 'r', encoding='utf-8') as f:
                        srt_content = f.read()
                    
                    print(f"   SRT content preview:")
                    print(f"   {srt_content[:300]}...")
                    
                    # Check for mock subtitle indicators
                    if "Check out this content" in srt_content or "Amazing moment here" in srt_content:
                        print("❌ STILL GENERATING MOCK SUBTITLES!")
                        orchestrator_success = False
                    elif len(srt_content.strip()) > 50:  # Has substantial content
                        print("✅ Real subtitle content generated (not mock text)")
                        orchestrator_success = True
                    else:
                        print("⚠️  Minimal subtitle content generated")
                        orchestrator_success = False
                        
                else:
                    print("❌ No SRT file generated")
                    orchestrator_success = False
                    
            else:
                print("❌ Clip creation failed")
                orchestrator_success = False
                
        except Exception as e:
            print(f"❌ AI orchestrator test failed: {e}")
            import traceback
            traceback.print_exc()
            orchestrator_success = False
        
        # Test 3: Check log messages for expected patterns
        print("\n🎯 Test 3: Log Analysis")
        print("-" * 20)
        
        log_success = False
        try:
            if Path("whisper_test.log").exists():
                with open("whisper_test.log", 'r') as f:
                    log_content = f.read()
                
                # Check for key log messages
                if "CAPTURED main video transcription" in log_content:
                    print("✅ Found 'CAPTURED main video transcription' message in logs")
                    log_success = True
                elif "Main video transcription successful" in log_content:
                    print("✅ Found successful transcription message in logs")
                    log_success = True
                else:
                    print("⚠️  Expected transcription messages not found in logs")
                    
                # Check for has_transcription: True
                if "'has_transcription': True" in log_content:
                    print("✅ Found 'has_transcription': True in logs")
                else:
                    print("⚠️  'has_transcription': True not found in logs")
                    
        except Exception as e:
            print(f"⚠️  Could not analyze logs: {e}")
        
        # Overall results
        print("\n" + "=" * 50)
        print("🔍 TEST SUMMARY")
        print("=" * 50)
        
        results = {
            "direct_transcription": direct_transcription_success,
            "orchestrator_clip_creation": orchestrator_success, 
            "log_messages": log_success
        }
        
        success_count = sum(results.values())
        total_tests = len(results)
        
        for test_name, success in results.items():
            status = "✅ PASS" if success else "❌ FAIL"
            print(f"   {test_name}: {status}")
        
        overall_success = success_count >= 2  # At least 2 out of 3 tests should pass
        
        if overall_success:
            print(f"\n✅ OVERALL: WHISPER TRANSCRIPTION FIX IS WORKING!")
            print(f"   {success_count}/{total_tests} tests passed")
            print("   Real speech transcription is now functional")
        else:
            print(f"\n❌ OVERALL: WHISPER TRANSCRIPTION FIX NEEDS MORE WORK")
            print(f"   Only {success_count}/{total_tests} tests passed")
            print("   Additional debugging may be needed")
        
        return overall_success
        
    except Exception as e:
        logger.error(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run the Whisper transcription test"""
    print("WHISPER TRANSCRIPTION FIX TEST")
    print("=" * 50)
    print("This test will:")
    print("1. Test direct Whisper transcription")
    print("2. Test clip creation with transcription fix")
    print("3. Analyze logs for expected messages")
    print("4. Verify real subtitles (not mock text)")
    print()
    
    # Run the async test
    success = asyncio.run(test_whisper_transcription())
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())