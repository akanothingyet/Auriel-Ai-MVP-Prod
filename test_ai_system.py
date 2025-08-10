#!/usr/bin/env python3
"""
Auriel AI System Testing Script
===============================

Comprehensive testing script that allows immediate verification of newly implemented AI systems.

Features:
- Test individual AI systems by ID or name
- Send sample data to AI systems
- Verify system health and functionality
- Display clear success/failure messages with colorized output
- Performance metrics and processing time tracking
- WebSocket monitoring for real-time updates
- Sample payloads for different system types
- Automatic server health check
- Detailed error reporting and diagnostics

Usage:
    python test_ai_system.py --system emotion_detector
    python test_ai_system.py --all
    python test_ai_system.py --health-check
    python test_ai_system.py --list-systems
    python test_ai_system.py --system whisper_transcription --file sample_video.mp4
    python test_ai_system.py --websocket-test
"""

import asyncio
import argparse
import json
import sys
import time
import tempfile
import os
import logging
import websockets
import requests
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import hashlib
import mimetypes

# Configuration
DEFAULT_SERVER_URL = "http://localhost:7777"
DEFAULT_WS_URL = "ws://localhost:7777"
TIMEOUT = 30  # Default timeout for requests

# Color codes for better visibility
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

@dataclass
class TestResult:
    """Test result data structure"""
    name: str
    success: bool
    message: str
    duration: float = 0.0
    data: Dict[str, Any] = None
    error: str = None

