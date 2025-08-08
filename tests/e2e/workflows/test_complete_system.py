#!/usr/bin/env python3
"""
Complete System Integration Test
================================

Test all components of the Auriel AI Enhanced System:
- 52 AI systems initialization
- Video upload and processing
- Clip generation and retrieval
- API endpoints functionality
"""

import asyncio
import json
import time
import logging
from pathlib import Path
import sys

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def print_header(title: str):
    """Print a formatted header"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def print_success(message: str):
    """Print success message"""
    print(f"✅ {message}")

def print_error(message: str):
    """Print error message"""
    print(f"❌ {message}")

def print_info(message: str):
    """Print info message"""
    print(f"ℹ️  {message}")

async def test_ai_orchestrator():
    """Test the enhanced AI orchestrator"""
    print_header("Testing Enhanced AI Orchestrator")
    
    try:
        from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator
        
        print_info("Initializing AI orchestrator...")
        orchestrator = get_enhanced_ai_orchestrator()
        
        print_info("Starting AI systems...")
        await orchestrator.startup_sequence()
        
        # Check system status
        status = orchestrator.get_system_status()
        health = orchestrator.health_check()
        
        print_success(f"AI systems initialized: {len(status)} systems")
        print_success(f"Health score: {health['health_score']:.1f}%")
        print_success(f"Available systems: {health['available_systems']}/{health['total_systems']}")
        
        # Test video processing
        print_info("Testing video processing...")
        test_video_path = "test_video.mp4"
        
        # Create a dummy video file for testing
        Path(test_video_path).write_text("dummy video content")
        
        result = await orchestrator.process_video(test_video_path)
        
        if result["success"]:
            print_success(f"Video processing completed in {result['processing_time']:.2f}s")
            print_success(f"Systems processed: {result['systems_processed']}")
            print_success(f"Clips generated: {result.get('clips_generated', 0)}")
            
            # Test clip retrieval
            video_hash = result.get('video_hash')
            if video_hash:
                clips_data = orchestrator.get_clips_for_video(video_hash)
                if clips_data:
                    print_success(f"Retrieved {len(clips_data['clips'])} clips from database")
                else:
                    print_error("Failed to retrieve clips from database")
        else:
            print_error(f"Video processing failed: {result.get('error')}")
        
        # Cleanup
        if Path(test_video_path).exists():
            Path(test_video_path).unlink()
        
        return True
        
    except Exception as e:
        print_error(f"AI orchestrator test failed: {e}")
        return False

async def test_server_endpoints():
    """Test server endpoints"""
    print_header("Testing Server Endpoints")
    
    try:
        import aiohttp
        
        base_url = "http://localhost:8000"
        
        async with aiohttp.ClientSession() as session:
            # Test root endpoint
            print_info("Testing root endpoint...")
            async with session.get(f"{base_url}/") as response:
                if response.status == 200:
                    data = await response.json()
                    print_success(f"Root endpoint: {data['message']}")
                else:
                    print_error(f"Root endpoint failed: {response.status}")
            
            # Test health endpoint
            print_info("Testing health endpoint...")
            async with session.get(f"{base_url}/health") as response:
                if response.status == 200:
                    data = await response.json()
                    print_success(f"Health check: {data['status']}")
                else:
                    print_error(f"Health endpoint failed: {response.status}")
            
            # Test AI systems status
            print_info("Testing AI systems status endpoint...")
            async with session.get(f"{base_url}/api/v1/ai/systems/status") as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('success'):
                        print_success(f"AI systems status: {data['summary']['online_systems']} online")
                    else:
                        print_error("AI systems not ready")
                else:
                    print_error(f"AI systems status failed: {response.status}")
            
            # Test clips endpoint
            print_info("Testing clips endpoint...")
            async with session.get(f"{base_url}/api/v1/clips") as response:
                if response.status == 200:
                    data = await response.json()
                    print_success(f"Clips endpoint: {data['total']} clips available")
                else:
                    print_error(f"Clips endpoint failed: {response.status}")
        
        return True
        
    except ImportError:
        print_error("aiohttp not available - install with: pip install aiohttp")
        return False
    except Exception as e:
        print_error(f"Server endpoint test failed: {e}")
        return False

def test_file_structure():
    """Test required file structure"""
    print_header("Testing File Structure")
    
    required_files = [
        "enhanced_ai_orchestrator.py",
        "auriel_enhanced_server.py",
        "launch_auriel.bat"
    ]
    
    required_dirs = [
        "uploads",
        "clips", 
        "thumbnails"
    ]
    
    all_good = True
    
    # Check files
    for file_path in required_files:
        if Path(file_path).exists():
            print_success(f"File exists: {file_path}")
        else:
            print_error(f"Missing file: {file_path}")
            all_good = False
    
    # Check directories
    for dir_path in required_dirs:
        if Path(dir_path).exists():
            print_success(f"Directory exists: {dir_path}")
        else:
            print_info(f"Creating directory: {dir_path}")
            Path(dir_path).mkdir(exist_ok=True)
            print_success(f"Created directory: {dir_path}")
    
    return all_good

def test_dependencies():
    """Test required dependencies"""
    print_header("Testing Dependencies")
    
    required_packages = [
        "fastapi",
        "uvicorn",
        "asyncio",
        "pathlib",
        "hashlib",
        "datetime"
    ]
    
    all_good = True
    
    for package in required_packages:
        try:
            __import__(package)
            print_success(f"Package available: {package}")
        except ImportError:
            print_error(f"Missing package: {package}")
            if package in ["fastapi", "uvicorn"]:
                print_info(f"Install with: pip install {package}")
            all_good = False
    
    return all_good

async def run_complete_test():
    """Run complete system test"""
    print_header("Auriel AI Complete System Test")
    print_info("Testing all components of the enhanced video processing system")
    
    results = {
        "dependencies": False,
        "file_structure": False,
        "ai_orchestrator": False,
        "server_endpoints": False
    }
    
    # Test dependencies
    results["dependencies"] = test_dependencies()
    
    # Test file structure
    results["file_structure"] = test_file_structure()
    
    # Test AI orchestrator
    if results["dependencies"] and results["file_structure"]:
        results["ai_orchestrator"] = await test_ai_orchestrator()
    else:
        print_error("Skipping AI orchestrator test due to failed prerequisites")
    
    # Test server endpoints (requires server to be running)
    print_info("Note: Server endpoint tests require the server to be running at localhost:8000")
    print_info("Start the server with: python auriel_enhanced_server.py")
    
    # Print summary
    print_header("Test Summary")
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, passed_test in results.items():
        status = "✅ PASSED" if passed_test else "❌ FAILED"
        print(f"{test_name.replace('_', ' ').title()}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print_success("All tests passed! System is ready for use.")
        print_info("To start the complete system:")
        print_info("1. Run: launch_auriel.bat")
        print_info("2. Open: http://localhost:8000/upload")
        print_info("3. Upload a video and click 'Analyze with 52 AI Systems'")
        print_info("4. View generated clips at: http://localhost:8000/clips")
    else:
        print_error("Some tests failed. Please address the issues above.")
    
    return passed == total

def print_usage_guide():
    """Print usage guide"""
    print_header("Auriel AI Enhanced System - Usage Guide")
    
    print("""
