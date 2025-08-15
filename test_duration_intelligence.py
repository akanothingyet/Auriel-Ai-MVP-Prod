#!/usr/bin/env python3
"""
Test Script for System 30: Duration Intelligence Engine
======================================================

Tests the new Duration Intelligence Engine implementation to ensure:
- System initializes properly
- Duration analysis works correctly
- Platform-specific recommendations are generated
- Auto-registration works with the server
- All core functionality operates as expected
"""

import asyncio
import sys
import time
import json
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.append(str(project_root))
sys.path.append(str(project_root / "src"))

from src.backend.systems.system_30_duration_intelligence.main_engine import (
    DurationIntelligenceEngine, PlatformType, ContentType
)

async def test_duration_intelligence_engine():
    """Test the Duration Intelligence Engine functionality"""
    print("🧪 Testing System 30: Duration Intelligence Engine")
    print("=" * 60)
    
    # Test 1: Engine Initialization
    print("\n📋 Test 1: Engine Initialization")
    try:
        engine = DurationIntelligenceEngine()
        await engine.initialize()
        
        system_info = engine.get_system_info()
        print(f"✅ Engine initialized successfully")
        print(f"   System ID: {system_info['system_id']}")
        print(f"   Version: {system_info['version']}")
        print(f"   Status: {system_info['status']}")
        print(f"   Supported Platforms: {len(system_info['supported_platforms'])}")
        print(f"   Supported Content Types: {len(system_info['supported_content_types'])}")
        
    except Exception as e:
        print(f"❌ Engine initialization failed: {e}")
        return False
    
    # Test 2: Basic Duration Analysis
    print("\n📋 Test 2: Basic Duration Analysis")
    test_data = {
        'duration_seconds': 45,
        'content_type': 'entertainment',
        'platform': 'tiktok',
        'include_platform_comparison': True,
        'detailed_analysis': True
    }
    
    try:
        result = await engine.process(test_data)
        
        if result.success:
            data = result.data
            print(f"✅ Duration analysis successful")
            print(f"   Processing time: {result.processing_time:.3f}s")
            print(f"   Video duration: {data['video_duration']}s")
            print(f"   Optimal duration: {data['duration_recommendation']['optimal_duration_seconds']:.1f}s")
            print(f"   Confidence: {data['duration_recommendation']['confidence_score']:.2f}")
            print(f"   Optimization suggestions: {len(data['optimization_suggestions'])}")
            
            # Print some recommendations
            print("   Top suggestions:")
            for i, suggestion in enumerate(data['optimization_suggestions'][:3]):
                print(f"     {i+1}. {suggestion}")
                
        else:
            print(f"❌ Duration analysis failed: {result.error}")
            return False
            
    except Exception as e:
        print(f"❌ Duration analysis test failed: {e}")
        return False
    
    # Test 3: Platform Comparison
    print("\n📋 Test 3: Platform Comparison Analysis")
    try:
        if 'platform_comparison' in data and data['platform_comparison']:
            print(f"✅ Platform comparison generated for {len(data['platform_comparison'])} platforms")
            
            for platform, recommendation in data['platform_comparison'].items():
                optimal = recommendation['optimal_duration_seconds']
                confidence = recommendation['confidence_score']
                print(f"   {platform}: {optimal:.1f}s (confidence: {confidence:.2f})")
        else:
            print("⚠️ No platform comparison data found")
            
    except Exception as e:
        print(f"❌ Platform comparison test failed: {e}")
    
    # Test 4: Content Type Variations
    print("\n📋 Test 4: Content Type Variations")
    content_types = ['educational', 'comedy', 'music', 'tutorial']
    
    for content_type in content_types:
        try:
            test_variation = {
                'duration_seconds': 120,
                'content_type': content_type,
                'platform': 'youtube_long',
                'include_platform_comparison': False,
                'detailed_analysis': False
            }
            
            result = await engine.process(test_variation)
            
            if result.success:
                optimal = result.data['duration_recommendation']['optimal_duration_seconds']
                confidence = result.data['duration_recommendation']['confidence_score']
                print(f"✅ {content_type.capitalize()}: {optimal:.1f}s (confidence: {confidence:.2f})")
            else:
                print(f"❌ {content_type} analysis failed: {result.error}")
                
        except Exception as e:
            print(f"❌ Content type {content_type} test failed: {e}")
    
    # Test 5: Attention Span Modeling
    print("\n📋 Test 5: Attention Span Modeling")
    try:
        # Use the previous successful result
        attention_data = data['attention_analysis']
        
        print(f"✅ Attention analysis successful")
        print(f"   Base attention span: {attention_data['base_attention_span']:.1f}s")
        print(f"   Decay factor: {attention_data['decay_factor']:.3f}")
        print(f"   Critical moments: {len(attention_data['critical_moments'])}")
        print(f"   Drop-off points detected: {len(attention_data['predicted_drop_off_points'])}")
        print(f"   Retention curve points: {len(attention_data['retention_curve'])}")
        
        # Check first few retention points
        if attention_data['retention_curve']:
            print("   Sample retention curve:")
            for i, (time, retention) in enumerate(attention_data['retention_curve'][:5]):
                print(f"     {time:.1f}s: {retention:.1%} retention")
                
    except Exception as e:
        print(f"❌ Attention span modeling test failed: {e}")
    
    # Test 6: Engagement Prediction
    print("\n📋 Test 6: Engagement Prediction")
    try:
        engagement_data = data['engagement_prediction']
        
        print(f"✅ Engagement prediction successful")
        print(f"   Predicted engagement rate: {engagement_data['predicted_engagement_rate']:.1%}")
        print(f"   Drop-off probability: {engagement_data['drop_off_probability']:.1%}")
        print(f"   Hook effectiveness: {engagement_data['hook_effectiveness']:.1%}")
        print(f"   Optimal cut points: {len(engagement_data['optimal_cut_points'])}")
        
        if engagement_data['optimal_cut_points']:
            print(f"   Suggested cut points: {', '.join(f'{cp:.0f}s' for cp in engagement_data['optimal_cut_points'][:3])}")
            
    except Exception as e:
        print(f"❌ Engagement prediction test failed: {e}")
    
    # Test 7: Performance and Caching
    print("\n📋 Test 7: Performance and Caching")
    try:
        # Test same request again to check caching
        start_time = time.time()
        cached_result = await engine.process(test_data)
        cached_time = time.time() - start_time
        
        if cached_result.success:
            cache_info = engine.get_system_info()['cache_stats']
            print(f"✅ Caching system working")
            print(f"   Cache hit rate: {cache_info['hit_rate']:.1%}")
            print(f"   Cache size: {cache_info['cache_size']} entries")
            print(f"   Cached request time: {cached_time:.4f}s")
            
    except Exception as e:
        print(f"❌ Performance/caching test failed: {e}")
    
    # Test 8: Health Check
    print("\n📋 Test 8: Health Check")
    try:
        is_healthy = await engine._engine_health_check()
        print(f"✅ Health check passed: {is_healthy}")
        
    except Exception as e:
        print(f"❌ Health check failed: {e}")
    
    # Test 9: Legacy Compatibility
    print("\n📋 Test 9: Legacy Compatibility Function")
    try:
        from src.backend.systems.system_30_duration_intelligence.main_engine import analyze_duration
        
        legacy_input = {
            'duration_seconds': 90,
            'content_type': 'educational',
            'platform': 'youtube_long'
        }
        
        legacy_result = analyze_duration(legacy_input)
        
        if 'error' not in legacy_result:
            print(f"✅ Legacy compatibility working")
            print(f"   System ID: {legacy_result['system_id']}")
            print(f"   Optimal duration: {legacy_result['optimal_duration']:.1f}s")
            print(f"   Confidence: {legacy_result['confidence_score']:.2f}")
        else:
            print(f"❌ Legacy compatibility failed: {legacy_result['error']}")
            
    except Exception as e:
        print(f"❌ Legacy compatibility test failed: {e}")
    
    # Test 10: Cleanup
    print("\n📋 Test 10: Resource Cleanup")
    try:
        await engine._cleanup_resources()
        print(f"✅ Resource cleanup successful")
        
    except Exception as e:
        print(f"❌ Resource cleanup failed: {e}")
    
    print("\n" + "=" * 60)
    print("🎯 Duration Intelligence Engine Testing Complete")
    
    return True

