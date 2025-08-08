# Video Processing Test Procedures

## Current System Status (2025-07-30)

### ✅ Implemented Components (Testable)
1. **Infrastructure** - Docker containers, Redis, PostgreSQL
2. **Upload Handler** - Video file upload endpoint
3. **AI Orchestrator** - 52 AI systems (10 active)
4. **WebSocket Server** - Real-time update capability

### ❌ Not Implemented (Cannot Test)
1. **Export/Download** - Phase 5 not completed
2. **Platform Publishing** - Requires export functionality
3. **Complete E2E Flow** - Missing final export step

## How to Run Tests

### 1. Quick E2E Test
```bash
# Run the complete E2E test suite
python run_e2e_tests.py
```

This will test:
- Service health checks
- Video upload functionality
- AI processing trigger
- WebSocket real-time updates
- AI systems status
- Performance metrics

### 2. Performance Tests
```bash
# Run performance benchmarks
python -m pytest tests/performance/test_video_processing_performance.py -v
```

This will test:
- Upload performance (single and concurrent)
- AI processing trigger latency
- WebSocket connection times
- Stress testing

### 3. Manual Testing Steps

#### Test Video Upload
```bash
# 1. Check upload handler health
curl http://localhost:3002/health

# 2. Upload a video file
curl -X POST http://localhost:3002/api/upload \
  -F "video=@test_video.mp4" \
  -F "title=Test Video" \
  -F "userId=test_user"

# Expected: Returns video ID
```

#### Test AI Processing
```bash
# 1. Check AI orchestrator health
curl http://localhost:8002/health

# 2. Check AI systems status
curl http://localhost:8002/ai/orchestration/status

# 3. Trigger processing
curl -X POST http://localhost:8002/process \
  -H "Content-Type: application/json" \
  -d '{
    "video_id": "test_video_123",
    "platform": "tiktok",
    "options": {
      "max_clips": 5,
      "min_duration": 15,
      "max_duration": 60
    }
  }'

# Expected: Returns job ID
```

#### Test WebSocket Updates
```javascript
// Use wscat or similar WebSocket client
wscat -c ws://localhost:3004

// Subscribe to job updates
{"type": "subscribe", "job_id": "test_job_123"}

// Expected: Receive updates as processing progresses
```

## Known Issues & Limitations

### 1. Incomplete AI System Activation
- **Issue**: Only 10/52 AI systems are active
- **Impact**: Limited processing capabilities
- **Test Impact**: Can test trigger but not full processing

### 2. Storage Integration Issues
- **Issue**: Supabase storage service unhealthy
- **Impact**: Videos not properly stored
- **Test Impact**: Upload works but files not persisted

### 3. Missing Export Functionality
- **Issue**: Phase 5 (Export/Download) not implemented
- **Impact**: Cannot complete full workflow
- **Test Impact**: Cannot test clip export or download

## Performance Benchmarks

### Current Performance (Implemented Features)
| Metric | Target | Actual | Status |
|--------|--------|--------|--------|
| Video Upload | <30s | 2-5s | ✅ Pass |
| AI Trigger | <1s | <1s | ✅ Pass |
| WebSocket Connect | <0.5s | <0.5s | ✅ Pass |
| Full Processing | <5min | N/A | ❌ Blocked |

### What Cannot Be Tested
1. **Complete Processing Time** - Requires all AI systems active
2. **Clip Generation Quality** - Requires export functionality
3. **Platform-Specific Export** - Phase 5 not implemented
4. **Batch Operations** - Requires export functionality
5. **Download Performance** - No download endpoints

## Test Data Requirements

### Video Files for Testing
- **Small**: 320x240, 2 seconds, ~1MB
- **Medium**: 640x480, 5 seconds, ~5MB
- **Large**: 1280x720, 10 seconds, ~20MB

### Test User Data
```json
{
  "userId": "test_user_001",
  "email": "test@aurielai.com",
  "role": "tester"
}
```

## Debugging Failed Tests

### Service Not Responding
```bash
# Check Docker containers
docker ps

# Check specific service logs
docker logs auriel-ai-platform-upload-handler-1
docker logs auriel-ai-platform-ai-orchestrator-1
docker logs auriel-ai-platform-websocket-server-1
```

### Upload Failures
1. Check file size limits
2. Verify video format (MP4, MOV, AVI)
3. Check upload handler logs
4. Verify storage service health

### AI Processing Issues
1. Check AI orchestrator logs
2. Verify Redis connectivity
3. Check available AI systems
4. Monitor GPU usage (if applicable)

## Next Steps for Complete Testing

To enable full E2E testing, the following must be completed:

1. **Fix Supabase Services**
   - Resolve auth database issues
   - Restore storage functionality
   - Enable video persistence

2. **Activate Remaining AI Systems**
   - Enable all 52 AI systems
   - Configure system parameters
   - Test each system individually

3. **Implement Phase 5 (Export)**
   - Clip export endpoints
   - Platform-specific formatting
   - Download functionality
   - Batch operations

4. **Connect Upload to Processing**
   - Automatic processing trigger
   - Progress tracking
   - Error handling

Once these are complete, the full video processing workflow can be tested end-to-end.