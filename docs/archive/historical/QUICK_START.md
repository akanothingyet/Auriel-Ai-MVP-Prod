# 🚀 Auriel AI Quick Start Guide

Get Auriel AI up and running in under 5 minutes! This guide provides the fastest path to a working system.

## ✅ Prerequisites Checklist

Before starting, ensure you have:

- [ ] **Docker Desktop** (v4.0+ with Docker Compose v2.0+)
- [ ] **Node.js** (v18+ with npm/yarn)
- [ ] **Python** (v3.10+ with pip)
- [ ] **Git** (for cloning the repository)
- [ ] **FFmpeg** (for video processing)
- [ ] **8GB+ RAM** available
- [ ] **10GB+ disk space**

### Quick Install Commands

```bash
# macOS (using Homebrew)
brew install docker node python ffmpeg

# Ubuntu/Debian
sudo apt update && sudo apt install docker.io docker-compose nodejs npm python3 python3-pip ffmpeg

# Windows (using Chocolatey)
choco install docker-desktop nodejs python ffmpeg
```

## 🏃 Step-by-Step Setup

### 1️⃣ Clone & Navigate
```bash
git clone https://github.com/aurielai/auriel-ai-mvp-mvp.git
cd auriel-ai-mvp-mvp
```

### 2️⃣ Environment Configuration
```bash
# Copy environment template
cp .env.template .env

# Edit with your credentials (required fields marked)
nano .env  # or use your preferred editor
```

### 3️⃣ Start Core Services
```bash
# Start all services with Docker Compose
docker-compose up -d

# Wait for services to initialize (takes ~2-3 minutes)
docker-compose logs -f | grep "Ready"
```

### 4️⃣ Install Dependencies
```bash
# Python dependencies
pip install -r requirements.txt

# Node.js dependencies (for UI)
cd auriel-ai-dashboard-v0-ui-dev
npm install
cd ..
```

### 5️⃣ Initialize Database
```bash
# Run migrations and seed data
python scripts/setup-supabase-selfhosted.sh
```

### 6️⃣ Start Application
```bash
# Terminal 1: Start backend services
python src/core/startup/startup_orchestrator.py

# Terminal 2: Start frontend (in new terminal)
cd auriel-ai-dashboard-v0-ui-dev
npm run dev
```

## ✨ Verification Steps

### Check Service Health
```bash
# All services should show "healthy"
docker-compose ps

# Test API endpoint
curl http://localhost:8000/api/health

# Expected response: {"status": "healthy", "ai_systems": 52}
```

### Access Web Interface
- **Dashboard**: http://localhost:3000
- **Directus Admin**: http://localhost:8055 (admin@auriel.ai)
- **API Docs**: http://localhost:8000/docs

### Test Video Upload
1. Navigate to http://localhost:3000/upload
2. Drag & drop a test video (MP4 recommended)
3. Monitor processing progress
4. View AI-generated clips at http://localhost:3000/videos

## 🔧 Common Issues & Solutions

### Docker Issues
```bash
# If services fail to start
docker-compose down -v
docker system prune -a
docker-compose up -d --build

# Permission errors
sudo usermod -aG docker $USER
newgrp docker
```

### Database Connection
```bash
# Reset database if needed
docker-compose exec postgres psql -U postgres -c "DROP DATABASE IF EXISTS auriel_ai;"
docker-compose exec postgres psql -U postgres -c "CREATE DATABASE auriel_ai;"
python scripts/setup-supabase-selfhosted.sh
```

### Port Conflicts
```bash
# Check if ports are in use
lsof -i :3000,8000,8055,5432,6379

# Kill conflicting processes
kill -9 $(lsof -t -i:PORT_NUMBER)
```

### Memory Issues
```bash
# Increase Docker memory (Docker Desktop → Settings → Resources)
# Recommended: 8GB RAM, 4 CPUs

# Check current usage
docker stats
```

## 📚 Next Steps

- **Full Documentation**: See `/docs/01-getting-started/README.md`
- **AI System Details**: Check `/docs/02-architecture/ai-systems.md`
- **Development Guide**: Read `/docs/03-development/README.md`
- **Production Deploy**: Follow `/docs/04-deployment/README.md`

## 🆘 Need Help?

- **Logs**: `docker-compose logs -f [service-name]`
- **Debug Mode**: Set `DEBUG=true` in `.env`
- **Support**: Create issue at https://github.com/aurielai/auriel-ai-mvp-mvp/issues

---

🎉 **Success!** You should now have Auriel AI running locally. Upload a video to see the AI magic! 🎬✨