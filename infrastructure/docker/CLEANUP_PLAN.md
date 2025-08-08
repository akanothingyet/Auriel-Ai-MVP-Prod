# Docker Compose Files Cleanup Plan

## Overview
This document outlines the cleanup plan for removing 33+ redundant Docker compose files that have been consolidated into the unified Docker configuration.

## Files to be Removed

### Obsolete Main Platform Files
```bash
# Primary platform files (replaced by /docker/docker-compose.yml)
auriel-ai-platform/docker-compose.yml
auriel-ai-platform/docker-compose-with-supabase.yml
auriel-ai-platform/docker-compose-backup.yml
auriel-ai-platform/docker-compose-local.yml
```

### MCP Server Files
```bash
# MCP server files (integrated into main compose)
mcp-server/docker-compose.yml
```

### Credential Removal Backup Files
```bash
# All files in credential-removal-backup/ directory
credential-removal-backup/mcp-server/docker-compose.yml
credential-removal-backup/auriel-ai-platform/docker-compose.yml
credential-removal-backup/deployment/docker/storage/docker-compose.minio.yml
credential-removal-backup/deployment/docker/specialized/docker-compose.edge-functions.yml
credential-removal-backup/deployment/docker/specialized/docker-compose.airgapped.yml
credential-removal-backup/deployment/docker/ml/docker-compose.ml-infrastructure.yml
credential-removal-backup/deployment/docker/ml/docker-compose.local-ml.yml
credential-removal-backup/deployment/docker/ml/docker-compose.cloud-free.yml
credential-removal-backup/deployment/docker/infrastructure/docker-compose.pgbouncer.yml
credential-removal-backup/deployment/docker/core/docker-compose.auriel-ai.yml
credential-removal-backup/deployment/docker/core/docker-compose.yml
credential-removal-backup/deployment/docker/core/docker-compose.production.yml
```

### Deployment Directory Files (Status: Keep Selected)
```bash
# Files to REMOVE (integrated into unified compose)
deployment/docker/specialized/docker-compose.elk.yml
deployment/docker/specialized/docker-compose.directus-test.yml
deployment/docker/specialized/docker-compose.edge-functions.yml
deployment/docker/specialized/docker-compose.airgapped.yml
deployment/docker/ml/docker-compose.local-ml.yml
deployment/docker/ml/docker-compose.cloud-free.yml
deployment/docker/core/docker-compose.production.yml
deployment/docker/core/docker-compose.yml
deployment/docker/core/docker-compose.auriel-ai.yml
deployment/docker/storage/docker-compose.minio.yml
deployment/docker/storage/docker-compose.local-repositories.yml

# Files to KEEP (specialized configurations still needed)
deployment/docker/infrastructure/docker-compose.supabase-selfhosted.yml  # Keep as reference
deployment/docker/infrastructure/docker-compose.redis-cluster.yml       # Keep as reference  
deployment/docker/infrastructure/docker-compose.monitoring.yml          # Keep as reference
deployment/docker/infrastructure/docker-compose.pgbouncer.yml           # Keep as reference
deployment/docker/ml/docker-compose.ml-infrastructure.yml               # Keep as reference
```

### Configuration Directory Files
```bash
# Health checks file (integrated into main compose)
config/healthchecks/docker-compose.healthchecks.yml
```

## Cleanup Execution Plan

### Phase 1: Create Archive (Safety Backup)
```bash
# Create archive directory
mkdir -p archive/docker-compose-files/$(date +%Y%m%d_%H%M%S)

# Archive all files before deletion
find . -name "docker-compose*.yml" -not -path "./docker/*" \
  -exec cp {} archive/docker-compose-files/$(date +%Y%m%d_%H%M%S)/ \;
```

