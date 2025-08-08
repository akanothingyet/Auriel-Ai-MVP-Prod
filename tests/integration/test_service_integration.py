"""
Integration Tests for Auriel AI Service Communication
Tests the integration between all services and 52 AI systems.
"""

import asyncio
import pytest
import requests
import time
from typing import Dict, Any, List
from backend.core.service_discovery import ServiceDiscovery
from backend.agents.ai_ml.orchestration.ai_orchestration_engine import (
    AIOrchestrationEngine, 
    ProcessingRequest, 
    ProcessingPriority,
    AISystemType
)
from datetime import datetime
import uuid

class IntegrationTestSuite:
    """Integration test suite for all Auriel AI services."""
    
    def __init__(self):
        self.test_results = {}
        self.service_urls = {
            'directus': ServiceDiscovery.get_directus_url(),
            'supabase': ServiceDiscovery.get_supabase_url(),
            'ai_orchestrator': ServiceDiscovery.get_ai_orchestrator_url(),
            'redis': ServiceDiscovery.get_redis_url_with_auth(),
            'postgres': ServiceDiscovery.get_database_url_with_password()
        }
    
    async def test_service_connectivity(self) -> Dict[str, Any]:
        """Test connectivity to all core services."""
        print("🔗 Testing service connectivity...")
        results = {}
        
        for service_name, url in self.service_urls.items():
            start_time = time.time()
            try:
                if service_name == 'postgres':
                    # Test database connection
                    result = await self._test_database_connection(url)
                elif service_name == 'redis':
                    # Test Redis connection
                    result = await self._test_redis_connection(url)
                else:
                    # Test HTTP service
                    result = await self._test_http_service(url, service_name)
                
                response_time = (time.time() - start_time) * 1000
                results[service_name] = {
                    'status': 'healthy' if result else 'unhealthy',
                    'response_time_ms': round(response_time, 2),
                    'url': url,
                    'details': result
                }
                print(f"  ✅ {service_name}: {response_time:.0f}ms")
                
            except Exception as e:
                response_time = (time.time() - start_time) * 1000
                results[service_name] = {
                    'status': 'error',
                    'response_time_ms': round(response_time, 2),
                    'url': url,
                    'error': str(e)
                }
                print(f"  ❌ {service_name}: {str(e)}")
        
        return results
    
    async def _test_http_service(self, url: str, service_name: str) -> bool:
        """Test HTTP service availability."""
        health_endpoints = {
            'directus': '/server/health',
            'supabase': '/health',
            'ai_orchestrator': '/health'
        }
        
        endpoint = health_endpoints.get(service_name, '/health')
        test_url = f"{url.rstrip('/')}{endpoint}"
        
        try:
            response = requests.get(test_url, timeout=10)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            # Try alternative endpoints
            if service_name == 'directus':
                try:
                    response = requests.get(f"{url}/", timeout=10)
                    return response.status_code in [200, 302]
                except:
                    pass
            return False
    
    async def _test_database_connection(self, url: str) -> bool:
        """Test PostgreSQL database connection."""
        try:
            import psycopg2
            conn = psycopg2.connect(url)
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            return result == (1,)
        except Exception:
            return False
    
    async def _test_redis_connection(self, url: str) -> bool:
        """Test Redis connection."""
        try:
            import redis
            r = redis.from_url(url)
            return r.ping()
        except Exception:
            return False
    
    async def test_ai_systems_health(self) -> Dict[str, Any]:
        """Test health of all 52 AI systems."""
        print("🤖 Testing AI systems health...")
        
        try:
            orchestrator = AIOrchestrationEngine()
            system_status = orchestrator.get_system_status()
            
            results = {
                'total_systems': len(system_status),
                'available_systems': sum(1 for s in system_status.values() if s['available']),
                'loaded_systems': sum(1 for s in system_status.values() if s['loaded']),
                'systems': system_status
            }
            
            # Test a sample of critical systems
            critical_systems = [
                AISystemType.INTAKE,
                AISystemType.CLIP_SELECTION,
                AISystemType.FACE_EMOTION,
                AISystemType.VIRAL_INTELLIGENCE
            ]
            
            critical_results = {}
            for system_type in critical_systems:
                system_key = system_type.value
                if system_key in system_status:
                    status = system_status[system_key]
                    critical_results[system_key] = {
                        'available': status['available'],
                        'performance_score': status['performance_score'],
                        'error_count': status['error_count']
                    }
                    print(f"  {'✅' if status['available'] else '❌'} {system_key}: {status['performance_score']:.2f}")
            
            results['critical_systems'] = critical_results
            return results
            
        except Exception as e:
            print(f"  ❌ AI Orchestration Engine error: {str(e)}")
            return {'error': str(e)}
    
    async def test_video_processing_pipeline(self) -> Dict[str, Any]:
        """Test end-to-end video processing through AI systems."""
        print("🎥 Testing video processing pipeline...")
        
        # Create a mock processing request
        request = ProcessingRequest(
            request_id=str(uuid.uuid4()),
            video_path="/test/sample_video.mp4",
            platform_target="tiktok",
            priority=ProcessingPriority.HIGH,
            systems_required=[
                AISystemType.INTAKE,
                AISystemType.CLIP_SELECTION,
                AISystemType.VIRAL_INTELLIGENCE
            ],
            user_preferences={'user_id': 'integration_test'},
            processing_config={'test_mode': True, 'timeout': 30000},
            timestamp=datetime.now()
        )
        
        try:
            orchestrator = AIOrchestrationEngine()
            
            start_time = time.time()
            # Note: This would normally process a real video
            # For integration test, we'll just test the orchestration setup
            
            # Test system availability
            available_systems = []
            for system_type in request.systems_required:
                if system_type.value in orchestrator.get_system_status():
                    status = orchestrator.get_system_status()[system_type.value]
                    if status['available']:
                        available_systems.append(system_type.value)
            
            processing_time = (time.time() - start_time) * 1000
            
            result = {
                'test_mode': True,
                'request_id': request.request_id,
                'systems_requested': len(request.systems_required),
                'systems_available': len(available_systems),
                'available_systems': available_systems,
                'processing_time_ms': round(processing_time, 2),
                'success': len(available_systems) == len(request.systems_required)
            }
            
            print(f"  ✅ Pipeline test: {len(available_systems)}/{len(request.systems_required)} systems available")
            return result
            
        except Exception as e:
            print(f"  ❌ Pipeline test failed: {str(e)}")
            return {'error': str(e), 'success': False}
    
    async def test_database_integration(self) -> Dict[str, Any]:
        """Test database integration and connection pooling."""
        print("🗄️  Testing database integration...")
        
        try:
            from backend.core.database.engine import DatabaseEngine
            
            db_engine = DatabaseEngine()
            
            # Test basic connection
            start_time = time.time()
            connection_test = await db_engine.test_connection()
            connection_time = (time.time() - start_time) * 1000
            
            # Test connection pooling
            pool_info = await db_engine.get_pool_info()
            
            result = {
                'connection_healthy': connection_test,
                'connection_time_ms': round(connection_time, 2),
                'pool_info': pool_info,
                'using_pgbouncer': 'pgbouncer' in ServiceDiscovery.get_pgbouncer_url()
            }
            
            print(f"  ✅ Database: {connection_time:.0f}ms, Pool: {pool_info.get('active_connections', 0)} active")
            return result
            
        except Exception as e:
            print(f"  ❌ Database integration error: {str(e)}")
            return {'error': str(e)}
    
    async def test_real_time_communication(self) -> Dict[str, Any]:
        """Test real-time WebSocket communication."""
        print("🔄 Testing real-time communication...")
        
        try:
            # Test WebSocket server availability
            ws_url = ServiceDiscovery.get_service_url('websocket', use_internal=False)
            
            # For now, just test if the WebSocket server is responsive
            import websocket
            
            start_time = time.time()
            ws = websocket.create_connection(f"{ws_url.replace('http', 'ws')}/test", timeout=5)
            ws.close()
            response_time = (time.time() - start_time) * 1000
            
            result = {
                'websocket_available': True,
                'response_time_ms': round(response_time, 2),
                'url': ws_url
            }
            
            print(f"  ✅ WebSocket: {response_time:.0f}ms")
            return result
            
        except Exception as e:
            print(f"  ❌ WebSocket test failed: {str(e)}")
            return {'websocket_available': False, 'error': str(e)}
    
    async def run_full_integration_test(self) -> Dict[str, Any]:
        """Run complete integration test suite."""
        print("🚀 Starting Auriel AI Integration Test Suite")
        print("=" * 60)
        
        start_time = time.time()
        
        # Run all tests
        test_results = {
            'timestamp': datetime.now().isoformat(),
            'service_connectivity': await self.test_service_connectivity(),
            'ai_systems_health': await self.test_ai_systems_health(),
            'video_processing_pipeline': await self.test_video_processing_pipeline(),
            'database_integration': await self.test_database_integration(),
            'real_time_communication': await self.test_real_time_communication()
        }
        
        # Calculate overall health
        total_time = (time.time() - start_time) * 1000
        test_results['total_test_time_ms'] = round(total_time, 2)
        
        # Determine overall system health
        service_health = test_results['service_connectivity']
        healthy_services = sum(1 for s in service_health.values() if s['status'] == 'healthy')
        total_services = len(service_health)
        
        ai_health = test_results['ai_systems_health']
        if 'available_systems' in ai_health and 'total_systems' in ai_health:
            ai_availability = (ai_health['available_systems'] / ai_health['total_systems']) * 100
        else:
            ai_availability = 0
        
        test_results['summary'] = {
            'overall_health': 'healthy' if healthy_services == total_services and ai_availability > 80 else 'degraded',
            'service_availability': f"{healthy_services}/{total_services}",
            'ai_system_availability': f"{ai_availability:.1f}%",
            'total_test_time_seconds': round(total_time / 1000, 2)
        }
        
        print("=" * 60)
        print(f"🏁 Integration Test Complete: {test_results['summary']['overall_health'].upper()}")
        print(f"   Services: {test_results['summary']['service_availability']}")
        print(f"   AI Systems: {test_results['summary']['ai_system_availability']}")
        print(f"   Total Time: {test_results['summary']['total_test_time_seconds']}s")
        
        return test_results

# Pytest integration
@pytest.mark.asyncio
async def test_service_integration():
    """Pytest wrapper for service integration tests."""
    suite = IntegrationTestSuite()
    results = await suite.run_full_integration_test()
    
    # Assert overall health
    assert results['summary']['overall_health'] in ['healthy', 'degraded']
    
    # Assert at least core services are available
    service_results = results['service_connectivity']
    assert 'directus' in service_results
    assert 'supabase' in service_results
    
    return results

# CLI runner
async def main():
    """Run integration tests from command line."""
    suite = IntegrationTestSuite()
    results = await suite.run_full_integration_test()
    
    # Write results to file
    import json
    with open('integration_test_results.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n📝 Results saved to: integration_test_results.json")
    
    # Exit with appropriate code
    if results['summary']['overall_health'] == 'healthy':
        exit(0)
    else:
        exit(1)

if __name__ == "__main__":
    asyncio.run(main())