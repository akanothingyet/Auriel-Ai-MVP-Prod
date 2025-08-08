#\!/usr/bin/env python3
"""
Debug Whisper Status - Check exactly why Whisper is not working
"""

import logging
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def test_whisper_imports():
    """Test if Whisper can be imported"""
    logger.info("🔍 Testing Whisper imports...")
    
    try:
        import whisper
        logger.info("✅ Whisper imported successfully")
        
        try:
            import torch
            logger.info(f"✅ PyTorch imported: CUDA available = {torch.cuda.is_available()}")
        except ImportError:
            logger.error("❌ PyTorch not available")
            
        return True
        
    except ImportError as e:
        logger.error(f"❌ Failed to import Whisper: {e}")
        return False

def test_shared_whisper_service():
    """Test the SharedWhisperService"""
    logger.info("🔍 Testing SharedWhisperService...")
    
    try:
        from backend.core.shared_whisper_service import get_shared_whisper_service, WHISPER_AVAILABLE
        
        logger.info(f"WHISPER_AVAILABLE = {WHISPER_AVAILABLE}")
        
        if not WHISPER_AVAILABLE:
            logger.error("❌ Whisper marked as not available in shared service")
            return False
            
        whisper_service = get_shared_whisper_service()
        status = whisper_service.get_status()
        
        logger.info(f"Service status: {status}")
        
        # Try to initialize
        logger.info("🔄 Attempting to initialize Whisper...")
        init_success = whisper_service.initialize()
        
        if init_success:
            logger.info("✅ Whisper service initialized successfully")
            new_status = whisper_service.get_status()
            logger.info(f"New status: {new_status}")
        else:
            logger.error("❌ Failed to initialize Whisper service")
            
        return init_success
        
    except Exception as e:
        logger.error(f"❌ Error testing SharedWhisperService: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def main():
    logger.info("🚀 Starting Whisper Debug Analysis")
    logger.info("=" * 50)
    
    # Test 1: Basic imports
    import_success = test_whisper_imports()
    
    # Test 2: Shared service
    service_success = test_shared_whisper_service()
    
    logger.info("=" * 50)
    logger.info("📋 SUMMARY")
    logger.info(f"Imports working: {'✅' if import_success else '❌'}")
    logger.info(f"Service working: {'✅' if service_success else '❌'}")
    
    if not import_success:
        logger.info("🔧 FIX: Install Whisper with: pip install openai-whisper")
    elif not service_success:
        logger.info("🔧 FIX: Check SharedWhisperService initialization")
    else:
        logger.info("🎉 Whisper components working correctly\!")

if __name__ == "__main__":
    main()
