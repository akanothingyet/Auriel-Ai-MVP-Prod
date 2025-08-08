"""
Direct test of Whisper with Jeff Bezos video
Simplified test to check if Whisper returns real transcriptions
"""
import asyncio
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.core.shared_whisper_service import SharedWhisperService

async def test_direct_whisper():
    video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
    
    print(f"\n{'='*60}")
    print(f"Direct Whisper Test")
    print(f"{'='*60}")
    
    # Check if video exists
    if not os.path.exists(video_path):
        print(f"[ERROR] Video file not found!")
        return
    
    print(f"[OK] Video found: {os.path.basename(video_path)}")
    print(f"[INFO] File size: {os.path.getsize(video_path) / 1024 / 1024:.2f} MB")
    
    # Initialize Whisper
    whisper_service = SharedWhisperService()
    status = whisper_service.get_status()
    print(f"\n[WHISPER] Status:")
    print(f"  - Available: {status['available']}")
    print(f"  - Loaded: {status['loaded']}")
    print(f"  - Model size: {status['model_size']}")
    print(f"  - Device: {status['device']}")
    
    try:
        print(f"\n[LOADING] Starting Whisper transcription...")
        print(f"[INFO] This may take a few minutes for a {os.path.getsize(video_path) / 1024 / 1024:.2f} MB video...")
        
        # Transcribe
        result = whisper_service.transcribe(video_path)
        
        if result and 'text' in result:
            text = result['text'].strip()
            print(f"\n[SUCCESS] Transcription complete!")
            print(f"\n[TRANSCRIPTION]")
            print("-" * 60)
            
            # Show first 1000 characters
            print(text[:1000])
            if len(text) > 1000:
                print(f"\n... (truncated, total length: {len(text)} characters)")
            
            print("-" * 60)
            
            # Check if it's real or mock
            if any(phrase in text.lower() for phrase in ["mock transcription", "placeholder", "test transcription"]):
                print(f"\n[WARNING] This appears to be MOCK data!")
            else:
                print(f"\n[SUCCESS] This is REAL transcription data!")
                
                # Check for Jeff Bezos related content
                bezos_keywords = ["sleep", "bezos", "jeff", "hours", "productivity", "amazon"]
                found_keywords = [kw for kw in bezos_keywords if kw.lower() in text.lower()]
                if found_keywords:
                    print(f"[VERIFIED] Found relevant keywords: {', '.join(found_keywords)}")
                
        else:
            print(f"\n[ERROR] No transcription text returned")
            
    except Exception as e:
        print(f"\n[ERROR] Transcription failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("[INFO] Starting direct Whisper test...")
    asyncio.run(test_direct_whisper())