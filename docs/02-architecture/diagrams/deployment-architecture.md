# Deployment Architecture

This diagram shows the complete deployment architecture for Auriel AI MVP, including containerization, networking, and infrastructure components.

```mermaid
graph TB
    %% Load Balancer & CDN
    subgraph "Edge Layer"
        CDN[Content Delivery Network<br/>Global Distribution]
        LB[Load Balancer<br/>SSL Termination]
        WAF[Web Application Firewall<br/>DDoS Protection]
    end

    %% Application Layer
    subgraph "Application Layer - Docker Containers"
        subgraph "Frontend Services"
            NEXTJS[Next.js Dashboard<br/>:3000<br/>Container: auriel-dashboard]
            STATIC[Static Assets<br/>CDN Distribution]
        end

        subgraph "API Gateway Services"
            KONG_MAIN[Kong API Gateway<br/>:54321<br/>Container: kong]
            AUTH_SVC[Supabase Auth<br/>:9999<br/>Container: gotrue]
            REALTIME_SVC[Realtime Engine<br/>:4000<br/>Container: realtime]
        end

        subgraph "Data Services"
            POSTGREST_SVC[PostgREST<br/>:3000<br/>Container: postgrest]
            STORAGE_SVC[Storage API<br/>:5000<br/>Container: storage-api]
            META_SVC[PG Meta<br/>:8080<br/>Container: postgres-meta]
        end

        subgraph "Control Plane"
            DIRECTUS_MAIN[Directus CMS<br/>:8055<br/>Container: directus]
            STUDIO[Supabase Studio<br/>:54323<br/>Container: studio]
        end

        subgraph "AI Processing Services"
            MCP_SERVER[MCP Server<br/>:3001<br/>Container: mcp-server]
            AI_WORKER_1[AI Worker 1<br/>Video Analysis<br/>Container: ai-worker-video]
            AI_WORKER_2[AI Worker 2<br/>Audio Intelligence<br/>Container: ai-worker-audio]
            AI_WORKER_3[AI Worker 3<br/>Content Intelligence<br/>Container: ai-worker-content]
            AI_WORKER_4[AI Worker 4<br/>Content Creation<br/>Container: ai-worker-creation]
        end
    end

    %% Data Layer
    subgraph "Data Layer"
        subgraph "Primary Database"
            POSTGRES_PRIMARY[(PostgreSQL 15<br/>Primary DB<br/>:5432<br/>Container: postgres)]
            POSTGRES_REPLICA[(PostgreSQL 15<br/>Read Replica<br/>:5433<br/>Container: postgres-replica)]
        end

        subgraph "Cache & Queue"
            REDIS_MAIN[(Redis Cache<br/>:6379<br/>Container: redis)]
            REDIS_QUEUE[(Redis Queue<br/>:6380<br/>Container: redis-queue)]
        end

        subgraph "File Storage"
            MINIO[MinIO Object Storage<br/>:9000<br/>Container: minio]
            VOLUME_STORAGE[Docker Volumes<br/>Persistent Storage]
        end
    end

    %% Monitoring & Observability
    subgraph "Monitoring Stack"
        PROMETHEUS[Prometheus<br/>:9090<br/>Container: prometheus]
        GRAFANA[Grafana<br/>:3001<br/>Container: grafana]
        ALERTMANAGER[AlertManager<br/>:9093<br/>Container: alertmanager]
        LOKI[Loki Logs<br/>:3100<br/>Container: loki]
    end

    %% Backup & Recovery
    subgraph "Backup Services"
        BACKUP_SVC[Backup Service<br/>Automated Backups<br/>Container: backup-manager]
        S3_BACKUP[S3 Compatible<br/>External Backup Storage]
    end

    %% External Services
    subgraph "External Integration"
        SOCIAL_APIS[Social Platform APIs<br/>TikTok, Instagram, YouTube]
        EMAIL_SVC[Email Service<br/>SendGrid/SES]
        ANALYTICS[Analytics Service<br/>Google Analytics]
    end

    %% Network Connections
    CDN --> LB
    LB --> WAF
    WAF --> KONG_MAIN

    %% Frontend Flow
    KONG_MAIN --> NEXTJS
    NEXTJS --> STATIC
    STATIC --> CDN

    %% API Gateway Flow
    KONG_MAIN --> AUTH_SVC
    KONG_MAIN --> REALTIME_SVC
    KONG_MAIN --> POSTGREST_SVC
    KONG_MAIN --> STORAGE_SVC
    KONG_MAIN --> DIRECTUS_MAIN

    %% Data Service Connections
    POSTGREST_SVC --> POSTGRES_PRIMARY
    STORAGE_SVC --> MINIO
    META_SVC --> POSTGRES_PRIMARY
    DIRECTUS_MAIN --> POSTGRES_PRIMARY
    STUDIO --> POSTGRES_PRIMARY

    %% AI Processing Flow
    KONG_MAIN --> MCP_SERVER
    MCP_SERVER --> AI_WORKER_1
    MCP_SERVER --> AI_WORKER_2
    MCP_SERVER --> AI_WORKER_3
    MCP_SERVER --> AI_WORKER_4

    %% Database Replication
    POSTGRES_PRIMARY --> POSTGRES_REPLICA

    %% Cache Connections
    AUTH_SVC --> REDIS_MAIN
    REALTIME_SVC --> REDIS_MAIN
    AI_WORKER_1 --> REDIS_QUEUE
    AI_WORKER_2 --> REDIS_QUEUE
    AI_WORKER_3 --> REDIS_QUEUE
    AI_WORKER_4 --> REDIS_QUEUE

    %% AI Workers to Database
    AI_WORKER_1 --> POSTGRES_PRIMARY
    AI_WORKER_2 --> POSTGRES_PRIMARY
    AI_WORKER_3 --> POSTGRES_PRIMARY
    AI_WORKER_4 --> POSTGRES_PRIMARY

    %% Monitoring Connections
    PROMETHEUS --> KONG_MAIN
    PROMETHEUS --> POSTGRES_PRIMARY
    PROMETHEUS --> REDIS_MAIN
    PROMETHEUS --> AI_WORKER_1
    PROMETHEUS --> AI_WORKER_2
    PROMETHEUS --> AI_WORKER_3
    PROMETHEUS --> AI_WORKER_4
    GRAFANA --> PROMETHEUS
    ALERTMANAGER --> PROMETHEUS
    LOKI --> KONG_MAIN

    %% Backup Connections
    BACKUP_SVC --> POSTGRES_PRIMARY
    BACKUP_SVC --> MINIO
    BACKUP_SVC --> S3_BACKUP

    %% External Service Connections
    KONG_MAIN --> SOCIAL_APIS
    AUTH_SVC --> EMAIL_SVC
    NEXTJS --> ANALYTICS

    %% Docker Network
    subgraph "Docker Networks"
        AURIEL_NET[auriel-network<br/>Bridge Network<br/>Isolated Container Communication]
        MONITORING_NET[monitoring-network<br/>Monitoring Stack Isolation]
        BACKUP_NET[backup-network<br/>Backup Service Isolation]
    end

    %% Styling
    classDef edgeLayer fill:#e3f2fd,stroke:#0d47a1,stroke-width:2px
    classDef appLayer fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px
    classDef dataLayer fill:#fff3e0,stroke:#e65100,stroke-width:2px
    classDef monitoring fill:#fce4ec,stroke:#880e4f,stroke-width:2px
    classDef backup fill:#f3e5f5,stroke:#4a148c,stroke-width:2px
    classDef external fill:#f5f5f5,stroke:#424242,stroke-width:2px
    classDef network fill:#e0f2f1,stroke:#004d40,stroke-width:2px

    class CDN,LB,WAF edgeLayer
    class NEXTJS,STATIC,KONG_MAIN,AUTH_SVC,REALTIME_SVC,POSTGREST_SVC,STORAGE_SVC,META_SVC,DIRECTUS_MAIN,STUDIO,MCP_SERVER,AI_WORKER_1,AI_WORKER_2,AI_WORKER_3,AI_WORKER_4 appLayer
    class POSTGRES_PRIMARY,POSTGRES_REPLICA,REDIS_MAIN,REDIS_QUEUE,MINIO,VOLUME_STORAGE dataLayer
    class PROMETHEUS,GRAFANA,ALERTMANAGER,LOKI monitoring
    class BACKUP_SVC,S3_BACKUP backup
    class SOCIAL_APIS,EMAIL_SVC,ANALYTICS external
    class AURIEL_NET,MONITORING_NET,BACKUP_NET network
```

