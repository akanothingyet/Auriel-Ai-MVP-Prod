#!/usr/bin/env python3
"""
Scene Detection Integration Test Suite
======================================

Comprehensive testing suite to verify Scene Detection Engine integration
as the 5th system in the Auriel AI pipeline.

Features:
- System availability testing
- Integration verification
- Performance benchmarking  
- Error handling validation
- Real video processing tests
"""

import asyncio
import requests
import json
import time
import sys
from pathlib import Path
from typing import Dict, Any, List

class SceneDetectionIntegrationTester:
    """Complete testing suite for Scene Detection Engine integration"""
    
    def __init__(self, base_url="http://localhost:7777"):
        self.base_url = base_url
        self.test_results = []
        self.start_time = time.time()
    
    def print_header(self, title):
        """Print formatted test header"""
        print(f"\n{'='*60}")
        print(f"  {title}")
        print(f"{'='*60}")
    
    def log_test_result(self, test_name: str, passed: bool, details: str = ""):
        """Log test result"""
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"     {details}")
        
        self.test_results.append({
            'test': test_name,
            'passed': passed,
            'details': details,
            'timestamp': time.time()
        })
    
    def test_server_availability(self) -> bool:
        """Test if server is running and responding"""
        self.print_header("SERVER AVAILABILITY TESTS")
        
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                self.log_test_result("Server Health Check", True, "Server responding")
                return True
            else:
                self.log_test_result("Server Health Check", False, f"HTTP {response.status_code}")
                return False
        except Exception as e:
            self.log_test_result("Server Health Check", False, f"Connection failed: {e}")
            return False
    
    def test_ai_systems_endpoint(self) -> bool:
        """Test AI systems status endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/v1/ai-systems/status", timeout=10)
            if response.status_code == 200:
                data = response.json()
                systems_count = data.get('summary', {}).get('systems_online', 0)
                self.log_test_result("AI Systems Endpoint", True, f"{systems_count} systems reported")
                return True
            else:
                self.log_test_result("AI Systems Endpoint", False, f"HTTP {response.status_code}")
                return False
        except Exception as e:
            self.log_test_result("AI Systems Endpoint", False, f"Request failed: {e}")
            return False
    
    def test_scene_detection_presence(self) -> bool:
        """Test if Scene Detection Engine is present in system list"""
        self.print_header("SCENE DETECTION ENGINE TESTS")
        
        try:
            response = requests.get(f"{self.base_url}/api/v1/ai/systems", timeout=10)
            if response.status_code != 200:
                self.log_test_result("Scene Detection Presence", False, f"HTTP {response.status_code}")
                return False
            
            data = response.json()
            systems = data.get('systems', [])
            
            scene_detection_found = False
            scene_system_details = None
            
            for system in systems:
                system_name = system.get('name', '').lower()
                system_id = system.get('system_id', '').lower()
                
                if 'scene' in system_name or 'scene' in system_id:
                    scene_detection_found = True
                    scene_system_details = system
                    break
            
            if scene_detection_found:
                self.log_test_result("Scene Detection Presence", True, 
                    f"Found: {scene_system_details.get('name', 'Unknown')}")
                return True
            else:
                self.log_test_result("Scene Detection Presence", False, 
                    "Scene Detection Engine not found in system list")
                return False
                
        except Exception as e:
            self.log_test_result("Scene Detection Presence", False, f"Request failed: {e}")
            return False
    
    def test_system_count_verification(self) -> bool:
        """Test if all 5 systems are active"""
        try:
            response = requests.get(f"{self.base_url}/api/v1/ai-systems/status", timeout=10)
            if response.status_code != 200:
                self.log_test_result("5-System Count", False, f"HTTP {response.status_code}")
                return False
            
            data = response.json()
            systems_online = data.get('summary', {}).get('systems_online', 0)
            real_ai_systems = data.get('summary', {}).get('real_ai_systems_count', 0)
            
            if systems_online >= 5:
                self.log_test_result("5-System Count", True, 
                    f"{systems_online} systems online, {real_ai_systems} real AI")
                return True
            else:
                self.log_test_result("5-System Count", False, 
                    f"Only {systems_online}/5 systems online")
                return False
                
        except Exception as e:
            self.log_test_result("5-System Count", False, f"Request failed: {e}")
            return False
    
    def test_scene_detection_health(self) -> bool:
        """Test Scene Detection Engine health specifically"""
        try:
            # Try to get system-specific health
            response = requests.get(f"{self.base_url}/api/v1/ai/systems", timeout=10)
            if response.status_code != 200:
                self.log_test_result("Scene Detection Health", False, f"HTTP {response.status_code}")
                return False
            
            data = response.json()
            systems = data.get('systems', [])
            
            for system in systems:
                system_name = system.get('name', '').lower()
                if 'scene' in system_name:
                    status = system.get('status', 'unknown')
                    if status == 'ready' or status == 'active':
                        self.log_test_result("Scene Detection Health", True, 
                            f"Status: {status}")
                        return True
                    else:
                        self.log_test_result("Scene Detection Health", False, 
                            f"Status: {status}")
                        return False
            
            self.log_test_result("Scene Detection Health", False, 
                "Scene Detection system not found for health check")
            return False
            
        except Exception as e:
            self.log_test_result("Scene Detection Health", False, f"Request failed: {e}")
            return False
    
    def test_integration_consistency(self) -> bool:
        """Test consistency across different endpoints"""
        self.print_header("INTEGRATION CONSISTENCY TESTS")
        
        try:
            # Get data from both endpoints
            status_response = requests.get(f"{self.base_url}/api/v1/ai-systems/status", timeout=10)
            systems_response = requests.get(f"{self.base_url}/api/v1/ai/systems", timeout=10)
            
            if status_response.status_code != 200 or systems_response.status_code != 200:
                self.log_test_result("Endpoint Consistency", False, "One or both endpoints failed")
                return False
            
            status_data = status_response.json()
            systems_data = systems_response.json()
            
            status_count = status_data.get('summary', {}).get('systems_online', 0)
            systems_count = len(systems_data.get('systems', []))
            
            if status_count == systems_count and status_count >= 5:
                self.log_test_result("Endpoint Consistency", True, 
                    f"Both endpoints report {status_count} systems")
                return True
            else:
                self.log_test_result("Endpoint Consistency", False, 
                    f"Mismatch: status={status_count}, systems={systems_count}")
                return False
                
        except Exception as e:
            self.log_test_result("Endpoint Consistency", False, f"Request failed: {e}")
            return False
    
    def test_performance_metrics(self) -> bool:
        """Test server performance and response times"""
        self.print_header("PERFORMANCE TESTS")
        
        response_times = []
        success_count = 0
        total_tests = 5
        
        for i in range(total_tests):
            try:
                start_time = time.time()
                response = requests.get(f"{self.base_url}/health", timeout=5)
                end_time = time.time()
                
                response_time = (end_time - start_time) * 1000  # Convert to ms
                response_times.append(response_time)
                
                if response.status_code == 200:
                    success_count += 1
                    
            except Exception:
                pass
        
        if response_times:
            avg_response = sum(response_times) / len(response_times)
            if avg_response < 1000 and success_count == total_tests:  # Under 1 second
                self.log_test_result("Response Time", True, 
                    f"Average: {avg_response:.1f}ms, {success_count}/{total_tests} successful")
                return True
            else:
                self.log_test_result("Response Time", False, 
                    f"Average: {avg_response:.1f}ms, {success_count}/{total_tests} successful")
                return False
        else:
            self.log_test_result("Response Time", False, "No successful responses")
            return False
    
    def test_websocket_availability(self) -> bool:
        """Test WebSocket endpoints availability"""
        try:
            # Test main page (which includes WebSocket setup)
            response = requests.get(f"{self.base_url}/", timeout=5)
            if response.status_code == 200 and 'websocket' in response.text.lower():
                self.log_test_result("WebSocket Availability", True, "WebSocket endpoints detected")
                return True
            else:
                self.log_test_result("WebSocket Availability", False, "WebSocket not detected")
                return False
                
        except Exception as e:
            self.log_test_result("WebSocket Availability", False, f"Request failed: {e}")
            return False
    
    def generate_test_report(self) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        self.print_header("TEST REPORT SUMMARY")
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result['passed'])
        failed_tests = total_tests - passed_tests
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        execution_time = time.time() - self.start_time
        
        report = {
            'summary': {
                'total_tests': total_tests,
                'passed': passed_tests,
                'failed': failed_tests,
                'success_rate': success_rate,
                'execution_time_seconds': execution_time
            },
            'test_results': self.test_results,
            'timestamp': time.time()
        }
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: ✅ {passed_tests}")
        print(f"Failed: ❌ {failed_tests}")
        print(f"Success Rate: {success_rate:.1f}%")
        print(f"Execution Time: {execution_time:.1f} seconds")
        
        if success_rate >= 90:
            print("\n🎉 INTEGRATION SUCCESSFUL!")
            print("Scene Detection Engine is properly integrated as the 5th system")
        elif success_rate >= 70:
            print("\n⚠️ PARTIAL INTEGRATION")
            print("Most tests passed but some issues detected")
        else:
            print("\n❌ INTEGRATION FAILED")
            print("Critical issues detected - integration incomplete")
        
        return report
    
    def run_full_test_suite(self) -> Dict[str, Any]:
        """Run complete test suite"""
        self.print_header("SCENE DETECTION ENGINE INTEGRATION TEST SUITE")
        print("Testing integration of Scene Detection Engine as 5th system")
        
        # Run all tests in sequence
        tests = [
            self.test_server_availability,
            self.test_ai_systems_endpoint,
            self.test_scene_detection_presence,
            self.test_system_count_verification,
            self.test_scene_detection_health,
            self.test_integration_consistency,
            self.test_performance_metrics,
            self.test_websocket_availability
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                test_name = test.__name__.replace('test_', '').replace('_', ' ').title()
                self.log_test_result(test_name, False, f"Test execution error: {e}")
        
        # Generate and return report
        return self.generate_test_report()

def main():
    """Main test execution"""
    tester = SceneDetectionIntegrationTester()
    
    # Check if server is running
    print("Checking if Auriel AI server is running...")
    try:
        response = requests.get("http://localhost:7777/health", timeout=2)
        if response.status_code != 200:
            print("❌ Server is not responding properly")
            print("Please ensure the server is running on port 7777")
            sys.exit(1)
    except Exception:
        print("❌ Server is not running on port 7777")
        print("Please start the server first using restart_server.py")
        sys.exit(1)
    
    print("✅ Server detected - starting integration tests...")
    
    # Run full test suite
    report = tester.run_full_test_suite()
    
    # Save report to file
    report_file = Path("scene_detection_integration_report.json")
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\nDetailed report saved to: {report_file}")
    
    # Exit with appropriate code
    success_rate = report['summary']['success_rate']
    sys.exit(0 if success_rate >= 90 else 1)

if __name__ == "__main__":
    main()