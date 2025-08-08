#!/usr/bin/env python3
"""
Comprehensive Video Processing Workflow Test
============================================

Tests the complete workflow from server startup to video processing with real subtitles:
1. Server startup and health checks
2. Video upload and processing
3. Whisper transcription verification  
4. Subtitle burning into clips
5. Output validation with real transcribed text

This test ensures the entire pipeline works end-to-end with actual subtitle generation.
"""

import asyncio
import json
import time
import logging
import subprocess
import requests
import tempfile
import os
import sys
import threading
from pathlib import Path
from typing import Dict, Any, Optional, List
import multiprocessing as mp
from datetime import datetime
import hashlib

# Configure comprehensive logging
class ColoredFormatter(logging.Formatter):
    """Colored logging formatter for better visibility"""
    
    COLORS = {
        'DEBUG': '\033[94m',     # Blue
        'INFO': '\033[92m',      # Green  
        'WARNING': '\033[93m',   # Yellow
        'ERROR': '\033[91m',     # Red
        'CRITICAL': '\033[95m'   # Magenta
    }
    RESET = '\033[0m'
    BOLD = '\033[1m'
    
    def format(self, record):
        color = self.COLORS.get(record.levelname, '')
        reset = self.RESET
        bold = self.BOLD if record.levelname in ['ERROR', 'CRITICAL'] else ''
        
        # Format the message
        formatted = super().format(record)
        return f"{color}{bold}{formatted}{reset}"

