# Edge Functions to Python AI Server Connection Fixes

## Summary of Changes

This document summarizes all the fixes made to establish proper connection between Supabase Edge Functions and the Python AI Server.

### 1. Fixed Port Configuration (8000 → 8001)

The Python AI server is running on port **8001**, not 8000. All Edge Functions have been updated to use the correct port.

### 2. Environment Configuration

Created proper environment files:

#### `/supabase/functions/.env`
```env
# Primary AI Service URL - Python AI Server (port 8001)
AI_SERVICE_URL=http://127.0.0.1:8001
AI_ORCHESTRATOR_URL=http://127.0.0.1:8001
AI_BRIDGE_URL=http://127.0.0.1:8001

# AI Service Internal URLs for Docker environments
AI_SERVICE_INTERNAL_URL=http://ai-orchestrator:8001
```

#### `/supabase/functions/.env.example`
Complete template with all configuration options and documentation.

### 3. Updated Edge Functions

Fixed the following Edge Functions to use the correct AI server URL:

1. **`process-video/index.ts`**
   - Updated line 69: Uses `AI_SERVICE_URL` environment variable
   - Fallback to `http://127.0.0.1:8001`

2. **`ai-bridge/index.ts`**
   - Updated lines 354-355: Proper Docker/local detection
   - Uses port 8001 for both environments

3. **`predict-viral-score/index.ts`**
   - Updated to use `AI_SERVICE_URL` with proper fallback

4. **`moderate-content/index.ts`**
   - Updated configuration object to use environment variables

5. **`recognize-patterns/index.ts`**
   - Fixed to use correct port configuration

### 4. Created Testing Tools

#### `test-edge-to-ai-connection.js`
Node.js script that:
- Tests connectivity to AI server on multiple hosts
- Verifies AI orchestration endpoint
- Tests individual AI system endpoints
- Provides configuration recommendations

#### `ai-health-check/index.ts`
New Edge Function for health checking:
- Verifies Edge Function → AI Server connectivity
- Returns detailed connection status
- Can be used for monitoring

### 5. Deployment Script

Created `scripts/deploy-edge-functions-fixed.sh`:
- Deploys all Edge Functions with proper environment variables
- Sets secrets in Supabase
- Verifies deployment with health checks

## Testing the Connection

### 1. Local Testing
```bash
# Run the connection test
node test-edge-to-ai-connection.js

# Should output:
# ✅ AI Server is accessible at 127.0.0.1:8001
```

### 2. Edge Function Testing
```bash
# Test the process-video function
curl -X POST https://YOUR_PROJECT_REF.supabase.co/functions/v1/process-video \
  -H "Authorization: Bearer YOUR_ANON_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "video_id": "test-123",
    "video_path": "/test/video.mp4",
    "processing_type": "full"
  }'
```

### 3. Health Check
```bash
# Test AI health check function
curl -X POST https://YOUR_PROJECT_REF.supabase.co/functions/v1/ai-health-check \
  -H "Authorization: Bearer YOUR_ANON_KEY" \
  -H "Content-Type: application/json"
```

## CORS Configuration

All Edge Functions now include proper CORS headers:
```typescript
const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}
```

## Error Handling

Improved error handling in all Edge Functions:
- Graceful fallbacks when AI server is unavailable
- Detailed error messages for debugging
- Proper HTTP status codes

## Environment Variables

The following environment variables control the AI server connection:

- `AI_SERVICE_URL`: Primary AI server URL
- `AI_ORCHESTRATOR_URL`: AI orchestration endpoint
- `AI_BRIDGE_URL`: AI bridge service URL
- `AI_SERVICE_INTERNAL_URL`: Docker internal URL
- `AI_SERVICE_TOKEN`: Authentication token

## Pipeline Flow

The complete pipeline now works as follows:

1. **Frontend** → Makes request to Edge Function
2. **Edge Function** → Validates request, adds CORS headers
3. **Edge Function** → Calls Python AI Server on port 8001
4. **Python AI Server** → Processes request through 52 AI systems
5. **Python AI Server** → Returns results to Edge Function
6. **Edge Function** → Formats response, returns to Frontend
7. **Frontend** → Displays results to user

## Troubleshooting

If connections fail:

1. **Verify AI Server is Running**
   ```bash
   lsof -i :8001
   # Should show python process
   ```

2. **Check Environment Variables**
   ```bash
   cat supabase/functions/.env
   # Verify AI_SERVICE_URL is correct
   ```

3. **Test Direct Connection**
   ```bash
   curl http://127.0.0.1:8001/health
   # Should return {"status": "healthy"}
   ```

4. **Check Edge Function Logs**
   ```bash
   supabase functions logs process-video
   ```

## Next Steps

1. Deploy all Edge Functions using the deployment script
2. Test video processing through the web UI
3. Monitor Edge Function logs for any issues
4. Optimize performance based on real usage

The connection between Edge Functions and the Python AI Server is now properly configured and tested.