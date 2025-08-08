# Auriel AI Configuration Guide

## Overview

This directory contains the unified configuration system for the Auriel AI platform. All environment variables, Docker configurations, and deployment settings are standardized and organized here for consistent deployment across development, staging, and production environments.

## Directory Structure

```
/configs/
├── .env.example         # Complete template with all variables
├── .env.development     # Development environment settings
├── .env.production      # Production environment settings
├── config.schema.json   # JSON schema for validation
├── docker/             # Docker-specific configurations
│   ├── docker-compose.yml      # Main compose file
│   ├── docker-compose.dev.yml  # Development overrides
│   └── docker-compose.prod.yml # Production overrides
└── README.md           # This configuration guide
```

## Quick Start

### 1. Environment Setup

Copy the appropriate environment file for your deployment:

```bash
# For Development
cp .env.example .env.development
# Edit .env.development with your development values

# For Production
cp .env.example .env.production
# Edit .env.production with your production values
```

### 2. Docker Deployment

#### Development Deployment
```bash
# From project root
cd configs/docker
docker-compose -f docker-compose.yml -f docker-compose.dev.yml --env-file ../.env.development up -d
```

#### Production Deployment
```bash
# From project root
cd configs/docker
docker-compose -f docker-compose.yml -f docker-compose.prod.yml --env-file ../.env.production up -d
```

### 3. Configuration Validation

Validate your configuration against the schema:

```bash
# Install JSON schema validator (if not installed)
npm install -g ajv-cli

# Validate your configuration
ajv validate -s config.schema.json -d .env.development
```

## Environment Variables

### Core System Configuration

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `NODE_ENV` | ✅ | Node.js environment | `development` |
| `ENVIRONMENT` | ✅ | Application environment | `development` |
| `DOCKER_CONTAINER` | ✅ | Running in Docker | `false` |

### Database Configuration

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `POSTGRES_HOST` | ✅ | PostgreSQL host | `postgres` |
| `POSTGRES_PORT` | ✅ | PostgreSQL port | `5432` |
| `POSTGRES_USER` | ✅ | Database username | `postgres` |
| `POSTGRES_PASSWORD` | ✅ | Database password | - |
| `POSTGRES_DB` | ✅ | Database name | `auriel_ai_db` |
| `DATABASE_URL` | ✅ | Full database URL | - |

### Redis Configuration

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `REDIS_PASSWORD` | ✅ | Redis password | - |
| `REDIS_URL` | ✅ | Redis master URL | `redis://redis-master:6379` |
| `REDIS_VIDEO_URL` | ✅ | Redis video cache URL | `redis://redis-video:6380` |
| `REDIS_SESSION_URL` | ✅ | Redis session URL | `redis://redis-session:6381` |

### Security Configuration

| Variable | Required | Description | Min Length |
|----------|----------|-------------|------------|
| `JWT_SECRET` | ✅ | JWT signing secret | 32 chars |
| `SECRET_KEY` | ✅ | App secret key | 32 chars |
| `DIRECTUS_KEY` | ✅ | Directus encryption key | 32 chars |
| `DIRECTUS_SECRET` | ✅ | Directus secret | 32 chars |
| `REALTIME_SECRET_KEY_BASE` | ✅ | Realtime secret | 64 chars |

### AI Services Configuration

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `OPENAI_API_KEY` | ✅ | OpenAI API key | - |
| `AI_SYSTEMS_COUNT` | ✅ | Number of AI systems | `52` |
| `MAX_CONCURRENT_AI_JOBS` | ✅ | Concurrent AI jobs | `8` |
| `AI_ORCHESTRATOR_URL` | ✅ | AI orchestrator URL | `http://ai-orchestration:8001` |

### Storage Configuration

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `MINIO_ROOT_USER` | ✅ | MinIO admin username | - |
| `MINIO_ROOT_PASSWORD` | ✅ | MinIO admin password | - |
| `S3_ENDPOINT` | ✅ | S3 endpoint URL | `http://minio:9000` |
| `MAX_VIDEO_SIZE` | ✅ | Max video file size (bytes) | `10737418240` (10GB) |

## Security Best Practices

### Development Environment
- Uses placeholder passwords for convenience
- Debug mode enabled for detailed logging
- CORS is permissive for local development
- Mock data available for UI development

### Production Environment
- All passwords must be secure (12+ characters with mixed case, numbers, symbols)
- Debug mode disabled
- CORS restricted to production domains
- Rate limiting enabled
- SSL/TLS enforced
- Audit logging enabled

### Password Requirements

#### Development
- Minimum 8 characters
- Mixed case recommended

#### Production
- Minimum 12 characters
- Must include: uppercase, lowercase, numbers, special characters
- Should be unique for each service
- Rotate regularly (90 days recommended)

## Docker Compose Configurations

### Main Configuration (`docker-compose.yml`)
- Base service definitions
- Common environment variables
- Network and volume declarations
- Health checks and dependencies

### Development Override (`docker-compose.dev.yml`)
- Reduced resource limits
- Development tools (pgAdmin, Redis Commander, MailHog)
- File watching and hot reload
- Debug configurations
- Permissive security settings

