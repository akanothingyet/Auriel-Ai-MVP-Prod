#!/usr/bin/env python3
"""
Simple test for Duration Intelligence Engine
"""

import asyncio
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.append(str(project_root))
sys.path.append(str(project_root / "src"))

async def test_simple():
    """Simple test of the Duration Intelligence Engine"""
    try:
        # Import the engine
        from src.backend.systems.system_30_duration_intelligence.main_engine import (
            DurationIntelligenceEngine
        )
        
        print("✅ Successfully imported DurationIntelligenceEngine")
        
        # Initialize the engine
        engine = DurationIntelligenceEngine()
        await engine.initialize()
        
        print("✅ Engine initialized successfully")
        
        # Test basic functionality
        test_data = {
            'duration_seconds': 45,
            'content_type': 'entertainment',
            'platform': 'tiktok'
        }
        
        result = await engine.process(test_data)
        
        if result.success:
            print("✅ Duration analysis successful!")
            print(f"   Optimal duration: {result.data['duration_recommendation']['optimal_duration_seconds']:.1f}s")
            print(f"   Confidence: {result.data['duration_recommendation']['confidence_score']:.2f}")
            return True
        else:
            print(f"❌ Duration analysis failed: {result.error}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_simple())
    print(f"\nResult: {'SUCCESS' if success else 'FAILED'}")