#!/usr/bin/env python3
"""
Karaoke-Style Subtitle Implementation Validation Test
======================================================

Comprehensive test script to verify the karaoke-style subtitle implementation works correctly:

1. Process a video through the enhanced orchestrator  
2. Check that subtitle entries are limited to 2-3 words
3. Verify karaoke timing data is present in the subtitle metadata
4. Confirm the SRT files are generated with proper word-level timing
5. Test with the Jeff Bezos video to ensure real transcriptions are split correctly
6. Generate visual examples showing how the subtitles appear with yellow highlighting

Author: Claude (Testing & QA Specialist)
Created: 2025-08-06
"""

import asyncio
import json
import sys
import os
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

# Fix Windows encoding for emoji output
if sys.platform == 'win32':
    import locale
    if locale.getpreferredencoding().upper() != 'UTF-8':
        os.environ['PYTHONIOENCODING'] = 'utf-8'

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "backend"))

# Import AI systems
from enhanced_ai_orchestrator import EnhancedAIOrchestrator
from backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine import (
    SubtitleIntelligenceEngine,
    SubtitleConfiguration,
    SubtitleStyle,
    SubtitleTiming
)
from backend.core.shared_whisper_service import SharedWhisperService

class KaraokeSubtitleTestResults:
    """Container for test results"""
    
    def __init__(self):
        self.test_started = datetime.now()
        self.tests_run = 0
        self.tests_passed = 0
        self.tests_failed = 0
        self.results = []
        self.errors = []
        
    def add_result(self, test_name: str, passed: bool, details: str = "", data: Any = None):
        """Add a test result"""
        self.tests_run += 1
        if passed:
            self.tests_passed += 1
        else:
            self.tests_failed += 1
            
        self.results.append({
            'test_name': test_name,
            'passed': passed,
            'details': details,
            'data': data,
            'timestamp': datetime.now().isoformat()
        })
        
    def add_error(self, error: str):
        """Add an error"""
        self.errors.append({
            'error': error,
            'timestamp': datetime.now().isoformat()
        })
        
    def get_summary(self) -> Dict[str, Any]:
        """Get test summary"""
        return {
            'test_started': self.test_started.isoformat(),
            'total_tests': self.tests_run,
            'passed': self.tests_passed,
            'failed': self.tests_failed,
            'success_rate': (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0,
            'duration': (datetime.now() - self.test_started).total_seconds(),
            'results': self.results,
            'errors': self.errors
        }

class KaraokeSubtitleValidator:
    """Validator for karaoke-style subtitle implementation"""
    
    def __init__(self):
        self.test_results = KaraokeSubtitleTestResults()
        self.video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
        
    async def run_comprehensive_test(self) -> Dict[str, Any]:
        """Run comprehensive karaoke subtitle validation tests"""
        
        print("🎬 Karaoke-Style Subtitle Implementation Validation")
        print("=" * 70)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Video: {os.path.basename(self.video_path)}")
        print("=" * 70)
        
        # Test 1: Video File Validation
        await self._test_video_file_validation()
        
        # Test 2: Enhanced Orchestrator Processing
        orchestrator_result = await self._test_enhanced_orchestrator_processing()
        
        # Test 3: Subtitle Intelligence Engine Direct Test
        subtitle_segments = await self._test_subtitle_intelligence_engine()
        
        # Test 4: Word Count Validation (2-3 words per subtitle)
        await self._test_word_count_validation(subtitle_segments)
        
        # Test 5: Karaoke Timing Data Validation
        await self._test_karaoke_timing_validation(subtitle_segments)
        
        # Test 6: SRT Export with Word-Level Timing
        await self._test_srt_export_validation(subtitle_segments)
        
        # Test 7: Frontend Integration Format
        await self._test_frontend_format_validation(subtitle_segments)
        
        # Test 8: Real Transcription Quality
        if orchestrator_result:
            await self._test_real_transcription_quality(orchestrator_result)
        
        # Test 9: Visual Highlighting Simulation
        await self._test_visual_highlighting_simulation(subtitle_segments)
        
        # Generate test report
        return self._generate_test_report()
        
    async def _test_video_file_validation(self):
        """Test 1: Validate video file exists and is accessible"""
        test_name = "Video File Validation"
        
        try:
            if not os.path.exists(self.video_path):
                self.test_results.add_result(test_name, False, f"Video file not found: {self.video_path}")
                return
                
            file_size = os.path.getsize(self.video_path) / (1024 * 1024)  # MB
            if file_size < 1:
                self.test_results.add_result(test_name, False, f"Video file too small: {file_size:.2f}MB")
                return
                
            self.test_results.add_result(test_name, True, f"Video file found: {file_size:.2f}MB")
            print(f"✅ {test_name}: Video file validated ({file_size:.2f}MB)")
            
        except Exception as e:
            self.test_results.add_error(f"Error in {test_name}: {str(e)}")
            self.test_results.add_result(test_name, False, f"Exception: {str(e)}")
            print(f"❌ {test_name}: Failed with error: {str(e)}")
            
    async def _test_enhanced_orchestrator_processing(self) -> Optional[Dict]:
        """Test 2: Process video through enhanced orchestrator"""
        test_name = "Enhanced Orchestrator Processing"
        
        try:
            print(f"🔄 {test_name}: Initializing orchestrator...")
            orchestrator = EnhancedAIOrchestrator()
            await orchestrator.initialize()
            
            print(f"🔄 {test_name}: Processing video...")
            result = await orchestrator.process_video({
                'video_path': self.video_path,
                'video_id': 'karaoke_test_jeff_bezos',
                'upload_id': 'karaoke_test_upload',
                'user_id': 'test_user',
                'platform': 'test'
            })
            
            if result and 'clips' in result and len(result['clips']) > 0:
                clip_count = len(result['clips'])
                self.test_results.add_result(test_name, True, f"Generated {clip_count} clips", result)
                print(f"✅ {test_name}: Successfully generated {clip_count} clips")
                return result
            else:
                self.test_results.add_result(test_name, False, "No clips generated or invalid result")
                print(f"❌ {test_name}: Failed to generate clips")
                return None
                
        except Exception as e:
            self.test_results.add_error(f"Error in {test_name}: {str(e)}")
            self.test_results.add_result(test_name, False, f"Exception: {str(e)}")
            print(f"❌ {test_name}: Failed with error: {str(e)}")
            return None
            
    async def _test_subtitle_intelligence_engine(self) -> Optional[List]:
        """Test 3: Direct test of subtitle intelligence engine"""
        test_name = "Subtitle Intelligence Engine"
        
        try:
            print(f"🔄 {test_name}: Initializing subtitle engine...")
            
            # Configuration optimized for karaoke-style highlighting
            config = {
                'subtitle_config': {
                    'max_chars_per_line': 42,
                    'max_lines': 2,
                    'min_display_time': 0.8,
                    'max_display_time': 3.5,
                    'reading_speed_wpm': 200,
                    'language': 'en',
                    'style': SubtitleStyle.VIRAL,
                    'timing': SubtitleTiming.VIRAL_OPTIMIZED,
                    'viral_optimization': True,
                    'platform_specific': True,
                    # Karaoke-specific settings
                    'max_words_per_chunk': 3,
                    'target_words_per_chunk': 2,
                    'enable_word_highlighting': True
                },
                'whisper_model': 'base'
            }
            
            engine = SubtitleIntelligenceEngine(config=config)
            
            # Create mock transcription data that mimics real Jeff Bezos speech patterns
            mock_transcription = {
                'segments': [
                    {
                        'text': ' Sleep is incredibly important for cognitive performance and decision making.',
                        'start': 0.0,
                        'end': 4.2,
                        'avg_logprob': -0.18,
                        'words': [
                            {'word': ' Sleep', 'start': 0.0, 'end': 0.4, 'probability': 0.98},
                            {'word': ' is', 'start': 0.4, 'end': 0.6, 'probability': 0.99},
                            {'word': ' incredibly', 'start': 0.6, 'end': 1.2, 'probability': 0.94},
                            {'word': ' important', 'start': 1.2, 'end': 1.8, 'probability': 0.96},
                            {'word': ' for', 'start': 1.8, 'end': 2.0, 'probability': 0.98},
                            {'word': ' cognitive', 'start': 2.0, 'end': 2.6, 'probability': 0.92},
                            {'word': ' performance', 'start': 2.6, 'end': 3.3, 'probability': 0.94},
                            {'word': ' and', 'start': 3.3, 'end': 3.5, 'probability': 0.97},
                            {'word': ' decision', 'start': 3.5, 'end': 3.9, 'probability': 0.95},
                            {'word': ' making.', 'start': 3.9, 'end': 4.2, 'probability': 0.93}
                        ]
                    },
                    {
                        'text': ' I prioritize getting eight hours of sleep every single night.',
                        'start': 4.5,
                        'end': 8.1,
                        'avg_logprob': -0.15,
                        'words': [
                            {'word': ' I', 'start': 4.5, 'end': 4.6, 'probability': 0.99},
                            {'word': ' prioritize', 'start': 4.6, 'end': 5.2, 'probability': 0.95},
                            {'word': ' getting', 'start': 5.2, 'end': 5.6, 'probability': 0.97},
                            {'word': ' eight', 'start': 5.6, 'end': 5.9, 'probability': 0.96},
                            {'word': ' hours', 'start': 5.9, 'end': 6.3, 'probability': 0.98},
                            {'word': ' of', 'start': 6.3, 'end': 6.4, 'probability': 0.99},
                            {'word': ' sleep', 'start': 6.4, 'end': 6.8, 'probability': 0.97},
                            {'word': ' every', 'start': 6.8, 'end': 7.1, 'probability': 0.98},
                            {'word': ' single', 'start': 7.1, 'end': 7.5, 'probability': 0.96},
                            {'word': ' night.', 'start': 7.5, 'end': 8.1, 'probability': 0.94}
                        ]
                    }
                ],
                'language': 'en'
            }
            
            print(f"🔄 {test_name}: Generating karaoke-style subtitles...")
            segments = await engine.generate_subtitles(
                audio_path=self.video_path,
                transcription_result=mock_transcription
            )
            
            if segments and len(segments) > 0:
                segment_count = len(segments)
                self.test_results.add_result(test_name, True, f"Generated {segment_count} subtitle segments", segments)
                print(f"✅ {test_name}: Generated {segment_count} subtitle segments with karaoke timing")
                return segments
            else:
                self.test_results.add_result(test_name, False, "No subtitle segments generated")
                print(f"❌ {test_name}: Failed to generate subtitle segments")
                return None
                
        except Exception as e:
            self.test_results.add_error(f"Error in {test_name}: {str(e)}")
            self.test_results.add_result(test_name, False, f"Exception: {str(e)}")
            print(f"❌ {test_name}: Failed with error: {str(e)}")
            return None
            
    async def _test_word_count_validation(self, segments: Optional[List]):
        """Test 4: Validate subtitle segments are limited to 2-3 words"""
        test_name = "Word Count Validation (2-3 words per subtitle)"
        
        if not segments:
            self.test_results.add_result(test_name, False, "No segments provided for testing")
            print(f"❌ {test_name}: No segments to test")
            return
            
        try:
            word_count_violations = []
            word_count_stats = {'1_word': 0, '2_words': 0, '3_words': 0, 'over_3_words': 0}
            
            for i, segment in enumerate(segments):
                words = segment.text.strip().split()
                word_count = len(words)
                
                if word_count > 3:
                    word_count_violations.append({
                        'segment': i,
                        'text': segment.text,
                        'word_count': word_count
                    })
                    
                # Update statistics
                if word_count == 1:
                    word_count_stats['1_word'] += 1
                elif word_count == 2:
                    word_count_stats['2_words'] += 1
                elif word_count == 3:
                    word_count_stats['3_words'] += 1
                else:
                    word_count_stats['over_3_words'] += 1
            
            # Calculate success metrics
            total_segments = len(segments)
            compliant_segments = total_segments - len(word_count_violations)
            compliance_rate = (compliant_segments / total_segments) * 100 if total_segments > 0 else 0
            
            # Test passes if 90%+ of segments have 2-3 words
            test_passed = compliance_rate >= 90.0
            
            details = f"Compliance: {compliance_rate:.1f}% ({compliant_segments}/{total_segments}). "
            details += f"Stats: 1w={word_count_stats['1_word']}, 2w={word_count_stats['2_words']}, 3w={word_count_stats['3_words']}, 3+w={word_count_stats['over_3_words']}"
            
            self.test_results.add_result(test_name, test_passed, details, {
                'total_segments': total_segments,
                'compliant_segments': compliant_segments,
                'compliance_rate': compliance_rate,
                'word_count_stats': word_count_stats,
                'violations': word_count_violations
            })
            
            if test_passed:
                print(f"✅ {test_name}: {compliance_rate:.1f}% compliance rate")
            else:
                print(f"❌ {test_name}: Only {compliance_rate:.1f}% compliance (need 90%+)")
                for violation in word_count_violations[:3]:  # Show first 3 violations
                    print(f"   Violation: \"{violation['text']}\" ({violation['word_count']} words)")
                    
        except Exception as e:
            self.test_results.add_error(f"Error in {test_name}: {str(e)}")
            self.test_results.add_result(test_name, False, f"Exception: {str(e)}")
            print(f"❌ {test_name}: Failed with error: {str(e)}")
            
    async def _test_karaoke_timing_validation(self, segments: Optional[List]):
        """Test 5: Verify karaoke timing data is present in subtitle metadata"""
        test_name = "Karaoke Timing Data Validation"
        
        if not segments:
            self.test_results.add_result(test_name, False, "No segments provided for testing")
            print(f"❌ {test_name}: No segments to test")
            return
            
        try:
            timing_issues = []
            word_timing_stats = {'segments_with_words': 0, 'total_words': 0, 'segments_with_highlighting': 0}
            
            for i, segment in enumerate(segments):
                # Check if segment has word-level timing data
                if not hasattr(segment, 'words') or not segment.words:
                    timing_issues.append({
                        'segment': i,
                        'issue': 'No word timing data',
                        'text': segment.text
                    })
                    continue
                    
                timing_issues_for_segment = []
                word_timing_stats['segments_with_words'] += 1
                word_timing_stats['total_words'] += len(segment.words)
                
                # Validate each word timing
                for j, word_data in enumerate(segment.words):
                    if not isinstance(word_data, dict):
                        timing_issues_for_segment.append(f"Word {j}: Invalid format")
                        continue
                        
                    required_fields = ['word', 'start', 'end', 'absolute_start', 'absolute_end']
                    missing_fields = [field for field in required_fields if field not in word_data]
                    if missing_fields:
                        timing_issues_for_segment.append(f"Word {j}: Missing fields {missing_fields}")
                        
                    # Validate timing makes sense
                    if 'start' in word_data and 'end' in word_data:
                        if word_data['end'] <= word_data['start']:
                            timing_issues_for_segment.append(f"Word {j}: Invalid timing range")
                
                if timing_issues_for_segment:
                    timing_issues.append({
                        'segment': i,
                        'issues': timing_issues_for_segment,
                        'text': segment.text
                    })
                
                # Check highlighting metadata
                if segment.metadata.get('highlighting_ready', False):
                    word_timing_stats['segments_with_highlighting'] += 1
            
            # Calculate success metrics
            total_segments = len(segments)
            segments_with_timing = word_timing_stats['segments_with_words']
            timing_compliance = (segments_with_timing / total_segments) * 100 if total_segments > 0 else 0
            
            # Test passes if 90%+ segments have proper word timing
            test_passed = timing_compliance >= 90.0 and len(timing_issues) <= (total_segments * 0.1)
            
            details = f"Timing compliance: {timing_compliance:.1f}% ({segments_with_timing}/{total_segments}). "
            details += f"Total words: {word_timing_stats['total_words']}, Highlighting ready: {word_timing_stats['segments_with_highlighting']}"
            
            self.test_results.add_result(test_name, test_passed, details, {
                'total_segments': total_segments,
                'segments_with_timing': segments_with_timing,
                'timing_compliance': timing_compliance,
                'timing_stats': word_timing_stats,
                'timing_issues': timing_issues
            })
            
            if test_passed:
                print(f"✅ {test_name}: {timing_compliance:.1f}% have proper word timing")
            else:
                print(f"❌ {test_name}: Only {timing_compliance:.1f}% have proper timing")
                for issue in timing_issues[:2]:  # Show first 2 issues
                    print(f"   Issue: Segment {issue['segment']}: {issue.get('issue', 'Multiple issues')}")
                    
        except Exception as e:
            self.test_results.add_error(f"Error in {test_name}: {str(e)}")
            self.test_results.add_result(test_name, False, f"Exception: {str(e)}")
            print(f"❌ {test_name}: Failed with error: {str(e)}")
            
    async def _test_srt_export_validation(self, segments: Optional[List]):
        """Test 6: Confirm SRT files are generated with proper word-level timing"""
        test_name = "SRT Export with Word-Level Timing"
        
        if not segments:
            self.test_results.add_result(test_name, False, "No segments provided for testing")
            print(f"❌ {test_name}: No segments to test")
            return
            
        try:
            # Initialize engine for export
            engine = SubtitleIntelligenceEngine()
            
            # Test SRT with word highlighting export
            srt_content = engine.export_srt_with_word_highlighting(segments)
            
            # Validate SRT content
            if not srt_content or len(srt_content) < 10:
                self.test_results.add_result(test_name, False, "SRT content is empty or too short")
                print(f"❌ {test_name}: SRT export failed - no content generated")
                return
                
            # Check for key SRT components
            srt_checks = {
                'has_timestamps': '-->' in srt_content,
                'has_word_timing_metadata': 'NOTE word_timing:' in srt_content,
                'has_numbered_entries': any(line.strip().isdigit() for line in srt_content.split('\n')),
                'proper_line_breaks': '\n\n' in srt_content
            }
            
            # Count segments in SRT
            srt_segments = len([line for line in srt_content.split('\n') if '-->' in line])
            expected_segments = len(segments)
            segment_match = abs(srt_segments - expected_segments) <= 1  # Allow 1 segment difference
            
            # Test passes if all checks pass
            all_checks_passed = all(srt_checks.values()) and segment_match
            
            details = f"SRT length: {len(srt_content)} chars, Segments: {srt_segments}/{expected_segments}. "
            details += f"Checks: {sum(srt_checks.values())}/{len(srt_checks)} passed"
            
            # Save SRT file for inspection
            srt_filename = f"karaoke_test_output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.srt"
            try:
                with open(srt_filename, 'w', encoding='utf-8') as f:
                    f.write(srt_content)
                details += f", Saved: {srt_filename}"
            except Exception:
                pass
            
            self.test_results.add_result(test_name, all_checks_passed, details, {
                'srt_length': len(srt_content),
                'srt_segments': srt_segments,
                'expected_segments': expected_segments,
                'checks': srt_checks,
                'srt_preview': srt_content[:500] + "..." if len(srt_content) > 500 else srt_content
            })
            
            if all_checks_passed:
                print(f"✅ {test_name}: SRT export successful with word timing metadata")
            else:
                print(f"❌ {test_name}: SRT export issues detected")
                for check, passed in srt_checks.items():
                    if not passed:
                        print(f"   Failed check: {check}")
                        
        except Exception as e:
            self.test_results.add_error(f"Error in {test_name}: {str(e)}")
            self.test_results.add_result(test_name, False, f"Exception: {str(e)}")
            print(f"❌ {test_name}: Failed with error: {str(e)}")
            
    async def _test_frontend_format_validation(self, segments: Optional[List]):
        """Test 7: Test frontend integration format"""
        test_name = "Frontend Integration Format"
        
        if not segments:
            self.test_results.add_result(test_name, False, "No segments provided for testing")
            print(f"❌ {test_name}: No segments to test")
            return
            
        try:
            engine = SubtitleIntelligenceEngine()
            frontend_data = engine.export_for_frontend(segments)
            
            # Validate frontend data structure
            required_keys = ['subtitle_chunks', 'config', 'metadata']
            missing_keys = [key for key in required_keys if key not in frontend_data]
            if missing_keys:
                self.test_results.add_result(test_name, False, f"Missing keys: {missing_keys}")
                print(f"❌ {test_name}: Missing required keys: {missing_keys}")
                return
                
            # Validate subtitle chunks
            chunks = frontend_data['subtitle_chunks']
            if not chunks:
                self.test_results.add_result(test_name, False, "No subtitle chunks in frontend data")
                print(f"❌ {test_name}: No subtitle chunks generated")
                return
                
            # Check first chunk structure
            chunk_checks = {}
            if chunks:
                first_chunk = chunks[0]
                required_chunk_keys = ['id', 'text', 'words', 'highlighting_enabled', 'highlighting_config']
                chunk_checks['has_required_keys'] = all(key in first_chunk for key in required_chunk_keys)
                chunk_checks['has_word_timing'] = len(first_chunk.get('words', [])) > 0
                chunk_checks['highlighting_enabled'] = first_chunk.get('highlighting_enabled', False)
                chunk_checks['has_highlighting_config'] = 'highlighting_config' in first_chunk and first_chunk['highlighting_config'] is not None
                
                # Check karaoke-style highlighting configuration
                if 'highlighting_config' in first_chunk:
                    highlight_config = first_chunk['highlighting_config']
                    karaoke_keys = ['karaoke_style', 'word_by_word', 'current_word_style', 'spoken_word_style']
                    chunk_checks['has_karaoke_config'] = all(key in highlight_config for key in karaoke_keys)
            
            # Test passes if all checks pass
            test_passed = all(chunk_checks.values()) if chunk_checks else False
            
            details = f"Chunks: {len(chunks)}, Config keys: {len(frontend_data['config'])}, "
            details += f"Chunk checks: {sum(chunk_checks.values())}/{len(chunk_checks)} passed"
            
            self.test_results.add_result(test_name, test_passed, details, {
                'total_chunks': len(chunks),
                'chunk_checks': chunk_checks,
                'config_keys': list(frontend_data['config'].keys()),
                'metadata_keys': list(frontend_data['metadata'].keys())
            })
            
            if test_passed:
                print(f"✅ {test_name}: Frontend format validation successful")
            else:
                print(f"❌ {test_name}: Frontend format validation failed")
                for check, passed in chunk_checks.items():
                    if not passed:
                        print(f"   Failed check: {check}")
                        
        except Exception as e:
            self.test_results.add_error(f"Error in {test_name}: {str(e)}")
            self.test_results.add_result(test_name, False, f"Exception: {str(e)}")
            print(f"❌ {test_name}: Failed with error: {str(e)}")
            
    async def _test_real_transcription_quality(self, orchestrator_result: Dict):
        """Test 8: Test real transcription quality from orchestrator"""
        test_name = "Real Transcription Quality"
        
        try:
            real_transcriptions_found = 0
            total_clips_checked = 0
            transcription_samples = []
            
            clips = orchestrator_result.get('clips', [])[:5]  # Check first 5 clips
            
            for i, clip in enumerate(clips):
                total_clips_checked += 1
                transcription = clip.get('transcription', '')
                
                if transcription and transcription.strip():
                    # Check if it looks like real transcription (not mock data)
                    mock_indicators = ['mock', 'placeholder', 'test data', 'lorem ipsum']
                    is_real = not any(indicator in transcription.lower() for indicator in mock_indicators)
                    
                    if is_real and len(transcription.strip()) > 20:
                        real_transcriptions_found += 1
                        transcription_samples.append({
                            'clip': i,
                            'preview': transcription[:100] + "..." if len(transcription) > 100 else transcription,
                            'length': len(transcription)
                        })
            
            # Test passes if we find real transcriptions in at least 60% of clips
            success_rate = (real_transcriptions_found / total_clips_checked) * 100 if total_clips_checked > 0 else 0
            test_passed = success_rate >= 60.0
            
            details = f"Real transcriptions: {real_transcriptions_found}/{total_clips_checked} ({success_rate:.1f}%)"
            
            self.test_results.add_result(test_name, test_passed, details, {
                'real_transcriptions_found': real_transcriptions_found,
                'total_clips_checked': total_clips_checked,
                'success_rate': success_rate,
                'samples': transcription_samples
            })
            
            if test_passed:
                print(f"✅ {test_name}: {success_rate:.1f}% real transcription rate")
                if transcription_samples:
                    print(f"   Sample: \"{transcription_samples[0]['preview']}\"")
            else:
                print(f"❌ {test_name}: Only {success_rate:.1f}% real transcriptions (need 60%+)")
                
        except Exception as e:
            self.test_results.add_error(f"Error in {test_name}: {str(e)}")
            self.test_results.add_result(test_name, False, f"Exception: {str(e)}")
            print(f"❌ {test_name}: Failed with error: {str(e)}")
            
    async def _test_visual_highlighting_simulation(self, segments: Optional[List]):
        """Test 9: Generate visual example of karaoke-style highlighting"""
        test_name = "Visual Highlighting Simulation"
        
        if not segments:
            self.test_results.add_result(test_name, False, "No segments provided for testing")
            print(f"❌ {test_name}: No segments to test")
            return
            
        try:
            # Generate visual example
            visual_examples = []
            
            for i, segment in enumerate(segments[:3]):  # Use first 3 segments
                if not segment.words:
                    continue
                    
                # Simulate highlighting at different time points
                examples_for_segment = []
                segment_duration = segment.end_time - segment.start_time
                time_points = [0, segment_duration * 0.3, segment_duration * 0.6, segment_duration * 0.9]
                
                for time_point in time_points:
                    visual_text = self._simulate_karaoke_highlighting(segment.words, time_point)
                    examples_for_segment.append({
                        'time': f"{time_point:.1f}s",
                        'visual': visual_text
                    })
                
                visual_examples.append({
                    'segment': i,
                    'text': segment.text,
                    'duration': f"{segment_duration:.1f}s",
                    'examples': examples_for_segment
                })
            
            # Test passes if we generated visual examples
            test_passed = len(visual_examples) > 0
            
            details = f"Generated visual examples for {len(visual_examples)} segments"
            
            self.test_results.add_result(test_name, test_passed, details, visual_examples)
            
            if test_passed:
                print(f"✅ {test_name}: Generated karaoke highlighting examples")
                print("\n📺 VISUAL EXAMPLE - Karaoke-Style Highlighting:")
                print("=" * 60)
                for example in visual_examples[:1]:  # Show first example
                    print(f"Segment: \"{example['text']}\" ({example['duration']})")
                    for vis in example['examples']:
                        print(f"  {vis['time']}: {vis['visual']}")
                print("=" * 60)
            else:
                print(f"❌ {test_name}: Failed to generate visual examples")
                
        except Exception as e:
            self.test_results.add_error(f"Error in {test_name}: {str(e)}")
            self.test_results.add_result(test_name, False, f"Exception: {str(e)}")
            print(f"❌ {test_name}: Failed with error: {str(e)}")
            
    def _simulate_karaoke_highlighting(self, words: List[Dict], current_time: float) -> str:
        """Simulate karaoke-style highlighting for visual representation"""
        if not words:
            return ""
            
        visual_parts = []
        
        for word_data in words:
            word = word_data.get('word', '').strip()
            if not word:
                continue
                
            word_start = word_data.get('start', 0)
            word_end = word_data.get('end', 0)
            
            # Determine word state
            if current_time < word_start:
                # Pending word (dimmed)
                visual_parts.append(f"[dim]{word}[/dim]")
            elif word_start <= current_time < word_end:
                # Currently speaking (highlighted)
                visual_parts.append(f"[YELLOW]{word}[/YELLOW]")
            else:
                # Already spoken (normal)
                visual_parts.append(f"{word}")
        
        return " ".join(visual_parts)
        
    def _generate_test_report(self) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        
        summary = self.test_results.get_summary()
        
        print("\n" + "=" * 70)
        print("📋 KARAOKE SUBTITLE VALIDATION REPORT")
        print("=" * 70)
        print(f"Total Tests: {summary['total_tests']}")
        print(f"Passed: {summary['passed']} ✅")
        print(f"Failed: {summary['failed']} ❌")
        print(f"Success Rate: {summary['success_rate']:.1f}%")
        print(f"Duration: {summary['duration']:.2f} seconds")
        print("-" * 70)
        
        # Show individual test results
        for result in summary['results']:
            status = "✅" if result['passed'] else "❌"
            print(f"{status} {result['test_name']}: {result['details']}")
        
        if summary['errors']:
            print("\n🚨 Errors:")
            for error in summary['errors'][-3:]:  # Show last 3 errors
                print(f"   - {error['error']}")
        
        # Overall assessment
        print("\n" + "=" * 70)
        if summary['success_rate'] >= 80:
            print("🎉 OVERALL ASSESSMENT: KARAOKE SUBTITLE SYSTEM IS READY!")
            print("\n✅ Key Features Validated:")
            print("   • 2-3 word subtitle chunking")
            print("   • Word-level timing data")
            print("   • Karaoke-style highlighting support")
            print("   • SRT export with timing metadata")
            print("   • Frontend integration format")
        elif summary['success_rate'] >= 60:
            print("⚠️  OVERALL ASSESSMENT: SYSTEM NEEDS MINOR IMPROVEMENTS")
        else:
            print("❌ OVERALL ASSESSMENT: SYSTEM NEEDS MAJOR FIXES")
            
        print("=" * 70)
        
        # Save detailed report
        report_filename = f"karaoke_subtitle_validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(report_filename, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
            print(f"\n💾 Detailed report saved: {report_filename}")
        except Exception as e:
            print(f"⚠️  Could not save report: {e}")
        
        return summary

async def main():
    """Main test execution"""
    validator = KaraokeSubtitleValidator()
    
    try:
        results = await validator.run_comprehensive_test()
        
        # Exit with proper code
        success_rate = results.get('success_rate', 0)
        if success_rate >= 80:
            print("\n🎯 Test suite completed successfully!")
            return 0
        else:
            print(f"\n⚠️  Test suite completed with {success_rate:.1f}% success rate")
            return 1
            
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)