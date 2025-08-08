#!/bin/bash

# Auriel AI Docker Setup Packaging Script
# This script creates a shareable package of your Docker setup

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PACKAGE_NAME="auriel-ai-docker-package"
OUTPUT_DIR="${PROJECT_ROOT}/${PACKAGE_NAME}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}🚀 Auriel AI Docker Setup Packager${NC}"
echo "===================================="

# Function to copy files while excluding sensitive data
copy_filtered() {
    local src=$1
    local dest=$2
    
    if [ -d "$src" ]; then
        rsync -av --exclude='.env' \
                  --exclude='*.log' \
                  --exclude='__pycache__' \
                  --exclude='.git' \
                  --exclude='node_modules' \
                  --exclude='*.pyc' \
                  --exclude='venv' \
                  --exclude='data/uploads/*' \
                  --exclude='data/processed/*' \
                  "$src" "$dest"
    elif [ -f "$src" ]; then
        cp "$src" "$dest"
    fi
}

# Step 1: Create package directory
echo -e "${BLUE}Creating package directory...${NC}"
rm -rf "$OUTPUT_DIR"
mkdir -p "$OUTPUT_DIR"

# Step 2: Copy Docker configuration
echo -e "${BLUE}Copying Docker configuration...${NC}"
copy_filtered "${PROJECT_ROOT}/docker" "${OUTPUT_DIR}/"
copy_filtered "${PROJECT_ROOT}/docker-compose.yml" "${OUTPUT_DIR}/"
copy_filtered "${PROJECT_ROOT}/docker-compose.production.yml" "${OUTPUT_DIR}/" 2>/dev/null || true

# Step 3: Copy deployment files
echo -e "${BLUE}Copying deployment files...${NC}"
mkdir -p "${OUTPUT_DIR}/deployment"
copy_filtered "${PROJECT_ROOT}/deployment/docker" "${OUTPUT_DIR}/deployment/"

# Step 4: Copy source code (needed for building images)
echo -e "${BLUE}Copying source code...${NC}"
mkdir -p "${OUTPUT_DIR}/src"
copy_filtered "${PROJECT_ROOT}/src" "${OUTPUT_DIR}/"

# Step 5: Copy configuration templates
echo -e "${BLUE}Copying configuration files...${NC}"
mkdir -p "${OUTPUT_DIR}/config"
copy_filtered "${PROJECT_ROOT}/config" "${OUTPUT_DIR}/"

# Step 6: Copy requirements
echo -e "${BLUE}Copying requirements...${NC}"
cp "${PROJECT_ROOT}/requirements.txt" "${OUTPUT_DIR}/"
copy_filtered "${PROJECT_ROOT}/requirements" "${OUTPUT_DIR}/"

# Step 7: Copy MCP server if exists
if [ -d "${PROJECT_ROOT}/mcp-server" ]; then
    echo -e "${BLUE}Copying MCP server...${NC}"
    copy_filtered "${PROJECT_ROOT}/mcp-server" "${OUTPUT_DIR}/"
fi

# Step 8: Create environment template
echo -e "${BLUE}Creating environment template...${NC}"
if [ -f "${PROJECT_ROOT}/.env" ]; then
    # Create a sanitized version
    sed 's/=.*/=YOUR_VALUE_HERE/' "${PROJECT_ROOT}/.env" > "${OUTPUT_DIR}/.env.template"
else
    cp "${PROJECT_ROOT}/.env.template" "${OUTPUT_DIR}/.env.template"
fi

# Step 9: Create data directories
echo -e "${BLUE}Creating data directory structure...${NC}"
mkdir -p "${OUTPUT_DIR}/data/uploads"
mkdir -p "${OUTPUT_DIR}/data/processed"
mkdir -p "${OUTPUT_DIR}/logs"

# Step 10: Create setup instructions
echo -e "${BLUE}Creating setup instructions...${NC}"
cat > "${OUTPUT_DIR}/SETUP_INSTRUCTIONS.md" << 'EOF'
# Auriel AI Docker Setup Instructions

