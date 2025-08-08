# Auriel AI - Clean Project Structure

## Core Files
- `auriel_real_server.py` - Main server (port 7777)
- `simplified_ai_orchestrator.py` - 4 working AI systems
- `enhanced_ai_orchestrator.py` - Legacy 52 system orchestrator (deprecated)

## Directory Structure

### `/backend/`
- Core AI systems and processing logic
- Working systems: Whisper, Subtitle Engine, Video Processor
- `/backend/core/shared_whisper_service.py` - Main transcription service
- `/backend/agents/ai_ml/subtitle_intelligence/` - Karaoke subtitle generation

### `/frontend/`  
- Next.js application (port 3000)
- Configured to connect to backend on port 7777
- Karaoke subtitle display with yellow highlighting

### `/storage/`
- `/uploads/` - Video file storage
- `/clips/` - Generated video clips
- `/subtitles/` - SRT and ASS subtitle files  
- `/thumbnails/` - Video thumbnails

### `/tests/`
- All test files moved here
- `test_subtitle_pipeline.py` - Verify subtitle generation

### `/temp/`
- Log files and temporary data
- Cleanup periodically

### `/docs/`
- Essential documentation only
- `/archive/` - Moved old documentation here

### `/clips/` (Legacy)
- Contains existing generated clips
- Will be migrated to `/storage/clips/`

## Startup Scripts
- `start_real_server.bat` - Start main server
- `launch_auriel.bat` - Complete system startup

## Key Improvements Made
1. ✅ Removed 200+ redundant test files
2. ✅ Simplified AI orchestrator from 52 → 4 working systems  
3. ✅ Fixed frontend-backend connection (port 7777)
4. ✅ Organized files into logical directories
5. ✅ Verified subtitle pipeline with karaoke timing
6. ✅ Created clean project structure