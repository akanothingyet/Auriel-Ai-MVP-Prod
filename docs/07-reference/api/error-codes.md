# API Error Codes Reference  

Complete reference for all error codes returned by the Auriel AI API endpoints.

## Error Response Format

All API errors follow a consistent JSON structure:

```json
{
  "error": "Detailed error message",
  "code": "ERROR_CODE",
  "status": 400,
  "details": {
    "field": "Additional context",
    "suggestion": "Recommended action"
  },
  "timestamp": "2024-01-27T10:30:00Z",
  "request_id": "req_123abc"
}
```

## HTTP Status Codes

| Status | Meaning | When Used |
|--------|---------|-----------|
| 200 | OK | Request successful |
| 201 | Created | Resource created successfully |
| 202 | Accepted | Request accepted for processing |
| 400 | Bad Request | Invalid request format or parameters |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 409 | Conflict | Resource conflict (duplicate, etc.) |
| 422 | Unprocessable Entity | Validation errors |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |
| 502 | Bad Gateway | Service unavailable |
| 503 | Service Unavailable | Temporary service outage |

## Authentication Errors (401)

### AUTH_REQUIRED
**Description:** No authentication token provided  
**Details:** Missing Authorization header  
**Resolution:** Include `Authorization: Bearer YOUR_TOKEN` header

```json
{
  "error": "Authentication required",
  "code": "AUTH_REQUIRED",
  "status": 401,
  "details": {
    "suggestion": "Include Authorization header with Bearer token"
  }
}
```

### INVALID_TOKEN
**Description:** Authentication token is invalid or expired  
**Details:** Token format invalid or expired  
**Resolution:** Refresh token or obtain new one

```json
{
  "error": "Invalid authentication token",
  "code": "INVALID_TOKEN", 
  "status": 401,
  "details": {
    "reason": "token_expired",
    "suggestion": "Refresh your authentication token"
  }
}
```

### TOKEN_EXPIRED
**Description:** Authentication token has expired  
**Details:** Token valid but expired  
**Resolution:** Refresh authentication token

### INVALID_API_KEY
**Description:** API key is invalid or revoked  
**Details:** API key not found or deactivated  
**Resolution:** Check API key or generate new one

## Rate Limiting Errors (429)

### RATE_LIMIT_EXCEEDED
**Description:** API rate limit exceeded  
**Details:** Too many requests in time window  
**Resolution:** Wait for rate limit reset or upgrade plan

```json
{
  "error": "Rate limit exceeded", 
  "code": "RATE_LIMIT_EXCEEDED",
  "status": 429,
  "details": {
    "limit": 100,
    "remaining": 0,
    "reset_at": "2024-01-27T11:00:00Z",
    "retry_after": 300,
    "suggestion": "Wait 5 minutes before retrying"
  }
}
```

### CONCURRENT_LIMIT_EXCEEDED
**Description:** Too many concurrent requests  
**Details:** Maximum concurrent jobs reached  
**Resolution:** Wait for jobs to complete or upgrade plan

### DAILY_QUOTA_EXCEEDED
**Description:** Daily usage quota exceeded  
**Details:** Account daily limits reached  
**Resolution:** Wait until quota resets or upgrade plan

## Validation Errors (400, 422)

### INVALID_REQUEST
**Description:** Request format is invalid  
**Details:** Malformed JSON or missing required fields  
**Resolution:** Check request format and required parameters

```json
{
  "error": "Invalid request format",
  "code": "INVALID_REQUEST",
  "status": 400,
  "details": {
    "field": "video_file",
    "issue": "Missing required field",
    "suggestion": "Include video_file in multipart form data"
  }
}
```

### VALIDATION_ERROR
**Description:** Input validation failed  
**Details:** Parameter values don't meet requirements  
**Resolution:** Correct parameter values per documentation

```json
{
  "error": "Validation failed",
  "code": "VALIDATION_ERROR", 
  "status": 422,
  "details": {
    "field": "rating",
    "value": 15,
    "constraint": "Must be between 1-10",
    "suggestion": "Provide rating between 1 and 10"
  }
}
```