## Prerequisites
- Docker Desktop (with at least 16GB RAM allocated)
- Docker Compose v2.x
- 50GB free disk space
- Git (optional, for updates)

## Quick Start Guide

### 1. Extract the Package
Extract this package to your desired location.

### 2. Configure Environment
```bash
cd auriel-ai-docker-package
cp .env.template .env
```

Edit the `.env` file and set these required values:
- `ADMIN_EMAIL`: Your admin email
- `ADMIN_PASSWORD`: Secure admin password
- `POSTGRES_PASSWORD`: Database password
- `REDIS_PASSWORD`: Redis password
- `JWT_SECRET`: 32+ character secret
- `DIRECTUS_KEY`: 32+ character key
- `DIRECTUS_SECRET`: 32+ character secret
- `MINIO_ROOT_PASSWORD`: MinIO password

### 3. Start Services
```bash
cd docker
chmod +x deploy.sh
./deploy.sh start
```

### 4. Verify Installation
Wait about 2-3 minutes for all services to start, then check:
```bash
./deploy.sh status
./deploy.sh health
```

## Service Access Points

Once running, access your services at:
- **Main Application**: http://localhost:5003
- **Directus CMS**: http://localhost:8055
- **Supabase Studio**: http://localhost:54323
- **MinIO Console**: http://localhost:9001
- **Grafana** (if monitoring enabled): http://localhost:3001

## Default Credentials

### Directus
- Email: Use the ADMIN_EMAIL from your .env
- Password: Use the ADMIN_PASSWORD from your .env

### Grafana (if enabled)
- Username: admin
- Password: Set in GRAFANA_ADMIN_PASSWORD in .env

## Managing Services

### View logs
```bash
./deploy.sh logs
./deploy.sh logs --service postgres --follow
```

### Stop services
```bash
./deploy.sh stop
```

### Restart services
```bash
./deploy.sh restart
```

### Update services
```bash
./deploy.sh update
```

## Troubleshooting

### Port Conflicts
If you get "port already in use" errors:
1. Check what's using the port: `lsof -i :PORT_NUMBER`
2. Either stop the conflicting service or change the port in docker-compose.yml

### Database Connection Issues
```bash
# Check PostgreSQL logs
./deploy.sh logs --service postgres

# Test database connection
docker exec -it auriel-postgres psql -U postgres -d auriel_ai_db -c "SELECT 1;"
```

### Memory Issues
1. Increase Docker Desktop memory allocation
2. Reduce service counts in docker-compose.yml
3. Use `docker system prune` to clean up

### Service Not Starting
1. Check logs: `./deploy.sh logs --service SERVICE_NAME`
2. Verify environment variables are set correctly
3. Ensure all required directories exist

## Production Deployment

For production deployment with security hardening:
```bash
./deploy.sh start --env production --profile production
```

## Monitoring Setup

To enable monitoring (Prometheus + Grafana):
```bash
./deploy.sh start --profile monitoring
```

## Support

For issues or questions:
1. Check the logs first
2. Review the troubleshooting section
3. Ensure all prerequisites are met
4. Verify environment variables

## Data Persistence

All data is stored in Docker volumes. To backup:
```bash
./deploy.sh backup
```

To completely reset (WARNING: Deletes all data):
```bash
./deploy.sh reset
```
EOF

# Step 11: Create quick setup script
echo -e "${BLUE}Creating quick setup script...${NC}"
cat > "${OUTPUT_DIR}/quick-setup.sh" << 'EOF'
#!/bin/bash

# Auriel AI Quick Setup Script

set -e

echo "🚀 Auriel AI Docker Quick Setup"
echo "==============================="

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Check Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed${NC}"
    echo "Please install Docker Desktop from https://docker.com"
    exit 1
fi

# Check Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose is not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Prerequisites check passed${NC}"

