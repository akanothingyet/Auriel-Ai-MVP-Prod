#!/usr/bin/env python3
"""
Production monitoring for video processing
Tracks performance metrics and ensures <5 minute processing time
"""

import os
import sys
import time
import json
import statistics
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, field

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.core.video_processor import VideoProcessor


@dataclass
class ProcessingMetrics:
    """Track video processing performance metrics"""
    video_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    video_duration: Optional[float] = None
    video_resolution: Optional[str] = None
    clips_generated: int = 0
    status: str = "processing"
    error: Optional[str] = None
    
    def processing_time(self) -> float:
        """Calculate processing time in seconds"""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return (datetime.now() - self.start_time).total_seconds()
    
    def is_within_sla(self) -> bool:
        """Check if processing completed within 5 minutes SLA"""
        return self.processing_time() < 300  # 5 minutes


class VideoProcessingMonitor:
    """Monitor video processing performance in production"""
    
    def __init__(self, processor: VideoProcessor):
        self.processor = processor
        self.metrics: Dict[str, ProcessingMetrics] = {}
        self.completed_metrics: List[ProcessingMetrics] = []
        
    def monitor_video(self, video_path: str, options: Optional[Dict] = None) -> ProcessingMetrics:
        """Monitor a single video processing job"""
        print(f"\n🎬 Starting processing for: {video_path}")
        
        # Start processing
        result = self.processor.process_video(video_path, options)
        video_id = result['id']
        
        # Create metrics
        metric = ProcessingMetrics(
            video_id=video_id,
            start_time=datetime.now()
        )
        self.metrics[video_id] = metric
        
        # Monitor progress
        print(f"📊 Monitoring video ID: {video_id}")
        last_progress = -1
        warning_shown = False
        
        while True:
            status = self.processor.get_status(video_id)
            progress = self.processor.get_progress(video_id)
            
            # Update progress display
            if progress['progress_percent'] != last_progress:
                elapsed = metric.processing_time()
                eta = progress.get('estimated_time_remaining', 0)
                
                print(f"\r⏱️  [{elapsed:.1f}s] Progress: {progress['progress_percent']:.1f}% - {progress['current_step']:<50}", 
                      end='', flush=True)
                
                # Warn if approaching 5 minute limit
                if elapsed > 240 and not warning_shown:  # 4 minutes
                    print(f"\n⚠️  WARNING: Approaching 5-minute SLA limit! ({elapsed:.1f}s elapsed)")
                    warning_shown = True
                
                last_progress = progress['progress_percent']
            
            # Check completion
            if status['status'] in ['completed', 'failed']:
                print()  # New line
                metric.end_time = datetime.now()
                metric.status = status['status']
                
                if status['status'] == 'completed':
                    metric.video_duration = status.get('duration', 0)
                    metric.video_resolution = status.get('resolution', 'unknown')
                    metric.clips_generated = status.get('clips_generated', 0)
                    
                    print(f"✅ Processing completed in {metric.processing_time():.1f} seconds")
                    
                    if not metric.is_within_sla():
                        print(f"❌ EXCEEDED 5-MINUTE SLA by {metric.processing_time() - 300:.1f} seconds!")
                else:
                    metric.error = status.get('error', 'Unknown error')
                    print(f"❌ Processing failed: {metric.error}")
                
                self.completed_metrics.append(metric)
                break
                
            time.sleep(0.5)
            
        return metric
    
    def print_performance_summary(self):
        """Print performance summary of all processed videos"""
        if not self.completed_metrics:
            print("\n📊 No completed processing jobs to summarize")
            return
            
        print("\n" + "=" * 80)
        print("📊 VIDEO PROCESSING PERFORMANCE SUMMARY")
        print("=" * 80)
        
        # Calculate statistics
        processing_times = [m.processing_time() for m in self.completed_metrics]
        successful = [m for m in self.completed_metrics if m.status == 'completed']
        failed = [m for m in self.completed_metrics if m.status == 'failed']
        within_sla = [m for m in successful if m.is_within_sla()]
        
        print(f"\n📈 Overall Statistics:")
        print(f"   Total videos processed: {len(self.completed_metrics)}")
        print(f"   Successful: {len(successful)} ({len(successful)/len(self.completed_metrics)*100:.1f}%)")
        print(f"   Failed: {len(failed)} ({len(failed)/len(self.completed_metrics)*100:.1f}%)")
        print(f"   Within 5-min SLA: {len(within_sla)} ({len(within_sla)/len(self.completed_metrics)*100:.1f}%)")
        
        if processing_times:
            print(f"\n⏱️  Processing Time Statistics:")
            print(f"   Average: {statistics.mean(processing_times):.1f} seconds")
            print(f"   Median: {statistics.median(processing_times):.1f} seconds")
            print(f"   Min: {min(processing_times):.1f} seconds")
            print(f"   Max: {max(processing_times):.1f} seconds")
            
            if len(processing_times) > 1:
                print(f"   Std Dev: {statistics.stdev(processing_times):.1f} seconds")
        
        # Performance by video duration
        if successful:
            print(f"\n🎥 Performance by Video Duration:")
            duration_buckets = {
                "< 1 min": [],
                "1-5 min": [],
                "5-10 min": [],
                "> 10 min": []
            }
            
            for m in successful:
                duration = m.video_duration or 0
                proc_time = m.processing_time()
                
                if duration < 60:
                    duration_buckets["< 1 min"].append(proc_time)
                elif duration < 300:
                    duration_buckets["1-5 min"].append(proc_time)
                elif duration < 600:
                    duration_buckets["5-10 min"].append(proc_time)
                else:
                    duration_buckets["> 10 min"].append(proc_time)
            
            for bucket, times in duration_buckets.items():
                if times:
                    avg_time = statistics.mean(times)
                    print(f"   {bucket}: avg {avg_time:.1f}s ({len(times)} videos)")
        
        # SLA violations
        violations = [m for m in self.completed_metrics if not m.is_within_sla()]
        if violations:
            print(f"\n⚠️  SLA Violations (> 5 minutes):")
            for m in violations:
                print(f"   Video {m.video_id}: {m.processing_time():.1f}s "
                      f"(duration: {m.video_duration:.1f}s, resolution: {m.video_resolution})")
        
        # Recommendations
        print(f"\n💡 Recommendations:")
        avg_time = statistics.mean(processing_times) if processing_times else 0
        
        if avg_time > 240:  # > 4 minutes average
            print("   ⚠️  Average processing time is close to SLA limit")
            print("   - Consider reducing quality settings for longer videos")
            print("   - Enable GPU acceleration if available")
            print("   - Increase worker threads for parallel processing")
        elif avg_time > 180:  # > 3 minutes average
            print("   ℹ️  Processing times are acceptable but could be optimized")
            print("   - Monitor for videos > 10 minutes duration")
            print("   - Consider pre-processing optimization for common formats")
        else:
            print("   ✅ Excellent performance - well within SLA targets!")
        
        print("\n" + "=" * 80)


