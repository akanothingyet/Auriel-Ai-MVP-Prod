#!/usr/bin/env python3
"""
Comprehensive diagnosis of upload issue
"""
import asyncio
import aiohttp
import json
import subprocess
import socket
import sys
from datetime import datetime
from pathlib import Path

def check_port(host, port):
    """Check if a port is open"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            result = sock.connect_ex((host, port))
            return result == 0
    except:
        return False

async def test_endpoint(url, method="GET", data=None):
    """Test an endpoint with timeout"""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3)) as session:
            if method == "GET":
                async with session.get(url) as response:
                    status = response.status
                    try:
                        content = await response.json()
                    except:
                        content = await response.text()
                    return {"url": url, "status": status, "content": content[:200] if isinstance(content, str) else content}
            elif method == "POST":
                async with session.post(url, json=data) as response:
                    status = response.status
                    try:
                        content = await response.json()
                    except:
                        content = await response.text()
                    return {"url": url, "status": status, "content": content[:200] if isinstance(content, str) else content}
    except Exception as e:
        return {"url": url, "status": "ERROR", "error": str(e)}

def find_running_processes():
    """Find running processes on typical ports"""
    processes = {}
    ports_to_check = [3000, 3001, 8000, 8001, 8002, 5432, 6379, 54321]
    
    for port in ports_to_check:
        if check_port("localhost", port):
            processes[port] = "OPEN"
        else:
            processes[port] = "CLOSED"
    
    return processes

async def main():
    """Comprehensive diagnosis"""
    print("🔍 Auriel AI Upload Issue Diagnosis")
    print("=" * 50)
    
    # 1. Check running processes/ports
    print("1. Checking port availability...")
    processes = find_running_processes()
    for port, status in processes.items():
        status_icon = "✅" if status == "OPEN" else "❌"
        print(f"   Port {port}: {status_icon} {status}")
    
    print()
    
    # 2. Test API endpoints
    print("2. Testing API endpoints...")
    
    # Check if API server is running
    api_endpoints = [
        ("http://localhost:8000/health", "GET"),
        ("http://localhost:8000/", "GET"),
        ("http://localhost:8000/api/v1/storage/upload/init", "POST", {
            "filename": "test.mp4", 
            "file_size": 1024000, 
            "content_type": "video/mp4"
        })
    ]
    
    api_results = []
    for endpoint_info in api_endpoints:
        if len(endpoint_info) == 2:
            url, method = endpoint_info
            data = None
        else:
            url, method, data = endpoint_info
        
        result = await test_endpoint(url, method, data)
        api_results.append(result)
        
        status_icon = "✅" if isinstance(result.get("status"), int) and result["status"] < 400 else "❌"
        print(f"   {method} {url}: {status_icon} {result.get('status', 'ERROR')}")
        
        if result.get("error"):
            print(f"      Error: {result['error']}")
    
    print()
    
    # 3. Test frontend
    print("3. Testing frontend...")
    frontend_result = await test_endpoint("http://localhost:3000/upload", "GET")
    frontend_icon = "✅" if isinstance(frontend_result.get("status"), int) and frontend_result["status"] < 400 else "❌"
    print(f"   Frontend Upload Page: {frontend_icon} {frontend_result.get('status', 'ERROR')}")
    
    if frontend_result.get("error"):
        print(f"      Error: {frontend_result['error']}")
    
    print()
    
    # 4. Check file existence
    print("4. Checking critical files...")
    critical_files = [
        "ui-dashboard/app/upload/page.tsx",
        "ui-dashboard/components/video-upload-zone.tsx", 
        "src/api/main.py",
        "src/api/endpoints/supabase_upload.py",
        "package.json"
    ]
    
    for file_path in critical_files:
        full_path = Path(file_path)
        exists_icon = "✅" if full_path.exists() else "❌"
        print(f"   {file_path}: {exists_icon} {'EXISTS' if full_path.exists() else 'MISSING'}")
    
    print()
    
    # 5. Diagnosis Summary
    print("5. DIAGNOSIS SUMMARY")
    print("=" * 30)
    
    # Check what's actually running
    frontend_running = processes.get(3000) == "OPEN"
    api_running = processes.get(8000) == "OPEN"
    
    if not frontend_running:
        print("❌ ISSUE: Frontend (Next.js) not running on port 3000")
        print("   SOLUTION: Run 'npm run dev' or 'yarn dev' in ui-dashboard directory")
    
    if not api_running:
        print("❌ ISSUE: API server not running on port 8000") 
        print("   SOLUTION: Run 'python -m src.api.main' or start Docker services")
    
    if frontend_running and api_running:
        # Check if API endpoints are working
        upload_init_working = any(r.get("url", "").endswith("/upload/init") and isinstance(r.get("status"), int) and r["status"] < 400 for r in api_results)
        
        if not upload_init_working:
            print("❌ ISSUE: Upload API endpoint not working properly")
            print("   SOLUTION: Check API server logs and ensure Supabase configuration")
        else:
            print("✅ Both frontend and API are running")
            print("❓ ISSUE: May be a frontend implementation problem")
            print("   SOLUTION: Frontend code needs to be updated to call correct API endpoints")
    
    # Generate fix script
    print()
    print("6. GENERATING FIX SCRIPT...")
    
    # Save diagnosis results
    diagnosis_result = {
        "timestamp": datetime.now().isoformat(),
        "ports": processes,
        "api_results": api_results,
        "frontend_result": frontend_result,
        "critical_files": {f: Path(f).exists() for f in critical_files}
    }
    
    with open("upload_diagnosis.json", "w") as f:
        json.dump(diagnosis_result, f, indent=2)
    
    print("✅ Diagnosis complete. Results saved to upload_diagnosis.json")
    
    return diagnosis_result

if __name__ == "__main__":
    asyncio.run(main())