## Docker Compose Configuration

### Production Docker Compose Structure
```yaml
# docker-compose.prod.yml
version: "3.8"

services:
  # Application Services
  postgres:
    image: postgres:15-alpine
    deploy:
      replicas: 1
      resources:
        limits:
          memory: 2G
          cpus: '1.0'
    networks:
      - auriel-network

  redis:
    image: redis:7-alpine
    deploy:
      replicas: 1
      resources:
        limits:
          memory: 512M
          cpus: '0.5'
    networks:
      - auriel-network

  kong:
    image: kong:3.4.0
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 1G
          cpus: '0.5'
    networks:
      - auriel-network

  directus:
    image: directus/directus:10.13.1
    deploy:
      replicas: 1
      resources:
        limits:
          memory: 1G
          cpus: '0.5'
    networks:
      - auriel-network

  ai-worker-video:
    build: ./ai-workers/video
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 4G
          cpus: '2.0'
    networks:
      - auriel-network

networks:
  auriel-network:
    driver: overlay
    attachable: true
```

## Infrastructure Requirements

### Minimum System Requirements
```yaml
Development:
  CPU: 4 cores (8 threads)
  RAM: 16GB
  Storage: 100GB SSD
  GPU: Optional (NVIDIA GTX 1660 or better)

Production:
  CPU: 8 cores (16 threads)
  RAM: 32GB
  Storage: 500GB NVMe SSD
  GPU: NVIDIA RTX 3080 or better
  Network: 1Gbps connection
```

