#!/bin/bash
# COMMAND REFERENCE FOR CLAUDE CODE
# Save this as commands.sh and use as quick reference

# ========================================
# DOCKER COMMANDS
# ========================================

# Start all services
docker compose up -d

# Stop all services
docker compose down

# Restart a specific service
docker compose restart postgres
docker compose restart directus
docker compose restart supabase-kong

# View logs
docker compose logs -f              # All services
docker compose logs postgres        # PostgreSQL logs
docker compose logs directus        # Directus logs
docker compose logs supabase-kong   # Supabase logs

# Check service status
docker compose ps

# ========================================
# NPM SCRIPTS
# ========================================

# Install dependencies
npm install

# Run tests
npm run test-simple              # Test basic connection
npm run test-connection          # Test detailed connection
npm run test-auth               # Test authentication
npm run test-direct-insert      # Test video insert ✅

# Run services
npm run worker                  # Start video processor ✅
npm run monitor-pg              # Start real-time monitor ✅
npm run monitor-pg -- --test    # Insert test task

# Development
npm run dev                     # Start development server
npm run build                   # Build TypeScript

# ========================================
# DATABASE COMMANDS
# ========================================

# Connect to PostgreSQL
docker compose exec postgres psql -U postgres -d auriel_ai_db

# Common queries
echo "SELECT * FROM videos ORDER BY upload_date DESC LIMIT 10;" | docker compose exec -T postgres psql -U postgres -d auriel_ai_db
echo "SELECT * FROM processing_queue WHERE status = 'pending';" | docker compose exec -T postgres psql -U postgres -d auriel_ai_db
echo "SELECT COUNT(*) FROM analysis_results;" | docker compose exec -T postgres psql -U postgres -d auriel_ai_db

# Check real-time configuration
echo "SHOW wal_level;" | docker compose exec -T postgres psql -U postgres -d auriel_ai_db

# ========================================
# DIRECTUS COMMANDS
# ========================================

# Get auth token
curl -X POST http://localhost:8055/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"${ADMIN_EMAIL}","password":"${ADMIN_PASSWORD}"}'

# List collections
curl http://localhost:8055/collections \
  -H "Authorization: Bearer YOUR_TOKEN"

# Get videos
curl http://localhost:8055/items/videos \
  -H "Authorization: Bearer YOUR_TOKEN"

# ========================================
# SUPABASE COMMANDS
# ========================================

# Get Supabase keys from logs
docker compose logs supabase-kong 2>&1 | grep "anon key"
docker compose logs supabase-kong 2>&1 | grep "service_role key"

# Access Supabase Studio
# http://localhost:54323
# Username: supabase
# Password: ${SUPABASE_DB_PASSWORD}

# ========================================
# QUICK TEST WORKFLOW
# ========================================

# 1. Check everything is running
docker compose ps

# 2. Insert a test video
npm run test-direct-insert

# 3. Watch it process (in separate terminals)
# Terminal 1:
npm run monitor-pg

# Terminal 2:
npm run worker

# 4. Check results in Directus
# http://localhost:8055
# Login: ${ADMIN_EMAIL} / ${ADMIN_PASSWORD}

# ========================================
# TROUBLESHOOTING
# ========================================

# Restart everything
docker compose down
docker compose up -d

# Check disk space
df -h

# Check PostgreSQL connections
echo "SELECT count(*) FROM pg_stat_activity;" | docker compose exec -T postgres psql -U postgres -d auriel_ai_db

# Kill idle connections
echo "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle' AND state_change < NOW() - INTERVAL '10 minutes';" | docker compose exec -T postgres psql -U postgres -d auriel_ai_db

# ========================================
# CREATE NEW COMPONENTS
# ========================================

# Create sync service
mkdir -p sync-service
cd sync-service
npm init -y
npm install pg @directus/sdk @supabase/supabase-js

# Create frontend
cd ..
npx create-react-app frontend --template typescript
cd frontend
npm install @supabase/supabase-js axios

# ========================================
# USEFUL PATHS
# ========================================

# Project root
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\auriel-ai-platform"

# Source files
cd src/

# Uploaded videos
cd uploads/videos/

# ========================================
# CREDENTIALS QUICK REFERENCE
# ========================================

# PostgreSQL
# Host: localhost:5432
# Database: auriel_ai_db
# User: postgres
# Password: ${APP_SECRET}

# Directus
# URL: http://localhost:8055
# Email: ${ADMIN_EMAIL}
# Password: ${ADMIN_PASSWORD}

# Supabase
# URL: http://localhost:54321
# Studio: http://localhost:54323
# User: supabase
# Password: ${SUPABASE_DB_PASSWORD}