### Phase 2: Remove Obsolete Files
```bash
#!/bin/bash
# Execute this cleanup script

# Remove primary platform files
rm -f auriel-ai-platform/docker-compose.yml
rm -f auriel-ai-platform/docker-compose-with-supabase.yml
rm -f auriel-ai-platform/docker-compose-backup.yml
rm -f auriel-ai-platform/docker-compose-local.yml

# Remove MCP server files
rm -f mcp-server/docker-compose.yml

# Remove entire credential-removal-backup directory
rm -rf credential-removal-backup/

# Remove obsolete deployment files
rm -f deployment/docker/specialized/docker-compose.elk.yml
rm -f deployment/docker/specialized/docker-compose.directus-test.yml
rm -f deployment/docker/specialized/docker-compose.edge-functions.yml
rm -f deployment/docker/specialized/docker-compose.airgapped.yml
rm -f deployment/docker/ml/docker-compose.local-ml.yml
rm -f deployment/docker/ml/docker-compose.cloud-free.yml
rm -f deployment/docker/core/docker-compose.production.yml
rm -f deployment/docker/core/docker-compose.yml
rm -f deployment/docker/core/docker-compose.auriel-ai.yml
rm -f deployment/docker/storage/docker-compose.minio.yml
rm -f deployment/docker/storage/docker-compose.local-repositories.yml

# Remove config health checks
rm -f config/healthchecks/docker-compose.healthchecks.yml

echo "Docker compose cleanup completed!"
echo "Removed $(find . -name "docker-compose*.yml" -not -path "./docker/*" | wc -l) obsolete files"
echo "Active configuration: ./docker/docker-compose.yml"
```

### Phase 3: Update References
```bash
# Find and update any scripts that reference old compose files
grep -r "docker-compose" scripts/ --include="*.sh" --include="*.py" \
  | grep -v "./docker/" | head -10

# Update README files and documentation
find . -name "README*.md" -exec grep -l "docker-compose" {} \; \
  | grep -v "./docker/" | head -10
```

## Files to Keep (Reference/Specialized)

### Infrastructure Reference Files
- `deployment/docker/infrastructure/docker-compose.supabase-selfhosted.yml`
  - Keep as reference for self-hosted Supabase deployments
  - Contains specialized Supabase configuration patterns

- `deployment/docker/infrastructure/docker-compose.redis-cluster.yml`
  - Keep as reference for Redis clustering setup
  - May be needed for scaling beyond single master/replica

- `deployment/docker/infrastructure/docker-compose.monitoring.yml`
  - Keep as reference for monitoring stack
  - Contains specialized Prometheus/Grafana configurations

- `deployment/docker/infrastructure/docker-compose.pgbouncer.yml`
  - Keep as reference for database connection pooling
  - Contains advanced pgBouncer configurations

### ML Infrastructure Reference
- `deployment/docker/ml/docker-compose.ml-infrastructure.yml`
  - Keep as reference for ML/AI services
  - Contains GPU configuration and ML-specific services

## Benefits of Cleanup

### Before (Problematic State)
- 33+ scattered Docker compose files
- Conflicting port assignments
- Duplicate service definitions
- Inconsistent environment variables
- Complex multi-file deployment process
- No single source of truth

### After (Optimized State)
- Single unified `docker/docker-compose.yml`
- Environment-specific overrides (`docker-compose.override.yml`, `docker-compose.prod.yml`)
- Consistent port allocation
- Unified environment variable management
- Simple deployment process (`./deploy.sh start`)
- Clear service dependencies

## Validation Steps

### Pre-Cleanup Validation
```bash
# Count current Docker compose files
find . -name "docker-compose*.yml" | wc -l

# List all unique services across files
find . -name "docker-compose*.yml" -exec grep -h "^  [a-zA-Z]" {} \; | sort | uniq
```

### Post-Cleanup Validation
```bash
# Verify unified configuration works
cd docker && ./deploy.sh start --env development

# Check all expected services are running
docker-compose --env-file environments/.env.development ps

# Verify health checks
./deploy.sh health
```

## Risk Mitigation

### Backup Strategy
1. **Full Git Commit**: Commit current state before cleanup
2. **Archive Creation**: Copy all files to timestamped archive
3. **Configuration Export**: Export current running configurations
4. **Rollback Plan**: Document steps to restore if needed

### Testing Strategy
1. **Syntax Validation**: Test unified compose syntax
2. **Service Validation**: Verify all critical services included
3. **Integration Testing**: Test service-to-service communication
4. **Performance Testing**: Validate resource allocation

## Timeline

### Day 1: Preparation
- Create backup archive
- Test unified configuration thoroughly
- Document current running state

### Day 2: Execution
- Execute cleanup script
- Update documentation references
- Validate new configuration

### Day 3: Verification
- Monitor service health
- Performance validation
- Team training on new workflow

## Success Metrics

- ✅ Reduced from 33+ files to 3 core files (docker-compose.yml + overrides)
- ✅ Zero port conflicts
- ✅ Single command deployment (`./deploy.sh start`)
- ✅ All services start successfully
- ✅ Service health checks pass
- ✅ Performance metrics maintained
- ✅ Team can operate efficiently

This cleanup eliminates complexity while maintaining all functionality in a production-ready, maintainable configuration.