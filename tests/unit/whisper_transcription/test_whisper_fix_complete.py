#!/usr/bin/env python3
"""
Test Complete Whisper Fix
========================

Verifies that the Whisper integration is now working properly after fixes.
"""

import asyncio
import time
from pathlib import Path
from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator

async def test_whisper_integration():
    """Test the complete Whisper integration"""
    
    print("TESTING COMPLETE WHISPER INTEGRATION")
    print("=" * 50)
    
    # Initialize orchestrator
    print("\n1. Initializing Enhanced AI Orchestrator...")
    orchestrator = get_enhanced_ai_orchestrator()
    
    # Run startup sequence
    print("\n2. Running startup sequence...")
    await orchestrator.startup_sequence()
    
    # Check Speech Recognition system
    print("\n3. Checking Speech Recognition system...")
    speech_system = orchestrator.systems.get("Speech Recognition")
    if speech_system:
        print(f"   ✅ Speech Recognition system found")
        
        # Check if it has real AI
        if hasattr(speech_system, 'real_ai_integrations') and speech_system.real_ai_integrations:
            print(f"   ✅ Real AI integrations: {list(speech_system.real_ai_integrations.keys())}")
            
            # Check for contextual transcription
            if 'contextual_transcription' in speech_system.real_ai_integrations:
                ct_system = speech_system.real_ai_integrations['contextual_transcription']
                print(f"   ✅ Contextual Transcription Intelligence active")
                print(f"   ✅ Type: {type(ct_system).__name__}")
        else:
            print(f"   ❌ No real AI integrations found")
    else:
        print(f"   ❌ Speech Recognition system not found")
    
    # Test pre-transcription
    print("\n4. Testing pre-transcription...")
    test_video = Path("uploads/20250805_082830_upload_1459d14ffefc_WhatJeffBezosSaysAboutSleep-SleepGods1080ph264.mp4")
    
    if test_video.exists():
        print(f"   ✅ Test video found: {test_video.name}")
        
        # Call the process_video method to test transcription
        print("\n5. Processing video to test transcription...")
        result = await orchestrator.process_video(str(test_video), target_platform="tiktok")
        
        print(f"\n6. Results:")
        print(f"   - Success: {result.get('success', False)}")
        print(f"   - Clips generated: {len(result.get('clips', []))}")
        
        # Check transcription in clips
        clips = result.get('clips', [])
        if clips:
            first_clip = clips[0]
            subtitles = first_clip.get('subtitles', {})
            has_transcription = subtitles.get('has_transcription', False)
            entries = subtitles.get('subtitle_entries', [])
            
            print(f"\n7. First clip subtitle analysis:")
            print(f"   - has_transcription: {has_transcription}")
            print(f"   - Number of subtitle entries: {len(entries)}")
            
            if entries:
                first_entry = entries[0]
                text = first_entry.get('text', '')
                print(f"   - First subtitle text: '{text}'")
                
                # Check if it's real transcription
                mock_texts = ['Welcome to this content', 'Let me show you something interesting']
                if text in mock_texts:
                    print(f"   ❌ MOCK TRANSCRIPTION DETECTED!")
                else:
                    print(f"   ✅ REAL TRANSCRIPTION DETECTED!")
    else:
        print(f"   ❌ Test video not found")
    
    print("\n" + "=" * 50)
    print("TEST COMPLETE")
    
    # Summary
    if orchestrator._main_video_transcription:
        print("\n✅ Main video transcription is available")
        print(f"   - Method: {orchestrator._main_video_transcription.get('method', 'unknown')}")
    else:
        print("\n❌ No main video transcription found")

async def main():
    """Run the test"""
    await test_whisper_integration()

if __name__ == "__main__":
    asyncio.run(main())