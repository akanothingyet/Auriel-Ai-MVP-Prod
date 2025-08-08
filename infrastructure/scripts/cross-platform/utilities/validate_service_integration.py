#!/usr/bin/env python3
"""
Service Integration Validation Script
Validates all service connections and integration points.
"""

import os
import sys
import json
import time
import requests
from typing import Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed


class ServiceIntegrationValidator:
    """Validates all Auriel AI service integrations."""
    
    def __init__(self):
        self.results = {}
        self.is_docker = self.detect_docker_environment()
        print(f"Environment detected: {'Docker' if self.is_docker else 'Local'}")
    
    def detect_docker_environment(self) -> bool:
        """Detect if running in Docker environment."""
        return (
            os.getenv('DOCKER_CONTAINER') == 'true' or
            os.getenv('KUBERNETES_SERVICE_HOST') is not None or
            os.path.exists('/.dockerenv') or
            os.getenv('ENVIRONMENT') == 'docker'
        )
    
    def get_service_url(self, service_name: str) -> str:
        """Get service URL based on environment."""
        service_mapping = {
            'postgres': {
                'docker': 'postgres:5432',
                'local': 'localhost:5432'
            },
            'pgbouncer': {
                'docker': 'pgbouncer:6432',
                'local': 'localhost:6432'
            },
            'redis-video': {
                'docker': 'redis-video-master:6380',
                'local': 'localhost:6380'
            },
            'redis-ai': {
                'docker': 'redis-ai-master:6381',
                'local': 'localhost:6381'
            },
            'redis-session': {
                'docker': 'redis-session-master:6382',
                'local': 'localhost:6382'
            },
            'directus': {
                'docker': 'http://directus:8055',
                'local': 'http://localhost:8055'
            },
            'kong': {
                'docker': 'http://kong:8000',
                'local': 'http://localhost:8000'
            },
            'supabase-auth': {
                'docker': 'http://auth:9999',
                'local': 'http://localhost:9999'
            },
            'supabase-rest': {
                'docker': 'http://rest:3000',
                'local': 'http://localhost:3000'
            },
            'supabase-realtime': {
                'docker': 'http://realtime:4000',
                'local': 'http://localhost:4000'
            },
            'supabase-storage': {
                'docker': 'http://storage:5000',
                'local': 'http://localhost:5002'
            },
            'edge-runtime': {
                'docker': 'http://edge-runtime:9998',
                'local': 'http://localhost:9998'
            },
            'ai-orchestrator': {
                'docker': 'http://ai-orchestrator:8000',
                'local': 'http://localhost:8001'
            },
            'upload-handler': {
                'docker': 'http://upload-handler:3000',
                'local': 'http://localhost:3002'
            },
            'video-queue-manager': {
                'docker': 'http://video-queue-manager:3000',
                'local': 'http://localhost:3003'
            },
            'websocket-server': {
                'docker': 'http://websocket-server:3000',
                'local': 'http://localhost:3004'
            }
        }
        
        if service_name in service_mapping:
            return service_mapping[service_name]['docker' if self.is_docker else 'local']
        
        return f"http://localhost:8000"  # Default
    
    def test_http_service(self, name: str, url: str, timeout: int = 5) -> Tuple[bool, str, Optional[Dict]]:
        """Test HTTP service connectivity."""
        try:
            # Try health endpoint first
            health_endpoints = ['/health', '/status', '/api/health', '/api/status', '/_health']
            
            for endpoint in health_endpoints:
                try:
                    test_url = f"{url}{endpoint}"
                    response = requests.get(test_url, timeout=timeout)
                    if response.status_code == 200:
                        return True, f"Health check passed: {test_url}", response.json() if 'json' in response.headers.get('content-type', '') else None
                except requests.exceptions.RequestException:
                    continue
            
            # Try root endpoint
            response = requests.get(url, timeout=timeout)
            if response.status_code < 500:
                return True, f"Service responding: {url} (Status: {response.status_code})", None
            else:
                return False, f"Service error: {url} (Status: {response.status_code})", None
                
        except requests.exceptions.ConnectionError:
            return False, f"Connection failed: {url}", None
        except requests.exceptions.Timeout:
            return False, f"Timeout: {url}", None
        except Exception as e:
            return False, f"Error: {url} - {str(e)}", None
    
    def test_redis_service(self, name: str, host_port: str) -> Tuple[bool, str]:
        """Test Redis service connectivity."""
        try:
            import redis
            
            host, port = host_port.split(':')
            password = os.getenv('REDIS_PASSWORD', 'AurielRedis2024')
            
            r = redis.Redis(host=host, port=int(port), password=password, decode_responses=True)
            
            # Test ping
            result = r.ping()
            if result:
                # Test basic operations
                r.set('test_key', 'test_value', ex=10)
                value = r.get('test_key')
                r.delete('test_key')
                
                return True, f"Redis service healthy: {host_port}"
            else:
                return False, f"Redis ping failed: {host_port}"
                
        except ImportError:
            return False, f"Redis library not available for testing: {host_port}"
        except Exception as e:
            return False, f"Redis connection failed: {host_port} - {str(e)}"
    
    def test_database_service(self) -> Tuple[bool, str]:
        """Test PostgreSQL database connectivity."""
        try:
            import psycopg2
            
            db_url = self.get_database_url()
            conn = psycopg2.connect(db_url)
            cursor = conn.cursor()
            
            # Test basic query
            cursor.execute("SELECT version();")
            version = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            return True, f"Database connected successfully. Version: {version[0][:50]}..."
            
        except ImportError:
            return False, "PostgreSQL library (psycopg2) not available"
        except Exception as e:
            return False, f"Database connection failed: {str(e)}"
    
    def get_database_url(self) -> str:
        """Get database URL."""
        host = 'pgbouncer' if self.is_docker else 'localhost'
        port = 6432
        db_name = os.getenv('DB_NAME', 'auriel_ai_db')
        user = os.getenv('DB_USER', 'postgres')
        password = os.getenv('DB_PASSWORD', '')
        
        return f"postgresql://{user}:{password}@{host}:{port}/{db_name}"
    
    def test_mcp_server_integration(self) -> Tuple[bool, str]:
        """Test MCP Server specific integration."""
        try:
            # Test if MCP server configuration is correct
            from backend.core.service_discovery import get_mcp_server_config
            config = get_mcp_server_config()
            
            # Validate configuration
            required_keys = ['supabase_url', 'supabase_service_role_key']
            for key in required_keys:
                if not config.get(key):
                    return False, f"MCP Server missing configuration: {key}"
            
            return True, f"MCP Server configuration valid: {config['supabase_url']}"
            
        except Exception as e:
            return False, f"MCP Server configuration error: {str(e)}"
    
    def validate_environment_variables(self) -> Tuple[bool, str]:
        """Validate required environment variables."""
        required_env_vars = [
            'DB_PASSWORD',
            'REDIS_PASSWORD',
            'JWT_SECRET',
            'SUPABASE_ANON_KEY',
            'SUPABASE_SERVICE_ROLE_KEY'
        ]
        
        missing_vars = []
        for var in required_env_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            return False, f"Missing environment variables: {', '.join(missing_vars)}"
        
        return True, "All required environment variables present"
    
    def run_comprehensive_validation(self) -> Dict:
        """Run comprehensive service validation."""
        print("🔍 Starting comprehensive service integration validation...")
        print("=" * 70)
        
        # Test environment variables
        env_success, env_msg = self.validate_environment_variables()
        self.results['environment'] = {'success': env_success, 'message': env_msg}
        print(f"{'✅' if env_success else '❌'} Environment Variables: {env_msg}")
        
        # Test database
        db_success, db_msg = self.test_database_service()
        self.results['database'] = {'success': db_success, 'message': db_msg}
        print(f"{'✅' if db_success else '❌'} Database: {db_msg}")
        
        # Test Redis services
        redis_services = ['redis-video', 'redis-ai', 'redis-session']
        for redis_service in redis_services:
            host_port = self.get_service_url(redis_service).replace('http://', '')
            redis_success, redis_msg = self.test_redis_service(redis_service, host_port)
            self.results[redis_service] = {'success': redis_success, 'message': redis_msg}
            print(f"{'✅' if redis_success else '❌'} {redis_service}: {redis_msg}")
        
        # Test HTTP services
        http_services = [
            'directus', 'kong', 'supabase-auth', 'supabase-rest', 
            'supabase-realtime', 'supabase-storage', 'edge-runtime',
            'ai-orchestrator', 'upload-handler', 'video-queue-manager', 'websocket-server'
        ]
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_service = {}
            
            for service in http_services:
                url = self.get_service_url(service)
                future = executor.submit(self.test_http_service, service, url)
                future_to_service[future] = service
            
            for future in as_completed(future_to_service):
                service = future_to_service[future]
                try:
                    success, message, data = future.result()
                    self.results[service] = {
                        'success': success, 
                        'message': message,
                        'data': data
                    }
                    print(f"{'✅' if success else '❌'} {service}: {message}")
                except Exception as e:
                    self.results[service] = {
                        'success': False, 
                        'message': f"Test failed: {str(e)}"
                    }
                    print(f"❌ {service}: Test failed: {str(e)}")
        
        # Test MCP Server integration
        mcp_success, mcp_msg = self.test_mcp_server_integration()
        self.results['mcp_server'] = {'success': mcp_success, 'message': mcp_msg}
        print(f"{'✅' if mcp_success else '❌'} MCP Server: {mcp_msg}")
        
        # Generate summary
        total_services = len(self.results)
        successful_services = sum(1 for result in self.results.values() if result['success'])
        
        print("\n" + "=" * 70)
        print(f"📊 VALIDATION SUMMARY")
        print(f"Total Services: {total_services}")
        print(f"Successful: {successful_services}")
        print(f"Failed: {total_services - successful_services}")
        print(f"Success Rate: {(successful_services / total_services * 100):.1f}%")
        
        if successful_services == total_services:
            print("🎉 ALL SERVICES INTEGRATION SUCCESSFUL!")
        else:
            print("⚠️  SOME SERVICES FAILED - CHECK INTEGRATION")
            
            # Show failed services
            failed_services = [
                name for name, result in self.results.items() 
                if not result['success']
            ]
            print(f"Failed services: {', '.join(failed_services)}")
        
        return self.results
    
    def generate_integration_report(self, filename: str = "integration_validation_report.json"):
        """Generate detailed integration report."""
        report = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'environment': 'docker' if self.is_docker else 'local',
            'results': self.results,
            'summary': {
                'total_services': len(self.results),
                'successful_services': sum(1 for r in self.results.values() if r['success']),
                'failed_services': sum(1 for r in self.results.values() if not r['success']),
                'success_rate': round(sum(1 for r in self.results.values() if r['success']) / len(self.results) * 100, 1)
            }
        }
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📄 Integration report saved to: {filename}")
        return filename


def main():
    """Main validation function."""
    validator = ServiceIntegrationValidator()
    
    try:
        # Run validation
        results = validator.run_comprehensive_validation()
        
        # Generate report
        report_file = validator.generate_integration_report()
        
        # Exit with appropriate code
        failed_count = sum(1 for result in results.values() if not result['success'])
        sys.exit(0 if failed_count == 0 else 1)
        
    except KeyboardInterrupt:
        print("\n⚠️ Validation interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Validation failed with error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()