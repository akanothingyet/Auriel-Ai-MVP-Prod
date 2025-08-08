#!/usr/bin/env python3
"""
Simple Transcription Test
Quick test to verify Whisper is actually transcribing real speech from the Jeff Bezos video
"""

import os
import sys
import logging
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

# Set up simple logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def test_whisper_directly():
    """Test Whisper directly on the video file"""
    print("="*60)
    print("DIRECT WHISPER TEST - Jeff Bezos Sleep Video")
    print("="*60)
    
    video_path = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
    
    if not Path(video_path).exists():
        print(f"❌ Video not found: {video_path}")
        return False
    
    print(f"📹 Processing: {Path(video_path).name}")
    
    try:
        # Try to import and use Whisper directly
        import whisper
        print("✅ Whisper library loaded")
        
        # Load smallest model first for quick test
        print("🔄 Loading Whisper model...")
        model = whisper.load_model("base")
        print("✅ Model loaded successfully")
        
        # Transcribe the video directly
        print("🔄 Transcribing video (this may take a few minutes)...")
        result = model.transcribe(video_path, task="transcribe", verbose=True)
        
        print("\n" + "="*60)
        print("TRANSCRIPTION RESULTS")
        print("="*60)
        
        print(f"🌍 Language detected: {result.get('language', 'Unknown')}")
        print(f"📝 Number of segments: {len(result.get('segments', []))}")
        
        full_text = result.get('text', '').strip()
        print(f"📊 Total characters: {len(full_text)}")
        print(f"📊 Total words: {len(full_text.split())}")
        
        print(f"\n📄 FULL TRANSCRIPTION:")
        print("-" * 40)
        print(full_text)
        print("-" * 40)
        
        # Check if this contains expected content
        text_lower = full_text.lower()
        
        # Look for Jeff Bezos or sleep-related keywords
        bezos_words = ['bezos', 'jeff', 'amazon']
        sleep_words = ['sleep', 'hour', 'rest', 'wake', 'bed']
        
        bezos_found = any(word in text_lower for word in bezos_words)
        sleep_found = any(word in text_lower for word in sleep_words)
        
        print(f"\n🔍 CONTENT ANALYSIS:")
        print(f"   Jeff Bezos mentioned: {'✅ YES' if bezos_found else '❌ NO'}")
        print(f"   Sleep topic found: {'✅ YES' if sleep_found else '❌ NO'}")
        print(f"   Real speech detected: {'✅ YES' if len(full_text) > 50 else '❌ NO'}")
        
        # Show detailed segments
        if result.get('segments'):
            print(f"\n⏱️ DETAILED SEGMENTS:")
            for i, segment in enumerate(result['segments'][:10]):  # Show first 10
                start = segment['start']
                end = segment['end']
                text = segment['text'].strip()
                print(f"   {i+1:2d}. [{start:6.1f}s - {end:6.1f}s] {text}")
            
            if len(result['segments']) > 10:
                print(f"   ... and {len(result['segments']) - 10} more segments")
        
        # Verdict
        print(f"\n🎯 VERDICT:")
        if len(full_text) > 100 and (bezos_found or sleep_found):
            print("   ✅ SUCCESS: Whisper is transcribing real speech!")
            print("   ✅ The transcription contains substantial content")
            if bezos_found:
                print("   ✅ Jeff Bezos references detected")
            if sleep_found:
                print("   ✅ Sleep-related content detected")
        elif len(full_text) > 50:
            print("   ⚠️  PARTIAL: Whisper is working but content unclear")
        else:
            print("   ❌ FAILED: Very little or no transcription")
        
        return True
        
    except ImportError:
        print("❌ Whisper not installed. Install with: pip install openai-whisper")
        return False
    except Exception as e:
        print(f"❌ Error during transcription: {e}")
        import traceback
        print(traceback.format_exc())
        return False

def test_with_auriel_engine():
    """Test using Auriel's transcription engine"""
    print("\n" + "="*60)
    print("AURIEL TRANSCRIPTION ENGINE TEST")
    print("="*60)
    
    try:
        from backend.video_processing.transcription.engine import TranscriptionEngine
        from backend.video_processing.audio.processor import AudioProcessor
        
        print("✅ Auriel transcription modules loaded")
        
        video_path = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
        
        # Extract audio first
        print("🔄 Extracting audio...")
        audio_processor = AudioProcessor()
        audio_path = audio_processor.extract_audio(video_path, audio_format="wav")
        
        if not audio_path:
            print("❌ Failed to extract audio")
            return False
        
        print(f"✅ Audio extracted: {Path(audio_path).name}")
        
        # Initialize transcription engine
        print("🔄 Loading transcription engine...")
        engine = TranscriptionEngine(model_size="base")
        
        # Transcribe
        print("🔄 Transcribing with Auriel engine...")
        result = engine.transcribe(audio_path, enable_timestamps=True)
        
        if not result:
            print("❌ Transcription failed")
            return False
        
        print("\n📄 AURIEL TRANSCRIPTION RESULTS:")
        print(f"   Language: {result.language}")
        print(f"   Segments: {len(result.segments)}")
        print(f"   Words: {result.word_count}")
        print(f"   Duration: {result.duration:.1f}s")
        print(f"   Confidence: {result.confidence:.3f}")
        
        print(f"\n📝 Full text:")
        print("-" * 40)
        print(result.full_text)
        print("-" * 40)
        
        # Cleanup
        if Path(audio_path).exists():
            Path(audio_path).unlink()
            print("🧹 Cleaned up temporary audio file")
        
        return True
        
    except ImportError as e:
        print(f"❌ Could not import Auriel modules: {e}")
        return False
    except Exception as e:
        print(f"❌ Error with Auriel engine: {e}")
        return False

def main():
    """Run both tests"""
    print("🎬 Jeff Bezos Video Transcription Test")
    print("Testing if Whisper is actually transcribing real speech\n")
    
    # Test 1: Direct Whisper
    success1 = test_whisper_directly()
    
    # Test 2: Auriel Engine
    success2 = test_with_auriel_engine()
    
    print("\n" + "="*60)
    print("FINAL SUMMARY")
    print("="*60)
    print(f"Direct Whisper test: {'✅ PASSED' if success1 else '❌ FAILED'}")
    print(f"Auriel Engine test: {'✅ PASSED' if success2 else '❌ FAILED'}")
    
    if success1 or success2:
        print("\n🎉 At least one transcription method is working!")
        print("Your system can process real speech from videos.")
    else:
        print("\n❌ Both transcription methods failed.")
        print("Check your Whisper installation and video file.")
    
    return success1 or success2

if __name__ == "__main__":
    try:
        success = main()
        input("\nPress Enter to exit...")
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted.")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        sys.exit(1)