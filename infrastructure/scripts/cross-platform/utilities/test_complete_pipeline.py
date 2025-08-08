#!/usr/bin/env python3
"""
Complete Pipeline Test Script
=============================

This script tests the complete Auriel AI pipeline from upload to clips generation.
It will:
1. Test if the backend server is running on port 7777
2. Upload the Jeff Bezos video to the backend
3. Monitor processing progress
4. Verify clips are generated
5. Test clip retrieval and playback endpoints

Test Video: What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4
"""

import os
import sys
import time
import requests
import json
from pathlib import Path

# Configuration
BACKEND_URL = "http://localhost:7777"
TEST_VIDEO_PATH = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}")
    print(f"🔥 {text}")
    print(f"{'='*80}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠️ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.CYAN}ℹ️ {text}{Colors.END}")

def test_backend_connection():
    """Test if the Auriel AI backend is running and responsive"""
    print_header("Testing Backend Connection")
    
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print_success(f"Backend is running on {BACKEND_URL}")
            print_info(f"Status: {data.get('status', 'unknown')}")
            print_info(f"AI Systems: {data.get('ai_systems', {}).get('total', 0)} total")
            print_info(f"Real AI Systems: {data.get('ai_systems', {}).get('real_ai_systems', 0)}")
            return True
        else:
            print_error(f"Backend returned status code: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to backend server. Make sure it's running on port 7777")
        print_info("Run: python auriel_real_server.py")
        return False
    except Exception as e:
        print_error(f"Error connecting to backend: {e}")
        return False

def check_test_video():
    """Check if the test video file exists"""
    print_header("Checking Test Video")
    
    if not os.path.exists(TEST_VIDEO_PATH):
        print_error(f"Test video not found: {TEST_VIDEO_PATH}")
        print_warning("Please ensure the Jeff Bezos video file is available")
        return False
    
    file_size = os.path.getsize(TEST_VIDEO_PATH)
    file_size_mb = file_size / (1024 * 1024)
    
    print_success(f"Test video found: {os.path.basename(TEST_VIDEO_PATH)}")
    print_info(f"File size: {file_size_mb:.2f} MB")
    return True

def upload_video():
    """Upload the test video to the backend"""
    print_header("Uploading Test Video")
    
    try:
        with open(TEST_VIDEO_PATH, 'rb') as video_file:
            files = {'file': (os.path.basename(TEST_VIDEO_PATH), video_file, 'video/mp4')}
            
            print_info("Uploading video to backend...")
            response = requests.post(f"{BACKEND_URL}/api/upload", files=files, timeout=300)
            
            if response.status_code == 200:
                data = response.json()
                upload_id = data.get('upload_id')
                print_success(f"Upload successful!")
                print_info(f"Upload ID: {upload_id}")
                print_info(f"File size: {data.get('file_size', 0)} bytes")
                print_info(f"Video hash: {data.get('video_hash', 'N/A')}")
                return upload_id
            else:
                print_error(f"Upload failed: {response.status_code}")
                try:
                    error_data = response.json()
                    print_error(f"Error details: {error_data}")
                except:
                    print_error(f"Response: {response.text}")
                return None
    except Exception as e:
        print_error(f"Upload error: {e}")
        return None

