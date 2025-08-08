#!/bin/bash

# Supabase Self-hosted Setup Script
# This script initializes a complete self-hosted Supabase deployment

set -e

echo "🚀 Setting up Supabase Self-hosted Deployment..."

# Check if .env.supabase exists
if [ ! -f ".env.supabase" ]; then
    echo "📄 Creating .env.supabase from template..."
    cp .env.supabase.template .env.supabase
    echo "⚠️  Please edit .env.supabase with your configuration values before continuing."
    echo "   Required changes:"
    echo "   - POSTGRES_PASSWORD: Set a secure password"
    echo "   - JWT_SECRET: Generate a secure random string (32+ characters)"
    echo "   - SUPABASE_ANON_KEY: Generate using JWT with 'anon' role"
    echo "   - SUPABASE_SERVICE_ROLE_KEY: Generate using JWT with 'service_role' role"
    echo "   - SMTP settings: Configure for email delivery"
    read -p "Press Enter to continue after editing .env.supabase..."
fi

# Load environment variables
source .env.supabase

echo "🔧 Validating configuration..."

# Check required variables
required_vars=("POSTGRES_PASSWORD" "JWT_SECRET" "SUPABASE_ANON_KEY" "SUPABASE_SERVICE_ROLE_KEY")
for var in "${required_vars[@]}"; do
    if [ -z "${!var}" ]; then
        echo "❌ Error: $var is not set in .env.supabase"
        exit 1
    fi
done

echo "✅ Configuration validated"

# Create necessary directories
echo "📁 Creating required directories..."
mkdir -p volumes/storage
mkdir -p volumes/postgres
mkdir -p config/kong
mkdir -p supabase/functions

# Set proper permissions
chmod 755 volumes/storage
chmod 755 volumes/postgres

echo "🐳 Starting Supabase services..."

# Start the services
docker-compose -f docker-compose.supabase-selfhosted.yml up -d

echo "⏳ Waiting for services to be healthy..."

# Wait for PostgreSQL to be ready
echo "   Waiting for PostgreSQL..."
while ! docker exec supabase-postgres pg_isready -U postgres -d postgres > /dev/null 2>&1; do
    sleep 2
done

# Wait for Kong to be ready
echo "   Waiting for Kong API Gateway..."
while ! curl -s http://localhost:54320 > /dev/null 2>&1; do
    sleep 2
done

# Wait for other services
sleep 10

echo "🔍 Checking service status..."
docker-compose -f docker-compose.supabase-selfhosted.yml ps

echo "🎯 Running database migrations..."

# Apply initial database setup
docker exec supabase-postgres psql -U postgres -d postgres -c "
-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";
CREATE EXTENSION IF NOT EXISTS \"pgcrypto\";
CREATE EXTENSION IF NOT EXISTS \"pgjwt\";

-- Create auth schema
CREATE SCHEMA IF NOT EXISTS auth;

-- Create storage schema  
CREATE SCHEMA IF NOT EXISTS storage;

-- Create realtime schema
CREATE SCHEMA IF NOT EXISTS realtime;

-- Create shared_data schema for Auriel AI
CREATE SCHEMA IF NOT EXISTS shared_data;

-- Create anon role
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'anon') THEN
        CREATE ROLE anon;
    END IF;
END
\$\$;

-- Create authenticated role
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'authenticated') THEN
        CREATE ROLE authenticated;
    END IF;
END
\$\$;

-- Create service_role
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'service_role') THEN
        CREATE ROLE service_role;
    END IF;
END
\$\$;

-- Grant permissions
GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT USAGE ON SCHEMA shared_data TO anon, authenticated, service_role;
GRANT ALL ON ALL TABLES IN SCHEMA public TO anon, authenticated, service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO anon, authenticated, service_role;
GRANT ALL ON ALL ROUTINES IN SCHEMA public TO anon, authenticated, service_role;
"

echo "✅ Database setup complete"

echo "🎉 Supabase Self-hosted deployment is ready!"
echo ""
echo "🌐 Access URLs:"
echo "   - Supabase Studio: http://localhost:54323"
echo "   - API Gateway: http://localhost:54321"
echo "   - Kong Admin: http://localhost:54320"
echo ""
echo "🔑 API Keys:"
echo "   - Anon Key: $SUPABASE_ANON_KEY"
echo "   - Service Role Key: $SUPABASE_SERVICE_ROLE_KEY"
echo ""
echo "📚 Next steps:"
echo "   1. Access Supabase Studio at http://localhost:54323"
echo "   2. Connect using the API endpoint: http://localhost:54321"
echo "   3. Apply your application schemas and migrations"
echo "   4. Configure your application to use this Supabase instance"
echo ""
echo "🛑 To stop all services: docker-compose -f docker-compose.supabase-selfhosted.yml down"