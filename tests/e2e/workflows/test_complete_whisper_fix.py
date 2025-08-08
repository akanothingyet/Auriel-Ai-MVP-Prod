#!/usr/bin/env python3
"""
Test Complete Whisper Fix - Final Verification
=============================================

This script verifies that:
1. The server starts with 5/52 real AI systems
2. Whisper is available
3. Video upload produces real transcriptions (not mock)
"""

import asyncio
import json
from pathlib import Path
from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator

async def test_complete_workflow():
    """Test the complete workflow with real transcriptions"""
    
    print("=" * 60)
    print("TESTING COMPLETE WHISPER FIX")
    print("=" * 60)
    
    # 1. Initialize orchestrator
    print("\n1. INITIALIZING AI ORCHESTRATOR...")
    orchestrator = get_enhanced_ai_orchestrator()
    
    # 2. Run startup sequence
    print("\n2. RUNNING STARTUP SEQUENCE...")
    await orchestrator.startup_sequence()
    
    # 3. Get health check
    print("\n3. CHECKING SYSTEM HEALTH...")
    health = orchestrator.health_check()
    real_ai_info = health.get("real_ai_integration", {})
    
    print(f"   Total Systems: {health['total_systems']}")
    print(f"   Available Systems: {health['available_systems']}")
    print(f"   Real AI Systems: {len([s for s in orchestrator.systems.values() if hasattr(s, 'real_ai_available') and any(s.real_ai_available.values())])}/52")
    print(f"   Active Integrations: {real_ai_info.get('active_integrations', 0)}")
    print(f"   Integration Rate: {real_ai_info.get('integration_percentage', 0):.1f}%")
    
    # 4. Check Whisper status
    print("\n4. CHECKING WHISPER STATUS...")
    from backend.core.shared_whisper_service import get_shared_whisper_service
    whisper_status = get_shared_whisper_service().get_status()
    print(f"   Available: {whisper_status['available']}")
    print(f"   Loaded: {whisper_status['loaded']}")
    print(f"   Model: {whisper_status.get('model_size', 'N/A')}")
    
    # 5. Test video processing
    print("\n5. TESTING VIDEO PROCESSING...")
    test_video = Path("uploads/20250805_082830_upload_1459d14ffefc_WhatJeffBezosSaysAboutSleep-SleepGods1080ph264.mp4")
    
    if not test_video.exists():
        print(f"   ERROR: Test video not found: {test_video}")
        print("   Looking for any video in uploads...")
        videos = list(Path("uploads").glob("*.mp4"))
        if videos:
            test_video = videos[0]
            print(f"   Using: {test_video.name}")
        else:
            print("   ERROR: No videos found in uploads directory")
            return
    
    print(f"   Processing: {test_video.name}")
    result = await orchestrator.process_video(str(test_video), target_platform="tiktok")
    
    # 6. Analyze results
    print("\n6. ANALYZING RESULTS...")
    print(f"   Success: {result.get('success', False)}")
    print(f"   Clips Generated: {len(result.get('clips', []))}")
    
    if result.get('clips'):
        print("\n7. CHECKING TRANSCRIPTIONS...")
        mock_count = 0
        real_count = 0
        
        for i, clip in enumerate(result['clips'][:3], 1):  # Check first 3 clips
            subtitles = clip.get('subtitles', {})
            entries = subtitles.get('subtitle_entries', [])
            
            print(f"\n   Clip {i}:")
            print(f"   - Duration: {clip.get('duration', 0):.1f}s")
            print(f"   - Subtitle entries: {len(entries)}")
            
            if entries:
                # Check first few subtitle texts
                sample_texts = [e.get('text', '') for e in entries[:3]]
                print(f"   - Sample texts: {sample_texts}")
                
                # Detect mock transcriptions
                mock_phrases = [
                    'Welcome to this content',
                    'Let me show you something interesting',
                    'This is really amazing',
                    'Check this out'
                ]
                
                is_mock = any(text in mock_phrases for text in sample_texts)
                if is_mock:
                    print("   - Type: MOCK TRANSCRIPTION")
                    mock_count += 1
                else:
                    print("   - Type: REAL TRANSCRIPTION")
                    real_count += 1
        
        print(f"\n8. SUMMARY:")
        print(f"   Real transcriptions: {real_count}")
        print(f"   Mock transcriptions: {mock_count}")
        
        if real_count > 0 and mock_count == 0:
            print("\n✅ SUCCESS! All transcriptions are REAL!")
            print("✅ Whisper integration is working properly!")
        else:
            print("\n❌ ISSUE: Still getting mock transcriptions")
    
    # 9. Check main video transcription
    if hasattr(orchestrator, '_main_video_transcription') and orchestrator._main_video_transcription:
        print("\n9. MAIN VIDEO TRANSCRIPTION:")
        print(f"   Method: {orchestrator._main_video_transcription.get('method', 'unknown')}")
        print(f"   Has segments: {'segments' in orchestrator._main_video_transcription}")
        if 'text' in orchestrator._main_video_transcription:
            preview = orchestrator._main_video_transcription['text'][:200]
            print(f"   Preview: {preview}...")

if __name__ == "__main__":
    asyncio.run(test_complete_workflow())