#!/usr/bin/env python3
"""
Debug script to identify and fix clips route issues
"""

import sys
import traceback
from pathlib import Path

def test_imports():
    """Test if all required imports work"""
    print("Testing imports...")
    
    try:
        from fastapi import FastAPI
        print("✅ FastAPI import OK")
    except ImportError as e:
        print(f"❌ FastAPI import failed: {e}")
        return False
    
    try:
        from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator
        print("✅ Enhanced AI orchestrator import OK")
        return True
    except ImportError as e:
        print(f"❌ Enhanced AI orchestrator import failed: {e}")
        print("This might be the issue with the clips route")
        return False

def test_ai_orchestrator():
    """Test AI orchestrator initialization"""
    try:
        print("\nTesting AI orchestrator...")
        from enhanced_ai_orchestrator import get_enhanced_ai_orchestrator
        
        orchestrator = get_enhanced_ai_orchestrator()
        print("✅ AI orchestrator created successfully")
        
        # Test health check
        health = orchestrator.health_check()
        print(f"✅ Health check: {health}")
        
        # Test clips functionality
        clips_data = orchestrator.get_all_clips()
        print(f"✅ Clips data retrieved: {len(clips_data)} videos with clips")
        
        return True
        
    except Exception as e:
        print(f"❌ AI orchestrator test failed: {e}")
        traceback.print_exc()
        return False

def test_server_startup():
    """Test if the server can start properly"""
    try:
        print("\nTesting server imports...")
        
        # Check if the server file exists
        server_file = Path("auriel_enhanced_server.py")
        if not server_file.exists():
            print("❌ auriel_enhanced_server.py not found")
            return False
        
        print("✅ Server file exists")
        
        # Try importing the app
        import auriel_enhanced_server
        print("✅ Server module import OK")
        
        # Check if app is created
        if hasattr(auriel_enhanced_server, 'app'):
            print("✅ FastAPI app found")
            
            # Check routes
            routes = [route.path for route in auriel_enhanced_server.app.routes]
            print(f"✅ Routes found: {routes}")
            
            if "/clips" in routes:
                print("✅ /clips route exists")
            else:
                print("❌ /clips route missing")
                
            return True
        else:
            print("❌ FastAPI app not found")
            return False
            
    except Exception as e:
        print(f"❌ Server test failed: {e}")
        traceback.print_exc()
        return False

def create_minimal_fix():
    """Create a minimal fix for the clips issue"""
    print("\n" + "="*50)
    print("Creating minimal fix...")
    
    # Create a simple clips test endpoint
    fix_code = '''
# Add this to test clips functionality
@app.get("/test-clips")
async def test_clips_route():
    """Test clips functionality"""
    try:
        if not ai_orchestrator:
            return {"error": "AI orchestrator not initialized", "status": "failed"}
        
        clips_data = ai_orchestrator.get_all_clips()
        return {
            "status": "success", 
            "clips_count": len(clips_data),
            "message": "Clips functionality working"
        }
    except Exception as e:
        return {"error": str(e), "status": "failed"}
'''
    
    print("Add this code to auriel_enhanced_server.py for testing:")
    print(fix_code)
    
    # Also create a standalone clips page that doesn't depend on AI orchestrator
    simple_clips_html = '''
def get_simple_clips_html():
    """Simple clips page that works without AI orchestrator"""
    return """
<!DOCTYPE html>
<html>
<head>
    <title>Auriel AI - Clips</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #0a0a0a; color: white; }
        .container { max-width: 800px; margin: 0 auto; text-align: center; }
        .btn { background: #0066ff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; margin: 10px; display: inline-block; }
        .status { background: rgba(255,193,7,0.1); padding: 20px; border-radius: 10px; margin: 20px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📽️ Auriel AI Clips</h1>
        <div class="status">
            <p>Clips functionality is being initialized...</p>
            <p>Upload and process videos to see clips here!</p>
        </div>
        <a href="/upload" class="btn">📤 Upload Video</a>
        <a href="/" class="btn">🏠 Home</a>
        <button class="btn" onclick="location.reload()">🔄 Refresh</button>
    </div>
</body>
</html>
    """
'''
    
    print("\nAlternative simple clips page function:")
    print(simple_clips_html)

def main():
    print("=" * 50)
    print("Auriel AI Clips Debug Tool")
    print("=" * 50)
    
    # Run all tests
    imports_ok = test_imports()
    orchestrator_ok = test_ai_orchestrator() if imports_ok else False
    server_ok = test_server_startup()
    
    print("\n" + "=" * 50)
    print("Debug Summary:")
    print(f"  Imports: {'✅ OK' if imports_ok else '❌ Failed'}")
    print(f"  AI Orchestrator: {'✅ OK' if orchestrator_ok else '❌ Failed'}")
    print(f"  Server: {'✅ OK' if server_ok else '❌ Failed'}")
    
    if not imports_ok or not server_ok:
        print("\n🔧 Creating fixes...")
        create_minimal_fix()
    else:
        print("\n✅ Everything looks good! The clips route should be working.")
        print("If you're still getting 'detail not found', try:")
        print("1. Restart the server")
        print("2. Check http://localhost:8000/clips")
        print("3. Check http://localhost:8000/api/v1/clips")

if __name__ == "__main__":
    main()