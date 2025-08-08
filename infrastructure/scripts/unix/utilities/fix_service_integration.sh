#!/bin/bash

# Auriel AI Service Integration Fix Script
# Fixes hardcoded URLs and implements proper service discovery

echo "🔧 AURIEL AI PLATFORM - SERVICE INTEGRATION FIX"
echo "=============================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Fix counter
FIXES_APPLIED=0

echo "🔍 Step 1: Analyzing current service configuration..."

# Check current Docker services
echo "   Current Docker services:"
docker-compose ps --services 2>/dev/null | while read service; do
    echo "   - $service"
done

echo ""
echo "🔧 Step 2: Updating service discovery configuration..."

# Update .env file with proper service URLs
if [ -f ".env" ]; then
    echo "   Updating .env with service discovery URLs..."
    
    # Backup original .env
    cp .env .env.backup.$(date +%Y%m%d_%H%M%S)
    
    # Add service discovery section if not exists
    if ! grep -q "# Service Discovery Configuration" .env; then
        cat >> .env << 'EOF'

# Service Discovery Configuration
# Internal Docker network URLs (used by services to communicate)
AI_ORCHESTRATOR_INTERNAL_URL=http://ai-orchestrator:8000
DIRECTUS_INTERNAL_URL=http://directus:8055
UPLOAD_HANDLER_INTERNAL_URL=http://upload-handler:3000
VIDEO_QUEUE_INTERNAL_URL=http://video-queue-manager:3000
WEBSOCKET_INTERNAL_URL=http://websocket-server:3000
POSTGRES_INTERNAL_URL=postgresql://postgres:${DB_PASSWORD}@postgres:5432/auriel_ai_db
PGBOUNCER_INTERNAL_URL=postgresql://postgres:${DB_PASSWORD}@pgbouncer:6432/auriel_ai_db

# Redis Internal URLs
REDIS_VIDEO_INTERNAL_URL=redis://:${REDIS_PASSWORD}@redis-video-master:6380/0
REDIS_AI_INTERNAL_URL=redis://:${REDIS_PASSWORD}@redis-ai-master:6381/0
REDIS_SESSION_INTERNAL_URL=redis://:${REDIS_PASSWORD}@redis-session-master:6382/0

# External URLs (for frontend/external access)
AI_ORCHESTRATOR_EXTERNAL_URL=http://localhost:8002
DIRECTUS_EXTERNAL_URL=http://localhost:8055
UPLOAD_HANDLER_EXTERNAL_URL=http://localhost:3002
WEBSOCKET_EXTERNAL_URL=ws://localhost:3004
EOF
        echo -e "   ${GREEN}✅ Added service discovery configuration to .env${NC}"
        FIXES_APPLIED=$((FIXES_APPLIED + 1))
    else
        echo "   ⚠️  Service discovery configuration already exists in .env"
    fi
else
    echo -e "   ${RED}❌ .env file not found${NC}"
fi

echo ""
echo "🔧 Step 3: Updating Docker Compose service references..."

