#!/usr/bin/env python3
"""
Quick Validation Test for 5 High-Priority Viral AI Systems
===========================================================

This script tests the 5 implemented AI systems for viral short-form content:
1. REAL_TIME_TREND_DETECTOR - Real-time social media trend monitoring
2. CROSS_PLATFORM_ANALYZER - Platform-specific optimization
3. ADVANCED_RECOMMENDATION - AI-powered content recommendations  
4. MULTI_MODAL_UNDERSTANDING - Unified video analysis
5. CLIP_PERFORMANCE_ANALYTICS - Predictive performance analysis

Run this to verify all systems are operational and integrated correctly.
"""

import asyncio
import logging
import time
import sys
import traceback
from pathlib import Path

# Add the backend path to import modules
sys.path.append(str(Path(__file__).parent / "backend"))

def test_system_imports():
    """Test that all systems can be imported successfully"""
    print("🔄 Testing system imports...")
    
    import_results = {}
    
    # Test Real-Time Trend Detector
    try:
        from backend.agents.ai_ml.trend_forecasting.real_time_trend_detector import RealTimeTrendDetectorIntelligence
        import_results['REAL_TIME_TREND_DETECTOR'] = True
        print("✅ Real-Time Trend Detector imported successfully")
    except Exception as e:
        import_results['REAL_TIME_TREND_DETECTOR'] = str(e)
        print(f"❌ Real-Time Trend Detector import failed: {e}")
    
    # Test Cross-Platform Analyzer
    try:
        from backend.agents.ai_ml.trend_forecasting.cross_platform_analyzer import CrossPlatformAnalyzerIntelligence
        import_results['CROSS_PLATFORM_ANALYZER'] = True
        print("✅ Cross-Platform Analyzer imported successfully")
    except Exception as e:
        import_results['CROSS_PLATFORM_ANALYZER'] = str(e)
        print(f"❌ Cross-Platform Analyzer import failed: {e}")
    
    # Test Advanced Recommendation Engine
    try:
        from backend.agents.ai_ml.recommendation.advanced_recommendation_engine import AdvancedRecommendationIntelligence
        import_results['ADVANCED_RECOMMENDATION'] = True
        print("✅ Advanced Recommendation Engine imported successfully")
    except Exception as e:
        import_results['ADVANCED_RECOMMENDATION'] = str(e)
        print(f"❌ Advanced Recommendation Engine import failed: {e}")
    
    # Test Multi-Modal Understanding
    try:
        from backend.agents.ai_ml.multi_modal_understanding.semantic_content_analyzer import SemanticContentAnalyzer
        import_results['MULTI_MODAL_UNDERSTANDING'] = True
        print("✅ Multi-Modal Understanding imported successfully")
    except Exception as e:
        import_results['MULTI_MODAL_UNDERSTANDING'] = str(e)
        print(f"❌ Multi-Modal Understanding import failed: {e}")
    
    # Test Clip Performance Analytics
    try:
        from backend.agents.ai_ml.clip_performance_analytics.clip_performance_analytics_engine import ClipPerformanceAnalyticsIntelligence
        import_results['CLIP_PERFORMANCE_ANALYTICS'] = True
        print("✅ Clip Performance Analytics imported successfully")
    except Exception as e:
        import_results['CLIP_PERFORMANCE_ANALYTICS'] = str(e)
        print(f"❌ Clip Performance Analytics import failed: {e}")
    
    successful_imports = sum(1 for result in import_results.values() if result is True)
    print(f"\n📊 Import Results: {successful_imports}/5 systems imported successfully")
    
    return import_results

