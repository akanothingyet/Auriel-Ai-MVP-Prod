# WebSocket API Documentation

## Overview

The Auriel AI WebSocket API provides real-time updates for video processing operations. It uses Socket.IO for better browser compatibility, automatic reconnection, and room-based event routing.

## Connection

### WebSocket Endpoint
- **URL**: `ws://localhost:8001/ws` (or configured port)
- **Protocol**: Socket.IO (with WebSocket transport preferred)

### Authentication
All connections must include a valid JWT token in the auth parameter:

```javascript
const socket = io('http://localhost:8001', {
  auth: {
    token: 'your-jwt-token-here'
  }
});
```

## Events

### Client -> Server Events

#### `subscribe_video_progress`
Subscribe to progress updates for a specific video processing job.

**Request:**
```json
{
  "video_id": "uuid-of-video"
}
```

**Response:**
```json
{
  "success": true,
  "video_id": "uuid-of-video",
  "message": "Subscribed to video progress updates"
}
```

#### `unsubscribe_video_progress`
Unsubscribe from video progress updates.

**Request:**
```json
{
  "video_id": "uuid-of-video"
}
```

#### `join_room`
Join a specific room for targeted updates.

**Request:**
```json
{
  "room": "video:uuid" // or "user:user-id"
}
```

#### `leave_room`
Leave a specific room.

**Request:**
```json
{
  "room": "room-name"
}
```

#### `get_active_jobs`
Get list of active video processing jobs for the authenticated user.

**Request:**
```json
{}
```

**Response:**
```json
{
  "success": true,
  "jobs": [
    {
      "video_id": "uuid",
      "status": "processing",
      "progress_percent": 45.5
    }
  ],
  "count": 1
}
```

#### `cancel_processing`
Cancel an active video processing job.

**Request:**
```json
{
  "video_id": "uuid-of-video"
}
```

#### `batch_operation`
Execute batch operations on multiple videos/clips.

**Request:**
```json
{
  "operation": "export", // or "delete", "process"
  "items": ["id1", "id2", "id3"],
  "options": {}
}
```

#### `ping`
Keep-alive ping.

**Request:** None

**Response:** `pong` event with timestamp

### Server -> Client Events

#### `connected`
Emitted when successfully connected to the server.

**Data:**
```json
{
  "message": "Connected to WebSocket server",
  "user_id": "user-id",
  "session_id": "socket-session-id"
}
```

#### `video_progress`
Real-time video processing progress updates.

**Data:**
```json
{
  "video_id": "uuid",
  "status": "processing", // queued, analyzing, processing, generating_clips, completed, failed
  "progress_percent": 65.5,
  "current_step": "Generating clips in parallel",
  "estimated_time_remaining": 120.5, // seconds
  "processing_time": 180.2, // seconds elapsed
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### `video_completed`
Emitted when video processing completes successfully.

**Data:**
```json
{
  "video_id": "uuid",
  "result": {
    "id": "uuid",
    "status": "completed",
    "clips_generated": 5,
    "processing_time": 240.5,
    "analysis": {
      "viral_score": 0.85,
      "quality_score": 0.9
    }
  }
}
```

#### `clip_ready`
Emitted when an individual clip is ready.

**Data:**
```json
{
  "video_id": "uuid",
  "clip": {
    "id": "clip-uuid",
    "duration": 30.5,
    "viral_score": 0.9,
    "output_path": "/path/to/clip.mp4"
  }
}
```

#### `error`
Error notifications.

**Data:**
```json
{
  "video_id": "uuid",
  "error": "Error message",
  "details": {}
}
```

#### `batch_progress`
Progress updates for batch operations.

**Data:**
```json
{
  "batch_id": "batch-uuid",
  "progress": 3,
  "total": 10,
  "percent": 30.0,
  "current_item": "video-id-3"
}
```

## Room System

The WebSocket server uses a room-based system for targeted messaging:

- **User Rooms**: `user:{user_id}` - Personal notifications for a user
- **Video Rooms**: `video:{video_id}` - Updates for a specific video processing job
- **System Rooms**: For admin/system-wide broadcasts

## Error Handling

### Connection Errors
- Invalid JWT token: Connection rejected with authentication error
- Network issues: Socket.IO automatically handles reconnection

### Event Errors
All event responses include success status and error messages when applicable:

```json
{
  "error": "Descriptive error message"
}
```

## Example Usage

### JavaScript/Browser Client

```javascript
// Connect with authentication
const socket = io('http://localhost:8001', {
  auth: {
    token: localStorage.getItem('jwt_token')
  },
  transports: ['websocket', 'polling']
});

// Connection handlers
socket.on('connect', () => {
  console.log('Connected to WebSocket server');
});

socket.on('disconnect', (reason) => {
  console.log('Disconnected:', reason);
});

// Subscribe to video progress
socket.emit('subscribe_video_progress', { video_id: 'video-uuid' }, (response) => {
  if (response.success) {
    console.log('Subscribed to video updates');
  }
});

// Listen for progress updates
socket.on('video_progress', (data) => {
  console.log(`Progress: ${data.progress_percent}% - ${data.current_step}`);
  updateProgressBar(data.progress_percent);
});

// Handle completion
socket.on('video_completed', (data) => {
  console.log('Video processing completed!', data.result);
  displayResults(data.result);
});
```

### Python Client

See `examples/websocket_client.py` for a complete Python client implementation.

## Performance Considerations

1. **Connection Pooling**: The server uses Redis pub/sub for multi-server deployments
2. **Rate Limiting**: Connections are subject to the same rate limits as REST API
3. **Message Size**: Large payloads (>1MB) should be avoided; use REST API for file transfers
4. **Heartbeat**: Send periodic pings to maintain connection (every 30 seconds recommended)

## Security

1. **Authentication Required**: All connections must provide valid JWT tokens
2. **Room Access Control**: Users can only join rooms they have permission to access
3. **Input Validation**: All incoming data is validated
4. **SSL/TLS**: Use WSS in production for encrypted connections

## Troubleshooting

### Connection Issues
- Verify JWT token is valid and not expired
- Check firewall/proxy settings for WebSocket support
- Ensure correct port and protocol (ws:// vs wss://)

### Missing Events
- Confirm subscription to correct room/video
- Check network connectivity
- Verify event names match documentation

### Performance Issues
- Reduce frequency of updates if needed
- Use batch operations for multiple items
- Monitor Redis connection if using multi-server setup