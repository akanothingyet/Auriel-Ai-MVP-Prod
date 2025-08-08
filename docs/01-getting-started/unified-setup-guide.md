# Auriel AI - Unified Setup Guide

## 🚀 Quick Start (5 Minutes)

Choose your preferred setup method based on your platform and experience level:

### ⚡ Option 1: Automated Setup (Recommended for macOS)
```bash
# Download and run the automated setup script
chmod +x setup_auriel_ai_macos.sh
./setup_auriel_ai_macos.sh
```

### ⚡ Option 2: Docker Quick Start
```bash
# Start all services with Docker
./start_auriel_ai.sh
```

### ⚡ Option 3: Frontend Development Only
```bash
# For UI development without full backend
cd auriel-ai-dashboard-v0-ui-dev
npm install && npm run dev
```

---

## 📋 Prerequisites

### System Requirements
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 20GB free space
- **Platform**: macOS 10.15+, Windows 10+, Ubuntu 18.04+
- **Internet**: Stable connection for downloads

### Required Software

#### All Platforms
- **Git** - Version control ([Download](https://git-scm.com/))
- **Node.js 18+** - JavaScript runtime ([Download](https://nodejs.org/))
- **Docker Desktop** - Container platform ([Download](https://www.docker.com/))

#### macOS Specific
- **Homebrew** - Package manager (auto-installed by script)
- **Xcode Command Line Tools** - Development tools

#### Optional but Recommended
- **VS Code** - Code editor with extensions:
  - ES7+ React/Redux/React-Native snippets
  - Tailwind CSS IntelliSense
  - TypeScript Importer
  - Prettier - Code formatter
  - ESLint

---

## 🛠️ Platform-Specific Setup

### 🍎 macOS Setup (Automated)

**For M4 Max MacBook Pro (Optimal Performance)**

#### Step 1: Clone Repository
```bash
git clone https://github.com/yourusername/auriel-ai-mvp.git
cd auriel-ai-mvp
```

#### Step 2: Run Automated Setup (3 minutes)
```bash
chmod +x setup_auriel_ai_macos.sh
./setup_auriel_ai_macos.sh
```

**What this installs:**
- ✅ Homebrew package manager
- ✅ Docker Desktop and starts it
- ✅ Python 3.11 + dependencies
- ✅ Node.js 20 + MCP CLI
- ✅ FFmpeg for video processing
- ✅ Project structure and environment files

#### Step 3: Start System (1 minute)
```bash
./start_auriel_ai.sh
```

#### Step 4: Verify Access (1 minute)
Navigate to:
- **Directus CMS**: http://localhost:8055/admin
  - Email: `${LEGACY_ADMIN_EMAIL}`
  - Password: `${LEGACY_ADMIN_PASSWORD}`
- **Frontend Dashboard**: http://localhost:3000

### 🐳 Docker Setup (All Platforms)

#### Prerequisites Check
```bash
# Verify Docker is running
docker --version
docker-compose --version

# Ensure Docker has adequate resources
# Minimum: 8GB RAM, 4 CPU cores allocated
```

#### Environment Configuration
```bash
# Copy the main environment file
cp .env.auriel-ai .env

# Or create custom configuration
cp .env.docker .env
```

#### Start All Services
```bash
# Using the convenience script
./start_auriel_ai.sh

# Or manually with Docker Compose
docker-compose -f docker-compose.auriel-ai.yml up -d
```

#### Service Health Check
```bash
# View all running containers
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# Check specific service logs
docker logs auriel-postgres
docker logs auriel-directus
docker logs auriel-mcp-server
```

### 💻 Windows Setup

#### Step 1: Install Prerequisites
1. **Docker Desktop** - Enable WSL2 backend
2. **Git** - Use Git Bash for commands
3. **Node.js** - LTS version from nodejs.org

#### Step 2: Clone and Setup
```bash
# Use Git Bash or PowerShell
git clone https://github.com/yourusername/auriel-ai-mvp.git
cd auriel-ai-mvp

# Copy environment configuration
copy .env.docker .env
```

#### Step 3: Start Services
```bash
# Windows batch file
start.bat

# Or PowerShell
.\start.ps1

# Or Docker commands
docker-compose -f docker-compose.auriel-ai.yml up -d
```

### 🐧 Linux Setup

#### Step 1: Install Docker
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install docker.io docker-compose

# CentOS/RHEL
sudo yum install docker docker-compose

# Start Docker service
sudo systemctl start docker
sudo systemctl enable docker
```

#### Step 2: Setup Project
```bash
git clone https://github.com/yourusername/auriel-ai-mvp.git
cd auriel-ai-mvp
cp .env.docker .env
```

#### Step 3: Start Services
```bash
# Make scripts executable
chmod +x *.sh

# Start system
./start_auriel_ai.sh
```

---

## 🎯 Visual Editor Setup

### Enable Enhanced Visual Editing

#### Step 1: Start Frontend Development Server
```bash
cd auriel-ai-dashboard-v0-ui-dev
npm install
npm run dev
```

#### Step 2: Access Visual Editor
- Navigate to: **http://localhost:3000/editor**
- Click **"Enable Visual Editing"** button
- Look for green "Live Editing Active" indicator

#### Step 3: Start Editing
**What you can edit visually:**
- 📝 Video titles and descriptions
- 🎯 Platform selection (TikTok, Instagram, YouTube)
- 🚀 Viral scores and ratings
- 🏷️ Tags and metadata
- ⏱️ Timing and duration

**Visual feedback:**
- **Blue highlights** on clickable elements
- **Pointer cursor** on editable content
- **Real-time status indicators**
- **Live updates** when changes are made

### Directus Visual Editor Extensions (Optional)
```bash
# If using Docker Directus
docker exec -it auriel-directus cp /path/to/extensions/*.tar.gz /directus/extensions/
docker restart auriel-directus

# Access Directus admin with visual editor
# http://localhost:8055/admin
```

---

## 🌐 Service URLs and Access

### Local Development Services
| Service | URL | Purpose |
|---------|-----|---------|
| **Frontend Dashboard** | http://localhost:3000 | Main user interface |
| **Visual Editor** | http://localhost:3000/editor | Enhanced visual editing |
| **Directus CMS** | http://localhost:8055 | Content management |
| **Supabase Studio** | http://localhost:54323 | Database management |
| **Kong API Gateway** | http://localhost:54321 | API routing |
| **MCP HTTP Bridge** | http://localhost:8765 | AI model integration |

### Database Access
| Service | Host | Port | Credentials |
|---------|------|------|-------------|
| **PostgreSQL** | localhost | 5432 | postgres / ${APP_SECRET} |
| **Redis** | localhost | 6379 | Password: AurielRedis2024 |

### Authentication Credentials

#### Directus Admin Access
- **Email**: `${LEGACY_ADMIN_EMAIL}`
- **Password**: `${LEGACY_ADMIN_PASSWORD}`
- **Admin**: `${ADMIN_EMAIL}` / `${APP_SECRET}Admin!`

#### Development Login (Frontend)
- **Email**: Any email (e.g., `demo@aurielai.com`)
- **Password**: Any password
- **Note**: Mock authentication for development

---

## 📁 Project Structure

```
auriel-ai-mvp/
├── 📁 auriel-ai-dashboard-v0-ui-dev/    # Frontend application
│   ├── 📁 app/                          # Next.js pages
│   │   ├── 📁 (dashboard)/              # Dashboard routes
│   │   ├── 📁 editor/                   # Visual editor
│   │   ├── 📁 upload/                   # Video upload
│   │   ├── 📁 videos/                   # Video management
│   │   └── 📁 clips/                    # Clip management
│   ├── 📁 components/                   # React components
│   ├── 📁 lib/                          # Utility functions
│   └── 📄 package.json                  # Dependencies
├── 📁 src/                              # Backend Python services
│   ├── 📁 agents/ai_ml/                 # AI/ML systems
│   ├── 📁 core/                         # Core services
│   └── 📁 api/                          # API endpoints
├── 📁 directus/                         # Directus configuration
├── 📁 mcp-server/                       # MCP server
├── 📁 supabase/                         # Supabase functions
├── 📁 scripts/                          # Deployment scripts
├── 📄 docker-compose.auriel-ai.yml      # Docker services
├── 📄 .env.auriel-ai                    # Environment config
└── 📄 setup_auriel_ai_macos.sh          # Setup script
```

---

## 🧪 Testing Your Setup

### Basic Functionality Test

#### 1. Services Health Check
```bash
# Check all Docker containers
docker ps

# Test database connection
docker exec auriel-postgres psql -U postgres -c "SELECT 1"

# Check Directus API
curl http://localhost:8055/server/ping

# Test MCP server
curl http://localhost:8765/health
```

#### 2. Frontend Test
- ✅ Navigate to http://localhost:3000
- ✅ Login with any credentials
- ✅ Access dashboard sections
- ✅ Upload interface loads

#### 3. Visual Editor Test
- ✅ Go to http://localhost:3000/editor
- ✅ Toggle visual editing on/off
- ✅ Click on editable elements
- ✅ Check browser console for errors

#### 4. Video Processing Test
```bash
# Run the video processing test
python generate_clips_consistent.py
```

**Expected results:**
- ✅ Downloads source video (105.6 MB)
- ✅ Generates 3 clips successfully
- ✅ Uploads clips to Directus
- ✅ Shows success message with file IDs

### Performance Verification

#### System Metrics
- ✅ Startup time: < 2 minutes
- ✅ Clip generation: ~2 minutes for 3 clips
- ✅ Memory usage: < 8GB total
- ✅ UI responses: < 100ms

#### Quality Settings Verification
- ✅ Video Quality: 80
- ✅ CRF: 23
- ✅ Preset: medium
- ✅ Resolution: 1080x1920 (9:16) for all platforms

---

## 🔧 Available Scripts and Commands

### Frontend Development
| Command | Description |
|---------|-------------|
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm run start` | Start production server |
| `npm run lint` | Run code linting |
| `npm run type-check` | Check TypeScript types |

### System Management
| Command | Description |
|---------|-------------|
| `./start_auriel_ai.sh` | Start all services |
| `./stop_auriel_ai.sh` | Stop all services |
| `./reset_database.sh` | Reset database |
| `./view_logs.sh` | View system logs |

### Docker Operations
| Command | Description |
|---------|-------------|
| `docker ps` | List running containers |
| `docker logs <container>` | View container logs |
| `docker restart <container>` | Restart specific service |
| `docker-compose down -v` | Stop and remove all data |

---

## 🐛 Troubleshooting

### Common Setup Issues

#### Port Conflicts
**Symptoms**: Services fail to start with port binding errors

**Solution**:
```bash
# Windows
netstat -ano | findstr :3000
taskkill /PID [PID] /F

# macOS/Linux
lsof -ti:3000 | xargs kill -9

# Alternative: Use different ports
npm run dev -- -p 3001
```

#### Docker Issues
**Symptoms**: Docker containers won't start or are unhealthy

**Diagnosis**:
```bash
# Check Docker status
docker ps
docker system df

# View container logs
docker logs auriel-postgres
docker logs auriel-directus

# Check resource allocation
# Ensure Docker has 8GB+ RAM allocated
```

**Solutions**:
```bash
# Restart Docker Desktop
# Increase Docker resources
# Clear Docker cache
docker system prune -f

# Complete rebuild
docker-compose down -v
docker-compose up -d --build
```

#### Node.js/npm Issues
**Symptoms**: Module not found, version errors

**Solutions**:
```bash
# Check Node.js version (should be 18+)
node --version

# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install

# Clear Next.js cache
npm run clean
```

#### Database Connection Issues
**Symptoms**: Cannot connect to PostgreSQL or Redis

**Diagnosis**:
```bash
# Test PostgreSQL
docker exec auriel-postgres psql -U postgres -l

# Test Redis
docker exec auriel-redis redis-cli ping

# Check network
docker network inspect auriel-ai-mvp_auriel-network
```

**Solutions**:
- Verify containers are healthy
- Check environment variables
- Restart database containers
- Verify network connectivity

### Visual Editor Issues

#### Editor Not Initializing
**Symptoms**: Visual editing toggle doesn't work

**Solutions**:
- ✅ Check `.env.local` file exists with correct Directus URL
- ✅ Verify Next.js dev server is running
- ✅ Clear browser cache and refresh

#### Editable Elements Not Responding
**Solutions**:
- ✅ Ensure "Enable Visual Editing" button was clicked
- ✅ Look for green "Live Editing Active" indicator
- ✅ Check browser console for JavaScript errors

#### Connection to Directus Failed
**Solutions**:
- ✅ Verify Directus is running: http://localhost:8055
- ✅ Check CORS settings in Directus
- ✅ Test Directus API directly

### Performance Issues

#### Slow Video Processing
**Symptoms**: Clip generation takes >5 minutes

**Solutions**:
- Close unnecessary applications
- Verify adequate RAM (8GB+ available)
- Check for antivirus interference
- Use SSD storage for best performance
- Monitor with Activity Monitor (macOS) or Task Manager (Windows)

#### UI Responsiveness
**Symptoms**: Dashboard loads slowly, UI lag

**Solutions**:
- Clear browser cache
- Disable browser extensions
- Check network connectivity
- Verify frontend build is optimized

---

## 🚀 Production Deployment

### Environment Preparation
```bash
# Create production environment file
cp .env.docker .env.production

# Update production values
# - Change all passwords
# - Use production URLs
# - Enable security features
```

### Build and Deploy
```bash
# Build frontend for production
cd auriel-ai-dashboard-v0-ui-dev
npm run build

# Start production services
docker-compose -f docker-compose.production.yml up -d
```

### Deployment Options
- **Docker**: Use included production compose file
- **Vercel**: Connect GitHub repository for frontend
- **Cloud providers**: AWS, GCP, Azure with Docker
- **Self-hosted**: VPS with Docker and reverse proxy

---

## 🔒 Security Considerations

### Development Security
- Default passwords are for development only
- Change all credentials before production
- Use environment-specific `.env` files
- Never commit `.env` files to version control

### Production Security
- Use strong, unique passwords for all services
- Enable firewall rules for exposed ports
- Use HTTPS with SSL certificates
- Implement rate limiting
- Regular security updates

---

## 📞 Support and Resources

### Getting Help
1. **Check this unified setup guide**
2. **Review service-specific logs**
3. **Check GitHub Issues**
4. **Consult integration documentation**

### Documentation Resources
- **API Reference**: `/docs/07-reference/api-reference-guide.md`
- **Architecture**: `/docs/02-architecture/`
- **Database Schema**: `/docs/07-reference/database-schema-documentation.md`
- **Troubleshooting**: `/docs/06-operations/troubleshooting-guide.md`

### Support Channels
- **GitHub Issues**: Technical problems and bugs
- **Documentation**: All `.md` files in `/docs/`
- **Community**: Project discussions and questions

---

## 🎯 Next Steps After Setup

### Immediate Actions
1. **✅ Verify all services are healthy**
2. **✅ Test video upload and processing**
3. **✅ Explore the visual editor interface**
4. **✅ Review the dashboard features**

### Development Workflow
1. **Frontend Development**: Use visual editor for content management
2. **Backend Integration**: Connect with AI processing systems
3. **Testing**: Run comprehensive tests regularly
4. **Deployment**: Follow production deployment guide

### Feature Exploration
- **🎬 Video Management**: Upload, process, and organize videos
- **🤖 AI Features**: 52 intelligence systems for viral prediction
- **📊 Analytics**: Performance metrics and insights
- **👥 Team Collaboration**: Multi-user editing and workflows

---

## 📄 Environment Variables Reference

### Core Configuration (.env.auriel-ai)
```env
# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=auriel_ai_db
POSTGRES_USER=hudsonmolthan
POSTGRES_PASSWORD=${DB_PASSWORD}

# Directus
DIRECTUS_URL=http://localhost:8055/
DIRECTUS_TOKEN=${JWT_SECRET}

# Supabase
SUPABASE_URL=https://ryaslcbcnlufyrrszusg.supabase.co/
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# AI Processing
AI_SYSTEM_VERSION=1.0
PROCESSING_TIMEOUT=300
MAX_CONCURRENT_JOBS=5
```

### Video Processing Parameters
```env
# Quality Settings
AURIEL_VIDEO_QUALITY=80
AURIEL_VIDEO_CRF=23
AURIEL_VIDEO_PRESET=medium

# Platform Resolutions (9:16 vertical)
AURIEL_TIKTOK_RESOLUTION=1080:1920
AURIEL_YOUTUBE_RESOLUTION=1080:1920
AURIEL_INSTAGRAM_RESOLUTION=1080:1920
```

---

## 🙏 Credits and Acknowledgments

### Built With
- **Next.js 15** - React framework
- **Directus 10** - Headless CMS
- **Supabase** - Backend-as-a-Service
- **PostgreSQL** - Primary database
- **Redis** - Caching and queues
- **Docker** - Containerization
- **Tailwind CSS** - Styling framework
- **TypeScript** - Type safety

### Key Features
- **52 AI Intelligence Systems** for comprehensive video analysis
- **Professional Visual Editor** with click-to-edit functionality
- **Real-time Collaboration** for team workflows
- **Multi-platform Optimization** for TikTok, Instagram, YouTube
- **Automated Clip Generation** with viral prediction scoring

---

**🎉 Congratulations! You now have Auriel AI running with full visual editing capabilities.**

**Quick verification:** Navigate to http://localhost:3000/editor and start editing content visually!

For advanced configuration, AI system integration, and team collaboration features, see the specialized documentation in `/docs/`.