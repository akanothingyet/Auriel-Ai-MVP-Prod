# System 14: Music Recognition Engine

## System Overview

The Music Recognition System is an advanced audio fingerprinting and music identification engine for Auriel AI. It analyzes audio content from videos to identify songs, detect musical elements, classify genres and moods, and identify viral-worthy moments for content creation.

### Key Capabilities
- **Audio Fingerprinting**: Generate unique signatures for music identification
- **Song Matching**: Match against database of known tracks (Shazam-like functionality)
- **Genre Detection**: Classify music into genres (electronic, rock, pop, classical, jazz, hip-hop, ambient)
- **Mood Analysis**: Determine emotional tone (happy, sad, energetic, calm, dramatic, aggressive, melancholic, uplifting)
- **Viral Moment Detection**: Identify beat drops, choruses, and high-energy sections
- **Musical Element Analysis**: Extract tempo, key, rhythm, harmony, and timbre features

## Technical Architecture

### Core Components

1. **Audio Extraction Module**
   - Extracts audio from video files using librosa
   - Normalizes to 22050 Hz sample rate
   - Converts to mono for consistent processing

2. **Fingerprint Generation**
   - **Chroma Features**: 12-dimensional pitch class profiles
   - **Spectral Analysis**: Centroid, rolloff, bandwidth statistics
   - **Rhythm Detection**: Tempo, beat tracking, onset strength
   - **Timbre Analysis**: 13 MFCC coefficients

3. **Matching Engine**
   - Cosine similarity for chroma comparison
   - Spectral feature matching
   - Tempo and rhythm alignment
   - Combined scoring with weighted components

4. **Classification Models**
   - Rule-based genre classification
   - Energy and harmonic-based mood prediction
   - Key estimation using Krumhansl-Schmuckler profiles

### Processing Pipeline

```python
Video Input → Audio Extraction → Parallel Processing:
    ├── Fingerprint Generation
    ├── Musical Element Analysis
    └── Beat/Tempo Detection
→ Database Matching → Genre/Mood Classification → Viral Moment Detection → Output
```

## Implementation Details

### Audio Fingerprinting Algorithm

The system uses a multi-layered approach:

1. **Chroma-based Fingerprinting**
   - Extract 12-bin chroma features
   - Calculate mean and standard deviation
   - Create downsampled sequence for matching

2. **Spectral Fingerprinting**
   - Compute spectral centroid, rolloff, and bandwidth
   - Statistical aggregation (mean, std)
   - Frequency distribution analysis

3. **Rhythm Fingerprinting**
   - Beat tracking with librosa
   - Tempo estimation
   - Beat regularity measurement

### Genre Detection

Genre classification uses feature-based rules:
- **Electronic**: High energy, low zero-crossing rate
- **Rock**: High energy, high percussive ratio
- **Classical**: High harmonic ratio, low energy variation
- **Pop**: Moderate energy, balanced harmonic content
- **Hip-Hop**: High percussive ratio, strong beat emphasis
- **Jazz**: High harmonic complexity, energy variation
- **Ambient**: Low energy, high harmonic ratio

### Mood Analysis

Mood prediction combines multiple factors:
- Energy levels (RMS energy statistics)
- Tempo (BPM ranges)
- Key signature (major vs minor)
- Harmonic/percussive balance
- Spectral brightness

### Viral Moment Detection

Identifies key moments for viral content:
- **Beat Drops**: 50% energy increase detection
- **Chorus Sections**: Sustained high-energy periods (>5 seconds)
- **Intro Hooks**: Strong opening sections
- **Energy Peaks**: Statistical outliers in energy envelope

## API Specifications

### Process Video Endpoint

```python
POST /api/v1/ai/systems/14/process
Content-Type: application/json

{
    "video_id": "video_123",
    "video_path": "/path/to/video.mp4",
    "metadata": {
        "duration": 180.5,
        "format": "mp4"
    }
}
```

### Response Format

```json
{
    "system_id": "14",
    "system_name": "Music Recognition System",
    "video_path": "/path/to/video.mp4",
    "duration": 180.5,
    "matches": [
        {
            "track_id": "song_001",
            "title": "Song Title",
            "artist": "Artist Name",
            "similarity": 0.85,
            "confidence": "high",
            "match_type": "fingerprint_based"
        }
    ],
    "musical_analysis": {
        "key": "C",
        "energy_mean": 0.12,
        "harmonic_ratio": 0.65,
        "percussive_ratio": 0.35
    },
    "rhythm_analysis": {
        "tempo": 128.5,
        "num_beats": 360,
        "tempo_stability": 0.92,
        "rhythm_complexity": 4.2
    },
    "genre": {
        "primary_genre": "electronic",
        "confidence": 0.75,
        "secondary_genre": "pop",
        "all_scores": {
            "electronic": 0.75,
            "pop": 0.15,
            "rock": 0.05
        }
    },
    "mood": {
        "primary_mood": "energetic",
        "confidence": 0.68,
        "secondary_mood": "happy",
        "all_scores": {
            "energetic": 0.68,
            "happy": 0.20,
            "aggressive": 0.12
        }
    },
    "viral_moments": [
        {
            "type": "beat_drop",
            "time": 32.5,
            "confidence": 0.9,
            "description": "Significant energy increase - potential drop"
        },
        {
            "type": "chorus",
            "start_time": 45.0,
            "end_time": 60.0,
            "duration": 15.0,
            "confidence": 0.8,
            "description": "High energy section - likely chorus"
        }
    ],
    "fingerprint_quality": "high",
    "processing_status": "success"
}
```

