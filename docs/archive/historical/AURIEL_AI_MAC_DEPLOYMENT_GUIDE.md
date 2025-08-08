# 🚀 Auriel AI Docker Deployment Guide for Mac
## Complete Step-by-Step Instructions

---

## 📋 Pre-Deployment Checklist

Before starting, ensure you have:
- [ ] macOS 11 Big Sur or later
- [ ] At least 8GB RAM (16GB recommended)
- [ ] 20GB free disk space
- [ ] Admin access to your Mac
- [ ] Stable internet connection

---

## 📦 Step 1: Install Docker Desktop

1. **Download Docker Desktop**
   ```
   https://www.docker.com/products/docker-desktop/
   ```
   - Click "Download for Mac"
   - Choose the right version:
     - **Apple Silicon** (M1/M2/M3 Macs)
     - **Intel** (Older Macs)

2. **Install Docker Desktop**
   - Open the downloaded `.dmg` file
   - Drag Docker to Applications folder
   - Open Docker from Applications
   - Follow the setup wizard

3. **Configure Docker Resources**
   - Click Docker icon in menu bar → Settings
   - Go to **Resources** → **Advanced**
   - Set:
     - CPUs: 4 (minimum 2)
     - Memory: 4GB (minimum)
     - Swap: 1GB
     - Disk: 60GB
   - Click "Apply & Restart"

4. **Verify Docker Installation**
   ```bash
   docker --version
   docker-compose --version
   ```

---

## 📥 Step 2: Extract the Package

1. **Download the Package**
   - Save `auriel-ai-docker-package-mac-complete.zip` to Downloads

2. **Open Terminal**
   - Press `Cmd + Space`
   - Type "Terminal"
   - Press Enter

3. **Navigate to Downloads**
   ```bash
   cd ~/Downloads
   ```

4. **Extract the Package**
   ```bash
   unzip auriel-ai-docker-package-mac-complete.zip
   ```

5. **Enter the Directory**
   ```bash
   cd auriel-ai-docker-package-mac
   ```

6. **List Files** (verify extraction)
   ```bash
   ls -la
   ```
   You should see:
   - docker-compose.production.yml
   - docker-compose.core.yml
   - setup-docker.sh
   - troubleshoot.sh
   - README.md
   - etc.

---

## 🔧 Step 3: Prepare the Environment

1. **Make Scripts Executable**
   ```bash
   chmod +x *.sh
   ```

2. **Check Current Directory**
   ```bash
   pwd
   ```
   Should show: `/Users/[your-username]/Downloads/auriel-ai-docker-package-mac`

3. **Create Project Directory** (optional but recommended)
   ```bash
   mkdir -p ~/Projects/auriel-ai
   cp -r ./* ~/Projects/auriel-ai/
   cd ~/Projects/auriel-ai
   ```

---

## 🚀 Step 4: Run the Setup Script

1. **Start the Setup**
   ```bash
   ./setup-docker.sh
   ```

2. **Follow the Prompts**
   - The script will check Docker installation ✓
   - Create `.env` file from template ✓
   - **IMPORTANT**: When prompted, edit the `.env` file

3. **Configure Environment Variables**
   
   The script will open `.env` in your editor. Update these values:
   
   ```bash
   # Database (use strong passwords!)
   POSTGRES_PASSWORD=AurielDB2024!Strong
   POSTGRES_USER=postgres
   
   # Redis
   REDIS_PASSWORD=AurielRedis2024!Strong
   
   # Directus CMS
   DIRECTUS_KEY=your-random-key-at-least-32-characters-long
   DIRECTUS_SECRET=your-random-secret-at-least-32-characters-long
   ADMIN_EMAIL=your-email@example.com
   ADMIN_PASSWORD=YourAdminPassword2024!
   
   # JWT
   JWT_SECRET=your-jwt-secret-at-least-32-characters-long
   
   # Grafana
   GRAFANA_ADMIN_PASSWORD=GrafanaAdmin2024!
   ```
   
   **Password Requirements:**
   - At least 12 characters
   - Mix of letters, numbers, symbols
   - No spaces
   - Unique for each service

4. **Save and Continue**
   - Save the file (`Cmd + S`)
   - Close the editor
   - Press Enter in Terminal to continue

5. **Choose Deployment Type**
   ```
   Which deployment would you like to start?
   1) Production (Full stack with monitoring)
   2) Core (Database and Redis only)
   3) Custom (You choose the compose file)
   ```
   - Type `1` for full deployment
   - Press Enter

---

## ⏳ Step 5: Wait for Deployment

The setup will now:
1. Pull all Docker images (~2-5 minutes)
2. Create Docker volumes
3. Start all services
4. Run health checks

**Expected Output:**
```
Pulling postgres... done
Pulling redis... done
Pulling nginx... done
...
Creating auriel-ai-mvp-postgres-1... done
Creating auriel-ai-mvp-redis-node-1-1... done
...
✅ Setup complete!
```

---

## ✅ Step 6: Verify Deployment

1. **Check Running Services**
   ```bash
   docker ps
   ```
   You should see ~15 containers running

2. **Run Health Check**
   ```bash
   ./troubleshoot.sh
   ```

