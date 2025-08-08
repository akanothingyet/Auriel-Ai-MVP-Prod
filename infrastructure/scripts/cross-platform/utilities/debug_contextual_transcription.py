import os
import sys
import asyncio
import subprocess
from pathlib import Path

def test_contextual_transcription():
    backend_dir = os.path.join(os.path.dirname(__file__), "backend")
    sys.path.insert(0, os.path.abspath(backend_dir))
    
    print("=== TESTING CONTEXTUAL TRANSCRIPTION INTELLIGENCE ===")
    
    video_file = "uploads/20250802_182212_upload_d534cf8f6e44_WhatJeffBezosSaysAboutSleep-SleepGods1080ph264.mp4"
    
    if not os.path.exists(video_file):
        print(f"Video file not found: {video_file}")
        return
        
    print(f"Using video file: {video_file}")
    
    # Extract audio first
    audio_path = video_file.replace(".mp4", "_cti_test_audio.wav")
    
    try:
        audio_cmd = [
            "ffmpeg", "-y", "-i", video_file,
            "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
            audio_path
        ]
        
        result = subprocess.run(audio_cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0 and Path(audio_path).exists():
            print(f"Audio extracted: {audio_path}")
        else:
            print(f"Audio extraction failed: {result.stderr}")
            return
            
    except Exception as e:
        print(f"Audio extraction exception: {e}")
        return
    
    print("--- Testing ContextualTranscriptionIntelligence ---")
    try:
        from agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
        
        cti = ContextualTranscriptionIntelligence()
        print("ContextualTranscriptionIntelligence initialized")
        
        async def test_process():
            print("Calling process_audio_file...")
            result = await cti.process_audio_file(audio_path, platform="general")
            
            print(f"Result type: {type(result)}")
            
            if isinstance(result, dict):
                print(f"Result keys: {list(result.keys())}")
                
                # Check critical flags
                is_mock = result.get("mock_data", False)
                success = result.get("success", False)
                error = result.get("error", None)
                
                print(f"Success: {success}")
                print(f"Is mock data: {is_mock}")
                if error:
                    print(f"Error: {error}")
                
                text = result.get("text", "")
                segments = result.get("segments", [])
                
                print(f"Text length: {len(text)}")
                print(f"Segments count: {len(segments)}")
                
                if text:
                    print(f"Text preview: {repr(text[:100])}")
                
                if is_mock:
                    print("\!\!\! ISSUE FOUND: System returned mock data \!\!\!")
                    print("Debugging why...")
                    
                    # Try recreating the exact conditions
                    print("Re-testing SharedWhisperService in this context...")
                    from core.shared_whisper_service import get_shared_whisper_service
                    ws = get_shared_whisper_service()
                    status = ws.get_status()
                    print(f"Whisper status in CTI context: {status}")
                    
                    if not status["loaded"]:
                        print("Whisper not loaded - testing initialization...")
                        init_result = ws.initialize()
                        print(f"Initialize result: {init_result}")
                        print(f"Post-init status: {ws.get_status()}")
                        
                    # Test direct transcription
                    print("Testing direct transcription from CTI context...")
                    direct_result = ws.transcribe(audio_path)
                    print(f"Direct result type: {type(direct_result)}")
                    if direct_result:
                        direct_text = direct_result.get("text", "") if isinstance(direct_result, dict) else str(direct_result)
                        print(f"Direct text length: {len(direct_text)}")
                        print(f"Direct text preview: {repr(direct_text[:100])}")
                    else:
                        print("Direct transcription returned None/empty")
                else:
                    print("SUCCESS: Real transcription was used\!")
            
            return result
        
        result = asyncio.run(test_process())
        
    except Exception as e:
        print(f"ContextualTranscriptionIntelligence test failed: {e}")
        import traceback
        traceback.print_exc()
    
    # Cleanup
    try:
        if os.path.exists(audio_path):
            os.remove(audio_path)
            print(f"Cleaned up: {audio_path}")
    except Exception as e:
        print(f"Cleanup warning: {e}")
    
    print("=== TEST COMPLETE ===")

if __name__ == "__main__":
    test_contextual_transcription()
