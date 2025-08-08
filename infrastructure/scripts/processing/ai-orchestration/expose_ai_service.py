#!/usr/bin/env python3
"""
Expose local AI orchestration service to the internet using ngrok
This allows Supabase cloud functions to reach your local Docker service
"""
import subprocess
import requests
import json
import time
import sys

def install_ngrok():
    """Download and install ngrok if not available"""
    try:
        subprocess.run(['ngrok', '--version'], check=True, capture_output=True)
        print("✅ ngrok is already installed")
        return True
    except:
        print("❌ ngrok not found. Please install ngrok:")
        print("1. Go to https://ngrok.com/download")
        print("2. Download ngrok for Windows")
        print("3. Extract to any folder and add to PATH")
        return False

def start_tunnel():
    """Start ngrok tunnel for port 8001"""
    print("🚀 Starting ngrok tunnel for port 8001...")
    
    # Start ngrok in background
    process = subprocess.Popen([
        'ngrok', 'http', '8001', 
        '--log=stdout'
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Wait a bit for ngrok to start
    time.sleep(3)
    
    # Get the public URL
    try:
        response = requests.get('http://localhost:4040/api/tunnels')
        tunnels = response.json()
        
        if 'tunnels' in tunnels and len(tunnels['tunnels']) > 0:
            public_url = tunnels['tunnels'][0]['public_url']
            print(f"✅ AI service now accessible at: {public_url}")
            print(f"🔗 Use this URL as AI_BRIDGE_URL: {public_url}")
            return public_url, process
        else:
            print("❌ No tunnels found")
            return None, process
    except Exception as e:
        print(f"❌ Error getting tunnel info: {e}")
        return None, process

def test_tunnel(public_url):
    """Test if the tunnel is working"""
    try:
        response = requests.get(f"{public_url}/health", timeout=10)
        if response.status_code == 200:
            print("✅ Tunnel is working! AI service is accessible from internet")
            return True
        else:
            print(f"❌ Tunnel test failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Tunnel test error: {e}")
        return False

def main():
    if not install_ngrok():
        sys.exit(1)
    
    public_url, process = start_tunnel()
    if public_url:
        if test_tunnel(public_url):
            print(f"""
🎉 SUCCESS! Your AI service is now accessible from the cloud!

NEXT STEPS:
1. Update your Supabase edge function with this URL:
   const bridgeUrl = Deno.env.get('AI_BRIDGE_URL') || '{public_url}';

2. Or set AI_BRIDGE_URL environment variable to: {public_url}

3. Keep this script running to maintain the tunnel

Press Ctrl+C to stop the tunnel
""")
            
            try:
                # Keep running
                while True:
                    time.sleep(10)
                    # Test connectivity periodically
                    if not test_tunnel(public_url):
                        print("⚠️  Tunnel may have disconnected")
            except KeyboardInterrupt:
                print("\n🛑 Stopping tunnel...")
                process.terminate()
                sys.exit(0)
        else:
            print("❌ Tunnel setup failed")
            process.terminate()
            sys.exit(1)
    else:
        print("❌ Failed to create tunnel")
        if process:
            process.terminate()
        sys.exit(1)

if __name__ == "__main__":
    main()