# Auriel AI Frontend - Port 3000 Configuration

## Overview
The Auriel AI frontend has been successfully configured to run on port 3000.

## Configuration Changes Made

### 1. Updated package.json
- Modified `dev` script to include `-p 3000` flag
- Modified `start` script to include `-p 3000` flag
- Location: `auriel-ai-dashboard-v0-ui-dev/package.json`

### 2. Created Startup Scripts
- **Windows Batch Script**: `auriel-ai-dashboard-v0-ui-dev/start-frontend.bat`
  - Automatically kills any process using port 3000
  - Starts the frontend development server
  
- **PowerShell Script**: `auriel-ai-dashboard-v0-ui-dev/start-frontend.ps1`
  - More robust process management
  - Colored output for better visibility

- **Root Directory Shortcut**: `start-frontend.bat`
  - Quick access from the project root

### 3. Environment Configuration
- `.env.local` already configured with `NEXTAUTH_URL=http://localhost:3000`
- All other services properly configured to communicate with frontend on port 3000

## How to Start the Frontend

### Option 1: Using the Batch Script (Recommended)
```cmd
# From project root
start-frontend.bat

# Or from frontend directory
cd auriel-ai-dashboard-v0-ui-dev
start-frontend.bat
```

### Option 2: Using PowerShell
```powershell
cd auriel-ai-dashboard-v0-ui-dev
powershell -ExecutionPolicy Bypass -File start-frontend.ps1
```

### Option 3: Manual NPM Command
```cmd
cd auriel-ai-dashboard-v0-ui-dev
npm run dev
```

## Verification
The frontend is now accessible at: **http://localhost:3000**

To verify the frontend is running:
```cmd
curl -I http://localhost:3000
```

## Port Conflict Resolution
If port 3000 is already in use, the startup scripts will automatically:
1. Identify the process using port 3000
2. Terminate that process
3. Start the Auriel AI frontend

## Integration Points
The frontend on port 3000 integrates with:
- Directus CMS: http://localhost:8055
- Supabase: http://localhost:8000
- Upload Service: http://localhost:3002
- WebSocket Service: ws://localhost:3004
- AI Processor: http://localhost:8002

## Troubleshooting

### Port Still in Use
If you encounter issues with port 3000:
```powershell
# Find process using port 3000
netstat -ano | findstr :3000

# Kill specific process (replace PID with actual process ID)
taskkill /PID [PID] /F
```

### Frontend Not Starting
1. Ensure all npm dependencies are installed:
   ```cmd
   cd auriel-ai-dashboard-v0-ui-dev
   npm install
   ```

2. Check for any error messages in the console

3. Verify Node.js is installed and accessible:
   ```cmd
   node --version
   npm --version
   ```

## Next Steps
1. Access the frontend at http://localhost:3000
2. Login with your Directus credentials
3. Start processing videos with the AI-powered features!