# API Authentication Guide

## Overview

The Auriel AI API uses Bearer token authentication to secure all endpoints. This guide covers how to obtain, use, and manage your API credentials.

## Authentication Methods

### Bearer Token Authentication

All API requests must include a valid Bearer token in the Authorization header:

```bash
Authorization: Bearer YOUR_API_TOKEN
```

### Getting Your API Token

#### Via Dashboard

1. Log in to your Auriel AI account at https://app.auriel.ai
2. Navigate to **Settings** → **API Keys**
3. Click **"Generate New Key"**
4. Provide a descriptive name for the key (e.g., "Production App", "Development Testing")
5. Select the appropriate permissions scope
6. Click **"Create Key"**
7. **Important**: Copy your key immediately - it won't be shown again

#### Via API (Programmatic)

```bash
curl -X POST https://api.auriel.ai/v1/auth/tokens \
  -H "Content-Type: application/json" \
  -d '{
    "email": "your-email@example.com",
    "password": "your-password",
    "key_name": "My Application",
    "scopes": ["video:read", "video:write", "clips:read"]
  }'
```

Response:
```json
{
  "success": true,
  "data": {
    "api_key": "ak_live_a1b2c3d4e5f6g7h8i9j0",
    "key_id": "key_123456",
    "name": "My Application",
    "scopes": ["video:read", "video:write", "clips:read"],
    "created_at": "2024-01-27T12:00:00Z",
    "expires_at": null
  }
}
```

## API Key Format

Auriel AI API keys follow a specific format:
- **Production**: `ak_live_[32-character-string]`
- **Test/Sandbox**: `ak_test_[32-character-string]`

## Permission Scopes

API keys can be limited to specific scopes for security:

| Scope | Description | Endpoints |
|-------|-------------|-----------|
| `video:read` | Read video data and status | GET /video/*, GET /clips/* |
| `video:write` | Upload and process videos | POST /video/*, DELETE /video/* |
| `clips:read` | Read clip analysis results | GET /clips/* |
| `clips:write` | Create clip analyses | POST /clips/* |
| `feedback:read` | Read feedback data | GET /feedback/* |
| `feedback:write` | Submit feedback | POST /feedback/* |
| `admin` | Full access to all endpoints | All endpoints |

## Using Authentication

### cURL Example

```bash
curl -X GET https://api.auriel.ai/v1/video/system/status \
  -H "Authorization: Bearer ak_live_a1b2c3d4e5f6g7h8i9j0"
```

### Python Example

```python
import requests

API_KEY = "ak_live_a1b2c3d4e5f6g7h8i9j0"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

response = requests.get(
    "https://api.auriel.ai/v1/video/system/status",
    headers=headers
)

print(response.json())
```

### JavaScript Example

```javascript
const API_KEY = 'ak_live_a1b2c3d4e5f6g7h8i9j0';

fetch('https://api.auriel.ai/v1/video/system/status', {
  headers: {
    'Authorization': `Bearer ${API_KEY}`,
    'Content-Type': 'application/json'
  }
})
.then(response => response.json())
.then(data => console.log(data));
```

### SDK Authentication

#### Python SDK
```python
from auriel_ai import AurielClient

client = AurielClient(api_key="ak_live_a1b2c3d4e5f6g7h8i9j0")
```

#### Node.js SDK
```javascript
const { AurielClient } = require('@auriel-ai/sdk');

const client = new AurielClient({
  apiKey: 'ak_live_a1b2c3d4e5f6g7h8i9j0'
});
```

## API Key Management

### List Your API Keys

```bash
curl -X GET https://api.auriel.ai/v1/auth/tokens \
  -H "Authorization: Bearer YOUR_MANAGEMENT_TOKEN"
```

Response:
```json
{
  "success": true,
  "data": {
    "keys": [
      {
        "key_id": "key_123456",
        "name": "Production App",
        "last_used": "2024-01-27T11:30:00Z",
        "created_at": "2024-01-15T10:00:00Z",
        "scopes": ["video:read", "video:write"],
        "status": "active"
      },
      {
        "key_id": "key_789012",
        "name": "Development",
        "last_used": "2024-01-26T15:45:00Z",
        "created_at": "2024-01-10T09:00:00Z",
        "scopes": ["video:read"],
        "status": "active"
      }
    ]
  }
}
```

### Revoke an API Key

```bash
curl -X DELETE https://api.auriel.ai/v1/auth/tokens/key_123456 \
  -H "Authorization: Bearer YOUR_MANAGEMENT_TOKEN"
```

Response:
```json
{
  "success": true,
  "message": "API key revoked successfully"
}
```

### Rotate API Keys

```bash
curl -X POST https://api.auriel.ai/v1/auth/tokens/key_123456/rotate \
  -H "Authorization: Bearer YOUR_MANAGEMENT_TOKEN"
```

Response:
```json
{
  "success": true,
  "data": {
    "old_key_id": "key_123456",
    "new_key_id": "key_345678",
    "new_api_key": "ak_live_n3w4p1k3y5tr1ng",
    "rotation_grace_period_hours": 24
  }
}
```

## Security Best Practices

### 1. Environment Variables

Never hardcode API keys in your source code. Use environment variables:

```bash
# .env file
AURIEL_API_KEY=ak_live_a1b2c3d4e5f6g7h8i9j0
```

```python
import os
from auriel_ai import AurielClient

api_key = os.getenv('AURIEL_API_KEY')
client = AurielClient(api_key=api_key)
```

### 2. Key Rotation

Rotate your API keys regularly:
- Production keys: Every 90 days
- Development keys: Every 30 days
- Immediately if compromised

### 3. Scope Limitation

Use the principle of least privilege:
- Create separate keys for different applications
- Limit each key to only required scopes
- Use read-only keys where possible

### 4. IP Whitelisting

For production environments, enable IP whitelisting:

```bash
curl -X PUT https://api.auriel.ai/v1/auth/tokens/key_123456/whitelist \
  -H "Authorization: Bearer YOUR_MANAGEMENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "ip_addresses": ["203.0.113.0/24", "198.51.100.14"]
  }'
```

### 5. Request Signing (Advanced)

For additional security, enable request signing:

```python
import hmac
import hashlib
import time

def sign_request(method, path, body, secret):
    timestamp = str(int(time.time()))
    message = f"{method}\n{path}\n{timestamp}\n{body}"
    signature = hmac.new(
        secret.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return {
        'X-Auriel-Timestamp': timestamp,
        'X-Auriel-Signature': signature
    }
```

## OAuth 2.0 (Enterprise)

Enterprise customers can use OAuth 2.0 for user-level authentication:

### Authorization Code Flow

1. **Redirect user to authorization URL:**
```
https://auth.auriel.ai/oauth/authorize?
  client_id=YOUR_CLIENT_ID&
  redirect_uri=YOUR_REDIRECT_URI&
  response_type=code&
  scope=video:read+video:write&
  state=RANDOM_STATE
```

2. **Exchange authorization code for access token:**
```bash
curl -X POST https://auth.auriel.ai/oauth/token \
  -d "grant_type=authorization_code" \
  -d "code=AUTHORIZATION_CODE" \
  -d "client_id=YOUR_CLIENT_ID" \
  -d "client_secret=YOUR_CLIENT_SECRET" \
  -d "redirect_uri=YOUR_REDIRECT_URI"
```

3. **Use access token in API requests:**
```bash
curl -X GET https://api.auriel.ai/v1/video/jobs/active \
  -H "Authorization: Bearer ACCESS_TOKEN"
```

## Error Responses

### Invalid or Missing Token

```json
{
  "error": "Authentication required",
  "code": "AUTH_REQUIRED",
  "details": {
    "message": "Missing or invalid Authorization header"
  }
}
```

### Expired Token

```json
{
  "error": "Token expired",
  "code": "TOKEN_EXPIRED",
  "details": {
    "expired_at": "2024-01-27T12:00:00Z"
  }
}
```

### Insufficient Permissions

```json
{
  "error": "Insufficient permissions",
  "code": "FORBIDDEN",
  "details": {
    "required_scope": "video:write",
    "token_scopes": ["video:read"]
  }
}
```

## Token Validation Endpoint

Validate your token and check its permissions:

```bash
curl -X GET https://api.auriel.ai/v1/auth/validate \
  -H "Authorization: Bearer YOUR_API_TOKEN"
```

Response:
```json
{
  "success": true,
  "data": {
    "valid": true,
    "key_id": "key_123456",
    "scopes": ["video:read", "video:write", "clips:read"],
    "rate_limit": {
      "limit": 1000,
      "remaining": 942,
      "reset_at": "2024-01-27T13:00:00Z"
    },
    "expires_at": null
  }
}
```

## Webhook Authentication

For webhook endpoints, use webhook signatures:

```python
import hmac
import hashlib

def verify_webhook(payload, signature, secret):
    expected = hmac.new(
        secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(expected, signature)

# In your webhook handler
signature = request.headers.get('X-Auriel-Signature')
if not verify_webhook(request.body, signature, WEBHOOK_SECRET):
    return {"error": "Invalid signature"}, 401
```

## Multi-Factor Authentication (MFA)

For enhanced security, enable MFA on your account:

1. **Enable MFA in dashboard**
2. **Generate app-specific tokens for API access**
3. **Use these tokens instead of your main credentials**

## Troubleshooting

### Common Issues

1. **"Invalid API Key"**
   - Check for typos in your key
   - Ensure you're using the correct environment (live vs test)
   - Verify the key hasn't been revoked

2. **"Insufficient Permissions"**
   - Check your key's scopes
   - Request additional permissions if needed

3. **"Rate Limit Exceeded"**
   - Check your plan's limits
   - Implement exponential backoff
   - Consider upgrading your plan

### Debug Headers

Include these headers for debugging:
```bash
X-Auriel-Debug: true
X-Auriel-Trace-ID: your-trace-id
```

## Support

For authentication issues:
- Email: api-support@auriel.ai
- Documentation: https://docs.auriel.ai/authentication
- Status Page: https://status.auriel.ai