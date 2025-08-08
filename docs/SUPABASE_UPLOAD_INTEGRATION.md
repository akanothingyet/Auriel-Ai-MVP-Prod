# Supabase Video Upload Integration

## Overview

The Auriel AI platform now includes seamless integration with Supabase Storage for video uploads. This integration provides:

- **Secure JWT Authentication**: Uses Supabase auth tokens for secure uploads
- **Large File Support**: Handles videos up to 10GB
- **Direct & Chunked Uploads**: Support for both simple and chunked upload methods
- **CORS Configuration**: Properly configured for cross-origin requests
- **Automatic Processing**: Triggers video processing pipeline after upload

## Architecture

### Storage Configuration

The Supabase storage is configured with three buckets (as defined in `supabase/config.toml`):

1. **videos**: Main bucket for video uploads (private, 10GB limit)
2. **thumbnails**: Generated thumbnails (public, 50MB limit)
3. **clips**: Processed video clips (private, 5GB limit)

### API Endpoints

The integration adds the following endpoints to the API:

```
POST   /api/v1/storage/upload/init      - Initialize upload session
POST   /api/v1/storage/upload/direct    - Direct file upload
GET    /api/v1/storage/upload/status/{id} - Get upload status
POST   /api/v1/storage/upload/complete/{id} - Complete upload
DELETE /api/v1/storage/upload/{id}      - Cancel upload
```

## Authentication

### Using Supabase JWT Token

The upload endpoints accept JWT tokens from Supabase auth:

```python
headers = {
    "Authorization": "Bearer <supabase_jwt_token>"
}
```

### Test User Credentials

For development, use the test user:
- Email: `test@example.com`
- Password: `testpassword123`

## Usage Examples

### 1. Direct Upload (Small Files)

```python
import httpx

async def upload_video(file_path: str, jwt_token: str):
    with open(file_path, "rb") as f:
        files = {"file": (file_path, f, "video/mp4")}
        headers = {"Authorization": f"Bearer {jwt_token}"}
        
        response = await httpx.post(
            "http://localhost:8000/api/v1/storage/upload/direct",
            files=files,
            headers=headers
        )
        
        return response.json()
```

### 2. Initialize Upload Session (Large Files)

```python
async def init_upload(filename: str, file_size: int, jwt_token: str):
    response = await httpx.post(
        "http://localhost:8000/api/v1/storage/upload/init",
        json={
            "filename": filename,
            "file_size": file_size,
            "content_type": "video/mp4"
        },
        headers={"Authorization": f"Bearer {jwt_token}"}
    )
    
    return response.json()
```

### 3. Using the Client Library

```python
from examples.supabase_upload_client import SupabaseUploadClient

client = SupabaseUploadClient(jwt_token="your_jwt_token")
result = await client.direct_upload("video.mp4")
```

## CORS Configuration

The API is configured to accept requests from:

- `http://localhost:3000` - Frontend development server
- `http://localhost:54321` - Supabase Studio
- `http://localhost:5173` - Vite development server
- Additional origins can be configured in `src/api/main.py`

## Storage URLs

After successful upload, you'll receive:

1. **Storage Path**: Internal path in Supabase storage
2. **Public URL**: Direct access URL (if bucket is public)
3. **Signed URL**: Temporary access URL with expiration

Example response:
```json
{
    "success": true,
    "upload_id": "upload_a1b2c3d4e5f6",
    "storage_path": "uploads/20240115_120000_upload_a1b2c3d4e5f6_video.mp4",
    "public_url": "http://localhost:54321/storage/v1/object/public/videos/uploads/...",
    "file_size": 52428800
}
```

## Integration with Video Processing

After successful upload, the system automatically:

1. Creates a processing job
2. Downloads the video from Supabase storage
3. Runs the AI video processing pipeline
4. Stores processed clips back to Supabase

## Error Handling

The integration handles common errors:

- **413**: File size exceeds limit (10GB)
- **400**: Invalid content type or missing parameters
- **401**: Missing or invalid authentication
- **500**: Server or storage errors

## Environment Variables

Configure these in your `.env` file:

```env
# Supabase Configuration
SUPABASE_URL=http://localhost:54321
SUPABASE_ANON_KEY=your_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_service_key

# API Configuration  
API_PORT=8000
DEBUG=true
```

## Testing

1. **Start Supabase services**:
   ```bash
   cd supabase
   docker-compose up -d
   ```

2. **Run the API server**:
   ```bash
   python src/api/main.py
   ```

3. **Test with client**:
   ```bash
   python examples/supabase_upload_client.py
   ```

## Security Considerations

1. **JWT Validation**: All uploads require valid JWT tokens
2. **File Type Validation**: Only video MIME types are accepted
3. **Size Limits**: 10GB maximum file size enforced
4. **Secure Paths**: Filenames are sanitized before storage
5. **CORS Protection**: Strict origin validation

## Future Enhancements

- [ ] Resumable uploads using TUS protocol
- [ ] Video thumbnail generation on upload
- [ ] Webhook notifications for upload events
- [ ] S3-compatible multipart upload support
- [ ] Upload progress websocket updates