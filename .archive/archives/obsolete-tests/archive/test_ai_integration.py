#!/usr/bin/env python3
"""
Test AI Integration
===================

Test the minimal AI orchestrator and server integration
"""

import asyncio
import requests
import time
import json
from pathlib import Path

def test_minimal_orchestrator():
    """Test the minimal AI orchestrator directly"""
    print("🧪 Testing Minimal AI Orchestrator...")
    
    try:
        from minimal_ai_orchestrator import get_minimal_ai_orchestrator
        
        orchestrator = get_minimal_ai_orchestrator()
        
        # Test system status
        system_status = orchestrator.get_system_status()
        print(f"✅ System Status: {len(system_status)} systems available")
        
        # Test health check
        health = orchestrator.health_check()
        print(f"✅ Health Check: {health['health_score']:.1f}% healthy")
        
        return True
        
    except Exception as e:
        print(f"❌ Orchestrator test failed: {e}")
        return False


async def test_video_processing():
    """Test video processing with orchestrator"""
    print("🎬 Testing Video Processing...")
    
    try:
        from minimal_ai_orchestrator import get_minimal_ai_orchestrator
        
        orchestrator = get_minimal_ai_orchestrator()
        
        # Test with a mock video path
        result = await orchestrator.process_video("test_video.mp4", user_id="test_user")
        
        if result["success"]:
            print(f"✅ Video Processing: {result['systems_processed']} systems processed")
            print(f"   Processing time: {result['processing_time']:.2f}s")
            
            # Print summary
            summary = result["summary"]
            if summary.get("recommended_clips"):
                print(f"   Clips found: {len(summary['recommended_clips'])}")
            if summary.get("ai_insights"):
                print(f"   AI insights: {len(summary['ai_insights'])}")
            
            return True
        else:
            print(f"❌ Video processing failed: {result.get('error')}")
            return False
            
    except Exception as e:
        print(f"❌ Video processing test failed: {e}")
        return False


def test_server_endpoints():
    """Test server endpoints (requires server to be running)"""
    print("🌐 Testing Server Endpoints...")
    
    base_url = "http://localhost:8000"
    
    try:
        # Test root endpoint
        response = requests.get(f"{base_url}/")
        if response.status_code == 200:
            print("✅ Root endpoint working")
        else:
            print(f"❌ Root endpoint failed: {response.status_code}")
            return False
        
        # Test health endpoint
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            health_data = response.json()
            print(f"✅ Health endpoint: {health_data['status']}")
        else:
            print(f"❌ Health endpoint failed: {response.status_code}")
            return False
        
        # Test AI systems status
        response = requests.get(f"{base_url}/api/v1/ai/systems/status")
        if response.status_code == 200:
            ai_data = response.json()
            if ai_data.get("success"):
                print(f"✅ AI Systems: {ai_data['available_systems']}/{ai_data['total_systems']} available")
            else:
                print(f"❌ AI Systems status failed: {ai_data.get('error')}")
                return False
        else:
            print(f"❌ AI systems endpoint failed: {response.status_code}")
            return False
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Server not running. Start with: python simple_server.py")
        return False
    except Exception as e:
        print(f"❌ Server test failed: {e}")
        return False


def test_database_managers():
    """Test the database managers module"""
    print("🗄️ Testing Database Managers...")
    
    try:
        from backend.database.managers import (
            video_processing_manager,
            ai_system_manager,
            pattern_manager
        )
        
        print("✅ Database managers imported successfully")
        
        # Test video processing manager
        job_id = asyncio.run(video_processing_manager.create_job(
            video_id="test_video_1",
            user_id="test_user",
            filename="test.mp4"
        ))
        print(f"✅ Created test job: {job_id}")
        
        # Test AI system manager
        asyncio.run(ai_system_manager.register_system(
            system_name="test_system",
            system_type="test",
            config={"test": True}
        ))
        print("✅ Registered test AI system")
        
        return True
        
    except Exception as e:
        print(f"❌ Database managers test failed: {e}")
        return False


def main():
    """Run all tests"""
    print("🚀 Starting AI Integration Tests")
    print("=" * 50)
    
    tests = [
        ("Database Managers", test_database_managers),
        ("Minimal AI Orchestrator", test_minimal_orchestrator),
        ("Video Processing", lambda: asyncio.run(test_video_processing())),
        ("Server Endpoints", test_server_endpoints)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n🧪 {test_name}")
        print("-" * 30)
        
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Print summary
    print("\n" + "=" * 50)
    print("📊 TEST SUMMARY")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status:<8} {test_name}")
        if result:
            passed += 1
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The AI integration is working.")
        print("\n📋 NEXT STEPS:")
        print("1. Start the server: python simple_server.py")
        print("2. Go to: http://localhost:8000/upload")
        print("3. Upload a video file")
        print("4. Click '🤖 Analyze with AI'")
        print("5. Watch 52 AI systems process your video!")
    else:
        print("⚠️ Some tests failed. Check the errors above.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)