async def test_system_functionality():
    """Test basic functionality of all systems"""
    print("\n🔄 Testing system functionality...")
    
    # Import successful systems
    try:
        from backend.agents.ai_ml.trend_forecasting.real_time_trend_detector import RealTimeTrendDetectorIntelligence
        from backend.agents.ai_ml.trend_forecasting.cross_platform_analyzer import CrossPlatformAnalyzerIntelligence
        from backend.agents.ai_ml.recommendation.advanced_recommendation_engine import AdvancedRecommendationIntelligence
        from backend.agents.ai_ml.clip_performance_analytics.clip_performance_analytics_engine import ClipPerformanceAnalyticsIntelligence
    except ImportError as e:
        print(f"❌ Cannot test functionality due to import errors: {e}")
        return {}
    
    functionality_results = {}
    
    # Test Real-Time Trend Detector
    try:
        print("🔄 Testing Real-Time Trend Detector...")
        trend_detector = RealTimeTrendDetectorIntelligence()
        result = await trend_detector.analyze("AI viral dance content")
        
        if result.get('success') and len(result.get('trending_topics', [])) > 0:
            functionality_results['REAL_TIME_TREND_DETECTOR'] = True
            print("✅ Real-Time Trend Detector working correctly")
        else:
            functionality_results['REAL_TIME_TREND_DETECTOR'] = "No trending topics returned"
            print("⚠️  Real-Time Trend Detector returned no results")
    except Exception as e:
        functionality_results['REAL_TIME_TREND_DETECTOR'] = str(e)
        print(f"❌ Real-Time Trend Detector test failed: {e}")
    
    # Test Cross-Platform Analyzer
    try:
        print("🔄 Testing Cross-Platform Analyzer...")
        platform_analyzer = CrossPlatformAnalyzerIntelligence()
        result = await platform_analyzer.analyze("ai_art")
        
        if result.get('success'):
            functionality_results['CROSS_PLATFORM_ANALYZER'] = True
            print("✅ Cross-Platform Analyzer working correctly")
        else:
            functionality_results['CROSS_PLATFORM_ANALYZER'] = "Analysis failed"
            print("⚠️  Cross-Platform Analyzer analysis failed")
    except Exception as e:
        functionality_results['CROSS_PLATFORM_ANALYZER'] = str(e)
        print(f"❌ Cross-Platform Analyzer test failed: {e}")
    
    # Test Advanced Recommendation Engine
    try:
        print("🔄 Testing Advanced Recommendation Engine...")
        recommendation_engine = AdvancedRecommendationIntelligence()
        
        # Add test content
        test_content = {
            'content_id': 'test_video_001',
            'title': 'Test Viral Content',
            'description': 'Test description for viral content',
            'duration': 15.0,
            'platform': 'tiktok',
            'category': 'entertainment',
            'tags': ['viral', 'test'],
            'features': {'energy': 0.8, 'motion': 0.7},
            'performance_metrics': {'views': 1000, 'likes': 100},
            'created_at': time.time(),
            'creator_id': 'test_creator'
        }
        
        recommendation_engine.add_content(test_content)
        recommendation_engine.update_interaction('test_user', 'test_video_001', 'like')
        
        result = recommendation_engine.analyze('test_user', {'num_recommendations': 3})
        
        if result.get('success'):
            functionality_results['ADVANCED_RECOMMENDATION'] = True
            print("✅ Advanced Recommendation Engine working correctly")
        else:
            functionality_results['ADVANCED_RECOMMENDATION'] = "Analysis failed"
            print("⚠️  Advanced Recommendation Engine analysis failed")
    except Exception as e:
        functionality_results['ADVANCED_RECOMMENDATION'] = str(e)
        print(f"❌ Advanced Recommendation Engine test failed: {e}")
    
    # Test Clip Performance Analytics
    try:
        print("🔄 Testing Clip Performance Analytics...")
        performance_analytics = ClipPerformanceAnalyticsIntelligence()
        
        test_clip = {
            'id': 'test_clip_001',
            'title': 'Test Viral Clip',
            'duration': 15.0,
            'features': {'energy': 0.9, 'motion': 0.8},
            'metadata': {'platform': 'tiktok', 'category': 'dance'}
        }
        
        result = performance_analytics.analyze(test_clip)
        
        if result.get('success') and 'performance_data' in result:
            functionality_results['CLIP_PERFORMANCE_ANALYTICS'] = True
            print("✅ Clip Performance Analytics working correctly")
        else:
            functionality_results['CLIP_PERFORMANCE_ANALYTICS'] = "Analysis failed"
            print("⚠️  Clip Performance Analytics analysis failed")
    except Exception as e:
        functionality_results['CLIP_PERFORMANCE_ANALYTICS'] = str(e)
        print(f"❌ Clip Performance Analytics test failed: {e}")
    
    successful_tests = sum(1 for result in functionality_results.values() if result is True)
    print(f"\n📊 Functionality Results: {successful_tests}/4 systems working correctly")
    
    return functionality_results

def test_orchestration_integration():
    """Test integration with the orchestration engine"""
    print("\n🔄 Testing orchestration engine integration...")
    
    try:
        from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine, AISystemType
        
        print("✅ AI Orchestration Engine imported successfully")
        
        # Check that our 5 systems are defined in AISystemType
        required_systems = [
            'REAL_TIME_TREND_DETECTOR',
            'CROSS_PLATFORM_ANALYZER', 
            'ADVANCED_RECOMMENDATION',
            'MULTI_MODAL_UNDERSTANDING',
            'CLIP_PERFORMANCE_ANALYTICS'
        ]
        
        integration_results = {}
        
        for system_name in required_systems:
            if hasattr(AISystemType, system_name):
                integration_results[system_name] = True
                print(f"✅ {system_name} defined in orchestration engine")
            else:
                integration_results[system_name] = False
                print(f"❌ {system_name} NOT defined in orchestration engine")
        
        successful_integrations = sum(integration_results.values())
        print(f"\n📊 Integration Results: {successful_integrations}/5 systems integrated with orchestration")
        
        return integration_results
        
    except ImportError as e:
        print(f"❌ Cannot test orchestration integration: {e}")
        return {}