3. **Access Web Interfaces**
   
   Open these URLs in your browser:
   
   | Service | URL | Credentials |
   |---------|-----|-------------|
   | Directus CMS | http://localhost:8055 | admin@example.com / [your-admin-password] |
   | Grafana | http://localhost:3001 | admin / [your-grafana-password] |
   | Prometheus | http://localhost:9090 | No auth required |

---

## 🔍 Step 7: Troubleshoot Common Issues

### Issue: "Port already in use"
```bash
# Find what's using port 5432 (PostgreSQL)
sudo lsof -i :5432

# Kill the process
kill -9 [PID]

# Or change the port in docker-compose.yml
```

### Issue: "Auth service restarting"
```bash
# Check logs
docker logs auriel-ai-mvp-auth-1 --tail 50

# Restart the service
docker-compose -f docker-compose.production.yml restart auth
```

### Issue: "Cannot connect to database"
```bash
# Test PostgreSQL connection
docker exec -it auriel-ai-mvp-postgres-1 psql -U postgres -d auriel_ai_db -c '\dt'

# If that fails, recreate the database
docker-compose -f docker-compose.production.yml down
docker volume rm auriel-ai-mvp_postgres_data
docker-compose -f docker-compose.production.yml up -d postgres
```

---

## 🎯 Step 8: Post-Deployment Tasks

1. **Set Up Database Schema**
   ```bash
   # Wait for PostgreSQL to be fully ready
   sleep 30
   
   # Check if tables exist
   docker exec auriel-ai-mvp-postgres-1 psql -U postgres -d auriel_ai_db -c '\dt'
   ```

2. **Configure Directus**
   - Open http://localhost:8055
   - Login with your admin credentials
   - Create collections for:
     - Videos
     - Clips
     - Users
     - Processing Jobs

3. **Set Up Monitoring**
   - Open Grafana: http://localhost:3001
   - Login: admin / [your-password]
   - Import dashboards:
     - PostgreSQL Dashboard
     - Redis Dashboard
     - Docker Dashboard

---

## 🚀 Step 9: Start Application Services

**Note**: The Docker setup only provides infrastructure. You need to run application services separately:

1. **Frontend** (Next.js)
   ```bash
   # In a new Terminal tab
   cd path/to/auriel-frontend
   npm install
   npm run dev
   ```
   Access at: http://localhost:3000

2. **AI Orchestration**
   ```bash
   # In a new Terminal tab
   cd path/to/auriel-backend
   python start_ai_orchestration.py
   ```
   Access at: http://localhost:8001

3. **Video Processing Server**
   ```bash
   # In a new Terminal tab
   python video_processing_server.py
   ```
   Access at: http://localhost:8000

---

## 📊 Step 10: Monitor Everything

1. **Check Service Status**
   ```bash
   # Quick status
   docker ps
   
   # Detailed status
   docker-compose -f docker-compose.production.yml ps
   ```

2. **View Logs**
   ```bash
   # All services
   docker-compose -f docker-compose.production.yml logs -f
   
   # Specific service
   docker-compose -f docker-compose.production.yml logs -f postgres
   ```

3. **Monitor Resources**
   ```bash
   docker stats
   ```

---

## 🛑 Daily Operations

### Start Services
```bash
cd ~/Projects/auriel-ai
./quick-start.sh
```

### Stop Services
```bash
./stop-all.sh
```

### Backup Database
```bash
docker exec auriel-ai-mvp-postgres-1 pg_dump -U postgres auriel_ai_db > backup.sql
```

### Update Services
```bash
docker-compose -f docker-compose.production.yml pull
docker-compose -f docker-compose.production.yml up -d
```

---

## 🆘 Getting Help

1. **Run Diagnostics**
   ```bash
   ./troubleshoot.sh > diagnostics.txt
   ```

2. **Collect Logs**
   ```bash
   docker-compose logs --tail=100 > docker-logs.txt
   ```

3. **System Info**
   ```bash
   docker version > system-info.txt
   docker-compose version >> system-info.txt
   docker system df >> system-info.txt
   ```

4. **Send These Files**:
   - diagnostics.txt
   - docker-logs.txt
   - system-info.txt
   - .env (remove passwords first!)

---

## ✅ Success Checklist

After deployment, verify:

- [ ] All containers are running (`docker ps`)
- [ ] PostgreSQL is accessible on port 5432
- [ ] Redis nodes are running on ports 7001-7003
- [ ] Directus CMS loads at http://localhost:8055
- [ ] Grafana loads at http://localhost:3001
- [ ] No containers are restarting (`docker ps -a`)
- [ ] Logs show no critical errors
- [ ] Resource usage is stable (`docker stats`)

---

## 🎉 Deployment Complete!

Your Auriel AI infrastructure is now running! Next steps:

1. **Document your passwords** in a secure location
2. **Set up regular backups**
3. **Configure monitoring alerts**
4. **Deploy the application layer**
5. **Test the complete pipeline**

---

## 📞 Support Contacts

If you encounter issues:
1. Check troubleshooting guide above
2. Run `./troubleshoot.sh`
3. Check Docker Desktop troubleshooting
4. Contact the team with diagnostic files

Good luck with your deployment! 🚀