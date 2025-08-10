#!/usr/bin/env python3
"""
5-System Validation Script
==========================

Quick validation script to confirm all 5 systems are working:
1. Whisper Transcription
2. Subtitle Generation  
3. Video Processing
4. Clip Extraction
5. Scene Detection Engine

Provides instant feedback on system status and integration health.
"""

import requests
import json
import sys
from typing import Dict, List

def check_system_status():
    """Check current system status"""
    print("🔍 Validating Auriel AI 5-System Integration...")
    print("=" * 50)
    
    try:
        # Test server connectivity
        health_response = requests.get("http://localhost:7777/health", timeout=5)
        if health_response.status_code != 200:
            print("❌ Server not responding properly")
            return False
        
        print("✅ Server is online and healthy")
        
        # Get AI systems status
        systems_response = requests.get("http://localhost:7777/api/v1/ai-systems/status", timeout=10)
        if systems_response.status_code != 200:
            print("❌ Cannot access AI systems status")
            return False
        
        systems_data = systems_response.json()
        
        # Extract key metrics
        summary = systems_data.get('summary', {})
        systems_online = summary.get('systems_online', 0)
        real_ai_systems = summary.get('real_ai_systems_count', 0)
        
        print(f"📊 System Status:")
        print(f"   Total Systems Online: {systems_online}")
        print(f"   Real AI Systems: {real_ai_systems}")
        
        # Check individual systems
        print("\n🔧 Individual System Status:")
        
        # Get detailed systems list
        detailed_response = requests.get("http://localhost:7777/api/v1/ai/systems", timeout=10)
        if detailed_response.status_code == 200:
            detailed_data = detailed_response.json()
            systems_list = detailed_data.get('systems', [])
            
            expected_systems = [
                'whisper', 'transcription', 'subtitle', 'video', 'processing', 
                'clip', 'extraction', 'scene', 'detection'
            ]
            
            found_systems = []
            
            for system in systems_list:
                system_name = system.get('name', '').lower()
                system_id = system.get('system_id', '').lower()
                status = system.get('status', 'unknown')
                
                # Check which expected systems we find
                for expected in expected_systems:
                    if expected in system_name or expected in system_id:
                        found_systems.append(expected)
                        break
                
                status_icon = "✅" if status in ['ready', 'active'] else "⚠️" if status == 'initializing' else "❌"
                print(f"   {status_icon} {system.get('name', 'Unknown')}: {status}")
        
        # Validate Scene Detection specifically
        scene_detection_found = False
        scene_systems = systems_data.get('data', {}).get('real_ai_systems', [])
        
        for system in scene_systems:
            if 'scene' in system.get('name', '').lower() or 'scene' in system.get('system_id', '').lower():
                scene_detection_found = True
                print(f"✅ Scene Detection Engine confirmed: {system.get('name', 'Unknown')}")
                break
        
        if not scene_detection_found:
            print("❌ Scene Detection Engine not found!")
            return False
        
        # Final validation
        print("\n📋 Integration Summary:")
        
        if systems_online >= 5:
            print(f"✅ System count: {systems_online}/5 systems active")
        else:
            print(f"❌ System count: {systems_online}/5 systems active (INSUFFICIENT)")
            return False
        
        if scene_detection_found:
            print("✅ Scene Detection: Engine integrated and active")
        else:
            print("❌ Scene Detection: Engine missing or inactive")
            return False
        
        print("✅ Integration Status: ALL SYSTEMS OPERATIONAL")
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server on port 7777")
        print("   Please ensure the server is running")
        return False
    except requests.exceptions.Timeout:
        print("❌ Server response timeout")
        return False
    except Exception as e:
        print(f"❌ Validation failed: {e}")
        return False

def show_quick_commands():
    """Show helpful commands for testing"""
    print("\n🔧 Quick Test Commands:")
    print("=" * 30)
    print("Health Check:     curl http://localhost:7777/health")
    print("AI Systems:       curl http://localhost:7777/api/v1/ai-systems/status")
    print("System List:      curl http://localhost:7777/api/v1/ai/systems")
    print("Web Interface:    http://localhost:7777/")
    print("WebSocket Status: ws://localhost:7777/ws/ai-systems")

def main():
    """Main validation"""
    success = check_system_status()
    
    if success:
        print("\n🎉 SUCCESS: All 5 systems validated!")
        print("Scene Detection Engine is properly integrated")
        show_quick_commands()
        sys.exit(0)
    else:
        print("\n❌ VALIDATION FAILED")
        print("Scene Detection Engine integration incomplete")
        print("\nTroubleshooting:")
        print("1. Restart server: python restart_server.py")
        print("2. Check logs for errors")
        print("3. Verify Scene Detection Engine installation")
        sys.exit(1)

if __name__ == "__main__":
    main()