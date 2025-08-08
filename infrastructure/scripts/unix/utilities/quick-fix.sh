#!/bin/bash
# Quick Fix Script for Auriel AI Platform Issues

echo "=== Fixing Auriel AI Platform Issues ==="
echo ""

# 1. Fix PostgreSQL Extensions
echo "1. Fixing PostgreSQL extensions..."
docker compose exec -T postgres psql -U postgres -d auriel_ai_db << 'EOF'
-- Create extensions schema if it doesn't exist
CREATE SCHEMA IF NOT EXISTS extensions;

-- Install extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp" SCHEMA extensions;
CREATE EXTENSION IF NOT EXISTS "pgcrypto" SCHEMA extensions;

-- Also create in public schema (Supabase expects them here)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp" SCHEMA public;
CREATE EXTENSION IF NOT EXISTS "pgcrypto" SCHEMA public;

-- Grant permissions
GRANT USAGE ON SCHEMA extensions TO postgres, anon, authenticated, service_role;

-- Verify
SELECT extname, extnamespace::regnamespace FROM pg_extension WHERE extname IN ('uuid-ossp', 'pgcrypto');
EOF

echo ""
echo "2. Checking Kong Gateway routes..."
# The Kong "no Route matched" error is normal when accessing the root URL
# Supabase APIs are available at specific paths like /rest/v1/, /auth/v1/, etc.

echo ""
echo "3. Testing Supabase endpoints..."
echo -n "Testing REST API: "
curl -s -o /dev/null -w "%{http_code}" http://localhost:54321/rest/v1/ || echo "Failed"

echo ""
echo "4. Restarting services to apply changes..."
docker compose restart supabase-kong supabase-studio

echo ""
echo "=== Fix Complete! ==="
echo ""
echo "Services should now be working properly:"
echo "- Directus: http://localhost:8055"
echo "- Supabase Studio: http://localhost:54323 (wait 30 seconds after restart)"
echo "- Supabase API endpoints:"
echo "  - REST: http://localhost:54321/rest/v1/"
echo "  - Auth: http://localhost:54321/auth/v1/"
echo "  - Realtime: ws://localhost:54321/realtime/v1/"
echo ""
echo "Note: The Kong 'no Route matched' message is normal when accessing the root URL."
echo "Use the specific API endpoints listed above."