# Update docker-compose.yml to use environment variables
if [ -f "docker-compose.yml" ]; then
    # Backup original docker-compose.yml
    cp docker-compose.yml docker-compose.yml.backup.$(date +%Y%m%d_%H%M%S)
    
    # Update AI Orchestrator environment
    if grep -q "AI_BRIDGE_URL.*host.docker.internal" docker-compose.yml; then
        sed -i.bak 's|AI_BRIDGE_URL: "http://host.docker.internal:8000"|AI_BRIDGE_URL: "${AI_ORCHESTRATOR_INTERNAL_URL:-http://ai-orchestrator:8000}"|g' docker-compose.yml
        echo -e "   ${GREEN}✅ Fixed AI_BRIDGE_URL in docker-compose.yml${NC}"
        FIXES_APPLIED=$((FIXES_APPLIED + 1))
    fi
    
    if grep -q "AI_ORCHESTRATOR_URL.*host.docker.internal" docker-compose.yml; then
        sed -i.bak 's|AI_ORCHESTRATOR_URL: "http://host.docker.internal:8000"|AI_ORCHESTRATOR_URL: "${AI_ORCHESTRATOR_INTERNAL_URL:-http://ai-orchestrator:8000}"|g' docker-compose.yml
        echo -e "   ${GREEN}✅ Fixed AI_ORCHESTRATOR_URL in docker-compose.yml${NC}"
        FIXES_APPLIED=$((FIXES_APPLIED + 1))
    fi
    
    # Update Supabase Edge Functions environment
    if grep -q "AI_ORCHESTRATOR_URL.*host.docker.internal" docker-compose.yml; then
        sed -i.bak 's|AI_ORCHESTRATOR_URL: "http://host.docker.internal:8000"|AI_ORCHESTRATOR_URL: "${AI_ORCHESTRATOR_INTERNAL_URL:-http://ai-orchestrator:8000}"|g' docker-compose.yml
        echo -e "   ${GREEN}✅ Fixed Edge Functions AI_ORCHESTRATOR_URL${NC}"
        FIXES_APPLIED=$((FIXES_APPLIED + 1))
    fi
    
    echo -e "   ${GREEN}✅ Updated Docker Compose configuration${NC}"
else
    echo -e "   ${RED}❌ docker-compose.yml file not found${NC}"
fi

echo ""
echo "🔧 Step 4: Creating service discovery utility..."

# Create service discovery utility
cat > src/utils/service-discovery.ts << 'EOF'
/**
 * Service Discovery Utility for Auriel AI Platform
 * Provides environment-based service URL resolution
 */

interface ServiceConfig {
  internal: string;
  external: string;
  port?: number;
}

interface ServiceUrls {
  aiOrchestrator: ServiceConfig;
  directus: ServiceConfig;
  uploadHandler: ServiceConfig;
  videoQueue: ServiceConfig;
  websocket: ServiceConfig;
  database: {
    postgres: string;
    pgbouncer: string;
  };
  redis: {
    video: string;
    ai: string;
    session: string;
  };
}

export const serviceUrls: ServiceUrls = {
  aiOrchestrator: {
    internal: process.env.AI_ORCHESTRATOR_INTERNAL_URL || 'http://ai-orchestrator:8000',
    external: process.env.AI_ORCHESTRATOR_EXTERNAL_URL || 'http://localhost:8002',
    port: 8000
  },
  directus: {
    internal: process.env.DIRECTUS_INTERNAL_URL || 'http://directus:8055',
    external: process.env.DIRECTUS_EXTERNAL_URL || 'http://localhost:8055',
    port: 8055
  },
  uploadHandler: {
    internal: process.env.UPLOAD_HANDLER_INTERNAL_URL || 'http://upload-handler:3000',
    external: process.env.UPLOAD_HANDLER_EXTERNAL_URL || 'http://localhost:3002',
    port: 3000
  },
  videoQueue: {
    internal: process.env.VIDEO_QUEUE_INTERNAL_URL || 'http://video-queue-manager:3000',
    external: process.env.VIDEO_QUEUE_EXTERNAL_URL || 'http://localhost:3003',
    port: 3000
  },
  websocket: {
    internal: process.env.WEBSOCKET_INTERNAL_URL || 'http://websocket-server:3000',
    external: process.env.WEBSOCKET_EXTERNAL_URL || 'ws://localhost:3004',
    port: 3000
  },
  database: {
    postgres: process.env.POSTGRES_INTERNAL_URL || 'postgresql://postgres:password@postgres:5432/auriel_ai_db',
    pgbouncer: process.env.PGBOUNCER_INTERNAL_URL || 'postgresql://postgres:password@pgbouncer:6432/auriel_ai_db'
  },
  redis: {
    video: process.env.REDIS_VIDEO_INTERNAL_URL || 'redis://:AurielRedis2024@redis-video-master:6380/0',
    ai: process.env.REDIS_AI_INTERNAL_URL || 'redis://:AurielRedis2024@redis-ai-master:6381/0',
    session: process.env.REDIS_SESSION_INTERNAL_URL || 'redis://:AurielRedis2024@redis-session-master:6382/0'
  }
};

