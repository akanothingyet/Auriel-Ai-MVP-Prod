#!/usr/bin/env python3
"""
Server Health Checker
Verify that the Auriel AI server is running and responding
"""

import requests
import time
import json

def check_server_health():
    """Check if the server is running and healthy"""
    
    print("=" * 60)
    print("AURIEL AI SERVER - HEALTH CHECK")
    print("=" * 60)
    
    base_url = "http://localhost:7777"
    
    # Test endpoints
    endpoints = [
        "/health",
        "/api/v1/ai-systems/status",
        "/clips",
        "/"
    ]
    
    for endpoint in endpoints:
        url = f"{base_url}{endpoint}"
        print(f"Testing: {url}")
        
        try:
            response = requests.get(url, timeout=10)
            print(f"  Status: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    print(f"  Response: {json.dumps(data, indent=2)[:200]}...")
                except:
                    print(f"  Response: {response.text[:100]}...")
            else:
                print(f"  Error: {response.text[:100]}")
                
        except requests.exceptions.ConnectionError:
            print(f"  ❌ Connection failed - server not running")
            return False
        except requests.exceptions.Timeout:
            print(f"  ⏰ Request timed out")
        except Exception as e:
            print(f"  ❌ Error: {e}")
        
        print()
    
    print("=" * 60)
    return True

def wait_for_server(max_wait=60):
    """Wait for server to become available"""
    print(f"Waiting for server to start (max {max_wait} seconds)...")
    
    start_time = time.time()
    while time.time() - start_time < max_wait:
        try:
            response = requests.get("http://localhost:7777/health", timeout=2)
            if response.status_code == 200:
                print("✅ Server is responding!")
                return True
        except:
            pass
        
        print(".", end="", flush=True)
        time.sleep(2)
    
    print("\n❌ Server did not respond within timeout")
    return False

if __name__ == "__main__":
    # First try immediate check
    if check_server_health():
        print("✅ Server is healthy and responding!")
    else:
        print("⚠️  Server not responding, waiting...")
        if wait_for_server():
            check_server_health()
        else:
            print("❌ Server health check failed")