#!/usr/bin/env python3
"""
Simple test script to verify Whisper integration is working properly
"""

import logging
import asyncio
import tempfile
import os
import subprocess
from pathlib import Path

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_whisper_availability():
    """Test if Whisper is available"""
    print("=" * 60)
    print("TESTING WHISPER AVAILABILITY")
    print("=" * 60)
    
    try:
        import whisper
        import torch
        print("[OK] Whisper and torch are available")
        
        # Check if CUDA is available
        if torch.cuda.is_available():
            print(f"[OK] CUDA available: {torch.cuda.get_device_name()}")
        else:
            print("[WARN] CUDA not available, will use CPU")
            
        return True
    except ImportError as e:
        print(f"[FAIL] Whisper not available: {e}")
        return False

def test_shared_whisper_service():
    """Test the shared Whisper service"""
    print("\n" + "=" * 60)
    print("TESTING SHARED WHISPER SERVICE")
    print("=" * 60)
    
    try:
        from backend.core.shared_whisper_service import get_shared_whisper_service
        
        # Get the service
        whisper_service = get_shared_whisper_service()
        print("[OK] Shared Whisper service imported")
        
        # Check status before initialization
        status = whisper_service.get_status()
        print(f"Status before init: {status}")
        
        # Initialize
        print("Initializing Whisper service...")
        if whisper_service.initialize():
            print("[OK] Whisper service initialized successfully")
            
            # Check status after initialization
            status = whisper_service.get_status()
            print(f"Status after init: {status}")
            return True
        else:
            print("[FAIL] Failed to initialize Whisper service")
            return False
            
    except Exception as e:
        print(f"[FAIL] Error testing shared Whisper service: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_contextual_transcription():
    """Test the contextual transcription system"""
    print("\n" + "=" * 60)
    print("TESTING CONTEXTUAL TRANSCRIPTION SYSTEM")
    print("=" * 60)
    
    try:
        from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
        
        # Create the transcription system
        print("Creating contextual transcription system...")
        transcription_system = ContextualTranscriptionIntelligence()
        print("[OK] Contextual transcription system created")
        
        # Create a test audio file (silence)
        print("Creating test audio file...")
        test_audio_path = create_test_audio_file()
        
        if test_audio_path:
            print(f"[OK] Test audio file created: {test_audio_path}")
            
            # Test transcription
            print("Testing transcription...")
            result = await transcription_system.process_audio_file(test_audio_path)
            
            print(f"Transcription result keys: {result.keys() if result else 'None'}")
            if result:
                print(f"Success: {result.get('success')}")
                print(f"Text: {result.get('text', '')[:100]}...")
                print(f"Segments: {len(result.get('segments', []))}")
                print(f"Mock data: {result.get('mock_data', False)}")
                print(f"Real transcription: {result.get('real_transcription', False)}")
                
                if result.get('real_transcription'):
                    print("[SUCCESS] REAL WHISPER TRANSCRIPTION SUCCESS!")
                elif result.get('mock_data'):
                    print("[WARN] Using mock data (Whisper not working)")
                else:
                    print("[UNKNOWN] Unknown transcription type")
            
            # Clean up
            try:
                os.unlink(test_audio_path)
            except:
                pass
                
            return result.get('real_transcription', False) if result else False
        else:
            print("[FAIL] Failed to create test audio file")
            return False
            
    except Exception as e:
        print(f"[FAIL] Error testing contextual transcription: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_test_audio_file():
    """Create a test audio file with some speech"""
    try:
        # Create a temporary audio file (1 second of silence)
        test_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        test_file.close()
        
        # Generate 1 second of silence using ffmpeg
        cmd = [
            'ffmpeg', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=16000:cl=mono', 
            '-t', '1', '-ar', '16000', '-ac', '1', test_file.name
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            return test_file.name
        else:
            print(f"Failed to create test audio: {result.stderr}")
            return None
            
    except Exception as e:
        print(f"Error creating test audio file: {e}")
        return None

async def main():
    """Main test function"""
    print("WHISPER INTEGRATION TEST")
    print("Testing subtitle transcription system...")
    
    # Test 1: Check if Whisper is available
    whisper_available = test_whisper_availability()
    
    # Test 2: Test shared Whisper service
    service_working = test_shared_whisper_service() if whisper_available else False
    
    # Test 3: Test contextual transcription
    transcription_working = await test_contextual_transcription() if service_working else False
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Whisper Available: {'[OK]' if whisper_available else '[FAIL]'}")
    print(f"Shared Service Working: {'[OK]' if service_working else '[FAIL]'}")
    print(f"Real Transcription Working: {'[OK]' if transcription_working else '[FAIL]'}")
    
    if transcription_working:
        print("\n[SUCCESS] Real Whisper transcription is working!")
        print("Subtitles should now show actual speech content instead of 'AI-selected highlight'")
    elif service_working:
        print("\n[PARTIAL] Whisper is available but transcription returned mock data")
        print("This might be due to silent test audio - try with real speech audio")
    else:
        print("\n[FAILED] Whisper transcription is not working")
        print("Subtitles will continue to show mock content")
        
        if not whisper_available:
            print("\nINSTALL WHISPER:")
            print("pip install openai-whisper")
            print("pip install torch torchvision torchaudio")

if __name__ == "__main__":
    asyncio.run(main())