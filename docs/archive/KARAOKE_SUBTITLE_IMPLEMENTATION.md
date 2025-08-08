# Karaoke-Style Subtitle Implementation

## Overview

The Auriel AI platform now includes advanced karaoke-style subtitle generation with word-by-word highlighting. This implementation extracts precise timing from Whisper transcriptions and creates optimized 2-3 word subtitle chunks that enable smooth, professional karaoke-style highlighting in the frontend.

## Key Features

### ✅ Word-Level Timing Precision
- Extracts millisecond-accurate word timing from Whisper transcription
- Preserves absolute and relative timing for each word
- Supports fallback timing estimation for segments without word data

### ✅ Optimal Chunking Strategy  
- **Target**: 2 words per subtitle chunk for maximum readability
- **Maximum**: 3 words per chunk (strictly enforced)
- **Minimum**: 1 word for short utterances or names
- Intelligent chunking prioritizes word count over duration

### ✅ Dynamic Visual Highlighting
- **Current Word**: Bright gold/yellow (#FFD700) with scaling and glow
- **Completed Words**: Standard white text
- **Upcoming Words**: Dimmed (60% opacity) for context
- Smooth 150ms CSS transitions between states

### ✅ Multiple Export Formats
- **SRT with Word Timing**: Enhanced SRT with embedded timing metadata
- **WebVTT with Cues**: Individual word cues for precise highlighting
- **JSON Format**: Complete data structure for custom implementations  
- **React Components**: Frontend-ready format with styling configuration

## Technical Architecture

### Subtitle Intelligence Engine

Located in: `backend/agents/ai_ml/subtitle_intelligence/subtitle_intelligence_engine.py`

The core engine processes Whisper transcription results and generates karaoke-ready subtitle segments:

```python
# Configuration for karaoke-style subtitles
config = {
    'subtitle_config': {
        'max_words_per_chunk': 3,        # STRICT: Never exceed 3 words
        'target_words_per_chunk': 2,     # Target 2 words for optimal readability  
        'enable_word_highlighting': True, # Enable precise word-level highlighting
        'max_display_time': 3.5,         # Allow longer display for fewer words
        'timing': SubtitleTiming.VIRAL_OPTIMIZED
    }
}
```

### Word Chunking Algorithm

The chunking algorithm prioritizes word count over duration for optimal karaoke presentation:

1. **Collect all words** from Whisper segments with timing
2. **Sort by start time** to maintain chronological order  
3. **Create chunks** using strict word count limits:
   - End chunk if reaches 3 words (maximum)
   - End chunk if reaches 2+ words AND duration > 4 seconds
   - Emergency cutoff if duration > 6 seconds regardless of word count
4. **Generate timing metadata** for each word within chunks

### Frontend Integration

Located in: `frontend/components/ui/subtitle-overlay.tsx`

The React component handles real-time highlighting:

```typescript
interface SubtitleWord {
  word: string
  start: number          // Relative to chunk start  
  end: number           // Relative to chunk start
  absolute_start: number // Absolute video timing
  absolute_end: number   // Absolute video timing
  probability: number    // Whisper confidence
}

interface SubtitleChunk {
  id: string
  text: string
  words: SubtitleWord[]
  highlighting_enabled: boolean
  highlighting_config: {
    karaoke_style: boolean
    word_by_word: boolean
    max_words_per_line: 3
    current_word_style: {
      color: "#FFD700"
      font_weight: "bold"  
      transform: "scale(1.1)"
    }
  }
}
```

## Implementation Files

### Core Implementation
- `backend/agents/ai_ml/subtitle_intelligence/subtitle_intelligence_engine.py` - Main subtitle engine
- `frontend/components/ui/subtitle-overlay.tsx` - React highlighting component
- `backend/core/shared_whisper_service.py` - Whisper transcription service

### Testing & Validation
- `test_karaoke_subtitle_validation.py` - Comprehensive test suite
- `karaoke_subtitle_visual_example.html` - Interactive visual demonstration
- `run_karaoke_subtitle_test.bat` - Easy test execution

### Integration Points
- `enhanced_ai_orchestrator.py` - Video processing orchestrator
- `backend/agents/ai_ml/contextual_transcription/` - Transcription intelligence

## Test Coverage

The validation test suite (`test_karaoke_subtitle_validation.py`) covers:

### 1. Video File Validation
- Verifies test video exists and is accessible
- Validates file size and format

### 2. Enhanced Orchestrator Processing
- Tests full video processing pipeline
- Validates clip generation and transcription integration

### 3. Subtitle Intelligence Engine Direct Test
- Tests subtitle generation with mock Jeff Bezos-style speech
- Validates word-level timing extraction and processing

### 4. Word Count Validation (2-3 words per subtitle)
- **Success Criteria**: 90%+ of subtitle chunks have 2-3 words
- Tracks violations and provides detailed statistics
- Reports compliance rate and word count distribution

### 5. Karaoke Timing Data Validation  
- **Success Criteria**: 90%+ of segments have valid word timing
- Validates timing data structure and field completeness
- Checks timing logic (end > start, reasonable durations)

### 6. SRT Export with Word-Level Timing
- Tests SRT generation with embedded timing metadata
- Validates proper formatting and metadata inclusion
- Saves sample SRT files for inspection

### 7. Frontend Integration Format
- Tests React component data structure
- Validates highlighting configuration completeness
- Verifies karaoke-style settings

### 8. Real Transcription Quality
- **Success Criteria**: 60%+ clips contain real (non-mock) transcriptions
- Tests actual video processing with Jeff Bezos video
- Validates transcription authenticity and quality

### 9. Visual Highlighting Simulation
- Generates visual examples of karaoke-style highlighting
- Simulates highlighting at different time points
- Creates demonstration data for frontend testing

## Usage Examples

### Basic Subtitle Generation

```python
from backend.agents.ai_ml.subtitle_intelligence.subtitle_intelligence_engine import SubtitleIntelligenceEngine

# Initialize with karaoke-optimized configuration
engine = SubtitleIntelligenceEngine(config={
    'subtitle_config': {
        'target_words_per_chunk': 2,
        'max_words_per_chunk': 3,
        'enable_word_highlighting': True
    }
})

# Generate karaoke subtitles
segments = await engine.generate_subtitles(
    audio_path="path/to/video.mp4",
    transcription_result=whisper_result
)

# Export for frontend
frontend_data = engine.export_for_frontend(segments)
```

### Frontend React Usage

```tsx
import { SubtitleOverlay, useSubtitles } from '@/components/ui/subtitle-overlay'

function VideoPlayer({ videoId, currentTime, isPlaying }) {
  const { subtitleData } = useSubtitles(videoId)
  
  return (
    <div className="video-container">
      {/* Video element */}
      <video src={videoSrc} />
      
      {/* Karaoke-style subtitles */}
      <SubtitleOverlay
        currentTime={currentTime}
        subtitleData={subtitleData}
        isPlaying={isPlaying}
        showSubtitles={true}
        fontSize="medium"
        position="bottom"
      />
    </div>
  )
}
```

### SRT Export with Timing

```python
# Generate SRT with word-level timing metadata
srt_content = engine.export_srt_with_word_highlighting(segments)

# Example output:
# 1
# 00:00:00,000 --> 00:00:01,200
# NOTE word_timing:Sleep:0.000-0.400,is:0.400-0.600,incredibly:0.600-1.200
# Sleep is incredibly
```

## Running Tests

### Quick Test
```bash
# Run the complete validation test suite
python test_karaoke_subtitle_validation.py
```

### Windows Batch File
```batch
# Double-click to run full test with formatted output
run_karaoke_subtitle_test.bat
```

### Visual Demo
```bash
# Open interactive demonstration
# Opens karaoke_subtitle_visual_example.html in browser
```

## Test Results Interpretation

### Success Criteria
- **Overall Success**: 80%+ test pass rate indicates system is ready
- **Word Count Compliance**: 90%+ chunks have 2-3 words
- **Timing Data Quality**: 90%+ segments have valid word timing
- **Real Transcription**: 60%+ clips contain authentic transcriptions

### Output Files
- `karaoke_subtitle_validation_report_*.json` - Detailed test results
- `karaoke_test_output_*.srt` - Sample SRT file with word timing
- Console output with colored test status indicators

## Quality Metrics

### Performance Targets
- **Chunking Accuracy**: >90% compliance with 2-3 word rule
- **Timing Precision**: Millisecond-level word timing accuracy  
- **Processing Speed**: <30 seconds for 5-minute video processing
- **Memory Usage**: <2GB peak memory during processing

### Visual Quality
- **Highlight Timing**: <50ms delay between speech and highlighting
- **Transition Smoothness**: 150ms CSS transitions for professional feel
- **Text Readability**: High contrast colors with text shadow
- **Responsive Design**: Works on mobile and desktop platforms

## Troubleshooting

### Common Issues

**1. No Word Timing Data**
- Ensure Whisper model includes `word_timestamps=True`
- Check shared Whisper service is properly initialized
- Verify audio quality is sufficient for word-level transcription

**2. Word Count Violations**
- Review chunking algorithm configuration
- Check for very long compound words or technical terms
- Adjust `max_words_per_chunk` if needed (but keep ≤ 3)

**3. Highlighting Delays**  
- Verify word timing accuracy in source data
- Check frontend rendering performance
- Ensure proper React state management for real-time updates

**4. Export Format Issues**
- Validate subtitle segments before export
- Check character encoding (use UTF-8)
- Ensure proper SRT/WebVTT formatting

### Debug Mode

Enable detailed logging:

```python
import logging
logging.getLogger('subtitle_intelligence').setLevel(logging.DEBUG)
```

## Future Enhancements

### Planned Features
- **Multi-language Support**: Extend karaoke highlighting to other languages
- **Custom Styling Themes**: User-configurable color schemes and effects
- **Accessibility Features**: Screen reader support and high contrast modes  
- **Performance Optimization**: GPU acceleration for real-time processing

### Integration Opportunities
- **Social Media Export**: Platform-specific optimizations (TikTok, Instagram, YouTube)
- **Live Streaming**: Real-time karaoke subtitles for livestreams
- **Educational Tools**: Enhanced highlighting for language learning
- **Content Creation**: Advanced styling for content creators

## Support

For issues with the karaoke subtitle implementation:

1. Run the validation test suite to identify specific problems
2. Check the generated test report for detailed diagnostics  
3. Review console logs for error messages and stack traces
4. Examine the visual demo to understand expected behavior
5. Verify Jeff Bezos test video is accessible and properly formatted

---

**Last Updated**: August 6, 2025  
**Version**: 1.0  
**Test Coverage**: 9 comprehensive test scenarios  
**Compatibility**: Windows 11, Python 3.8+, React 18+