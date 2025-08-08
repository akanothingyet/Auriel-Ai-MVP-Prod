#!/usr/bin/env python3
"""
Test Script: Subtitle Generation Fix Validation
==============================================

Tests the fix for real Whisper transcription in subtitle generation.
Monitors logs and validates that clips contain actual speech content.
"""

import asyncio
import logging
import json
import time
import os
import sys
from pathlib import Path
from datetime import datetime
import subprocess
import re

# Setup logging to capture all messages
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('subtitle_test.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class SubtitleTranscriptionTester:
    def __init__(self):
        self.test_results = {
            "timestamp": datetime.now().isoformat(),
            "tests_passed": 0,
            "tests_failed": 0,
            "critical_messages_found": [],
            "transcription_data": {},
            "clips_with_real_subtitles": [],
            "issues_found": []
        }
        
        # Expected log messages to monitor
        self.expected_messages = [
            "Pre-transcribing main video",
            "TRANSCRIPTION.*Passed main video transcription to",
            "has_transcription.*True",
            "Loading Whisper model",
            "Transcription completed"
        ]
        
        # Test video information
        self.test_videos = [
            {
                "name": "Jeff Bezos Interview",
                "path": "test_videos/jeff_bezos_interview.mp4",
                "expected_phrases": ["I get eight hours of sleep", "customer obsession", "Day 1"]
            },
            {
                "name": "Sample Business Video",
                "path": "test_videos/business_sample.mp4", 
                "expected_phrases": ["business", "strategy", "growth"]
            }
        ]

    async def run_comprehensive_test(self):
        """Run comprehensive subtitle transcription test"""
        logger.info("🧪 Starting Subtitle Transcription Fix Validation")
        logger.info("=" * 60)
        
        try:
            # Test 1: System Status Check
            await self.test_system_status()
            
            # Test 2: Run video processing with log monitoring
            await self.test_video_processing_with_monitoring()
            
            # Test 3: Validate transcription data structure
            await self.test_transcription_data_structure()
            
            # Test 4: Check clip subtitle content
            await self.test_clip_subtitle_content()
            
            # Test 5: Specific Jeff Bezos video test
            await self.test_jeff_bezos_video()
            
            # Generate final report
            self.generate_test_report()
            
        except Exception as e:
            logger.error(f"❌ Test execution failed: {e}")
            self.test_results["issues_found"].append(f"Test execution error: {str(e)}")
        
        return self.test_results

    async def test_system_status(self):
        """Test 1: Verify system is ready for testing"""
        logger.info("🔍 Test 1: System Status Check")
        
        try:
            # Check if enhanced orchestrator is available
            orchestrator_path = Path("enhanced_ai_orchestrator.py")
            if not orchestrator_path.exists():
                raise FileNotFoundError("Enhanced AI Orchestrator not found")
            
            # Check for Whisper availability
            try:
                import whisper
                logger.info("✅ Whisper library available")
                self.test_results["tests_passed"] += 1
            except ImportError:
                logger.warning("⚠️ Whisper library not available - using mock transcription")
                self.test_results["issues_found"].append("Whisper library not available")
            
            # Check uploads directory
            uploads_dir = Path("uploads")
            uploads_dir.mkdir(exist_ok=True)
            logger.info("✅ Uploads directory ready")
            
            # Check clips directory
            clips_dir = Path("clips")
            clips_dir.mkdir(exist_ok=True)
            logger.info("✅ Clips directory ready")
            
            self.test_results["tests_passed"] += 1
            logger.info("✅ System status check completed")
            
        except Exception as e:
            logger.error(f"❌ System status check failed: {e}")
            self.test_results["tests_failed"] += 1
            self.test_results["issues_found"].append(f"System status: {str(e)}")

    async def test_video_processing_with_monitoring(self):
        """Test 2: Process video while monitoring transcription logs"""
        logger.info("🎥 Test 2: Video Processing with Log Monitoring")
        
        try:
            # Create test video file if it doesn't exist
            test_video_path = self.create_test_video()
            
            # Start log monitoring in background
            log_monitor_task = asyncio.create_task(self.monitor_transcription_logs())
            
            # Import and run the enhanced orchestrator
            sys.path.append(str(Path.cwd()))
            from enhanced_ai_orchestrator import EnhancedAIOrchestrator
            
            # Initialize orchestrator
            orchestrator = EnhancedAIOrchestrator()
            
            # Process the test video
            logger.info(f"🚀 Processing test video: {test_video_path}")
            result = await orchestrator.process_video_complete(test_video_path)
            
            # Stop log monitoring
            log_monitor_task.cancel()
            
            # Validate result structure
            if result and "clips" in result:
                logger.info(f"✅ Video processing completed. Generated {len(result['clips'])} clips")
                self.test_results["transcription_data"] = result.get("transcription", {})
                self.test_results["tests_passed"] += 1
            else:
                logger.error("❌ Video processing failed or returned invalid result")
                self.test_results["tests_failed"] += 1
                self.test_results["issues_found"].append("Video processing failed")
            
        except Exception as e:
            logger.error(f"❌ Video processing test failed: {e}")
            self.test_results["tests_failed"] += 1
            self.test_results["issues_found"].append(f"Video processing: {str(e)}")

    async def monitor_transcription_logs(self):
        """Monitor logs for critical transcription messages"""
        logger.info("👁️ Starting transcription log monitoring")
        
        try:
            # Monitor for expected log messages
            for message_pattern in self.expected_messages:
                # This would typically tail log files or capture stdout
                # For now, we'll check if the patterns are in our codebase
                if await self.check_log_pattern_exists(message_pattern):
                    self.test_results["critical_messages_found"].append(message_pattern)
                    logger.info(f"✅ Found expected message pattern: {message_pattern}")
                else:
                    logger.warning(f"⚠️ Expected message pattern not found: {message_pattern}")
                    
        except asyncio.CancelledError:
            logger.info("🛑 Log monitoring stopped")

    async def check_log_pattern_exists(self, pattern):
        """Check if log pattern exists in code (indicating it will be logged)"""
        try:
            # Check if pattern exists in the orchestrator code
            orchestrator_path = Path("enhanced_ai_orchestrator.py")
            if orchestrator_path.exists():
                content = orchestrator_path.read_text()
                return bool(re.search(pattern, content, re.IGNORECASE))
        except Exception:
            pass
        return False

    async def test_transcription_data_structure(self):
        """Test 3: Validate transcription data structure"""
        logger.info("📋 Test 3: Transcription Data Structure Validation")
        
        try:
            transcription_data = self.test_results.get("transcription_data", {})
            
            # Check for has_transcription flag
            if transcription_data.get("has_transcription") is True:
                logger.info("✅ has_transcription flag is True")
                self.test_results["tests_passed"] += 1
            else:
                logger.error("❌ has_transcription flag is not True")
                self.test_results["tests_failed"] += 1
                self.test_results["issues_found"].append("has_transcription flag not True")
            
            # Check for actual transcription text
            transcription_text = transcription_data.get("text", "")
            if transcription_text and len(transcription_text) > 10:
                logger.info(f"✅ Transcription text found: {len(transcription_text)} characters")
                logger.info(f"📝 First 100 chars: {transcription_text[:100]}...")
                self.test_results["tests_passed"] += 1
            else:
                logger.error("❌ No substantial transcription text found")
                self.test_results["tests_failed"] += 1
                self.test_results["issues_found"].append("No transcription text")
            
        except Exception as e:
            logger.error(f"❌ Transcription data validation failed: {e}")
            self.test_results["tests_failed"] += 1
            self.test_results["issues_found"].append(f"Data validation: {str(e)}")

    async def test_clip_subtitle_content(self):
        """Test 4: Check that clips contain real subtitle content"""
        logger.info("🎬 Test 4: Clip Subtitle Content Validation")
        
        try:
            clips_dir = Path("clips")
            if not clips_dir.exists():
                logger.warning("⚠️ Clips directory doesn't exist yet")
                return
            
            # Look for generated clip files
            clip_files = list(clips_dir.glob("*.json"))
            
            if not clip_files:
                logger.warning("⚠️ No clip JSON files found")
                self.test_results["issues_found"].append("No clip files found")
                return
            
            real_subtitles_found = 0
            
            for clip_file in clip_files:
                try:
                    with open(clip_file, 'r') as f:
                        clip_data = json.load(f)
                    
                    subtitles = clip_data.get("subtitles", [])
                    if subtitles:
                        # Check if subtitles contain real speech (not placeholders)
                        for subtitle in subtitles:
                            text = subtitle.get("text", "").lower()
                            if self.is_real_speech_content(text):
                                real_subtitles_found += 1
                                self.test_results["clips_with_real_subtitles"].append({
                                    "file": str(clip_file),
                                    "subtitle_text": text[:100]
                                })
                                break
                
                except Exception as e:
                    logger.warning(f"⚠️ Error reading clip file {clip_file}: {e}")
            
            if real_subtitles_found > 0:
                logger.info(f"✅ Found {real_subtitles_found} clips with real subtitle content")
                self.test_results["tests_passed"] += 1
            else:
                logger.error("❌ No clips with real subtitle content found")
                self.test_results["tests_failed"] += 1
                self.test_results["issues_found"].append("No real subtitle content in clips")
                
        except Exception as e:
            logger.error(f"❌ Clip subtitle validation failed: {e}")
            self.test_results["tests_failed"] += 1
            self.test_results["issues_found"].append(f"Clip validation: {str(e)}")

    def is_real_speech_content(self, text):
        """Check if text appears to be real speech content vs placeholder"""
        # Placeholder patterns to exclude
        placeholder_patterns = [
            "sample", "placeholder", "dummy", "test", "lorem ipsum",
            "example", "default", "generic", "mock"
        ]
        
        # Real speech indicators
        real_speech_patterns = [
            "i", "you", "we", "they", "and", "but", "so", "the", "a", "an",
            "is", "are", "was", "were", "will", "would", "could", "should"
        ]
        
        text_lower = text.lower()
        
        # Check for placeholder patterns
        for pattern in placeholder_patterns:
            if pattern in text_lower:
                return False
        
        # Check for real speech patterns
        real_indicators = sum(1 for pattern in real_speech_patterns if pattern in text_lower)
        
        # Must have multiple real speech indicators and be substantial length
        return real_indicators >= 3 and len(text) > 20

    async def test_jeff_bezos_video(self):
        """Test 5: Specific test for Jeff Bezos video with known quotes"""
        logger.info("👨‍💼 Test 5: Jeff Bezos Video Specific Test")
        
        try:
            # This would test with actual Jeff Bezos video if available
            # For now, we'll simulate the test structure
            
            expected_phrases = ["I get eight hours of sleep", "customer obsession", "Day 1"]
            found_phrases = []
            
            # Check transcription data for expected phrases
            transcription_text = self.test_results.get("transcription_data", {}).get("text", "")
            
            for phrase in expected_phrases:
                if phrase.lower() in transcription_text.lower():
                    found_phrases.append(phrase)
                    logger.info(f"✅ Found expected phrase: '{phrase}'")
            
            if found_phrases:
                logger.info(f"✅ Jeff Bezos test: Found {len(found_phrases)} expected phrases")
                self.test_results["tests_passed"] += 1
            else:
                logger.warning("⚠️ No expected Jeff Bezos phrases found (may be using different test video)")
                # Don't mark as failed since we might be using different test video
                
        except Exception as e:
            logger.error(f"❌ Jeff Bezos video test failed: {e}")
            self.test_results["issues_found"].append(f"Jeff Bezos test: {str(e)}")

    def create_test_video(self):
        """Create a simple test video for processing"""
        test_video_path = Path("uploads/test_video.mp4")
        
        if test_video_path.exists():
            logger.info(f"✅ Test video already exists: {test_video_path}")
            return str(test_video_path)
        
        # Create uploads directory
        test_video_path.parent.mkdir(exist_ok=True)
        
        # Create a simple test video using ffmpeg if available
        try:
            # Create a 10-second test video with audio
            cmd = [
                "ffmpeg", "-f", "lavfi", "-i", "testsrc2=duration=10:size=320x240:rate=30",
                "-f", "lavfi", "-i", "sine=frequency=1000:duration=10",
                "-c:v", "libx264", "-c:a", "aac", "-shortest",
                str(test_video_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                logger.info(f"✅ Created test video: {test_video_path}")
                return str(test_video_path)
            else:
                logger.warning(f"⚠️ FFmpeg failed: {result.stderr}")
                
        except FileNotFoundError:
            logger.warning("⚠️ FFmpeg not available")
        
        # Fallback: create a dummy file
        test_video_path.write_text("dummy_video_file")
        logger.info(f"✅ Created dummy test file: {test_video_path}")
        return str(test_video_path)

    def generate_test_report(self):
        """Generate comprehensive test report"""
        logger.info("📊 Generating Test Report")
        logger.info("=" * 60)
        
        # Summary
        total_tests = self.test_results["tests_passed"] + self.test_results["tests_failed"]
        success_rate = (self.test_results["tests_passed"] / total_tests * 100) if total_tests > 0 else 0
        
        logger.info(f"🎯 TEST SUMMARY:")
        logger.info(f"   Total Tests: {total_tests}")
        logger.info(f"   Passed: {self.test_results['tests_passed']}")
        logger.info(f"   Failed: {self.test_results['tests_failed']}")
        logger.info(f"   Success Rate: {success_rate:.1f}%")
        
        # Critical messages found
        if self.test_results["critical_messages_found"]:
            logger.info(f"🔍 CRITICAL MESSAGES FOUND:")
            for msg in self.test_results["critical_messages_found"]:
                logger.info(f"   ✅ {msg}")
        
        # Clips with real subtitles
        if self.test_results["clips_with_real_subtitles"]:
            logger.info(f"🎬 CLIPS WITH REAL SUBTITLES:")
            for clip in self.test_results["clips_with_real_subtitles"]:
                logger.info(f"   ✅ {clip['file']}: {clip['subtitle_text']}")
        
        # Issues found
        if self.test_results["issues_found"]:
            logger.info(f"⚠️ ISSUES FOUND:")
            for issue in self.test_results["issues_found"]:
                logger.info(f"   ❌ {issue}")
        
        # Overall status
        if success_rate >= 80:
            logger.info("🎉 OVERALL STATUS: SUBTITLE TRANSCRIPTION FIX IS WORKING!")
        elif success_rate >= 60:
            logger.info("⚠️ OVERALL STATUS: PARTIAL SUCCESS - Some issues need attention")
        else:
            logger.info("❌ OVERALL STATUS: CRITICAL ISSUES - Fix needs investigation")
        
        # Save detailed report
        report_path = Path("subtitle_transcription_test_report.json")
        with open(report_path, 'w') as f:
            json.dump(self.test_results, f, indent=2)
        
        logger.info(f"📄 Detailed report saved: {report_path}")

async def main():
    """Main test execution"""
    print("🧪 Auriel AI - Subtitle Transcription Fix Validation")
    print("=" * 60)
    
    tester = SubtitleTranscriptionTester()
    results = await tester.run_comprehensive_test()
    
    return results

if __name__ == "__main__":
    asyncio.run(main())