async def run_comprehensive_test():
    """Run comprehensive test of all viral AI systems"""
    print("🚀 VIRAL AI SYSTEMS - COMPREHENSIVE VALIDATION TEST")
    print("=" * 60)
    
    start_time = time.time()
    
    # Test 1: System Imports
    import_results = test_system_imports()
    
    # Test 2: System Functionality  
    functionality_results = await test_system_functionality()
    
    # Test 3: Orchestration Integration
    integration_results = test_orchestration_integration()
    
    # Calculate overall results
    total_tests = 5
    successful_imports = sum(1 for result in import_results.values() if result is True)
    successful_functions = sum(1 for result in functionality_results.values() if result is True)
    successful_integrations = sum(1 for result in integration_results.values() if result is True)
    
    execution_time = time.time() - start_time
    
    print("\n" + "=" * 60)
    print("🎯 FINAL RESULTS SUMMARY")
    print("=" * 60)
    print(f"⚡ Execution Time: {execution_time:.2f} seconds")
    print(f"📦 Imports: {successful_imports}/{total_tests} systems")
    print(f"🔧 Functionality: {successful_functions}/{len(functionality_results)} systems")
    print(f"🔗 Integration: {successful_integrations}/{len(integration_results)} systems")
    
    # Overall assessment
    overall_score = (successful_imports + successful_functions + successful_integrations) / (total_tests * 3) * 100
    
    print(f"\n🎖️  Overall System Health: {overall_score:.1f}%")
    
    if overall_score >= 90:
        print("🎉 EXCELLENT: All viral AI systems are fully operational!")
        print("✅ Ready for viral content processing and optimization!")
    elif overall_score >= 75:
        print("👍 GOOD: Most systems operational, minor issues to address")
    elif overall_score >= 50:
        print("⚠️  FAIR: Some systems need attention before production use")
    else:
        print("🚨 CRITICAL: Multiple system failures - immediate attention required")
    
    print("=" * 60)
    
    # Detailed recommendations
    print("\n📋 SYSTEM-SPECIFIC RECOMMENDATIONS:")
    
    failed_systems = []
    for system_name in ['REAL_TIME_TREND_DETECTOR', 'CROSS_PLATFORM_ANALYZER', 
                       'ADVANCED_RECOMMENDATION', 'MULTI_MODAL_UNDERSTANDING', 
                       'CLIP_PERFORMANCE_ANALYTICS']:
        
        import_ok = import_results.get(system_name) is True
        function_ok = functionality_results.get(system_name) is True
        integration_ok = integration_results.get(system_name) is True
        
        if not import_ok or not function_ok or not integration_ok:
            failed_systems.append(system_name)
            print(f"❌ {system_name}:")
            if not import_ok:
                print(f"   - Import Issue: {import_results.get(system_name, 'Unknown')}")
            if not function_ok:
                print(f"   - Functionality Issue: {functionality_results.get(system_name, 'Not tested')}")
            if not integration_ok:
                print(f"   - Integration Issue: Missing from orchestration")
        else:
            print(f"✅ {system_name}: Fully operational")
    
    if not failed_systems:
        print("🎯 All systems are fully operational and ready for production!")
    
    return {
        'overall_score': overall_score,
        'successful_imports': successful_imports,
        'successful_functions': successful_functions,
        'successful_integrations': successful_integrations,
        'failed_systems': failed_systems,
        'execution_time': execution_time
    }

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    
    # Suppress some verbose logging
    logging.getLogger('transformers').setLevel(logging.WARNING)
    logging.getLogger('torch').setLevel(logging.WARNING)
    
    try:
        # Run the comprehensive test
        results = asyncio.run(run_comprehensive_test())
        
        # Exit with appropriate code
        if results['overall_score'] >= 75:
            sys.exit(0)  # Success
        else:
            sys.exit(1)  # Failure
            
    except KeyboardInterrupt:
        print("\n⚠️  Test interrupted by user")
        sys.exit(2)
    except Exception as e:
        print(f"\n❌ Test failed with unexpected error: {e}")
        traceback.print_exc()
        sys.exit(3)