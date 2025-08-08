# 🔧 Environment Variables Reference

Complete reference of all environment variables used in Auriel AI.

## 📋 Table of Contents

1. [Core Configuration](#core-configuration)
2. [Database Configuration](#database-configuration)
3. [Service Configuration](#service-configuration)
4. [AI Configuration](#ai-configuration)
5. [Security Configuration](#security-configuration)
6. [Performance Tuning](#performance-tuning)

## 🎯 Core Configuration

### System Settings

```env
# Environment mode
NODE_ENV=production              # Options: development, production, test
AURIEL_ENV=production           # Auriel-specific environment

# Application URLs
APP_URL=http://localhost:3000    # Frontend application URL
API_URL=http://localhost:8055    # API base URL
PUBLIC_URL=http://localhost:8055 # Public-facing URL

# Logging
LOG_LEVEL=info                   # Options: debug, info, warn, error
LOG_FORMAT=json                  # Options: json, pretty
LOG_FILE=/logs/auriel.log       # Log file location
```

## 🗄️ Database Configuration

### PostgreSQL

```env
# Primary Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=auriel_ai_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=${APP_SECRET}

# Connection Pool
POSTGRES_POOL_MIN=2
POSTGRES_POOL_MAX=10
POSTGRES_IDLE_TIMEOUT=10000

# SSL Configuration
POSTGRES_SSL=false               # Enable SSL connection
POSTGRES_SSL_REJECT_UNAUTHORIZED=false
```

### Redis

```env
# Redis Cache
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=AurielRedis2024
REDIS_DB=0
REDIS_KEY_PREFIX=auriel:

# Redis Configuration
REDIS_MAX_RETRIES=3
REDIS_RETRY_DELAY=1000
REDIS_CONNECT_TIMEOUT=10000
```

## 🔌 Service Configuration

### Directus CMS

```env
# Directus Core
DIRECTUS_HOST=0.0.0.0
DIRECTUS_PORT=8055
DIRECTUS_PUBLIC_URL=http://localhost:8055

# Directus Database (uses same as main)
DB_CLIENT=pg
DB_HOST=auriel-postgres
DB_PORT=5432
DB_DATABASE=auriel_ai_db
DB_USER=postgres
DB_PASSWORD=${APP_SECRET}

# Directus Admin
DIRECTUS_ADMIN_EMAIL=${LEGACY_ADMIN_EMAIL}
DIRECTUS_ADMIN_PASSWORD=${LEGACY_ADMIN_PASSWORD}

# Directus Security
KEY=your-random-key-here         # Generate with: openssl rand -hex 32
SECRET=your-random-secret-here   # Generate with: openssl rand -hex 32

# Directus Features
DIRECTUS_CORS_ENABLED=true
DIRECTUS_CORS_ORIGIN=http://localhost:3000,http://localhost:8055
DIRECTUS_RATE_LIMIT_ENABLED=true
DIRECTUS_CACHE_ENABLED=true
```

### Supabase

```env
# Supabase Project
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-key

# Supabase Storage
SUPABASE_STORAGE_URL=https://your-project.supabase.co/storage/v1
STORAGE_BUCKET_VIDEOS=videos
STORAGE_BUCKET_CLIPS=clips
STORAGE_BUCKET_THUMBNAILS=thumbnails

# Supabase Auth
SUPABASE_JWT_SECRET=your-jwt-secret
SUPABASE_AUTH_SITE_URL=http://localhost:3000
```

### MCP Server

```env
# MCP Configuration
MCP_HOST=localhost
MCP_PORT=3001
MCP_LOG_LEVEL=info
MCP_MAX_TOOLS=50
MCP_TIMEOUT=30000

# MCP Security
MCP_API_KEY=your-mcp-api-key
MCP_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8055
```

## 🤖 AI Configuration

### OpenAI

```env
# OpenAI API
OPENAI_API_KEY=your-openai-api-key
OPENAI_ORGANIZATION=your-org-id
OPENAI_MODEL=gpt-4
OPENAI_MAX_TOKENS=2000
OPENAI_TEMPERATURE=0.7
```

### Hugging Face

```env
# Hugging Face
HUGGINGFACE_API_KEY=your-hf-api-key
HUGGINGFACE_CACHE_DIR=~/.cache/huggingface
TRANSFORMERS_CACHE=~/.cache/transformers
```

### AI Processing

```env
# AI System Settings
AI_PROCESSING_ENABLED=true
AI_MAX_WORKERS=4
AI_BATCH_SIZE=32
AI_CONFIDENCE_THRESHOLD=0.75

# GPU Configuration
CUDA_VISIBLE_DEVICES=0           # GPU device IDs
USE_GPU=true                     # Enable GPU acceleration
GPU_MEMORY_LIMIT=8192           # Memory limit in MB

# Model Settings
MODEL_CACHE_DIR=/models
MODEL_DOWNLOAD_TIMEOUT=3600
```

## 🔐 Security Configuration

### Authentication

```env
# JWT Configuration
JWT_SECRET=your-jwt-secret       # Generate securely
JWT_EXPIRES_IN=7d
JWT_REFRESH_EXPIRES_IN=30d

# Session Management
SESSION_SECRET=your-session-secret
SESSION_DURATION=86400           # 24 hours in seconds
SESSION_SECURE_COOKIE=true       # HTTPS only
```

### API Security

```env
# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_WINDOW_MS=900000      # 15 minutes
RATE_LIMIT_MAX_REQUESTS=100

# CORS
CORS_ENABLED=true
CORS_ORIGIN=*                    # Restrict in production
CORS_CREDENTIALS=true

# API Keys
API_KEY_HEADER=X-API-Key
API_KEY_REQUIRED=true
```

### Encryption

```env
# Data Encryption
ENCRYPTION_KEY=your-encryption-key
ENCRYPTION_ALGORITHM=aes-256-gcm

# File Encryption
ENCRYPT_UPLOADS=true
ENCRYPT_EXPORTS=true
```

## ⚡ Performance Tuning

### Video Processing

```env
# FFmpeg Settings
FFMPEG_THREADS=0                 # 0 = auto-detect
FFMPEG_PRESET=medium             # ultrafast, fast, medium, slow, veryslow
FFMPEG_CRF=23                    # 0-51, lower = better quality
FFMPEG_VIDEO_BITRATE=2000k
FFMPEG_AUDIO_BITRATE=128k

# Processing Limits
MAX_VIDEO_SIZE_MB=1000
MAX_VIDEO_DURATION_SECONDS=3600
MAX_CONCURRENT_JOBS=3
```

### Caching

```env
# Cache Configuration
CACHE_ENABLED=true
CACHE_TTL_SECONDS=3600
CACHE_MAX_SIZE_MB=1000

# Redis Cache Settings
REDIS_CACHE_TTL=3600
REDIS_CACHE_MAX_KEYS=10000
```

### Queue Settings

```env
# Job Queue
QUEUE_CONCURRENCY=5
QUEUE_MAX_RETRIES=3
QUEUE_RETRY_DELAY=5000
QUEUE_TIMEOUT=300000             # 5 minutes

# Priority Levels
QUEUE_HIGH_PRIORITY_CONCURRENCY=3
QUEUE_LOW_PRIORITY_CONCURRENCY=2
```

## 📝 Example .env File

```env
# Auriel AI Environment Configuration
# Copy this to .env and update values

# === Core Configuration ===
NODE_ENV=production
APP_URL=http://localhost:3000
API_URL=http://localhost:8055

# === Database Configuration ===
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=auriel_ai_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=${APP_SECRET}

REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=AurielRedis2024

# === Directus Configuration ===
DIRECTUS_PORT=8055
DIRECTUS_ADMIN_EMAIL=admin@example.com
DIRECTUS_ADMIN_PASSWORD=SecurePassword123!
KEY=random-32-char-key-here
SECRET=random-32-char-secret-here

# === AI Configuration ===
OPENAI_API_KEY=sk-...
AI_PROCESSING_ENABLED=true
USE_GPU=true

# === Security ===
JWT_SECRET=your-secure-jwt-secret
SESSION_SECRET=your-secure-session-secret

# === Performance ===
FFMPEG_PRESET=medium
FFMPEG_CRF=23
MAX_CONCURRENT_JOBS=3
CACHE_ENABLED=true
```

## 🔄 Environment Variable Loading

### Priority Order
1. System environment variables
2. `.env.local` file
3. `.env` file
4. Default values in code

### Development vs Production
- Development: `.env.development`
- Production: `.env.production`
- Test: `.env.test`

### Docker Compose
Variables in `docker-compose.yml` override `.env` file:
```yaml
environment:
  - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-DefaultPassword}
```

## 🚨 Security Best Practices

1. **Never commit `.env` files** to version control
2. **Use strong, unique values** for all secrets
3. **Rotate keys regularly** in production
4. **Limit API key scope** to minimum required
5. **Use environment-specific** configurations
6. **Encrypt sensitive values** when possible

## 🛠️ Generating Secure Values

```bash
# Generate random key (32 characters)
openssl rand -hex 32

# Generate random password
openssl rand -base64 32

# Generate UUID
python -c "import uuid; print(uuid.uuid4())"

# Generate JWT secret
node -e "console.log(require('crypto').randomBytes(64).toString('hex'))"
```

---

**Important**: Always use `.env.example` as a template and never expose real credentials in documentation or code.