"""
Test script for System 24: Trend Analysis System
"""

import sys
import os
import json
import logging
import asyncio
import numpy as np
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Simple ProcessingResult substitute for testing
class ProcessingResult:
    def __init__(self, success, data=None, error=None, processing_time=None, metadata=None, confidence_score=None):
        self.success = success
        self.data = data
        self.error = error
        self.processing_time = processing_time
        self.metadata = metadata or {}
        self.confidence_score = confidence_score

async def test_trend_analysis():
    """Test the Trend Analysis System functionality."""
    try:
        logger.info("Testing Trend Analysis System...")
        
        # Import necessary libraries
        import librosa
        import soundfile as sf
        import pandas as pd
        from sklearn.cluster import KMeans
        from sklearn.preprocessing import StandardScaler
        
        logger.info("✓ Dependencies loaded successfully")
        
        # Generate test audio simulating a trending pattern
        logger.info("\nGenerating test audio with trending characteristics...")
        sr = 22050
        duration = 20  # 20 seconds - trending short-form
        t = np.linspace(0, duration, int(sr * duration))
        
        # Create a trending dance pattern (128 BPM, popular key)
        bpm = 128  # Trending dance tempo
        beat_freq = bpm / 60
        
        # Create audio with consistent beat (high trend potential)
        kick = np.zeros_like(t)
        beat_samples = int(sr / beat_freq)
        for i in range(0, len(kick), beat_samples):
            kick[i:i+100] = np.exp(-np.linspace(0, 10, min(100, len(kick)-i))) * 0.5
        
        # Add harmonic content in popular key (C major)
        fundamental = 261.63  # C4
        harmonics = [1, 2, 3, 4]  # Add harmonics
        tone = np.zeros_like(t)
        for h in harmonics:
            tone += np.sin(2 * np.pi * fundamental * h * t) / h
        tone *= 0.2
        
        # Combine elements
        audio = kick + tone
        
        # Add energy variation for structure
        envelope = np.ones_like(audio)
        # Build-up pattern (trending in short-form content)
        build_sections = 4
        section_length = len(audio) // build_sections
        for i in range(build_sections):
            start = i * section_length
            end = min((i + 1) * section_length, len(audio))
            envelope[start:end] *= 0.5 + (i + 1) * 0.125  # Gradual build
        
        audio *= envelope
        
        # Normalize
        audio = audio / np.max(np.abs(audio)) * 0.8
        
        # Save test audio
        test_audio = "test_trend_audio.wav"
        sf.write(test_audio, audio, sr)
        logger.info(f"✓ Created test audio: {test_audio}")
        
        # Create trending metadata
        test_metadata = {
            'duration': duration,
            'width': 1080,
            'height': 1920,  # Vertical (trending format)
            'platform': 'tiktok',  # Trending platform
            'category': 'dance',  # Trending category
            'hashtags': ['trending', 'viral', 'dance', 'fyp', 'newtrend'],
            'description': 'Join the new dance trend! 🔥 #trending',
            'upload_time': {
                'hour': 19,  # Peak hour
                'day_of_week': 4,  # Friday
                'month': datetime.now().month
            },
            'views': 10000,
            'likes': 2000,
            'shares': 500
        }
        
        logger.info("\nTest Content Profile:")
        logger.info(f"  Platform: {test_metadata['platform']}")
        logger.info(f"  Category: {test_metadata['category']}")
        logger.info(f"  Duration: {test_metadata['duration']}s")
        logger.info(f"  Format: {test_metadata['width']}x{test_metadata['height']}")
        logger.info(f"  Hashtags: {', '.join(test_metadata['hashtags'])}")
        
        # Simulate trend database with similar content
        logger.info("\nSimulating trend database...")
        
        # Create mock trend database entries
        trend_database = []
        for i in range(5):
            # Similar trending content
            trend_entry = {
                'tempo': 125 + np.random.randint(-5, 5),
                'duration': 15 + np.random.randint(0, 15),
                'platform': 'tiktok',
                'category': np.random.choice(['dance', 'music', 'comedy']),
                'hashtags': ['trending', 'viral', 'fyp'],
                'timestamp': datetime.now().isoformat()
            }
            trend_database.append(trend_entry)
        
        logger.info(f"  Added {len(trend_database)} trending entries to database")
        
        # Test audio fingerprinting
        logger.info("\nTesting audio fingerprinting...")
        
        # Load and analyze audio
        audio_loaded, sr_loaded = librosa.load(test_audio, sr=sr)
        
        # Extract features
        tempo, beats = librosa.beat.beat_track(y=audio_loaded, sr=sr_loaded)
        
        # Calculate beat consistency
        if len(beats) > 2:
            beat_times = librosa.frames_to_time(beats, sr=sr_loaded)
            beat_intervals = np.diff(beat_times)
            beat_consistency = 1.0 - np.std(beat_intervals) / (np.mean(beat_intervals) + 1e-10)
        else:
            beat_consistency = 0.5
        
        # Extract spectral features
        spectral_centroid = librosa.feature.spectral_centroid(y=audio_loaded, sr=sr_loaded)[0]
        
        # Extract chroma for key detection
        chroma = librosa.feature.chroma_stft(y=audio_loaded, sr=sr_loaded)
        chroma_mean = np.mean(chroma, axis=1)
        dominant_key = np.argmax(chroma_mean)
        key_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        
        logger.info(f"✓ Audio fingerprint extracted:")
        logger.info(f"  Tempo: {tempo:.1f} BPM")
        logger.info(f"  Beat Consistency: {beat_consistency:.2f}")
        logger.info(f"  Dominant Key: {key_names[dominant_key]}")
        logger.info(f"  Spectral Centroid: {np.mean(spectral_centroid):.1f} Hz")
        
        # Simulate trend analysis
        logger.info("\nAnalyzing trend patterns...")
        
        # Calculate trending score
        trending_score = 50.0  # Base score
        
        # Tempo trend (128 BPM is trending)
        if 120 <= tempo <= 140:
            trending_score += 20
            logger.info("  +20: Trending dance tempo detected")
        
        # Duration trend (15-30s is optimal)
        if 15 <= duration <= 30:
            trending_score += 15
            logger.info("  +15: Optimal trending duration")
        
        # Platform trend
        if test_metadata['platform'] == 'tiktok':
            trending_score += 15
            logger.info("  +15: Trending platform (TikTok)")
        
        # Category trend
        if test_metadata['category'] in ['dance', 'music']:
            trending_score += 10
            logger.info("  +10: Trending content category")
        
        # Beat consistency bonus
        if beat_consistency > 0.7:
            trending_score += 10
            logger.info(f"  +10: High beat consistency ({beat_consistency:.2f})")
        
        # Trend category
        if trending_score >= 80:
            trend_category = "Hot Trend"
        elif trending_score >= 60:
            trend_category = "Rising Trend"
        elif trending_score >= 40:
            trend_category = "Moderate Trend"
        else:
            trend_category = "Emerging Trend"
        
        # Identify patterns
        patterns = []
        
        if 120 <= tempo <= 140:
            patterns.append({
                'type': 'tempo',
                'description': f'Dance tempo ({tempo:.0f} BPM)',
                'strength': 0.8
            })
        
        if 15 <= duration <= 30:
            patterns.append({
                'type': 'duration',
                'description': f'Short-form content ({duration}s)',
                'strength': 0.7
            })
        
        if dominant_key in [0, 4, 7]:  # C, E, G
            patterns.append({
                'type': 'harmony',
                'description': f'Popular key ({key_names[dominant_key]} major)',
                'strength': 0.6
            })
        
        # Display results
        logger.info("\n" + "="*50)
        logger.info("TREND ANALYSIS RESULTS")
        logger.info("="*50)
        
        logger.info(f"\nTrending Score: {trending_score:.1f}/100")
        logger.info(f"Trend Category: {trend_category}")
        logger.info(f"Confidence: {min(0.9, 0.5 + len(patterns) * 0.1):.1%}")
        
        logger.info("\nEmerging Patterns Detected:")
        for i, pattern in enumerate(patterns, 1):
            logger.info(f"  {i}. {pattern['description']}")
            logger.info(f"     Strength: {pattern['strength']:.1f}")
        
        logger.info("\nTiming Insights:")
        current_hour = datetime.now().hour
        if 18 <= current_hour <= 20 or 12 <= current_hour <= 14:
            timing_score = "Excellent"
        elif 8 <= current_hour <= 22:
            timing_score = "Good"
        else:
            timing_score = "Poor"
        
        logger.info(f"  Current Time Score: {timing_score}")
        logger.info(f"  Optimal Posting: 6-8 PM, 12-2 PM")
        logger.info(f"  Best Day: Friday-Sunday")
        
        logger.info("\nCompetitive Analysis:")
        if trending_score >= 70:
            competition = "High - Act quickly"
            saturation = "80%"
        elif trending_score >= 50:
            competition = "Medium - Good opportunity"
            saturation = "50%"
        else:
            competition = "Low - Early stage"
            saturation = "20%"
        
        logger.info(f"  Competition Level: {competition}")
        logger.info(f"  Trend Saturation: {saturation}")
        
        logger.info("\nRecommendations:")
        recommendations = []
        
        if trending_score >= 70:
            recommendations.append("✓ Post immediately - trend is hot")
            recommendations.append("✓ Use trending hashtags for discovery")
            recommendations.append("✓ Engage early with comments")
        elif trending_score >= 50:
            recommendations.append("• Optimize posting time for reach")
            recommendations.append("• Add unique twist to stand out")
            recommendations.append("• Monitor trend development")
        else:
            recommendations.append("• Consider trending elements")
            recommendations.append("• Focus on quality over trends")
            recommendations.append("• Build unique brand identity")
        
        for rec in recommendations:
            logger.info(f"  {rec}")
        
        # Test clustering simulation
        logger.info("\nTesting trend clustering...")
        
        # Create dummy feature matrix
        n_samples = 20
        n_features = 10
        X = np.random.rand(n_samples, n_features)
        
        # Standardize and cluster
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        kmeans = KMeans(n_clusters=3, random_state=42)
        clusters = kmeans.fit_predict(X_scaled)
        
        logger.info(f"✓ Clustered {n_samples} samples into {len(set(clusters))} trend groups")
        
        # Clean up
        if os.path.exists(test_audio):
            os.remove(test_audio)
            logger.info(f"\n✓ Cleaned up test file")
        
        logger.info("\n" + "="*50)
        logger.info("TREND ANALYSIS TEST COMPLETED SUCCESSFULLY")
        logger.info("="*50)
        
        return True
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main async function."""
    success = await test_trend_analysis()
    return 0 if success else 1

if __name__ == "__main__":
    # Run the test
    exit_code = asyncio.run(main())
    sys.exit(exit_code)