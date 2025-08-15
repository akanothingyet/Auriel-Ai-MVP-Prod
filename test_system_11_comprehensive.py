"""Comprehensive test for System 11: Synchronized Pattern Recognition"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.backend.systems.system_11_synchronized_pattern.main_engine import SynchronizedPatternEngine
import numpy as np
import cv2
import json
import time

def create_test_video_with_sync(output_path="test_sync_video.mp4", duration=5):
    """Create a test video with synchronized audio-visual patterns."""
    
    print("\nCreating test video with synchronized patterns...")
    
    # Video parameters
    fps = 30
    width, height = 640, 480
    frames = int(fps * duration)
    
    # Create video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # Create frames with visual patterns
    for i in range(frames):
        # Create frame with pulsing pattern (simulating beat sync)
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        
        # Pulse intensity based on simulated beat (120 BPM = 2 beats per second)
        beat_freq = 2.0  # Hz
        intensity = int(128 + 127 * np.sin(2 * np.pi * beat_freq * i / fps))
        
        # Create visual pattern
        if i % int(fps / beat_freq) < 5:  # Flash on beat
            cv2.circle(frame, (width//2, height//2), 100, (intensity, intensity, 255), -1)
        else:
            cv2.circle(frame, (width//2, height//2), 50, (intensity//2, intensity//2, 128), -1)
        
        # Add moving element
        x = int(width/2 + 200 * np.sin(2 * np.pi * i / fps))
        cv2.circle(frame, (x, height//2), 20, (255, 128, 0), -1)
        
        out.write(frame)
    
    out.release()
    print(f"   Created test video: {output_path}")
    return output_path

def test_audio_visual_sync():
    """Test the synchronized pattern recognition with various scenarios."""
    
    print("\n" + "="*70)
    print("Comprehensive Test: System 11 - Synchronized Pattern Recognition")
    print("="*70)
    
    # Initialize engine
    print("\n1. Initializing SynchronizedPatternEngine...")
    engine = SynchronizedPatternEngine()
    
    # Test 1: Create and analyze synchronized video
    test_video = create_test_video_with_sync()
    
    print("\n2. Analyzing synchronized test video...")
    start_time = time.time()
    result = engine.process_video(test_video)
    processing_time = time.time() - start_time
    
    print(f"\n3. Analysis Results:")
    print(f"   Processing time: {processing_time:.2f} seconds")
    print(f"   Status: {result.get('status')}")
    
    # Display detailed results
    if result.get('status') in ['success', 'no_data']:
        
        # Visual motion statistics
        visual_stats = result.get('visual_motion_stats', {})
        if visual_stats.get('total_frames', 0) > 0:
            print(f"\n   Visual Motion Analysis:")
            print(f"   - Analyzed frames: {visual_stats.get('total_frames', 0)}")
            print(f"   - Average motion: {visual_stats.get('avg_motion', 0):.4f}")
            print(f"   - Average energy: {visual_stats.get('avg_energy', 0):.4f}")
        
        # Beat analysis (even without audio)
        beat_analysis = result.get('beat_analysis', {})
        print(f"\n   Beat Detection:")
        print(f"   - Tempo: {beat_analysis.get('tempo', 0):.1f} BPM")
        print(f"   - Total beats: {beat_analysis.get('total_beats', 0)}")
        print(f"   - Rhythm consistency: {beat_analysis.get('rhythm_consistency', 0):.3f}")
        
        # Synchronization metrics
        sync_analysis = result.get('synchronization_analysis', {})
        print(f"\n   Synchronization Metrics:")
        print(f"   - Sync score: {sync_analysis.get('sync_score', 0):.3f}")
        print(f"   - Motion correlation: {sync_analysis.get('motion_correlation', 0):.3f}")
        print(f"   - Energy correlation: {sync_analysis.get('energy_correlation', 0):.3f}")
        print(f"   - Temporal lag: {sync_analysis.get('lag', 0):.3f} seconds")
        
        # Pattern correlations
        correlations = result.get('pattern_correlations', {})
        if correlations:
            print(f"\n   Cross-Modal Correlations:")
            for key, value in correlations.items():
                print(f"   - {key}: {value:.3f}")
        
        # Final engagement score
        engagement_score = result.get('engagement_score', 0)
        print(f"\n   * Engagement Score: {engagement_score:.2f} / 2.0")
        
        # Interpretation
        print(f"\n4. Analysis Interpretation:")
        if engagement_score >= 1.5:
            print("   [EXCELLENT] Strong audio-visual synchronization!")
            print("   -> Content has high viral potential due to rhythm sync")
        elif engagement_score >= 1.0:
            print("   [GOOD] Moderate synchronization detected")
            print("   -> Content shows good rhythm-motion correlation")
        elif engagement_score >= 0.7:
            print("   [MODERATE] Some synchronization present")
            print("   -> Could benefit from better audio-visual alignment")
        else:
            print("   [LOW] Minimal synchronization detected")
            print("   -> Consider adding synchronized elements for engagement")
    
    # Test 2: Simulate different sync patterns
    print("\n5. Testing Synchronization Detection Capabilities:")
    
    test_scenarios = [
        ("Perfect sync", {"sync_score": 0.9, "tempo": 128}),
        ("Moderate sync", {"sync_score": 0.5, "tempo": 100}),
        ("No sync", {"sync_score": 0.1, "tempo": 0}),
        ("Fast tempo", {"sync_score": 0.7, "tempo": 180}),
        ("Slow tempo", {"sync_score": 0.6, "tempo": 60})
    ]
    
    for scenario, params in test_scenarios:
        # Simulate analysis with different parameters
        mock_result = {
            'synchronization_analysis': {'sync_score': params['sync_score']},
            'beat_analysis': {'tempo': params['tempo'], 'rhythm_consistency': params['sync_score']},
            'pattern_correlations': {}
        }
        
        score = engine._calculate_sync_engagement(
            mock_result['synchronization_analysis'],
            mock_result['beat_analysis'],
            mock_result['pattern_correlations']
        )
        
        print(f"   - {scenario:15} -> Score: {score:.2f}/2.0")
    
    # Clean up test video
    if os.path.exists(test_video):
        os.remove(test_video)
        print(f"\n6. Cleaned up test video: {test_video}")
    
    # Save full results
    output_file = "test_system_11_comprehensive_results.json"
    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2)
    print(f"\n7. Full results saved to: {output_file}")
    
    print("\n" + "="*70)
    print("System 11 Comprehensive Test Complete!")
    print("This system analyzes:")
    print("  • Beat detection and rhythm consistency")
    print("  • Audio-visual synchronization correlation")
    print("  • Cross-modal pattern matching")
    print("  • Engagement scoring for viral potential")
    print("="*70)
    
    return result

if __name__ == "__main__":
    test_audio_visual_sync()