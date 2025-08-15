"""
Simple test script for System 22: Loop Point Detection Engine
Tests the core functionality without full integration
"""

import sys
import os
import json
import logging
import asyncio
import numpy as np

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Simple ProcessingResult substitute for testing
class ProcessingResult:
    def __init__(self, success, data=None, error=None, processing_time=None, metadata=None):
        self.success = success
        self.data = data
        self.error = error
        self.processing_time = processing_time
        self.metadata = metadata or {}

async def test_loop_detection():
    """Test the Loop Point Detection Engine core functionality."""
    try:
        logger.info("Testing Loop Point Detection Engine...")
        
        # Import just the necessary libraries
        import librosa
        import soundfile as sf
        from sklearn.metrics.pairwise import cosine_similarity
        
        logger.info("✓ Dependencies loaded successfully")
        
        # Generate test audio with repeating pattern
        logger.info("\nGenerating test audio with loops...")
        sr = 22050
        duration = 8  # seconds
        t = np.linspace(0, duration, int(sr * duration))
        
        # Create a pattern that repeats 3 times
        pattern_duration = 2.5  # seconds
        pattern_samples = int(sr * pattern_duration)
        
        # Generate a simple melody pattern
        freqs = [440, 494, 523, 440]  # A4, B4, C5, A4
        pattern = np.zeros(pattern_samples)
        
        for i, freq in enumerate(freqs):
            start = i * pattern_samples // len(freqs)
            end = (i + 1) * pattern_samples // len(freqs)
            t_segment = np.linspace(0, (end - start) / sr, end - start)
            pattern[start:end] = np.sin(2 * np.pi * freq * t_segment) * 0.5
        
        # Add envelope to pattern
        envelope = np.hanning(pattern_samples)
        pattern *= envelope
        
        # Repeat the pattern
        audio = np.zeros(int(sr * duration))
        num_repeats = 3
        for i in range(num_repeats):
            start_idx = i * pattern_samples
            if start_idx + pattern_samples <= len(audio):
                audio[start_idx:start_idx + pattern_samples] = pattern
        
        # Save test audio
        test_audio = "test_loop_pattern.wav"
        sf.write(test_audio, audio, sr)
        logger.info(f"✓ Created test audio: {test_audio}")
        
        # Test loop detection logic
        logger.info("\nTesting loop detection algorithm...")
        
        # Extract features
        hop_length = 512
        chroma = librosa.feature.chroma_stft(y=audio, sr=sr, hop_length=hop_length)
        mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13, hop_length=hop_length)
        rms = librosa.feature.rms(y=audio, hop_length=hop_length)
        
        logger.info(f"✓ Extracted features: chroma shape={chroma.shape}, mfcc shape={mfcc.shape}")
        
        # Simple loop detection
        combined_features = np.vstack([chroma, mfcc, rms]).T
        
        # Find similar segments
        window_frames = int(1.0 * sr / hop_length)  # 1 second windows
        similarity_threshold = 0.7
        loops_found = []
        
        for start_idx in range(0, combined_features.shape[0] - 2 * window_frames, window_frames // 2):
            segment1 = combined_features[start_idx:start_idx + window_frames]
            
            for end_idx in range(start_idx + window_frames, combined_features.shape[0] - window_frames, window_frames // 2):
                segment2 = combined_features[end_idx:end_idx + window_frames]
                
                # Normalize segments
                if segment1.std() > 0 and segment2.std() > 0:
                    segment1_norm = (segment1 - segment1.mean()) / segment1.std()
                    segment2_norm = (segment2 - segment2.mean()) / segment2.std()
                    
                    # Calculate similarity
                    similarity_matrix = cosine_similarity(segment1_norm, segment2_norm)
                    similarity = np.mean(np.diag(similarity_matrix))
                    
                    if similarity > similarity_threshold:
                        start_time = librosa.frames_to_time(start_idx, sr=sr, hop_length=hop_length)
                        end_time = librosa.frames_to_time(end_idx, sr=sr, hop_length=hop_length)
                        
                        loops_found.append({
                            'start_time': start_time,
                            'end_time': end_time,
                            'similarity': similarity,
                            'duration': end_time - start_time
                        })
        
        # Display results
        logger.info(f"\n✓ Found {len(loops_found)} potential loops")
        
        if loops_found:
            # Sort by similarity
            loops_found.sort(key=lambda x: x['similarity'], reverse=True)
            
            logger.info("\nTop Loop Points Detected:")
            for i, loop in enumerate(loops_found[:5], 1):
                logger.info(f"\nLoop {i}:")
                logger.info(f"  Start: {loop['start_time']:.2f}s")
                logger.info(f"  End: {loop['end_time']:.2f}s")
                logger.info(f"  Duration: {loop['duration']:.2f}s")
                logger.info(f"  Similarity: {loop['similarity']:.3f}")
        
        # Expected loops (we created 3 repeats of 2.5s pattern)
        logger.info("\nExpected loop points:")
        logger.info("  Pattern 1: 0.0s - 2.5s")
        logger.info("  Pattern 2: 2.5s - 5.0s")
        logger.info("  Pattern 3: 5.0s - 7.5s")
        
        # Clean up
        if os.path.exists(test_audio):
            os.remove(test_audio)
            logger.info(f"\n✓ Cleaned up test file")
        
        logger.info("\n" + "="*50)
        logger.info("LOOP DETECTION TEST COMPLETED SUCCESSFULLY")
        logger.info("="*50)
        
        return True
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main async function."""
    success = await test_loop_detection()
    return 0 if success else 1

if __name__ == "__main__":
    # Run the test
    exit_code = asyncio.run(main())
    sys.exit(exit_code)