### Container Resource Allocation
```yaml
Resource Distribution:
  PostgreSQL: 2GB RAM, 1 CPU core
  Redis: 512MB RAM, 0.5 CPU core
  Kong API Gateway: 1GB RAM, 0.5 CPU core
  Directus CMS: 1GB RAM, 0.5 CPU core
  AI Workers: 4GB RAM each, 2 CPU cores each
  MCP Server: 512MB RAM, 0.5 CPU core
  Monitoring Stack: 2GB RAM, 1 CPU core
```

## Network Architecture

### Internal Networking
```mermaid
graph TB
    subgraph "Docker Networks"
        subgraph "auriel-network (Bridge)"
            APP_SERVICES[Application Services<br/>Internal Communication]
            API_SERVICES[API Services<br/>Port Exposure]
            DB_SERVICES[Database Services<br/>Internal Only]
        end
        
        subgraph "monitoring-network (Bridge)"
            METRICS[Metrics Collection]
            LOGS[Log Aggregation]
            ALERTS[Alert Management]
        end
        
        subgraph "backup-network (Bridge)"
            BACKUP_PROC[Backup Processes]
            EXTERNAL_STORAGE[External Storage Access]
        end
    end
    
    INTERNET[Internet] --> API_SERVICES
    API_SERVICES --> APP_SERVICES
    APP_SERVICES --> DB_SERVICES
    
    style INTERNET fill:#e3f2fd
    style DB_SERVICES fill:#fff3e0
```

### Port Configuration
```yaml
External Ports (Production):
  80: HTTP Redirect to HTTPS
  443: HTTPS (SSL Termination)
  54321: Supabase API Gateway
  8055: Directus Admin Panel
  3001: Grafana Dashboard

Internal Ports (Container-to-Container):
  5432: PostgreSQL
  6379: Redis
  9000: MinIO Storage
  3001: MCP Server
  4000: Realtime Engine
```

## Deployment Strategies

### 1. Single Server Deployment
```mermaid
graph TB
    subgraph "Single Server"
        NGINX[Nginx Reverse Proxy<br/>SSL Termination]
        DOCKER[Docker Engine<br/>Container Runtime]
        
        subgraph "Application Stack"
            APP_CONTAINERS[Application Containers]
            DATA_CONTAINERS[Data Containers]
            AI_CONTAINERS[AI Processing Containers]
        end
    end
    
    USERS[Users] --> NGINX
    NGINX --> DOCKER
    DOCKER --> APP_CONTAINERS
    DOCKER --> DATA_CONTAINERS
    DOCKER --> AI_CONTAINERS
```

