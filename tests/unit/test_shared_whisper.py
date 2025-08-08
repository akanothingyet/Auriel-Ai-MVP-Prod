#!/usr/bin/env python3
"""
Test Shared Whisper Service
==========================

Test that the shared Whisper service works correctly with lazy loading.
"""

import os
import sys
import time
import logging

# Fix Unicode output on Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add backend to path
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from backend.core.shared_whisper_service import get_shared_whisper_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_shared_whisper():
    """Test the shared Whisper service"""
    print("\n" + "="*60)
    print("TESTING SHARED WHISPER SERVICE")
    print("="*60)
    
    # Get service instance
    print("\n1. Getting shared Whisper service instance...")
    service = get_shared_whisper_service()
    
    # Check initial status
    print("\n2. Checking initial status...")
    status = service.get_status()
    print(f"   - Available: {status['available']}")
    print(f"   - Loaded: {status['loaded']}")
    print(f"   - Model size: {status['model_size']}")
    print(f"   - Device: {status['device']}")
    
    # Test lazy initialization
    if not status['loaded']:
        print("\n3. Testing lazy initialization...")
        start_time = time.time()
        success = service.initialize(model_size="tiny")  # Use tiny for faster testing
        init_time = time.time() - start_time
        
        if success:
            print(f"   ✅ Initialization successful in {init_time:.2f} seconds")
        else:
            print(f"   ❌ Initialization failed")
            return False
    else:
        print("\n3. Model already loaded - skipping initialization")
    
    # Check status after initialization
    print("\n4. Checking status after initialization...")
    status = service.get_status()
    print(f"   - Available: {status['available']}")
    print(f"   - Loaded: {status['loaded']}")
    print(f"   - Model size: {status['model_size']}")
    print(f"   - Device: {status['device']}")
    
    # Test transcription with a test file (if available)
    test_audio = "test_audio.wav"
    if os.path.exists(test_audio):
        print(f"\n5. Testing transcription with {test_audio}...")
        result = service.transcribe(test_audio)
        if result:
            print(f"   ✅ Transcription successful")
            print(f"   - Text: {result.get('text', '')[:100]}...")
            print(f"   - Language: {result.get('language', 'unknown')}")
        else:
            print(f"   ❌ Transcription failed")
    else:
        print(f"\n5. No test audio file found - skipping transcription test")
    
    # Test multiple service instances point to same object
    print("\n6. Testing singleton pattern...")
    service2 = get_shared_whisper_service()
    if service is service2:
        print("   ✅ Singleton pattern working - same instance returned")
    else:
        print("   ❌ Singleton pattern broken - different instances")
    
    print("\n" + "="*60)
    print("TEST COMPLETE")
    print("="*60)
    
    return True

if __name__ == "__main__":
    success = test_shared_whisper()
    sys.exit(0 if success else 1)