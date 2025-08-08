"""
Performance Tests for Video Processing Workflow
Tests performance metrics of implemented functionality
"""

import pytest
import time
import asyncio
import aiohttp
import statistics
import json
import os
import tempfile
import cv2
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any


class PerformanceMetrics:
    """Track and analyze performance metrics"""
    
    def __init__(self):
        self.metrics = {
            'upload_times': [],
            'processing_trigger_times': [],
            'websocket_connection_times': [],
            'ai_system_response_times': [],
            'memory_usage': [],
            'cpu_usage': []
        }
    
    def add_metric(self, metric_type: str, value: float):
        """Add a metric value"""
        if metric_type in self.metrics:
            self.metrics[metric_type].append(value)
    
    def get_stats(self, metric_type: str) -> Dict[str, float]:
        """Get statistics for a metric type"""
        values = self.metrics.get(metric_type, [])
        if not values:
            return {}
        
        return {
            'min': min(values),
            'max': max(values),
            'mean': statistics.mean(values),
            'median': statistics.median(values),
            'stddev': statistics.stdev(values) if len(values) > 1 else 0,
            'count': len(values)
        }
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report"""
        report = {}
        for metric_type in self.metrics:
            if self.metrics[metric_type]:
                report[metric_type] = self.get_stats(metric_type)
        return report


class VideoProcessingPerformanceTest:
    """Performance test suite for video processing"""
    
    UPLOAD_URL = "http://localhost:3002/api/upload"
    AI_ORCHESTRATOR_URL = "http://localhost:8002"
    WEBSOCKET_URL = "ws://localhost:3004"
    
    def __init__(self):
        self.metrics = PerformanceMetrics()
        self.test_videos = []
    
    def create_test_videos(self, count: int, sizes: List[str] = None) -> List[str]:
        """Create test videos of various sizes"""
        if sizes is None:
            sizes = ['small', 'medium', 'large']
        
        video_specs = {
            'small': {'duration': 2, 'resolution': (320, 240), 'fps': 24},
            'medium': {'duration': 5, 'resolution': (640, 480), 'fps': 30},
            'large': {'duration': 10, 'resolution': (1280, 720), 'fps': 30}
        }
        
        videos = []
        temp_dir = tempfile.mkdtemp()
        
        for i in range(count):
            size = sizes[i % len(sizes)]
            spec = video_specs[size]
            
            video_path = os.path.join(temp_dir, f"test_video_{size}_{i}.mp4")
            
            # Create video
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(
                video_path, 
                fourcc, 
                spec['fps'], 
                spec['resolution']
            )
            
            # Generate frames
            total_frames = spec['duration'] * spec['fps']
            for frame_num in range(total_frames):
                frame = np.random.randint(0, 255, 
                    (*spec['resolution'][::-1], 3), dtype=np.uint8)
                out.write(frame)
            
            out.release()
            videos.append(video_path)
            self.test_videos.append(video_path)
        
        return videos
    
    async def test_upload_performance(self, video_paths: List[str], concurrent: int = 1):
        """Test upload performance with various concurrency levels"""
        print(f"\n📤 Testing upload performance (concurrency: {concurrent})")
        
        async def upload_video(session: aiohttp.ClientSession, video_path: str) -> float:
            """Upload a single video and return timing"""
            start_time = time.time()
            
            try:
                with open(video_path, 'rb') as f:
                    data = aiohttp.FormData()
                    data.add_field('video', f, filename=os.path.basename(video_path))
                    data.add_field('title', f'Performance test {os.path.basename(video_path)}')
                    data.add_field('userId', 'perf_test_user')
                    
                    async with session.post(self.UPLOAD_URL, data=data) as response:
                        await response.read()
                        upload_time = time.time() - start_time
                        
                        if response.status == 200:
                            self.metrics.add_metric('upload_times', upload_time)
                            return upload_time
                        else:
                            print(f"  ❌ Upload failed: {response.status}")
                            return -1
            except Exception as e:
                print(f"  ❌ Upload error: {str(e)}")
                return -1
        
        # Run uploads
        async with aiohttp.ClientSession() as session:
            tasks = []
            for i in range(0, len(video_paths), concurrent):
                batch = video_paths[i:i+concurrent]
                batch_tasks = [upload_video(session, path) for path in batch]
                results = await asyncio.gather(*batch_tasks)
                tasks.extend(results)
                
                # Small delay between batches
                if i + concurrent < len(video_paths):
                    await asyncio.sleep(0.5)
        
        # Report results
        successful_uploads = [t for t in tasks if t > 0]
        if successful_uploads:
            avg_time = statistics.mean(successful_uploads)
            print(f"  ✅ Uploaded {len(successful_uploads)} videos")
            print(f"  📊 Average upload time: {avg_time:.2f}s")
            print(f"  📊 Min/Max: {min(successful_uploads):.2f}s / {max(successful_uploads):.2f}s")
        else:
            print("  ❌ No successful uploads")
    
    async def test_processing_trigger_performance(self, count: int = 10):
        """Test AI processing trigger performance"""
        print(f"\n🤖 Testing AI processing trigger performance ({count} requests)")
        
        async with aiohttp.ClientSession() as session:
            for i in range(count):
                start_time = time.time()
                
                try:
                    data = {
                        "video_id": f"perf_test_video_{i}",
                        "platform": "tiktok",
                        "options": {
                            "max_clips": 5,
                            "min_duration": 15,
                            "max_duration": 60
                        }
                    }
                    
                    async with session.post(
                        f"{self.AI_ORCHESTRATOR_URL}/process",
                        json=data
                    ) as response:
                        await response.read()
                        trigger_time = time.time() - start_time
                        
                        if response.status == 200:
                            self.metrics.add_metric('processing_trigger_times', trigger_time)
                        else:
                            print(f"  ❌ Trigger failed: {response.status}")
                
                except Exception as e:
                    print(f"  ❌ Trigger error: {str(e)}")
                
                # Small delay between requests
                await asyncio.sleep(0.1)
        
        # Report results
        stats = self.metrics.get_stats('processing_trigger_times')
        if stats:
            print(f"  ✅ Completed {stats['count']} trigger requests")
            print(f"  📊 Average trigger time: {stats['mean']:.3f}s")
            print(f"  📊 Min/Max: {stats['min']:.3f}s / {stats['max']:.3f}s")
    
    async def test_websocket_performance(self, connections: int = 5):
        """Test WebSocket connection and message handling performance"""
        print(f"\n🔌 Testing WebSocket performance ({connections} connections)")
        
        import websockets
        
        async def connect_and_measure():
            """Connect to WebSocket and measure connection time"""
            start_time = time.time()
            
            try:
                async with websockets.connect(self.WEBSOCKET_URL) as ws:
                    connection_time = time.time() - start_time
                    self.metrics.add_metric('websocket_connection_times', connection_time)
                    
                    # Subscribe to a test channel
                    await ws.send(json.dumps({
                        "type": "subscribe",
                        "job_id": "perf_test_job"
                    }))
                    
                    # Wait for acknowledgment
                    await asyncio.wait_for(ws.recv(), timeout=2.0)
                    
                    return connection_time
            except Exception as e:
                print(f"  ❌ WebSocket error: {str(e)}")
                return -1
        
        # Test concurrent connections
        tasks = [connect_and_measure() for _ in range(connections)]
        results = await asyncio.gather(*tasks)
        
        successful = [r for r in results if r > 0]
        if successful:
            print(f"  ✅ Established {len(successful)} connections")
            print(f"  📊 Average connection time: {statistics.mean(successful):.3f}s")
    
    async def test_ai_systems_performance(self):
        """Test AI systems endpoint performance"""
        print("\n🎯 Testing AI systems endpoint performance")
        
        endpoints = [
            "/health",
            "/ai/orchestration/status",
            "/ai/systems/list"
        ]
        
        async with aiohttp.ClientSession() as session:
            for endpoint in endpoints:
                times = []
                
                # Make multiple requests
                for _ in range(5):
                    start_time = time.time()
                    
                    try:
                        async with session.get(
                            f"{self.AI_ORCHESTRATOR_URL}{endpoint}"
                        ) as response:
                            await response.read()
                            request_time = time.time() - start_time
                            
                            if response.status == 200:
                                times.append(request_time)
                    except Exception as e:
                        print(f"  ❌ Error accessing {endpoint}: {str(e)}")
                    
                    await asyncio.sleep(0.1)
                
                if times:
                    avg_time = statistics.mean(times)
                    print(f"  ✅ {endpoint}: {avg_time:.3f}s average response time")
                    self.metrics.add_metric('ai_system_response_times', avg_time)
    
    async def stress_test_upload(self, duration_seconds: int = 30):
        """Stress test upload endpoint"""
        print(f"\n💪 Running upload stress test ({duration_seconds}s)")
        
        # Create a small test video for stress testing
        small_video = self.create_test_videos(1, ['small'])[0]
        
        start_time = time.time()
        request_count = 0
        success_count = 0
        
        async with aiohttp.ClientSession() as session:
            while time.time() - start_time < duration_seconds:
                try:
                    with open(small_video, 'rb') as f:
                        data = aiohttp.FormData()
                        data.add_field('video', f, filename='stress_test.mp4')
                        data.add_field('title', 'Stress test')
                        
                        async with session.post(
                            self.UPLOAD_URL, 
                            data=data,
                            timeout=aiohttp.ClientTimeout(total=5)
                        ) as response:
                            request_count += 1
                            if response.status == 200:
                                success_count += 1
                
                except Exception:
                    request_count += 1
                
                # Small delay to prevent overwhelming
                await asyncio.sleep(0.1)
        
        elapsed = time.time() - start_time
        rps = request_count / elapsed
        success_rate = (success_count / request_count * 100) if request_count > 0 else 0
        
        print(f"  📊 Total requests: {request_count}")
        print(f"  ✅ Successful: {success_count} ({success_rate:.1f}%)")
        print(f"  📊 Requests/second: {rps:.1f}")
    
    def cleanup(self):
        """Clean up test videos"""
        for video_path in self.test_videos:
            try:
                os.remove(video_path)
            except:
                pass
        
        # Remove temp directories
        temp_dirs = set(os.path.dirname(v) for v in self.test_videos)
        for temp_dir in temp_dirs:
            try:
                os.rmdir(temp_dir)
            except:
                pass
    
    def generate_performance_report(self):
        """Generate and save performance report"""
        report = self.metrics.generate_report()
        
        print("\n" + "="*60)
        print("📊 PERFORMANCE TEST REPORT")
        print("="*60)
        
        # Upload Performance
        if 'upload_times' in report:
            print("\n📤 Upload Performance:")
            stats = report['upload_times']
            print(f"  • Average: {stats['mean']:.2f}s")
            print(f"  • Median: {stats['median']:.2f}s")
            print(f"  • Min/Max: {stats['min']:.2f}s / {stats['max']:.2f}s")
            print(f"  • Std Dev: {stats['stddev']:.2f}s")
        
        # Processing Trigger Performance
        if 'processing_trigger_times' in report:
            print("\n🤖 Processing Trigger Performance:")
            stats = report['processing_trigger_times']
            print(f"  • Average: {stats['mean']:.3f}s")
            print(f"  • Median: {stats['median']:.3f}s")
            print(f"  • Min/Max: {stats['min']:.3f}s / {stats['max']:.3f}s")
        
        # WebSocket Performance
        if 'websocket_connection_times' in report:
            print("\n🔌 WebSocket Performance:")
            stats = report['websocket_connection_times']
            print(f"  • Average connection time: {stats['mean']:.3f}s")
            print(f"  • Min/Max: {stats['min']:.3f}s / {stats['max']:.3f}s")
        
        # AI System Response Times
        if 'ai_system_response_times' in report:
            print("\n🎯 AI System Response Times:")
            stats = report['ai_system_response_times']
            print(f"  • Average: {stats['mean']:.3f}s")
            print(f"  • Min/Max: {stats['min']:.3f}s / {stats['max']:.3f}s")
        
        # Performance Goals
        print("\n🎯 Performance vs Goals:")
        goals_met = []
        goals_failed = []
        
        # Check upload performance (goal: < 30s for medium video)
        if 'upload_times' in report:
            avg_upload = report['upload_times']['mean']
            if avg_upload < 30:
                goals_met.append(f"Upload time: {avg_upload:.1f}s < 30s ✅")
            else:
                goals_failed.append(f"Upload time: {avg_upload:.1f}s > 30s ❌")
        
        # Check AI trigger performance (goal: < 1s)
        if 'processing_trigger_times' in report:
            avg_trigger = report['processing_trigger_times']['mean']
            if avg_trigger < 1.0:
                goals_met.append(f"AI trigger time: {avg_trigger:.3f}s < 1s ✅")
            else:
                goals_failed.append(f"AI trigger time: {avg_trigger:.3f}s > 1s ❌")
        
        # Check WebSocket performance (goal: < 0.5s connection)
        if 'websocket_connection_times' in report:
            avg_ws = report['websocket_connection_times']['mean']
            if avg_ws < 0.5:
                goals_met.append(f"WebSocket connection: {avg_ws:.3f}s < 0.5s ✅")
            else:
                goals_failed.append(f"WebSocket connection: {avg_ws:.3f}s > 0.5s ❌")
        
        print("\n✅ Goals Met:")
        for goal in goals_met:
            print(f"  • {goal}")
        
        if goals_failed:
            print("\n❌ Goals Failed:")
            for goal in goals_failed:
                print(f"  • {goal}")
        
        # Save report
        os.makedirs("test_results", exist_ok=True)
        report_path = "test_results/performance_report.json"
        
        with open(report_path, "w") as f:
            json.dump({
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "metrics": report,
                "goals_met": len(goals_met),
                "goals_failed": len(goals_failed),
                "details": {
                    "goals_met": goals_met,
                    "goals_failed": goals_failed
                }
            }, f, indent=2)
        
        print(f"\n📄 Report saved to: {report_path}")
        print("="*60)


async def run_performance_tests():
    """Run all performance tests"""
    tester = VideoProcessingPerformanceTest()
    
    try:
        print("\n🚀 Starting Performance Tests")
        print("="*60)
        
        # Create test videos
        print("\n📹 Creating test videos...")
        test_videos = tester.create_test_videos(6, ['small', 'medium', 'large'])
        print(f"  ✅ Created {len(test_videos)} test videos")
        
        # Test 1: Upload performance (single)
        await tester.test_upload_performance(test_videos[:3], concurrent=1)
        
        # Test 2: Upload performance (concurrent)
        await tester.test_upload_performance(test_videos[3:], concurrent=3)
        
        # Test 3: Processing trigger performance
        await tester.test_processing_trigger_performance(count=10)
        
        # Test 4: WebSocket performance
        await tester.test_websocket_performance(connections=5)
        
        # Test 5: AI systems performance
        await tester.test_ai_systems_performance()
        
        # Test 6: Stress test
        await tester.stress_test_upload(duration_seconds=10)
        
        # Generate report
        tester.generate_performance_report()
        
    finally:
        # Cleanup
        print("\n🧹 Cleaning up test files...")
        tester.cleanup()
        print("  ✅ Cleanup complete")


if __name__ == "__main__":
    asyncio.run(run_performance_tests())