## Integration Requirements

### Dependencies
- **librosa** (0.10.1): Audio processing and feature extraction
- **scikit-learn** (1.3.0): Machine learning utilities
- **numpy** (1.24.3): Numerical computations
- **PyYAML** (6.0): Configuration management

### System Integration
- Integrates with Auriel AI orchestrator
- Auto-registers on server startup
- Provides health check endpoint
- Supports async processing

### Database Requirements
- Fingerprint database (YAML/JSON format initially)
- Can be extended to use PostgreSQL/Redis
- Caching layer for frequent matches

## Performance Metrics

### Target Performance
- **Processing Time**: <5 seconds for 3-minute video
- **Fingerprint Generation**: <1 second
- **Matching Speed**: <100ms per query
- **Accuracy**: >85% for known tracks
- **Memory Usage**: <512MB per instance

### Optimization Strategies
- Parallel processing with ThreadPoolExecutor
- Async audio extraction
- Downsampled fingerprints for faster matching
- Caching of frequent queries
- Batch processing support

## Testing Procedures

### Unit Tests
```python
# Test fingerprint generation
def test_fingerprint_generation():
    engine = MusicRecognitionEngine()
    audio = generate_test_audio()
    fingerprint = engine._generate_fingerprint(audio, 22050)
    assert 'chroma' in fingerprint
    assert 'spectral' in fingerprint
    assert 'rhythm' in fingerprint

# Test genre detection
def test_genre_detection():
    engine = MusicRecognitionEngine()
    analysis = generate_test_analysis()
    genre = engine._predict_genre(analysis)
    assert genre['primary_genre'] in VALID_GENRES
    assert 0 <= genre['confidence'] <= 1
```

### Integration Tests
1. Process sample videos with known music
2. Verify fingerprint generation
3. Test genre/mood classification accuracy
4. Validate viral moment detection
5. Check API response format

### Performance Benchmarks
- Process 100 videos, measure average time
- Memory profiling during batch processing
- Concurrent request handling
- Database query performance

## Deployment Guide

### Installation
```bash
# Install dependencies
pip install librosa==0.10.1 scikit-learn==1.3.0 numpy==1.24.3 PyYAML==6.0

# Create system directory
mkdir -p src/backend/systems/system_14_music_recognition

# Copy engine files
cp main_engine.py src/backend/systems/system_14_music_recognition/
cp config.yaml src/backend/systems/system_14_music_recognition/
```

### Configuration
Edit `config.yaml` to adjust:
- Sample rate and audio parameters
- Matching thresholds
- Genre/mood detection settings
- Viral moment detection parameters
- Performance settings

### Server Integration
The system auto-registers when the Auriel server starts:
```python
python infrastructure/scripts/cross-platform/ai/auriel_real_server.py
```

### Health Check
```bash
curl http://localhost:7777/api/v1/ai/systems/14/health
```

## Monitoring Setup

### Key Metrics to Track
- **Processing Time**: Average, P95, P99
- **Match Rate**: Successful matches / total queries
- **Genre Accuracy**: Manual validation sampling
- **Memory Usage**: Peak and average
- **Error Rate**: Failed processing / total requests

### Logging
- All processing logged at INFO level
- Errors logged with full traceback
- Performance metrics logged every 100 requests
- Rotating log files with 100MB limit

### Alerts
- Processing time > 10 seconds
- Memory usage > 1GB
- Error rate > 5%
- Database connection failures

## Troubleshooting Guide

### Common Issues

1. **No Audio Found**
   - Check video has audio track
   - Verify codec compatibility
   - Check audio extraction logs

2. **Low Fingerprint Quality**
   - Audio may be too short (<5 seconds)
   - Very low quality audio
   - Excessive background noise

3. **No Matches Found**
   - Song not in database
   - Remix/cover with significant changes
   - Live performance variations
   - Background noise interference

4. **Genre Misclassification**
   - Mixed genre songs
   - Unusual instrumentation
   - Need for ML model training

5. **Performance Issues**
   - Check CPU usage
   - Verify memory availability
   - Consider batch size reduction
   - Enable caching

### Debug Mode
Enable detailed logging:
```yaml
logging:
  level: "DEBUG"
```

### Manual Testing
```python
# Test with specific video
from main_engine import MusicRecognitionEngine
import asyncio

engine = MusicRecognitionEngine()
result = asyncio.run(engine.process_video("test_video.mp4"))
print(json.dumps(result, indent=2))
```

## Future Enhancements

### Planned Features
1. **Machine Learning Models**: Replace rule-based classification
2. **Expanded Database**: Integration with music APIs (Spotify, Last.fm)
3. **Copyright Detection**: Identify copyrighted content
4. **Remix Detection**: Identify remixes and covers
5. **Multi-track Separation**: Isolate vocals and instruments
6. **Real-time Processing**: Stream processing capabilities
7. **Cloud Database**: Distributed fingerprint storage
8. **Advanced Matching**: Fuzzy matching for live performances

### Research Areas
- Deep learning for music understanding
- Cross-modal learning (audio-visual)
- Adversarial robustness
- Zero-shot genre classification
- Emotional trajectory mapping

## Support

For issues or questions:
- Check logs in `music_recognition.log`
- Review configuration in `config.yaml`
- Test with sample videos
- Contact Auriel AI development team