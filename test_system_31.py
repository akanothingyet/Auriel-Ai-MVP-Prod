#!/usr/bin/env python3
"""
Test script for System 31: Competitive Intelligence Engine
=========================================================

Test the competitive intelligence system functionality and integration.
"""

import asyncio
import sys
import json
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import the system
try:
    from src.backend.systems.system_31_competitive_intelligence.main_engine import (
        CompetitiveIntelligenceEngine, 
        analyze_competitive_landscape
    )
    print("✓ Successfully imported CompetitiveIntelligenceEngine")
except ImportError as e:
    print(f"✗ Failed to import CompetitiveIntelligenceEngine: {e}")
    sys.exit(1)

async def test_system_initialization():
    """Test system initialization"""
    print("\n=== Testing System Initialization ===")
    
    try:
        engine = CompetitiveIntelligenceEngine()
        print(f"✓ System initialized: {engine.system_name} v{engine.version}")
        print(f"  - System ID: {engine.system_id}")
        print(f"  - System Type: {engine.system_type}")
        
        # Get system info
        system_info = engine.get_system_info()
        print(f"  - Supported analysis types: {len(system_info['supported_analysis_types'])}")
        print(f"  - Max competitors: {system_info['max_competitors']}")
        
        return engine
        
    except Exception as e:
        print(f"✗ System initialization failed: {e}")
        return None

async def test_competitor_analysis():
    """Test competitor analysis functionality"""
    print("\n=== Testing Competitor Analysis ===")
    
    try:
        engine = CompetitiveIntelligenceEngine()
        
        # Test data - simulated competitor analysis request
        test_input = {
            "competitors": [
                {
                    "id": "competitor_1",
                    "name": "Tech Reviewer Pro",
                    "type": "direct",
                    "primary_platform": "youtube",
                    "platforms": ["youtube", "instagram", "tiktok"],
                    "content_categories": ["technology", "reviews", "tutorials"],
                    "platform_data": {
                        "youtube": {
                            "followers": 250000,
                            "engagement_rate": 0.045,
                            "posts_per_week": 3.5
                        },
                        "instagram": {
                            "followers": 180000,
                            "engagement_rate": 0.065,
                            "posts_per_week": 7.0
                        },
                        "tiktok": {
                            "followers": 95000,
                            "engagement_rate": 0.089,
                            "posts_per_week": 5.0
                        }
                    }
                },
                {
                    "id": "competitor_2", 
                    "name": "Digital Creator Hub",
                    "type": "indirect",
                    "primary_platform": "instagram",
                    "platforms": ["instagram", "youtube", "linkedin"],
                    "content_categories": ["creator_tips", "business", "marketing"],
                    "platform_data": {
                        "instagram": {
                            "followers": 320000,
                            "engagement_rate": 0.038,
                            "posts_per_week": 5.5
                        },
                        "youtube": {
                            "followers": 150000,
                            "engagement_rate": 0.042,
                            "posts_per_week": 2.0
                        }
                    }
                }
            ],
            "analysis_scope": ["content_strategy", "performance_metrics", "audience_engagement"],
            "industry_sector": "technology",
            "target_audience": {
                "age_groups": ["25-34", "35-44"],
                "interests": ["technology", "content_creation", "business"]
            },
            "time_range_days": 30,
            "our_performance": {
                "engagement_rate": 0.052,
                "audience_reach": 75000,
                "content_frequency": 4.0,
                "growth_rate": 0.15
            },
            "include_trends": True,
            "include_opportunities": True,
            "detailed_analysis": True
        }
        
        # Process the analysis
        result = await engine.process(test_input)
        
        if result.success:
            print("✓ Competitor analysis completed successfully")
            print(f"  - Processing time: {result.processing_time:.2f} seconds")
            
            # Validate result structure
            data = result.data
            required_keys = [
                'competitor_profiles', 'content_analysis', 'performance_benchmarks',
                'trend_analysis', 'gap_opportunities', 'strategic_recommendations'
            ]
            
            for key in required_keys:
                if key in data:
                    print(f"  ✓ {key}: {len(data[key]) if isinstance(data[key], list) else 'Present'}")
                else:
                    print(f"  ✗ Missing: {key}")
            
            # Display sample insights
            if data.get('strategic_recommendations'):
                print(f"\n  Sample recommendations:")
                for i, rec in enumerate(data['strategic_recommendations'][:3], 1):
                    print(f"    {i}. {rec}")
            
            if data.get('gap_opportunities'):
                print(f"\n  Opportunities identified: {len(data['gap_opportunities'])}")
                for opp in data['gap_opportunities'][:2]:
                    print(f"    - {opp['opportunity_type']}: {opp['potential_roi']}")
            
            return True
            
        else:
            print(f"✗ Competitor analysis failed: {result.error}")
            return False
            
    except Exception as e:
        print(f"✗ Competitor analysis test failed: {e}")
        return False

