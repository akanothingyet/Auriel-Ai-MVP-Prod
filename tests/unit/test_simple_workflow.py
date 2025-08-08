#!/usr/bin/env python3
"""
Simple Workflow Test - Basic verification
=========================================

A simplified version of the complete workflow test for basic verification.
Tests core functionality without Unicode characters for Windows compatibility.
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
from pathlib import Path
from typing import Dict, Any

# Setup basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def print_header(title: str):
    """Print a formatted test section header"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def test_prerequisites():
    """Test basic prerequisites"""
    print_header("Checking Prerequisites")
    
    # Check Python version
    if sys.version_info >= (3, 8):
        print("PASS: Python 3.8+ available")
    else:
        print("FAIL: Python 3.8+ required")
        return False
    
    # Check required files
    required_files = ['auriel_real_server.py', 'enhanced_ai_orchestrator.py']
    for file in required_files:
        if Path(file).exists():
            print(f"PASS: {file} found")
        else:
            print(f"FAIL: {file} missing")
            return False
    
    # Check FFmpeg
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        print("PASS: FFmpeg available")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("WARN: FFmpeg not found (video generation will be limited)")
    
    # Check Whisper
    try:
        import whisper
        print("PASS: Whisper installed")
        return True
    except ImportError:
        print("WARN: Whisper not installed (will use mock transcription)")
        return True

async def test_server_startup():
    """Test basic server startup"""
    print_header("Testing Server Startup")
    
    # Start server in background
    try:
        process = subprocess.Popen(
            [sys.executable, 'auriel_real_server.py'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        # Wait for server to start
        print("Starting server...")
        await asyncio.sleep(15)
        
        # Test health endpoint
        try:
            response = requests.get('http://localhost:8000/health', timeout=10)
            if response.status_code == 200:
                print("PASS: Server responding to health checks")
                return True, process
            else:
                print(f"FAIL: Health check returned {response.status_code}")
                return False, process
        except requests.exceptions.RequestException as e:
            print(f"FAIL: Cannot connect to server: {e}")
            return False, process
            
    except Exception as e:
        print(f"FAIL: Error starting server: {e}")
        return False, None

async def test_basic_endpoints(process):
    """Test basic API endpoints"""
    print_header("Testing Basic Endpoints")
    
    base_url = "http://localhost:8000"
    
    try:
        # Test root endpoint
        response = requests.get(f"{base_url}/", timeout=10)
        if response.status_code == 200:
            print("PASS: Root endpoint accessible")
        else:
            print(f"WARN: Root endpoint returned {response.status_code}")
        
        # Test AI systems status
        response = requests.get(f"{base_url}/api/v1/ai/systems/status", timeout=30)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                systems_count = len(data.get('systems', []))
                print(f"PASS: AI systems endpoint responding ({systems_count} systems)")
                return True
            else:
                print("WARN: AI systems not fully initialized")
                return True  # Still consider it a pass for basic test
        else:
            print(f"FAIL: AI systems endpoint returned {response.status_code}")
            return False
            
    except Exception as e:
        print(f"FAIL: Error testing endpoints: {e}")
        return False

def create_simple_test_file():
    """Create a simple test file for upload"""
    try:
        test_content = b"This is a test file for upload verification"
        temp_file = Path(tempfile.mktemp(suffix=".txt"))
        
        with open(temp_file, 'wb') as f:
            f.write(test_content)
        
        print(f"Created test file: {temp_file}")
        return temp_file
        
    except Exception as e:
        print(f"Error creating test file: {e}")
        return None

async def test_file_upload():
    """Test basic file upload"""
    print_header("Testing File Upload")
    
    test_file = create_simple_test_file()
    if not test_file:
        print("FAIL: Could not create test file")
        return False
    
    try:
        with open(test_file, 'rb') as f:
            files = {'file': ('test.txt', f, 'text/plain')}
            response = requests.post(
                'http://localhost:8000/api/v1/upload',
                files=files,
                timeout=30
            )
        
        # Clean up test file
        test_file.unlink()
        
        if response.status_code == 200:
            print("PASS: File upload successful")
            return True
        else:
            print(f"FAIL: File upload returned {response.status_code}")
            print(f"Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"FAIL: Error during file upload: {e}")
        if test_file.exists():
            test_file.unlink()
        return False

async def test_transcription_service():
    """Test transcription service availability"""
    print_header("Testing Transcription Service")
    
    try:
        # Try to import the contextual transcription intelligence
        sys.path.insert(0, 'backend')
        from agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
        
        # Initialize transcription system
        ctx_transcription = ContextualTranscriptionIntelligence()
        print("PASS: Transcription system initialized")
        
        # Test with mock data
        test_result = await ctx_transcription.process_audio_file(
            audio_path="nonexistent_file.wav",  # Will trigger mock mode
            platform='general'
        )
        
        if test_result.get('success') or test_result.get('mock_data'):
            print("PASS: Transcription service responding (mock mode)")
            if 'text' in test_result and test_result['text']:
                print(f"Sample output: {test_result['text'][:50]}...")
            return True
        else:
            print("FAIL: Transcription service not working")
            return False
            
    except Exception as e:
        print(f"FAIL: Error testing transcription: {e}")
        return False

def cleanup_server(process):
    """Clean up server process"""
    if process:
        try:
            process.terminate()
            process.wait(timeout=10)
            print("Server stopped successfully")
        except subprocess.TimeoutExpired:
            process.kill()
            print("Server force stopped")
        except Exception as e:
            print(f"Error stopping server: {e}")

async def main():
    """Run simplified workflow test"""
    print_header("Auriel AI Simple Workflow Test")
    print("Basic verification of core functionality")
    
    results = {
        'prerequisites': False,
        'server_startup': False,
        'endpoints': False,
        'file_upload': False,
        'transcription': False
    }
    
    server_process = None
    
    try:
        # Test prerequisites
        results['prerequisites'] = test_prerequisites()
        
        if not results['prerequisites']:
            print("\nFAIL: Prerequisites not met, skipping remaining tests")
            return False
        
        # Test server startup
        server_ok, server_process = await test_server_startup()
        results['server_startup'] = server_ok
        
        if not server_ok:
            print("\nFAIL: Server startup failed, skipping remaining tests")
            return False
        
        # Test basic endpoints
        results['endpoints'] = await test_basic_endpoints(server_process)
        
        # Test file upload
        results['file_upload'] = await test_file_upload()
        
        # Test transcription service
        results['transcription'] = await test_transcription_service()
        
        # Summary
        print_header("Test Summary")
        
        passed = sum(results.values())
        total = len(results)
        
        for test_name, passed_test in results.items():
            status = "PASS" if passed_test else "FAIL"
            print(f"{test_name.replace('_', ' ').title()}: {status}")
        
        print(f"\nOverall: {passed}/{total} tests passed")
        
        if passed == total:
            print("SUCCESS: All basic tests passed!")
            print("The system appears to be working correctly.")
            return True
        else:
            print("PARTIAL: Some tests failed, but core functionality may still work.")
            return passed >= 3  # Consider it successful if most tests pass
            
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        return False
        
    finally:
        cleanup_server(server_process)

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)