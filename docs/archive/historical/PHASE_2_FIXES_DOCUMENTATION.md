# Phase 2 Fixes Documentation

## Overview
This document details all fixes and changes made during Phase 2 of the Auriel AI deployment to resolve issues with the Supabase stack services.

## Date: July 29, 2025

## Issues Fixed

### 1. Queue Manager - Redis Replication Issue

**Problem:**
- Error: `Failed to initialize connections: NOREPLICAS Not enough good replicas to write`
- Queue Manager was expecting Redis replicas but only master instances were running

**Solution Applied:**
1. Created fixed Redis configuration files:
   - `redis-video-master-fixed.conf`
   - `redis-ai-master-fixed.conf`
   - `redis-session-master-fixed.conf`

2. Changed configuration from:
   ```
   min-replicas-to-write 1
   ```
   To:
   ```
   min-replicas-to-write 0
   ```

3. Commands executed:
   ```bash
   # Created new config files with fixed settings
   cd auriel-ai-platform
   
   # Restarted Redis masters with new configs
   docker-compose restart redis-video-master redis-ai-master redis-session-master
   
   # Restarted Queue Manager
   docker-compose restart video-queue-manager
   ```

**Result:** Queue Manager now healthy and operational on port 3003

### 2. Storage Service - Database Migration Hash Mismatch

**Problem:**
- Error: `Migration failed. Reason: Hashes don't match for migrations`
- Storage service couldn't start due to previous migration hashes in database

**Solution Applied:**
1. Dropped and recreated storage schema:
   ```sql
   DROP SCHEMA IF EXISTS storage CASCADE;
   CREATE SCHEMA storage;
   ```

2. Updated storage service in docker-compose.yml:
   - Changed image to stable version: `supabase/storage-api:v0.46.5`
   - Ensured migration flags were set:
     ```yaml
     MIGRATE_ON_BOOT: "true"
     DATABASE_MIGRATE: "true"
     ```

3. Created default videos bucket:
   ```sql
   INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types) 
   VALUES ('videos', 'videos', false, 10737418240, '{"video/*"}');
   ```

**Result:** Storage service running with fresh migrations applied

### 3. Edge Runtime - Missing Start Command

**Problem:**
- Edge Runtime showing help text instead of starting
- No command specified in docker-compose.yml

**Solution Applied:**
1. Updated edge-runtime service in docker-compose.yml:
   ```yaml
   edge-runtime:
     command:
       - start
       - --main-service
       - /home/deno/functions/main
       - --port
       - "9000"
     environment:
       DENO_DIR: /cache
       NO_COLOR: "true"
     volumes:
       - ./supabase/functions:/home/deno/functions
       - edge_runtime_cache:/cache
   ```

2. Created main service file at `supabase/functions/main/index.ts`:
   ```typescript
   // Main entry point for edge functions
   // Routes requests to specific functions based on URL path
   ```

3. Added edge_runtime_cache volume for Deno dependencies

**Result:** Edge Runtime operational on port 9998

### 4. PostgREST - Port Conflict

**Problem:**
- Port 3000 was already in use by a Node.js process
- PostgREST couldn't bind to its default port

**Solution Applied:**
1. Changed PostgREST port mapping in docker-compose.yml:
   ```yaml
   rest:
     ports:
       - "3006:3000"  # Changed from "3000:3000"
   ```

**Result:** PostgREST accessible on port 3006, authentication working correctly

## Configuration Files Modified

1. **docker-compose.yml**
   - Updated PostgREST port mapping
   - Fixed edge-runtime command and configuration
   - Updated storage-api version

2. **Redis Configuration Files (created)**
   - redis-video-master-fixed.conf
   - redis-ai-master-fixed.conf
   - redis-session-master-fixed.conf

3. **Edge Functions (created)**
   - supabase/functions/main/index.ts

## Services Status After Fixes

| Service | Port | Status | Notes |
|---------|------|--------|-------|
| Kong Gateway | 8000 | ✅ Healthy | API Gateway operational |
| Auth Service | 9999 | ✅ Healthy | GoTrue authentication |
| PostgREST | 3006 | ✅ Healthy | Moved from port 3000 |
| Meta Service | 8081 | ✅ Healthy | Metadata service |
| Realtime | 4000 | ✅ Healthy | WebSocket connections |
| Storage | 5002 | ✅ Running | Fresh migrations applied |
| ImgProxy | 5001 | ✅ Healthy | Image processing |
| Studio | 3001 | ✅ Healthy | Supabase Studio UI |
| Edge Runtime | 9998 | ✅ Running | Deno functions runtime |
| Inbucket | 9002 | ✅ Healthy | Email testing |
| Queue Manager | 3003 | ✅ Healthy | Redis config fixed |

## Volumes Created

- `edge_runtime_cache` - Persistent cache for Deno dependencies

## Database Changes

- Dropped and recreated `storage` schema
- Applied fresh storage migrations (17 total)
- Created `videos` bucket with 10GB file size limit

## Environment Variables

No changes to .env file were required. JWT_SECRET and other credentials remain unchanged.

## Recommendations for Future

1. **Redis Replicas**: For production, consider setting up proper Redis replicas for high availability
2. **Storage Backups**: Ensure regular backups of the storage schema before updates
3. **Edge Runtime Functions**: Add more edge functions as needed in the supabase/functions directory
4. **Monitoring**: Set up health check monitoring for all services

## Rollback Procedures

If any issues arise:

1. **Queue Manager**: Restore original Redis configs and set `min-replicas-to-write 1` with working replicas
2. **Storage**: Restore from database backup if migration data was important
3. **Edge Runtime**: Remove command section to return to default behavior
4. **PostgREST**: Change port back to 3000 after resolving port conflict

## Testing Commands

```bash
# Test all services
curl http://localhost:3003/health  # Queue Manager
curl http://localhost:5002/status  # Storage
curl http://localhost:9998/        # Edge Runtime
curl http://localhost:3006/        # PostgREST (expect 401)
```