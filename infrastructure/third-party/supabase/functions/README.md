# Supabase Edge Functions - AI Server Configuration

This directory contains Supabase Edge Functions that interface with the Python AI server.

## Configuration

### Environment Variables

The Edge Functions use environment variables to connect to the Python AI server. These are configured in the `.env` file.

1. **Copy the example environment file:**
   ```bash
   cp .env.example .env
   ```

2. **Update the AI server URL in `.env`:**
   - For VS Code port forwarding: `AI_SERVICE_URL=http://vcom-tunnel:8001`
   - For local development: `AI_SERVICE_URL=http://localhost:8001`
   - For Docker: `AI_SERVICE_URL=http://ai-orchestrator:8001`

### Key Environment Variables

- `AI_SERVICE_URL` - Primary URL for the Python AI server (port 8001)
- `AI_ORCHESTRATOR_URL` - Alternative name for AI service URL
- `AI_BRIDGE_URL` - Another alternative name for AI service URL
- `AI_SERVICE_INTERNAL_URL` - Internal Docker network URL
- `AI_SERVICE_TOKEN` - Authentication token for AI service

## Testing the Connection

### 1. Test Script

Run the provided test script to verify connectivity:

```bash
node test-ai-connection.js
```

This script will test:
- Direct connection to the AI server
- AI Bridge Edge Function
- Process Video Edge Function

### 2. Manual Testing with cURL

Test the AI Bridge health check:
```bash
curl -X POST https://ryaslcbcnlufyrrszusg.supabase.co/functions/v1/ai-bridge \
  -H "Authorization: Bearer YOUR_ANON_KEY" \
  -H "Content-Type: application/json" \
  -d '{"action": "get_system_health"}'
```

Test video processing:
```bash
curl -X POST https://ryaslcbcnlufyrrszusg.supabase.co/functions/v1/process-video \
  -H "Authorization: Bearer YOUR_ANON_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "video_id": "test-123",
    "video_path": "/test/video.mp4",
    "systems_required": ["intake"]
  }'
```

## Edge Functions that Connect to AI Server

The following Edge Functions connect to the Python AI server:

1. **ai-bridge** - Main bridge service for all AI operations
2. **process-video** - Video processing orchestration
3. **predict-viral-score** - Viral score prediction
4. **moderate-content** - Content moderation
5. **recognize-patterns** - Pattern recognition

## Troubleshooting

### Connection Issues

1. **Verify the Python AI server is running:**
   ```bash
   curl http://localhost:8001/health
   ```

2. **Check VS Code port forwarding:**
   - Ensure port 8001 is forwarded
   - The forwarded port should show as "vcom-tunnel/8001"

3. **Check Edge Function logs:**
   ```bash
   supabase functions logs ai-bridge
   supabase functions logs process-video
   ```

### Common Issues

- **"Connection refused"** - AI server not running or wrong port
- **"Network unreachable"** - Check hostname (vcom-tunnel) is correct
- **"Timeout"** - AI server taking too long to respond
- **CORS errors** - Check CORS headers in AI server

## Deployment

When deploying to production:

1. Update `.env` with production AI server URL
2. Set a secure `AI_SERVICE_TOKEN`
3. Update CORS settings for specific domains
4. Configure proper monitoring and alerting

## AI Server Endpoints

The Edge Functions expect these endpoints on the AI server:

- `GET /health` - Health check
- `POST /ai/orchestration/process-video` - Main video processing
- `POST /ai/intake` - Video intake system
- `POST /ai/clip-selection` - Clip selection
- `POST /ai/face-emotion` - Face emotion analysis
- `POST /ai/pattern-recognition` - Pattern recognition
- (and 48 more AI system endpoints...)

## Performance Considerations

- Default timeout: 60 seconds per AI request
- Max concurrent requests: 10
- Batch processing supported for multiple videos
- Streaming responses available for real-time updates

## Security

- All requests to AI server include authentication token
- CORS configured to allow requests from Supabase
- Input validation on all Edge Functions
- Rate limiting implemented