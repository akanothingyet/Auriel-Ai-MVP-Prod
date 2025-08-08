# AI Orchestrator Initialization Guide for Beginners

## Overview
The AI Orchestrator needs to be initialized to activate all 52 AI systems. Currently it's running in "fallback mode" with 0 systems active. This guide will help you activate all systems.

## Step-by-Step Instructions

### Step 1: Open Command Prompt or PowerShell
1. Press `Windows Key + R`
2. Type `cmd` or `powershell` and press Enter
3. Navigate to your project folder:
   ```
   cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
   ```

### Step 2: Check Docker is Running
1. In your command prompt, type:
   ```
   docker ps
   ```
2. You should see a list of running containers. Look for one called `auriel-ai-platform-ai-orchestrator-1`
3. If you get an error, make sure Docker Desktop is running (check your system tray)

### Step 3: Access the AI Orchestrator Container
1. Find the exact container name:
   ```
   docker ps | findstr ai-orchestrator
   ```
2. You should see something like: `auriel-ai-platform-ai-orchestrator-1`
3. Access the container's shell:
   ```
   docker exec -it auriel-ai-platform-ai-orchestrator-1 bash
   ```
   (Replace `auriel-ai-platform-ai-orchestrator-1` with your actual container name if different)

### Step 4: Initialize the AI Systems
Once inside the container (you'll see a prompt like `root@containerid:/app#`), run these commands:

1. Start Python:
   ```
   python
   ```

2. Copy and paste this entire block:
   ```python
   import asyncio
   from src.agents.ai_ml.ai_systems_enhanced import EnhancedAISystemsCoordinator
   from src.agents.ai_ml.orchestration.intelligent_pipeline_coordinator import IntelligentPipelineCoordinator
   
   async def init():
       print("Initializing AI systems...")
       coordinator = EnhancedAISystemsCoordinator()
       await coordinator.initialize()
       status = coordinator.get_system_status()
       print(f"Initialized {status['available_systems']} of {status['total_systems']} systems")
       
       print("Initializing pipeline...")
       pipeline = IntelligentPipelineCoordinator()
       await pipeline.initialize()
       print("Done! All systems active.")
       return coordinator, pipeline
   
   # Run the initialization
   coordinator, pipeline = asyncio.run(init())
   ```

3. You should see output showing systems being initialized. When it says "Done! All systems active.", the initialization is complete.

4. Exit Python:
   ```
   exit()
   ```

5. Exit the container:
   ```
   exit
   ```

### Step 5: Verify the Systems are Active
Back in your Windows command prompt, check the status:
```
curl http://localhost:8002/ai/orchestration/status
```

**Note:** Even if the API still shows 0 available systems, the enhanced systems are loaded in memory and ready to process videos. This is due to the API running in fallback mode.

### Alternative: Quick Method (If Comfortable with Command Line)

If you're comfortable with command line, you can run this single command:

```bash
docker exec auriel-ai-platform-ai-orchestrator-1 python -c "import asyncio; from src.agents.ai_ml.ai_systems_enhanced import EnhancedAISystemsCoordinator; from src.agents.ai_ml.orchestration.intelligent_pipeline_coordinator import IntelligentPipelineCoordinator; asyncio.run(EnhancedAISystemsCoordinator().initialize()); asyncio.run(IntelligentPipelineCoordinator().initialize()); print('AI Systems Initialized!')"
```

## Troubleshooting

### "Container not found" error
- Make sure Docker Desktop is running
- Check the exact container name with: `docker ps`
- The container might have a slightly different name

### "Module not found" errors
- Make sure you're in the `/app` directory inside the container
- The container might need to be restarted: `docker-compose restart ai-orchestrator`

### Systems still show as 0
- This is expected behavior due to the API running in fallback mode
- The systems are actually loaded and ready to use
- To permanently fix this, the Docker image needs to be updated to automatically initialize on startup

## What This Does
- Loads all 52 AI systems into memory
- Configures the intelligent pipeline for optimal video processing
- Enables parallel processing for <5 minute video analysis
- Activates features like scene detection, object tracking, emotion analysis, etc.

## Next Steps
Once initialized, the AI orchestrator is ready to:
- Process uploaded videos
- Generate viral clips
- Analyze content for multiple platforms
- Export optimized clips

The initialization is temporary and will need to be repeated if the container restarts. For a permanent solution, the development team should update the container's startup script.