### 2. Multi-Server Deployment
```mermaid
graph TB
    subgraph "Load Balancer Tier"
        LB1[Load Balancer 1]
        LB2[Load Balancer 2]
    end
    
    subgraph "Application Tier"
        APP1[App Server 1<br/>Web + API Services]
        APP2[App Server 2<br/>Web + API Services]
    end
    
    subgraph "AI Processing Tier"
        AI1[AI Server 1<br/>Video + Audio Analysis]
        AI2[AI Server 2<br/>Content Intelligence]
    end
    
    subgraph "Data Tier"
        DB_PRIMARY[(Primary Database)]
        DB_REPLICA[(Read Replica)]
        CACHE[(Redis Cluster)]
    end
    
    USERS[Users] --> LB1
    USERS --> LB2
    LB1 --> APP1
    LB2 --> APP2
    APP1 --> AI1
    APP2 --> AI2
    APP1 --> DB_PRIMARY
    APP2 --> DB_REPLICA
    APP1 --> CACHE
    APP2 --> CACHE
```

## Security Architecture

### Network Security
```yaml
Security Layers:
  1. WAF (Web Application Firewall)
  2. DDoS Protection
  3. SSL/TLS Encryption
  4. JWT Authentication
  5. Rate Limiting
  6. IP Whitelisting
  7. Container Isolation
  8. Database RLS (Row Level Security)
```

### Container Security
```dockerfile
# Security Best Practices
FROM node:18-alpine AS base
RUN addgroup -g 1001 -S nodejs
RUN adduser -S nextjs -u 1001

# Non-root user execution
USER nextjs

# Read-only root filesystem
--read-only

# Security scanning
RUN npm audit
```

## Monitoring & Observability

### Metrics Collection
```yaml
Application Metrics:
  - Request rate and latency
  - Error rates and types
  - Container resource usage
  - Database performance
  - AI processing metrics

Infrastructure Metrics:
  - CPU, RAM, Disk usage
  - Network throughput
  - Container health status
  - Service availability
```

### Logging Architecture
```mermaid
graph LR
    APPS[Application Logs] --> FLUENTD[Fluentd Collector]
    CONTAINERS[Container Logs] --> FLUENTD
    FLUENTD --> LOKI[Loki Storage]
    LOKI --> GRAFANA[Grafana Dashboard]
    
    style APPS fill:#e8f5e8
    style GRAFANA fill:#fce4ec
```

## Backup & Recovery

### Backup Strategy
```yaml
Database Backups:
  - Continuous WAL archiving
  - Daily full backups
  - Hourly incremental backups
  - 30-day retention policy

File Storage Backups:
  - Real-time replication
  - Daily snapshots
  - Cross-region backup
  - 90-day retention policy

Configuration Backups:
  - Docker compose files
  - Environment variables
  - SSL certificates
  - Application configs
```

### Disaster Recovery
```mermaid
graph TB
    FAILURE[Service Failure] --> DETECT[Automated Detection]
    DETECT --> ALERT[Alert Team]
    ALERT --> ASSESS[Assess Impact]
    ASSESS --> RESTORE[Restore from Backup]
    RESTORE --> VERIFY[Verify Functionality]
    VERIFY --> MONITOR[Enhanced Monitoring]
    
    style FAILURE fill:#ffebee
    style MONITOR fill:#e8f5e8
```

## Scalability Considerations

### Horizontal Scaling
- **Stateless Services**: API servers can be scaled horizontally
- **Database Scaling**: Read replicas for query distribution
- **AI Processing**: Independent worker scaling based on demand
- **CDN Integration**: Global content distribution

### Performance Optimization
- **Connection Pooling**: Database connection optimization
- **Caching Strategy**: Multi-layer caching (Redis, CDN, Browser)
- **Async Processing**: Queue-based AI processing
- **Resource Allocation**: Dynamic CPU/GPU allocation

## Cost Optimization

### Resource Management
```yaml
Development Environment:
  Estimated Monthly Cost: $50-100
  - Single server deployment
  - Minimal resource allocation
  - Basic monitoring

Production Environment:
  Estimated Monthly Cost: $500-1000
  - Multi-server deployment
  - Full monitoring stack
  - Backup and disaster recovery
  - CDN and load balancing
```