#!/usr/bin/env python3
"""
Test Auriel Real Server startup with Scene Detection Engine
"""

import requests
import time
import sys
import subprocess
import threading
from pathlib import Path

def test_server_startup():
    """Test server startup and Scene Detection Engine discovery"""
    server_script = Path(__file__).parent / "infrastructure" / "scripts" / "cross-platform" / "ai" / "auriel_real_server.py"
    
    if not server_script.exists():
        print(f"❌ Server script not found: {server_script}")
        return False
    
    print("🚀 Testing Auriel Real Server startup...")
    print(f"Server script: {server_script}")
    
    # Start server process (will run until we stop it)
    try:
        # Change to the correct directory
        server_dir = server_script.parent
        print(f"Working directory: {server_dir}")
        
        cmd = [sys.executable, str(server_script)]
        print(f"Command: {' '.join(cmd)}")
        
        # Start the server process
        print("\n📡 Starting server process...")
        print("Note: This will run the server for testing. Press Ctrl+C to stop.")
        
        # Use subprocess to run the server
        process = subprocess.Popen(
            cmd,
            cwd=str(server_dir),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        # Monitor output for startup completion
        startup_complete = False
        scene_detection_found = False
        ai_systems_count = 0
        
        print("\n🔍 Monitoring server startup...")
        
        # Read output line by line
        for line in iter(process.stdout.readline, ''):
            print(f"SERVER: {line.strip()}")
            
            # Check for key startup indicators
            if "Scene Detection Engine" in line:
                scene_detection_found = True
                print("🎯 Scene Detection Engine detected in startup logs!")
                
            if "systems active" in line or "AI systems active" in line:
                try:
                    # Extract number of systems
                    import re
                    match = re.search(r'(\d+)', line)
                    if match:
                        ai_systems_count = int(match.group(1))
                        print(f"📊 AI Systems count: {ai_systems_count}")
                except:
                    pass
            
            if "Starting server..." in line or "server started" in line.lower():
                startup_complete = True
                print("✅ Server startup phase complete!")
                break
            
            # Give it some time to start up
            if process.poll() is not None:
                print("❌ Server process terminated unexpectedly")
                return False
        
        # Wait a moment for server to be ready
        print("\n⏳ Waiting for server to be ready...")
        time.sleep(3)
        
        # Test server health endpoint
        try:
            response = requests.get("http://localhost:7777/health", timeout=10)
            print(f"✅ Health check response: {response.status_code}")
            if response.status_code == 200:
                health_data = response.json()
                print(f"   Health data: {health_data}")
        except Exception as e:
            print(f"⚠️ Health check failed: {e}")
        
        # Test AI systems endpoint
        try:
            response = requests.get("http://localhost:7777/api/v1/ai/systems", timeout=10)
            print(f"✅ AI Systems endpoint response: {response.status_code}")
            if response.status_code == 200:
                systems_data = response.json()
                print(f"   Systems found: {len(systems_data.get('systems', {}))}")
                
                # Look for Scene Detection Engine
                systems = systems_data.get('systems', {})
                for system_id, system_info in systems.items():
                    print(f"   - {system_id}: {system_info.get('name', 'Unknown')}")
                    if "scene" in system_id.lower() or "scene" in system_info.get('name', '').lower():
                        print(f"     🎯 Found Scene Detection Engine: {system_id}")
                        scene_detection_found = True
                        
        except Exception as e:
            print(f"⚠️ AI Systems endpoint test failed: {e}")
        
        # Summary
        print(f"\n📋 Startup Test Summary:")
        print(f"   ✓ Server started: {startup_complete}")
        print(f"   ✓ Scene Detection found: {scene_detection_found}")
        print(f"   ✓ AI Systems count: {ai_systems_count}")
        
        # Terminate the process
        print("\n🛑 Terminating server process...")
        process.terminate()
        process.wait()
        
        return startup_complete and scene_detection_found
        
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
        if 'process' in locals():
            process.terminate()
        return False
    except Exception as e:
        print(f"❌ Server test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def quick_dependency_check():
    """Quick check of dependencies before server test"""
    print("🔍 Quick dependency check...")
    
    try:
        # Check scene detection import
        sys.path.insert(0, str(Path(__file__).parent / 'src'))
        from backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine import SceneDetectionEngine
        print("✓ Scene Detection Engine import OK")
        
        # Check orchestrator import
        from ai_core.orchestrator import get_orchestrator
        print("✓ Orchestrator import OK")
        
        # Test orchestrator creation
        orchestrator = get_orchestrator()
        print("✓ Orchestrator creation OK")
        
        return True
        
    except Exception as e:
        print(f"❌ Dependency check failed: {e}")
        return False

if __name__ == "__main__":
    print("Auriel Real Server + Scene Detection Engine Test")
    print("=" * 60)
    
    # Quick dependency check first
    if not quick_dependency_check():
        print("\n❌ Dependencies not ready. Fix issues before server testing.")
        exit(1)
    
    print("\n" + "=" * 60)
    success = test_server_startup()
    
    if success:
        print("\n🎉 SERVER TEST PASSED - Scene Detection Engine is integrated!")
        print("✅ Ready for production testing")
    else:
        print("\n❌ SERVER TEST FAILED - Check logs above for issues")
        print("❌ Scene Detection Engine may not be properly integrated")
        
    print("=" * 60)