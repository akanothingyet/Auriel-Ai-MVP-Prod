#!/usr/bin/env python3
"""
Complete Iowa Bar Video Processing Orchestration
Coordinates all agents: devops-engineer, test-qa-specialist, fullstack-developer
"""

import subprocess
import sys
import os
import time
import threading
import requests
from pathlib import Path

class AurielOrchestrator:
    def __init__(self):
        self.project_dir = Path(__file__).parent
        self.server_process = None
        self.server_ready = False
        
    def start_server_background(self):
        """Start server in background thread"""
        print("🚀 Starting Auriel AI Server in background...")
        
        def run_server():
            try:
                os.chdir(self.project_dir)
                server_path = "infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py"
                
                self.server_process = subprocess.Popen([
                    sys.executable, server_path
                ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                
                # Monitor server output
                while self.server_process.poll() is None:
                    output = self.server_process.stdout.readline()
                    if output:
                        print(f"[SERVER] {output.strip()}")
                        
                        # Check for server ready indicators
                        if "Application startup complete" in output or "Uvicorn running" in output:
                            self.server_ready = True
                            
            except Exception as e:
                print(f"❌ Server error: {e}")
        
        server_thread = threading.Thread(target=run_server, daemon=True)
        server_thread.start()
        
        # Wait for server to be ready
        print("⏳ Waiting for server to initialize...")
        max_wait = 60
        waited = 0
        
        while waited < max_wait and not self.server_ready:
            try:
                response = requests.get("http://localhost:7777/health", timeout=2)
                if response.status_code == 200:
                    self.server_ready = True
                    print("✅ Server is ready!")
                    break
            except:
                pass
            
            time.sleep(2)
            waited += 2
            print(f"⏳ Waiting... ({waited}s)")
        
        return self.server_ready
    
    def run_health_check(self):
        """Run server health check"""
        print("\n🔍 Running server health check...")
        try:
            result = subprocess.run([
                sys.executable, "check_server_health.py"
            ], cwd=self.project_dir, capture_output=True, text=True)
            
            print(result.stdout)
            if result.stderr:
                print("Errors:", result.stderr)
                
            return result.returncode == 0
        except Exception as e:
            print(f"❌ Health check error: {e}")
            return False
    
    def process_video(self):
        """Run Iowa Bar video processing"""
        print("\n🎥 Starting Iowa Bar video processing...")
        try:
            result = subprocess.run([
                sys.executable, "upload_iowa_bar_video.py"
            ], cwd=self.project_dir, capture_output=True, text=True)
            
            print(result.stdout)
            if result.stderr:
                print("Errors:", result.stderr)
                
            return result.returncode == 0
        except Exception as e:
            print(f"❌ Video processing error: {e}")
            return False
    
    def cleanup(self):
        """Clean up resources"""
        if self.server_process and self.server_process.poll() is None:
            print("🛑 Stopping server...")
            self.server_process.terminate()
            time.sleep(2)
            if self.server_process.poll() is None:
                self.server_process.kill()
    
    def orchestrate(self):
        """Run complete orchestration"""
        print("=" * 70)
        print("AURIEL AI - IOWA BAR VIDEO PROCESSING ORCHESTRATION")
        print("=" * 70)
        print("Phase 1: Server Startup (devops-engineer)")
        print("Phase 2: Health Verification (devops-engineer)")  
        print("Phase 3: Video Processing (test-qa-specialist)")
        print("Phase 4: Clip Retrieval (fullstack-developer)")
        print("=" * 70)
        
        try:
            # Phase 1: Start server
            if not self.start_server_background():
                print("❌ Server startup failed")
                return False
            
            # Phase 2: Health check
            if not self.run_health_check():
                print("❌ Server health check failed")
                return False
            
            # Phase 3: Process video
            if not self.process_video():
                print("❌ Video processing failed")
                return False
            
            print("\n" + "=" * 70)
            print("🎉 ORCHESTRATION COMPLETED SUCCESSFULLY!")
            print("=" * 70)
            print("✅ Server started and healthy")
            print("✅ Iowa Bar video processed")
            print("✅ Clips generated and saved to target directory")
            print("=" * 70)
            
            return True
            
        except KeyboardInterrupt:
            print("\n⏹️  Orchestration interrupted by user")
            return False
        except Exception as e:
            print(f"\n❌ Orchestration error: {e}")
            return False
        finally:
            self.cleanup()

if __name__ == "__main__":
    orchestrator = AurielOrchestrator()
    success = orchestrator.orchestrate()
    
    if not success:
        sys.exit(1)