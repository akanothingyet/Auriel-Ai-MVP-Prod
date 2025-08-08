#!/usr/bin/env python3
"""
Debug script to test subtitle generation pipeline and find why mock subtitles are being used
"""

import asyncio
import logging
import sys
import os
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_contextual_transcription():
    """Test the contextual transcription system directly"""
    print("\n=== Testing Contextual Transcription System ===")
    
    try:
        from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
        print("[OK] ContextualTranscriptionIntelligence imported successfully")
        
        # Create instance
        transcription_system = ContextualTranscriptionIntelligence()
        print("[OK] ContextualTranscriptionIntelligence instance created")
        
        # Test with a fake audio file path (we'll create a mock one)
        test_audio_path = "test_audio.wav"
        
        # Test the process_audio_file method
        print(f"[TEST] Testing process_audio_file with mock path: {test_audio_path}")
        result = await transcription_system.process_audio_file(test_audio_path, platform='general')
        
        print("[RESULT] Transcription Result:")
        print(f"  Success: {result.get('success', False)}")
        print(f"  Text: {result.get('text', 'No text')[:100]}...")
        print(f"  Segments count: {len(result.get('segments', []))}")
        print(f"  Mock data: {result.get('mock_data', False)}")
        print(f"  Real transcription: {result.get('real_transcription', False)}")
        
        return result
        
    except Exception as e:
        print(f"❌ Failed to test contextual transcription: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_whisper_service():
    """Test the shared Whisper service"""
    print("\n=== Testing Shared Whisper Service ===")
    
    try:
        from backend.core.shared_whisper_service import get_shared_whisper_service
        print("✅ SharedWhisperService imported successfully")
        
        whisper_service = get_shared_whisper_service()
        print("✅ Whisper service instance obtained")
        
        # Check status
        status = whisper_service.get_status()
        print("📊 Whisper Status:")
        print(f"  Available: {status.get('available', False)}")
        print(f"  Loaded: {status.get('loaded', False)}")
        print(f"  Model size: {status.get('model_size', 'None')}")
        print(f"  Device: {status.get('device', 'None')}")
        
        # Try to initialize if not loaded
        if not status['loaded']:
            print("🔄 Initializing Whisper...")
            init_success = whisper_service.initialize()
            print(f"  Initialization result: {init_success}")
            
            if init_success:
                new_status = whisper_service.get_status()
                print("📊 Updated Whisper Status:")
                print(f"  Loaded: {new_status.get('loaded', False)}")
                print(f"  Model size: {new_status.get('model_size', 'None')}")
                print(f"  Device: {new_status.get('device', 'None')}")
        
        return status
        
    except Exception as e:
        print(f"❌ Failed to test Whisper service: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_enhanced_ai_orchestrator():
    """Test the enhanced AI orchestrator's speech recognition capabilities"""
    print("\n=== Testing Enhanced AI Orchestrator ===")
    
    try:
        from enhanced_ai_orchestrator import EnhancedAISystem, CONTEXTUAL_TRANSCRIPTION_AVAILABLE
        print(f"✅ Enhanced AI Orchestrator imported successfully")
        print(f"✅ CONTEXTUAL_TRANSCRIPTION_AVAILABLE: {CONTEXTUAL_TRANSCRIPTION_AVAILABLE}")
        
        # Create a Speech Recognition system instance
        config = type('Config', (), {
            'color_code': 'cyan',
            'specialization': 'Speech recognition and transcription',
            'capabilities': ['speech_to_text', 'audio_analysis', 'contextual_transcription'],
            'accuracy': 0.92
        })()
        
        speech_system = EnhancedAISystem("Speech Recognition", config, system_id=42)
        print("✅ Speech Recognition system created")
        
        # Initialize it
        await speech_system.initialize()
        print(f"✅ Speech Recognition system initialized, status: {speech_system.status}")
        
        # Check if real AI systems are available
        print("📊 Real AI Systems Status:")
        print(f"  real_ai_available: {speech_system.real_ai_available}")
        print(f"  real_ai_systems keys: {list(speech_system.real_ai_systems.keys())}")
        
        # Check if contextual transcription is available
        if speech_system.real_ai_available.get('contextual_transcription', False):
            print("✅ Contextual transcription marked as available")
            if 'contextual_transcription' in speech_system.real_ai_systems:
                print("✅ Contextual transcription system instance exists")
                transcription_system = speech_system.real_ai_systems['contextual_transcription']
                print(f"  System type: {type(transcription_system)}")
            else:
                print("❌ Contextual transcription system instance missing")
        else:
            print("❌ Contextual transcription not marked as available")
        
        return speech_system
        
    except Exception as e:
        print(f"❌ Failed to test Enhanced AI Orchestrator: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_mock_subtitle_generation():
    """Test where the mock subtitles are coming from"""
    print("\n=== Testing Mock Subtitle Generation ===")
    
    try:
        from enhanced_ai_orchestrator import EnhancedAISystem
        
        # Create a system instance
        config = type('Config', (), {
            'color_code': 'cyan',
            'specialization': 'Video processing',
            'capabilities': ['clip_generation'],
            'accuracy': 0.85
        })()
        
        ai_system = EnhancedAISystem("Video Processing", config, system_id=1)
        
        # Test the _generate_contextual_subtitle_text method
        ai_factors = []  # Empty to trigger default case
        clip_type = "unknown"  # Unknown to trigger final fallback
        
        subtitle_texts = ai_system._generate_contextual_subtitle_text(ai_factors, clip_type)
        print(f"📊 Generated subtitle texts: {subtitle_texts}")
        
        if "Check out this content" in subtitle_texts:
            print("❌ Found the mock subtitle text!")
            print("💡 This explains why mock subtitles are being used")
        
        return subtitle_texts
        
    except Exception as e:
        print(f"❌ Failed to test mock subtitle generation: {e}")
        import traceback
        traceback.print_exc()
        return None

async def main():
    """Run all tests"""
    print("Subtitle Generation Pipeline Debug Test")
    print("=" * 50)
    
    # Test each component
    whisper_result = await test_whisper_service()
    transcription_result = await test_contextual_transcription()
    orchestrator_result = await test_enhanced_ai_orchestrator()
    mock_subtitle_result = await test_mock_subtitle_generation()
    
    print("\n" + "=" * 50)
    print("📋 SUMMARY:")
    print(f"  Whisper Service: {'✅ Working' if whisper_result else '❌ Failed'}")
    print(f"  Contextual Transcription: {'✅ Working' if transcription_result else '❌ Failed'}")
    print(f"  Enhanced AI Orchestrator: {'✅ Working' if orchestrator_result else '❌ Failed'}")
    print(f"  Mock Subtitle Detection: {'✅ Found' if mock_subtitle_result else '❌ Failed'}")
    
    # Analysis
    print("\n📊 ANALYSIS:")
    if whisper_result and whisper_result.get('available'):
        print("✅ Whisper is available on the system")
    else:
        print("❌ Whisper is not available - install with: pip install openai-whisper")
    
    if transcription_result:
        if transcription_result.get('real_transcription'):
            print("✅ Real transcription is working!")
        elif transcription_result.get('mock_data'):
            print("⚠️ Contextual transcription is falling back to mock data")
        else:
            print("❌ Contextual transcription failed entirely")
    
    if orchestrator_result:
        if orchestrator_result.real_ai_available.get('contextual_transcription'):
            print("✅ Enhanced AI Orchestrator has contextual transcription available")
            if 'contextual_transcription' in orchestrator_result.real_ai_systems:
                print("✅ Contextual transcription system is instantiated")
            else:
                print("❌ Contextual transcription system is not instantiated (missing _setup_real_ai_integration)")
        else:
            print("❌ Enhanced AI Orchestrator doesn't have contextual transcription available")
    
    print("\n💡 RECOMMENDATIONS:")
    if not whisper_result or not whisper_result.get('available'):
        print("1. Install Whisper: pip install openai-whisper")
    
    if transcription_result and transcription_result.get('mock_data'):
        print("2. Check Whisper initialization in contextual transcription system")
    
    if orchestrator_result and not orchestrator_result.real_ai_systems.get('contextual_transcription'):
        print("3. The _setup_real_ai_integration method was missing (this should be fixed now)")
    
    print("4. Test with a real audio/video file to verify the complete pipeline")

if __name__ == "__main__":
    asyncio.run(main())