### INVALID_PARAMETER
**Description:** Parameter value is invalid  
**Details:** Parameter type or format incorrect  
**Resolution:** Use correct parameter type and format

### MISSING_REQUIRED_FIELD
**Description:** Required field missing from request  
**Details:** One or more required fields not provided  
**Resolution:** Include all required fields

### INVALID_FILE_FORMAT
**Description:** Uploaded file format not supported  
**Details:** File type not in supported formats list  
**Resolution:** Use supported file formats (mp4, mov, avi, mkv)

```json
{
  "error": "Unsupported file format",
  "code": "INVALID_FILE_FORMAT",
  "status": 400,
  "details": {
    "provided_format": "wmv",
    "supported_formats": ["mp4", "mov", "avi", "mkv"],
    "suggestion": "Convert video to supported format"
  }
}
```

## Resource Errors (404)

### ITEM_NOT_FOUND
**Description:** Requested resource not found  
**Details:** Resource ID does not exist  
**Resolution:** Verify resource ID is correct

```json
{
  "error": "Resource not found",
  "code": "ITEM_NOT_FOUND",
  "status": 404,
  "details": {
    "resource_type": "video_clip",
    "resource_id": "550e8400-e29b-41d4-a716-446655440000",
    "suggestion": "Verify the clip ID is correct"
  }
}
```

### JOB_NOT_FOUND
**Description:** Processing job not found  
**Details:** Job ID does not exist or expired  
**Resolution:** Verify job ID or check if job expired

### VIDEO_NOT_FOUND
**Description:** Video not found  
**Details:** Video ID not in system  
**Resolution:** Upload video first or verify ID

### USER_NOT_FOUND
**Description:** User account not found  
**Details:** User ID not in system  
**Resolution:** Verify user exists

## Processing Errors (500)

### PROCESSING_FAILED
**Description:** AI processing encountered an error  
**Details:** Internal error during video analysis  
**Resolution:** Retry request or contact support

```json
{
  "error": "Video processing failed",
  "code": "PROCESSING_FAILED",
  "status": 500,
  "details": {
    "stage": "face_emotion_analysis",
    "reason": "GPU memory insufficient",
    "job_id": "123e4567-e89b-12d3-a456-426614174000",
    "suggestion": "Retry with smaller video or contact support"
  }
}
```

### AI_SYSTEM_ERROR
**Description:** AI intelligence system error  
**Details:** One or more AI systems failed  
**Resolution:** Retry request, system may recover

### INTERNAL_ERROR  
**Description:** Internal server error  
**Details:** Unexpected server error  
**Resolution:** Retry request or contact support

### SERVICE_UNAVAILABLE
**Description:** Service temporarily unavailable  
**Details:** System maintenance or high load  
**Resolution:** Wait and retry or check status page

## Video Processing Errors

### VIDEO_TOO_LARGE
**Description:** Video file exceeds size limit  
**Details:** File size greater than maximum allowed  
**Resolution:** Compress video or split into smaller files

```json
{
  "error": "Video file too large",
  "code": "VIDEO_TOO_LARGE",
  "status": 400,
  "details": {
    "file_size": "2.5GB",
    "max_size": "2GB",
    "suggestion": "Compress video to under 2GB"
  }
}
```

### VIDEO_TOO_SHORT
**Description:** Video duration below minimum  
**Details:** Video shorter than processing minimum  
**Resolution:** Use video at least 5 seconds long

### VIDEO_TOO_LONG
**Description:** Video duration exceeds maximum  
**Details:** Video longer than processing maximum  
**Resolution:** Trim video to under maximum length

### UNSUPPORTED_CODEC
**Description:** Video codec not supported  
**Details:** Video encoding not compatible  
**Resolution:** Re-encode with supported codec

### CORRUPTED_VIDEO
**Description:** Video file is corrupted  
**Details:** Unable to read video data  
**Resolution:** Re-upload or repair video file