def start_ai_analysis(upload_id):
    """Start AI analysis for the uploaded video"""
    print_header("Starting AI Analysis")
    
    try:
        response = requests.post(f"{BACKEND_URL}/api/v1/ai/analyze/{upload_id}", timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            job_id = data.get('job_id')
            print_success(f"AI analysis started!")
            print_info(f"Job ID: {job_id}")
            print_info(f"Systems count: {data.get('systems_count', 0)}")
            print_info(f"Real AI systems: {data.get('real_ai_systems', 0)}")
            print_info(f"Estimated time: {data.get('estimated_time', 'unknown')}")
            return job_id
        else:
            print_error(f"Failed to start AI analysis: {response.status_code}")
            try:
                error_data = response.json()
                print_error(f"Error details: {error_data}")
            except:
                print_error(f"Response: {response.text}")
            return None
    except Exception as e:
        print_error(f"AI analysis error: {e}")
        return None

def monitor_processing(job_id, max_wait_time=300):
    """Monitor the processing progress"""
    print_header("Monitoring AI Processing Progress")
    
    start_time = time.time()
    last_progress = -1
    
    while time.time() - start_time < max_wait_time:
        try:
            response = requests.get(f"{BACKEND_URL}/api/v1/ai/job/{job_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status', 'unknown')
                progress = data.get('progress', 0)
                current_system = data.get('current_system', 'N/A')
                systems_completed = data.get('systems_completed', 0)
                total_systems = data.get('total_systems', 4)
                clips_generated = data.get('clips_generated', 0)
                
                # Only print progress updates if progress changed significantly
                if abs(progress - last_progress) >= 5 or status in ['completed', 'failed']:
                    elapsed = time.time() - start_time
                    print(f"{Colors.PURPLE}🤖 [{progress:.1f}%] {current_system} | {systems_completed}/{total_systems} systems | {clips_generated} clips | {elapsed:.1f}s{Colors.END}")
                    last_progress = progress
                
                if status == 'completed':
                    results = data.get('results', {})
                    print_success("AI processing completed!")
                    print_info(f"Processing time: {results.get('processing_time', 0):.1f} seconds")
                    print_info(f"Systems processed: {results.get('systems_processed', 0)}")
                    print_info(f"Clips generated: {results.get('clips_generated', 0)}")
                    return True, results
                
                elif status == 'failed':
                    error = data.get('error', 'Unknown error')
                    print_error(f"AI processing failed: {error}")
                    return False, None
                
                time.sleep(2)  # Check every 2 seconds
            else:
                print_error(f"Failed to get job status: {response.status_code}")
                time.sleep(5)
        except Exception as e:
            print_error(f"Error monitoring progress: {e}")
            time.sleep(5)
    
    print_warning("Processing monitoring timed out")
    return False, None

def test_clips_retrieval():
    """Test retrieving generated clips"""
    print_header("Testing Clips Retrieval")
    
    try:
        response = requests.get(f"{BACKEND_URL}/api/clips", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            clips = data.get('clips', [])
            total_clips = len(clips)
            
            print_success(f"Retrieved {total_clips} clips")
            
            if total_clips > 0:
                print_info("Clips found:")
                for i, clip in enumerate(clips[:5], 1):  # Show first 5 clips
                    clip_id = clip.get('id', 'N/A')
                    duration = clip.get('duration', 0)
                    score = clip.get('score', 0)
                    clip_type = clip.get('type', 'N/A')
                    print(f"  {i}. {clip_id} - {duration}s - Score: {score:.2f} - Type: {clip_type}")
                
                if total_clips > 5:
                    print_info(f"  ... and {total_clips - 5} more clips")
                
                # Test streaming first clip
                if clips:
                    first_clip = clips[0]
                    clip_id = first_clip.get('id')
                    return test_clip_streaming(clip_id)
            else:
                print_warning("No clips were generated")
                return False
            
            return True
        else:
            print_error(f"Failed to retrieve clips: {response.status_code}")
            try:
                error_data = response.json()
                print_error(f"Error details: {error_data}")
            except:
                print_error(f"Response: {response.text}")
            return False
    except Exception as e:
        print_error(f"Clips retrieval error: {e}")
        return False

def test_clip_streaming(clip_id):
    """Test streaming a specific clip"""
    print_header(f"Testing Clip Streaming: {clip_id}")
    
    try:
        response = requests.head(f"{BACKEND_URL}/api/v1/clip/stream/{clip_id}", timeout=10)
        
        if response.status_code == 200:
            content_type = response.headers.get('content-type', 'unknown')
            content_length = response.headers.get('content-length', 0)
            print_success(f"Clip streaming endpoint is working")
            print_info(f"Content type: {content_type}")
            print_info(f"Content length: {content_length} bytes")
            return True
        else:
            print_error(f"Clip streaming failed: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Clip streaming error: {e}")
        return False

def test_ai_systems_status():
    """Test AI systems status endpoint"""
    print_header("Testing AI Systems Status")
    
    try:
        response = requests.get(f"{BACKEND_URL}/api/v1/ai-systems/status", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            overall = data.get('overall_status', {})
            enhanced = data.get('enhanced_ai_status', {})
            
            print_success("AI systems status retrieved")
            print_info(f"Total systems: {overall.get('total_systems', 0)}")
            print_info(f"Systems online: {overall.get('systems_online', 0)}")
            print_info(f"Real AI systems: {enhanced.get('real_ai_systems_count', 0)}")
            print_info(f"Real AI coverage: {enhanced.get('real_ai_coverage_percentage', 0):.1f}%")
            return True
        else:
            print_error(f"Failed to get AI systems status: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"AI systems status error: {e}")
        return False

def run_complete_test():
    """Run the complete pipeline test"""
    print_header("AURIEL AI COMPLETE PIPELINE TEST")
    
    # Test results tracking
    tests = []
    
    # 1. Test backend connection
    backend_ok = test_backend_connection()
    tests.append(("Backend Connection", backend_ok))
    if not backend_ok:
        print_error("Cannot proceed without backend connection")
        return False
    
    # 2. Check test video
    video_ok = check_test_video()
    tests.append(("Test Video Available", video_ok))
    if not video_ok:
        print_error("Cannot proceed without test video")
        return False
    
    # 3. Test AI systems status
    ai_status_ok = test_ai_systems_status()
    tests.append(("AI Systems Status", ai_status_ok))
    
    # 4. Upload video
    upload_id = upload_video()
    upload_ok = upload_id is not None
    tests.append(("Video Upload", upload_ok))
    if not upload_ok:
        print_error("Cannot proceed without successful upload")
        return False
    
    # 5. Start AI analysis
    job_id = start_ai_analysis(upload_id)
    analysis_ok = job_id is not None
    tests.append(("AI Analysis Start", analysis_ok))
    if not analysis_ok:
        print_warning("AI analysis failed to start, testing clips retrieval anyway")
    
    # 6. Monitor processing
    if job_id:
        processing_ok, results = monitor_processing(job_id)
        tests.append(("AI Processing", processing_ok))
    else:
        processing_ok = False
        tests.append(("AI Processing", False))
    
    # 7. Test clips retrieval
    clips_ok = test_clips_retrieval()
    tests.append(("Clips Retrieval", clips_ok))
    
    # Print final summary
    print_header("TEST RESULTS SUMMARY")
    
    passed = 0
    total = len(tests)
    
    for test_name, result in tests:
        if result:
            print_success(f"{test_name}")
            passed += 1
        else:
            print_error(f"{test_name}")
    
    print(f"\n{Colors.BOLD}Overall Result: {passed}/{total} tests passed{Colors.END}")
    
    if passed == total:
        print_success("🎉 ALL TESTS PASSED! The Auriel AI pipeline is working correctly!")
    elif passed >= total - 1:
        print_warning("⚠️ Most tests passed with minor issues")
    else:
        print_error("❌ Multiple tests failed. Please check the system configuration")
    
    return passed == total

if __name__ == "__main__":
    try:
        success = run_complete_test()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print_warning("\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        sys.exit(1)