# Auriel AI - End-to-End Video Processing Test Documentation

## Overview

This comprehensive test suite validates the entire video processing pipeline from upload to download, ensuring all components work together seamlessly.

## Test Coverage

### 1. **Service Health Check**
- Validates all critical services are online and healthy
- Checks: API Gateway, Upload Service, AI Orchestrator, Export Service, WebSocket

### 2. **Video Upload Test**
- Tests chunked upload functionality
- Validates progress tracking
- Measures upload throughput
- Tests file size limits and validations

### 3. **AI Processing Test**
- Triggers comprehensive AI processing
- Monitors all 52 AI systems
- Validates processing stages and progress
- Checks viral scoring and clip generation

### 4. **Clip Generation & Export Test**
- Validates clip selection algorithm
- Tests platform-specific exports
- Verifies download functionality
- Checks export quality and formatting

### 5. **WebSocket Real-time Updates**
- Tests WebSocket connectivity
- Validates real-time progress updates
- Checks event subscription and delivery
- Ensures notifications work correctly

### 6. **Error Handling & Edge Cases**
- Invalid file type rejection
- Oversized file handling
- Invalid job ID responses
- Concurrent upload limits
- Malformed request handling

### 7. **Performance Metrics**
- Upload throughput measurement
- Processing time analysis
- Export performance tracking
- End-to-end timing metrics

## Running the Tests

### Quick Start
```bash
# Run the comprehensive test suite
./tests/run_comprehensive_e2e_test.sh
```

### Manual Execution
```bash
# Set environment variables (optional)
export API_BASE_URL=http://localhost:8000
export UPLOAD_SERVICE_URL=http://localhost:3002
export AI_ORCHESTRATOR_URL=http://localhost:8002
export WEBSOCKET_URL=ws://localhost:8000
export EXPORT_SERVICE_URL=http://localhost:8003

# Run the test
python tests/comprehensive_e2e_video_pipeline_test.py
```

### Generate Test Videos
```bash
# Generate a suite of test videos
python tests/utils/test_video_generator.py
```

## Test Environment Setup

### Prerequisites
1. All Auriel AI services must be running
2. Python 3.8+ with required dependencies
3. FFmpeg (optional, for real video generation)
4. At least 1GB free disk space for test files

### Required Python Packages
```bash
pip install aiohttp websockets requests numpy opencv-python-headless pytest
```

## Test Reports

After running the tests, you'll find:

1. **JSON Report**: `test_reports/e2e_test_report_*.json`
   - Detailed test results
   - Performance metrics
   - Error details
   - Recommendations

2. **Markdown Report**: `test_reports/e2e_test_report_*.md`
   - Human-readable summary
   - Test results table
   - Issues and recommendations

3. **Log Files**: `logs/e2e_test_*.log`
   - Complete execution logs
   - Debug information
   - Error traces

## Interpreting Results

### Success Criteria
- **PASS**: All tests completed successfully
- **PARTIAL**: Some tests passed, non-critical failures
- **FAIL**: Critical tests failed, system not ready

### Performance Benchmarks
- **Upload**: >5 MB/s = Good, >10 MB/s = Excellent
- **Processing**: <60s = Excellent, <180s = Good, <300s = Acceptable
- **Export**: <30s = Excellent, <60s = Good, <120s = Acceptable

### Common Issues

1. **Service Offline**
   - Check Docker containers are running
   - Verify service URLs are correct
   - Check network connectivity

2. **AI Systems Inactive**
   - Only 10/52 systems active = limited functionality
   - Check GPU availability
   - Review system resource allocation

3. **WebSocket Connection Failed**
   - Check WebSocket service is running
   - Verify firewall settings
   - Check authentication tokens

4. **Export Failures**
   - Verify export service is running
   - Check disk space availability
   - Review platform preset configurations

## Test Video Specifications

The test suite generates videos with various characteristics:

### Platform Presets
- **TikTok**: 1080x1920, 30fps, 60s max
- **YouTube Shorts**: 1080x1920, 30fps, 60s max
- **Instagram Reels**: 1080x1080, 30fps, 30s max
- **Instagram Story**: 1080x1920, 30fps, 15s max
- **Standard**: 1920x1080, 30fps, 120s

### Edge Case Videos
- Short video (5s)
- Long video (300s)
- No audio track
- High visual complexity
- Static (no motion)

## Continuous Integration

### GitHub Actions Example
```yaml
name: E2E Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          sudo apt-get install -y ffmpeg
      - name: Run E2E Tests
        run: ./tests/run_comprehensive_e2e_test.sh
      - name: Upload Reports
        uses: actions/upload-artifact@v2
        with:
          name: test-reports
          path: test_reports/
```

## Troubleshooting

### Test Won't Start
1. Check Python version: `python --version` (need 3.8+)
2. Install dependencies: `pip install -r requirements.txt`
3. Verify services are running: `docker ps`

### Videos Won't Upload
1. Check file permissions
2. Verify upload service health
3. Check available disk space
4. Review upload size limits

### AI Processing Stuck
1. Check AI orchestrator logs
2. Verify Redis connectivity
3. Monitor GPU/CPU usage
4. Check for memory issues

### WebSocket Disconnects
1. Check WebSocket service logs
2. Verify authentication
3. Check for proxy/firewall issues
4. Monitor connection stability

## Extending the Tests

### Adding New Test Cases
1. Add test method to `VideoProcessingE2ETest` class
2. Follow naming convention: `test_N_description`
3. Return `TestResult` object
4. Update test runner to include new test

### Custom Test Videos
```python
from tests.utils.test_video_generator import TestVideoGenerator

generator = TestVideoGenerator()
metadata = generator.generate_test_video(
    output_path="custom_test.mp4",
    preset="tiktok",
    duration=45,
    include_audio=True,
    include_text=True,
    include_motion=True,
    complexity="high"
)
```

## Contact & Support

For issues or questions about the E2E tests:
1. Check existing test documentation
2. Review test logs for detailed errors
3. Contact the Auriel AI development team
4. Submit issues to the project repository