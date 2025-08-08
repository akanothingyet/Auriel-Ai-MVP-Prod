# Auriel AI Complete Workflow Test Suite

A comprehensive test suite that validates the entire video processing pipeline from server startup to subtitle generation and burning.

## What This Test Does

✅ **Server Startup Verification**
- Starts the Auriel AI server
- Validates health endpoints
- Checks server response times

✅ **AI Systems Status Check**  
- Verifies 52 AI systems initialization
- Checks transcription system availability
- Monitors system health

✅ **Video Upload & Processing**
- Creates test video with audio
- Uploads via API endpoints
- Monitors processing progress
- Tracks completion status

✅ **Whisper Transcription Testing**
- Tests direct Whisper integration
- Verifies real transcription (not placeholders)
- Checks SRT file generation
- Validates transcript segments

✅ **Subtitle Burning Verification**
- Confirms subtitles burned into clips
- Validates output video files
- Checks file sizes and content

## Quick Start

### Windows
```batch
# Double-click to run
test_workflow.bat
```

### Command Line
```bash
# Run with prerequisite checks
python run_workflow_test.py

# Run test directly  
python test_complete_workflow.py
```

## Prerequisites

### Required Software
- **Python 3.8+** with pip
- **FFmpeg** for video processing
- **Git** (if cloning repository)

### Required Python Packages
```bash
pip install fastapi uvicorn requests aiofiles
```

### Optional (for real transcription)
```bash
pip install openai-whisper
```

## Test Components

### 1. ServerManager
- Starts/stops server processes
- Health monitoring
- Timeout handling

### 2. TestMediaGenerator  
- Creates test video files
- Generates test audio
- Temporary file management

### 3. WorkflowTester
- End-to-end workflow testing
- Processing monitoring
- Result validation

## Expected Results

### ✅ Successful Test Output
```
✅ Server started successfully on port 8000
✅ AI Systems initialized: 52/52 online
✅ Real transcription detected (not placeholder text)
✅ Found 3 generated clips
✅ Subtitles burned into video clips
✅ OVERALL STATUS: PASS
```

### ⚠️ Common Issues

**Whisper Not Available**
```
⚠️ Whisper not installed (will use fallback)
📦 For real transcription, install: pip install openai-whisper
```

**FFmpeg Missing**
```
❌ ffmpeg not found
📦 Install ffmpeg: https://ffmpeg.org/download.html
```

**Server Startup Issues**
```
❌ Server failed to start within 120 seconds
🔧 Review server logs for detailed error information
```

## Test Results

Results are saved to timestamped JSON files:
- `test_results_[timestamp].json` - Detailed results
- Console output with color-coded status

### Key Metrics Tracked
- Server startup time
- AI systems online count
- Transcription accuracy
- Processing completion time
- Clip generation success
- Subtitle burning verification

## Troubleshooting

### Server Won't Start
1. Check if port 8000 is free
2. Verify all dependencies installed
3. Check server script exists
4. Review error logs

### No Real Transcription
1. Install Whisper: `pip install openai-whisper`
2. Check GPU/CPU compatibility
3. Verify audio in test video
4. Check model download permissions

### Clips Not Generated
1. Verify FFmpeg installation
2. Check disk space
3. Review processing logs
4. Validate input video format

### Subtitles Not Burned
1. Check FFmpeg subtitle filters
2. Verify SRT file generation
3. Review video processing pipeline
4. Check output video codec

## Advanced Usage

### Custom Server Port
```python
server = ServerManager("auriel_real_server.py", port=8080)
```

### Extended Timeout
```python
processing_result = await monitor_processing(video_id, timeout=600)
```

### Custom Test Video
```python
test_video = media_gen.create_test_video(duration=60, with_audio=True)
```

## Integration with CI/CD

The test returns appropriate exit codes:
- `0` - All tests passed
- `1` - Tests failed
- `130` - User interrupted

Example GitHub Actions:
```yaml
- name: Run Workflow Test
  run: python run_workflow_test.py
  
- name: Upload Test Results
  if: always()
  uses: actions/upload-artifact@v3
  with:
    name: test-results
    path: test_results_*.json
```

## Contributing

To add new test cases:

1. Extend `WorkflowTester` class
2. Add test method following pattern: `async def test_new_feature(self)`
3. Update `run_complete_test()` to include new test
4. Add result validation in `generate_test_summary()`

## Support

For issues or questions:
1. Check console output for specific error messages
2. Review generated JSON results file
3. Verify all prerequisites are met
4. Check individual component logs