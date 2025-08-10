#!/usr/bin/env python3
"""
Video Processing Test with Scene Detection
==========================================

Test video processing pipeline specifically focusing on Scene Detection Engine integration.
This script uploads a test video and verifies that Scene Detection is working in the pipeline.
"""

import requests
import json
import time
import sys
from pathlib import Path
from typing import Optional

class VideoProcessingTester:
    """Test video processing with Scene Detection Engine"""
    
    def __init__(self, base_url="http://localhost:7777"):
        self.base_url = base_url
        self.test_video_path = None
        
    def create_test_video(self) -> Optional[str]:
        """Create a simple test video using FFmpeg if available"""
        try:
            import subprocess
            
            test_video_path = Path("test_video.mp4")
            
            if test_video_path.exists():
                print(f"✅ Using existing test video: {test_video_path}")
                return str(test_video_path)
            
            print("📹 Creating test video with FFmpeg...")
            
            # Create a 10-second test video with scene changes
            cmd = [
                'ffmpeg', '-y',
                '-f', 'lavfi',
                '-i', 'color=red:duration=3:size=640x480:rate=30',
                '-f', 'lavfi', 
                '-i', 'color=green:duration=3:size=640x480:rate=30',
                '-f', 'lavfi',
                '-i', 'color=blue:duration=4:size=640x480:rate=30',
                '-filter_complex', '[0:v][1:v][2:v]concat=n=3:v=1[outv]',
                '-map', '[outv]',
                '-c:v', 'libx264',
                '-pix_fmt', 'yuv420p',
                str(test_video_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0 and test_video_path.exists():
                print(f"✅ Test video created: {test_video_path}")
                return str(test_video_path)
            else:
                print(f"❌ Failed to create test video: {result.stderr}")
                return None
                
        except Exception as e:
            print(f"❌ Error creating test video: {e}")
            return None
    
    def test_video_upload(self, video_path: str) -> Optional[str]:
        """Test video upload and get processing ID"""
        print(f"📤 Testing video upload: {video_path}")
        
        try:
            with open(video_path, 'rb') as video_file:
                files = {'video': (Path(video_path).name, video_file, 'video/mp4')}
                
                response = requests.post(
                    f"{self.base_url}/api/v1/process-video",
                    files=files,
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    video_id = data.get('video_id') or data.get('id')
                    print(f"✅ Video uploaded successfully")
                    print(f"   Video ID: {video_id}")
                    print(f"   Message: {data.get('message', 'No message')}")
                    return video_id
                else:
                    print(f"❌ Upload failed: HTTP {response.status_code}")
                    print(f"   Response: {response.text[:200]}")
                    return None
                    
        except Exception as e:
            print(f"❌ Upload error: {e}")
            return None
    
    def test_ai_analysis(self, video_path: str) -> dict:
        """Test AI analysis with Scene Detection"""
        print(f"🤖 Testing AI analysis with Scene Detection...")
        
        try:
            with open(video_path, 'rb') as video_file:
                files = {'video': (Path(video_path).name, video_file, 'video/mp4')}
                
                response = requests.post(
                    f"{self.base_url}/api/v1/ai-analyze",
                    files=files,
                    timeout=60
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    print("✅ AI Analysis completed")
                    print(f"   Systems used: {data.get('systems_count', 0)}")
                    print(f"   Message: {data.get('message', 'No message')}")
                    
                    # Check for Scene Detection specifically
                    ai_results = data.get('ai_analysis_results', {})
                    if 'scene_detection' in ai_results:
                        scene_data = ai_results['scene_detection']
                        print(f"✅ Scene Detection results found:")
                        print(f"   Scenes detected: {scene_data.get('total_scenes', 'Unknown')}")
                        print(f"   Processing time: {scene_data.get('processing_time', 'Unknown')}")
                    else:
                        print("⚠️ No Scene Detection results in response")
                    
                    return data
                else:
                    print(f"❌ AI Analysis failed: HTTP {response.status_code}")
                    print(f"   Response: {response.text[:200]}")
                    return {}
                    
        except Exception as e:
            print(f"❌ AI Analysis error: {e}")
            return {}
    
    def test_scene_detection_quality(self, analysis_results: dict) -> bool:
        """Test quality of Scene Detection results"""
        print("🔍 Testing Scene Detection quality...")
        
        ai_results = analysis_results.get('ai_analysis_results', {})
        scene_data = ai_results.get('scene_detection', {})
        
        if not scene_data:
            print("❌ No scene detection data to analyze")
            return False
        
        # Check for expected scene detection fields
        required_fields = ['total_scenes', 'scenes', 'processing_time']
        missing_fields = [field for field in required_fields if field not in scene_data]
        
        if missing_fields:
            print(f"⚠️ Missing scene detection fields: {missing_fields}")
        
        total_scenes = scene_data.get('total_scenes', 0)
        scenes_list = scene_data.get('scenes', [])
        processing_time = scene_data.get('processing_time', 0)
        
        print(f"📊 Scene Detection Quality:")
        print(f"   Total scenes: {total_scenes}")
        print(f"   Scene list length: {len(scenes_list)}")
        print(f"   Processing time: {processing_time}s")
        
        # Quality checks
        quality_score = 0
        max_score = 4
        
        # Check 1: Reasonable number of scenes
        if 1 <= total_scenes <= 10:  # For a short test video
            quality_score += 1
            print("✅ Scene count is reasonable")
        else:
            print(f"⚠️ Unusual scene count: {total_scenes}")
        
        # Check 2: Scene list consistency
        if len(scenes_list) == total_scenes:
            quality_score += 1
            print("✅ Scene list consistency")
        else:
            print(f"⚠️ Scene list inconsistency: {len(scenes_list)} vs {total_scenes}")
        
        # Check 3: Processing time reasonable
        if 0.1 <= processing_time <= 30:  # Between 0.1 and 30 seconds
            quality_score += 1
            print("✅ Processing time reasonable")
        else:
            print(f"⚠️ Unusual processing time: {processing_time}s")
        
        # Check 4: Scene data structure
        if scenes_list and isinstance(scenes_list[0], dict):
            quality_score += 1
            print("✅ Scene data structure valid")
        else:
            print("⚠️ Scene data structure issues")
        
        quality_percentage = (quality_score / max_score) * 100
        print(f"📈 Scene Detection Quality Score: {quality_percentage:.1f}% ({quality_score}/{max_score})")
        
        return quality_percentage >= 75  # 75% or better is considered good
    
    def run_comprehensive_test(self) -> bool:
        """Run complete video processing test"""
        print("🎬 SCENE DETECTION VIDEO PROCESSING TEST")
        print("=" * 50)
        
        # Step 1: Create or find test video
        video_path = self.create_test_video()
        if not video_path:
            print("❌ No test video available")
            return False
        
        # Step 2: Test basic upload
        video_id = self.test_video_upload(video_path)
        if not video_id:
            print("❌ Video upload test failed")
            return False
        
        # Step 3: Test AI analysis with Scene Detection
        analysis_results = self.test_ai_analysis(video_path)
        if not analysis_results:
            print("❌ AI analysis test failed")
            return False
        
        # Step 4: Test Scene Detection quality
        quality_good = self.test_scene_detection_quality(analysis_results)
        
        # Cleanup
        try:
            Path(video_path).unlink()
            print(f"🧹 Cleaned up test video: {video_path}")
        except Exception:
            pass
        
        # Summary
        print("\n📋 TEST SUMMARY:")
        print("=" * 30)
        
        if quality_good:
            print("✅ ALL TESTS PASSED")
            print("Scene Detection Engine is working properly in video pipeline")
            return True
        else:
            print("⚠️ TESTS COMPLETED WITH ISSUES")
            print("Scene Detection Engine needs attention")
            return False

def main():
    """Main test execution"""
    # Check if server is running
    try:
        response = requests.get("http://localhost:7777/health", timeout=2)
        if response.status_code != 200:
            print("❌ Server is not responding properly")
            sys.exit(1)
    except Exception:
        print("❌ Server is not running on port 7777")
        print("Please start the server first")
        sys.exit(1)
    
    print("✅ Server is running - starting video processing test")
    
    tester = VideoProcessingTester()
    success = tester.run_comprehensive_test()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()