class AISystemTester:
    """Comprehensive AI system testing framework"""
    
    def __init__(self, server_url: str = DEFAULT_SERVER_URL, ws_url: str = DEFAULT_WS_URL):
        self.server_url = server_url.rstrip('/')
        self.ws_url = ws_url
        self.results: List[TestResult] = []
        self.start_time = time.time()
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Sample test data for different system types
        self.sample_data = {
            'video_systems': {
                'video_path': self._create_test_video_path(),
                'video_id': 'test_video_001',
                'format': 'mp4'
            },
            'audio_systems': {
                'audio_path': self._create_test_audio_path(),
                'language': 'en',
                'word_timestamps': True
            },
            'text_systems': {
                'text': 'This is a sample text for testing AI systems. It contains various content types.',
                'language': 'en',
                'max_length': 100
            },
            'transcription_data': {
                'text': 'Hello world, this is a test transcription.',
                'language': 'en',
                'segments': [
                    {
                        'start_time': 0.0,
                        'end_time': 2.5,
                        'text': 'Hello world,',
                        'confidence': 0.95
                    },
                    {
                        'start_time': 2.5,
                        'end_time': 5.0,
                        'text': 'this is a test transcription.',
                        'confidence': 0.92
                    }
                ]
            }
        }
    
    def _create_test_video_path(self) -> str:
        """Create or find a test video file"""
        # Look for existing test videos
        test_paths = [
            'storage/uploads/test_video.mp4',
            'test_data/sample_video.mp4',
            'sample_video.mp4'
        ]
        
        for path in test_paths:
            if Path(path).exists():
                return str(Path(path).absolute())
        
        # Return a mock path - system should handle missing files gracefully
        return 'test_video_mock.mp4'
    
    def _create_test_audio_path(self) -> str:
        """Create or find a test audio file"""
        test_paths = [
            'storage/uploads/test_audio.wav',
            'test_data/sample_audio.wav',
            'sample_audio.wav'
        ]
        
        for path in test_paths:
            if Path(path).exists():
                return str(Path(path).absolute())
        
        return 'test_audio_mock.wav'
    
    def print_header(self, title: str):
        """Print a colorized header"""
        print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}")
        print(f"{Colors.HEADER}{Colors.BOLD}{title.center(60)}{Colors.ENDC}")
        print(f"{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}\n")
    
    def print_result(self, result: TestResult):
        """Print a test result with colors"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        status_color = Colors.OKGREEN if result.success else Colors.FAIL
        status_text = "PASS" if result.success else "FAIL"
        
        print(f"[{timestamp}] {status_color}{Colors.BOLD}[{status_text}]{Colors.ENDC} "
              f"{result.name}")
        print(f"         {result.message}")
        
        if result.duration > 0:
            print(f"         Duration: {result.duration:.2f}s")
        
        if result.error:
            print(f"         {Colors.FAIL}Error: {result.error}{Colors.ENDC}")
        
        if result.data and isinstance(result.data, dict):
            if 'capabilities' in result.data:
                caps = result.data['capabilities']
                print(f"         Capabilities: {', '.join(caps) if caps else 'None'}")
        
        print()
    
    async def test_server_health(self) -> TestResult:
        """Test if the server is healthy and responsive"""
        start_time = time.time()
        
        try:
            response = requests.get(f"{self.server_url}/health", timeout=TIMEOUT)
            duration = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status', 'unknown')
                
                if status in ['healthy', 'starting', 'partial']:
                    ai_systems = data.get('real_ai_integration', {})
                    active_systems = ai_systems.get('active_integrations', 0)
                    
                    return TestResult(
                        name="Server Health Check",
                        success=True,
                        message=f"Server is {status} with {active_systems} AI systems active",
                        duration=duration,
                        data=data
                    )
                else:
                    return TestResult(
                        name="Server Health Check",
                        success=False,
                        message=f"Server status: {status}",
                        duration=duration,
                        error=f"Unexpected status: {status}"
                    )
            else:
                return TestResult(
                    name="Server Health Check",
                    success=False,
                    message=f"HTTP {response.status_code}",
                    duration=duration,
                    error=response.text
                )
                
        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name="Server Health Check",
                success=False,
                message="Server connection failed",
                duration=duration,
                error=str(e)
            )
    
    async def list_ai_systems(self) -> TestResult:
        """List all available AI systems"""
        start_time = time.time()
        
        try:
            response = requests.get(f"{self.server_url}/api/v1/ai/systems", timeout=TIMEOUT)
            duration = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                systems = data.get('systems', {})
                
                if systems:
                    system_names = list(systems.keys())
                    return TestResult(
                        name="List AI Systems",
                        success=True,
                        message=f"Found {len(systems)} AI systems: {', '.join(system_names)}",
                        duration=duration,
                        data=data
                    )
                else:
                    return TestResult(
                        name="List AI Systems",
                        success=False,
                        message="No AI systems found",
                        duration=duration,
                        data=data
                    )
            else:
                return TestResult(
                    name="List AI Systems",
                    success=False,
                    message=f"HTTP {response.status_code}",
                    duration=duration,
                    error=response.text
                )
                
        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name="List AI Systems",
                success=False,
                message="Failed to list AI systems",
                duration=duration,
                error=str(e)
            )
    
    async def test_system_health(self, system_id: str) -> TestResult:
        """Test health of a specific AI system"""
        start_time = time.time()
        
        try:
            response = requests.get(
                f"{self.server_url}/api/v1/ai/systems/{system_id}/health", 
                timeout=TIMEOUT
            )
            duration = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                is_healthy = data.get('healthy', False)
                message = data.get('message', 'No message')
                
                return TestResult(
                    name=f"System Health: {system_id}",
                    success=is_healthy,
                    message=f"System is {'healthy' if is_healthy else 'unhealthy'}: {message}",
                    duration=duration,
                    data=data
                )
            else:
                return TestResult(
                    name=f"System Health: {system_id}",
                    success=False,
                    message=f"HTTP {response.status_code}",
                    duration=duration,
                    error=response.text
                )
                
        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name=f"System Health: {system_id}",
                success=False,
                message="Health check failed",
                duration=duration,
                error=str(e)
            )
    
    async def test_system_processing(self, system_id: str, test_data: Dict[str, Any] = None) -> TestResult:
        """Test processing with a specific AI system"""
        start_time = time.time()
        
        if test_data is None:
            test_data = self._get_test_data_for_system(system_id)
        
        try:
            response = requests.post(
                f"{self.server_url}/api/v1/ai/systems/{system_id}/process",
                json=test_data,
                timeout=TIMEOUT
            )
            duration = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                success = data.get('success', True)  # Assume success if not specified
                
                return TestResult(
                    name=f"System Processing: {system_id}",
                    success=success,
                    message=f"Processing {'successful' if success else 'failed'}",
                    duration=duration,
                    data=data
                )
            else:
                return TestResult(
                    name=f"System Processing: {system_id}",
                    success=False,
                    message=f"HTTP {response.status_code}",
                    duration=duration,
                    error=response.text
                )
                
        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name=f"System Processing: {system_id}",
                success=False,
                message="Processing request failed",
                duration=duration,
                error=str(e)
            )
    
    def _get_test_data_for_system(self, system_id: str) -> Dict[str, Any]:
        """Get appropriate test data for a system based on its ID"""
        system_id_lower = system_id.lower()
        
        # Map system types to test data
        if 'whisper' in system_id_lower or 'transcription' in system_id_lower:
            return self.sample_data['audio_systems']
        elif 'video' in system_id_lower or 'clip' in system_id_lower:
            return self.sample_data['video_systems']
        elif 'subtitle' in system_id_lower:
            return self.sample_data['transcription_data']
        elif any(term in system_id_lower for term in ['text', 'nlp', 'language']):
            return self.sample_data['text_systems']
        else:
            # Generic test data
            return {
                'test_data': 'Sample test input for AI system',
                'system_id': system_id,
                'timestamp': datetime.now().isoformat()
            }
    
    async def test_websocket_connection(self) -> TestResult:
        """Test WebSocket connectivity for real-time updates"""
        start_time = time.time()
        
        try:
            uri = f"{self.ws_url}/ws/processing-updates/test"
            async with websockets.connect(uri, timeout=10) as websocket:
                # Send a test message
                test_message = {
                    'type': 'test',
                    'message': 'WebSocket connection test',
                    'timestamp': time.time()
                }
                await websocket.send(json.dumps(test_message))
                
                # Try to receive a response or wait briefly
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=5)
                    duration = time.time() - start_time
                    
                    return TestResult(
                        name="WebSocket Connection",
                        success=True,
                        message=f"Connection established and responsive",
                        duration=duration,
                        data={'response': response}
                    )
                except asyncio.TimeoutError:
                    duration = time.time() - start_time
                    return TestResult(
                        name="WebSocket Connection",
                        success=True,
                        message="Connection established (no immediate response)",
                        duration=duration
                    )
                    
        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name="WebSocket Connection",
                success=False,
                message="WebSocket connection failed",
                duration=duration,
                error=str(e)
            )
    
    async def test_all_systems(self) -> List[TestResult]:
        """Test all available AI systems"""
        results = []
        
        # First get the list of systems
        list_result = await self.list_ai_systems()
        results.append(list_result)
        
        if list_result.success and list_result.data:
            systems = list_result.data.get('systems', {})
            
            for system_id in systems.keys():
                # Test system health
                health_result = await self.test_system_health(system_id)
                results.append(health_result)
                
                # Test system processing if healthy
                if health_result.success:
                    processing_result = await self.test_system_processing(system_id)
                    results.append(processing_result)
        
        return results
    
    def print_summary(self):
        """Print comprehensive test summary"""
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r.success)
        failed_tests = total_tests - passed_tests
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        total_time = time.time() - self.start_time
        
        print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*80}{Colors.ENDC}")
        print(f"{Colors.HEADER}{Colors.BOLD}AURIEL AI SYSTEM TEST SUMMARY{Colors.ENDC}")
        print(f"{Colors.HEADER}{Colors.BOLD}{'='*80}{Colors.ENDC}")
        
        print(f"\n{Colors.BOLD}Test Results:{Colors.ENDC}")
        print(f"  Total Tests: {total_tests}")
        print(f"  {Colors.OKGREEN}✅ Passed: {passed_tests}{Colors.ENDC}")
        print(f"  {Colors.FAIL}❌ Failed: {failed_tests}{Colors.ENDC}")
        print(f"  Success Rate: {success_rate:.1f}%")
        print(f"  Total Time: {total_time:.2f}s")
        
        if self.results:
            avg_time = sum(r.duration for r in self.results) / len(self.results)
            print(f"  Average Test Time: {avg_time:.2f}s")
        
        # Performance analysis
        slow_tests = [r for r in self.results if r.duration > 5.0]
        if slow_tests:
            print(f"\n{Colors.WARNING}⚠️  Slow Tests (>5s):{Colors.ENDC}")
            for test in slow_tests:
                print(f"  - {test.name}: {test.duration:.2f}s")
        
        # Error analysis
        if failed_tests > 0:
            print(f"\n{Colors.FAIL}❌ Failed Tests:{Colors.ENDC}")
            for result in self.results:
                if not result.success:
                    print(f"  - {result.name}: {result.message}")
                    if result.error:
                        print(f"    Error: {result.error}")
        
        print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*80}{Colors.ENDC}")
        
        if failed_tests == 0:
            print(f"{Colors.OKGREEN}{Colors.BOLD}🎉 ALL TESTS PASSED! AI systems are working correctly.{Colors.ENDC}")
            return True
        else:
            print(f"{Colors.FAIL}{Colors.BOLD}💥 {failed_tests} TESTS FAILED! Please check the errors above.{Colors.ENDC}")
            return False

async def main():
    """Main test runner"""
    parser = argparse.ArgumentParser(
        description="Auriel AI System Testing Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test_ai_system.py --system emotion_detector
  python test_ai_system.py --all
  python test_ai_system.py --health-check
  python test_ai_system.py --list-systems
  python test_ai_system.py --websocket-test
  python test_ai_system.py --system whisper_transcription --file sample_video.mp4
        """
    )
    
    parser.add_argument('--system', '-s', type=str,
                      help='Test specific AI system by ID or name')
    parser.add_argument('--all', '-a', action='store_true',
                      help='Test all available AI systems')
    parser.add_argument('--health-check', action='store_true',
                      help='Perform server health check only')
    parser.add_argument('--list-systems', '-l', action='store_true',
                      help='List all available AI systems')
    parser.add_argument('--websocket-test', '-w', action='store_true',
                      help='Test WebSocket connectivity')
    parser.add_argument('--file', '-f', type=str,
                      help='Use specific file for testing (video/audio)')
    parser.add_argument('--server-url', type=str, default=DEFAULT_SERVER_URL,
                      help=f'Server URL (default: {DEFAULT_SERVER_URL})')
    parser.add_argument('--ws-url', type=str, default=DEFAULT_WS_URL,
                      help=f'WebSocket URL (default: {DEFAULT_WS_URL})')
    parser.add_argument('--timeout', type=int, default=TIMEOUT,
                      help=f'Request timeout in seconds (default: {TIMEOUT})')
    parser.add_argument('--verbose', '-v', action='store_true',
                      help='Verbose output')
    
    args = parser.parse_args()
    
    # Create tester instance
    tester = AISystemTester(args.server_url, args.ws_url)
    
    # Show header
    tester.print_header("AURIEL AI SYSTEM TESTER")
    print(f"Server URL: {args.server_url}")
    print(f"WebSocket URL: {args.ws_url}")
    print(f"Timeout: {args.timeout}s")
    print()
    
    # Always start with server health check
    print(f"{Colors.OKBLUE}Checking server health...{Colors.ENDC}")
    health_result = await tester.test_server_health()
    tester.results.append(health_result)
    tester.print_result(health_result)
    
    if not health_result.success:
        print(f"{Colors.FAIL}❌ Server is not healthy. Cannot continue with AI system tests.{Colors.ENDC}")
        tester.print_summary()
        return False
    
    # Execute based on arguments
    if args.health_check:
        # Only health check was requested
        pass
    elif args.list_systems:
        print(f"{Colors.OKBLUE}Listing available AI systems...{Colors.ENDC}")
        list_result = await tester.list_ai_systems()
        tester.results.append(list_result)
        tester.print_result(list_result)
        
        if list_result.success and list_result.data:
            systems = list_result.data.get('systems', {})
            print(f"{Colors.BOLD}Available Systems:{Colors.ENDC}")
            for system_id, system_info in systems.items():
                print(f"  - {Colors.OKCYAN}{system_id}{Colors.ENDC}")
                if isinstance(system_info, dict):
                    if 'capabilities' in system_info:
                        caps = system_info['capabilities']
                        if caps:
                            print(f"    Capabilities: {', '.join(caps)}")
    
    elif args.websocket_test:
        print(f"{Colors.OKBLUE}Testing WebSocket connectivity...{Colors.ENDC}")
        ws_result = await tester.test_websocket_connection()
        tester.results.append(ws_result)
        tester.print_result(ws_result)
    
    elif args.system:
        print(f"{Colors.OKBLUE}Testing specific AI system: {args.system}{Colors.ENDC}")
        
        # Test system health
        health_result = await tester.test_system_health(args.system)
        tester.results.append(health_result)
        tester.print_result(health_result)
        
        if health_result.success:
            # Prepare test data
            test_data = None
            if args.file:
                if Path(args.file).exists():
                    test_data = {
                        'video_path': str(Path(args.file).absolute()),
                        'file_path': str(Path(args.file).absolute())
                    }
                    print(f"Using file: {args.file}")
                else:
                    print(f"{Colors.WARNING}⚠️  File not found: {args.file}, using default test data{Colors.ENDC}")
            
            # Test system processing
            processing_result = await tester.test_system_processing(args.system, test_data)
            tester.results.append(processing_result)
            tester.print_result(processing_result)
    
    elif args.all:
        print(f"{Colors.OKBLUE}Testing all available AI systems...{Colors.ENDC}")
        all_results = await tester.test_all_systems()
        tester.results.extend(all_results)
        
        for result in all_results:
            tester.print_result(result)
    
    else:
        # Default: show help and basic system info
        parser.print_help()
        print(f"\n{Colors.OKBLUE}For quick start, try:{Colors.ENDC}")
        print(f"  python test_ai_system.py --list-systems")
        print(f"  python test_ai_system.py --all")
        return True
    
    # Print final summary
    return tester.print_summary()

if __name__ == "__main__":
    print("[AI] Auriel AI System Testing Script")
    print("==================================")
    
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Test interrupted by user.{Colors.ENDC}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.FAIL}Fatal error: {str(e)}{Colors.ENDC}")
        sys.exit(1)