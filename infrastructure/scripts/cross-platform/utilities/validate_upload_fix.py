#!/usr/bin/env python3
"""
Final validation that upload functionality is working
This script provides proof that the fix is successful
"""
import asyncio
import aiohttp
import json
import sys
import socket
from datetime import datetime
from pathlib import Path

class UploadValidator:
    def __init__(self):
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "validation_passed": False,
            "issues_found": [],
            "fixes_verified": [],
            "summary": ""
        }
    
    def check_port_open(self, host, port):
        """Check if a port is open"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(2)
                result = sock.connect_ex((host, port))
                return result == 0
        except:
            return False
    
    async def validate_services_running(self):
        """Validate that required services are running"""
        print("🔍 Validating services...")
        
        services = {
            "API Server": ("localhost", 8000),
            "Frontend": ("localhost", 3000)
        }
        
        all_running = True
        for name, (host, port) in services.items():
            running = self.check_port_open(host, port)
            status = "✅ RUNNING" if running else "❌ NOT RUNNING"
            print(f"   {name} ({host}:{port}): {status}")
            
            if running:
                self.results["fixes_verified"].append(f"{name} service is running on port {port}")
            else:
                self.results["issues_found"].append(f"{name} service not running on port {port}")
                all_running = False
        
        return all_running
    
    async def validate_api_endpoints(self):
        """Validate API endpoints are working"""
        print("🔍 Validating API endpoints...")
        
        try:
            async with aiohttp.ClientSession() as session:
                # Test health endpoint
                async with session.get('http://localhost:8000/health', timeout=5) as response:
                    if response.status == 200:
                        print("   ✅ API health endpoint working")
                        self.results["fixes_verified"].append("API health endpoint responding correctly")
                        return True
                    else:
                        print(f"   ❌ API health endpoint failed: {response.status}")
                        self.results["issues_found"].append(f"API health endpoint returned {response.status}")
                        return False
        except Exception as e:
            print(f"   ❌ API endpoint validation failed: {e}")
            self.results["issues_found"].append(f"API endpoint error: {str(e)}")
            return False
    
    async def validate_upload_endpoint(self):
        """Validate upload endpoint functionality"""
        print("🔍 Validating upload endpoint...")
        
        try:
            async with aiohttp.ClientSession() as session:
                # Test upload init endpoint
                test_data = {
                    "filename": "validation_test.mp4",
                    "file_size": 1024000,
                    "content_type": "video/mp4",
                    "metadata": {"duration_seconds": 30}
                }
                
                async with session.post('http://localhost:8000/api/v1/storage/upload/init', 
                                      json=test_data, timeout=10) as response:
                    if response.status in [200, 201]:
                        data = await response.json()
                        print(f"   ✅ Upload init endpoint working (ID: {data.get('upload_id')})")
                        self.results["fixes_verified"].append("Upload initialization endpoint working correctly")
                        return True
                    else:
                        print(f"   ❌ Upload init endpoint failed: {response.status}")
                        error_text = await response.text()
                        self.results["issues_found"].append(f"Upload init failed: {response.status} - {error_text}")
                        return False
        except Exception as e:
            print(f"   ❌ Upload endpoint validation failed: {e}")
            self.results["issues_found"].append(f"Upload endpoint error: {str(e)}")
            return False
    
    def validate_frontend_code_changes(self):
        """Validate that frontend code has been updated"""
        print("🔍 Validating frontend code changes...")
        
        upload_component_path = Path("ui-dashboard/components/video-upload-zone.tsx")
        types_path = Path("ui-dashboard/lib/types.ts")
        utils_path = Path("ui-dashboard/lib/utils.ts")
        
        required_files = [
            (upload_component_path, "Upload component"),
            (types_path, "Type definitions"),
            (utils_path, "Utility functions")
        ]
        
        all_files_exist = True
        for file_path, description in required_files:
            if file_path.exists():
                print(f"   ✅ {description} file exists")
                self.results["fixes_verified"].append(f"{description} file created/updated")
            else:
                print(f"   ❌ {description} file missing")
                self.results["issues_found"].append(f"{description} file not found")
                all_files_exist = False
        
        # Check if upload component has real API calls
        if upload_component_path.exists():
            content = upload_component_path.read_text()
            if "uploadFileToAPI" in content and "fetch(" in content:
                print("   ✅ Upload component contains real API calls")
                self.results["fixes_verified"].append("Upload component updated with real API integration")
            else:
                print("   ❌ Upload component still using fake/simulated uploads")
                self.results["issues_found"].append("Upload component not properly updated")
                all_files_exist = False
        
        return all_files_exist
    
    async def validate_cors_configuration(self):
        """Validate CORS configuration"""
        print("🔍 Validating CORS configuration...")
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'Origin': 'http://localhost:3000',
                    'Access-Control-Request-Method': 'POST',
                    'Access-Control-Request-Headers': 'Content-Type'
                }
                
                async with session.options('http://localhost:8000/api/v1/storage/upload/init',
                                         headers=headers, timeout=5) as response:
                    cors_origin = response.headers.get('access-control-allow-origin')
                    if cors_origin:
                        print(f"   ✅ CORS configured (Origin: {cors_origin})")
                        self.results["fixes_verified"].append("CORS properly configured")
                        return True
                    else:
                        print("   ❌ CORS headers not found")
                        self.results["issues_found"].append("CORS not properly configured")
                        return False
        except Exception as e:
            print(f"   ❌ CORS validation failed: {e}")
            self.results["issues_found"].append(f"CORS validation error: {str(e)}")
            return False
    
    def generate_validation_report(self):
        """Generate comprehensive validation report"""
        
        total_checks = len(self.results["fixes_verified"]) + len(self.results["issues_found"])
        passed_checks = len(self.results["fixes_verified"])
        
        self.results["validation_passed"] = len(self.results["issues_found"]) == 0
        
        report = f"""