### NO_AUDIO_TRACK
**Description:** Video has no audio track  
**Details:** Audio analysis requires audio track  
**Resolution:** Add audio or skip audio analysis

## Quota and Billing Errors

### INSUFFICIENT_CREDITS
**Description:** Account lacks processing credits  
**Details:** Not enough credits for operation  
**Resolution:** Purchase more credits or upgrade plan

```json
{
  "error": "Insufficient processing credits",
  "code": "INSUFFICIENT_CREDITS", 
  "status": 402,
  "details": {
    "required_credits": 10,
    "available_credits": 3,
    "suggestion": "Purchase more credits or upgrade plan"
  }
}
```

### PLAN_LIMIT_EXCEEDED
**Description:** Operation exceeds plan limits  
**Details:** Feature not available in current plan  
**Resolution:** Upgrade to higher tier plan

### ACCOUNT_SUSPENDED
**Description:** Account has been suspended  
**Details:** Account suspended due to policy violation  
**Resolution:** Contact support for account review

## System Resource Errors

### QUEUE_FULL
**Description:** Processing queue at capacity  
**Details:** Too many jobs in processing queue  
**Resolution:** Wait for queue capacity or try later

```json
{
  "error": "Processing queue full",
  "code": "QUEUE_FULL",
  "status": 503,
  "details": {
    "queue_length": 100,
    "estimated_wait": "15 minutes",
    "suggestion": "Try again in 15 minutes"
  }
}
```

### SYSTEM_OVERLOAD
**Description:** System under heavy load  
**Details:** All processing capacity utilized  
**Resolution:** Retry later when load decreases

### GPU_UNAVAILABLE
**Description:** GPU processing unavailable  
**Details:** No GPU resources available  
**Resolution:** Wait for GPU availability

### STORAGE_FULL
**Description:** Storage capacity exceeded  
**Details:** Unable to store video or results  
**Resolution:** Contact support about storage

## Feedback System Errors

### INVALID_CLIP_ID
**Description:** Video clip ID not found  
**Details:** Clip ID doesn't exist in feedback system  
**Resolution:** Verify clip was processed successfully

### INVALID_RATING
**Description:** Rating value out of range  
**Details:** Rating must be between 1-10  
**Resolution:** Provide rating between 1 and 10

### TEMPLATE_NOT_FOUND
**Description:** Feedback template doesn't exist  
**Details:** Template name not in system  
**Resolution:** Use valid template name from /metrics/templates

### METRICS_VALIDATION_FAILED
**Description:** Metric values don't match template  
**Details:** Metric doesn't fit template constraints  
**Resolution:** Check template requirements

### IMPORT_JOB_FAILED
**Description:** Bulk import processing failed  
**Details:** Error processing bulk import data  
**Resolution:** Check data format and retry

### WEBHOOK_REGISTRATION_FAILED
**Description:** Unable to register webhook  
**Details:** Webhook endpoint unreachable or invalid  
**Resolution:** Verify webhook URL is accessible

### INSUFFICIENT_DATA
**Description:** Not enough data for analysis  
**Details:** Not enough performance data for trends  
**Resolution:** Submit more performance data over time

## Edge Function Errors

### FUNCTION_TIMEOUT
**Description:** Edge function execution timeout  
**Details:** Function exceeded maximum execution time  
**Resolution:** Optimize function code or contact support

### FUNCTION_ERROR
**Description:** Edge function runtime error  
**Details:** Error in function execution  
**Resolution:** Check function logs and code

### INVALID_FUNCTION_INPUT
**Description:** Function input format invalid  
**Details:** Input doesn't match function requirements  
**Resolution:** Check function documentation for input format

## Error Handling Best Practices

### 1. Exponential Backoff
```python
import time
import random

def make_request_with_backoff(request_func, max_retries=3):
    for attempt in range(max_retries):
        try:
            response = request_func()
            if response.status_code == 429:
                # Rate limited - wait and retry
                wait_time = (2 ** attempt) + random.uniform(0, 1)
                time.sleep(wait_time)
                continue
            return response
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
    return None
```

