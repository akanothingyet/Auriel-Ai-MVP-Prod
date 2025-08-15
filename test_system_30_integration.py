#!/usr/bin/env python3
"""
Integration Test for System 30: Duration Intelligence
====================================================

Tests integration with the Auriel AI server and orchestrator.
"""

import requests
import json
import time
import sys
from pathlib import Path

def test_server_connection():
    """Test if the server is running"""
    try:
        response = requests.get('http://localhost:7777/health', timeout=5)
        if response.status_code == 200:
            print("✅ Server is running and accessible")
            return True
        else:
            print(f"❌ Server responded with status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server at localhost:7777")
        print("   Make sure the server is running: python infrastructure/scripts/cross-platform/ai/auriel_real_server.py")
        return False
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False

def test_system_discovery():
    """Test if System 30 is discovered by the server"""
    try:
        response = requests.get('http://localhost:7777/ai/systems', timeout=10)
        if response.status_code == 200:
            systems_data = response.json()
            systems = systems_data.get('systems', [])
            
            # Look for System 30
            system_30 = None
            for system in systems:
                if system.get('system_id') == '30' or system.get('id') == '30':
                    system_30 = system
                    break
            
            if system_30:
                print("✅ System 30 (Duration Intelligence) discovered by server")
                print(f"   Name: {system_30.get('name', 'Unknown')}")
                print(f"   Version: {system_30.get('version', 'Unknown')}")
                print(f"   Status: {system_30.get('status', 'Unknown')}")
                return True, system_30
            else:
                print("⚠️  System 30 not found in discovered systems")
                print(f"   Found {len(systems)} systems total:")
                for sys in systems[:10]:  # Show first 10 systems
                    print(f"     - System {sys.get('system_id', '?')}: {sys.get('name', 'Unknown')}")
                if len(systems) > 10:
                    print(f"     ... and {len(systems) - 10} more")
                return False, None
        else:
            print(f"❌ Failed to get systems list: HTTP {response.status_code}")
            return False, None
            
    except Exception as e:
        print(f"❌ System discovery test failed: {e}")
        return False, None

def test_system_processing():
    """Test if System 30 can process duration analysis requests"""
    try:
        # Test data for duration analysis
        test_data = {
            "system_id": "30",
            "processing_type": "duration_analysis",
            "input_data": {
                "duration_seconds": 45,
                "content_type": "entertainment",
                "platform": "tiktok",
                "include_platform_comparison": True,
                "detailed_analysis": True
            },
            "metadata": {
                "test_request": True,
                "timestamp": time.time()
            }
        }
        
        # Try to process through the orchestrator
        response = requests.post(
            'http://localhost:7777/ai/process',
            json=test_data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ System 30 processing successful")
            
            if result.get('success'):
                processing_data = result.get('data', {})
                print(f"   Processing time: {result.get('processing_time', 0):.3f}s")
                
                if 'duration_recommendation' in processing_data:
                    rec = processing_data['duration_recommendation']
                    print(f"   Optimal duration: {rec.get('optimal_duration_seconds', 0):.1f}s")
                    print(f"   Confidence score: {rec.get('confidence_score', 0):.2f}")
                
                if 'optimization_suggestions' in processing_data:
                    suggestions = processing_data['optimization_suggestions']
                    print(f"   Generated {len(suggestions)} optimization suggestions")
                    
                return True
            else:
                print(f"❌ Processing failed: {result.get('error', 'Unknown error')}")
                return False
                
        else:
            print(f"❌ Processing request failed: HTTP {response.status_code}")
            if response.text:
                print(f"   Response: {response.text[:200]}...")
            return False
            
    except Exception as e:
        print(f"❌ System processing test failed: {e}")
        return False

def test_system_health():
    """Test System 30 health status"""
    try:
        response = requests.get('http://localhost:7777/ai/systems/30/health', timeout=10)
        
        if response.status_code == 200:
            health_data = response.json()
            print("✅ System 30 health check accessible")
            print(f"   Healthy: {health_data.get('healthy', False)}")
            print(f"   Status: {health_data.get('status', 'Unknown')}")
            return True
        elif response.status_code == 404:
            print("⚠️  System 30 health endpoint not found (system may not be registered yet)")
            return False
        else:
            print(f"⚠️  Health check returned HTTP {response.status_code}")
            return False
            
    except Exception as e:
        print(f"⚠️  System health test failed: {e}")
        return False

def main():
    """Run all integration tests"""
    print("🧪 System 30 Integration Tests")
    print("=" * 50)
    
    tests_passed = 0
    total_tests = 4
    
    # Test 1: Server Connection
    print("\n📋 Test 1: Server Connection")
    if test_server_connection():
        tests_passed += 1
    else:
        print("❌ Cannot proceed without server connection")
        return
    
    # Test 2: System Discovery
    print("\n📋 Test 2: System Discovery")
    discovered, system_info = test_system_discovery()
    if discovered:
        tests_passed += 1
    
    # Test 3: System Health (optional if discovery failed)
    print("\n📋 Test 3: System Health")
    if test_system_health():
        tests_passed += 1
    
    # Test 4: System Processing (only if system was discovered)
    print("\n📋 Test 4: System Processing")
    if discovered:
        if test_system_processing():
            tests_passed += 1
    else:
        print("⚠️  Skipping processing test - system not discovered")
    
    # Results
    print("\n" + "=" * 50)
    print(f"🏁 Integration Test Results: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("🎉 All tests passed! System 30 is fully integrated.")
    elif tests_passed >= 2:
        print("✅ System 30 is partially integrated. Some features may need server restart.")
    else:
        print("⚠️  System 30 integration incomplete. Check server logs and configuration.")
    
    print("\n📝 Next Steps:")
    if not discovered:
        print("   1. Restart the server to trigger system discovery")
        print("   2. Check that system_config.yaml is properly formatted")
        print("   3. Verify the system directory structure is correct")
    else:
        print("   1. System 30 is ready for production use")
        print("   2. Test with real video duration analysis requests")
        print("   3. Monitor performance and optimization suggestions")

if __name__ == "__main__":
    main()