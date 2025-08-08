# Legacy macOS Setup - Moved

This file has been consolidated into the unified setup guide.

## New Location
Please use: `/docs/01-getting-started/unified-setup-guide.md`

## Archive Location
Original content moved to: `/docs/archive/legacy/macos-setup.md`

---

# Original Content (DEPRECATED)

# Auriel AI Environment Variables Documentation

## Overview
This document contains the complete environment variable configuration for the Auriel AI platform, including MCP Server, Supabase, Docker, and all related services.

## Environment Files

### `.env.auriel-ai` - MCP Server Configuration
Primary configuration for the Auriel AI MCP (Model Control Protocol) Server.

```env
# PostgreSQL Database Configuration (Primary)
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=auriel_ai_db
POSTGRES_USER=hudsonmolthan
POSTGRES_PASSWORD=${DB_PASSWORD}

# Supabase Configuration (Cloud instance)
SUPABASE_URL=https://ryaslcbcnlufyrrszusg.supabase.co/
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# AI Processing Configuration
AI_SYSTEM_VERSION=1.0
PROCESSING_TIMEOUT=300
MAX_CONCURRENT_JOBS=5

# Security Configuration
SECURITY_LEVEL=standard
ENABLE_FILE_VALIDATION=true
MAX_FILE_SIZE_MB=1000

# Logging Configuration
LOG_LEVEL=info
DEBUG_MODE=false

# Directus Configuration
DIRECTUS_URL=http://localhost:8055/
DIRECTUS_TOKEN=${JWT_SECRET}
```

### `.env.supabase` - Supabase Self-hosted Configuration
Configuration for self-hosted Supabase instance used for testing and development.

```env
# Database Configuration
POSTGRES_PASSWORD=auriel_postgres_secure_test_password

# JWT Configuration
JWT_SECRET=super-secret-jwt-token-with-at-least-32-characters-long-for-auriel-ai-testing

# Supabase API Keys
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Admin Configuration
ADMIN_EMAIL=admin@aurielai.test

# Application URLs
SUPABASE_URL=https://ryaslcbcnlufyrrszusg.supabase.co/
SUPABASE_PUBLIC_URL=https://ryaslcbcnlufyrrszusg.supabase.co/

# Storage Configuration
STORAGE_BACKEND=file
FILE_SIZE_LIMIT=5368709120  # 5GB

# Security Configuration
GOTRUE_DISABLE_SIGNUP=false
GOTRUE_SITE_URL=http://localhost:3000/
GOTRUE_URI_ALLOW_LIST=""

# Development flags
NEXT_PUBLIC_ENABLE_LOGS=true
```

### `.env.docker` - Docker Infrastructure Configuration
Complete configuration for Docker-based deployment including all services.

```env
# Environment
ENVIRONMENT=local

# PostgreSQL Configuration
POSTGRES_PASSWORD=${APP_SECRET}
POSTGRES_DB=auriel_ai_db
POSTGRES_USER=postgres

# Redis Configuration
REDIS_PASSWORD=AurielRedis2024

# Directus Configuration
DIRECTUS_KEY=${JWT_SECRET}
DIRECTUS_SECRET=${JWT_SECRET}
DIRECTUS_TOKEN=${JWT_SECRET}
ADMIN_EMAIL=${LEGACY_ADMIN_EMAIL}
ADMIN_PASSWORD=${LEGACY_ADMIN_PASSWORD}

# Auriel AI Video Processing Parameters
AURIEL_VIDEO_QUALITY=80
AURIEL_VIDEO_FORMAT=mp4
AURIEL_VIDEO_CODEC=h264
AURIEL_VIDEO_PRESET=medium
AURIEL_VIDEO_CRF=23
AURIEL_VIDEO_BITRATE_VIDEO=2000k
AURIEL_VIDEO_BITRATE_AUDIO=128k
AURIEL_VIDEO_FRAMERATE=30
AURIEL_VIDEO_KEYFRAME_INTERVAL=60

# Platform-Specific Resolutions (9:16 vertical format)
AURIEL_TIKTOK_RESOLUTION=1080:1920
AURIEL_YOUTUBE_RESOLUTION=1080:1920
AURIEL_INSTAGRAM_RESOLUTION=1080:1920
AURIEL_TWITTER_RESOLUTION=1080:1920
AURIEL_LINKEDIN_RESOLUTION=1080:1920

# Storage Configuration
STORAGE_LOCATIONS=local
STORAGE_LOCAL_ROOT=./uploads
ASSETS_CACHE_TTL=30m
ASSETS_TRANSFORM_MAX_CONCURRENT=4
AURIEL_CLIP_OUTPUT_DIR=./uploads/clips
AURIEL_TEMP_DIR=./uploads/temp

# Supabase/JWT Configuration
JWT_SECRET=Yi2+sicKrojQtd5ybf4yKH9xrxRbIOpISwabAPwhcbletwEZ5EUtRHDRiTRS5pCyIJ/dFlVaxSBdneoqYIDeHQ==
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_ACCESS_TOKEN=sbp_6bab0922d51f791a082f46be592a0e5570f0b6fc

# API Configuration
API_EXTERNAL_URL=https://ryaslcbcnlufyrrszusg.supabase.co
SITE_URL=http://localhost:3000

# Local-Only Configuration
DATABASE_URL=postgres://postgres:${APP_SECRET}@localhost:5432/auriel_ai_db
SUPABASE_URL=https://ryaslcbcnlufyrrszusg.supabase.co
REDIS_URL=redis://localhost:6379
DIRECTUS_URL=http://localhost:8055
```

## Service URLs and Ports

### Local Development
- **Directus**: http://localhost:8055
- **Supabase Studio**: http://localhost:54323
- **Kong API Gateway**: http://localhost:54321
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379
- **Frontend**: http://localhost:3000

### Cloud Services
- **Supabase Cloud**: https://ryaslcbcnlufyrrszusg.supabase.co

## Security Notes

1. **JWT Secrets**: All JWT secrets should be at least 32 characters long
2. **Database Passwords**: Use strong, unique passwords for each environment
3. **API Keys**: Keep all API keys secure and rotate regularly
4. **Service Keys**: Never commit service role keys to public repositories

## Quick Setup

To set up the complete Auriel AI system:

1. Ensure all environment files are in place:
   - `.env.auriel-ai`
   - `.env.supabase`
   - `.env.docker`

2. Run the setup script:
   ```bash
   ./setup_auriel_ai_macos.sh
   ```

## Testing and Verification

After setup, verify services are running:

```bash
# Check Docker containers
docker ps

# Test database connection
psql -h localhost -U postgres -d auriel_ai_db

# Check Directus
curl http://localhost:8055/server/ping

# Check Supabase
curl https://ryaslcbcnlufyrrszusg.supabase.co/rest/v1/
```

## Troubleshooting

If services fail to start:
1. Check environment variables are correctly set
2. Verify ports are not already in use
3. Ensure Docker is running
4. Check logs: `docker-compose logs -f`

## Contact

For issues or questions:
- Admin Email: ${LEGACY_ADMIN_EMAIL}
- Documentation: See project README.md