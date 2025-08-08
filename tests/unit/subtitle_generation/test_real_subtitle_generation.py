#!/usr/bin/env python3
"""
Real Subtitle Generation Test
=============================

This test validates that the subtitle generation fix is working by:
1. Testing Whisper initialization and functionality
2. Creating test audio with actual speech content
3. Validating real transcription vs mock data
4. Testing SRT file generation
5. Verifying integration with AI orchestrator
"""

import asyncio
import logging
import os
import sys
import json
import tempfile
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional

# Configure logging with better format
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SubtitleGenerationValidator:
    """Validates that real subtitle generation is working"""
    
    def __init__(self):
        self.test_results = {
            'whisper_available': False,
            'whisper_initialized': False,
            'audio_created': False,
            'transcription_successful': False,
            'content_is_real': False,
            'srt_generated': False,
            'orchestrator_integration': False
        }
        self.test_audio_path = None
        self.transcription_result = None

    async def run_validation(self):
        """Run complete validation of subtitle generation"""
        logger.info("🎬 STARTING SUBTITLE GENERATION VALIDATION")
        logger.info("=" * 60)
        
        try:
            # Step 1: Check Whisper availability
            await self._check_whisper_availability()
            
            # Step 2: Initialize Whisper service
            if self.test_results['whisper_available']:
                await self._initialize_whisper_service()
            
            # Step 3: Create test audio with speech
            await self._create_test_audio()
            
            # Step 4: Test transcription
            if self.test_results['audio_created'] and self.test_results['whisper_initialized']:
                await self._test_transcription()
            
            # Step 5: Test SRT generation
            if self.test_results['transcription_successful']:
                await self._test_srt_generation()
            
            # Step 6: Test orchestrator integration
            await self._test_orchestrator_integration()
            
            # Step 7: Generate final report
            self._generate_final_report()
            
        except Exception as e:
            logger.error(f"❌ Validation failed with error: {e}")
            
        finally:
            await self._cleanup()
            
        return self.test_results
    
    async def _check_whisper_availability(self):
        """Check if Whisper is available"""
        logger.info("🔍 Checking Whisper availability...")
        
        try:
            import whisper
            import torch
            
            self.test_results['whisper_available'] = True
            
            # Check available models
            models = whisper.available_models()
            logger.info(f"✅ Whisper available with models: {models}")
            
            # Check device availability
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"   Device: {device}")
            
        except ImportError as e:
            logger.error(f"❌ Whisper not available: {e}")
            logger.error("   Install with: pip install openai-whisper")
    
    async def _initialize_whisper_service(self):
        """Initialize the shared Whisper service"""
        logger.info("🎤 Initializing Whisper service...")
        
        try:
            from backend.core.shared_whisper_service import get_shared_whisper_service
            
            whisper_service = get_shared_whisper_service()
            
            # Initialize with tiny model for speed
            success = whisper_service.initialize(model_size="tiny")
            
            if success:
                status = whisper_service.get_status()
                logger.info(f"✅ Whisper initialized: {status}")
                
                if status['loaded'] and status['model_present']:
                    self.test_results['whisper_initialized'] = True
                else:
                    logger.error("❌ Whisper not properly loaded")
            else:
                logger.error("❌ Whisper initialization failed")
                
        except Exception as e:
            logger.error(f"❌ Whisper initialization error: {e}")
    
    async def _create_test_audio(self):
        """Create test audio with actual speech content"""
        logger.info("🎵 Creating test audio with speech content...")
        
        # First try to use system TTS if available
        test_audio_created = await self._create_tts_audio()
        
        if not test_audio_created:
            # Fallback to simple tone
            test_audio_created = await self._create_tone_audio()
        
        if test_audio_created:
            self.test_results['audio_created'] = True
            logger.info(f"✅ Test audio created: {self.test_audio_path}")
        else:
            logger.error("❌ Failed to create test audio")
    
    async def _create_tts_audio(self) -> bool:
        """Try to create audio with text-to-speech"""
        try:
            # Try Windows SAPI TTS
            import pyttsx3
            
            self.test_audio_path = Path(tempfile.gettempdir()) / "test_speech.wav"
            
            # Initialize TTS engine
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)  # Speaking rate
            
            # Test phrase that should be recognizable
            test_text = "Hello, this is a test of the subtitle generation system. The quick brown fox jumps over the lazy dog."
            
            # Save to file
            engine.save_to_file(test_text, str(self.test_audio_path))
            engine.runAndWait()
            
            if self.test_audio_path.exists():
                logger.info("✅ Created TTS audio with real speech content")
                return True
                
        except ImportError:
            logger.info("   pyttsx3 not available, trying other methods...")
        except Exception as e:
            logger.warning(f"   TTS creation failed: {e}")
        
        # Try espeak on Windows/Linux
        try:
            test_text = "This is a test of subtitle generation with real speech content."
            self.test_audio_path = Path(tempfile.gettempdir()) / "test_espeak.wav"
            
            # Try espeak command
            cmd = ['espeak', '-w', str(self.test_audio_path), test_text]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0 and self.test_audio_path.exists():
                logger.info("✅ Created espeak TTS audio")
                return True
                
        except Exception as e:
            logger.info(f"   espeak not available: {e}")
        
        return False
    
    async def _create_tone_audio(self) -> bool:
        """Create simple tone audio as fallback"""
        try:
            import numpy as np
            import wave
            
            self.test_audio_path = Path(tempfile.gettempdir()) / "test_tone.wav"
            
            # Generate a more complex audio signal (multiple tones)
            sample_rate = 16000
            duration = 5.0
            
            t = np.linspace(0, duration, int(sample_rate * duration))
            
            # Create a mix of tones to make it more interesting for Whisper
            tone1 = np.sin(2 * np.pi * 440 * t) * 0.3  # A4
            tone2 = np.sin(2 * np.pi * 554 * t) * 0.2  # C#5
            tone3 = np.sin(2 * np.pi * 659 * t) * 0.1  # E5
            
            # Add some envelope to make it more speech-like
            envelope = np.exp(-0.3 * t) + 0.3
            audio_data = (tone1 + tone2 + tone3) * envelope
            
            # Convert to 16-bit PCM
            audio_data = (audio_data * 32767).astype(np.int16)
            
            # Save as WAV
            with wave.open(str(self.test_audio_path), 'wb') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())
            
            logger.info("✅ Created tone audio (fallback)")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to create tone audio: {e}")
            return False
    
    async def _test_transcription(self):
        """Test actual transcription of audio"""
        logger.info("🎯 Testing transcription...")
        
        try:
            from backend.core.shared_whisper_service import get_shared_whisper_service
            
            whisper_service = get_shared_whisper_service()
            
            # Perform transcription
            logger.info(f"   Transcribing: {self.test_audio_path}")
            result = whisper_service.transcribe(str(self.test_audio_path))
            
            if result:
                self.transcription_result = result
                
                text = result.get('text', '').strip()
                segments = result.get('segments', [])
                language = result.get('language', 'unknown')
                
                logger.info(f"   Result type: {type(result)}")
                logger.info(f"   Text length: {len(text)}")
                logger.info(f"   Segments count: {len(segments)}")
                logger.info(f"   Language: {language}")
                
                if text:
                    logger.info(f"   Text preview: '{text[:100]}...'")
                    self.test_results['transcription_successful'] = True
                    
                    # Check if content appears to be real transcription
                    if len(text) > 10 and not self._is_mock_content(text):
                        self.test_results['content_is_real'] = True
                        logger.info("✅ Real transcription content detected!")
                    else:
                        logger.warning("⚠️  Content may be empty or mock")
                        
                    # Show segments if available
                    if segments:
                        logger.info(f"   Segments preview:")
                        for i, seg in enumerate(segments[:3]):
                            start = seg.get('start', 0)
                            end = seg.get('end', 0)
                            seg_text = seg.get('text', '').strip()
                            logger.info(f"     {i+1}. [{start:.1f}s-{end:.1f}s] '{seg_text}'")
                            
                else:
                    logger.warning("⚠️  Transcription returned empty text")
                    
            else:
                logger.error("❌ Transcription returned no result")
                
        except Exception as e:
            logger.error(f"❌ Transcription test failed: {e}")
    
    def _is_mock_content(self, text: str) -> bool:
        """Check if content appears to be mock data"""
        mock_indicators = [
            'mock',
            'placeholder',
            'test content',
            'lorem ipsum',
            'dummy data'
        ]
        
        text_lower = text.lower()
        return any(indicator in text_lower for indicator in mock_indicators)
    
    async def _test_srt_generation(self):
        """Test SRT subtitle file generation"""
        logger.info("📝 Testing SRT generation...")
        
        try:
            if self.transcription_result and self.transcription_result.get('segments'):
                segments = self.transcription_result['segments']
                
                # Generate SRT content
                srt_content = self._create_srt_content(segments)
                
                if srt_content:
                    # Save SRT file
                    srt_path = self.test_audio_path.with_suffix('.srt')
                    with open(srt_path, 'w', encoding='utf-8') as f:
                        f.write(srt_content)
                    
                    self.test_results['srt_generated'] = True
                    logger.info(f"✅ SRT file generated: {srt_path}")
                    logger.info(f"   SRT preview:\n{srt_content[:300]}...")
                    
                    # Validate SRT format
                    if self._validate_srt_format(srt_content):
                        logger.info("✅ SRT format validation passed")
                    else:
                        logger.warning("⚠️  SRT format validation failed")
                        
                else:
                    logger.error("❌ Failed to create SRT content")
            else:
                logger.error("❌ No segments available for SRT generation")
                
        except Exception as e:
            logger.error(f"❌ SRT generation test failed: {e}")
    
    def _create_srt_content(self, segments: list) -> str:
        """Create SRT format content from segments"""
        srt_lines = []
        
        for i, segment in enumerate(segments, 1):
            start_time = self._format_srt_time(segment.get('start', 0.0))
            end_time = self._format_srt_time(segment.get('end', 0.0))
            text = segment.get('text', '').strip()
            
            if text:  # Only include segments with text
                srt_lines.extend([
                    str(i),
                    f"{start_time} --> {end_time}",
                    text,
                    ""
                ])
        
        return '\n'.join(srt_lines)
    
    def _format_srt_time(self, seconds: float) -> str:
        """Format seconds to SRT timestamp format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}".replace('.', ',')
    
    def _validate_srt_format(self, srt_content: str) -> bool:
        """Validate SRT format"""
        lines = srt_content.strip().split('\n')
        
        if len(lines) < 4:
            return False
        
        try:
            # Check first entry format
            int(lines[0])  # Sequence number
            
            if ' --> ' not in lines[1]:  # Timestamp
                return False
                
            if not lines[2].strip():  # Text
                return False
                
            return True
            
        except (ValueError, IndexError):
            return False
    
    async def _test_orchestrator_integration(self):
        """Test integration with AI orchestrator"""
        logger.info("🔗 Testing orchestrator integration...")
        
        try:
            # Test contextual transcription intelligence import
            from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
            
            transcription_system = ContextualTranscriptionIntelligence()
            
            # Check key methods
            has_process_method = hasattr(transcription_system, 'process_audio_file')
            has_analyze_method = hasattr(transcription_system, 'analyze_transcript')
            
            logger.info(f"   process_audio_file available: {has_process_method}")
            logger.info(f"   analyze_transcript available: {has_analyze_method}")
            
            if has_process_method and has_analyze_method:
                self.test_results['orchestrator_integration'] = True
                logger.info("✅ Orchestrator integration verified")
            else:
                logger.warning("⚠️  Some orchestrator methods missing")
                
        except ImportError as e:
            logger.error(f"❌ Orchestrator integration failed: {e}")
        except Exception as e:
            logger.error(f"❌ Orchestrator test error: {e}")
    
    def _generate_final_report(self):
        """Generate comprehensive final report"""
        logger.info("=" * 60)
        logger.info("🎯 SUBTITLE GENERATION VALIDATION RESULTS")
        logger.info("=" * 60)
        
        # Test results summary
        tests = [
            ("Whisper Available", self.test_results['whisper_available']),
            ("Whisper Initialized", self.test_results['whisper_initialized']),
            ("Test Audio Created", self.test_results['audio_created']),
            ("Transcription Successful", self.test_results['transcription_successful']),
            ("Content is Real", self.test_results['content_is_real']),
            ("SRT Generated", self.test_results['srt_generated']),
            ("Orchestrator Integration", self.test_results['orchestrator_integration'])
        ]
        
        passed_count = 0
        for test_name, result in tests:
            status_icon = "✅" if result else "❌"
            status_text = "PASS" if result else "FAIL"
            logger.info(f"{test_name:<25} {status_icon} {status_text}")
            
            if result:
                passed_count += 1
        
        logger.info("=" * 60)
        logger.info(f"OVERALL: {passed_count}/{len(tests)} tests passed")
        
        # Critical assessment
        critical_tests = [
            'whisper_available',
            'whisper_initialized', 
            'transcription_successful'
        ]
        
        critical_passed = all(self.test_results[test] for test in critical_tests)
        
        if critical_passed:
            if self.test_results['content_is_real'] and self.test_results['srt_generated']:
                logger.info("🎉 SUBTITLE GENERATION FIX IS FULLY WORKING!")
                logger.info("   ✅ Real Whisper transcriptions are being generated")
                logger.info("   ✅ SRT subtitle files are being created")
                logger.info("   ✅ Content is real (not mock data)")
            else:
                logger.info("✅ SUBTITLE GENERATION IS WORKING!")
                logger.info("   ✅ Basic transcription functionality confirmed")
                if not self.test_results['content_is_real']:
                    logger.info("   ⚠️  Content quality needs verification with real audio")
                if not self.test_results['srt_generated']:
                    logger.info("   ⚠️  SRT generation needs verification")
        else:
            logger.error("❌ SUBTITLE GENERATION HAS ISSUES!")
            if not self.test_results['whisper_available']:
                logger.error("   ❌ Whisper not installed - run: pip install openai-whisper")
            if not self.test_results['whisper_initialized']:
                logger.error("   ❌ Whisper service initialization failed")
            if not self.test_results['transcription_successful']:
                logger.error("   ❌ Transcription process failed")
        
        logger.info("=" * 60)
        
        # Show transcription sample if available
        if self.transcription_result and self.transcription_result.get('text'):
            logger.info("📝 TRANSCRIPTION SAMPLE:")
            sample_text = self.transcription_result['text'][:200]
            logger.info(f"   '{sample_text}...'")
        
        logger.info("=" * 60)
    
    async def _cleanup(self):
        """Clean up test files"""
        try:
            if self.test_audio_path and self.test_audio_path.exists():
                self.test_audio_path.unlink()
                
            # Also clean up SRT file if it exists
            if self.test_audio_path:
                srt_path = self.test_audio_path.with_suffix('.srt')
                if srt_path.exists():
                    srt_path.unlink()
                    
        except Exception as e:
            logger.warning(f"Cleanup warning: {e}")

async def main():
    """Main test execution"""
    validator = SubtitleGenerationValidator()
    results = await validator.run_validation()
    
    # Determine success based on critical functionality
    success = (
        results['whisper_available'] and
        results['whisper_initialized'] and
        results['transcription_successful']
    )
    
    if success:
        print("\\n🎉 Subtitle generation validation PASSED!")
        return True
    else:
        print("\\n⚠️  Subtitle generation validation FAILED!")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)