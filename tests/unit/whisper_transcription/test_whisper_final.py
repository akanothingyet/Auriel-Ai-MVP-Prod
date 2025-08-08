import asyncio
from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator
from pathlib import Path

async def quick_test():
    print("\n=== QUICK WHISPER TEST ===\n")
    
    # Initialize and startup
    o = get_enhanced_ai_orchestrator()
    await o.startup_sequence()
    
    # Check Speech Recognition system
    sr = o.systems.get("Speech Recognition")
    if sr and hasattr(sr, "real_ai_systems") and "contextual_transcription" in sr.real_ai_systems:
        print("OK: Speech Recognition has contextual_transcription")
    else:
        print("ERROR: Speech Recognition missing contextual_transcription")
        return
    
    # Test a video
    test_video = Path("uploads/20250805_082830_upload_1459d14ffefc_WhatJeffBezosSaysAboutSleep-SleepGods1080ph264.mp4")
    
    if not test_video.exists():
        videos = list(Path("uploads").glob("*.mp4"))
        if videos:
            test_video = videos[0]
        else:
            print("ERROR: No test videos found")
            return
    
    print(f"\nProcessing: {test_video.name}")
    result = await o.process_video(str(test_video), target_platform="tiktok")
    
    # Check results
    clips = result.get("clips", [])
    if clips:
        clip = clips[0]
        entries = clip.get("subtitles", {}).get("subtitle_entries", [])
        
        if entries:
            first_text = entries[0].get("text", "")
            mock_phrases = ["Welcome to this content", "Let me show you something interesting"]
            
            if first_text in mock_phrases:
                print(f"\nERROR: MOCK TRANSCRIPTION: {first_text}")
            else:
                print(f"\nSUCCESS: REAL TRANSCRIPTION: {first_text}")
                print(f"SUCCESS: Total subtitle entries: {len(entries)}")
        else:
            print("\nERROR: No subtitle entries found")
    else:
        print("\nERROR: No clips generated")

asyncio.run(quick_test())
