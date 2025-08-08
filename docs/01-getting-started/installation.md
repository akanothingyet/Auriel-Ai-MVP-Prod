# Installation Guide

This guide provides complete setup instructions for Auriel AI on all supported platforms.

## System Requirements

Before installing, ensure your system meets the [requirements](requirements.md).

## Platform-Specific Installation

### macOS (Recommended)

#### Prerequisites
```bash
# Install Homebrew (if not already installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install required tools
brew install docker docker-compose python@3.11 node@20 ffmpeg git
```

#### Installation
```bash
# 1. Clone the repository
git clone https://github.com/your-org/auriel-ai-mvp.git
cd auriel-ai-mvp

# 2. Make setup script executable
chmod +x setup_auriel_ai_macos.sh

# 3. Run setup script
./setup_auriel_ai_macos.sh

# 4. Start the system
./start_auriel_ai.sh
```

### Linux (Ubuntu/Debian)

#### Prerequisites
```bash
# Update package list
sudo apt update

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install other dependencies
sudo apt install -y python3.11 python3-pip nodejs npm ffmpeg git

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

#### Installation
```bash
# 1. Clone the repository
git clone https://github.com/your-org/auriel-ai-mvp.git
cd auriel-ai-mvp

# 2. Make setup script executable
chmod +x setup_auriel_ai_linux.sh

# 3. Run setup script
./setup_auriel_ai_linux.sh

# 4. Start the system
./start_auriel_ai.sh
```

### Windows

#### Prerequisites
1. **Install Docker Desktop**: Download from [docker.com](https://www.docker.com/products/docker-desktop)
2. **Install Python 3.11+**: Download from [python.org](https://www.python.org/downloads/)
3. **Install Node.js 20+**: Download from [nodejs.org](https://nodejs.org/)
4. **Install Git**: Download from [git-scm.com](https://git-scm.com/)
5. **Install FFmpeg**: Download from [ffmpeg.org](https://ffmpeg.org/download.html)

#### Installation
```powershell
# 1. Clone the repository
git clone https://github.com/your-org/auriel-ai-mvp.git
cd auriel-ai-mvp

# 2. Run setup script
.\setup_auriel_ai_windows.ps1

# 3. Start the system
.\start_auriel_ai.bat
```

## Configuration

### Environment Variables

The setup script creates a `.env` file with default values. Key variables to customize:

```env
# Database Configuration
POSTGRES_PASSWORD=your-secure-password
POSTGRES_DB=auriel_ai_db
DB_HOST=localhost
DB_PORT=5432

# Redis Configuration  
REDIS_PASSWORD=your-redis-password

# Directus Configuration
DIRECTUS_ADMIN_EMAIL=admin@auriel.ai
DIRECTUS_ADMIN_PASSWORD=your-admin-password
DIRECTUS_SECRET=your-directus-secret

# API Keys (required for full functionality)
OPENAI_API_KEY=your-openai-key
ANTHROPIC_API_KEY=your-anthropic-key

# Processing Settings
VIDEO_MAX_SIZE=500MB
PROCESSING_TIMEOUT=600
CLIP_MAX_DURATION=60
```

### Custom Configuration

For advanced configuration, modify these files:

- **`docker-compose.yml`** - Service configuration
- **`directus/config.json`** - Directus settings
- **`configs/ai_config.json`** - AI system configuration

## Verification

After installation, verify everything is working:

```bash
# Check all services are running
docker ps

# Expected output:
# auriel-postgres    (healthy)
# auriel-redis       (healthy)
# auriel-directus    (healthy)
# auriel-mcp         (healthy)

# Test database connection
python test_simple_connection.py

# Test MCP server
curl http://localhost:3001/health

# Access Directus admin panel
open http://localhost:8055/admin
```

## Troubleshooting Installation

### Docker Issues
```bash
# Docker daemon not running
sudo systemctl start docker  # Linux
# or start Docker Desktop     # macOS/Windows

# Permission denied (Linux)
sudo usermod -aG docker $USER
newgrp docker
```

### Port Conflicts
```bash
# Check what's using a port
lsof -i :8055  # macOS/Linux
netstat -ano | findstr :8055  # Windows

# Change ports in docker-compose.yml if needed
```

### Python Dependencies
```bash
# Install Python dependencies manually if needed
pip install -r requirements.txt

# For macOS with Apple Silicon
pip install --no-cache-dir -r requirements.txt
```

### FFmpeg Issues
```bash
# Test FFmpeg installation
ffmpeg -version

# Install on macOS
brew install ffmpeg

# Install on Ubuntu
sudo apt install ffmpeg

# Windows: Download and add to PATH
```

## GPU Support (Optional)

For faster AI processing with GPU acceleration:

### NVIDIA GPU (Linux/Windows)
```bash
# Install NVIDIA Docker runtime
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker
```

### Apple Silicon (macOS)
GPU support is automatically enabled through Metal Performance Shaders.

## Next Steps

After successful installation:

1. **[Quick Start Guide](quick-start.md)** - Process your first video
2. **[Configuration Guide](../02-guides/deployment.md)** - Optimize for your environment  
3. **[API Documentation](../03-api/reference.md)** - Integrate with your applications

## Getting Help

- **Common Issues**: [Troubleshooting Guide](../02-guides/troubleshooting.md)
- **Community**: [GitHub Discussions](https://github.com/your-org/auriel-ai-mvp/discussions)
- **Issues**: [GitHub Issues](https://github.com/your-org/auriel-ai-mvp/issues)