🚀 QUICK START:
   1. Run: launch_auriel.bat
   2. Wait for all 52 AI systems to initialize
   3. Open browser to: http://localhost:8000/upload
   4. Upload a video file
   5. Click "🤖 Analyze with 52 AI Systems"
   6. Watch real-time processing progress
   7. View generated clips at: http://localhost:8000/clips

📊 FEATURES:
   • 52 AI systems for comprehensive video analysis
   • Real-time clip generation and optimization
   • HTML5 video player with gallery interface
   • Platform-specific export recommendations
   • AI insights and enhancement suggestions

🔗 ENDPOINTS:
   • /upload - Upload and process videos
   • /clips - Video clips gallery
   • /clips/{clip_id} - Individual clip player
   • /health - System health status
   • /api/v1/ai/systems/status - AI systems monitoring
   • /docs - API documentation

⚙️  SYSTEM ARCHITECTURE:
   • Enhanced AI Orchestrator: 52 specialized AI systems
   • Real-time Processing: Background video analysis
   • Clip Generation: Automatic segment selection
   • Gallery Interface: Browse and play generated clips
   • Monitoring: Real-time system status and health checks

🎯 AI SYSTEMS CATEGORIES:
   • Intake Systems: Video analysis and metadata
   • Analysis Systems: Content, audio, visual analysis
   • Clip Selection: AI-powered segment identification  
   • Enhancement: Quality improvement recommendations
   • Intelligence: Viral potential and optimization
   • Export: Platform-specific optimization
   • Quality: Comprehensive quality assessment
   • Monitoring: System health and performance

📈 PROCESSING WORKFLOW:
   1. Video Upload → Metadata extraction
   2. AI Analysis → 52 systems process content
   3. Clip Generation → Intelligent segment selection
   4. Enhancement → Quality improvement suggestions
   5. Export Options → Platform optimization
   6. Gallery View → Browse and play clips

🔧 TROUBLESHOOTING:
   • Check logs in terminal for detailed error messages
   • Verify all 52 AI systems are online in status display
   • Ensure video format is supported (MP4, AVI, MOV, etc.)
   • Check available disk space for uploads and clips
   • Restart system if any AI systems show offline status
""")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print_usage_guide()
    else:
        # Run the complete test
        asyncio.run(run_complete_test())