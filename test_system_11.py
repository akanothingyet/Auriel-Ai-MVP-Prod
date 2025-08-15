"""Test System 11: Synchronized Pattern Recognition"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.backend.systems.system_11_synchronized_pattern.main_engine import SynchronizedPatternEngine
import json
import time

def test_system_11():
    """Test the synchronized pattern recognition system."""
    
    print("\n" + "="*60)
    print("Testing System 11: Synchronized Pattern Recognition")
    print("="*60)
    
    # Initialize the engine
    print("\n1. Initializing SynchronizedPatternEngine...")
    engine = SynchronizedPatternEngine()
    
    # Health check
    print("\n2. Running health check...")
    health = engine.health_check()
    print(f"   Status: {health['status']}")
    print(f"   System: {health['system_name']} v{health['version']}")
    print(f"   Features: {', '.join(health['supported_features'])}")
    
    # Test with a sample video
    test_video = "infrastructure/sample_videos/IMG_2728.MOV"
    
    if os.path.exists(test_video):
        print(f"\n3. Processing test video: {test_video}")
        print("   Extracting audio features...")
        print("   Analyzing visual motion...")
        print("   Detecting beats and rhythm...")
        
        start_time = time.time()
        result = engine.process_video(test_video)
        processing_time = time.time() - start_time
        
        print(f"\n4. Results:")
        print(f"   Processing time: {processing_time:.2f} seconds")
        
        if result.get('status') == 'success':
            # Audio analysis
            audio_features = result.get('audio_features', {})
            if audio_features.get('has_audio'):
                print(f"\n   Audio Analysis:")
                print(f"   - Duration: {audio_features.get('duration', 0):.2f} seconds")
                print(f"   - Sample rate: {audio_features.get('sample_rate', 0)} Hz")
                print(f"   - RMS energy: {audio_features.get('rms_mean', 0):.4f}")
                print(f"   - Spectral centroid: {audio_features.get('spectral_centroid_mean', 0):.2f} Hz")
            else:
                print(f"\n   No audio detected in video")
            
            # Visual motion analysis
            visual_stats = result.get('visual_motion_stats', {})
            print(f"\n   Visual Motion Analysis:")
            print(f"   - Analyzed frames: {visual_stats.get('total_frames', 0)}")
            print(f"   - Average motion: {visual_stats.get('avg_motion', 0):.4f}")
            print(f"   - Average energy: {visual_stats.get('avg_energy', 0):.4f}")
            
            # Beat analysis
            beat_analysis = result.get('beat_analysis', {})
            if beat_analysis.get('tempo', 0) > 0:
                print(f"\n   Beat Analysis:")
                print(f"   - Tempo: {beat_analysis.get('tempo', 0):.1f} BPM")
                print(f"   - Total beats: {beat_analysis.get('total_beats', 0)}")
                print(f"   - Rhythm consistency: {beat_analysis.get('rhythm_consistency', 0):.3f}")
            
            # Synchronization analysis
            sync_analysis = result.get('synchronization_analysis', {})
            print(f"\n   Audio-Visual Synchronization:")
            print(f"   - Sync score: {sync_analysis.get('sync_score', 0):.3f}")
            print(f"   - Motion correlation: {sync_analysis.get('motion_correlation', 0):.3f}")
            print(f"   - Energy correlation: {sync_analysis.get('energy_correlation', 0):.3f}")
            print(f"   - Lag: {sync_analysis.get('lag', 0):.3f} seconds")
            
            # Pattern correlations
            correlations = result.get('pattern_correlations', {})
            if correlations:
                print(f"\n   Pattern Correlations:")
                for key, value in correlations.items():
                    print(f"   - {key}: {value:.3f}")
            
            # Engagement score
            engagement_score = result.get('engagement_score', 0)
            print(f"\n   Engagement Score: {engagement_score:.2f} / 2.0")
            
            # Interpretation
            print(f"\n5. Interpretation:")
            if engagement_score >= 1.5:
                print("   ✅ HIGH ENGAGEMENT: Strong audio-visual synchronization detected!")
            elif engagement_score >= 1.0:
                print("   ✅ GOOD ENGAGEMENT: Moderate synchronization present")
            elif engagement_score >= 0.7:
                print("   ⚠️ MODERATE ENGAGEMENT: Some synchronization detected")
            else:
                print("   ❌ LOW ENGAGEMENT: Minimal synchronization detected")
            
            # Save results
            output_file = "test_system_11_results.json"
            with open(output_file, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"\n6. Full results saved to: {output_file}")
            
        else:
            print(f"   ❌ Processing failed: {result.get('error', 'Unknown error')}")
    else:
        print(f"\n3. Test video not found: {test_video}")
        print("   Testing with mock data...")
        
        # Test with empty/mock data
        result = engine.process_video("dummy_video.mp4")
        print(f"\n   Mock test result: {result.get('status')}")
        print(f"   Engagement score: {result.get('engagement_score', 0):.2f}")
    
    print("\n" + "="*60)
    print("System 11 Test Complete!")
    print("="*60)
    
    return result

if __name__ == "__main__":
    test_system_11()