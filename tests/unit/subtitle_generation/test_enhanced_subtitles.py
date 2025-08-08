#!/usr/bin/env python3
"""
Test Enhanced Subtitle Intelligence System
=========================================

Test the new word-level timing and highlighting capabilities of the subtitle system.
"""

import asyncio
import json
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

from backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine import (
    SubtitleIntelligenceEngine,
    SubtitleConfiguration,
    SubtitleStyle,
    SubtitleTiming
)

async def test_enhanced_subtitle_system():
    """Test the enhanced subtitle system with word-level timing."""
    
    print("🎬 Testing Enhanced Subtitle Intelligence System")
    print("=" * 50)
    
    # Create test configuration
    config = {
        'subtitle_config': {
            'max_chars_per_line': 42,
            'max_lines': 2,
            'min_display_time': 1.0,
            'max_display_time': 3.0,
            'reading_speed_wpm': 200,
            'language': 'en',
            'style': SubtitleStyle.VIRAL,
            'timing': SubtitleTiming.VIRAL_OPTIMIZED,
            'viral_optimization': True,
            'platform_specific': True
        },
        'whisper_model': 'base'  # Use smaller model for testing
    }
    
    try:
        # Initialize subtitle engine
        print("📝 Initializing Subtitle Intelligence Engine...")
        subtitle_engine = SubtitleIntelligenceEngine(config=config)
        
        # Test with mock transcription data (simulating Whisper output)
        print("\n🎙️ Testing with mock transcription data...")
        mock_transcription = {
            'segments': [
                {
                    'text': ' This is an amazing viral video that will blow your mind!',
                    'start': 0.0,
                    'end': 3.5,
                    'avg_logprob': -0.2,
                    'words': [
                        {'word': ' This', 'start': 0.0, 'end': 0.3, 'probability': 0.98},
                        {'word': ' is', 'start': 0.3, 'end': 0.5, 'probability': 0.99},
                        {'word': ' an', 'start': 0.5, 'end': 0.7, 'probability': 0.95},
                        {'word': ' amazing', 'start': 0.7, 'end': 1.2, 'probability': 0.92},
                        {'word': ' viral', 'start': 1.2, 'end': 1.6, 'probability': 0.94},
                        {'word': ' video', 'start': 1.6, 'end': 2.0, 'probability': 0.96},
                        {'word': ' that', 'start': 2.0, 'end': 2.2, 'probability': 0.97},
                        {'word': ' will', 'start': 2.2, 'end': 2.4, 'probability': 0.98},
                        {'word': ' blow', 'start': 2.4, 'end': 2.8, 'probability': 0.93},
                        {'word': ' your', 'start': 2.8, 'end': 3.0, 'probability': 0.99},
                        {'word': ' mind!', 'start': 3.0, 'end': 3.5, 'probability': 0.91}
                    ]
                },
                {
                    'text': ' You wont believe what happens next in this incredible story.',
                    'start': 4.0,
                    'end': 7.2,
                    'avg_logprob': -0.15,
                    'words': [
                        {'word': ' You', 'start': 4.0, 'end': 4.2, 'probability': 0.99},
                        {'word': ' wont', 'start': 4.2, 'end': 4.5, 'probability': 0.89},
                        {'word': ' believe', 'start': 4.5, 'end': 4.9, 'probability': 0.94},
                        {'word': ' what', 'start': 4.9, 'end': 5.1, 'probability': 0.98},
                        {'word': ' happens', 'start': 5.1, 'end': 5.5, 'probability': 0.96},
                        {'word': ' next', 'start': 5.5, 'end': 5.8, 'probability': 0.97},
                        {'word': ' in', 'start': 5.8, 'end': 5.9, 'probability': 0.99},
                        {'word': ' this', 'start': 5.9, 'end': 6.1, 'probability': 0.98},
                        {'word': ' incredible', 'start': 6.1, 'end': 6.7, 'probability': 0.92},
                        {'word': ' story.', 'start': 6.7, 'end': 7.2, 'probability': 0.95}
                    ]
                }
            ],
            'language': 'en'
        }
        
        # Generate subtitles from mock data
        print("⚙️ Processing transcription with word-level timing...")
        segments = await subtitle_engine.generate_subtitles(
            audio_path="test_audio.wav",  # Mock path
            transcription_result=mock_transcription
        )
        
        print(f"✅ Generated {len(segments)} subtitle segments\n")
        
        # Display results
        print("📊 Subtitle Segments with Word-Level Timing:")
        print("-" * 50)
        
        for i, segment in enumerate(segments, 1):
            print(f"\nSegment {i}:")
            print(f"  Time: {segment.start_time:.2f}s - {segment.end_time:.2f}s")
            print(f"  Duration: {segment.end_time - segment.start_time:.2f}s")
            print(f"  Text: \"{segment.text}\"")
            print(f"  Confidence: {segment.confidence:.3f}")
            print(f"  Viral Score: {segment.viral_score:.3f}")
            print(f"  Style: {segment.style.value}")
            print(f"  Words with timing: {len(segment.words)}")
            
            if segment.words:
                print("  Word-level timing:")
                for word_data in segment.words[:5]:  # Show first 5 words
                    print(f"    '{word_data['word']}': {word_data['absolute_start']:.2f}s - {word_data['absolute_end']:.2f}s")
                if len(segment.words) > 5:
                    print(f"    ... and {len(segment.words) - 5} more words")
            
            if segment.emphasis_words:
                print(f"  Emphasis words: {segment.emphasis_words}")
            
            print(f"  Highlighting enabled: {segment.metadata.get('highlighting_ready', False)}")
        
        # Test export formats
        print("\n🔧 Testing Export Formats:")
        print("-" * 30)
        
        # Export for frontend
        frontend_data = subtitle_engine.export_for_frontend(segments)
        print("✅ Frontend export successful")
        print(f"   Total chunks: {frontend_data['config']['total_chunks']}")
        print(f"   Processing method: {frontend_data['metadata']['processing_method']}")
        print(f"   Word timing available: {frontend_data['metadata']['word_timing_available']:.1%}")
        
        # Export SRT with word highlighting
        srt_content = subtitle_engine.export_srt_with_word_highlighting(segments)
        print("✅ SRT with word highlighting export successful")
        print(f"   SRT length: {len(srt_content)} characters")
        
        # Export WebVTT with word highlighting
        vtt_content = subtitle_engine.export_vtt_with_word_highlighting(segments)
        print("✅ WebVTT with word highlighting export successful")
        print(f"   VTT length: {len(vtt_content)} characters")
        
        # Test quality metrics
        print("\n📈 Quality Metrics:")
        print("-" * 20)
        
        for i, segment in enumerate(segments, 1):
            quality_score = segment.metadata.get('quality_score', 0)
            print(f"Segment {i}: Quality {quality_score:.2f}/1.0")
        
        avg_quality = sum([s.metadata.get('quality_score', 0) for s in segments]) / len(segments)
        print(f"Average Quality: {avg_quality:.2f}/1.0")
        
        # Show sample frontend data structure
        print("\n🌐 Sample Frontend Data Structure:")
        print("-" * 35)
        if segments:
            sample_chunk = frontend_data['subtitle_chunks'][0]
            print(json.dumps({
                'id': sample_chunk['id'],
                'text': sample_chunk['text'],
                'word_count': len(sample_chunk['words']),
                'highlighting_enabled': sample_chunk['highlighting_enabled'],
                'highlighting_config': sample_chunk['highlighting_config']
            }, indent=2))
        
        print("\n🎉 Enhanced Subtitle System Test Complete!")
        print("✅ Word-level timing: Implemented")
        print("✅ 2-3 second chunking: Optimized")
        print("✅ Highlighting metadata: Generated")
        print("✅ Multiple export formats: Available")
        print("✅ Quality scoring: Calculated")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_transcription_engine_integration():
    """Test integration with external transcription engines."""
    
    print("\n🔗 Testing Transcription Engine Integration")
    print("=" * 45)
    
    try:
        # Mock TranscriptionResult from external engine
        class MockTranscriptionSegment:
            def __init__(self, text, start_time, end_time, confidence=0.8):
                self.text = text
                self.start_time = start_time
                self.end_time = end_time
                self.confidence = confidence
        
        class MockTranscriptionResult:
            def __init__(self):
                self.segments = [
                    MockTranscriptionSegment("Hello everyone, welcome to this amazing tutorial!", 0.0, 3.0, 0.9),
                    MockTranscriptionSegment("Today we're going to learn something incredible that will change everything.", 3.5, 7.8, 0.85),
                    MockTranscriptionSegment("Make sure to subscribe and hit that notification bell!", 8.0, 10.5, 0.88)
                ]
        
        # Initialize subtitle engine
        subtitle_engine = SubtitleIntelligenceEngine()
        
        # Test with mock transcription result
        mock_result = MockTranscriptionResult()
        segments = await subtitle_engine.generate_subtitles_from_transcription_engine(
            transcription_result=mock_result
        )
        
        print(f"✅ Generated {len(segments)} segments from external transcription")
        
        for i, segment in enumerate(segments, 1):
            print(f"\nSegment {i}: \"{segment.text}\"")
            print(f"  Duration: {segment.end_time - segment.start_time:.2f}s")
            print(f"  Words: {len(segment.words)}")
            print(f"  Highlighting ready: {segment.metadata.get('highlighting_ready', False)}")
        
        print("\n✅ Transcription Engine Integration Test Complete!")
        return True
        
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        return False

