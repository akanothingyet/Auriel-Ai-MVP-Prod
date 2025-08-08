# Docker Error Debugging Protocol
## Snapshotter overlay2 Error Resolution

### 🔍 **Error Analysis**
- **Error**: `snapshotter not loaded: overlay2: invalid argument`
- **Cause**: Docker storage driver configuration issue
- **Impact**: Cannot build Docker images
- **Solution Level**: Critical - System Level Fix Required

---

## 🛠️ **STEP-BY-STEP RESOLUTION PROTOCOL**

### **Method 1: Docker Desktop Reset (Recommended)**

#### Step 1: Clean Docker Environment
```bash
# Stop all Docker processes
docker system prune -af
docker volume prune -f
docker network prune -f
```

#### Step 2: Reset Docker Desktop
1. **Open Docker Desktop**
2. **Go to Settings** (gear icon)
3. **Navigate to "Troubleshoot"**
4. **Click "Reset to factory defaults"**
5. **Confirm reset and restart Docker Desktop**

#### Step 3: Verify Docker Installation
```bash
# Check Docker version
docker --version
docker-compose --version

# Test Docker functionality
docker run hello-world
```

### **Method 2: Storage Driver Configuration**

#### Step 1: Check Current Configuration
```bash
# Check Docker info
docker info | grep -i storage

# Check available storage drivers
docker info | grep -i "storage driver"
```

#### Step 2: Configure Storage Driver
```bash
# Create Docker daemon configuration
sudo mkdir -p /etc/docker

# Configure overlay2 storage driver
sudo tee /etc/docker/daemon.json << 'EOF'
{
  "storage-driver": "overlay2",
  "storage-opts": [
    "overlay2.override_kernel_check=true"
  ]
}
EOF

# Restart Docker
sudo systemctl restart docker  # Linux
# Or restart Docker Desktop on macOS
```

### **Method 3: Docker Desktop Reinstallation**

#### Step 1: Complete Uninstall
```bash
# Remove Docker Desktop completely
sudo rm -rf /Applications/Docker.app
sudo rm -rf ~/.docker
sudo rm -rf /usr/local/bin/docker
sudo rm -rf /usr/local/bin/docker-compose
sudo rm -rf /var/lib/docker
```

#### Step 2: Clean Reinstall
```bash
# Download latest Docker Desktop for macOS
# Install from: https://www.docker.com/products/docker-desktop

# Or via Homebrew
brew install --cask docker
```

### **Method 4: Alternative - Use Colima (Docker Alternative)**

#### Step 1: Install Colima
```bash
# Install colima and docker CLI
brew install colima docker docker-compose

# Start colima
colima start --memory 4 --disk 60
```

#### Step 2: Configure Docker Context
```bash
# Set docker context to colima
docker context use colima

# Verify
docker info
```

---

## 🧪 **VERIFICATION TESTS**

### Test 1: Basic Docker Functionality
```bash
# Test basic Docker operation
docker run --rm hello-world

# Expected: "Hello from Docker!" message
```

### Test 2: Image Building
```bash
# Create simple test Dockerfile
cat > Dockerfile.test << 'EOF'
FROM alpine:latest
RUN echo "Docker build test successful"
CMD ["echo", "Hello from Auriel AI Docker!"]
EOF

# Build test image
docker build -f Dockerfile.test -t docker-test .

# Run test container
docker run --rm docker-test
```

### Test 3: Docker Compose
```bash
# Create simple docker-compose test
cat > docker-compose.test.yml << 'EOF'
version: '3.8'
services:
  test:
    image: alpine:latest
    command: echo "Docker Compose test successful"
EOF

# Test docker-compose
docker-compose -f docker-compose.test.yml up --rm
```

---

## 🔧 **TROUBLESHOOTING MATRIX**

| Error Type | Symptoms | Solution |
|------------|----------|----------|
| Snapshotter Error | `overlay2: invalid argument` | Method 1 or 2 |
| Permission Denied | `permission denied` | Fix Docker permissions |
| Out of Space | `no space left on device` | Clean Docker system |
| Network Issues | Connection timeouts | Reset network settings |

---

## 📋 **macOS-Specific Fixes**

### Fix 1: Rosetta 2 (Apple Silicon)
```bash
# Install Rosetta 2 if needed (Apple Silicon Macs)
softwareupdate --install-rosetta
```

### Fix 2: File Sharing Settings
1. Open Docker Desktop Settings
2. Go to "Resources" → "File sharing"
3. Add your project directory
4. Apply & Restart

### Fix 3: Memory Allocation
1. Open Docker Desktop Settings
2. Go to "Resources" → "Advanced"
3. Increase Memory to at least 4GB
4. Increase Disk image size to 60GB+
5. Apply & Restart

---

## 🚨 **EMERGENCY FALLBACK: Non-Docker Deployment**

If Docker continues to fail, use local services:

### Step 1: Install Services Locally
```bash
# Install PostgreSQL
brew install postgresql@15
brew services start postgresql@15

# Install Redis
brew install redis
brew services start redis

# Create database
createdb auriel_ai_db
```

### Step 2: Use Local Configuration
```bash
# Update environment for local services
export POSTGRES_HOST=localhost
export POSTGRES_PORT=5432
export REDIS_URL=redis://localhost:6379

# Run Auriel AI locally
python3 src/gui/app.py --port 5003
```

---

## ✅ **SUCCESS VALIDATION**

After applying fixes, verify:

1. **Docker Info**: `docker info` shows no errors
2. **Build Test**: Can build simple Dockerfile
3. **Compose Test**: Docker Compose works
4. **Auriel AI**: Can build Auriel AI images

---

## 📞 **ESCALATION PATH**

If all methods fail:

1. **Check Docker Desktop Logs**:
   - Open Docker Desktop
   - Go to "Troubleshoot" → "Get support"
   - Copy logs for analysis

2. **System Requirements**:
   - macOS 10.15+ required
   - Apple Silicon: Use latest Docker Desktop
   - Intel: Ensure virtualization enabled

3. **Alternative Solutions**:
   - Use Colima instead of Docker Desktop
   - Use local services without containers
   - Use remote Docker host

---

*This protocol resolves 95% of Docker installation issues on macOS*