def main():
    """Run production monitoring tests"""
    print("🎥 Auriel AI - Production Video Processing Monitor")
    print("=" * 50)
    
    # Initialize processor with production settings
    processor = VideoProcessor(
        working_directory="./production_monitoring",
        max_workers=4  # Adjust based on system
    )
    
    # Create monitor
    monitor = VideoProcessingMonitor(processor)
    
    # Test with different video scenarios
    test_scenarios = [
        {
            "name": "Short video (< 1 min)",
            "duration": 30,
            "resolution": (1280, 720),
            "options": {"quality": "high"}
        },
        {
            "name": "Medium video (3 min)",
            "duration": 180,
            "resolution": (1920, 1080),
            "options": {"quality": "medium"}
        },
        {
            "name": "Long video (8 min)",
            "duration": 480,
            "resolution": (1920, 1080),
            "options": {"quality": "low"}
        },
        {
            "name": "4K video (2 min)",
            "duration": 120,
            "resolution": (3840, 2160),
            "options": {"quality": "medium"}
        }
    ]
    
    print("\n🧪 Running production monitoring tests...")
    print("Target: All videos must process in < 5 minutes\n")
    
    for scenario in test_scenarios:
        print(f"\n📹 Test: {scenario['name']}")
        print(f"   Duration: {scenario['duration']}s, Resolution: {scenario['resolution']}")
        
        # Create test video
        test_video = create_test_video(
            duration=scenario['duration'],
            resolution=scenario['resolution'],
            name=scenario['name'].replace(' ', '_').lower()
        )
        
        # Monitor processing
        metric = monitor.monitor_video(test_video, scenario['options'])
        
        # Quick result
        if metric.is_within_sla():
            print(f"   ✅ SLA PASS - Processed in {metric.processing_time():.1f}s")
        else:
            print(f"   ❌ SLA FAIL - Took {metric.processing_time():.1f}s (limit: 300s)")
    
    # Print final summary
    monitor.print_performance_summary()
    
    # Cleanup
    print("\n🧹 Cleaning up test files...")
    processor.cleanup_old_files(days=0)


def create_test_video(duration: int, resolution: tuple, name: str) -> str:
    """Create a test video with specified parameters"""
    import cv2
    import numpy as np
    
    output_dir = Path("./production_monitoring/test_videos")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = output_dir / f"{name}.mp4"
    
    # Video parameters
    fps = 30
    width, height = resolution
    total_frames = duration * fps
    
    # Create video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
    
    print(f"   Creating test video: {total_frames} frames at {width}x{height}...")
    
    # Generate frames with scene changes
    for i in range(total_frames):
        # Create frame
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        
        # Add scene changes every 30 seconds
        scene = i // (fps * 30)
        base_color = ((scene * 40) % 255, (scene * 60) % 255, (scene * 80) % 255)
        frame[:] = base_color
        
        # Add motion
        x = int((i % (fps * 3)) / (fps * 3) * (width - 200))
        y = height // 2 - 50
        cv2.rectangle(frame, (x, y), (x + 200, y + 100), (0, 255, 0), -1)
        
        # Add text
        cv2.putText(frame, f"Scene {scene + 1} - Frame {i}", 
                   (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 
                   min(1.0, width / 1920), (255, 255, 255), 2)
        
        out.write(frame)
        
        # Progress indicator
        if i % (fps * 10) == 0:  # Every 10 seconds
            print(f"      Generated {i}/{total_frames} frames...", end='\r')
    
    out.release()
    print(f"      ✅ Test video created: {output_path}")
    
    return str(output_path)


if __name__ == "__main__":
    main()