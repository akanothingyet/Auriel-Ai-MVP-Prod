#!/usr/bin/env python3
"""
Frontend Upload Page Test
=========================
Tests the frontend upload page and its communication with backend services
"""

import requests
import json
import time
from datetime import datetime

def test_frontend_upload_functionality():
    """Test frontend upload page and API endpoints"""
    print("🎬 Testing Frontend Upload Functionality...")
    print("=" * 60)
    
    test_results = {
        'timestamp': datetime.utcnow().isoformat(),
        'tests': {}
    }
    
    # Test 1: Frontend Upload Page Accessibility
    print("1. Testing Frontend Upload Page Access...")
    try:
        response = requests.get('http://localhost:3000/upload', timeout=10)
        if response.status_code == 200:
            print("   ✅ Upload page accessible")
            test_results['tests']['upload_page_access'] = {
                'status': 'pass',
                'details': 'Page loads successfully',
                'http_code': response.status_code
            }
        else:
            print(f"   ⚠️  Upload page returned HTTP {response.status_code}")
            test_results['tests']['upload_page_access'] = {
                'status': 'warning',
                'details': f'HTTP {response.status_code}',
                'http_code': response.status_code
            }
    except Exception as e:
        print(f"   ❌ Upload page not accessible: {str(e)}")
        test_results['tests']['upload_page_access'] = {
            'status': 'fail',
            'error': str(e)
        }
    
    # Test 2: Backend Upload Handler
    print("2. Testing Backend Upload Handler...")
    try:
        # Test the upload handler endpoint
        response = requests.get('http://localhost:3102/health', timeout=5)
        if response.status_code == 200:
            print("   ✅ Backend upload handler is responding")
            test_results['tests']['backend_upload_handler'] = {
                'status': 'pass',
                'details': 'Upload handler responsive'
            }
        else:
            print(f"   ⚠️  Backend upload handler returned HTTP {response.status_code}")
            test_results['tests']['backend_upload_handler'] = {
                'status': 'warning',
                'http_code': response.status_code
            }
    except Exception as e:
        print(f"   ❌ Backend upload handler not accessible: {str(e)}")
        test_results['tests']['backend_upload_handler'] = {
            'status': 'fail',
            'error': str(e)
        }
    
    # Test 3: Upload API Routes
    print("3. Testing Upload API Routes...")
    api_routes = [
        '/api/upload/single',
        '/api/upload/initialize',
        '/api/upload/chunk'
    ]
    
    route_results = {}
    for route in api_routes:
        try:
            # Test if the route exists (GET request to check if endpoint is configured)
            response = requests.get(f'http://localhost:3000{route}', timeout=5)
            # Even if it returns 405 (Method Not Allowed), it means the route exists
            if response.status_code in [200, 405, 400]:
                print(f"   ✅ Route {route} is configured")
                route_results[route] = {'status': 'configured', 'http_code': response.status_code}
            else:
                print(f"   ⚠️  Route {route} returned HTTP {response.status_code}")
                route_results[route] = {'status': 'warning', 'http_code': response.status_code}
        except Exception as e:
            print(f"   ❌ Route {route} not accessible: {str(e)}")
            route_results[route] = {'status': 'fail', 'error': str(e)}
    
    test_results['tests']['api_routes'] = route_results
    
    # Test 4: AI Orchestrator Communication
    print("4. Testing AI Orchestrator Communication...")
    try:
        response = requests.get('http://localhost:8001/health', timeout=5)
        if response.status_code == 200:
            print("   ✅ AI Orchestrator is accessible")
            test_results['tests']['ai_orchestrator'] = {
                'status': 'pass',
                'details': 'AI Orchestrator responding'
            }
        else:
            print(f"   ⚠️  AI Orchestrator returned HTTP {response.status_code}")
            test_results['tests']['ai_orchestrator'] = {
                'status': 'warning',
                'http_code': response.status_code
            }
    except Exception as e:
        print(f"   ❌ AI Orchestrator not accessible: {str(e)}")
        test_results['tests']['ai_orchestrator'] = {
            'status': 'fail',
            'error': str(e)
        }
    
    # Test 5: Database Connectivity (through API)
    print("5. Testing Database Connectivity...")
    try:
        # Test Directus as a proxy for database connectivity
        response = requests.get('http://localhost:8055/server/health', timeout=5)
        if response.status_code == 200:
            print("   ✅ Database connectivity confirmed (via Directus)")
            test_results['tests']['database_connectivity'] = {
                'status': 'pass',
                'details': 'Database accessible via Directus'
            }
        else:
            print(f"   ⚠️  Database connectivity uncertain (Directus HTTP {response.status_code})")
            test_results['tests']['database_connectivity'] = {
                'status': 'warning',
                'http_code': response.status_code
            }
    except Exception as e:
        print(f"   ❌ Database connectivity test failed: {str(e)}")
        test_results['tests']['database_connectivity'] = {
            'status': 'fail',
            'error': str(e)
        }
    
    print("\n" + "=" * 60)
    
    # Calculate overall test status
    passed_tests = sum(1 for test in test_results['tests'].values() 
                      if isinstance(test, dict) and test.get('status') == 'pass')
    warning_tests = sum(1 for test in test_results['tests'].values() 
                       if isinstance(test, dict) and test.get('status') == 'warning')
    failed_tests = sum(1 for test in test_results['tests'].values() 
                      if isinstance(test, dict) and test.get('status') == 'fail')
    
    # Count API route tests separately
    if 'api_routes' in test_results['tests']:
        for route_result in test_results['tests']['api_routes'].values():
            if route_result.get('status') == 'configured':
                passed_tests += 1
            elif route_result.get('status') == 'warning':
                warning_tests += 1
            elif route_result.get('status') == 'fail':
                failed_tests += 1
    
    total_tests = passed_tests + warning_tests + failed_tests
    
    print(f"📊 Test Summary:")
    print(f"   ✅ Passed: {passed_tests}")
    print(f"   ⚠️  Warnings: {warning_tests}")
    print(f"   ❌ Failed: {failed_tests}")
    print(f"   📈 Total: {total_tests}")
    
    if failed_tests == 0 and warning_tests <= 2:
        overall_status = "READY_FOR_INTEGRATION"
        print("🎉 Frontend upload functionality is ready for integration testing!")
    elif failed_tests <= 2:
        overall_status = "PARTIAL_FUNCTIONALITY"
        print("⚠️  Frontend upload has partial functionality. Some issues need resolution.")
    else:
        overall_status = "NOT_READY"
        print("❌ Frontend upload functionality has significant issues. Cannot proceed with integration testing.")
    
    test_results['summary'] = {
        'overall_status': overall_status,
        'passed_tests': passed_tests,
        'warning_tests': warning_tests,
        'failed_tests': failed_tests,
        'total_tests': total_tests
    }
    
    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'frontend_upload_test_results_{timestamp}.json'
    with open(filename, 'w') as f:
        json.dump(test_results, f, indent=2)
    
    print(f"\n📄 Detailed results saved to: {filename}")
    
    return overall_status

if __name__ == "__main__":
    status = test_frontend_upload_functionality()
    exit(0 if status == "READY_FOR_INTEGRATION" else 1)