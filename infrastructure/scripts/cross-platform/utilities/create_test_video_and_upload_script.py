#!/usr/bin/env python3
"""
Auriel AI Video Upload Workflow Automation
==========================================

This script creates a test video and automates the upload process for testing
the complete viral clip generation workflow.

Tasks:
1. Create a test video file using OpenCV (synthetic content)
2. Implement automated upload to the video processing server
3. Monitor upload progress and trigger AI processing
4. Provide real-time status updates

Usage:
    python create_test_video_and_upload_script.py [--video-duration 10] [--upload-endpoint http://localhost:8000]
"""

import os
import sys
import time
import json
import uuid
import asyncio
import aiohttp
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

try:
    import cv2
    import numpy as np
    print("✅ OpenCV available for video generation")
except ImportError:
    print("❌ OpenCV not available, will use placeholder video")
    cv2 = None
    np = None

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestVideoGenerator:
    """Generate test videos for upload testing."""
    
    def __init__(self):
        self.output_dir = Path("test_videos")
        self.output_dir.mkdir(exist_ok=True)
    
    def create_synthetic_video(self, duration_seconds: int = 10, fps: int = 30) -> str:
        """Create a synthetic test video with colorful patterns."""
        if not cv2:
            return self.create_placeholder_video(duration_seconds)
        
        video_filename = f"test_video_{int(time.time())}.mp4"
        video_path = self.output_dir / video_filename
        
        # Video properties
        width, height = 1280, 720
        total_frames = duration_seconds * fps
        
        # Create video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(str(video_path), fourcc, fps, (width, height))
        
        logger.info(f"🎬 Creating synthetic video: {video_path}")
        logger.info(f"   Duration: {duration_seconds}s, FPS: {fps}, Frames: {total_frames}")
        
        try:
            for frame_num in range(total_frames):
                # Create colorful animated pattern
                frame = np.zeros((height, width, 3), dtype=np.uint8)
                
                # Animated gradient background
                t = frame_num / total_frames
                for y in range(height):
                    for x in range(width):
                        r = int(128 + 127 * np.sin(t * 2 * np.pi + x / 100))
                        g = int(128 + 127 * np.sin(t * 2 * np.pi + y / 100))
                        b = int(128 + 127 * np.sin(t * 2 * np.pi + (x + y) / 200))
                        frame[y, x] = [b, g, r]  # BGR format
                
                # Add moving text
                text = f"Auriel AI Test Video - Frame {frame_num + 1}/{total_frames}"
                text_x = int(50 + 100 * np.sin(t * 4 * np.pi))
                text_y = height // 2
                
                cv2.putText(frame, text, (text_x, text_y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                
                # Add timestamp
                timestamp = f"Time: {t:.2f}s"
                cv2.putText(frame, timestamp, (50, 50), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # Add moving shapes for visual interest
                center_x = int(width // 2 + 200 * np.cos(t * 6 * np.pi))
                center_y = int(height // 2 + 100 * np.sin(t * 6 * np.pi))
                cv2.circle(frame, (center_x, center_y), 50, (0, 255, 255), -1)
                
                writer.write(frame)
                
                # Progress update
                if frame_num % (fps * 2) == 0:  # Every 2 seconds
                    progress = (frame_num / total_frames) * 100
                    logger.info(f"   Progress: {progress:.1f}%")
            
            writer.release()
            logger.info(f"✅ Test video created: {video_path}")
            logger.info(f"   File size: {video_path.stat().st_size / (1024*1024):.2f} MB")
            
            return str(video_path)
            
        except Exception as e:
            writer.release()
            logger.error(f"❌ Error creating video: {e}")
            raise
    
    def create_placeholder_video(self, duration_seconds: int) -> str:
        """Create a placeholder video file when OpenCV is not available."""
        logger.warning("⚠️ Creating placeholder video (OpenCV not available)")
        
        # Create a small dummy file for testing upload mechanics
        video_filename = f"placeholder_video_{int(time.time())}.mp4"
        video_path = self.output_dir / video_filename
        
        # Create minimal MP4-like content (not a real video, just for upload testing)
        placeholder_content = b"PLACEHOLDER_VIDEO_CONTENT_FOR_TESTING" * 1000  # ~35KB
        placeholder_content += f"_DURATION_{duration_seconds}_SECONDS".encode() * 100
        
        with open(video_path, "wb") as f:
            f.write(placeholder_content)
        
        logger.info(f"✅ Placeholder video created: {video_path}")
        logger.info(f"   File size: {video_path.stat().st_size / 1024:.2f} KB")
        
        return str(video_path)


class AutomatedUploader:
    """Automated video upload client for testing."""
    
    def __init__(self, server_url: str = "http://localhost:8000"):
        self.server_url = server_url.rstrip("/")
        self.session = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def check_server_health(self) -> Dict[str, Any]:
        """Check if the video processing server is healthy."""
        try:
            async with self.session.get(f"{self.server_url}/health") as response:
                if response.status == 200:
                    health_data = await response.json()
                    logger.info("✅ Video processing server is healthy")
                    return health_data
                else:
                    logger.error(f"❌ Server health check failed: {response.status}")
                    return {}
        except Exception as e:
            logger.error(f"❌ Cannot connect to server: {e}")
            return {}
    
    async def upload_video_single(self, video_path: str, platforms: list = None) -> Dict[str, Any]:
        """Upload video using single file upload endpoint."""
        if platforms is None:
            platforms = ["tiktok", "youtube_shorts", "instagram_reels"]
        
        logger.info(f"📤 Starting single file upload: {video_path}")
        
        try:
            # Prepare form data
            video_filename = Path(video_path).name
            
            data = aiohttp.FormData()
            data.add_field('file', 
                          open(video_path, 'rb'), 
                          filename=video_filename,
                          content_type='video/mp4')
            
            # Upload file
            logger.info("   Sending file to server...")
            async with self.session.post(f"{self.server_url}/api/upload/single", data=data) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"✅ Upload successful! Video ID: {result.get('videoId')}")
                    return result
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Upload failed: {response.status} - {error_text}")
                    return {"success": False, "error": error_text}
                    
        except Exception as e:
            logger.error(f"❌ Upload error: {e}")
            return {"success": False, "error": str(e)}
    
    async def process_video(self, video_path: str, platforms: list = None, analysis_depth: str = "comprehensive") -> Dict[str, Any]:
        """Process video through AI pipeline."""
        if platforms is None:
            platforms = ["tiktok", "youtube_shorts", "instagram_reels"]
        
        logger.info(f"🧠 Starting AI processing: {video_path}")
        logger.info(f"   Platforms: {platforms}")
        logger.info(f"   Analysis depth: {analysis_depth}")
        
        try:
            # Prepare form data
            video_filename = Path(video_path).name
            
            data = aiohttp.FormData()
            data.add_field('video_file',
                          open(video_path, 'rb'),
                          filename=video_filename,
                          content_type='video/mp4')
            data.add_field('target_platforms', json.dumps(platforms))
            data.add_field('analysis_depth', analysis_depth)
            
            # Start processing
            async with self.session.post(f"{self.server_url}/process/video", data=data) as response:
                if response.status == 200:
                    result = await response.json()
                    job_id = result.get('job_id')
                    logger.info(f"✅ Processing started! Job ID: {job_id}")
                    
                    # Monitor processing progress
                    return await self.monitor_processing_job(job_id)
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Processing failed: {response.status} - {error_text}")
                    return {"success": False, "error": error_text}
                    
        except Exception as e:
            logger.error(f"❌ Processing error: {e}")
            return {"success": False, "error": str(e)}
    
    async def monitor_processing_job(self, job_id: str, timeout_seconds: int = 300) -> Dict[str, Any]:
        """Monitor processing job until completion."""
        logger.info(f"👀 Monitoring job {job_id} (timeout: {timeout_seconds}s)")
        
        start_time = time.time()
        last_progress = -1
        
        while time.time() - start_time < timeout_seconds:
            try:
                # Get job status
                async with self.session.get(f"{self.server_url}/jobs/{job_id}/status") as response:
                    if response.status == 200:
                        status_data = await response.json()
                        progress = status_data.get('progress', 0)
                        status = status_data.get('status', 'unknown')
                        current_step = status_data.get('current_step', 'unknown')
                        
                        # Log progress updates
                        if progress != last_progress:
                            logger.info(f"   Progress: {progress}% - {current_step}")
                            last_progress = progress
                        
                        # Check if completed
                        if status == 'completed':
                            logger.info("✅ Processing completed!")
                            
                            # Get results
                            async with self.session.get(f"{self.server_url}/jobs/{job_id}/results") as results_response:
                                if results_response.status == 200:
                                    results = await results_response.json()
                                    return results
                                else:
                                    logger.warning("⚠️ Could not fetch results")
                                    return {"success": True, "status": "completed", "job_id": job_id}
                        
                        elif status == 'failed':
                            error = status_data.get('error', 'Unknown error')
                            logger.error(f"❌ Processing failed: {error}")
                            return {"success": False, "error": error}
                        
                        # Wait before next check
                        await asyncio.sleep(2)
                    
                    else:
                        logger.warning(f"⚠️ Status check failed: {response.status}")
                        await asyncio.sleep(5)
                        
            except Exception as e:
                logger.warning(f"⚠️ Status check error: {e}")
                await asyncio.sleep(5)
        
        logger.error(f"❌ Processing timeout after {timeout_seconds} seconds")
        return {"success": False, "error": "Processing timeout"}
    
    async def get_supported_platforms(self) -> Dict[str, Any]:
        """Get supported platforms information."""
        try:
            async with self.session.get(f"{self.server_url}/platforms") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    return {}
        except Exception as e:
            logger.warning(f"Could not get platforms info: {e}")
            return {}


class WorkflowOrchestrator:
    """Orchestrate the complete video upload and processing workflow."""
    
    def __init__(self, server_url: str = "http://localhost:8000"):
        self.server_url = server_url
        self.video_generator = TestVideoGenerator()
        self.workflow_results = {
            'workflow_id': str(uuid.uuid4()),
            'start_time': datetime.now().isoformat(),
            'steps': [],
            'success': False,
            'errors': []
        }
    
    async def run_complete_workflow(
        self,
        video_duration: int = 10,
        platforms: list = None,
        analysis_depth: str = "comprehensive"
    ) -> Dict[str, Any]:
        """Run the complete video upload and viral clip generation workflow."""
        
        if platforms is None:
            platforms = ["tiktok", "youtube_shorts", "instagram_reels"]
        
        logger.info("🚀 Starting Complete Video Upload & Viral Clip Generation Workflow")
        logger.info(f"   Workflow ID: {self.workflow_results['workflow_id']}")
        logger.info(f"   Video Duration: {video_duration}s")
        logger.info(f"   Target Platforms: {platforms}")
        logger.info(f"   Analysis Depth: {analysis_depth}")
        
        try:
            # Step 1: Create test video
            await self._log_step("create_video", "Creating test video...")
            video_path = self.video_generator.create_synthetic_video(video_duration)
            await self._complete_step("create_video", {"video_path": video_path, "success": True})
            
            # Step 2: Initialize uploader and check server
            await self._log_step("check_server", "Checking video processing server...")
            async with AutomatedUploader(self.server_url) as uploader:
                
                # Health check
                health_data = await uploader.check_server_health()
                if not health_data:
                    raise Exception("Video processing server is not available")
                await self._complete_step("check_server", {"health": health_data, "success": True})
                
                # Get platform info
                await self._log_step("get_platforms", "Getting supported platforms...")
                platforms_info = await uploader.get_supported_platforms()
                await self._complete_step("get_platforms", {"platforms": platforms_info, "success": True})
                
                # Step 3: Upload and process video
                await self._log_step("process_video", f"Processing video through {len(platforms)} platforms...")
                processing_results = await uploader.process_video(video_path, platforms, analysis_depth)
                
                if processing_results.get('success', False):
                    await self._complete_step("process_video", processing_results)
                    logger.info("✅ Video processing completed successfully!")
                    
                    # Step 4: Analyze results
                    await self._log_step("analyze_results", "Analyzing viral clip generation results...")
                    analysis = self._analyze_processing_results(processing_results)
                    await self._complete_step("analyze_results", analysis)
                    
                    self.workflow_results['success'] = True
                    logger.info("🎉 Complete workflow successful!")
                    
                else:
                    raise Exception(f"Video processing failed: {processing_results.get('error', 'Unknown error')}")
        
        except Exception as e:
            logger.error(f"❌ Workflow error: {e}")
            self.workflow_results['errors'].append(str(e))
            await self._complete_step("workflow_error", {"error": str(e), "success": False})
        
        finally:
            # Finalize workflow results
            self.workflow_results['end_time'] = datetime.now().isoformat()
            self.workflow_results['total_steps'] = len(self.workflow_results['steps'])
            
            # Print summary
            self._print_workflow_summary()
            
            return self.workflow_results
    
    async def _log_step(self, step_name: str, description: str):
        """Log a workflow step."""
        step_data = {
            'step_name': step_name,
            'description': description,
            'start_time': datetime.now().isoformat(),
            'status': 'in_progress'
        }
        self.workflow_results['steps'].append(step_data)
        logger.info(f"📋 {description}")
    
    async def _complete_step(self, step_name: str, result_data: Dict[str, Any]):
        """Complete a workflow step."""
        for step in self.workflow_results['steps']:
            if step['step_name'] == step_name and step['status'] == 'in_progress':
                step['end_time'] = datetime.now().isoformat()
                step['status'] = 'completed' if result_data.get('success', False) else 'failed'
                step['result'] = result_data
                break
    
    def _analyze_processing_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the processing results for viral clip generation."""
        analysis = {
            'success': True,
            'summary': {},
            'viral_potential': {},
            'platform_optimization': {},
            'recommendations': []
        }
        
        try:
            # Extract results data
            job_results = results.get('results', {})
            
            # Analyze clips
            clips = job_results.get('clips_selected', [])
            analysis['summary']['total_clips_generated'] = len(clips)
            
            if clips:
                viral_scores = [clip.get('viral_score', 0) for clip in clips]
                analysis['viral_potential'] = {
                    'average_viral_score': sum(viral_scores) / len(viral_scores),
                    'max_viral_score': max(viral_scores),
                    'min_viral_score': min(viral_scores),
                    'clips_above_threshold': len([s for s in viral_scores if s > 0.7])
                }
            
            # Analyze platform exports
            platform_exports = job_results.get('platform_exports', {})
            analysis['platform_optimization'] = {
                'platforms_configured': len(platform_exports),
                'export_ready_count': len([p for p in platform_exports.values() if p.get('export_ready', False)]),
                'platform_details': platform_exports
            }
            
            # Generate recommendations
            if analysis['viral_potential'].get('average_viral_score', 0) > 0.8:
                analysis['recommendations'].append("🔥 High viral potential detected - prioritize these clips")
            
            if analysis['platform_optimization']['export_ready_count'] == len(platform_exports):
                analysis['recommendations'].append("✅ All platforms ready for export")
            
            analysis['recommendations'].append(f"🎯 Recommended posting times: {job_results.get('summary', {}).get('recommended_posting_times', [])}")
            
        except Exception as e:
            logger.warning(f"⚠️ Analysis error: {e}")
            analysis['success'] = False
            analysis['error'] = str(e)
        
        return analysis
    
    def _print_workflow_summary(self):
        """Print a summary of the workflow execution."""
        print("\n" + "="*60)
        print("🎬 AURIEL AI VIDEO UPLOAD & VIRAL CLIP WORKFLOW SUMMARY")
        print("="*60)
        
        print(f"Workflow ID: {self.workflow_results['workflow_id']}")
        print(f"Status: {'✅ SUCCESS' if self.workflow_results['success'] else '❌ FAILED'}")
        print(f"Total Steps: {self.workflow_results['total_steps']}")
        
        if 'end_time' in self.workflow_results:
            start = datetime.fromisoformat(self.workflow_results['start_time'])
            end = datetime.fromisoformat(self.workflow_results['end_time'])
            duration = (end - start).total_seconds()
            print(f"Duration: {duration:.2f} seconds")
        
        # Step details
        print(f"\nStep Details:")
        for step in self.workflow_results['steps']:
            status_emoji = "✅" if step['status'] == 'completed' else "❌" if step['status'] == 'failed' else "🔄"
            print(f"  {status_emoji} {step['step_name']}: {step['description']}")
            
            if step['status'] == 'completed' and 'result' in step:
                result = step['result']
                if step['step_name'] == 'process_video' and 'results' in result:
                    job_results = result['results']
                    print(f"      📊 AI Systems Used: {result.get('performance_metrics', {}).get('ai_systems_used', 'Unknown')}")
                    print(f"      🎬 Clips Generated: {job_results.get('summary', {}).get('total_clips', 0)}")
                    print(f"      🎯 Platforms: {job_results.get('summary', {}).get('platforms_configured', 0)}")
                    
                    viral_score = job_results.get('summary', {}).get('estimated_viral_potential', 0)
                    print(f"      🔥 Viral Potential: {viral_score:.2f}/1.0")
        
        # Errors
        if self.workflow_results['errors']:
            print(f"\n❌ Errors ({len(self.workflow_results['errors'])}):")
            for error in self.workflow_results['errors']:
                print(f"  • {error}")
        
        print("="*60)


async def main():
    """Main function for the video upload workflow."""
    parser = argparse.ArgumentParser(description="Auriel AI Video Upload & Viral Clip Generation Test")
    parser.add_argument(
        "--video-duration",
        type=int,
        default=10,
        help="Duration of test video in seconds (default: 10)"
    )
    parser.add_argument(
        "--server-url",
        type=str,
        default="http://localhost:8000",
        help="Video processing server URL (default: http://localhost:8000)"
    )
    parser.add_argument(
        "--platforms",
        nargs="+",
        default=["tiktok", "youtube_shorts", "instagram_reels"],
        help="Target platforms for viral clips"
    )
    parser.add_argument(
        "--analysis-depth",
        choices=["quick", "standard", "comprehensive"],
        default="comprehensive",
        help="AI analysis depth (default: comprehensive)"
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Save workflow results to JSON file"
    )
    
    args = parser.parse_args()
    
    # Create workflow orchestrator
    orchestrator = WorkflowOrchestrator(args.server_url)
    
    try:
        # Run complete workflow
        results = await orchestrator.run_complete_workflow(
            video_duration=args.video_duration,
            platforms=args.platforms,
            analysis_depth=args.analysis_depth
        )
        
        # Save results if requested
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            logger.info(f"📄 Results saved to {args.output}")
        
        # Return exit code based on success
        return 0 if results['success'] else 1
        
    except KeyboardInterrupt:
        print("\n🛑 Workflow interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Workflow error: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)