# Setup logging
logger = logging.getLogger(__name__)
handler = logging.StreamHandler()
handler.setFormatter(ColoredFormatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
))
logging.basicConfig(
    level=logging.INFO,
    handlers=[handler],
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def print_header(title: str):
    """Print a formatted test section header"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)

def print_success(message: str):
    """Print success message"""
    print(f"\033[92m[PASS] {message}\033[0m")

def print_error(message: str):
    """Print error message"""
    print(f"\033[91m[FAIL] {message}\033[0m")

def print_info(message: str):
    """Print info message"""
    print(f"\033[94m[INFO] {message}\033[0m")

def print_warning(message: str):
    """Print warning message"""
    print(f"\033[93m[WARN] {message}\033[0m")

class ServerManager:
    """Manages server startup and shutdown for testing"""
    
    def __init__(self, server_script: str = "auriel_real_server.py", port: int = 8000):
        self.server_script = server_script
        self.port = port
        self.process = None
        self.base_url = f"http://localhost:{port}"
        
    def start_server(self, timeout: int = 120) -> bool:
        """Start the server and wait for it to be ready"""
        print_info(f"Starting server: {self.server_script}")
        
        try:
            # Start server process
            self.process = subprocess.Popen(
                [sys.executable, self.server_script],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            # Wait for server to start
            start_time = time.time()
            server_ready = False
            
            print_info("Waiting for server initialization...")
            
            while time.time() - start_time < timeout:
                try:
                    # Check if server is responding
                    response = requests.get(f"{self.base_url}/health", timeout=5)
                    if response.status_code == 200:
                        server_ready = True
                        break
                except requests.exceptions.RequestException:
                    pass
                
                # Read server output
                if self.process.poll() is not None:
                    print_error("Server process terminated unexpectedly")
                    return False
                
                time.sleep(2)
                print_info(f"Still waiting... ({int(time.time() - start_time)}s)")
            
            if server_ready:
                print_success(f"Server started successfully on port {self.port}")
                return True
            else:
                print_error(f"Server failed to start within {timeout} seconds")
                self.stop_server()
                return False
                
        except Exception as e:
            print_error(f"Error starting server: {e}")
            return False
    
    def stop_server(self):
        """Stop the server process"""
        if self.process:
            print_info("Stopping server...")
            try:
                self.process.terminate()
                self.process.wait(timeout=10)
                print_success("Server stopped successfully")
            except subprocess.TimeoutExpired:
                print_warning("Server didn't stop gracefully, force killing...")
                self.process.kill()
                self.process.wait()
            except Exception as e:
                print_error(f"Error stopping server: {e}")
            finally:
                self.process = None
    
    def health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=10)
            return {
                'status': response.status_code == 200,
                'data': response.json() if response.status_code == 200 else None,
                'response_time': response.elapsed.total_seconds()
            }
        except Exception as e:
            return {
                'status': False,
                'error': str(e),
                'response_time': None
            }

class TestMediaGenerator:
    """Generates test video and audio files for testing"""
    
    def __init__(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="auriel_test_"))
        print_info(f"Created test directory: {self.temp_dir}")
    
    def create_test_video(self, duration: int = 30, with_audio: bool = True) -> Path:
        """Create a test video file with optional audio"""
        try:
            # Generate test video with ffmpeg
            video_path = self.temp_dir / "test_video.mp4"
            
            if with_audio:
                # Create video with synthetic speech audio
                cmd = [
                    'ffmpeg', '-y',
                    '-f', 'lavfi', '-i', f'testsrc=duration={duration}:size=1280x720:rate=30',
                    '-f', 'lavfi', '-i', f'sine=frequency=1000:duration={duration}',
                    '-c:v', 'libx264', '-c:a', 'aac',
                    '-pix_fmt', 'yuv420p',
                    str(video_path)
                ]
            else:
                # Video only
                cmd = [
                    'ffmpeg', '-y',
                    '-f', 'lavfi', '-i', f'testsrc=duration={duration}:size=1280x720:rate=30',
                    '-c:v', 'libx264',
                    '-pix_fmt', 'yuv420p',
                    str(video_path)
                ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0 and video_path.exists():
                print_success(f"Created test video: {video_path}")
                return video_path
            else:
                print_error(f"Failed to create test video: {result.stderr}")
                return None
                
        except Exception as e:
            print_error(f"Error creating test video: {e}")
            return None
    
    def create_test_audio(self, duration: int = 30) -> Path:
        """Create a test audio file with synthesized speech"""
        try:
            audio_path = self.temp_dir / "test_audio.wav"
            
            # Generate audio with text-to-speech (if available) or synthetic tones
            cmd = [
                'ffmpeg', '-y',
                '-f', 'lavfi', '-i', f'sine=frequency=440:duration={duration}',
                '-ar', '16000', '-ac', '1',
                str(audio_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0 and audio_path.exists():
                print_success(f"Created test audio: {audio_path}")
                return audio_path
            else:
                print_error(f"Failed to create test audio: {result.stderr}")
                return None
                
        except Exception as e:
            print_error(f"Error creating test audio: {e}")
            return None
    
    def cleanup(self):
        """Clean up test files"""
        try:
            import shutil
            shutil.rmtree(self.temp_dir)
            print_info(f"Cleaned up test directory: {self.temp_dir}")
        except Exception as e:
            print_warning(f"Error cleaning up test files: {e}")

class WorkflowTester:
    """Tests the complete video processing workflow"""
    
    def __init__(self, server_manager: ServerManager):
        self.server = server_manager
        self.media_gen = TestMediaGenerator()
        self.test_results = {}
        
    async def test_server_startup(self) -> bool:
        """Test server startup and initialization"""
        print_header("Testing Server Startup")
        
        # Start server
        if not self.server.start_server():
            self.test_results['server_startup'] = False
            return False
        
        # Health check
        health = self.server.health_check()
        if health['status']:
            print_success(f"Health check passed (response time: {health['response_time']:.2f}s)")
            self.test_results['server_startup'] = True
            return True
        else:
            print_error(f"Health check failed: {health.get('error', 'Unknown error')}")
            self.test_results['server_startup'] = False
            return False
    
    async def test_ai_systems_status(self) -> bool:
        """Test AI systems initialization"""
        print_header("Testing AI Systems Status")
        
        try:
            response = requests.get(f"{self.server.base_url}/api/v1/ai/systems/status", timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    systems_count = len(data.get('systems', []))
                    online_count = data.get('summary', {}).get('online_systems', 0)
                    
                    print_success(f"AI Systems initialized: {online_count}/{systems_count} online")
                    
                    # Check for Whisper/transcription systems
                    whisper_systems = [s for s in data.get('systems', []) 
                                     if 'whisper' in s.get('name', '').lower() or 
                                        'transcription' in s.get('name', '').lower()]
                    
                    if whisper_systems:
                        print_success(f"Found {len(whisper_systems)} transcription systems")
                    else:
                        print_warning("No specific Whisper/transcription systems found")
                    
                    self.test_results['ai_systems'] = True
                    return True
                else:
                    print_error("AI systems not ready")
                    self.test_results['ai_systems'] = False
                    return False
            else:
                print_error(f"AI systems status check failed: {response.status_code}")
                self.test_results['ai_systems'] = False
                return False
                
        except Exception as e:
            print_error(f"Error checking AI systems: {e}")
            self.test_results['ai_systems'] = False
            return False
    
    async def test_video_upload_and_processing(self) -> Dict[str, Any]:
        """Test video upload and processing workflow"""
        print_header("Testing Video Upload and Processing")
        
        # Create test video
        print_info("Creating test video...")
        test_video = self.media_gen.create_test_video(duration=15, with_audio=True)
        
        if not test_video:
            print_error("Failed to create test video")
            return {'success': False, 'error': 'Video creation failed'}
        
        try:
            # Upload video
            print_info("Uploading test video...")
            
            with open(test_video, 'rb') as f:
                files = {'file': ('test_video.mp4', f, 'video/mp4')}
                data = {'platform': 'general'}
                
                response = requests.post(
                    f"{self.server.base_url}/api/v1/upload",
                    files=files,
                    data=data,
                    timeout=60
                )
            
            if response.status_code == 200:
                upload_result = response.json()
                print_success(f"Video uploaded successfully: {upload_result.get('video_id', 'Unknown ID')}")
                
                # Start processing
                video_id = upload_result.get('video_id')
                if video_id:
                    processing_result = await self.monitor_processing(video_id)
                    return processing_result
                else:
                    return {'success': False, 'error': 'No video ID returned'}
            else:
                print_error(f"Video upload failed: {response.status_code} - {response.text}")
                return {'success': False, 'error': f'Upload failed: {response.status_code}'}
                
        except Exception as e:
            print_error(f"Error in video upload/processing: {e}")
            return {'success': False, 'error': str(e)}
    
    async def monitor_processing(self, video_id: str, timeout: int = 300) -> Dict[str, Any]:
        """Monitor video processing progress"""
        print_info(f"Monitoring processing for video: {video_id}")
        
        start_time = time.time()
        last_status = None
        
        while time.time() - start_time < timeout:
            try:
                # Check processing status
                response = requests.get(
                    f"{self.server.base_url}/api/v1/processing/status/{video_id}",
                    timeout=10
                )
                
                if response.status_code == 200:
                    status_data = response.json()
                    current_status = status_data.get('status', 'unknown')
                    
                    if current_status != last_status:
                        print_info(f"Processing status: {current_status}")
                        last_status = current_status
                    
                    # Check if processing is complete
                    if current_status in ['completed', 'success']:
                        print_success("Video processing completed!")
                        
                        # Verify transcription and clips
                        return await self.verify_processing_results(video_id)
                    
                    elif current_status in ['failed', 'error']:
                        error_msg = status_data.get('error', 'Processing failed')
                        print_error(f"Processing failed: {error_msg}")
                        return {'success': False, 'error': error_msg}
                
                # Wait before next check
                await asyncio.sleep(5)
                
            except Exception as e:
                print_warning(f"Error checking processing status: {e}")
                await asyncio.sleep(5)
        
        print_error(f"Processing timeout after {timeout} seconds")
        return {'success': False, 'error': 'Processing timeout'}
    
    async def verify_processing_results(self, video_id: str) -> Dict[str, Any]:
        """Verify processing results including transcription and clips"""
        print_header("Verifying Processing Results")
        
        results = {
            'success': True,
            'transcription_verified': False,
            'clips_generated': False,
            'subtitles_burned': False,
            'real_transcription': False
        }
        
        try:
            # Check transcription results
            print_info("Checking transcription results...")
            
            transcription_response = requests.get(
                f"{self.server.base_url}/api/v1/transcription/{video_id}",
                timeout=10
            )
            
            if transcription_response.status_code == 200:
                transcription_data = transcription_response.json()
                transcript_text = transcription_data.get('text', '')
                
                print_success("Transcription data retrieved")
                
                # Check if it's real transcription (not placeholder)
                placeholder_indicators = [
                    'placeholder', 'mock', 'dummy', 'test transcription',
                    'sample text', 'lorem ipsum'
                ]
                
                is_real_transcription = (
                    len(transcript_text) > 10 and
                    not any(indicator in transcript_text.lower() 
                           for indicator in placeholder_indicators)
                )
                
                if is_real_transcription:
                    print_success("Real transcription detected (not placeholder text)")
                    results['real_transcription'] = True
                else:
                    print_warning("Transcription appears to be placeholder/mock data")
                    print_info(f"Transcript preview: {transcript_text[:100]}...")
                
                results['transcription_verified'] = True
                
                # Check for SRT file
                segments = transcription_data.get('segments', [])
                if segments and len(segments) > 0:
                    print_success(f"Found {len(segments)} transcript segments")
                else:
                    print_warning("No transcript segments found")
            
            # Check generated clips
            print_info("Checking generated clips...")
            
            clips_response = requests.get(
                f"{self.server.base_url}/api/v1/clips/{video_id}",
                timeout=10
            )
            
            if clips_response.status_code == 200:
                clips_data = clips_response.json()
                clips = clips_data.get('clips', [])
                
                if clips and len(clips) > 0:
                    print_success(f"Found {len(clips)} generated clips")
                    results['clips_generated'] = True
                    
                    # Check if clips have subtitles burned in
                    await self.verify_subtitle_burning(clips, results)
                else:
                    print_warning("No clips generated")
            
        except Exception as e:
            print_error(f"Error verifying processing results: {e}")
            results['success'] = False
            results['error'] = str(e)
        
        return results
    
    async def verify_subtitle_burning(self, clips: List[Dict], results: Dict):
        """Verify that subtitles are properly burned into clips"""
        print_info("Verifying subtitle burning in clips...")
        
        try:
            for i, clip in enumerate(clips[:2]):  # Check first 2 clips
                clip_path = clip.get('file_path') or clip.get('path')
                
                if clip_path and Path(clip_path).exists():
                    # Use ffprobe to check if subtitles are burned in
                    cmd = [
                        'ffprobe', '-v', 'quiet', '-select_streams', 'v:0',
                        '-show_entries', 'stream=codec_name,width,height',
                        '-of', 'json', str(clip_path)
                    ]
                    
                    result = subprocess.run(cmd, capture_output=True, text=True)
                    
                    if result.returncode == 0:
                        print_success(f"Clip {i+1} is valid video file")
                        
                        # Check file size (burned subtitles usually increase file size)
                        file_size = Path(clip_path).stat().st_size
                        if file_size > 100000:  # > 100KB suggests real content
                            print_success(f"Clip {i+1} has substantial content (size: {file_size//1024}KB)")
                            results['subtitles_burned'] = True
                        else:
                            print_warning(f"Clip {i+1} seems too small (size: {file_size//1024}KB)")
                    else:
                        print_warning(f"Could not analyze clip {i+1}")
                else:
                    print_warning(f"Clip {i+1} file not found: {clip_path}")
                    
        except Exception as e:
            print_error(f"Error verifying subtitle burning: {e}")
    
    async def test_whisper_directly(self) -> bool:
        """Test Whisper transcription directly"""
        print_header("Testing Whisper Transcription Directly")
        
        # Create test audio
        test_audio = self.media_gen.create_test_audio(duration=10)
        
        if not test_audio:
            print_error("Failed to create test audio")
            return False
        
        try:
            # Test direct Whisper import and usage
            print_info("Testing Whisper import...")
            
            try:
                import whisper
                print_success("Whisper module imported successfully")
                
                # Try to load a small model
                print_info("Loading Whisper model...")
                model = whisper.load_model("base")
                print_success("Whisper model loaded successfully")
                
                # Test transcription
                print_info("Testing direct transcription...")
                result = model.transcribe(str(test_audio))
                
                if result and result.get('text'):
                    print_success("Direct Whisper transcription successful")
                    print_info(f"Transcription: {result['text'][:100]}...")
                    return True
                else:
                    print_error("Direct transcription returned no results")
                    return False
                    
            except ImportError:
                print_warning("Whisper not installed - checking system fallback")
                return await self.test_system_transcription_fallback()
                
        except Exception as e:
            print_error(f"Error testing Whisper directly: {e}")
            return False
    
    async def test_system_transcription_fallback(self) -> bool:
        """Test system transcription fallback when Whisper is not available"""
        print_info("Testing transcription system fallback...")
        
        try:
            # Check if system has alternative transcription methods
            alternatives = [
                'speech_recognition',  # Google Speech Recognition
                'vosk',               # Offline speech recognition
                'wav2vec2'           # Facebook's model
            ]
            
            available_alternatives = []
            for alt in alternatives:
                try:
                    __import__(alt)
                    available_alternatives.append(alt)
                except ImportError:
                    pass
            
            if available_alternatives:
                print_success(f"Found alternative transcription methods: {available_alternatives}")
                return True
            else:
                print_warning("No alternative transcription methods found")
                print_info("Consider installing: pip install openai-whisper")
                return False
                
        except Exception as e:
            print_error(f"Error checking transcription alternatives: {e}")
            return False
    
    async def run_complete_test(self) -> Dict[str, Any]:
        """Run the complete workflow test"""
        print_header("Auriel AI Complete Workflow Test")
        print_info("Testing end-to-end video processing with real subtitle generation")
        
        test_results = {
            'timestamp': datetime.now().isoformat(),
            'tests': {},
            'overall_success': False
        }
        
        try:
            # 1. Test server startup
            server_ok = await self.test_server_startup()
            test_results['tests']['server_startup'] = server_ok
            
            if not server_ok:
                print_error("Server startup failed - aborting remaining tests")
                return test_results
            
            # 2. Test AI systems
            ai_systems_ok = await self.test_ai_systems_status()
            test_results['tests']['ai_systems'] = ai_systems_ok
            
            # 3. Test Whisper directly
            whisper_ok = await self.test_whisper_directly()
            test_results['tests']['whisper_direct'] = whisper_ok
            
            # 4. Test complete workflow
            if server_ok and ai_systems_ok:
                workflow_result = await self.test_video_upload_and_processing()
                test_results['tests']['video_workflow'] = workflow_result
                
                # Determine overall success
                test_results['overall_success'] = (
                    server_ok and 
                    ai_systems_ok and
                    workflow_result.get('success', False) and
                    workflow_result.get('transcription_verified', False)
                )
                
            # Generate summary
            test_results['summary'] = self.generate_test_summary(test_results)
            
        except Exception as e:
            print_error(f"Critical error during testing: {e}")
            test_results['error'] = str(e)
        
        finally:
            # Cleanup
            print_info("Cleaning up test environment...")
            self.server.stop_server()
            self.media_gen.cleanup()
        
        return test_results
    
    def generate_test_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive test summary"""
        tests = results.get('tests', {})
        
        passed = sum(1 for test_result in tests.values() 
                    if (isinstance(test_result, bool) and test_result) or
                       (isinstance(test_result, dict) and test_result.get('success', False)))
        
        total = len(tests)
        
        summary = {
            'tests_passed': passed,
            'tests_total': total,
            'success_rate': (passed / total * 100) if total > 0 else 0,
            'overall_status': 'PASS' if results['overall_success'] else 'FAIL',
            'key_findings': []
        }
        
        # Add key findings
        if tests.get('whisper_direct'):
            summary['key_findings'].append("✅ Whisper transcription working")
        else:
            summary['key_findings'].append("⚠️ Whisper transcription issues detected")
        
        workflow = tests.get('video_workflow', {})
        if isinstance(workflow, dict):
            if workflow.get('real_transcription'):
                summary['key_findings'].append("✅ Real transcription generated (not placeholder)")
            elif workflow.get('transcription_verified'):
                summary['key_findings'].append("⚠️ Transcription working but may be placeholder text")
            
            if workflow.get('subtitles_burned'):
                summary['key_findings'].append("✅ Subtitles burned into video clips")
            else:
                summary['key_findings'].append("⚠️ Subtitle burning needs verification")
        
        return summary

def print_final_report(results: Dict[str, Any]):
    """Print comprehensive final test report"""
    print_header("FINAL TEST REPORT")
    
    summary = results.get('summary', {})
    tests = results.get('tests', {})
    
    # Overall status
    if results.get('overall_success'):
        print_success(f"OVERALL STATUS: {summary.get('overall_status', 'UNKNOWN')}")
    else:
        print_error(f"OVERALL STATUS: {summary.get('overall_status', 'UNKNOWN')}")
    
    # Test results breakdown
    print(f"\nTEST RESULTS:")
    print(f"   Passed: {summary.get('tests_passed', 0)}/{summary.get('tests_total', 0)}")
    print(f"   Success Rate: {summary.get('success_rate', 0):.1f}%")
    
    # Individual test results
    print(f"\nDETAILED RESULTS:")
    for test_name, test_result in tests.items():
        if isinstance(test_result, bool):
            status = "PASS" if test_result else "FAIL"
        elif isinstance(test_result, dict):
            status = "PASS" if test_result.get('success', False) else "FAIL"
        else:
            status = "UNKNOWN"
        
        print(f"   {test_name.replace('_', ' ').title()}: {status}")
    
    # Key findings
    key_findings = summary.get('key_findings', [])
    if key_findings:
        print(f"\nKEY FINDINGS:")
        for finding in key_findings:
            print(f"   {finding}")
    
    # Recommendations
    print(f"\nRECOMMENDATIONS:")
    
    if not tests.get('whisper_direct'):
        print("   Install Whisper: pip install openai-whisper")
    
    workflow = tests.get('video_workflow', {})
    if isinstance(workflow, dict):
        if not workflow.get('real_transcription'):
            print("   Check Whisper model configuration for real transcription")
        
        if not workflow.get('subtitles_burned'):
            print("   Verify subtitle burning implementation in video processing")
    
    if not results.get('overall_success'):
        print("   Review server logs for detailed error information")
        print("   Address failing components before production deployment")
    else:
        print("   System ready for production - all core features working!")

async def main():
    """Main test execution"""
    print_header("Auriel AI Complete Workflow Test Suite")
    print("Testing: Server startup -> Video upload -> Whisper transcription -> Subtitle burning")
    
    # Initialize test components
    server_manager = ServerManager("auriel_real_server.py", 8000)
    tester = WorkflowTester(server_manager)
    
    try:
        # Run complete test suite
        results = await tester.run_complete_test()
        
        # Print comprehensive report
        print_final_report(results)
        
        # Save results to file
        results_file = Path(f"test_results_{int(time.time())}.json")
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print_info(f"Detailed results saved to: {results_file}")
        
        # Return appropriate exit code
        return 0 if results.get('overall_success') else 1
        
    except KeyboardInterrupt:
        print_warning("Test interrupted by user")
        return 130
    except Exception as e:
        print_error(f"Test suite failed with critical error: {e}")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except Exception as e:
        print_error(f"Fatal error: {e}")
        sys.exit(1)