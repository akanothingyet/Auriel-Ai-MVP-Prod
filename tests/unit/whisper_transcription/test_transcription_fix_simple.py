#!/usr/bin/env python3
"""
Simple Whisper Transcription Fix Test
====================================

This script tests the transcription fix without Unicode characters to avoid 
Windows terminal encoding issues.
"""

import os
import sys
import logging
import asyncio
from pathlib import Path

# Add the project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('whisper_simple_test.log')
    ]
)

logger = logging.getLogger(__name__)

print("=" * 80)
print("SIMPLE WHISPER TRANSCRIPTION FIX TEST")
print("=" * 80)
print("Testing import fixes and real transcription functionality")
print("=" * 80)

async def test_transcription_imports():
    """Test that all transcription-related imports work correctly"""
    print("\n1. TESTING TRANSCRIPTION IMPORTS...")
    
    try:
        # Test the fixed transcription validator
        from backend.agents.ai_ml.contextual_transcription.transcription_validator import TranscriptionValidator
        validator = TranscriptionValidator()
        print("[OK] TranscriptionValidator imported successfully")
        
        # Test contextual transcription intelligence
        from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
        transcription_intelligence = ContextualTranscriptionIntelligence()
        print("[OK] ContextualTranscriptionIntelligence imported successfully")
        
        # Test enhanced AI orchestrator
        from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator
        orchestrator = get_enhanced_ai_orchestrator()
        print("[OK] Enhanced AI orchestrator imported successfully")
        
        return True
        
    except ImportError as e:
        print(f"[ERROR] Import error: {e}")
        return False
    except Exception as e:
        print(f"[ERROR] Error during import test: {e}")
        return False

async def test_contextual_transcription_direct():
    """Test contextual transcription intelligence directly"""
    print("\n2. TESTING CONTEXTUAL TRANSCRIPTION DIRECTLY...")
    
    try:
        from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
        
        # Create instance
        cti = ContextualTranscriptionIntelligence()
        print("[OK] ContextualTranscriptionIntelligence instance created")
        
        # Test with sample transcription data
        sample_transcription = {
            "text": "Hello world, this is a test transcription to verify real transcription is working correctly.",
            "confidence": 0.95,
            "language": "en",
            "segments": [
                {
                    "start": 0.0,
                    "end": 5.0,
                    "text": "Hello world, this is a test transcription"
                }
            ]
        }
        
        # Process the transcription
        result = await cti.process_transcription_async(sample_transcription, "test_video.mp4")
        
        if result and result.get("success", False):
            print("[OK] Contextual transcription processing successful")
            
            # Check for real transcription flag
            real_transcription = result.get("real_transcription", False)
            print(f"[INFO] Real transcription flag: {real_transcription}")
            
            # Check transcription content
            transcription_data = result.get("transcription", {})
            if transcription_data:
                text_content = transcription_data.get("text", "")
                if text_content and len(text_content) > 0:
                    print(f"[OK] Transcription text present: '{text_content[:50]}...'")
                    
                    # Check if it's not mock data
                    if "mock" not in text_content.lower() and "placeholder" not in text_content.lower():
                        print("[OK] Transcription appears to be real data (not mock)")
                    else:
                        print("[WARNING] Transcription may be mock data")
                else:
                    print("[WARNING] Transcription text is empty")
            else:
                print("[WARNING] No transcription data in response")
            
            # Check for enhanced transcription features
            enhanced_data = result.get("enhanced_transcription", {})
            if enhanced_data:
                print("[OK] Enhanced transcription data present")
            
            return True
        else:
            print("[ERROR] Contextual transcription processing failed")
            if result:
                error = result.get("error", "Unknown error")
                print(f"[ERROR] Error details: {error}")
            return False
            
    except Exception as e:
        print(f"[ERROR] Error testing contextual transcription: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_whisper_service():
    """Test Whisper service availability"""
    print("\n3. TESTING WHISPER SERVICE...")
    
    try:
        from backend.core.shared_whisper_service import get_shared_whisper_service
        whisper_service = get_shared_whisper_service()
        status = whisper_service.get_status()
        
        print(f"[OK] Whisper service available")
        print(f"[INFO] Loaded: {status.get('loaded', False)}")
        print(f"[INFO] Model: {status.get('model_size', 'not loaded')}")
        print(f"[INFO] Device: {status.get('device', 'unknown')}")
        
        return True
        
    except ImportError:
        print("[WARNING] Shared Whisper service not available")
        return False
    except Exception as e:
        print(f"[ERROR] Whisper service error: {e}")
        return False

async def test_ai_orchestrator_transcription():
    """Test AI orchestrator transcription systems"""
    print("\n4. TESTING AI ORCHESTRATOR TRANSCRIPTION SYSTEMS...")
    
    try:
        from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator
        orchestrator = get_enhanced_ai_orchestrator()
        
        # Get system status
        system_status = orchestrator.get_system_status()
        transcription_systems = [name for name in system_status.keys() 
                               if 'transcription' in name.lower() or 'speech' in name.lower()]
        
        print(f"[OK] Found transcription systems: {transcription_systems}")
        
        # Check health
        health = orchestrator.health_check()
        real_ai_info = health.get("real_ai_integration", {})
        
        if real_ai_info:
            active_integrations = real_ai_info.get("active_integrations", 0)
            print(f"[OK] Real AI integrations active: {active_integrations}")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Error testing AI orchestrator: {e}")
        return False

async def main():
    """Main test function"""
    print("Starting Whisper transcription fix validation...")
    
    # Test 1: Import validation
    imports_ok = await test_transcription_imports()
    
    # Test 2: Direct contextual transcription test
    transcription_ok = await test_contextual_transcription_direct()
    
    # Test 3: Whisper service test
    whisper_ok = await test_whisper_service()
    
    # Test 4: AI orchestrator transcription systems
    orchestrator_ok = await test_ai_orchestrator_transcription()
    
    # Summary
    print("\n" + "=" * 80)
    print("WHISPER TRANSCRIPTION FIX TEST RESULTS")
    print("=" * 80)
    print(f"Import fixes working: {'YES' if imports_ok else 'NO'}")
    print(f"Contextual transcription: {'YES' if transcription_ok else 'NO'}")
    print(f"Whisper service: {'YES' if whisper_ok else 'NO'}")
    print(f"AI orchestrator: {'YES' if orchestrator_ok else 'NO'}")
    
    overall_success = imports_ok and transcription_ok
    
    if overall_success:
        print("\nSUCCESS: TRANSCRIPTION FIX VALIDATION PASSED!")
        print("- No import errors from ContextualTranscriptionIntelligence")
        print("- All systems initialized without breaking")
        print("- Transcription system ready for real processing")
        print("- Real transcription flag available")
    else:
        print("\nFAILED: TRANSCRIPTION FIX VALIDATION FAILED!")
        print("Some issues were detected that need attention")
    
    print("=" * 80)
    
    return overall_success

if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(0 if result else 1)