async def test_performance_benchmarking():
    """Test performance benchmarking functionality"""
    print("\n=== Testing Performance Benchmarking ===")
    
    try:
        engine = CompetitiveIntelligenceEngine()
        
        # Simple benchmarking test
        test_input = {
            "competitors": [
                {
                    "name": "Benchmark Test Competitor",
                    "type": "direct",
                    "platforms": ["youtube"],
                    "platform_data": {
                        "youtube": {
                            "followers": 100000,
                            "engagement_rate": 0.06,
                            "posts_per_week": 3.0
                        }
                    }
                }
            ],
            "analysis_scope": ["performance_metrics"],
            "our_performance": {
                "engagement_rate": 0.04,
                "audience_reach": 50000,
                "content_frequency": 2.0
            },
            "include_trends": False,
            "include_opportunities": False,
            "detailed_analysis": False
        }
        
        result = await engine.process(test_input)
        
        if result.success:
            benchmarks = result.data.get('performance_benchmarks', [])
            print(f"✓ Performance benchmarks generated: {len(benchmarks)}")
            
            for benchmark in benchmarks:
                print(f"  - {benchmark['metric_name']}: "
                      f"Our {benchmark['our_performance']:.3f} vs "
                      f"Competitor Avg {benchmark['competitor_average']:.3f} "
                      f"(Percentile: {benchmark['percentile_rank']:.1%})")
            
            return True
        else:
            print(f"✗ Benchmarking failed: {result.error}")
            return False
            
    except Exception as e:
        print(f"✗ Benchmarking test failed: {e}")
        return False

async def test_trend_analysis():
    """Test trend analysis functionality"""
    print("\n=== Testing Trend Analysis ===")
    
    try:
        engine = CompetitiveIntelligenceEngine()
        
        test_input = {
            "competitors": [
                {
                    "name": "Trending Competitor",
                    "type": "direct",
                    "platforms": ["tiktok", "instagram"],
                    "key_strategies": ["short_video", "viral_content"]
                }
            ],
            "analysis_scope": ["content_strategy"],
            "industry_sector": "entertainment",
            "include_trends": True,
            "include_opportunities": False
        }
        
        result = await engine.process(test_input)
        
        if result.success:
            trends = result.data.get('trend_analysis', [])
            print(f"✓ Trend analysis completed: {len(trends)} trends identified")
            
            for trend in trends:
                print(f"  - {trend['trend_name']}: {trend['trend_direction']} "
                      f"(Strength: {trend['trend_strength']:.1%})")
            
            return True
        else:
            print(f"✗ Trend analysis failed: {result.error}")
            return False
            
    except Exception as e:
        print(f"✗ Trend analysis test failed: {e}")
        return False

async def test_opportunity_discovery():
    """Test opportunity discovery functionality"""
    print("\n=== Testing Opportunity Discovery ===")
    
    try:
        engine = CompetitiveIntelligenceEngine()
        
        test_input = {
            "competitors": [
                {
                    "name": "Limited Competitor",
                    "type": "direct",
                    "platforms": ["youtube"],  # Limited platform presence
                    "content_categories": ["tutorials"]  # Limited content variety
                }
            ],
            "analysis_scope": ["content_strategy", "platform_presence"],
            "include_opportunities": True,
            "include_trends": False
        }
        
        result = await engine.process(test_input)
        
        if result.success:
            opportunities = result.data.get('gap_opportunities', [])
            print(f"✓ Opportunity discovery completed: {len(opportunities)} opportunities")
            
            for opp in opportunities:
                print(f"  - {opp['opportunity_type']}: "
                      f"Priority {opp['priority_score']:.2f}, "
                      f"Competition: {opp['competition_level']}")
            
            return True
        else:
            print(f"✗ Opportunity discovery failed: {result.error}")
            return False
            
    except Exception as e:
        print(f"✗ Opportunity discovery test failed: {e}")
        return False

def test_legacy_compatibility():
    """Test legacy compatibility function"""
    print("\n=== Testing Legacy Compatibility ===")
    
    try:
        # Test legacy function
        legacy_input = {
            "competitors": [
                {
                    "name": "Legacy Test Competitor",
                    "type": "direct",
                    "platforms": ["youtube"]
                }
            ],
            "analysis_scope": ["content_strategy"]
        }
        
        result = analyze_competitive_landscape(legacy_input)
        
        if 'error' not in result:
            print("✓ Legacy function works correctly")
            print(f"  - System ID: {result.get('system_id')}")
            print(f"  - Analysis quality: {result.get('analysis_quality')}")
            return True
        else:
            print(f"✗ Legacy function failed: {result['error']}")
            return False
            
    except Exception as e:
        print(f"✗ Legacy compatibility test failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("Testing System 31: Competitive Intelligence Engine")
    print("=" * 60)
    
    tests = [
        ("System Initialization", test_system_initialization),
        ("Competitor Analysis", test_competitor_analysis),
        ("Performance Benchmarking", test_performance_benchmarking),
        ("Trend Analysis", test_trend_analysis),
        ("Opportunity Discovery", test_opportunity_discovery),
        ("Legacy Compatibility", lambda: test_legacy_compatibility())
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"✗ {test_name} test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} {test_name}")
    
    print(f"\nResult: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! System 31 is ready for integration.")
        return True
    else:
        print(f"❌ {total - passed} tests failed. Please check the implementation.")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)