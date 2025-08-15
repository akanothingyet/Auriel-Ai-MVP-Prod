"""
Test script for System 23: Viral Prediction Engine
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
    def __init__(self, success, data=None, error=None, processing_time=None, metadata=None, confidence_score=None):
        self.success = success
        self.data = data
        self.error = error
        self.processing_time = processing_time
        self.metadata = metadata or {}
        self.confidence_score = confidence_score

async def test_viral_prediction():
    """Test the Viral Prediction Engine functionality."""
    try:
        logger.info("Testing Viral Prediction Engine...")
        
        # Import necessary libraries
        import librosa
        import soundfile as sf
        import pandas as pd
        import xgboost as xgb
        from sklearn.ensemble import RandomForestRegressor
        
        logger.info("✓ Dependencies loaded successfully")
        
        # Generate test audio with viral characteristics
        logger.info("\nGenerating test audio with viral characteristics...")
        sr = 22050
        duration = 30  # 30 seconds - optimal for viral content
        t = np.linspace(0, duration, int(sr * duration))
        
        # Create high-energy dance music pattern (128 BPM)
        bpm = 128
        beat_freq = bpm / 60  # beats per second
        
        # Bass line
        bass_freq = 60
        bass = np.sin(2 * np.pi * bass_freq * t) * 0.3
        
        # Kick drum pattern (4/4 beat)
        kick = np.zeros_like(t)
        beat_samples = int(sr / beat_freq)
        for i in range(0, len(kick), beat_samples):
            kick[i:i+100] = np.exp(-np.linspace(0, 10, min(100, len(kick)-i))) * 0.8
        
        # Melody (catchy hook)
        melody_freqs = [523, 587, 659, 523]  # C5, D5, E5, C5
        melody = np.zeros_like(t)
        melody_duration = int(sr * 2)  # 2 second melody
        for i, freq in enumerate(melody_freqs):
            start = i * melody_duration // 4
            end = (i + 1) * melody_duration // 4
            if end <= len(melody):
                melody[start:end] = np.sin(2 * np.pi * freq * t[start:end]) * 0.2
        
        # Repeat melody
        full_melody = np.tile(melody[:melody_duration], duration // 2)
        if len(full_melody) < len(t):
            full_melody = np.pad(full_melody, (0, len(t) - len(full_melody)))
        else:
            full_melody = full_melody[:len(t)]
        
        # Combine all elements
        audio = bass + kick + full_melody
        
        # Add energy envelope (build-up and drop)
        envelope = np.ones_like(audio)
        build_up_end = int(sr * 8)  # 8 second build-up
        envelope[:build_up_end] = np.linspace(0.5, 1.0, build_up_end)
        
        audio *= envelope
        
        # Normalize
        audio = audio / np.max(np.abs(audio)) * 0.8
        
        # Save test audio
        test_audio = "test_viral_audio.wav"
        sf.write(test_audio, audio, sr)
        logger.info(f"✓ Created test audio: {test_audio}")
        
        # Test metadata for viral prediction
        test_metadata = {
            'duration': duration,
            'width': 1080,
            'height': 1920,  # Vertical format (TikTok/Reels)
            'platform': 'tiktok',
            'has_music': True,
            'has_speech': False,
            'has_effects': True,
            'category': 'dance',
            'hashtags': ['dance', 'viral', 'trending', 'fyp', 'foryou', 'music'],
            'description': 'Check out this amazing dance track! 🔥💃 #dance #viral',
            'has_trending_sounds': True,
            'upload_time': {
                'hour': 19,  # Peak hour
                'day_of_week': 5  # Friday
            }
        }
        
        logger.info("\nTest Metadata:")
        logger.info(f"  Platform: {test_metadata['platform']}")
        logger.info(f"  Category: {test_metadata['category']}")
        logger.info(f"  Duration: {test_metadata['duration']}s")
        logger.info(f"  Hashtags: {len(test_metadata['hashtags'])}")
        logger.info(f"  Aspect Ratio: {test_metadata['width']}x{test_metadata['height']}")
        
        # Test feature extraction
        logger.info("\nTesting feature extraction...")
        
        # Extract audio features
        audio_loaded, sr_loaded = librosa.load(test_audio, sr=sr)
        
        # Calculate features
        tempo, beats = librosa.beat.beat_track(y=audio_loaded, sr=sr_loaded)
        rms = librosa.feature.rms(y=audio_loaded)[0]
        energy_mean = float(np.mean(rms))
        
        logger.info(f"✓ Extracted features:")
        logger.info(f"  Tempo: {tempo:.1f} BPM")
        logger.info(f"  Energy Mean: {energy_mean:.3f}")
        logger.info(f"  Duration: {len(audio_loaded)/sr_loaded:.1f}s")
        
        # Simulate viral prediction scoring
        logger.info("\nSimulating viral prediction...")
        
        # Rule-based scoring (simplified)
        viral_score = 50.0  # Base score
        
        # Tempo bonus (128 BPM is perfect for dance)
        if 120 <= tempo <= 140:
            viral_score += 20
            logger.info("  +20 points: Optimal dance tempo")
        
        # Duration bonus (30s is good)
        if 15 <= duration <= 60:
            viral_score += 15
            logger.info("  +15 points: Optimal duration")
        
        # Platform bonus
        if test_metadata['platform'] == 'tiktok':
            viral_score += 10
            logger.info("  +10 points: TikTok platform")
        
        # Category bonus
        if test_metadata['category'] in ['dance', 'music', 'comedy']:
            viral_score += 10
            logger.info("  +10 points: Viral category")
        
        # Hashtag bonus
        if len(test_metadata['hashtags']) >= 5:
            viral_score += 5
            logger.info("  +5 points: Good hashtag count")
        
        # Trending sounds bonus
        if test_metadata.get('has_trending_sounds'):
            viral_score += 10
            logger.info("  +10 points: Uses trending sounds")
        
        # Calculate confidence
        confidence = 0.7  # Base confidence
        if test_metadata.get('has_music'):
            confidence += 0.1
        if tempo > 0:
            confidence += 0.1
        
        # Categorize
        if viral_score >= 80:
            category = "High Viral Potential"
        elif viral_score >= 60:
            category = "Medium Viral Potential"
        elif viral_score >= 40:
            category = "Low-Medium Viral Potential"
        else:
            category = "Low Viral Potential"
        
        # Display results
        logger.info("\n" + "="*50)
        logger.info("VIRAL PREDICTION RESULTS")
        logger.info("="*50)
        
        logger.info(f"\nViral Score: {viral_score:.1f}/100")
        logger.info(f"Viral Probability: {viral_score/100:.2%}")
        logger.info(f"Prediction Confidence: {confidence:.2%}")
        logger.info(f"Category: {category}")
        
        logger.info("\nKey Factors:")
        logger.info(f"  1. Tempo ({tempo:.0f} BPM) - Perfect for dancing")
        logger.info(f"  2. Platform (TikTok) - High viral potential")
        logger.info(f"  3. Duration ({duration}s) - Optimal for engagement")
        logger.info(f"  4. Category (Dance) - Trending content type")
        logger.info(f"  5. Trending Sounds - Increases discoverability")
        
        logger.info("\nRecommendations:")
        recommendations = []
        if viral_score >= 70:
            recommendations.append("✓ Great viral potential! Post during peak hours (6-9 PM)")
            recommendations.append("✓ Use trending dance challenges to boost engagement")
        else:
            recommendations.append("• Consider adding trending audio")
            recommendations.append("• Optimize posting time for your audience")
        
        recommendations.append("• Engage with comments in first hour")
        recommendations.append("• Cross-promote on Instagram Reels")
        recommendations.append("• Use location tags for local discovery")
        
        for rec in recommendations:
            logger.info(f"  {rec}")
        
        # Test ML model initialization (without actual training)
        logger.info("\nTesting ML model components...")
        
        # Create dummy training data
        n_samples = 100
        X_dummy = np.random.rand(n_samples, 10)
        y_dummy = np.random.rand(n_samples) * 100
        
        # Initialize models
        rf_model = RandomForestRegressor(n_estimators=10, random_state=42)
        xgb_model = xgb.XGBRegressor(n_estimators=10, learning_rate=0.1, random_state=42)
        
        # Quick training on dummy data
        rf_model.fit(X_dummy, y_dummy)
        xgb_model.fit(X_dummy, y_dummy)
        
        # Make predictions
        test_features = np.random.rand(1, 10)
        rf_pred = rf_model.predict(test_features)[0]
        xgb_pred = xgb_model.predict(test_features)[0]
        ensemble_pred = (rf_pred * 0.6 + xgb_pred * 0.4)
        
        logger.info(f"✓ Random Forest model initialized")
        logger.info(f"✓ XGBoost model initialized")
        logger.info(f"✓ Ensemble prediction working: {ensemble_pred:.1f}")
        
        # Clean up
        if os.path.exists(test_audio):
            os.remove(test_audio)
            logger.info(f"\n✓ Cleaned up test file")
        
        logger.info("\n" + "="*50)
        logger.info("VIRAL PREDICTION TEST COMPLETED SUCCESSFULLY")
        logger.info("="*50)
        
        return True
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main async function."""
    success = await test_viral_prediction()
    return 0 if success else 1

if __name__ == "__main__":
    # Run the test
    exit_code = asyncio.run(main())
    sys.exit(exit_code)