import os
import sys
import subprocess
from pathlib import Path

def test_whisper_transcription():
    backend_dir = os.path.join(os.path.dirname(__file__), "backend")
    sys.path.insert(0, os.path.abspath(backend_dir))
    
    print("=== TESTING WHISPER TRANSCRIPTION FLOW ===")
    
    video_file = "uploads/20250802_182212_upload_d534cf8f6e44_WhatJeffBezosSaysAboutSleep-SleepGods1080ph264.mp4"
    
    if not os.path.exists(video_file):
        print(f"Video file not found: {video_file}")
        return
        
    print(f"Using video file: {video_file}")
    
    print("--- STEP 1: Testing SharedWhisperService ---")
    try:
        from core.shared_whisper_service import get_shared_whisper_service
        
        whisper_service = get_shared_whisper_service()
        print(f"Initial status: {whisper_service.get_status()}")
        
        init_result = whisper_service.initialize()
        print(f"Initialization result: {init_result}")
        print(f"Final status: {whisper_service.get_status()}")
        
    except Exception as e:
        print(f"SharedWhisperService test failed: {e}")
        return
    
    print("--- STEP 2: Extracting audio ---")
    audio_path = video_file.replace(".mp4", "_test_audio.wav")
    
    try:
        audio_cmd = [
            "ffmpeg", "-y", "-i", video_file,
            "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
            audio_path
        ]
        
        result = subprocess.run(audio_cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0 and Path(audio_path).exists():
            print(f"Audio extracted: {audio_path}")
            audio_size = Path(audio_path).stat().st_size
            print(f"Audio file size: {audio_size} bytes")
        else:
            print(f"Audio extraction failed: {result.stderr}")
            return
            
    except Exception as e:
        print(f"Audio extraction exception: {e}")
        return
    
    print("--- STEP 3: Testing direct Whisper transcription ---")
    try:
        transcription_result = whisper_service.transcribe(audio_path)
        
        print(f"Transcription result type: {type(transcription_result)}")
        
        if transcription_result:
            if isinstance(transcription_result, dict):
                text = transcription_result.get("text", "")
                segments = transcription_result.get("segments", [])
                
                print(f"Text length: {len(text)}")
                print(f"Segments count: {len(segments)}")
                print(f"Preview: {repr(text[:100])}")
                
                if not text or not text.strip():
                    print("WARNING: Text is empty\!")
                
            else:
                print(f"WARNING: Result is not a dict: {transcription_result}")
        else:
            print("Transcription result is None/empty")
            
    except Exception as e:
        print(f"Direct transcription failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("--- CLEANUP ---")
    try:
        if os.path.exists(audio_path):
            os.remove(audio_path)
            print(f"Cleaned up: {audio_path}")
    except Exception as e:
        print(f"Cleanup warning: {e}")
    
    print("=== TEST COMPLETE ===")

if __name__ == "__main__":
    test_whisper_transcription()