### 2. Error Code Handling
```javascript
function handleApiError(error) {
  switch(error.code) {
    case 'RATE_LIMIT_EXCEEDED':
      // Wait for reset time
      const resetTime = new Date(error.details.reset_at);
      const waitTime = resetTime - new Date();
      setTimeout(() => retryRequest(), waitTime);
      break;
      
    case 'VIDEO_TOO_LARGE':
      // Show compression suggestions
      showCompressionOptions();
      break;
      
    case 'INSUFFICIENT_CREDITS':
      // Show billing options
      showBillingModal();
      break;
      
    case 'PROCESSING_FAILED':
      // Log error and retry
      console.error('Processing failed:', error.details);
      retryAfterDelay(30000); // 30 second delay
      break;
      
    default:
      // Generic error handling
      showErrorMessage(error.error);
  }
}
```

### 3. Status Code Handling
```python
def handle_api_response(response):
    if response.status_code == 200:
        return response.json()
    elif response.status_code == 202:
        # Accepted - check status later
        job_id = response.json()['job_id']
        return poll_job_status(job_id)
    elif response.status_code == 400:
        # Bad request - fix and retry
        error = response.json()
        raise ValidationError(error['error'])
    elif response.status_code == 401:
        # Unauthorized - refresh token
        refresh_auth_token()
        return retry_request()
    elif response.status_code == 429:
        # Rate limited - exponential backoff
        retry_after = int(response.headers.get('Retry-After', 60))
        time.sleep(retry_after)
        return retry_request()
    elif response.status_code >= 500:
        # Server error - retry with backoff
        return retry_with_backoff()
    else:
        # Unknown error
        raise APIError(f"Unexpected status: {response.status_code}")
```

### 4. Monitoring and Alerting
```javascript
class APIErrorMonitor {
  constructor() {
    this.errorCounts = {};
    this.alertThresholds = {
      'RATE_LIMIT_EXCEEDED': 10,
      'PROCESSING_FAILED': 5,
      'INTERNAL_ERROR': 3
    };
  }

  recordError(errorCode) {
    this.errorCounts[errorCode] = (this.errorCounts[errorCode] || 0) + 1;
    
    if (this.errorCounts[errorCode] >= this.alertThresholds[errorCode]) {
      this.sendAlert(errorCode, this.errorCounts[errorCode]);
    }
  }

  sendAlert(errorCode, count) {
    console.warn(`Alert: ${errorCode} occurred ${count} times`);
    // Send to monitoring system
  }
}
```

## Troubleshooting Guide

### Common Issues and Solutions

1. **"Invalid authentication token"**
   - Check token expiration
   - Verify token format (Bearer prefix)
   - Regenerate token if needed

2. **"Video processing failed"**
   - Check video format and codec
   - Verify video isn't corrupted
   - Try with smaller file size

3. **"Rate limit exceeded"**
   - Implement exponential backoff
   - Check rate limit headers
   - Consider upgrading plan

4. **"Insufficient credits"**
   - Check account balance
   - Purchase more credits
   - Review usage patterns

5. **"Processing queue full"**
   - Retry during off-peak hours
   - Consider batch processing
   - Monitor queue status

## Support Channels

For error resolution help:

- **Documentation:** [https://docs.auriel.ai/error-codes](https://docs.auriel.ai/error-codes)
- **Status Page:** [https://status.auriel.ai](https://status.auriel.ai)
- **Support Email:** [api-support@auriel.ai](mailto:api-support@auriel.ai)
- **Discord Community:** [https://discord.gg/auriel-ai](https://discord.gg/auriel-ai)
- **GitHub Issues:** [https://github.com/auriel-ai/api-issues](https://github.com/auriel-ai/api-issues)

When reporting errors, include:
- Error code and message
- Request ID (from error response)
- Timestamp of error
- Steps to reproduce
- API endpoint used