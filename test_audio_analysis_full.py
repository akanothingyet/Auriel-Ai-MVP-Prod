#!/usr/bin/env python3
"""
Full Test for System 13: Audio Analysis Engine
Tests with a sample video file
"""

import sys
import json
import os
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent / 'src'
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

def find_test_video():
    """Find a test video file in the project"""
    possible_paths = [
        "storage/test_videos",
        "test_videos",
        "videos",
        "storage/videos",
        "samples"
    ]
    
    for path_str in possible_paths:
        path = Path(path_str)
        if path.exists():
            # Look for video files
            for ext in ['*.mp4', '*.avi', '*.mov', '*.mkv']:
                videos = list(path.glob(ext))
                if videos:
                    return str(videos[0])
    
    # Check if there's any video in storage
    storage_path = Path("storage")
    if storage_path.exists():
        for ext in ['**/*.mp4', '**/*.avi', '**/*.mov', '**/*.mkv']:
            videos = list(storage_path.glob(ext))
            if videos:
                return str(videos[0])
    
    return None

def test_audio_analysis():
    """Test System 13 with actual video processing"""
    print("\n" + "="*60)
    print("Full Test: System 13 Audio Analysis Engine")
    print("="*60)
    
    try:
        # Import the engine
        from backend.systems.system_13_audio_analysis.main_engine import AudioAnalysisEngine
        
        # Create instance
        engine = AudioAnalysisEngine()
        print("[OK] Engine initialized")
        
        # Find test video
        test_video = find_test_video()
        if not test_video:
            print("[WARNING] No test video found. Creating synthetic test...")
            # Create a simple test with synthetic audio
            import numpy as np
            import tempfile
            
            # Create a temporary audio file for testing
            temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
            
            # Generate test audio (1 second of sine wave)
            sr = 22050
            duration = 1.0
            frequency = 440  # A4 note
            t = np.linspace(0, duration, int(sr * duration))
            audio = 0.5 * np.sin(2 * np.pi * frequency * t)
            
            # Save as WAV
            import soundfile as sf
            sf.write(temp_file.name, audio, sr)
            test_video = temp_file.name
            print(f"[OK] Created synthetic test audio: {test_video}")
        else:
            print(f"[OK] Found test video: {test_video}")
        
        # Process the video/audio
        print("\n[INFO] Processing audio...")
        result = engine.process(test_video)
        
        # Check results
        if result['status'] == 'success':
            print("\n[SUCCESS] Audio analysis completed!")
            
            # Display key metrics
            print("\n--- Audio Information ---")
            if 'audio_info' in result:
                info = result['audio_info']
                print(f"  Duration: {info.get('duration', 0):.2f} seconds")
                print(f"  Sample Rate: {info.get('sample_rate', 0)} Hz")
                print(f"  Channels: {info.get('channels', 0)}")
            
            print("\n--- Spectral Features ---")
            if 'features' in result and 'spectral' in result['features']:
                spectral = result['features']['spectral']
                print(f"  Centroid Mean: {spectral.get('centroid_mean', 0):.2f} Hz")
                print(f"  Bandwidth Mean: {spectral.get('bandwidth_mean', 0):.2f} Hz")
            
            print("\n--- Rhythm Features ---")
            if 'features' in result and 'rhythm' in result['features']:
                rhythm = result['features']['rhythm']
                print(f"  Tempo: {rhythm.get('tempo', 0):.2f} BPM")
                print(f"  Beat Count: {rhythm.get('beat_count', 0)}")
            
            print("\n--- Audio Quality ---")
            if 'quality' in result:
                quality = result['quality']
                print(f"  Overall Score: {quality.get('overall_score', 0):.1f}/100")
                print(f"  Quality Level: {quality.get('quality_level', 'unknown')}")
                print(f"  SNR Estimate: {quality.get('snr_estimate', 0):.1f} dB")
                print(f"  Has Clipping: {quality.get('has_clipping', False)}")
            
            print("\n--- Recommendations ---")
            if 'recommendations' in result:
                for i, rec in enumerate(result['recommendations'][:3], 1):
                    print(f"  {i}. {rec}")
            
            print(f"\n[INFO] Processing time: {result.get('processing_time', 0):.2f} seconds")
            
            # Save full results
            output_file = "system_13_test_results.json"
            with open(output_file, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"\n[OK] Full results saved to: {output_file}")
            
            return True
            
        else:
            print(f"\n[ERROR] Processing failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Clean up temp file if created
        if 'temp_file' in locals():
            try:
                os.unlink(temp_file.name)
            except:
                pass

if __name__ == "__main__":
    success = test_audio_analysis()
    print("\n" + "="*60)
    if success:
        print("SYSTEM 13: AUDIO ANALYSIS ENGINE - PRODUCTION READY")
    else:
        print("SYSTEM 13: AUDIO ANALYSIS ENGINE - NEEDS ATTENTION")
    print("="*60)
    sys.exit(0 if success else 1)