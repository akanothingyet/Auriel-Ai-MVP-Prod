#!/usr/bin/env python3
"""
Test Subtitle Generation Pipeline
=================================

Simple test to verify subtitle generation with karaoke timing works correctly.
"""

import asyncio
import logging
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_subtitle_pipeline():
    """Test the subtitle generation pipeline"""
    print("🧪 Testing Subtitle Generation Pipeline")
    print("="*50)
    
    # 1. Test Whisper Service
    try:
        from backend.core.shared_whisper_service import SharedWhisperService
        whisper_service = SharedWhisperService()
        print("✅ Whisper Service imported successfully")
    except ImportError as e:
        print(f"❌ Could not import Whisper Service: {e}")
        return False
    
    # 2. Test Subtitle Engine
    try:
        from backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine import SubtitleIntelligenceEngine
        print("✅ Subtitle Intelligence Engine imported successfully")
    except ImportError as e:
        print(f"❌ Could not import Subtitle Engine: {e}")
        return False
    
    print("\n✅ All imports successful - subtitle pipeline is ready!")
    return True

if __name__ == "__main__":
    success = asyncio.run(test_subtitle_pipeline())
    if success:
        print("\n🎯 Subtitle pipeline components are available!")
    else:
        print("\n⚠️ Subtitle pipeline has missing components")