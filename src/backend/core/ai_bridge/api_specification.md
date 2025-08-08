# AI Bridge API Specification

## Overview
The AI Bridge API provides standardized communication between Supabase Edge Functions and Python AI models. It supports HTTP and WebSocket protocols for real-time processing.

## Base URL
- **HTTP**: `http://localhost:8000/ai-bridge`
- **WebSocket**: `ws://localhost:8000/ai-bridge/ws`

## Authentication
All requests require authentication via Bearer token:
```
Authorization: Bearer <AI_BRIDGE_TOKEN>
```

## HTTP Endpoints

### 1. Health Check
**GET** `/health`

Check the health status of the AI Bridge service.

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "uptime_seconds": 3600,
  "active_models": 8,
  "available_models": ["production_ai_processor", "viral_intelligence_engine"],
  "system_resources": {
    "cpu_usage": 45.2,
    "memory_usage": 62.1,
    "gpu_usage": 78.5
  }
}
```

### 2. Process AI Request
**POST** `/process`

Submit an AI processing request.

**Request Body:**
```json
{
  "request_id": "uuid-v4",
  "model_type": "production_ai_processor",
  "method": "process_video_comprehensive",
  "params": {
    "video_id": "video_123",
    "include_all_stages": true,
    "performance_tracking": true
  },
  "video_id": "video_123",
  "job_id": "job_456",
  "priority": 7,
  "timeout_ms": 300000,
  "metadata": {
    "source": "edge_function",
    "platform": "tiktok"
  }
}
```

**Response (Success):**
```json
{
  "request_id": "uuid-v4",
  "status": "success",
  "data": {
    "clips": [...],
    "video_intelligence": {...},
    "overall_scores": {...}
  },
  "processing_time_ms": 15420,
  "model_version": "v2.1.0",
  "confidence_score": 0.89,
  "metadata": {
    "ai_systems_used": 52,
    "processing_stages": 4
  },
  "completed_at": "2024-01-15T10:30:45.123Z"
}
```

**Response (Error):**
```json
{
  "request_id": "uuid-v4",
  "status": "error",
  "error": "Model unavailable",
  "error_code": "MODEL_UNAVAILABLE",
  "processing_time_ms": 150,
  "completed_at": "2024-01-15T10:30:45.123Z"
}
```

### 3. Job Status
**GET** `/status/{job_id}`

Get the status of a processing job.

**Response:**
```json
{
  "job_id": "job_456",
  "status": "processing",
  "progress": {
    "current_stage": "video_intelligence",
    "completed_stages": 2,
    "total_stages": 4,
    "percentage": 50
  },
  "estimated_completion": "2024-01-15T10:32:00.000Z",
  "started_at": "2024-01-15T10:30:00.000Z"
}
```

### 4. Available Models
**GET** `/models`

List available AI models and their capabilities.

**Response:**
```json
{
  "models": [
    {
      "type": "production_ai_processor",
      "name": "Production AI Processor",
      "version": "v2.1.0",
      "status": "available",
      "methods": ["process_video_comprehensive", "get_performance_report"],
      "capabilities": {
        "max_concurrent_jobs": 4,
        "avg_processing_time_ms": 15000,
        "supported_formats": ["mp4", "avi", "mov"],
        "gpu_required": true
      }
    }
  ]
}
```

### 5. System Metrics
**GET** `/metrics`

Get system performance metrics.

**Response:**
```json
{
  "system": {
    "cpu_usage": 45.2,
    "memory_usage": 62.1,
    "gpu_usage": 78.5,
    "active_jobs": 3,
    "queued_jobs": 7
  },
  "models": {
    "production_ai_processor": {
      "total_requests": 1247,
      "successful_requests": 1198,
      "avg_processing_time_ms": 14892,
      "current_load": 0.75
    }
  },
  "performance": {
    "requests_per_minute": 12.5,
    "error_rate": 0.039,
    "uptime_percentage": 99.87
  }
}
```

## WebSocket Protocol

### Connection
Connect to: `ws://localhost:8000/ai-bridge/ws`

### Authentication
Send authentication message immediately after connection:
```json
{
  "type": "auth",
  "token": "your-bearer-token"
}
```

### Events

