#!/usr/bin/env python3
"""Test Service Integration - Verify all service URLs are properly configured"""

import os
import sys
import requests
import json
from typing import Dict, List, Tuple
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.service_discovery import ServiceDiscovery


class ServiceIntegrationTester:
    """Test all service integrations with proper URL resolution"""
    
    def __init__(self):
        self.results = []
        self.is_docker = ServiceDiscovery.is_docker_environment()
        
    def test_service_url(self, service_name: str, endpoint: str = "/health") -> Tuple[bool, str]:
        """Test if a service URL is accessible"""
        try:
            url = ServiceDiscovery.get_service_url(service_name)
            
            # Skip Redis as it doesn't have HTTP endpoint
            if service_name == 'redis':
                return True, f"Redis URL configured: {url}"
            
            # Test HTTP endpoint
            test_url = f"{url}{endpoint}"
            response = requests.get(test_url, timeout=5)
            
            if response.status_code < 500:
                return True, f"✅ {service_name}: {url} (Status: {response.status_code})"
            else:
                return False, f"❌ {service_name}: {url} (Status: {response.status_code})"
                
        except requests.exceptions.ConnectionError:
            return False, f"❌ {service_name}: Connection failed to {url}"
        except Exception as e:
            return False, f"❌ {service_name}: {str(e)}"
    
    def test_directus(self) -> Tuple[bool, str]:
        """Test Directus connection"""
        try:
            url = ServiceDiscovery.get_directus_url()
            response = requests.get(f"{url}/server/health", timeout=5)
            
            if response.status_code == 200:
                return True, f"✅ Directus: {url} - Healthy"
            else:
                return False, f"❌ Directus: {url} - Status {response.status_code}"
                
        except Exception as e:
            return False, f"❌ Directus: {str(e)}"
    
    def test_supabase(self) -> Tuple[bool, str]:
        """Test Supabase connection"""
        try:
            url = ServiceDiscovery.get_supabase_url()
            # Supabase health endpoint varies, try REST endpoint
            response = requests.get(f"{url}/rest/v1/", timeout=5)
            
            if response.status_code in [200, 401, 404]:  # 401/404 means it's responding
                return True, f"✅ Supabase: {url} - Responding"
            else:
                return False, f"❌ Supabase: {url} - Status {response.status_code}"
                
        except Exception as e:
            return False, f"❌ Supabase: {str(e)}"
    
    def test_ai_orchestrator(self) -> Tuple[bool, str]:
        """Test AI Orchestrator connection"""
        try:
            url = ServiceDiscovery.get_ai_orchestrator_url()
            response = requests.get(f"{url}/health", timeout=5)
            
            if response.status_code == 200:
                return True, f"✅ AI Orchestrator: {url} - Healthy"
            else:
                return False, f"❌ AI Orchestrator: {url} - Status {response.status_code}"
                
        except Exception as e:
            return False, f"❌ AI Orchestrator: Not running or {str(e)}"
    
    def test_environment_variables(self) -> List[Tuple[str, bool, str]]:
        """Test all environment variables are set"""
        env_vars = [
            ('DIRECTUS_URL', 'Directus External URL'),
            ('DIRECTUS_INTERNAL_URL', 'Directus Internal URL'),
            ('SUPABASE_URL', 'Supabase External URL'),
            ('SUPABASE_INTERNAL_URL', 'Supabase Internal URL'),
            ('AI_ORCHESTRATOR_URL', 'AI Orchestrator External URL'),
            ('AI_ORCHESTRATOR_INTERNAL_URL', 'AI Orchestrator Internal URL'),
            ('REDIS_URL', 'Redis URL'),
        ]
        
        results = []
        for var, description in env_vars:
            value = os.environ.get(var)
            if value:
                results.append((description, True, f"✅ {var}: {value}"))
            else:
                # Just show as not set without trying to access private attributes
                results.append((description, False, f"⚠️  {var}: Not set (using defaults)"))
        
        return results
    
    def run_all_tests(self):
        """Run all integration tests"""
        print("=" * 60)
        print("SERVICE INTEGRATION TEST REPORT")
        print(f"Timestamp: {datetime.now().isoformat()}")
        print(f"Environment: {'Docker' if self.is_docker else 'Local'}")
        print("=" * 60)
        
        # Test environment variables
        print("\n## Environment Variables")
        print("-" * 40)
        env_results = self.test_environment_variables()
        for desc, success, message in env_results:
            print(message)
        
        # Test service connections
        print("\n## Service Connections")
        print("-" * 40)
        
        # Test each service
        services = [
            ('directus', self.test_directus),
            ('supabase', self.test_supabase),
            ('ai_orchestrator', self.test_ai_orchestrator),
        ]
        
        all_success = True
        for service_name, test_func in services:
            success, message = test_func()
            print(message)
            if not success:
                all_success = False
        
        # Test Redis separately
        print(f"✅ Redis: {ServiceDiscovery.get_redis_url()} - Configured")
        
        # Summary
        print("\n## Summary")
        print("-" * 40)
        if all_success:
            print("✅ All services are properly configured!")
        else:
            print("⚠️  Some services need attention. Check the logs above.")
        
        # Recommendations
        print("\n## Recommendations")
        print("-" * 40)
        if not self.is_docker:
            print("- Running in local environment. Make sure all services are started.")
            print("- Use 'docker-compose up' to start all services.")
        else:
            print("- Running in Docker environment. Using internal service names.")
            print("- Verify all services are in the same Docker network.")
        
        print("\n## Service Discovery Configuration")
        print("-" * 40)
        for service in ['directus', 'supabase', 'ai_orchestrator', 'redis']:
            internal_url = ServiceDiscovery.get_service_url(service, use_internal=True)
            external_url = ServiceDiscovery.get_service_url(service, use_internal=False)
            print(f"{service.capitalize()}:")
            print(f"  Internal: {internal_url}")
            print(f"  External: {external_url}")
            print(f"  Current: {ServiceDiscovery.get_service_url(service)}")
            print()


if __name__ == "__main__":
    tester = ServiceIntegrationTester()
    tester.run_all_tests()