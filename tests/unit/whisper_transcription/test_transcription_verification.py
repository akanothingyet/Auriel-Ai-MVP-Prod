#!/usr/bin/env python3
"""
Test Script: Video Transcription Verification
Tests the complete transcription pipeline with the Jeff Bezos video to verify real speech processing
"""

import os
import sys
import logging
import json
import time
from pathlib import Path
from datetime import datetime

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

from backend.video_processing.audio.processor import AudioProcessor
from backend.video_processing.transcription.engine import TranscriptionEngine
from backend.core.filesystem import SafePath

# Configure detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('transcription_test.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def setup_test_environment():
    """Set up test environment"""
    logger.info("Setting up test environment...")
    
    # Create test directory
    test_dir = Path("transcription_test_results")
    test_dir.mkdir(exist_ok=True)
    
    return test_dir

def test_video_transcription(video_path: str, test_dir: Path):
    """Test complete video transcription pipeline"""
    logger.info("="*80)
    logger.info("STARTING VIDEO TRANSCRIPTION VERIFICATION TEST")
    logger.info("="*80)
    
    video_path = Path(video_path)
    if not video_path.exists():
        logger.error(f"Video file not found: {video_path}")
        return False
    
    logger.info(f"Processing video: {video_path.name}")
    logger.info(f"Video size: {video_path.stat().st_size / (1024*1024):.2f} MB")
    
    # Step 1: Initialize processors
    logger.info("\n" + "="*60)
    logger.info("STEP 1: INITIALIZING PROCESSORS")
    logger.info("="*60)
    
    try:
        audio_processor = AudioProcessor(working_directory=str(test_dir / "audio"))
        logger.info("✓ Audio processor initialized")
        
        # Try different model sizes based on available resources
        for model_size in ['base', 'small', 'tiny']:
            try:
                transcription_engine = TranscriptionEngine(model_size=model_size)
                logger.info(f"✓ Transcription engine initialized with {model_size} model")
                break
            except Exception as e:
                logger.warning(f"Failed to load {model_size} model: {e}")
                continue
        else:
            logger.error("Failed to load any Whisper model")
            return False
            
    except Exception as e:
        logger.error(f"Failed to initialize processors: {e}")
        return False
    
    # Get model info
    model_info = transcription_engine.get_model_info()
    logger.info(f"Model details: {json.dumps(model_info, indent=2)}")
    
    # Step 2: Extract audio
    logger.info("\n" + "="*60)
    logger.info("STEP 2: EXTRACTING AUDIO FROM VIDEO")
    logger.info("="*60)
    
    start_time = time.time()
    audio_path = audio_processor.extract_audio(
        video_path, 
        test_dir / "extracted_audio.wav",
        audio_format="wav"
    )
    extraction_time = time.time() - start_time
    
    if not audio_path:
        logger.error("Failed to extract audio from video")
        return False
    
    audio_path = Path(audio_path)
    logger.info(f"✓ Audio extracted successfully: {audio_path.name}")
    logger.info(f"✓ Audio extraction time: {extraction_time:.2f} seconds")
    logger.info(f"✓ Audio file size: {audio_path.stat().st_size / (1024*1024):.2f} MB")
    
    # Step 3: Analyze audio
    logger.info("\n" + "="*60)
    logger.info("STEP 3: ANALYZING AUDIO CONTENT")
    logger.info("="*60)
    
    try:
        audio_analysis = audio_processor.analyze_audio(audio_path)
        if audio_analysis:
            logger.info(f"✓ Audio duration: {audio_analysis.metadata.duration:.2f} seconds")
            logger.info(f"✓ Sample rate: {audio_analysis.metadata.sample_rate} Hz")
            logger.info(f"✓ Channels: {audio_analysis.metadata.channels}")
            logger.info(f"✓ Codec: {audio_analysis.metadata.codec}")
            logger.info(f"✓ Has speech: {audio_analysis.has_speech}")
            logger.info(f"✓ Has music: {audio_analysis.has_music}")
            logger.info(f"✓ Speech segments detected: {len([s for s in audio_analysis.segments if s.segment_type == 'speech'])}")
            logger.info(f"✓ Peak amplitude: {audio_analysis.peak_amplitude:.4f}")
            logger.info(f"✓ RMS energy: {audio_analysis.rms_energy:.4f}")
        else:
            logger.warning("Could not analyze audio content")
    except Exception as e:
        logger.warning(f"Audio analysis failed: {e}")
    
    # Step 4: Optimize audio for transcription
    logger.info("\n" + "="*60)
    logger.info("STEP 4: OPTIMIZING AUDIO FOR TRANSCRIPTION")
    logger.info("="*60)
    
    try:
        optimized_audio = transcription_engine.optimize_for_accuracy(audio_path)
        if optimized_audio:
            audio_path = Path(optimized_audio)
            logger.info(f"✓ Audio optimized for transcription: {audio_path.name}")
        else:
            logger.info("Using original audio (optimization not available)")
    except Exception as e:
        logger.warning(f"Audio optimization failed: {e}")
    
    # Step 5: Detect language
    logger.info("\n" + "="*60)
    logger.info("STEP 5: DETECTING LANGUAGE")
    logger.info("="*60)
    
    try:
        detected_language = transcription_engine.detect_language(audio_path)
        if detected_language:
            logger.info(f"✓ Detected language: {detected_language}")
            language_name = transcription_engine.SUPPORTED_LANGUAGES.get(detected_language, "Unknown")
            logger.info(f"✓ Language name: {language_name}")
        else:
            logger.warning("Could not detect language, will use auto-detection")
            detected_language = None
    except Exception as e:
        logger.warning(f"Language detection failed: {e}")
        detected_language = None
    
    # Step 6: Transcribe audio
    logger.info("\n" + "="*60)
    logger.info("STEP 6: TRANSCRIBING AUDIO WITH WHISPER")
    logger.info("="*60)
    
    logger.info("Starting Whisper transcription...")
    logger.info(f"Model: {transcription_engine.model_size}")
    logger.info(f"Device: {transcription_engine.device}")
    logger.info(f"Language: {detected_language or 'auto-detect'}")
    
    start_time = time.time()
    
    try:
        # Enable detailed transcription with timestamps and speaker detection
        transcription_result = transcription_engine.transcribe(
            audio_path,
            language=detected_language,
            task="transcribe",
            enable_timestamps=True,
            enable_diarization=True
        )
        
        transcription_time = time.time() - start_time
        
        if not transcription_result:
            logger.error("Transcription failed - no result returned")
            return False
        
        logger.info(f"✓ Transcription completed in {transcription_time:.2f} seconds")
        
        # Step 7: Analyze transcription results
        logger.info("\n" + "="*60)
        logger.info("STEP 7: ANALYZING TRANSCRIPTION RESULTS")
        logger.info("="*60)
        
        logger.info(f"✓ Language detected: {transcription_result.language}")
        logger.info(f"✓ Total segments: {len(transcription_result.segments)}")
        logger.info(f"✓ Word count: {transcription_result.word_count}")
        logger.info(f"✓ Duration: {transcription_result.duration:.2f} seconds")
        logger.info(f"✓ Average confidence: {transcription_result.confidence:.3f}")
        logger.info(f"✓ Speakers detected: {transcription_result.speakers_detected}")
        logger.info(f"✓ Processing speed: {transcription_result.duration / transcription_time:.2f}x real-time")
        
        # Step 8: Display transcription content
        logger.info("\n" + "="*60)
        logger.info("STEP 8: ACTUAL TRANSCRIPTION CONTENT")
        logger.info("="*60)
        
        logger.info(f"\nFULL TRANSCRIPTION TEXT:")
        logger.info("-" * 40)
        logger.info(transcription_result.full_text)
        logger.info("-" * 40)
        
        logger.info(f"\nDETAILED SEGMENTS WITH TIMESTAMPS:")
        logger.info("-" * 60)
        
        for i, segment in enumerate(transcription_result.segments):
            start_time_formatted = f"{int(segment.start_time // 60):02d}:{segment.start_time % 60:06.3f}"
            end_time_formatted = f"{int(segment.end_time // 60):02d}:{segment.end_time % 60:06.3f}"
            
            speaker_info = f"[Speaker {segment.speaker_id + 1}] " if segment.speaker_id is not None else ""
            confidence_info = f" (conf: {segment.confidence:.3f})" if segment.confidence else ""
            
            logger.info(f"{i+1:2d}. [{start_time_formatted} -> {end_time_formatted}] {speaker_info}{segment.text}{confidence_info}")
        
        # Step 9: Verify if content matches expected Jeff Bezos speech
        logger.info("\n" + "="*60)
        logger.info("STEP 9: CONTENT VERIFICATION")
        logger.info("="*60)
        
        # Check for Jeff Bezos related keywords and sleep-related content
        text_lower = transcription_result.full_text.lower()
        
        jeff_bezos_indicators = ['bezos', 'jeff', 'amazon', 'ceo', 'founder']
        sleep_indicators = ['sleep', 'rest', 'hour', 'bed', 'wake', 'tired', 'energy']
        
        bezos_mentions = sum(1 for indicator in jeff_bezos_indicators if indicator in text_lower)
        sleep_mentions = sum(1 for indicator in sleep_indicators if indicator in text_lower)
        
        logger.info(f"✓ Jeff Bezos related keywords found: {bezos_mentions}")
        logger.info(f"✓ Sleep related keywords found: {sleep_mentions}")
        
        # Check if this looks like real speech vs mock text
        if len(transcription_result.full_text.strip()) > 50:
            logger.info("✓ Substantial transcription content detected - likely real speech")
        else:
            logger.warning("⚠ Very short transcription - may be silence or poor audio")
        
        if transcription_result.word_count > 20:
            logger.info("✓ Good word count - indicates successful speech recognition")
        else:
            logger.warning("⚠ Low word count - may indicate transcription issues")
        
        # Step 10: Export subtitles
        logger.info("\n" + "="*60)
        logger.info("STEP 10: EXPORTING SUBTITLES")
        logger.info("="*60)
        
        try:
            # Export in multiple formats
            formats = ['srt', 'vtt', 'ass']
            for format_type in formats:
                subtitle_path = test_dir / f"jeff_bezos_subtitles.{format_type}"
                success = transcription_engine.export_subtitles(
                    transcription_result, 
                    subtitle_path, 
                    format=format_type
                )
                if success:
                    logger.info(f"✓ Subtitles exported as {format_type}: {subtitle_path.name}")
                    
                    # Show first few lines of SRT file
                    if format_type == 'srt' and subtitle_path.exists():
                        with open(subtitle_path, 'r', encoding='utf-8') as f:
                            content = f.read()[:500]
                            logger.info(f"SRT Preview:\n{content}...")
                else:
                    logger.warning(f"⚠ Failed to export {format_type} subtitles")
        except Exception as e:
            logger.error(f"Subtitle export failed: {e}")
        
        # Step 11: Performance benchmarking
        logger.info("\n" + "="*60)
        logger.info("STEP 11: PERFORMANCE BENCHMARKING")
        logger.info("="*60)
        
        try:
            benchmark_results = transcription_engine.benchmark_model(audio_path)
            if benchmark_results:
                logger.info("Benchmark Results:")
                for key, value in benchmark_results.items():
                    logger.info(f"  {key}: {value}")
        except Exception as e:
            logger.error(f"Benchmarking failed: {e}")
        
        # Step 12: Save results
        logger.info("\n" + "="*60)
        logger.info("STEP 12: SAVING TEST RESULTS")
        logger.info("="*60)
        
        try:
            results = {
                'video_file': str(video_path),
                'test_timestamp': datetime.now().isoformat(),
                'model_info': model_info,
                'transcription': {
                    'language': transcription_result.language,
                    'segments_count': len(transcription_result.segments),
                    'word_count': transcription_result.word_count,
                    'duration': transcription_result.duration,
                    'confidence': transcription_result.confidence,
                    'speakers_detected': transcription_result.speakers_detected,
                    'full_text': transcription_result.full_text,
                    'processing_time': transcription_time,
                    'real_time_factor': transcription_result.duration / transcription_time
                },
                'content_verification': {
                    'bezos_keywords': bezos_mentions,
                    'sleep_keywords': sleep_mentions,
                    'appears_real_speech': len(transcription_result.full_text.strip()) > 50
                }
            }
            
            results_file = test_dir / "transcription_test_results.json"
            with open(results_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✓ Test results saved to: {results_file}")
            
        except Exception as e:
            logger.error(f"Failed to save results: {e}")
        
        logger.info("\n" + "="*80)
        logger.info("TEST COMPLETED SUCCESSFULLY!")
        logger.info("="*80)
        
        # Final summary
        logger.info(f"\nFINAL SUMMARY:")
        logger.info(f"- Video processed: {video_path.name}")
        logger.info(f"- Transcription model: {transcription_engine.model_size}")
        logger.info(f"- Language detected: {transcription_result.language}")
        logger.info(f"- Total words transcribed: {transcription_result.word_count}")
        logger.info(f"- Processing speed: {transcription_result.duration / transcription_time:.2f}x real-time")
        logger.info(f"- Content appears to be real speech: {'YES' if len(transcription_result.full_text.strip()) > 50 else 'NO'}")
        
        return True
        
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        logger.error(f"Error type: {type(e).__name__}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

def main():
    """Main test function"""
    print("Auriel AI - Video Transcription Verification Test")
    print("=" * 60)
    
    # Video path
    video_path = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
    
    # Check if video exists
    if not Path(video_path).exists():
        print(f"ERROR: Video file not found at: {video_path}")
        print("Please ensure the Jeff Bezos video is in the correct location.")
        return False
    
    # Setup test environment
    test_dir = setup_test_environment()
    
    # Run transcription test
    success = test_video_transcription(video_path, test_dir)
    
    if success:
        print(f"\n🎉 Test completed successfully!")
        print(f"📁 Results saved in: {test_dir.absolute()}")
        print(f"📋 Log file: transcription_test.log")
    else:
        print(f"\n❌ Test failed. Check the log file for details.")
    
    return success

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        print(traceback.format_exc())
        sys.exit(1)