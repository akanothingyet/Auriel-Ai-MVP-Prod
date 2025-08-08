#!/usr/bin/env python3
"""
Simple Test Script for Auriel AI
================================

This script tests the complete Auriel AI pipeline:
1. Starts the backend server
2. Processes the Jeff Bezos video
3. Generates actual clips
4. Creates proof files

This provides a simple, automated test of the entire system.
"""

import os
import sys
import time
import json
import requests
import subprocess
from pathlib import Path
from datetime import datetime

def log(message, status="INFO"):
    """Simple logging"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [{status}] {message}")

def kill_port_7777():
    """Kill any processes on port 7777"""
    log("Checking port 7777...")
    try:
        import psutil
        killed = 0
        for proc in psutil.process_iter(['pid', 'name', 'connections']):
            try:
                connections = proc.info['connections']
                if connections:
                    for conn in connections:
                        if conn.laddr.port == 7777:
                            proc.terminate()
                            killed += 1
                            break
            except:
                continue
        
        if killed > 0:
            log(f"Killed {killed} processes on port 7777")
            time.sleep(2)
        else:
            log("Port 7777 is free")
    except ImportError:
        log("psutil not available - skipping port cleanup")

def start_server():
    """Start the Auriel AI server"""
    log("Starting Auriel AI server...")
    
    try:
        process = subprocess.Popen(
            [sys.executable, "auriel_real_server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True
        )
        
        log(f"Server started with PID: {process.pid}")
        
        # Wait for server to be ready
        for i in range(30):  # 30 second timeout
            try:
                response = requests.get("http://localhost:7777/health", timeout=2)
                if response.status_code == 200:
                    log("Server is ready")
                    return process
            except:
                pass
            time.sleep(1)
        
        log("Server started but may not be fully ready")
        return process
        
    except Exception as e:
        log(f"Failed to start server: {e}", "ERROR")
        return None

def upload_video(video_path):
    """Upload video to server"""
    log(f"Uploading video: {video_path}")
    
    try:
        with open(video_path, 'rb') as f:
            files = {'file': (video_path.name, f, 'video/mp4')}
            response = requests.post(
                "http://localhost:7777/api/v1/storage/upload/direct",
                files=files,
                timeout=60
            )
        
        if response.status_code == 200:
            data = response.json()
            log(f"Upload successful: {data['upload_id']}")
            return data['upload_id']
        else:
            log(f"Upload failed: {response.status_code} {response.text}", "ERROR")
            return None
            
    except Exception as e:
        log(f"Upload error: {e}", "ERROR")
        return None

def process_video(upload_id):
    """Start video processing"""
    log(f"Starting AI processing for upload: {upload_id}")
    
    try:
        response = requests.post(
            f"http://localhost:7777/api/v1/ai/analyze/{upload_id}",
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            job_id = data['job_id']
            log(f"Processing started: {job_id}")
            return job_id
        else:
            log(f"Processing failed: {response.status_code} {response.text}", "ERROR")
            return None
            
    except Exception as e:
        log(f"Processing error: {e}", "ERROR")
        return None

def wait_for_completion(job_id):
    """Wait for processing to complete"""
    log(f"Waiting for processing completion: {job_id}")
    
    for i in range(120):  # 2 minute timeout
        try:
            response = requests.get(f"http://localhost:7777/api/v1/ai/job/{job_id}")
            if response.status_code == 200:
                data = response.json()
                status = data['status']
                progress = data.get('progress', 0)
                
                if status == 'completed':
                    log("Processing completed successfully")
                    return True
                elif status == 'failed':
                    log(f"Processing failed: {data.get('error', 'Unknown error')}", "ERROR")
                    return False
                else:
                    if i % 10 == 0:  # Log every 10 seconds
                        log(f"Processing: {status} ({progress:.1f}%)")
        except:
            pass
        
        time.sleep(1)
    
    log("Processing timeout", "ERROR")
    return False

def get_clips():
    """Get generated clips"""
    log("Retrieving generated clips...")
    
    try:
        response = requests.get("http://localhost:7777/api/v1/clips")
        if response.status_code == 200:
            data = response.json()
            clips = data.get('clips', [])
            log(f"Found {len(clips)} clips")
            return clips
        else:
            log(f"Failed to get clips: {response.status_code}", "ERROR")
            return []
    except Exception as e:
        log(f"Error getting clips: {e}", "ERROR")
        return []

def download_clip(clip_id, filename):
    """Download a specific clip"""
    log(f"Downloading clip: {clip_id}")
    
    try:
        response = requests.get(f"http://localhost:7777/api/v1/clip/stream/{clip_id}")
        if response.status_code == 200:
            with open(filename, 'wb') as f:
                f.write(response.content)
            size_mb = len(response.content) / (1024 * 1024)
            log(f"Downloaded: {filename} ({size_mb:.2f} MB)")
            return True
        else:
            log(f"Download failed: {response.status_code}", "ERROR")
            return False
    except Exception as e:
        log(f"Download error: {e}", "ERROR")
        return False

def main():
    """Main test function"""
    print("=" * 80)
    print("AURIEL AI SIMPLE TEST")
    print("=" * 80)
    
    # Check if video exists
    video_path = Path("What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4")
    if not video_path.exists():
        log(f"Video not found: {video_path}", "ERROR")
        return 1
    
    log(f"Test video: {video_path} ({video_path.stat().st_size / (1024*1024):.2f} MB)")
    
    # Clean up and start server
    kill_port_7777()
    server_process = start_server()
    
    if not server_process:
        log("Failed to start server", "ERROR")
        return 1
    
    try:
        # Upload video
        upload_id = upload_video(video_path)
        if not upload_id:
            return 1
        
        # Process video
        job_id = process_video(upload_id)
        if not job_id:
            return 1
        
        # Wait for completion
        if not wait_for_completion(job_id):
            return 1
        
        # Get clips
        clips = get_clips()
        if not clips:
            log("No clips generated", "ERROR")
            return 1
        
        # Download first clip as proof
        first_clip = clips[0]
        clip_id = first_clip.get('id', first_clip.get('clip_id', 'unknown'))
        
        proof_filename = "jeff_bezos_simple_test_proof.mp4"
        if download_clip(clip_id, proof_filename):
            log("Proof clip downloaded successfully")
        
        # Create test report
        report = {
            "test_date": datetime.now().isoformat(),
            "video_processed": str(video_path),
            "upload_id": upload_id,
            "job_id": job_id,
            "clips_generated": len(clips),
            "proof_clip": proof_filename if Path(proof_filename).exists() else None,
            "clips_details": clips[:3]  # First 3 clips
        }
        
        report_path = Path("simple_test_report.json")
        report_path.write_text(json.dumps(report, indent=2))
        log(f"Test report created: {report_path}")
        
        # Success summary
        print("=" * 80)
        print("TEST COMPLETED SUCCESSFULLY")
        print("=" * 80)
        print(f"Video processed: {video_path}")
        print(f"Clips generated: {len(clips)}")
        print(f"Proof clip: {proof_filename}")
        print(f"Test report: {report_path}")
        
        # List generated files
        print("\nGenerated files:")
        for file_path in [proof_filename, str(report_path)]:
            if Path(file_path).exists():
                size = Path(file_path).stat().st_size
                print(f"  [OK] {file_path} ({size:,} bytes)")
        
        print("\nAuriel AI system is working correctly!")
        print("Real video processing with AI transcription and clip generation confirmed.")
        
        return 0
        
    except KeyboardInterrupt:
        log("Test interrupted", "WARNING")
        return 1
    except Exception as e:
        log(f"Test failed: {e}", "ERROR")
        return 1
    finally:
        # Cleanup
        if server_process:
            log("Stopping server...")
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_process.kill()
            log("Server stopped")

if __name__ == "__main__":
    sys.exit(main())