#### Job Started
```json
{
  "type": "job_started",
  "job_id": "job_456",
  "request_id": "uuid-v4",
  "model_type": "production_ai_processor",
  "estimated_duration_ms": 15000,
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

#### Job Progress
```json
{
  "type": "job_progress",
  "job_id": "job_456",
  "progress": {
    "current_stage": "content_optimization", 
    "completed_stages": 2,
    "total_stages": 4,
    "percentage": 50,
    "stage_details": {
      "clips_processed": 3,
      "total_clips": 5
    }
  },
  "timestamp": "2024-01-15T10:31:00.000Z"
}
```

#### Job Completed
```json
{
  "type": "job_completed",
  "job_id": "job_456",
  "request_id": "uuid-v4",
  "result": {
    "status": "success",
    "data": {...},
    "processing_time_ms": 15420,
    "confidence_score": 0.89
  },
  "timestamp": "2024-01-15T10:31:30.000Z"
}
```

#### Job Failed
```json
{
  "type": "job_failed",
  "job_id": "job_456",
  "request_id": "uuid-v4",
  "error": "Processing timeout",
  "error_code": "TIMEOUT",
  "timestamp": "2024-01-15T10:35:00.000Z"
}
```

## Model-Specific Parameters

### Production AI Processor
**Method**: `process_video_comprehensive`

**Parameters:**
- `video_id` (string, required): Video identifier
- `include_all_stages` (boolean, default: true): Include all 4 processing stages
- `performance_tracking` (boolean, default: true): Track performance metrics
- `metadata` (object, optional): Additional video metadata

### Viral Intelligence Engine
**Method**: `predict_viral_success`

**Parameters:**
- `video_id` (string, required): Video identifier
- `analysis_types` (array, default: ['visual', 'audio']): Types of analysis to perform
- `include_patterns` (boolean, default: true): Include viral patterns
- `platform_analysis` (array, default: ['tiktok', 'youtube', 'instagram']): Target platforms

### Pattern Recognizer
**Method**: `recognize_patterns`

**Parameters:**
- `video_id` (string, required): Video identifier
- `pattern_types` (array, default: ['visual', 'audio', 'emotional']): Pattern types to detect
- `confidence_threshold` (float, default: 0.6): Minimum confidence threshold
- `include_similarity_matching` (boolean, default: true): Enable similarity matching

### Audio Intelligence System
**Method**: `analyze_comprehensive`

**Parameters:**
- `video_id` (string, required): Video identifier
- `include_trends` (boolean, default: true): Include trend analysis
- `include_sync_analysis` (boolean, default: true): Include audio-visual sync
- `enable_voice_patterns` (boolean, default: true): Analyze voice patterns

## Error Handling

### Error Codes
- `VALIDATION_ERROR`: Request validation failed
- `MODEL_UNAVAILABLE`: Requested AI model is unavailable
- `TIMEOUT`: Request timed out
- `INSUFFICIENT_RESOURCES`: Not enough system resources
- `PROCESSING_ERROR`: Error during AI processing
- `INVALID_PARAMETERS`: Invalid method parameters
- `AUTHENTICATION_ERROR`: Authentication failed
- `RATE_LIMIT_EXCEEDED`: Rate limit exceeded

### HTTP Status Codes
- `200`: Success
- `202`: Processing (async request accepted)
- `400`: Bad Request (validation error)
- `401`: Unauthorized
- `408`: Request Timeout
- `429`: Too Many Requests
- `500`: Internal Server Error
- `503`: Service Unavailable (model unavailable)

## Rate Limiting
- **Default**: 60 requests per minute per API key
- **Burst**: Up to 10 requests per second
- **Heavy Processing**: 5 concurrent jobs per API key

## Timeouts
- **Default**: 2 minutes (120,000ms)
- **Maximum**: 10 minutes (600,000ms)
- **Heavy Processing**: 5 minutes (300,000ms)

## Retry Policy
- **Automatic Retries**: 3 attempts with exponential backoff
- **Backoff**: 1s, 2s, 4s delays
- **Retry Conditions**: Network errors, temporary model unavailability, rate limits

## Monitoring and Logging
All requests are logged with:
- Request/response details
- Processing times
- Error rates
- Model performance metrics
- Resource utilization

## Security
- TLS 1.2+ required for production
- API key authentication
- Request signing for sensitive operations
- IP whitelisting support
- Rate limiting and DDoS protection