### Production Override (`docker-compose.prod.yml`)
- Production resource allocations
- Security hardening
- Performance optimizations
- Monitoring and alerting
- Backup configurations
- SSL/TLS setup

## Service Port Reference

| Service | Port | Description |
|---------|------|-------------|
| PostgreSQL | 5432 | Database |
| pgBouncer | 6432 | Connection pooling |
| Redis Master | 6379 | Primary cache |
| Redis Video | 6380 | Video processing cache |
| Redis Session | 6381 | Session management |
| Redis Sentinel | 26379 | High availability |
| Directus | 8055 | Control plane |
| Kong Gateway | 54321, 54322 | API gateway |
| Supabase Studio | 54323 | Database admin |
| Frontend | 3000 | Web application |
| AI Orchestration | 8001 | AI services |
| MCP Server | 8080 | Claude integration |
| WebSocket | 8090 | Real-time updates |
| MinIO | 9000, 9001 | Object storage |
| Prometheus | 9090 | Metrics |
| Grafana | 3001 | Dashboards |
| Loki | 3100 | Log aggregation |
| Nginx | 80, 443 | Reverse proxy |
| Edge Runtime | 9998 | Supabase functions |

## Docker Profiles

Use profiles to start specific service groups:

```bash
# Start monitoring stack
docker-compose --profile monitoring up -d

# Start AI services
docker-compose --profile ai-services up -d

# Start development tools
docker-compose --profile development-tools up -d

# Start backup services
docker-compose --profile backup up -d

# Combine profiles
docker-compose --profile monitoring --profile ai-services up -d
```

## Configuration Validation

### Using JSON Schema
```bash
# Install validator
npm install -g ajv-cli

# Validate environment file
ajv validate -s config.schema.json -d .env.production
```

### Manual Validation Checklist

#### Development
- [ ] All required variables set
- [ ] Database credentials match
- [ ] Redis password configured
- [ ] JWT secret at least 32 characters
- [ ] API keys valid (if testing with real services)

#### Production
- [ ] All passwords meet security requirements
- [ ] JWT secrets cryptographically secure
- [ ] CORS origins restricted to production domains
- [ ] Debug mode disabled
- [ ] SSL certificates configured
- [ ] Monitoring configured
- [ ] Backup strategy implemented
- [ ] API keys are production keys
- [ ] Rate limiting enabled

## Environment Migration

### Development to Staging
1. Copy `.env.development` to `.env.staging`
2. Update URLs to staging domains
3. Use staging API keys
4. Increase resource limits
5. Enable basic monitoring

### Staging to Production
1. Copy `.env.staging` to `.env.production`
2. Generate production-grade secrets
3. Update to production domains
4. Configure SSL/TLS
5. Enable all security features
6. Set up monitoring and alerting
7. Configure backup strategy

## Troubleshooting

### Common Issues

#### Database Connection Issues
```bash
# Check PostgreSQL service
docker-compose logs postgres

# Check pgBouncer status
docker-compose logs pgbouncer

# Test database connection
docker-compose exec postgres psql -U postgres -d auriel_ai_db
```

#### Redis Connection Issues
```bash
# Check Redis services
docker-compose logs redis-master
docker-compose logs redis-video
docker-compose logs redis-session

# Test Redis connection
docker-compose exec redis-master redis-cli -a $REDIS_PASSWORD ping
```

#### AI Services Issues
```bash
# Check AI orchestration logs
docker-compose logs ai-orchestration

# Check MCP server
docker-compose logs mcp-server

# Verify AI systems count
curl http://localhost:8001/health
```

### Configuration Validation Errors

#### Missing Required Variables
- Check `.env.example` for complete variable list
- Ensure all required variables are set
- Validate against schema

#### Invalid Variable Values
- Check data types (string, integer, boolean)
- Validate formats (URLs, emails, tokens)
- Ensure minimum lengths for passwords

#### Service Startup Failures
- Check Docker resource limits
- Verify volume mounts
- Check network connectivity
- Review service dependencies

## Best Practices

### Configuration Management
1. **Never commit secrets** to version control
2. **Use environment-specific files** for different deployments
3. **Validate configurations** before deployment
4. **Document all changes** in this README
5. **Review security settings** regularly

### Secret Management
1. **Generate unique secrets** for each environment
2. **Use strong passwords** (12+ characters, mixed case, symbols)
3. **Rotate secrets** regularly (90 days recommended)
4. **Store securely** using key management systems
5. **Audit access** to sensitive configuration

### Deployment
1. **Test configurations** in development first
2. **Use Docker profiles** for service grouping
3. **Monitor health checks** after deployment
4. **Implement rollback procedures**
5. **Document deployment steps**

## Support

For configuration issues:
1. Check this documentation
2. Validate against schema
3. Review Docker logs
4. Check service health endpoints
5. Contact the DevOps team

## Changelog

### Version 1.0 (2025-01-08)
- Initial unified configuration structure
- Consolidated all environment variables
- Created Docker compose overrides
- Added configuration validation schema
- Implemented security best practices
- Added comprehensive documentation