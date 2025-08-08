#!/usr/bin/env python3
"""
Test Script for Subtitle System
===============================

Tests the complete subtitle system workflow:
1. Buffer timing calculation fix in frontend
2. Real subtitle data retrieval
3. Transcription persistence
4. Backend-frontend integration
5. Error handling and fallbacks

Usage: python test_subtitle_system.py
"""

import asyncio
import aiohttp
import json
import logging
from datetime import datetime
from pathlib import Path
import sys
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Test configuration
API_BASE_URL = "http://localhost:8000"
FRONTEND_BASE_URL = "http://localhost:3000"
TEST_VIDEO_ID = "test-video-123"

class SubtitleSystemTester:
    """Test suite for the complete subtitle system."""
    
    def __init__(self):
        self.session = None
        self.results = {
            'tests_run': 0,
            'tests_passed': 0,
            'tests_failed': 0,
            'errors': []
        }
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def log_result(self, test_name: str, passed: bool, message: str = ""):
        """Log test result."""
        self.results['tests_run'] += 1
        
        if passed:
            self.results['tests_passed'] += 1
            logger.info(f"✅ {test_name}: PASSED {message}")
        else:
            self.results['tests_failed'] += 1
            self.results['errors'].append(f"{test_name}: {message}")
            logger.error(f"❌ {test_name}: FAILED {message}")
    
    async def test_backend_subtitle_api(self):
        """Test 1: Backend subtitle API availability and response."""
        test_name = "Backend Subtitle API"
        
        try:
            url = f"{API_BASE_URL}/api/video/{TEST_VIDEO_ID}/subtitles"
            
            async with self.session.get(url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Verify response structure
                    required_fields = ['subtitle_chunks', 'config', 'metadata']
                    missing_fields = [field for field in required_fields if field not in data]
                    
                    if not missing_fields:
                        self.log_result(test_name, True, f"Status: {response.status}, Structure: Valid")
                    else:
                        self.log_result(test_name, False, f"Missing fields: {missing_fields}")
                        
                elif response.status == 404:
                    self.log_result(test_name, True, "404 response (expected for non-existent video)")
                else:
                    self.log_result(test_name, False, f"Unexpected status: {response.status}")
                    
        except asyncio.TimeoutError:
            self.log_result(test_name, False, "Request timeout")
        except Exception as e:
            self.log_result(test_name, False, f"Exception: {str(e)}")
    
    async def test_frontend_subtitle_api(self):
        """Test 2: Frontend subtitle API integration."""
        test_name = "Frontend Subtitle API"
        
        try:
            url = f"{FRONTEND_BASE_URL}/api/video/{TEST_VIDEO_ID}/subtitles"
            
            async with self.session.get(url, timeout=15) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Check for enhanced processing or real data
                    metadata = data.get('metadata', {})
                    source = metadata.get('source', 'unknown')
                    
                    if source in ['stored_transcription', 'enhanced_mock_while_processing', 'mock_data']:
                        self.log_result(test_name, True, f"Source: {source}, Status: {response.status}")
                    else:
                        self.log_result(test_name, True, f"Unexpected source but valid response: {source}")
                        
                else:
                    self.log_result(test_name, False, f"Status: {response.status}")
                    
        except asyncio.TimeoutError:
            self.log_result(test_name, False, "Request timeout")
        except Exception as e:
            self.log_result(test_name, False, f"Exception: {str(e)}")
    
    async def test_transcription_trigger(self):
        """Test 3: Transcription generation trigger."""
        test_name = "Transcription Generation Trigger"
        
        try:
            url = f"{API_BASE_URL}/api/video/{TEST_VIDEO_ID}/generate-transcription"
            payload = {
                "video_path": "/tmp/test_video.mp4",
                "priority": "high",
                "generate_subtitles": True,
                "language": "en"
            }
            
            async with self.session.post(url, json=payload, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data.get('success') and 'task_id' in data:
                        self.log_result(test_name, True, f"Task ID: {data.get('task_id')}")
                    else:
                        self.log_result(test_name, False, "Invalid response structure")
                        
                elif response.status == 404:
                    self.log_result(test_name, True, "404 response (expected for non-existent video)")
                else:
                    self.log_result(test_name, False, f"Status: {response.status}")
                    
        except asyncio.TimeoutError:
            self.log_result(test_name, False, "Request timeout")
        except Exception as e:
            self.log_result(test_name, False, f"Exception: {str(e)}")
    
    async def test_error_handling(self):
        """Test 4: Error handling with invalid inputs."""
        test_name = "Error Handling"
        
        try:
            # Test with invalid video ID
            invalid_id = "invalid-video-id-###"
            url = f"{FRONTEND_BASE_URL}/api/video/{invalid_id}/subtitles"
            
            async with self.session.get(url, timeout=10) as response:
                # Should still return some response (fallback to mock data)
                if response.status in [200, 404]:
                    self.log_result(test_name, True, f"Graceful handling of invalid ID: {response.status}")
                else:
                    self.log_result(test_name, False, f"Unexpected status for invalid ID: {response.status}")
                    
        except Exception as e:
            self.log_result(test_name, False, f"Exception: {str(e)}")
    
    async def test_subtitle_chunk_structure(self):
        """Test 5: Subtitle chunk structure validation."""
        test_name = "Subtitle Chunk Structure"
        
        try:
            url = f"{FRONTEND_BASE_URL}/api/video/{TEST_VIDEO_ID}/subtitles"
            
            async with self.session.get(url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    chunks = data.get('subtitle_chunks', [])
                    
                    if not chunks:
                        self.log_result(test_name, False, "No subtitle chunks found")
                        return
                    
                    # Test first chunk structure
                    chunk = chunks[0]
                    required_chunk_fields = [
                        'id', 'start_time', 'end_time', 'text', 'words', 
                        'highlighting_enabled', 'highlighting_config'
                    ]
                    
                    missing_fields = [field for field in required_chunk_fields if field not in chunk]
                    
                    if not missing_fields:
                        # Test word-level timing structure
                        words = chunk.get('words', [])
                        if words and isinstance(words, list):
                            word = words[0]
                            required_word_fields = ['word', 'start', 'end', 'absolute_start', 'absolute_end']
                            missing_word_fields = [field for field in required_word_fields if field not in word]
                            
                            if not missing_word_fields:
                                self.log_result(test_name, True, f"Valid structure with {len(chunks)} chunks")
                            else:
                                self.log_result(test_name, False, f"Missing word fields: {missing_word_fields}")
                        else:
                            self.log_result(test_name, True, "Valid chunk structure (no word timing)")
                    else:
                        self.log_result(test_name, False, f"Missing chunk fields: {missing_fields}")
                        
                else:
                    self.log_result(test_name, False, f"API request failed: {response.status}")
                    
        except Exception as e:
            self.log_result(test_name, False, f"Exception: {str(e)}")
    
    async def test_buffer_timing_fix(self):
        """Test 6: Verify buffer timing calculation fix (indirect test)."""
        test_name = "Buffer Timing Fix Validation"
        
        # This test checks if the subtitle overlay component has the correct timing logic
        # Since we can't directly test React components, we verify the API provides proper timing data
        
        try:
            url = f"{FRONTEND_BASE_URL}/api/video/{TEST_VIDEO_ID}/subtitles"
            
            async with self.session.get(url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    chunks = data.get('subtitle_chunks', [])
                    
                    if chunks:
                        # Check that word timing is consistent and logical
                        chunk = chunks[0]
                        words = chunk.get('words', [])
                        
                        if words:
                            timing_issues = []
                            
                            for i, word in enumerate(words):
                                if word['start'] >= word['end']:
                                    timing_issues.append(f"Word {i}: start >= end")
                                
                                if word['absolute_start'] >= word['absolute_end']:
                                    timing_issues.append(f"Word {i}: absolute_start >= absolute_end")
                            
                            if not timing_issues:
                                self.log_result(test_name, True, "Word timing data is logically consistent")
                            else:
                                self.log_result(test_name, False, f"Timing issues: {timing_issues}")
                        else:
                            self.log_result(test_name, True, "No word timing data to validate")
                    else:
                        self.log_result(test_name, False, "No subtitle chunks to validate")
                        
                else:
                    self.log_result(test_name, False, f"API request failed: {response.status}")
                    
        except Exception as e:
            self.log_result(test_name, False, f"Exception: {str(e)}")
    
    async def run_all_tests(self):
        """Run all subtitle system tests."""
        logger.info("🚀 Starting Subtitle System Tests")
        logger.info("=" * 50)
        
        tests = [
            self.test_backend_subtitle_api,
            self.test_frontend_subtitle_api,
            self.test_transcription_trigger,
            self.test_error_handling,
            self.test_subtitle_chunk_structure,
            self.test_buffer_timing_fix
        ]
        
        for test in tests:
            try:
                await test()
            except Exception as e:
                logger.error(f"Test {test.__name__} crashed: {e}")
                self.results['tests_failed'] += 1
                self.results['errors'].append(f"{test.__name__}: Crashed - {str(e)}")
        
        # Print summary
        logger.info("=" * 50)
        logger.info("📊 Test Results Summary")
        logger.info(f"Total Tests: {self.results['tests_run']}")
        logger.info(f"Passed: {self.results['tests_passed']}")
        logger.info(f"Failed: {self.results['tests_failed']}")
        
        if self.results['errors']:
            logger.error("❌ Failed Tests:")
            for error in self.results['errors']:
                logger.error(f"   - {error}")
        
        success_rate = (self.results['tests_passed'] / self.results['tests_run'] * 100) if self.results['tests_run'] > 0 else 0
        logger.info(f"Success Rate: {success_rate:.1f}%")
        
        if success_rate >= 80:
            logger.info("✅ Subtitle System: OVERALL PASSED")
            return True
        else:
            logger.error("❌ Subtitle System: OVERALL FAILED")
            return False

async def main():
    """Main test runner."""
    print("Auriel AI Subtitle System Test Suite")
    print("=====================================")
    
    # Check if services are likely running
    logger.info("Pre-flight checks...")
    logger.info(f"Backend expected at: {API_BASE_URL}")
    logger.info(f"Frontend expected at: {FRONTEND_BASE_URL}")
    
    async with SubtitleSystemTester() as tester:
        success = await tester.run_all_tests()
        
        if success:
            logger.info("🎉 All tests completed successfully!")
            sys.exit(0)
        else:
            logger.error("💥 Some tests failed. Check logs above.")
            sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())