#!/usr/bin/env python3
"""
Comprehensive End-to-End Video Processing Pipeline Test
=======================================================

This test validates the entire video processing pipeline from upload to download:
1. Video upload (frontend → backend)
2. AI processing triggers and completion
3. Clip generation with viral scoring
4. Export functionality with platform optimization
5. Real-time WebSocket updates
6. Error handling and edge cases
7. Download endpoints

Author: Auriel AI Test Team
Version: 1.0.0
"""

import asyncio
import json
import time
import os
import sys
import tempfile
import shutil
import hashlib
import random
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import aiohttp
import websockets
import requests
import numpy as np
import logging
from dataclasses import dataclass
from enum import Enum

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TestStatus(Enum):
    """Test status enumeration"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass
class TestResult:
    """Test result data class"""
    test_name: str
    status: TestStatus
    duration: float
    message: str
    details: Dict[str, Any]
    timestamp: float = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()


class VideoProcessingE2ETest:
    """Comprehensive End-to-End Video Processing Pipeline Test Suite"""
    
    # Service URLs
    API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
    UPLOAD_SERVICE_URL = os.getenv("UPLOAD_SERVICE_URL", "http://localhost:3002")
    AI_ORCHESTRATOR_URL = os.getenv("AI_ORCHESTRATOR_URL", "http://localhost:8002")
    WEBSOCKET_URL = os.getenv("WEBSOCKET_URL", "ws://localhost:8000")
    EXPORT_SERVICE_URL = os.getenv("EXPORT_SERVICE_URL", "http://localhost:8003")
    
    def __init__(self):
        """Initialize test suite"""
        self.test_id = f"e2e_test_{int(time.time())}_{random.randint(1000, 9999)}"
        self.test_results: List[TestResult] = []
        self.temp_dir = None
        self.test_video_path = None
        self.test_user_id = f"test_user_{random.randint(1000, 9999)}"
        self.test_token = None
        self.websocket_connection = None
        
    async def setup(self):
        """Set up test environment"""
        logger.info(f"Setting up test environment for test ID: {self.test_id}")
        
        # Create temporary directory
        self.temp_dir = tempfile.mkdtemp(prefix=f"auriel_e2e_{self.test_id}_")
        logger.info(f"Created temp directory: {self.temp_dir}")
        
        # Create test video
        await self._create_test_video()
        
        # Get authentication token (if needed)
        await self._authenticate()
        
        logger.info("Test environment setup complete")
    
    async def teardown(self):
        """Clean up test environment"""
        logger.info("Cleaning up test environment")
        
        # Close WebSocket connection
        if self.websocket_connection:
            await self.websocket_connection.close()
        
        # Remove temporary directory
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
            logger.info(f"Removed temp directory: {self.temp_dir}")
    
    async def _create_test_video(self, duration_seconds: int = 10, fps: int = 30):
        """Create a test video file using FFmpeg or fallback method"""
        logger.info(f"Creating test video: {duration_seconds}s @ {fps}fps")
        
        self.test_video_path = os.path.join(self.temp_dir, "test_video.mp4")
        
        try:
            # Try to use FFmpeg to create a real video
            ffmpeg_cmd = [
                "ffmpeg", "-y",
                "-f", "lavfi",
                "-i", f"testsrc=duration={duration_seconds}:size=1280x720:rate={fps}",
                "-f", "lavfi",
                "-i", f"sine=frequency=1000:duration={duration_seconds}",
                "-c:v", "libx264",
                "-preset", "ultrafast",
                "-c:a", "aac",
                "-b:a", "128k",
                "-pix_fmt", "yuv420p",
                self.test_video_path
            ]
            
            result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
            if result.returncode == 0:
                logger.info(f"Created test video with FFmpeg: {self.test_video_path}")
                logger.info(f"Video size: {os.path.getsize(self.test_video_path)} bytes")
                return
        except Exception as e:
            logger.warning(f"FFmpeg not available, using fallback: {e}")
        
        # Fallback: Create a mock video file
        video_data = self._generate_mock_video_data(duration_seconds, fps)
        with open(self.test_video_path, 'wb') as f:
            f.write(video_data)
        
        logger.info(f"Created mock test video: {self.test_video_path}")
        logger.info(f"Video size: {os.path.getsize(self.test_video_path)} bytes")
    
    def _generate_mock_video_data(self, duration_seconds: int, fps: int) -> bytes:
        """Generate mock video data that mimics MP4 structure"""
        # Create a simple MP4-like structure
        # This is a simplified mock - real MP4s are much more complex
        ftyp_box = b'ftyp' + b'isom' + b'\x00\x00\x02\x00' + b'isomiso2mp41'
        
        # Mock mdat box with frame data
        frame_count = duration_seconds * fps
        frame_size = 1024  # 1KB per frame (mock)
        mdat_data = b''.join([b'FRAME' + bytes([i % 256]) * (frame_size - 5) for i in range(frame_count)])
        mdat_size = len(mdat_data) + 8
        mdat_box = mdat_size.to_bytes(4, 'big') + b'mdat' + mdat_data
        
        # Combine boxes
        video_data = b'\x00\x00\x00\x20' + ftyp_box + mdat_box
        
        return video_data
    
    async def _authenticate(self):
        """Authenticate and get test token"""
        try:
            # Mock authentication for testing
            self.test_token = f"test_token_{self.test_id}"
            logger.info("Authentication completed (mock)")
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
    
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with authentication"""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": f"AurielAI-E2E-Test/{self.test_id}"
        }
        if self.test_token:
            headers["Authorization"] = f"Bearer {self.test_token}"
        return headers
    
    async def test_1_service_health_check(self) -> TestResult:
        """Test 1: Verify all services are healthy"""
        test_name = "Service Health Check"
        logger.info(f"\n{'='*60}")
        logger.info(f"TEST 1: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        
        services = {
            "API Gateway": f"{self.API_BASE_URL}/health",
            "Upload Service": f"{self.UPLOAD_SERVICE_URL}/health",
            "AI Orchestrator": f"{self.AI_ORCHESTRATOR_URL}/health",
            "Export Service": f"{self.EXPORT_SERVICE_URL}/health",
            "WebSocket": f"{self.WEBSOCKET_URL.replace('ws', 'http')}/health"
        }
        
        health_results = {}
        all_healthy = True
        
        for service_name, health_url in services.items():
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(health_url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            health_results[service_name] = {
                                "status": "healthy",
                                "response_time": time.time() - start_time,
                                "details": data
                            }
                            logger.info(f"✅ {service_name}: Healthy")
                        else:
                            health_results[service_name] = {
                                "status": "unhealthy",
                                "http_status": resp.status,
                                "error": await resp.text()
                            }
                            all_healthy = False
                            logger.error(f"❌ {service_name}: Unhealthy (Status: {resp.status})")
            except Exception as e:
                health_results[service_name] = {
                    "status": "unreachable",
                    "error": str(e)
                }
                all_healthy = False
                logger.error(f"❌ {service_name}: Unreachable - {e}")
        
        duration = time.time() - start_time
        
        if all_healthy:
            return TestResult(
                test_name=test_name,
                status=TestStatus.SUCCESS,
                duration=duration,
                message="All services are healthy",
                details={"services": health_results}
            )
        else:
            return TestResult(
                test_name=test_name,
                status=TestStatus.FAILED,
                duration=duration,
                message="Some services are unhealthy or unreachable",
                details={"services": health_results}
            )
    
    async def test_2_video_upload(self) -> TestResult:
        """Test 2: Upload video from frontend to backend"""
        test_name = "Video Upload"
        logger.info(f"\n{'='*60}")
        logger.info(f"TEST 2: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # Initialize upload
            init_data = {
                "filename": os.path.basename(self.test_video_path),
                "fileSize": os.path.getsize(self.test_video_path),
                "contentType": "video/mp4",
                "userId": self.test_user_id
            }
            
            async with aiohttp.ClientSession() as session:
                # Initialize upload
                logger.info("Initializing upload...")
                async with session.post(
                    f"{self.API_BASE_URL}/api/v1/video/upload/initialize",
                    json=init_data,
                    headers=self._get_headers()
                ) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        raise Exception(f"Upload initialization failed: {resp.status} - {error_text}")
                    
                    init_response = await resp.json()
                    upload_id = init_response.get("uploadId")
                    chunk_size = init_response.get("chunkSize", 5 * 1024 * 1024)  # 5MB default
                    
                logger.info(f"Upload initialized: {upload_id}")
                
                # Upload chunks
                file_size = os.path.getsize(self.test_video_path)
                total_chunks = (file_size + chunk_size - 1) // chunk_size
                uploaded_chunks = 0
                
                with open(self.test_video_path, 'rb') as f:
                    for chunk_index in range(total_chunks):
                        chunk_data = f.read(chunk_size)
                        if not chunk_data:
                            break
                        
                        # Create form data for chunk
                        form_data = aiohttp.FormData()
                        form_data.add_field(
                            'chunk',
                            chunk_data,
                            filename=f'chunk_{chunk_index}',
                            content_type='application/octet-stream'
                        )
                        
                        # Upload chunk
                        async with session.post(
                            f"{self.API_BASE_URL}/api/v1/video/upload/{upload_id}/chunk/{chunk_index}",
                            data=form_data,
                            headers={"Authorization": self._get_headers().get("Authorization", "")}
                        ) as resp:
                            if resp.status != 200:
                                error_text = await resp.text()
                                raise Exception(f"Chunk {chunk_index} upload failed: {resp.status} - {error_text}")
                        
                        uploaded_chunks += 1
                        progress = (uploaded_chunks / total_chunks) * 100
                        logger.info(f"Uploaded chunk {chunk_index + 1}/{total_chunks} ({progress:.1f}%)")
                
                # Complete upload
                logger.info("Completing upload...")
                async with session.post(
                    f"{self.API_BASE_URL}/api/v1/video/upload/{upload_id}/complete",
                    headers=self._get_headers()
                ) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        raise Exception(f"Upload completion failed: {resp.status} - {error_text}")
                    
                    completion_response = await resp.json()
                    video_id = completion_response.get("videoId")
                
                duration = time.time() - start_time
                throughput_mbps = (file_size / (1024 * 1024)) / duration
                
                logger.info(f"✅ Upload completed successfully")
                logger.info(f"Video ID: {video_id}")
                logger.info(f"Upload time: {duration:.2f}s")
                logger.info(f"Throughput: {throughput_mbps:.2f} MB/s")
                
                return TestResult(
                    test_name=test_name,
                    status=TestStatus.SUCCESS,
                    duration=duration,
                    message=f"Video uploaded successfully in {duration:.2f}s",
                    details={
                        "upload_id": upload_id,
                        "video_id": video_id,
                        "file_size": file_size,
                        "chunks_uploaded": uploaded_chunks,
                        "throughput_mbps": throughput_mbps
                    }
                )
                
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ Upload failed: {e}")
            return TestResult(
                test_name=test_name,
                status=TestStatus.FAILED,
                duration=duration,
                message=f"Upload failed: {str(e)}",
                details={"error": str(e)}
            )
    
    async def test_3_ai_processing(self, video_id: Optional[str] = None) -> TestResult:
        """Test 3: Verify AI processing triggers and completes"""
        test_name = "AI Processing"
        logger.info(f"\n{'='*60}")
        logger.info(f"TEST 3: {test_name}")
        logger.info(f"{'='*60}")
        
        if not video_id:
            # Try to get video_id from previous test
            upload_result = next((r for r in self.test_results if r.test_name == "Video Upload"), None)
            if upload_result and upload_result.status == TestStatus.SUCCESS:
                video_id = upload_result.details.get("video_id")
            
            if not video_id:
                return TestResult(
                    test_name=test_name,
                    status=TestStatus.SKIPPED,
                    duration=0,
                    message="Skipped: No video ID available",
                    details={"reason": "Previous upload test failed or didn't provide video ID"}
                )
        
        start_time = time.time()
        
        try:
            # Trigger comprehensive AI processing
            process_data = {
                "videoId": video_id,
                "userId": self.test_user_id,
                "processingOptions": {
                    "enableAllSystems": True,
                    "targetPlatforms": ["tiktok", "youtube_shorts", "instagram_reels"],
                    "qualityPreset": "high",
                    "maxClipsPerPlatform": 5
                }
            }
            
            async with aiohttp.ClientSession() as session:
                # Start processing
                logger.info(f"Triggering AI processing for video: {video_id}")
                async with session.post(
                    f"{self.API_BASE_URL}/api/v1/video/process/comprehensive",
                    json=process_data,
                    headers=self._get_headers()
                ) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        raise Exception(f"Processing trigger failed: {resp.status} - {error_text}")
                    
                    process_response = await resp.json()
                    job_id = process_response.get("jobId")
                
                logger.info(f"Processing job created: {job_id}")
                
                # Monitor processing status
                max_wait_time = 300  # 5 minutes max
                poll_interval = 5  # Check every 5 seconds
                elapsed_time = 0
                processing_complete = False
                final_status = None
                ai_systems_progress = {}
                
                while elapsed_time < max_wait_time:
                    async with session.get(
                        f"{self.API_BASE_URL}/api/v1/video/jobs/{job_id}/status",
                        headers=self._get_headers()
                    ) as resp:
                        if resp.status == 200:
                            status_data = await resp.json()
                            current_status = status_data.get("status")
                            progress = status_data.get("progress", 0)
                            stage = status_data.get("stage", "unknown")
                            ai_systems = status_data.get("aiSystems", {})
                            
                            logger.info(f"Processing status: {current_status} - Stage: {stage} - Progress: {progress}%")
                            
                            # Track AI systems progress
                            for system_id, system_data in ai_systems.items():
                                if system_data.get("status") == "completed":
                                    ai_systems_progress[system_id] = system_data
                            
                            if current_status in ["completed", "failed", "error"]:
                                processing_complete = True
                                final_status = status_data
                                break
                    
                    await asyncio.sleep(poll_interval)
                    elapsed_time += poll_interval
                
                if not processing_complete:
                    raise Exception(f"Processing timeout after {max_wait_time}s")
                
                if final_status.get("status") != "completed":
                    raise Exception(f"Processing failed with status: {final_status.get('status')}")
                
                # Get processing results
                async with session.get(
                    f"{self.API_BASE_URL}/api/v1/video/jobs/{job_id}/results",
                    headers=self._get_headers()
                ) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        raise Exception(f"Failed to get results: {resp.status} - {error_text}")
                    
                    results_data = await resp.json()
                
                duration = time.time() - start_time
                
                logger.info(f"✅ AI processing completed successfully")
                logger.info(f"Processing time: {duration:.2f}s")
                logger.info(f"AI systems completed: {len(ai_systems_progress)}/52")
                logger.info(f"Clips generated: {results_data.get('totalClips', 0)}")
                
                return TestResult(
                    test_name=test_name,
                    status=TestStatus.SUCCESS,
                    duration=duration,
                    message=f"AI processing completed in {duration:.2f}s",
                    details={
                        "job_id": job_id,
                        "video_id": video_id,
                        "ai_systems_completed": len(ai_systems_progress),
                        "total_clips": results_data.get('totalClips', 0),
                        "viral_score": results_data.get('viralScore', 0),
                        "processing_stages": final_status.get("stages", []),
                        "results": results_data
                    }
                )
                
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ AI processing failed: {e}")
            return TestResult(
                test_name=test_name,
                status=TestStatus.FAILED,
                duration=duration,
                message=f"AI processing failed: {str(e)}",
                details={"error": str(e), "video_id": video_id}
            )
    
    async def test_4_clip_generation(self, job_id: Optional[str] = None) -> TestResult:
        """Test 4: Check clip generation and export functionality"""
        test_name = "Clip Generation & Export"
        logger.info(f"\n{'='*60}")
        logger.info(f"TEST 4: {test_name}")
        logger.info(f"{'='*60}")
        
        if not job_id:
            # Try to get job_id from previous test
            ai_result = next((r for r in self.test_results if r.test_name == "AI Processing"), None)
            if ai_result and ai_result.status == TestStatus.SUCCESS:
                job_id = ai_result.details.get("job_id")
            
            if not job_id:
                return TestResult(
                    test_name=test_name,
                    status=TestStatus.SKIPPED,
                    duration=0,
                    message="Skipped: No job ID available",
                    details={"reason": "Previous AI processing test failed or didn't provide job ID"}
                )
        
        start_time = time.time()
        
        try:
            async with aiohttp.ClientSession() as session:
                # Get export information
                logger.info(f"Getting export information for job: {job_id}")
                async with session.get(
                    f"{self.API_BASE_URL}/api/v1/video/jobs/{job_id}/exports",
                    headers=self._get_headers()
                ) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        raise Exception(f"Failed to get exports: {resp.status} - {error_text}")
                    
                    exports_data = await resp.json()
                
                platforms = exports_data.get("platforms", {})
                total_clips = sum(len(p.get("clips", [])) for p in platforms.values())
                
                logger.info(f"Found {total_clips} clips across {len(platforms)} platforms")
                
                # Test export for each platform
                export_results = {}
                successful_exports = 0
                
                for platform, platform_data in platforms.items():
                    clips = platform_data.get("clips", [])
                    logger.info(f"\nTesting export for {platform}: {len(clips)} clips")
                    
                    platform_exports = []
                    for clip in clips[:2]:  # Test first 2 clips per platform
                        clip_id = clip.get("id")
                        
                        # Download clip
                        download_url = f"{self.API_BASE_URL}/api/v1/video/download/{job_id}/{platform}/{clip_id}"
                        logger.info(f"Downloading clip {clip_id} from {platform}")
                        
                        async with session.get(
                            download_url,
                            headers=self._get_headers()
                        ) as resp:
                            if resp.status == 200:
                                content_length = int(resp.headers.get('Content-Length', 0))
                                content_type = resp.headers.get('Content-Type', 'unknown')
                                
                                # Save to temp file
                                export_path = os.path.join(self.temp_dir, f"{platform}_{clip_id}.mp4")
                                with open(export_path, 'wb') as f:
                                    async for chunk in resp.content.iter_chunked(8192):
                                        f.write(chunk)
                                
                                file_size = os.path.getsize(export_path)
                                
                                platform_exports.append({
                                    "clip_id": clip_id,
                                    "file_size": file_size,
                                    "content_type": content_type,
                                    "export_path": export_path,
                                    "success": True
                                })
                                successful_exports += 1
                                logger.info(f"✅ Downloaded {clip_id}: {file_size} bytes")
                            else:
                                platform_exports.append({
                                    "clip_id": clip_id,
                                    "success": False,
                                    "error": f"HTTP {resp.status}"
                                })
                                logger.error(f"❌ Failed to download {clip_id}: HTTP {resp.status}")
                    
                    export_results[platform] = platform_exports
                
                duration = time.time() - start_time
                
                if successful_exports > 0:
                    logger.info(f"\n✅ Clip generation and export completed")
                    logger.info(f"Successfully exported: {successful_exports} clips")
                    logger.info(f"Export time: {duration:.2f}s")
                    
                    return TestResult(
                        test_name=test_name,
                        status=TestStatus.SUCCESS,
                        duration=duration,
                        message=f"Successfully exported {successful_exports} clips in {duration:.2f}s",
                        details={
                            "job_id": job_id,
                            "total_clips": total_clips,
                            "successful_exports": successful_exports,
                            "platforms": list(platforms.keys()),
                            "export_results": export_results
                        }
                    )
                else:
                    raise Exception("No clips were successfully exported")
                
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ Clip generation/export failed: {e}")
            return TestResult(
                test_name=test_name,
                status=TestStatus.FAILED,
                duration=duration,
                message=f"Clip generation/export failed: {str(e)}",
                details={"error": str(e), "job_id": job_id}
            )
    
    async def test_5_websocket_updates(self) -> TestResult:
        """Test 5: Validate real-time WebSocket updates"""
        test_name = "WebSocket Real-time Updates"
        logger.info(f"\n{'='*60}")
        logger.info(f"TEST 5: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # Create a new video upload to monitor
            updates_received = []
            connection_established = False
            
            # Connect to WebSocket
            ws_url = f"{self.WEBSOCKET_URL}/api/v1/video/ws/subscribe"
            logger.info(f"Connecting to WebSocket: {ws_url}")
            
            async with websockets.connect(ws_url) as websocket:
                connection_established = True
                logger.info("✅ WebSocket connection established")
                
                # Subscribe to user events
                subscribe_msg = {
                    "type": "subscribe",
                    "userId": self.test_user_id,
                    "events": ["upload_progress", "processing_progress", "export_complete"]
                }
                await websocket.send(json.dumps(subscribe_msg))
                logger.info(f"Subscribed to events for user: {self.test_user_id}")
                
                # Start a small upload to generate events
                upload_task = asyncio.create_task(self._trigger_test_upload())
                
                # Listen for updates
                timeout = 30  # 30 seconds timeout
                start_listen = time.time()
                
                while time.time() - start_listen < timeout:
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                        update = json.loads(message)
                        updates_received.append(update)
                        
                        event_type = update.get("type", "unknown")
                        logger.info(f"📨 Received update: {event_type}")
                        
                        if event_type == "export_complete":
                            logger.info("Export complete event received - test successful")
                            break
                            
                    except asyncio.TimeoutError:
                        continue
                    except Exception as e:
                        logger.error(f"Error receiving update: {e}")
                
                # Cancel upload task if still running
                upload_task.cancel()
                try:
                    await upload_task
                except asyncio.CancelledError:
                    pass
            
            duration = time.time() - start_time
            
            if connection_established and len(updates_received) > 0:
                logger.info(f"\n✅ WebSocket test completed")
                logger.info(f"Updates received: {len(updates_received)}")
                logger.info(f"Test duration: {duration:.2f}s")
                
                return TestResult(
                    test_name=test_name,
                    status=TestStatus.SUCCESS,
                    duration=duration,
                    message=f"WebSocket working - received {len(updates_received)} updates",
                    details={
                        "connection_established": connection_established,
                        "updates_received": len(updates_received),
                        "update_types": list(set(u.get("type") for u in updates_received))
                    }
                )
            else:
                raise Exception("No WebSocket updates received")
                
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ WebSocket test failed: {e}")
            return TestResult(
                test_name=test_name,
                status=TestStatus.FAILED,
                duration=duration,
                message=f"WebSocket test failed: {str(e)}",
                details={"error": str(e)}
            )
    
    async def _trigger_test_upload(self):
        """Trigger a small test upload to generate WebSocket events"""
        try:
            # Create a small test file
            small_video_path = os.path.join(self.temp_dir, "small_test.mp4")
            with open(small_video_path, 'wb') as f:
                f.write(self._generate_mock_video_data(1, 10))  # 1 second, 10fps
            
            # Upload it
            await self.test_2_video_upload()
        except Exception as e:
            logger.error(f"Test upload trigger failed: {e}")
    
    async def test_6_error_handling(self) -> TestResult:
        """Test 6: Test error handling and edge cases"""
        test_name = "Error Handling & Edge Cases"
        logger.info(f"\n{'='*60}")
        logger.info(f"TEST 6: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        error_tests = []
        
        # Test 1: Invalid file upload
        logger.info("\nTest 1: Invalid file upload")
        try:
            async with aiohttp.ClientSession() as session:
                # Try to upload non-video file
                init_data = {
                    "filename": "test.txt",
                    "fileSize": 1024,
                    "contentType": "text/plain",
                    "userId": self.test_user_id
                }
                
                async with session.post(
                    f"{self.API_BASE_URL}/api/v1/video/upload/initialize",
                    json=init_data,
                    headers=self._get_headers()
                ) as resp:
                    if resp.status == 400:
                        error_tests.append({
                            "test": "invalid_file_type",
                            "result": "passed",
                            "message": "Correctly rejected non-video file"
                        })
                        logger.info("✅ Correctly rejected non-video file")
                    else:
                        error_tests.append({
                            "test": "invalid_file_type",
                            "result": "failed",
                            "message": f"Accepted invalid file type (status: {resp.status})"
                        })
                        logger.error("❌ Accepted invalid file type")
        except Exception as e:
            error_tests.append({
                "test": "invalid_file_type",
                "result": "error",
                "message": str(e)
            })
        
        # Test 2: Oversized file
        logger.info("\nTest 2: Oversized file handling")
        try:
            async with aiohttp.ClientSession() as session:
                # Try to upload file exceeding size limit
                init_data = {
                    "filename": "huge_video.mp4",
                    "fileSize": 11 * 1024 * 1024 * 1024,  # 11GB
                    "contentType": "video/mp4",
                    "userId": self.test_user_id
                }
                
                async with session.post(
                    f"{self.API_BASE_URL}/api/v1/video/upload/initialize",
                    json=init_data,
                    headers=self._get_headers()
                ) as resp:
                    if resp.status in [400, 413]:
                        error_tests.append({
                            "test": "oversized_file",
                            "result": "passed",
                            "message": "Correctly rejected oversized file"
                        })
                        logger.info("✅ Correctly rejected oversized file")
                    else:
                        error_tests.append({
                            "test": "oversized_file",
                            "result": "failed",
                            "message": f"Accepted oversized file (status: {resp.status})"
                        })
                        logger.error("❌ Accepted oversized file")
        except Exception as e:
            error_tests.append({
                "test": "oversized_file",
                "result": "error",
                "message": str(e)
            })
        
        # Test 3: Invalid job ID
        logger.info("\nTest 3: Invalid job ID handling")
        try:
            async with aiohttp.ClientSession() as session:
                fake_job_id = "invalid_job_id_12345"
                async with session.get(
                    f"{self.API_BASE_URL}/api/v1/video/jobs/{fake_job_id}/status",
                    headers=self._get_headers()
                ) as resp:
                    if resp.status == 404:
                        error_tests.append({
                            "test": "invalid_job_id",
                            "result": "passed",
                            "message": "Correctly returned 404 for invalid job"
                        })
                        logger.info("✅ Correctly returned 404 for invalid job")
                    else:
                        error_tests.append({
                            "test": "invalid_job_id",
                            "result": "failed",
                            "message": f"Unexpected response for invalid job (status: {resp.status})"
                        })
                        logger.error("❌ Unexpected response for invalid job")
        except Exception as e:
            error_tests.append({
                "test": "invalid_job_id",
                "result": "error",
                "message": str(e)
            })
        
        # Test 4: Concurrent upload limit
        logger.info("\nTest 4: Concurrent upload limit")
        try:
            # This test would need actual implementation based on your concurrent upload limits
            error_tests.append({
                "test": "concurrent_upload_limit",
                "result": "skipped",
                "message": "Test requires multiple concurrent uploads"
            })
            logger.info("⚠️  Concurrent upload limit test skipped")
        except Exception as e:
            error_tests.append({
                "test": "concurrent_upload_limit",
                "result": "error",
                "message": str(e)
            })
        
        duration = time.time() - start_time
        
        # Count passed tests
        passed_tests = sum(1 for t in error_tests if t["result"] == "passed")
        total_tests = len([t for t in error_tests if t["result"] != "skipped"])
        
        if passed_tests == total_tests:
            logger.info(f"\n✅ Error handling test completed")
            logger.info(f"All {passed_tests}/{total_tests} error tests passed")
            
            return TestResult(
                test_name=test_name,
                status=TestStatus.SUCCESS,
                duration=duration,
                message=f"All error handling tests passed ({passed_tests}/{total_tests})",
                details={"tests": error_tests}
            )
        else:
            logger.error(f"\n❌ Some error handling tests failed")
            logger.error(f"Passed: {passed_tests}/{total_tests}")
            
            return TestResult(
                test_name=test_name,
                status=TestStatus.FAILED,
                duration=duration,
                message=f"Some error tests failed ({passed_tests}/{total_tests} passed)",
                details={"tests": error_tests}
            )
    
    async def test_7_performance_metrics(self) -> TestResult:
        """Test 7: Collect and validate performance metrics"""
        test_name = "Performance Metrics"
        logger.info(f"\n{'='*60}")
        logger.info(f"TEST 7: {test_name}")
        logger.info(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # Analyze results from previous tests
            metrics = {
                "upload_performance": {},
                "processing_performance": {},
                "export_performance": {},
                "overall_performance": {}
            }
            
            # Upload metrics
            upload_result = next((r for r in self.test_results if r.test_name == "Video Upload"), None)
            if upload_result and upload_result.status == TestStatus.SUCCESS:
                file_size = upload_result.details.get("file_size", 0)
                upload_duration = upload_result.duration
                throughput = upload_result.details.get("throughput_mbps", 0)
                
                metrics["upload_performance"] = {
                    "file_size_mb": file_size / (1024 * 1024),
                    "duration_seconds": upload_duration,
                    "throughput_mbps": throughput,
                    "performance_rating": "excellent" if throughput > 10 else "good" if throughput > 5 else "acceptable" if throughput > 1 else "poor"
                }
                logger.info(f"Upload throughput: {throughput:.2f} MB/s - {metrics['upload_performance']['performance_rating']}")
            
            # Processing metrics
            ai_result = next((r for r in self.test_results if r.test_name == "AI Processing"), None)
            if ai_result and ai_result.status == TestStatus.SUCCESS:
                processing_duration = ai_result.duration
                ai_systems_completed = ai_result.details.get("ai_systems_completed", 0)
                
                metrics["processing_performance"] = {
                    "duration_seconds": processing_duration,
                    "ai_systems_completed": ai_systems_completed,
                    "systems_per_second": ai_systems_completed / processing_duration if processing_duration > 0 else 0,
                    "performance_rating": "excellent" if processing_duration < 60 else "good" if processing_duration < 180 else "acceptable" if processing_duration < 300 else "poor"
                }
                logger.info(f"AI processing time: {processing_duration:.2f}s - {metrics['processing_performance']['performance_rating']}")
            
            # Export metrics
            export_result = next((r for r in self.test_results if r.test_name == "Clip Generation & Export"), None)
            if export_result and export_result.status == TestStatus.SUCCESS:
                export_duration = export_result.duration
                clips_exported = export_result.details.get("successful_exports", 0)
                
                metrics["export_performance"] = {
                    "duration_seconds": export_duration,
                    "clips_exported": clips_exported,
                    "clips_per_second": clips_exported / export_duration if export_duration > 0 else 0,
                    "performance_rating": "excellent" if export_duration < 30 else "good" if export_duration < 60 else "acceptable" if export_duration < 120 else "poor"
                }
                logger.info(f"Export time: {export_duration:.2f}s - {metrics['export_performance']['performance_rating']}")
            
            # Overall metrics
            total_duration = sum(r.duration for r in self.test_results if r.status != TestStatus.SKIPPED)
            successful_tests = sum(1 for r in self.test_results if r.status == TestStatus.SUCCESS)
            total_tests = len([r for r in self.test_results if r.status != TestStatus.SKIPPED])
            
            metrics["overall_performance"] = {
                "total_duration_seconds": total_duration,
                "successful_tests": successful_tests,
                "total_tests": total_tests,
                "success_rate": (successful_tests / total_tests * 100) if total_tests > 0 else 0,
                "end_to_end_time": total_duration,
                "performance_rating": "excellent" if total_duration < 300 else "good" if total_duration < 600 else "acceptable" if total_duration < 900 else "poor"
            }
            
            duration = time.time() - start_time
            
            logger.info(f"\n✅ Performance metrics collected")
            logger.info(f"End-to-end time: {total_duration:.2f}s")
            logger.info(f"Overall rating: {metrics['overall_performance']['performance_rating']}")
            
            return TestResult(
                test_name=test_name,
                status=TestStatus.SUCCESS,
                duration=duration,
                message=f"Performance metrics collected - Overall: {metrics['overall_performance']['performance_rating']}",
                details=metrics
            )
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ Performance metrics collection failed: {e}")
            return TestResult(
                test_name=test_name,
                status=TestStatus.FAILED,
                duration=duration,
                message=f"Performance metrics collection failed: {str(e)}",
                details={"error": str(e)}
            )
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all E2E tests"""
        logger.info("\n" + "="*80)
        logger.info("AURIEL AI - COMPREHENSIVE END-TO-END VIDEO PROCESSING TEST")
        logger.info("="*80)
        logger.info(f"Test ID: {self.test_id}")
        logger.info(f"Test User: {self.test_user_id}")
        logger.info(f"Start Time: {datetime.now().isoformat()}")
        logger.info("="*80)
        
        overall_start = time.time()
        
        try:
            # Setup
            await self.setup()
            
            # Run tests in sequence
            tests = [
                self.test_1_service_health_check(),
                self.test_2_video_upload(),
                self.test_3_ai_processing(),
                self.test_4_clip_generation(),
                self.test_5_websocket_updates(),
                self.test_6_error_handling(),
                self.test_7_performance_metrics()
            ]
            
            for test in tests:
                result = await test
                self.test_results.append(result)
                
                # Stop if critical test fails
                if result.test_name in ["Service Health Check", "Video Upload"] and result.status == TestStatus.FAILED:
                    logger.warning(f"Critical test failed: {result.test_name}. Stopping test suite.")
                    break
            
            # Generate summary
            overall_duration = time.time() - overall_start
            summary = self._generate_summary(overall_duration)
            
            # Print summary
            self._print_summary(summary)
            
            # Save detailed report
            await self._save_detailed_report(summary)
            
            return summary
            
        except Exception as e:
            logger.error(f"Test suite critical error: {e}")
            return {
                "test_id": self.test_id,
                "status": "error",
                "error": str(e),
                "duration": time.time() - overall_start
            }
        finally:
            # Cleanup
            await self.teardown()
    
    def _generate_summary(self, overall_duration: float) -> Dict[str, Any]:
        """Generate test summary"""
        successful_tests = [r for r in self.test_results if r.status == TestStatus.SUCCESS]
        failed_tests = [r for r in self.test_results if r.status == TestStatus.FAILED]
        skipped_tests = [r for r in self.test_results if r.status == TestStatus.SKIPPED]
        
        # Determine overall status
        if len(failed_tests) == 0 and len(successful_tests) == len(self.test_results):
            overall_status = "PASS"
        elif len(failed_tests) > 0:
            overall_status = "FAIL"
        else:
            overall_status = "PARTIAL"
        
        # Get key metrics
        video_id = None
        job_id = None
        for result in self.test_results:
            if result.test_name == "Video Upload" and result.status == TestStatus.SUCCESS:
                video_id = result.details.get("video_id")
            elif result.test_name == "AI Processing" and result.status == TestStatus.SUCCESS:
                job_id = result.details.get("job_id")
        
        return {
            "test_id": self.test_id,
            "test_user": self.test_user_id,
            "overall_status": overall_status,
            "overall_duration": overall_duration,
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_tests": len(self.test_results),
                "successful": len(successful_tests),
                "failed": len(failed_tests),
                "skipped": len(skipped_tests),
                "success_rate": (len(successful_tests) / len(self.test_results) * 100) if self.test_results else 0
            },
            "key_results": {
                "video_id": video_id,
                "job_id": job_id,
                "services_healthy": any(r.test_name == "Service Health Check" and r.status == TestStatus.SUCCESS for r in self.test_results),
                "upload_successful": any(r.test_name == "Video Upload" and r.status == TestStatus.SUCCESS for r in self.test_results),
                "ai_processing_successful": any(r.test_name == "AI Processing" and r.status == TestStatus.SUCCESS for r in self.test_results),
                "exports_successful": any(r.test_name == "Clip Generation & Export" and r.status == TestStatus.SUCCESS for r in self.test_results),
                "websocket_working": any(r.test_name == "WebSocket Real-time Updates" and r.status == TestStatus.SUCCESS for r in self.test_results)
            },
            "test_results": [
                {
                    "test_name": r.test_name,
                    "status": r.status.value,
                    "duration": r.duration,
                    "message": r.message,
                    "details": r.details
                }
                for r in self.test_results
            ],
            "issues_found": self._identify_issues(),
            "recommendations": self._generate_recommendations()
        }
    
    def _identify_issues(self) -> List[str]:
        """Identify issues from test results"""
        issues = []
        
        for result in self.test_results:
            if result.status == TestStatus.FAILED:
                issues.append(f"{result.test_name}: {result.message}")
            
            # Check for specific issues
            if result.test_name == "AI Processing" and result.status == TestStatus.SUCCESS:
                ai_systems = result.details.get("ai_systems_completed", 0)
                if ai_systems < 52:
                    issues.append(f"Only {ai_systems}/52 AI systems are active")
            
            if result.test_name == "Performance Metrics" and result.status == TestStatus.SUCCESS:
                overall_rating = result.details.get("overall_performance", {}).get("performance_rating")
                if overall_rating in ["poor", "acceptable"]:
                    issues.append(f"Performance is {overall_rating} - optimization needed")
        
        return issues
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on test results"""
        recommendations = []
        
        # Check service health
        health_result = next((r for r in self.test_results if r.test_name == "Service Health Check"), None)
        if health_result and health_result.status == TestStatus.FAILED:
            unhealthy_services = [s for s, d in health_result.details.get("services", {}).items() 
                                if d.get("status") != "healthy"]
            if unhealthy_services:
                recommendations.append(f"Fix unhealthy services: {', '.join(unhealthy_services)}")
        
        # Check AI systems
        ai_result = next((r for r in self.test_results if r.test_name == "AI Processing"), None)
        if ai_result and ai_result.status == TestStatus.SUCCESS:
            ai_systems = ai_result.details.get("ai_systems_completed", 0)
            if ai_systems < 52:
                recommendations.append(f"Activate remaining {52 - ai_systems} AI systems for full functionality")
        
        # Check performance
        perf_result = next((r for r in self.test_results if r.test_name == "Performance Metrics"), None)
        if perf_result and perf_result.status == TestStatus.SUCCESS:
            metrics = perf_result.details
            
            # Upload performance
            upload_rating = metrics.get("upload_performance", {}).get("performance_rating")
            if upload_rating in ["poor", "acceptable"]:
                recommendations.append("Optimize upload performance - consider increasing chunk size or improving network")
            
            # Processing performance
            processing_rating = metrics.get("processing_performance", {}).get("performance_rating")
            if processing_rating in ["poor", "acceptable"]:
                recommendations.append("Optimize AI processing - consider GPU acceleration or parallel processing")
            
            # Export performance
            export_rating = metrics.get("export_performance", {}).get("performance_rating")
            if export_rating in ["poor", "acceptable"]:
                recommendations.append("Optimize export performance - consider caching or pre-rendering")
        
        # WebSocket
        ws_result = next((r for r in self.test_results if r.test_name == "WebSocket Real-time Updates"), None)
        if ws_result and ws_result.status == TestStatus.FAILED:
            recommendations.append("Fix WebSocket connectivity for real-time updates")
        
        # Error handling
        error_result = next((r for r in self.test_results if r.test_name == "Error Handling & Edge Cases"), None)
        if error_result and error_result.status == TestStatus.FAILED:
            failed_error_tests = [t for t in error_result.details.get("tests", []) if t.get("result") == "failed"]
            if failed_error_tests:
                recommendations.append("Improve error handling for edge cases")
        
        if not recommendations:
            recommendations.append("System is performing well - continue monitoring in production")
        
        return recommendations
    
    def _print_summary(self, summary: Dict[str, Any]):
        """Print test summary to console"""
        logger.info("\n" + "="*80)
        logger.info("TEST SUMMARY")
        logger.info("="*80)
        
        # Overall status with emoji
        status = summary["overall_status"]
        status_emoji = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        logger.info(f"\nOverall Status: {status_emoji} {status}")
        logger.info(f"Test Duration: {summary['overall_duration']:.2f} seconds")
        logger.info(f"Success Rate: {summary['summary']['success_rate']:.1f}%")
        
        # Test breakdown
        logger.info(f"\nTest Results:")
        logger.info(f"  Total Tests: {summary['summary']['total_tests']}")
        logger.info(f"  ✅ Successful: {summary['summary']['successful']}")
        logger.info(f"  ❌ Failed: {summary['summary']['failed']}")
        logger.info(f"  ⚠️  Skipped: {summary['summary']['skipped']}")
        
        # Individual test results
        logger.info(f"\nIndividual Tests:")
        for result in summary["test_results"]:
            status_icon = "✅" if result["status"] == "success" else "❌" if result["status"] == "failed" else "⚠️"
            logger.info(f"  {status_icon} {result['test_name']}: {result['status']} ({result['duration']:.2f}s)")
        
        # Key results
        logger.info(f"\nKey Results:")
        key_results = summary["key_results"]
        logger.info(f"  Services Healthy: {'Yes' if key_results['services_healthy'] else 'No'}")
        logger.info(f"  Upload Successful: {'Yes' if key_results['upload_successful'] else 'No'}")
        logger.info(f"  AI Processing: {'Yes' if key_results['ai_processing_successful'] else 'No'}")
        logger.info(f"  Exports Working: {'Yes' if key_results['exports_successful'] else 'No'}")
        logger.info(f"  WebSocket Updates: {'Yes' if key_results['websocket_working'] else 'No'}")
        
        if key_results.get("video_id"):
            logger.info(f"  Video ID: {key_results['video_id']}")
        if key_results.get("job_id"):
            logger.info(f"  Job ID: {key_results['job_id']}")
        
        # Issues
        if summary["issues_found"]:
            logger.info(f"\n🐛 Issues Found:")
            for issue in summary["issues_found"]:
                logger.info(f"  • {issue}")
        
        # Recommendations
        if summary["recommendations"]:
            logger.info(f"\n💡 Recommendations:")
            for rec in summary["recommendations"]:
                logger.info(f"  • {rec}")
        
        logger.info("\n" + "="*80)
    
    async def _save_detailed_report(self, summary: Dict[str, Any]):
        """Save detailed test report"""
        report_dir = "test_reports"
        os.makedirs(report_dir, exist_ok=True)
        
        report_filename = f"e2e_test_report_{self.test_id}.json"
        report_path = os.path.join(report_dir, report_filename)
        
        with open(report_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info(f"\n📄 Detailed report saved to: {report_path}")
        
        # Also create a markdown report for easier reading
        md_filename = f"e2e_test_report_{self.test_id}.md"
        md_path = os.path.join(report_dir, md_filename)
        
        with open(md_path, 'w') as f:
            f.write(f"# Auriel AI E2E Test Report\n\n")
            f.write(f"**Test ID:** {summary['test_id']}\n")
            f.write(f"**Date:** {summary['timestamp']}\n")
            f.write(f"**Duration:** {summary['overall_duration']:.2f} seconds\n")
            f.write(f"**Status:** {summary['overall_status']}\n\n")
            
            f.write("## Summary\n\n")
            f.write(f"- Total Tests: {summary['summary']['total_tests']}\n")
            f.write(f"- Successful: {summary['summary']['successful']}\n")
            f.write(f"- Failed: {summary['summary']['failed']}\n")
            f.write(f"- Success Rate: {summary['summary']['success_rate']:.1f}%\n\n")
            
            f.write("## Test Results\n\n")
            f.write("| Test | Status | Duration | Message |\n")
            f.write("|------|--------|----------|----------|\n")
            for result in summary["test_results"]:
                f.write(f"| {result['test_name']} | {result['status']} | {result['duration']:.2f}s | {result['message']} |\n")
            
            if summary["issues_found"]:
                f.write("\n## Issues Found\n\n")
                for issue in summary["issues_found"]:
                    f.write(f"- {issue}\n")
            
            if summary["recommendations"]:
                f.write("\n## Recommendations\n\n")
                for rec in summary["recommendations"]:
                    f.write(f"- {rec}\n")
        
        logger.info(f"📄 Markdown report saved to: {md_path}")


async def main():
    """Main entry point"""
    test_suite = VideoProcessingE2ETest()
    
    try:
        # Run all tests
        summary = await test_suite.run_all_tests()
        
        # Exit with appropriate code
        if summary.get("overall_status") == "PASS":
            logger.info("\n🎉 ALL TESTS PASSED! The video processing pipeline is working correctly.")
            exit(0)
        elif summary.get("overall_status") == "PARTIAL":
            logger.warning("\n⚠️  SOME TESTS FAILED OR WERE SKIPPED. Review the issues above.")
            exit(1)
        else:
            logger.error("\n❌ TESTS FAILED! Critical issues found in the video processing pipeline.")
            exit(2)
            
    except Exception as e:
        logger.error(f"\n💥 CRITICAL ERROR: {e}")
        exit(3)


if __name__ == "__main__":
    # Run the test suite
    asyncio.run(main())