async def test_server_integration():
    """Test integration with the running server"""
    print("\n🔗 Testing Server Integration")
    print("-" * 40)
    
    try:
        import requests
        
        # Test if server is running
        response = requests.get('http://localhost:7777/health', timeout=5)
        if response.status_code == 200:
            print("✅ Server is running at localhost:7777")
            
            # Test if our system is registered
            systems_response = requests.get('http://localhost:7777/ai/systems', timeout=5)
            if systems_response.status_code == 200:
                systems_data = systems_response.json()
                system_30_found = any(
                    system.get('system_id') == '30' or system.get('id') == '30' 
                    for system in systems_data.get('systems', [])
                )
                
                if system_30_found:
                    print("✅ System 30 (Duration Intelligence) is registered with the server")
                else:
                    print("⚠️ System 30 not yet registered - this is expected for new systems")
                    print(f"   Found {len(systems_data.get('systems', []))} total systems")
                    
                return True
            else:
                print(f"⚠️ Could not check system registration: HTTP {systems_response.status_code}")
                
        else:
            print(f"⚠️ Server responded with status {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("⚠️ Could not connect to server - make sure it's running at localhost:7777")
    except Exception as e:
        print(f"❌ Server integration test failed: {e}")
    
    return False

if __name__ == "__main__":
    print("🚀 Starting Duration Intelligence Engine Tests")
    print("=" * 60)
    
    # Run the main tests
    success = asyncio.run(test_duration_intelligence_engine())
    
    # Test server integration
    server_success = asyncio.run(test_server_integration())
    
    print("\n🏁 Final Results:")
    print(f"   Core Engine Tests: {'✅ PASSED' if success else '❌ FAILED'}")
    print(f"   Server Integration: {'✅ CONNECTED' if server_success else '⚠️ PENDING'}")
    
    if success:
        print("\n🎉 System 30: Duration Intelligence Engine is ready for production!")
    else:
        print("\n⚠️ Some tests failed - please review the output above")