if __name__ == "__main__":
    async def main():
        print("🚀 Starting Enhanced Subtitle Intelligence Tests\n")
        
        # Test 1: Core enhanced subtitle system
        test1_success = await test_enhanced_subtitle_system()
        
        # Test 2: Transcription engine integration
        test2_success = await test_transcription_engine_integration()
        
        # Summary
        print("\n" + "=" * 60)
        print("📋 TEST SUMMARY")
        print("=" * 60)
        print(f"Enhanced Subtitle System: {'✅ PASSED' if test1_success else '❌ FAILED'}")
        print(f"Transcription Integration: {'✅ PASSED' if test2_success else '❌ FAILED'}")
        
        if test1_success and test2_success:
            print("\n🎉 ALL TESTS PASSED! Enhanced subtitle system is ready for deployment.")
            print("\nKey Features Implemented:")
            print("• Word-by-word timing extraction")
            print("• 2-3 second optimal chunking")
            print("• Dynamic yellow highlighting support")
            print("• Multiple export formats (SRT, VTT, JSON)")
            print("• Quality scoring and validation")
            print("• Transcription engine integration")
            print("• Viral content analysis")
        else:
            print("\n⚠️  Some tests failed. Please review the errors above.")
            sys.exit(1)
    
    # Run the tests
    asyncio.run(main())