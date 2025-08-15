#!/usr/bin/env python3
"""
Quick Video Processing Test
==========================

Rapid test of the video processing fixes
"""

import asyncio
import logging
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_fixes():
    """Test the applied fixes"""
    logger.info("Testing video processing fixes...")
    
    # Test 1: Dependency imports
    try:
        import cv2
        logger.info("✓ OpenCV imported successfully")
    except ImportError as e:
        logger.error(f"✗ OpenCV import failed: {e}")
        return False
    
    try:
        import deepface
        logger.info("✓ DeepFace imported successfully")
    except ImportError as e:
        logger.error(f"✗ DeepFace import failed: {e}")
        return False
        
    # Test 2: System registry import and basic functionality
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from src.backend.core.ai_system_registry import AISystemRegistry
        
        registry = AISystemRegistry(enable_auto_discovery=True)
        discovered = await registry.discover_systems()
        logger.info(f"✓ Registry discovered {discovered} systems")
        
    except Exception as e:
        logger.error(f"✗ Registry test failed: {e}")
        return False
    
    logger.info("🎉 All basic tests passed!")
    return True

if __name__ == "__main__":
    from pathlib import Path
    result = asyncio.run(test_fixes())
    sys.exit(0 if result else 1)