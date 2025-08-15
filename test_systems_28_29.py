"""
Test script for Systems 28 and 29
"""

import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.append('src/backend')

async def test_systems():
    print("Testing System 28: Quality Prediction and System 29: Platform Intelligence")
    print("=" * 70)
    
    try:
        # Test System 28
        print("\nTesting System 28: Quality Prediction...")
        from systems.system_28_quality_prediction.main_engine import QualityPredictionEngine
        
        quality_engine = QualityPredictionEngine()
        await quality_engine.initialize()
        
        # Test with sample video path
        test_video = "Video to test with/I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
        result = await quality_engine.process(test_video)
        
        if result.success:
            print("✓ System 28 working!")
            print(f"  - Quality Score: {result.data.get('prediction', {}).get('current_quality', {}).get('overall_quality', 'N/A')}")
            print(f"  - Category: {result.data.get('prediction', {}).get('current_quality', {}).get('quality_category', 'N/A')}")
        else:
            print(f"✗ System 28 failed: {result.error}")
    
    except Exception as e:
        print(f"✗ System 28 error: {e}")
    
    try:
        # Test System 29
        print("\nTesting System 29: Platform Intelligence...")
        from systems.system_29_platform_intelligence.main_engine import PlatformIntelligenceEngine
        
        platform_engine = PlatformIntelligenceEngine()
        await platform_engine.initialize()
        
        # Test with sample video
        test_video = "Video to test with/I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
        result = await platform_engine.process(test_video)
        
        if result.success:
            print("✓ System 29 working!")
            primary = result.data.get('analysis', {}).get('primary_platform', {})
            print(f"  - Best Platform: {primary.get('platform', 'N/A')}")
            print(f"  - Engagement Prediction: {primary.get('engagement_prediction', 'N/A')}%")
            print(f"  - Recommended Duration: {primary.get('duration', 'N/A')}s")
        else:
            print(f"✗ System 29 failed: {result.error}")
    
    except Exception as e:
        print(f"✗ System 29 error: {e}")
    
    print("\n" + "=" * 70)
    print("Test complete!")

if __name__ == "__main__":
    asyncio.run(test_systems())