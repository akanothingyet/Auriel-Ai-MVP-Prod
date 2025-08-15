"""
Test script for Systems 34-36: Thumbnail Intelligence, Effects Recommendation, and Visual Learning
"""

import sys
import os
import json
import time
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent))

def test_system_34():
    """Test Thumbnail Intelligence Engine"""
    print("\n" + "="*60)
    print("Testing System 34: Thumbnail Intelligence")
    print("="*60)
    
    try:
        from src.backend.systems.system_34_thumbnail_intelligence.main_engine import ThumbnailIntelligenceEngine
        
        engine = ThumbnailIntelligenceEngine()
        print(f"OK System {engine.system_id} initialized: {engine.name}")
        
        # Test with a sample video path
        test_video = "test_video.mp4"
        
        # Create a dummy test video if it doesn't exist
        if not os.path.exists(test_video):
            print("Creating test video file...")
            import cv2
            import numpy as np
            
            # Create a simple test video
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(test_video, fourcc, 20.0, (640, 480))
            
            for i in range(60):  # 3 seconds at 20 fps
                # Create frame with changing colors
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                frame[:, :] = [i*4, 255-i*4, 128]  # Gradient colors
                
                # Add some shapes for visual interest
                cv2.circle(frame, (320 + i*2, 240), 50, (255, 255, 255), -1)
                cv2.rectangle(frame, (100, 100), (200, 200), (0, 255, 0), 3)
                
                out.write(frame)
            
            out.release()
            print(f"OK Created test video: {test_video}")
        
        # Process video
        print("\nProcessing video for thumbnail generation...")
        result = engine.process(
            test_video,
            platform="youtube",
            num_candidates=3,
            include_text=True,
            ab_test=True
        )
        
        if result["status"] == "success":
            print(f"OK Processing successful")
            print(f"  - Generated {result['num_candidates']} thumbnail candidates")
            print(f"  - Platform: {result['platform']}")
            print(f"  - A/B Testing: {'Enabled' if result['ab_test_enabled'] else 'Disabled'}")
            
            # Display analytics
            if "analytics" in result:
                analytics = result["analytics"]
                print(f"\n  Analytics:")
                print(f"    - Frames analyzed: {analytics.get('total_frames_analyzed', 0)}")
                if "average_scores" in analytics:
                    scores = analytics["average_scores"]
                    print(f"    - Average visual score: {scores.get('visual', 0):.2f}")
                    print(f"    - Average composition score: {scores.get('composition', 0):.2f}")
                    print(f"    - Average CTR prediction: {scores.get('ctr_prediction', 0):.2f}")
            
            # Display recommendations
            if "recommendations" in result:
                print(f"\n  Recommendations:")
                for rec in result["recommendations"][:3]:
                    print(f"    - {rec}")
            
            return True
        else:
            print(f"X Processing failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"X Error testing System 34: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_system_35():
    """Test Effects Recommendation Engine"""
    print("\n" + "="*60)
    print("Testing System 35: Effects Recommendation Engine")
    print("="*60)
    
    try:
        from src.backend.systems.system_35_effects_recommendation.main_engine import EffectsRecommendationEngine
        
        engine = EffectsRecommendationEngine()
        print(f"OK System {engine.system_id} initialized: {engine.name}")
        
        # Use the same test video
        test_video = "test_video.mp4"
        
        if not os.path.exists(test_video):
            print(f"✗ Test video not found: {test_video}")
            return False
        
        # Process video
        print("\nAnalyzing video for effect recommendations...")
        result = engine.process(
            test_video,
            platform="youtube",
            content_style="auto",
            performance_limit="medium",
            include_trending=True
        )
        
        if result["status"] == "success":
            print(f"OK Processing successful")
            print(f"  - Generated {len(result.get('recommendations', []))} effect recommendations")
            print(f"  - Platform optimized: {result.get('platform_optimized', 'N/A')}")
            print(f"  - Scene count: {result.get('scene_count', 0)}")
            print(f"  - Overall mood: {result.get('overall_mood', 'N/A')}")
            
            # Display top recommendations
            if "recommendations" in result:
                print(f"\n  Top Effect Recommendations:")
                for i, rec in enumerate(result["recommendations"][:5], 1):
                    print(f"    {i}. {rec['effect_name']} ({rec['category']})")
                    print(f"       - Confidence: {rec['confidence']:.2f}")
                    print(f"       - Performance impact: {rec['performance_impact']}")
                    print(f"       - Rationale: {rec['rationale']}")
            
            # Display performance metrics
            if "performance_metrics" in result:
                metrics = result["performance_metrics"]
                print(f"\n  Performance Metrics:")
                print(f"    - Total impact: {metrics.get('total_impact', 'N/A')}")
                print(f"    - Render time multiplier: {metrics.get('estimated_render_time_multiplier', 1.0):.2f}x")
            
            return True
        else:
            print(f"X Processing failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"X Error testing System 35: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_system_36():
    """Test Visual Learning Pipeline"""
    print("\n" + "="*60)
    print("Testing System 36: Visual Learning Pipeline")
    print("="*60)
    
    try:
        from src.backend.systems.system_36_visual_learning.main_engine import VisualLearningEngine
        
        engine = VisualLearningEngine()
        print(f"OK System {engine.system_id} initialized: {engine.name}")
        
        # Use the same test video
        test_video = "test_video.mp4"
        
        if not os.path.exists(test_video):
            print(f"✗ Test video not found: {test_video}")
            return False
        
        # Process video with simulated user feedback
        print("\nProcessing video through learning pipeline...")
        
        # Simulate user feedback
        user_feedback = {
            "action": "like",
            "type": "positive",
            "context": {"watch_time": 45, "engagement": "high"}
        }
        
        performance_data = {
            "score": 0.85,
            "views": 1000,
            "likes": 150,
            "shares": 20
        }
        
        result = engine.process(
            test_video,
            mode="online",
            user_feedback=user_feedback,
            performance_data=performance_data,
            enable_learning=True
        )
        
        if result["status"] == "success":
            print(f"OK Processing successful")
            print(f"  - Model version: {result.get('model_version', 1)}")
            print(f"  - Experience buffer size: {result.get('experience_buffer_size', 0)}")
            
            # Display predictions
            if "predictions" in result:
                pred = result["predictions"]
                print(f"\n  Predictions:")
                print(f"    - Performance score: {pred.get('performance_score', 0):.2f}")
                print(f"    - Quality score: {pred.get('quality_score', 0):.2f}")
                print(f"    - Engagement score: {pred.get('engagement_score', 0):.2f}")
                print(f"    - Virality score: {pred.get('virality_score', 0):.2f}")
                print(f"    - Confidence: {pred.get('confidence', 0):.2f}")
            
            # Display learning status
            if "learning_status" in result:
                status = result["learning_status"]
                print(f"\n  Learning Status:")
                print(f"    - Updated: {status.get('updated', False)}")
                if status.get('updated'):
                    print(f"    - Mode: {status.get('mode', 'N/A')}")
                    print(f"    - Samples used: {status.get('samples_used', 0)}")
                else:
                    print(f"    - Reason: {status.get('reason', 'N/A')}")
            
            # Display recommendations
            if "recommendations" in result:
                print(f"\n  Recommendations:")
                for rec in result["recommendations"][:3]:
                    print(f"    - {rec}")
            
            return True
        else:
            print(f"X Processing failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"X Error testing System 36: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def check_server_integration():
    """Check if systems are integrated with the server"""
    print("\n" + "="*60)
    print("Checking Server Integration")
    print("="*60)
    
    try:
        import requests
        
        # Check if server is running
        try:
            response = requests.get("http://localhost:7777/api/v1/ai-systems/status")
            if response.status_code == 200:
                data = response.json()
                systems = data.get("systems", {})
                
                # Check for our systems
                for system_id in [34, 35, 36]:
                    system_key = f"system_{system_id:02d}"
                    if system_key in systems:
                        system_info = systems[system_key]
                        print(f"OK System {system_id} registered: {system_info.get('name', 'Unknown')}")
                        print(f"  - Status: {system_info.get('status', 'Unknown')}")
                        print(f"  - Version: {system_info.get('version', 'Unknown')}")
                    else:
                        print(f"INFO: System {system_id} not found in server (server may need restart)")
            else:
                print("INFO: Server returned non-200 status code")
        except requests.ConnectionError:
            print("INFO: Server not running at http://localhost:7777")
            print("  Start server with: python infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py")
            
    except ImportError:
        print("INFO: requests library not available for server check")

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("AURIEL AI - Testing Systems 34-36")
    print("="*60)
    
    results = {
        "System 34 (Thumbnail Intelligence)": test_system_34(),
        "System 35 (Effects Recommendation)": test_system_35(),
        "System 36 (Visual Learning)": test_system_36()
    }
    
    # Check server integration
    check_server_integration()
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    all_passed = all(results.values())
    
    for system, passed in results.items():
        status = "OK PASSED" if passed else "X FAILED"
        print(f"{system}: {status}")
    
    if all_passed:
        print("\nSUCCESS! All systems tested successfully!")
        print("\nNext steps:")
        print("1. Start the server to auto-register these systems:")
        print("   python infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py")
        print("\n2. Access the systems via API:")
        print("   - System 34: POST http://localhost:7777/api/v1/ai/systems/34/process")
        print("   - System 35: POST http://localhost:7777/api/v1/ai/systems/35/process")
        print("   - System 36: POST http://localhost:7777/api/v1/ai/systems/36/process")
    else:
        print("\nWARNING: Some tests failed. Please check the error messages above.")
    
    # Clean up test video
    if os.path.exists("test_video.mp4"):
        try:
            os.remove("test_video.mp4")
            print("\nOK Cleaned up test video file")
        except:
            print("\nINFO: Could not remove test video file")

if __name__ == "__main__":
    main()