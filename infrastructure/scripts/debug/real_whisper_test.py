#!/usr/bin/env python3
"""
Real Whisper Test for Jeff Bezos Video
=====================================

This script actually processes the Jeff Bezos video with real Whisper transcription
and creates actual video clips using ffmpeg-python.
"""

import os
import sys
import time
import json
import asyncio
import logging
from pathlib import Path
from datetime import datetime

# Add backend to Python path
sys.path.append(str(Path(__file__).parent.parent.parent / 'backend'))

# Configure simple logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

def print_status(text, status="INFO"):
    """Print status with timestamp"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [{status}] {text}")

async def test_real_whisper_processing():
    """Test with real Whisper processing"""
    
    print("=" * 80)
    print("REAL WHISPER TEST FOR JEFF BEZOS VIDEO")
    print("=" * 80)
    
    # 1. Check video exists
    video_path = Path("What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4")
    if not video_path.exists():
        print_status(f"Video not found: {video_path}", "ERROR")
        return False
    
    print_status(f"Found video: {video_path} ({video_path.stat().st_size / (1024*1024):.2f} MB)")
    
    # 2. Test Whisper service directly
    print_status("Testing Whisper service...")
    
    try:
        from backend.core.shared_whisper_service import get_shared_whisper_service
        
        whisper_service = get_shared_whisper_service()
        print_status("Whisper service created")
        
        # Initialize Whisper model
        print_status("Initializing Whisper model...")
        if not whisper_service.initialize(model_size="base"):
            print_status("Failed to initialize Whisper model", "ERROR")
            return False
        
        print_status("Whisper model initialized successfully")
        
        # Get Whisper status
        status = whisper_service.get_status()
        print_status(f"Whisper status: loaded={status['loaded']}, model={status['model_size']}, device={status['device']}")
        
    except ImportError as e:
        print_status(f"Whisper import failed: {e}", "ERROR")
        return False
    except Exception as e:
        print_status(f"Whisper initialization failed: {e}", "ERROR")
        return False
    
    # 3. Test actual transcription
    print_status("Starting real transcription...")
    
    try:
        start_time = time.time()
        
        # Transcribe the actual video
        result = whisper_service.transcribe(
            str(video_path),
            word_timestamps=True,
            language='en'
        )
        
        transcription_time = time.time() - start_time
        print_status(f"Transcription completed in {transcription_time:.2f} seconds")
        
        if result:
            segments = result.get('segments', [])
            text = result.get('text', '')
            
            print_status(f"Transcribed {len(segments)} segments")
            print_status(f"Total text length: {len(text)} characters")
            
            # Show first few segments
            print_status("First few segments:")
            for i, segment in enumerate(segments[:3]):
                start_time = segment.get('start', 0)
                end_time = segment.get('end', 0)
                text = segment.get('text', '').strip()
                print(f"  {i+1}. [{start_time:.1f}s - {end_time:.1f}s] {text}")
            
            # Save full transcription
            transcription_path = Path("jeff_bezos_full_transcription.json")
            transcription_path.write_text(json.dumps(result, indent=2))
            print_status(f"Full transcription saved: {transcription_path}")
            
            # Create SRT file
            srt_content = create_srt_from_segments(segments)
            srt_path = Path("jeff_bezos_full_transcription.srt")
            srt_path.write_text(srt_content, encoding='utf-8')
            print_status(f"SRT subtitle file created: {srt_path}")
            
        else:
            print_status("Transcription failed - no result returned", "ERROR")
            return False
        
    except Exception as e:
        print_status(f"Transcription failed: {e}", "ERROR")
        logger.exception("Transcription error details:")
        return False
    
    # 4. Test ffmpeg clip generation
    print_status("Testing clip generation with ffmpeg...")
    
    try:
        import ffmpeg
        print_status("ffmpeg-python available")
        
        # Create clips directory
        clips_dir = Path("clips")
        clips_dir.mkdir(exist_ok=True)
        
        # Generate clips from first few segments
        clips_generated = []
        
        for i, segment in enumerate(segments[:3]):  # First 3 segments
            start_time = segment.get('start', 0)
            end_time = segment.get('end', 10)
            duration = min(end_time - start_time, 30)  # Max 30 seconds
            
            if duration < 2:  # Skip very short segments
                continue
            
            clip_filename = f"jeff_bezos_real_clip_{i+1}.mp4"
            clip_path = clips_dir / clip_filename
            
            print_status(f"Generating clip {i+1}: {start_time:.1f}s - {end_time:.1f}s ({duration:.1f}s)")
            
            try:
                # Extract clip using ffmpeg
                (
                    ffmpeg
                    .input(str(video_path), ss=start_time, t=duration)
                    .output(
                        str(clip_path),
                        vcodec='libx264',
                        acodec='aac',
                        preset='fast',
                        crf=23
                    )
                    .overwrite_output()
                    .run(capture_stdout=True, capture_stderr=True)
                )
                
                if clip_path.exists():
                    size_mb = clip_path.stat().st_size / (1024 * 1024)
                    print_status(f"  Generated: {clip_filename} ({size_mb:.2f} MB)")
                    clips_generated.append({
                        'filename': clip_filename,
                        'path': str(clip_path),
                        'start_time': start_time,
                        'end_time': end_time,
                        'duration': duration,
                        'size_mb': size_mb,
                        'text': segment.get('text', '').strip()
                    })
                else:
                    print_status(f"  Failed to generate: {clip_filename}", "ERROR")
            
            except ffmpeg.Error as e:
                print_status(f"  FFmpeg error: {e}", "ERROR")
                continue
        
        print_status(f"Successfully generated {len(clips_generated)} video clips")
        
        # Create proof clip (first clip)
        if clips_generated:
            first_clip = clips_generated[0]
            proof_path = Path("jeff_bezos_real_proof.mp4")
            
            import shutil
            shutil.copy2(first_clip['path'], proof_path)
            
            print_status(f"Real proof clip created: {proof_path} ({first_clip['size_mb']:.2f} MB)")
            print_status(f"Proof clip content: {first_clip['text']}")
        
        # Create clips manifest
        manifest = {
            "video_source": str(video_path),
            "processing_date": datetime.now().isoformat(),
            "transcription_time": transcription_time,
            "total_clips": len(clips_generated),
            "clips": clips_generated,
            "whisper_model": status['model_size'],
            "whisper_device": status['device']
        }
        
        manifest_path = Path("jeff_bezos_clips_manifest.json")
        manifest_path.write_text(json.dumps(manifest, indent=2))
        print_status(f"Clips manifest created: {manifest_path}")
        
    except ImportError:
        print_status("ffmpeg-python not available - install with: pip install ffmpeg-python", "WARNING")
        return False
    except Exception as e:
        print_status(f"Clip generation failed: {e}", "ERROR")
        logger.exception("Clip generation error details:")
        return False
    
    # 5. Create comprehensive report
    print_status("Creating comprehensive test report...")
    
    report = {
        "test_summary": {
            "test_name": "Real Whisper Processing Test",
            "test_date": datetime.now().isoformat(),
            "video_file": str(video_path),
            "video_size_mb": video_path.stat().st_size / (1024 * 1024),
            "success": True
        },
        "whisper_results": {
            "model_size": status['model_size'],
            "device": status['device'],
            "transcription_time": transcription_time,
            "segments_count": len(segments),
            "total_duration": segments[-1].get('end', 0) if segments else 0,
            "text_length": len(text)
        },
        "clips_results": {
            "clips_generated": len(clips_generated),
            "total_size_mb": sum(clip['size_mb'] for clip in clips_generated),
            "clips_details": clips_generated
        },
        "files_created": {
            "full_transcription": "jeff_bezos_full_transcription.json",
            "srt_file": "jeff_bezos_full_transcription.srt",
            "proof_clip": "jeff_bezos_real_proof.mp4" if clips_generated else None,
            "clips_manifest": "jeff_bezos_clips_manifest.json",
            "clips_directory": "clips/"
        }
    }
    
    report_path = Path("jeff_bezos_real_test_report.json")
    report_path.write_text(json.dumps(report, indent=2))
    print_status(f"Comprehensive report created: {report_path}")
    
    # 6. Final summary
    print("=" * 80)
    print("TEST COMPLETED SUCCESSFULLY")
    print("=" * 80)
    print(f"Transcription: {len(segments)} segments in {transcription_time:.2f}s")
    print(f"Clips generated: {len(clips_generated)}")
    print(f"Total clip size: {sum(clip['size_mb'] for clip in clips_generated):.2f} MB")
    print(f"Whisper model: {status['model_size']} on {status['device']}")
    
    print("\nFiles created:")
    for file_path in [
        "jeff_bezos_full_transcription.json",
        "jeff_bezos_full_transcription.srt", 
        "jeff_bezos_real_proof.mp4",
        "jeff_bezos_clips_manifest.json",
        "jeff_bezos_real_test_report.json"
    ]:
        if Path(file_path).exists():
            size = Path(file_path).stat().st_size
            print(f"  [OK] {file_path} ({size:,} bytes)")
        else:
            print(f"  [MISSING] {file_path}")
    
    # List clips directory
    if clips_dir.exists():
        clip_files = list(clips_dir.glob("jeff_bezos_real_clip_*"))
        print(f"\nClips directory ({len(clip_files)} files):")
        for clip_file in clip_files:
            size_mb = clip_file.stat().st_size / (1024 * 1024)
            print(f"  [CLIP] {clip_file.name} ({size_mb:.2f} MB)")
    
    print("\nREAL PROCESSING TEST SUCCESSFUL!")
    print("All files contain actual processed content from the Jeff Bezos video")
    
    return True

def create_srt_from_segments(segments):
    """Create SRT content from Whisper segments"""
    srt_content = ""
    
    for i, segment in enumerate(segments, 1):
        start_time = segment.get('start', 0)
        end_time = segment.get('end', 0)
        text = segment.get('text', '').strip()
        
        # Format timestamps
        start_formatted = format_srt_timestamp(start_time)
        end_formatted = format_srt_timestamp(end_time)
        
        srt_content += f"{i}\n{start_formatted} --> {end_formatted}\n{text}\n\n"
    
    return srt_content

def format_srt_timestamp(seconds):
    """Format seconds to SRT timestamp format (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millisecs = int((seconds % 1) * 1000)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millisecs:03d}"

async def main():
    """Main function"""
    try:
        success = await test_real_whisper_processing()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print_status("Test interrupted by user", "WARNING")
        sys.exit(1)
    except Exception as e:
        print_status(f"Test failed: {e}", "ERROR")
        logger.exception("Unexpected error:")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())