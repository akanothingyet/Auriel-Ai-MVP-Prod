#\!/usr/bin/env python3
"""
Debug AI System Names and Transcription Availability
"""

import logging
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def check_system_names_and_transcription():
    """Check which systems have transcription enabled"""
    logger.info("🔍 Checking system names and transcription availability...")
    
    try:
        from enhanced_ai_orchestrator import EnhancedAIOrchestrator
        orchestrator = EnhancedAIOrchestrator()
        
        logger.info(f"Total systems: {len(orchestrator.systems)}")
        
        systems_with_transcription = []
        systems_without_transcription = []
        
        for name, system in orchestrator.systems.items():
            has_transcription = system.real_ai_available.get("contextual_transcription", False)
            
            if has_transcription:
                systems_with_transcription.append(name)
                logger.info(f"✅ {name} - HAS transcription")
            else:
                systems_without_transcription.append(name)
                logger.info(f"❌ {name} - NO transcription")
                
            # Check if name matches transcription criteria
            name_matches = "Transcription" in name or name == "Speech Recognition"
            logger.info(f"   Name matches criteria: {name_matches}")
        
        logger.info(f"\n📊 SUMMARY:")
        logger.info(f"Systems WITH transcription: {len(systems_with_transcription)}")
        logger.info(f"Systems WITHOUT transcription: {len(systems_without_transcription)}")
        
        if systems_with_transcription:
            logger.info(f"✅ Systems with transcription: {systems_with_transcription}")
        
        return systems_with_transcription, systems_without_transcription
        
    except Exception as e:
        logger.error(f"❌ Error checking systems: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return [], []

def main():
    logger.info("🚀 Starting AI System Names Debug")
    logger.info("=" * 50)
    
    with_transcription, without_transcription = check_system_names_and_transcription()
    
    logger.info("=" * 50)
    logger.info("🔧 POTENTIAL FIXES:")
    
    if not with_transcription:
        logger.info("❌ NO systems have transcription enabled\!")
        logger.info("🔧 Fix: Need to enable transcription for at least one system")
        logger.info("🔧 Check if system names include \"Transcription\" or \"Speech Recognition\"")
    else:
        logger.info(f"✅ {len(with_transcription)} systems have transcription enabled")
        logger.info("🔧 Check if these systems are being used for clip generation")

if __name__ == "__main__":
    main()