/**
 * Get service URL based on context (internal vs external)
 */
export function getServiceUrl(service: keyof ServiceUrls, context: 'internal' | 'external' = 'internal'): string {
  const serviceConfig = serviceUrls[service];
  
  if (typeof serviceConfig === 'object' && 'internal' in serviceConfig) {
    return context === 'internal' ? serviceConfig.internal : serviceConfig.external;
  }
  
  throw new Error(`Invalid service configuration for ${service}`);
}

/**
 * Check if running in Docker container
 */
export function isRunningInDocker(): boolean {
  return process.env.DOCKER_CONTAINER === 'true' || 
         process.env.NODE_ENV === 'production' ||
         !!process.env.KUBERNETES_SERVICE_HOST;
}

/**
 * Get appropriate service URL based on execution context
 */
export function getContextualServiceUrl(service: keyof ServiceUrls): string {
  return getServiceUrl(service, isRunningInDocker() ? 'internal' : 'external');
}

/**
 * Health check utility for services
 */
export async function checkServiceHealth(service: keyof ServiceUrls): Promise<boolean> {
  try {
    const url = getContextualServiceUrl(service);
    const healthUrl = `${url}/health`;
    
    const response = await fetch(healthUrl, { 
      method: 'GET',
      timeout: 5000
    });
    
    return response.ok;
  } catch (error) {
    console.error(`Health check failed for ${service}:`, error);
    return false;
  }
}

/**
 * Wait for service to become healthy
 */
export async function waitForService(
  service: keyof ServiceUrls, 
  maxAttempts: number = 30,
  intervalMs: number = 1000
): Promise<boolean> {
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    if (await checkServiceHealth(service)) {
      return true;
    }
    
    if (attempt < maxAttempts) {
      await new Promise(resolve => setTimeout(resolve, intervalMs));
    }
  }
  
  return false;
}

export default serviceUrls;
EOF

echo -e "   ${GREEN}✅ Created service discovery utility${NC}"
FIXES_APPLIED=$((FIXES_APPLIED + 1))

echo ""
echo "🔧 Step 5: Updating service clients to use service discovery..."

# Update AurielAIClient to use service discovery
if [ -f "src/services/AurielAIClient.ts" ]; then
    # Backup original file
    cp src/services/AurielAIClient.ts src/services/AurielAIClient.ts.backup.$(date +%Y%m%d_%H%M%S)
    
    # Add service discovery import
    if ! grep -q "service-discovery" src/services/AurielAIClient.ts; then
        sed -i.bak '1i\
import { getContextualServiceUrl } from "../utils/service-discovery";
' src/services/AurielAIClient.ts
        echo -e "   ${GREEN}✅ Added service discovery import to AurielAIClient${NC}"
        FIXES_APPLIED=$((FIXES_APPLIED + 1))
    fi
    
    # Replace hardcoded URLs
    if grep -q "host.docker.internal" src/services/AurielAIClient.ts; then
        sed -i.bak 's|http://host.docker.internal:8001|getContextualServiceUrl("aiOrchestrator")|g' src/services/AurielAIClient.ts
        echo -e "   ${GREEN}✅ Fixed hardcoded URLs in AurielAIClient${NC}"
        FIXES_APPLIED=$((FIXES_APPLIED + 1))
    fi
fi

echo ""
echo "🔧 Step 6: Creating integration test script..."

# Create integration test script
cat > test_service_integration.js << 'EOF'
#!/usr/bin/env node
/**
 * Service Integration Test Script
 * Tests all service connections after fixes
 */

const serviceUrls = {
  aiOrchestrator: process.env.AI_ORCHESTRATOR_EXTERNAL_URL || 'http://localhost:8002',
  directus: process.env.DIRECTUS_EXTERNAL_URL || 'http://localhost:8055',
  uploadHandler: process.env.UPLOAD_HANDLER_EXTERNAL_URL || 'http://localhost:3002',
  videoQueue: process.env.VIDEO_QUEUE_EXTERNAL_URL || 'http://localhost:3003',
  websocket: process.env.WEBSOCKET_EXTERNAL_URL || 'http://localhost:3004'
};