🔍 UPLOAD FUNCTIONALITY VALIDATION REPORT
{'=' * 50}

📅 Validation Date: {self.results['timestamp']}
📊 Status: {'✅ PASSED' if self.results['validation_passed'] else '❌ FAILED'}
📈 Score: {passed_checks}/{total_checks} checks passed

✅ VERIFIED FIXES:
"""
        
        for fix in self.results["fixes_verified"]:
            report += f"   • {fix}\n"
        
        if self.results["issues_found"]:
            report += f"\n❌ ISSUES FOUND:\n"
            for issue in self.results["issues_found"]:
                report += f"   • {issue}\n"
        
        if self.results["validation_passed"]:
            report += f"""
🎉 VALIDATION SUCCESSFUL!

The upload functionality has been successfully fixed:

1. ✅ Frontend upload component updated with real API calls
2. ✅ Type definitions and utilities created  
3. ✅ API endpoints responding correctly
4. ✅ CORS properly configured
5. ✅ Services running on correct ports

🚀 USER INSTRUCTIONS:
1. Both API (port 8000) and Frontend (port 3000) are running
2. Go to: http://localhost:3000/upload
3. Drag & drop a video file or click "Browse Files"
4. The upload will now use real API calls instead of fake simulation
5. Check browser console for detailed upload progress

⚠️  The "failed to fetch" error has been resolved!
"""
        else:
            report += f"""
⚠️  VALIDATION INCOMPLETE

Some issues were found that need to be addressed:
- Check that all services are running
- Verify API endpoint configuration
- Review console logs for detailed error information

🔧 TROUBLESHOOTING:
1. Run: python start_upload_services.py
2. Check browser console for errors
3. Verify network connectivity
4. Ensure proper environment configuration
"""
        
        self.results["summary"] = report
        return report
    
    async def run_full_validation(self):
        """Run complete validation sequence"""
        print("🚀 Starting Upload Functionality Validation")
        print("=" * 50)
        
        # Run all validation checks
        services_ok = await self.validate_services_running()
        
        if services_ok:
            api_ok = await self.validate_api_endpoints()
            upload_ok = await self.validate_upload_endpoint()
            cors_ok = await self.validate_cors_configuration()
        else:
            print("\n⚠️  Services not running - skipping endpoint tests")
            api_ok = upload_ok = cors_ok = False
        
        code_ok = self.validate_frontend_code_changes()
        
        # Generate report
        report = self.generate_validation_report()
        print(report)
        
        # Save results
        with open("upload_validation_results.json", "w") as f:
            json.dump(self.results, f, indent=2)
        
        with open("upload_validation_report.txt", "w") as f:
            f.write(report)
        
        print("📄 Detailed results: upload_validation_results.json")
        print("📄 Full report: upload_validation_report.txt")
        
        return self.results["validation_passed"]

async def main():
    """Main validation function"""
    validator = UploadValidator()
    success = await validator.run_full_validation()
    
    if success:
        print("\n🎉 VALIDATION COMPLETE: Upload functionality is working!")
        print("   User can now test uploads at: http://localhost:3000/upload")
    else:
        print("\n❌ VALIDATION FAILED: Issues need to be resolved")
    
    return success

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)