# Setup environment
if [ ! -f .env ]; then
    echo -e "${BLUE}Setting up environment...${NC}"
    cp .env.template .env
    echo -e "${YELLOW}Please edit .env file with your configuration${NC}"
    echo "Required values:"
    echo "  - ADMIN_EMAIL"
    echo "  - ADMIN_PASSWORD"
    echo "  - POSTGRES_PASSWORD"
    echo "  - JWT_SECRET (32+ chars)"
    echo "  - DIRECTUS_KEY (32+ chars)"
    echo "  - DIRECTUS_SECRET (32+ chars)"
    echo ""
    read -p "Press Enter when you've updated .env file..."
fi

# Make scripts executable
chmod +x docker/deploy.sh

# Start deployment
echo -e "${BLUE}Starting services...${NC}"
cd docker
./deploy.sh start

echo -e "${GREEN}✅ Setup complete!${NC}"
echo ""
echo "Services are starting up. This may take 2-3 minutes."
echo ""
echo "Access your services at:"
echo "  📱 Main App: http://localhost:5003"
echo "  🎨 Directus: http://localhost:8055"
echo "  🗄️ Supabase: http://localhost:54323"
echo ""
echo "To check status: cd docker && ./deploy.sh status"
echo "To view logs: cd docker && ./deploy.sh logs"
EOF

chmod +x "${OUTPUT_DIR}/quick-setup.sh"

# Step 12: Create .gitignore
echo -e "${BLUE}Creating .gitignore...${NC}"
cat > "${OUTPUT_DIR}/.gitignore" << 'EOF'
.env
*.log
__pycache__/
*.pyc
.DS_Store
node_modules/
venv/
.venv/
data/uploads/*
data/processed/*
!data/uploads/.gitkeep
!data/processed/.gitkeep
*.tar
*.tar.gz
*.zip
EOF

# Step 13: Add .gitkeep files
touch "${OUTPUT_DIR}/data/uploads/.gitkeep"
touch "${OUTPUT_DIR}/data/processed/.gitkeep"

# Step 14: Create package info
echo -e "${BLUE}Creating package info...${NC}"
cat > "${OUTPUT_DIR}/PACKAGE_INFO.txt" << EOF
Auriel AI Docker Package
Created: $(date)
Version: ${TIMESTAMP}

This package contains everything needed to deploy Auriel AI using Docker.

Contents:
- Docker configuration files
- Docker Compose setup
- Source code for building images
- Configuration templates
- Setup scripts
- Documentation

To get started, see SETUP_INSTRUCTIONS.md
EOF

# Step 15: Optional - Save Docker images
read -p "Do you want to export Docker images? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${BLUE}Exporting Docker images...${NC}"
    
    # Get list of auriel images
    IMAGES=$(docker images --format "{{.Repository}}:{{.Tag}}" | grep auriel || true)
    
    if [ -n "$IMAGES" ]; then
        docker save $IMAGES -o "${OUTPUT_DIR}/auriel-images.tar"
        echo -e "${GREEN}✓ Images exported to auriel-images.tar${NC}"
        
        # Add import instructions
        cat >> "${OUTPUT_DIR}/SETUP_INSTRUCTIONS.md" << 'EOF'

## Using Pre-built Images (Optional)

If auriel-images.tar is included:
```bash
docker load -i auriel-images.tar
```
This will skip the build process and use pre-built images.
EOF
    else
        echo -e "${YELLOW}No Auriel images found to export${NC}"
    fi
fi

# Step 16: Create archive
echo -e "${BLUE}Creating archive...${NC}"
cd "${PROJECT_ROOT}"
tar -czf "auriel-docker-setup-${TIMESTAMP}.tar.gz" "${PACKAGE_NAME}/"
zip -r "auriel-docker-setup-${TIMESTAMP}.zip" "${PACKAGE_NAME}/" >/dev/null 2>&1

echo -e "${GREEN}✅ Package created successfully!${NC}"
echo ""
echo "📦 Output files:"
echo "  - ${OUTPUT_DIR}/ (directory)"
echo "  - auriel-docker-setup-${TIMESTAMP}.tar.gz"
echo "  - auriel-docker-setup-${TIMESTAMP}.zip"
echo ""
echo "📤 Share either the .tar.gz or .zip file with your friend"
echo "📖 They should follow SETUP_INSTRUCTIONS.md to get started"