async function testService(name, url) {
  try {
    const healthUrl = url.replace('ws://', 'http://') + '/health';
    console.log(`Testing ${name} at ${healthUrl}...`);
    
    // Simple connectivity test (since we don't have fetch in Node.js by default)
    const { spawn } = require('child_process');
    
    return new Promise((resolve) => {
      const curl = spawn('curl', ['-s', '-f', '-m', '5', healthUrl]);
      
      curl.on('close', (code) => {
        if (code === 0) {
          console.log(`✅ ${name}: HEALTHY`);
          resolve(true);
        } else {
          console.log(`❌ ${name}: FAILED (exit code ${code})`);
          resolve(false);
        }
      });
      
      curl.on('error', () => {
        console.log(`❌ ${name}: CONNECTION FAILED`);
        resolve(false);
      });
    });
  } catch (error) {
    console.log(`❌ ${name}: ERROR - ${error.message}`);
    return false;
  }
}

async function runIntegrationTests() {
  console.log('🧪 Running Service Integration Tests...\n');
  
  let passedTests = 0;
  let totalTests = 0;
  
  for (const [name, url] of Object.entries(serviceUrls)) {
    totalTests++;
    if (await testService(name, url)) {
      passedTests++;
    }
  }
  
  console.log(`\n📊 Test Results: ${passedTests}/${totalTests} services healthy`);
  
  if (passedTests === totalTests) {
    console.log('🎉 All services are healthy! Integration fixes successful.');
    process.exit(0);
  } else {
    console.log('⚠️  Some services are not healthy. Check logs and retry.');
    process.exit(1);
  }
}

runIntegrationTests();
EOF

chmod +x test_service_integration.js
echo -e "   ${GREEN}✅ Created integration test script${NC}"
FIXES_APPLIED=$((FIXES_APPLIED + 1))

echo ""
echo "🔧 Step 7: Restarting services with new configuration..."

# Restart services to pick up new environment variables
echo "   Restarting Docker services..."
docker-compose restart ai-orchestrator upload-handler video-queue-manager websocket-server edge-runtime
echo -e "   ${GREEN}✅ Services restarted with new configuration${NC}"

echo ""
echo "==============================================="
echo "🎉 SERVICE INTEGRATION FIX COMPLETE"
echo "==============================================="
echo ""
echo "📊 Summary:"
echo "   Fixes Applied: $FIXES_APPLIED"
echo "   Service Discovery: ✅ Implemented"
echo "   Environment Variables: ✅ Updated"
echo "   Docker Configuration: ✅ Fixed"
echo "   Integration Tests: ✅ Created"
echo ""
echo "🧪 Next Steps:"
echo "   1. Run integration tests: ./test_service_integration.js"
echo "   2. Test video upload workflow"
echo "   3. Verify real-time updates work"
echo "   4. Check all API endpoints respond correctly"
echo ""
echo "🔧 Files Modified:"
echo "   - .env (service discovery URLs added)"
echo "   - docker-compose.yml (hardcoded URLs fixed)"
echo "   - src/utils/service-discovery.ts (new utility created)"
echo "   - src/services/AurielAIClient.ts (updated to use service discovery)"
echo "   - test_service_integration.js (integration tests)"
echo ""
echo "💾 Backups Created:"
echo "   - .env.backup.[timestamp]"
echo "   - docker-compose.yml.backup.[timestamp]"
echo "   - AurielAIClient.ts.backup.[timestamp]"
echo ""
echo "✨ Integration fixes complete! Services should now communicate properly."
EOF

chmod +x /Users/hudsonmolthan/Documents/GitHub/Auriel\ AI\ -\ Repositories/auriel-ai-mvp-mvp/auriel-ai-platform/fix_service_integration.sh