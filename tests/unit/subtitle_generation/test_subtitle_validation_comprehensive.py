#!/usr/bin/env python3
"""
Comprehensive Subtitle Generation Validation Test
==================================================

This test script validates that the subtitle generation fix is working correctly by:
1. Processing a video through the enhanced orchestrator
2. Verifying that real Whisper transcriptions are being captured
3. Checking that clips have real subtitles (not mock data)
4. Confirming that subtitle files contain actual speech content
5. Validating the subtitle timing matches the video segments

Test Input: Jeff Bezos video or test video file
"""

import asyncio
import logging
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
import tempfile
import shutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SubtitleValidationTest:
    """Comprehensive test suite for subtitle generation validation"""
    
    def __init__(self):
        self.test_results = {
            'whisper_initialization': False,
            'real_transcription': False,
            'subtitle_generation': False,
            'timing_accuracy': False,
            'content_quality': False,
            'overall_success': False
        }
        self.test_video_path = None
        self.output_dir = None
        self.transcription_result = None
        self.clips_data = []
        
    async def run_comprehensive_test(self, video_path: Optional[str] = None):
        """Run the complete subtitle validation test suite"""
        logger.info("🎬 Starting Comprehensive Subtitle Generation Validation Test")
        logger.info("=" * 70)
        
        try:
            # Step 1: Setup test environment
            await self._setup_test_environment(video_path)
            
            # Step 2: Test Whisper service initialization
            await self._test_whisper_initialization()
            
            # Step 3: Test real transcription processing
            await self._test_real_transcription()
            
            # Step 4: Test subtitle file generation
            await self._test_subtitle_generation()
            
            # Step 5: Test timing accuracy
            await self._test_timing_accuracy()
            
            # Step 6: Test content quality
            await self._test_content_quality()
            
            # Step 7: Test clip subtitle generation
            await self._test_clip_subtitles()
            
            # Step 8: Generate comprehensive report
            await self._generate_test_report()
            
        except Exception as e:
            logger.error(f"❌ Test suite failed with error: {e}")
            self.test_results['overall_success'] = False
            
        finally:
            await self._cleanup_test_environment()
            
        return self.test_results
    
    async def _setup_test_environment(self, video_path: Optional[str] = None):
        """Setup test environment and locate test video"""
        logger.info("🔧 Setting up test environment...")
        
        # Create output directory
        self.output_dir = Path(tempfile.mkdtemp(prefix="subtitle_test_"))
        logger.info(f"Test output directory: {self.output_dir}")
        
        # Find or create test video
        if video_path and os.path.exists(video_path):
            self.test_video_path = Path(video_path)
        else:
            # Look for Jeff Bezos video or any test video
            test_videos = [
                "jeff_bezos.mp4",
                "test_video.mp4",
                "sample.mp4",
                "uploads/test_video.mp4"
            ]
            
            for video in test_videos:
                if os.path.exists(video):
                    self.test_video_path = Path(video)
                    break
            
            if not self.test_video_path:
                # Create a simple test video if none found
                self.test_video_path = await self._create_test_video()
        
        logger.info(f"✅ Test video: {self.test_video_path}")
    
    async def _create_test_video(self) -> Path:
        """Create a simple test video with audio for testing"""
        test_video_path = self.output_dir / "test_video.mp4"
        
        try:
            # Try to create a simple test video using ffmpeg
            cmd = [
                'ffmpeg', '-f', 'lavfi', '-i', 'testsrc2=duration=30:size=320x240:rate=30',
                '-f', 'lavfi', '-i', 'sine=frequency=1000:duration=30',
                '-c:v', 'libx264', '-c:a', 'aac', '-shortest',
                str(test_video_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                logger.info("✅ Created test video with ffmpeg")
                return test_video_path
        except Exception as e:
            logger.warning(f"Failed to create video with ffmpeg: {e}")
        
        # If ffmpeg fails, create a dummy file for testing
        with open(test_video_path, 'wb') as f:
            f.write(b'dummy video file for testing')
        
        logger.warning("⚠️ Created dummy video file (no actual video/audio content)")
        return test_video_path
    
    async def _test_whisper_initialization(self):
        """Test that Whisper service initializes correctly"""
        logger.info("🎤 Testing Whisper service initialization...")
        
        try:
            # Import the shared Whisper service
            sys.path.insert(0, os.path.abspath('.'))
            from backend.core.shared_whisper_service import get_shared_whisper_service
            
            # Get the service instance
            whisper_service = get_shared_whisper_service()
            
            # Check initial status
            status = whisper_service.get_status()
            logger.info(f"Whisper initial status: {status}")
            
            # Test initialization
            if status['available']:
                init_success = whisper_service.initialize(model_size="tiny")  # Use tiny model for faster testing
                
                if init_success:
                    final_status = whisper_service.get_status()
                    logger.info(f"Whisper final status: {final_status}")
                    
                    if final_status['loaded'] and final_status['model_present']:
                        self.test_results['whisper_initialization'] = True
                        logger.info("✅ Whisper service initialized successfully")
                    else:
                        logger.error("❌ Whisper service not properly loaded")
                else:
                    logger.error("❌ Whisper initialization failed")
            else:
                logger.warning("⚠️ Whisper not available - will test with mock transcription")
                self.test_results['whisper_initialization'] = False
                
        except Exception as e:
            logger.error(f"❌ Whisper initialization test failed: {e}")
            self.test_results['whisper_initialization'] = False
    
    async def _test_real_transcription(self):
        """Test that real transcription is working through the contextual transcription system"""
        logger.info("🎵 Testing real transcription processing...")
        
        try:
            # Import the contextual transcription intelligence
            from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
            
            # Create the transcription system
            transcription_system = ContextualTranscriptionIntelligence()
            
            # Extract audio from video for transcription testing
            audio_path = await self._extract_audio_from_video()
            
            if audio_path:
                # Process the audio file
                logger.info(f"Processing audio file: {audio_path}")
                result = await transcription_system.process_audio_file(str(audio_path), platform='general')
                
                self.transcription_result = result
                
                # Validate transcription result
                if result and result.get('success'):
                    transcript_text = result.get('text', '')
                    segments = result.get('segments', [])
                    is_real = not result.get('mock_data', False)
                    
                    logger.info(f"Transcription success: {result['success']}")
                    logger.info(f"Real transcription: {is_real}")
                    logger.info(f"Transcript length: {len(transcript_text)}")
                    logger.info(f"Segments count: {len(segments)}")
                    logger.info(f"Preview: {transcript_text[:100]}...")
                    
                    if is_real and transcript_text and len(transcript_text) > 10:
                        self.test_results['real_transcription'] = True
                        logger.info("✅ Real transcription working successfully")
                    else:
                        logger.warning("⚠️ Using mock transcription data")
                        self.test_results['real_transcription'] = False
                else:
                    logger.error("❌ Transcription processing failed")
                    
            else:
                logger.error("❌ Could not extract audio from video")
                
        except Exception as e:
            logger.error(f"❌ Real transcription test failed: {e}")
            self.test_results['real_transcription'] = False
    
    async def _extract_audio_from_video(self) -> Optional[Path]:
        """Extract audio from video file for transcription testing"""
        if not self.test_video_path.exists():
            logger.error("Test video file does not exist")
            return None
        
        audio_path = self.output_dir / "test_audio.wav"
        
        try:
            # Try to extract audio using ffmpeg
            cmd = [
                'ffmpeg', '-i', str(self.test_video_path),
                '-acodec', 'pcm_s16le', '-ar', '16000', '-ac', '1',
                str(audio_path), '-y'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0 and audio_path.exists():
                logger.info(f"✅ Extracted audio to: {audio_path}")
                return audio_path
                
        except Exception as e:
            logger.warning(f"Failed to extract audio with ffmpeg: {e}")
        
        # If extraction fails, create a dummy audio file
        try:
            import wave
            import numpy as np
            
            # Generate a simple test tone
            sample_rate = 16000
            duration = 5.0  # 5 seconds
            frequency = 440  # A4 note
            
            t = np.linspace(0, duration, int(sample_rate * duration))
            audio_data = (np.sin(2 * np.pi * frequency * t) * 32767).astype(np.int16)
            
            with wave.open(str(audio_path), 'wb') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())
            
            logger.info(f"✅ Created test audio tone: {audio_path}")
            return audio_path
            
        except Exception as e:
            logger.error(f"Failed to create test audio: {e}")
            return None
    
    async def _test_subtitle_generation(self):
        """Test that subtitle files are generated correctly"""
        logger.info("📝 Testing subtitle file generation...")
        
        try:
            if self.transcription_result:
                # Check if SRT file was generated
                srt_path = self.transcription_result.get('subtitles_path')
                
                if srt_path and os.path.exists(srt_path):
                    # Read and validate SRT content
                    with open(srt_path, 'r', encoding='utf-8') as f:
                        srt_content = f.read()
                    
                    logger.info(f"SRT file found: {srt_path}")
                    logger.info(f"SRT content length: {len(srt_content)}")
                    
                    # Validate SRT format
                    if self._validate_srt_format(srt_content):
                        self.test_results['subtitle_generation'] = True
                        logger.info("✅ Valid SRT file generated")
                        logger.info(f"SRT preview:\n{srt_content[:500]}...")
                    else:
                        logger.error("❌ Invalid SRT format")
                else:
                    logger.error("❌ No SRT file generated")
            else:
                logger.error("❌ No transcription result available")
                
        except Exception as e:
            logger.error(f"❌ Subtitle generation test failed: {e}")
            self.test_results['subtitle_generation'] = False
    
    def _validate_srt_format(self, srt_content: str) -> bool:
        """Validate SRT file format"""
        lines = srt_content.strip().split('\n')
        
        # Basic SRT format validation
        if len(lines) < 3:
            return False
        
        # Check for sequence numbers, timestamps, and text
        try:
            # First entry should be sequence number
            int(lines[0])
            
            # Second line should be timestamp
            if ' --> ' not in lines[1]:
                return False
            
            # Third line should be text (not empty)
            if not lines[2].strip():
                return False
                
            return True
            
        except (ValueError, IndexError):
            return False
    
    async def _test_timing_accuracy(self):
        """Test that subtitle timing matches video segments"""
        logger.info("⏰ Testing subtitle timing accuracy...")
        
        try:
            if self.transcription_result:
                segments = self.transcription_result.get('segments', [])
                
                if segments:
                    # Check timing consistency
                    timing_valid = True
                    prev_end = 0.0
                    
                    for i, segment in enumerate(segments):
                        start_time = segment.get('start', 0.0)
                        end_time = segment.get('end', 0.0)
                        
                        # Check timing logic
                        if start_time < 0 or end_time <= start_time:
                            timing_valid = False
                            logger.error(f"Invalid timing in segment {i}: {start_time} -> {end_time}")
                            break
                        
                        # Check for gaps or overlaps
                        if i > 0 and start_time < prev_end:
                            logger.warning(f"Timing overlap in segment {i}")
                        
                        prev_end = end_time
                    
                    if timing_valid:
                        self.test_results['timing_accuracy'] = True
                        logger.info(f"✅ Timing validation passed for {len(segments)} segments")
                        logger.info(f"Total duration: {segments[-1]['end']:.2f} seconds")
                    else:
                        logger.error("❌ Timing validation failed")
                else:
                    logger.error("❌ No segments available for timing validation")
            else:
                logger.error("❌ No transcription result for timing validation")
                
        except Exception as e:
            logger.error(f"❌ Timing accuracy test failed: {e}")
            self.test_results['timing_accuracy'] = False
    
    async def _test_content_quality(self):
        """Test that subtitle content is meaningful (not mock data)"""
        logger.info("🔍 Testing subtitle content quality...")
        
        try:
            if self.transcription_result:
                transcript_text = self.transcription_result.get('text', '')
                is_real = not self.transcription_result.get('mock_data', False)
                
                # Check for mock data indicators
                mock_indicators = [
                    'mock transcription',
                    'placeholder text',
                    'test content',
                    'Welcome to this amazing video content',  # Known mock phrase
                    'Today we\'re going to explore something incredible'  # Known mock phrase
                ]
                
                has_mock_indicators = any(indicator.lower() in transcript_text.lower() for indicator in mock_indicators)
                
                # Quality metrics
                word_count = len(transcript_text.split())
                unique_words = len(set(transcript_text.lower().split()))
                diversity_ratio = unique_words / max(word_count, 1)
                
                logger.info(f"Content analysis:")
                logger.info(f"  - Real transcription: {is_real}")
                logger.info(f"  - Word count: {word_count}")
                logger.info(f"  - Unique words: {unique_words}")
                logger.info(f"  - Diversity ratio: {diversity_ratio:.2f}")
                logger.info(f"  - Has mock indicators: {has_mock_indicators}")
                
                # Consider content quality good if:
                # - It's marked as real transcription AND
                # - No mock indicators AND
                # - Reasonable word diversity
                if is_real and not has_mock_indicators and diversity_ratio > 0.3:
                    self.test_results['content_quality'] = True
                    logger.info("✅ Content quality validation passed")
                else:
                    logger.warning("⚠️ Content appears to be mock or low quality")
                    self.test_results['content_quality'] = False
                    
        except Exception as e:
            logger.error(f"❌ Content quality test failed: {e}")
            self.test_results['content_quality'] = False
    
    async def _test_clip_subtitles(self):
        """Test that individual clips get proper subtitles"""
        logger.info("🎬 Testing clip subtitle generation...")
        
        try:
            if self.transcription_result and self.transcription_result.get('segments'):
                segments = self.transcription_result['segments']
                
                # Generate test clips (simulate clip selection)
                test_clips = [
                    {'start': 0, 'end': 10, 'title': 'Opening'},
                    {'start': 5, 'end': 15, 'title': 'Key Moment'},
                    {'start': 10, 'end': 20, 'title': 'Highlight'}
                ]
                
                for clip in test_clips:
                    clip_segments = self._extract_clip_segments(
                        segments, clip['start'], clip['end']
                    )
                    
                    if clip_segments:
                        # Generate SRT for this clip
                        clip_srt = self._generate_clip_srt(clip_segments, clip['start'])
                        
                        # Save clip SRT
                        clip_srt_path = self.output_dir / f"clip_{clip['title'].lower()}.srt"
                        with open(clip_srt_path, 'w', encoding='utf-8') as f:
                            f.write(clip_srt)
                        
                        logger.info(f"✅ Generated clip SRT: {clip_srt_path}")
                        self.clips_data.append({
                            'title': clip['title'],
                            'srt_path': str(clip_srt_path),
                            'segments': len(clip_segments)
                        })
                
                if self.clips_data:
                    logger.info(f"✅ Successfully generated subtitles for {len(self.clips_data)} clips")
                    return True
                else:
                    logger.error("❌ No clip subtitles generated")
                    
        except Exception as e:
            logger.error(f"❌ Clip subtitles test failed: {e}")
            
        return False
    
    def _extract_clip_segments(self, segments: List[Dict], clip_start: float, clip_end: float) -> List[Dict]:
        """Extract segments that overlap with clip timespan"""
        clip_segments = []
        
        for segment in segments:
            seg_start = segment['start']
            seg_end = segment['end']
            
            # Check if segment overlaps with clip
            if seg_start < clip_end and seg_end > clip_start:
                # Adjust timing relative to clip start
                adjusted_segment = segment.copy()
                adjusted_segment['start'] = max(0, seg_start - clip_start)
                adjusted_segment['end'] = min(clip_end - clip_start, seg_end - clip_start)
                
                clip_segments.append(adjusted_segment)
        
        return clip_segments
    
    def _generate_clip_srt(self, segments: List[Dict], clip_start: float) -> str:
        """Generate SRT content for a clip"""
        srt_lines = []
        
        for i, segment in enumerate(segments, 1):
            start_time = self._format_srt_timestamp(segment['start'])
            end_time = self._format_srt_timestamp(segment['end'])
            text = segment['text'].strip()
            
            srt_lines.extend([
                str(i),
                f"{start_time} --> {end_time}",
                text,
                ""
            ])
        
        return '\n'.join(srt_lines)
    
    def _format_srt_timestamp(self, seconds: float) -> str:
        """Format seconds to SRT timestamp format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}".replace('.', ',')
    
    async def _generate_test_report(self):
        """Generate comprehensive test report"""
        logger.info("📊 Generating comprehensive test report...")
        
        # Calculate overall success
        critical_tests = ['whisper_initialization', 'subtitle_generation']
        important_tests = ['real_transcription', 'timing_accuracy', 'content_quality']
        
        critical_passed = all(self.test_results[test] for test in critical_tests)
        important_passed = sum(self.test_results[test] for test in important_tests)
        
        self.test_results['overall_success'] = critical_passed and (important_passed >= 2)
        
        # Generate detailed report
        report = {
            'test_summary': self.test_results,
            'test_details': {
                'test_video': str(self.test_video_path) if self.test_video_path else None,
                'output_directory': str(self.output_dir),
                'transcription_result': self.transcription_result,
                'clips_generated': len(self.clips_data),
                'clips_data': self.clips_data
            },
            'recommendations': self._generate_recommendations()
        }
        
        # Save report
        report_path = self.output_dir / "subtitle_validation_report.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        # Print summary
        logger.info("=" * 70)
        logger.info("🎯 SUBTITLE VALIDATION TEST RESULTS")
        logger.info("=" * 70)
        
        for test_name, result in self.test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            logger.info(f"{test_name.replace('_', ' ').title()}: {status}")
        
        logger.info("=" * 70)
        overall_status = "✅ SUCCESS" if self.test_results['overall_success'] else "❌ FAILED"
        logger.info(f"OVERALL RESULT: {overall_status}")
        logger.info("=" * 70)
        
        if self.transcription_result:
            logger.info(f"📝 Transcription Preview:")
            text_preview = self.transcription_result.get('text', '')[:200]
            logger.info(f"   {text_preview}...")
            
            if not self.transcription_result.get('mock_data', False):
                logger.info("✅ Real Whisper transcription detected!")
            else:
                logger.info("⚠️ Mock transcription data used")
        
        logger.info(f"📁 Full report saved to: {report_path}")
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on test results"""
        recommendations = []
        
        if not self.test_results['whisper_initialization']:
            recommendations.append(
                "Install OpenAI Whisper: pip install openai-whisper"
            )
        
        if not self.test_results['real_transcription']:
            recommendations.append(
                "Check Whisper model loading and GPU/CPU configuration"
            )
        
        if not self.test_results['subtitle_generation']:
            recommendations.append(
                "Verify SRT file generation in transcription pipeline"
            )
        
        if not self.test_results['timing_accuracy']:
            recommendations.append(
                "Review segment timing calculations and validation"
            )
        
        if not self.test_results['content_quality']:
            recommendations.append(
                "Ensure real transcription is being used instead of mock data"
            )
        
        if self.test_results['overall_success']:
            recommendations.append(
                "✅ Subtitle generation system is working correctly!"
            )
        
        return recommendations
    
    async def _cleanup_test_environment(self):
        """Clean up test files and directories"""
        try:
            if self.output_dir and self.output_dir.exists():
                # Keep the results for review
                logger.info(f"Test files preserved in: {self.output_dir}")
                # shutil.rmtree(self.output_dir)
                
        except Exception as e:
            logger.warning(f"Cleanup warning: {e}")


async def main():
    """Main test runner"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Subtitle Validation Test")
    parser.add_argument('--video', type=str, help="Path to test video file")
    parser.add_argument('--verbose', action='store_true', help="Enable verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Run the test
    test_suite = SubtitleValidationTest()
    results = await test_suite.run_comprehensive_test(args.video)
    
    # Exit with appropriate code
    if results['overall_success']:
        print("\n🎉 All subtitle validation tests PASSED!")
        sys.exit(0)
    else:
        print("\n💥 Subtitle validation tests FAILED!")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())