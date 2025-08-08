#!/usr/bin/env python3
"""
Auriel AI MCP Infrastructure Validation Script
Comprehensive testing suite for all MCP services and their integrations
"""

import json
import time
import asyncio
import aiohttp
import psycopg2
import redis
import requests
from datetime import datetime
from typing import Dict, List, Tuple, Any
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MCPInfrastructureValidator:
    """Comprehensive validator for MCP infrastructure services"""
    
    def __init__(self):
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'services': {},
            'overall_status': 'unknown',
            'summary': {
                'total_services': 0,
                'healthy_services': 0,
                'unhealthy_services': 0,
                'warning_services': 0
            }
        }
        
        # Service endpoints configuration
        self.services = {
            'postgresql': {
                'type': 'database',
                'host': 'localhost',
                'port': 5432,
                'test_func': self.test_postgresql
            },
            'pgbouncer': {
                'type': 'database',
                'host': 'localhost',
                'port': 6432,
                'test_func': self.test_pgbouncer
            },
            'redis': {
                'type': 'cache',
                'host': 'localhost',
                'port': 6379,
                'test_func': self.test_redis
            },
            'rabbitmq': {
                'type': 'message_broker',
                'url': 'http://localhost:15672/api/overview',
                'test_func': self.test_rabbitmq
            },
            'kafka': {
                'type': 'message_broker',
                'host': 'localhost',
                'port': 9092,
                'test_func': self.test_kafka
            },
            'mlflow': {
                'type': 'ai_ml',
                'url': 'http://localhost:5000/health',
                'test_func': self.test_mlflow
            },
            'milvus': {
                'type': 'ai_ml',
                'url': 'http://localhost:9091/health',
                'test_func': self.test_milvus
            },
            'minio': {
                'type': 'storage',
                'url': 'http://localhost:9000/minio/health/live',
                'test_func': self.test_minio
            },
            'temporal': {
                'type': 'workflow',
                'url': 'http://localhost:8088/health',
                'test_func': self.test_temporal
            },
            'prometheus': {
                'type': 'monitoring',
                'url': 'http://localhost:9090/-/healthy',
                'test_func': self.test_prometheus
            },
            'grafana': {
                'type': 'monitoring',
                'url': 'http://localhost:3001/api/health',
                'test_func': self.test_grafana
            },
            'alertmanager': {
                'type': 'monitoring',
                'url': 'http://localhost:9093/-/healthy',
                'test_func': self.test_alertmanager
            },
            'jaeger': {
                'type': 'monitoring',
                'url': 'http://localhost:16686/',
                'test_func': self.test_jaeger
            },
            'kong': {
                'type': 'api_gateway',
                'url': 'http://localhost:8001/',
                'test_func': self.test_kong
            }
        }
    
    async def validate_all_services(self) -> Dict[str, Any]:
        """Run validation for all services"""
        logger.info("Starting MCP Infrastructure validation...")
        
        tasks = []
        for service_name, config in self.services.items():
            task = asyncio.create_task(
                self.validate_service(service_name, config),
                name=service_name
            )
            tasks.append(task)
        
        # Wait for all validations to complete
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Calculate summary
        self.calculate_summary()
        
        return self.results
    
    async def validate_service(self, service_name: str, config: Dict[str, Any]):
        """Validate a single service"""
        logger.info(f"Validating {service_name}...")
        
        start_time = time.time()
        try:
            result = await config['test_func'](config)
            execution_time = time.time() - start_time
            
            self.results['services'][service_name] = {
                'status': result.get('status', 'unknown'),
                'message': result.get('message', ''),
                'details': result.get('details', {}),
                'execution_time': round(execution_time, 3),
                'type': config.get('type', 'unknown')
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            self.results['services'][service_name] = {
                'status': 'error',
                'message': f"Validation failed: {str(e)}",
                'details': {},
                'execution_time': round(execution_time, 3),
                'type': config.get('type', 'unknown')
            }
            logger.error(f"Error validating {service_name}: {e}")
    
    async def test_postgresql(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test PostgreSQL database connectivity and basic operations"""
        try:
            conn = psycopg2.connect(
                host=config['host'],
                port=config['port'],
                database='auriel_ai_db',
                user='postgres',
                password='postgres',  # Use environment variable in production
                connect_timeout=10
            )
            
            cursor = conn.cursor()
            
            # Test basic query
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]
            
            # Test table creation and operations
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS mcp_test (
                    id SERIAL PRIMARY KEY,
                    test_data TEXT,
                    created_at TIMESTAMP DEFAULT NOW()
                );
            """)
            
            # Insert test data
            cursor.execute(
                "INSERT INTO mcp_test (test_data) VALUES (%s) RETURNING id;",
                ("MCP Infrastructure Test",)
            )
            test_id = cursor.fetchone()[0]
            
            # Clean up
            cursor.execute("DELETE FROM mcp_test WHERE id = %s;", (test_id,))
            conn.commit()
            
            cursor.close()
            conn.close()
            
            return {
                'status': 'healthy',
                'message': 'PostgreSQL is responding and functional',
                'details': {
                    'version': version,
                    'operations': 'CRUD operations successful'
                }
            }
            
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': f'PostgreSQL connection failed: {str(e)}',
                'details': {}
            }
    
    async def test_pgbouncer(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test pgBouncer connection pooler"""
        try:
            conn = psycopg2.connect(
                host=config['host'],
                port=config['port'],
                database='auriel_ai_db',
                user='postgres',
                password='postgres',
                connect_timeout=10
            )
            
            cursor = conn.cursor()
            cursor.execute("SELECT 1;")
            result = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            
            return {
                'status': 'healthy',
                'message': 'pgBouncer is responding',
                'details': {'test_query_result': result}
            }
            
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': f'pgBouncer connection failed: {str(e)}',
                'details': {}
            }
    
    async def test_redis(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test Redis cache functionality"""
        try:
            r = redis.Redis(
                host=config['host'],
                port=config['port'],
                password='AurielRedis2024',  # Use environment variable in production
                socket_timeout=10,
                decode_responses=True
            )
            
            # Test basic operations
            test_key = f"mcp_test_{int(time.time())}"
            test_value = "MCP Infrastructure Test"
            
            # Set value
            r.set(test_key, test_value, ex=60)  # Expire in 60 seconds
            
            # Get value
            retrieved_value = r.get(test_key)
            
            # Test pub/sub
            pubsub = r.pubsub()
            pubsub.subscribe('mcp_test_channel')
            
            # Clean up
            r.delete(test_key)
            pubsub.close()
            
            # Get info
            info = r.info('memory')
            
            return {
                'status': 'healthy',
                'message': 'Redis is responding and functional',
                'details': {
                    'test_operation': 'successful',
                    'memory_usage': info.get('used_memory_human', 'unknown'),
                    'connected_clients': r.info().get('connected_clients', 0)
                }
            }
            
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': f'Redis connection failed: {str(e)}',
                'details': {}
            }
    
    async def test_http_service(self, url: str, service_name: str, 
                               auth: Tuple[str, str] = None,
                               timeout: int = 10) -> Dict[str, Any]:
        """Generic HTTP service test"""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as session:
                auth_header = None
                if auth:
                    import base64
                    credentials = base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode()
                    auth_header = {'Authorization': f'Basic {credentials}'}
                
                async with session.get(url, headers=auth_header) as response:
                    status_code = response.status
                    
                    if status_code == 200:
                        try:
                            content = await response.json()
                        except:
                            content = await response.text()
                            content = content[:200] + "..." if len(content) > 200 else content
                        
                        return {
                            'status': 'healthy',
                            'message': f'{service_name} is responding',
                            'details': {
                                'status_code': status_code,
                                'response_preview': str(content)[:100]
                            }
                        }
                    else:
                        return {
                            'status': 'warning',
                            'message': f'{service_name} returned status {status_code}',
                            'details': {'status_code': status_code}
                        }
                        
        except asyncio.TimeoutError:
            return {
                'status': 'unhealthy',
                'message': f'{service_name} request timed out',
                'details': {}
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': f'{service_name} request failed: {str(e)}',
                'details': {}
            }
    
    async def test_rabbitmq(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test RabbitMQ message broker"""
        return await self.test_http_service(
            config['url'], 
            'RabbitMQ',
            auth=('auriel', 'AurielMQ2024')
        )
    
    async def test_kafka(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test Kafka message broker"""
        try:
            # Simple socket connection test
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            result = sock.connect_ex((config['host'], config['port']))
            sock.close()
            
            if result == 0:
                return {
                    'status': 'healthy',
                    'message': 'Kafka is accepting connections',
                    'details': {'port_accessible': True}
                }
            else:
                return {
                    'status': 'unhealthy',
                    'message': 'Kafka port is not accessible',
                    'details': {'port_accessible': False}
                }
                
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': f'Kafka connection test failed: {str(e)}',
                'details': {}
            }
    
    async def test_mlflow(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test MLflow experiment tracking"""
        return await self.test_http_service(config['url'], 'MLflow')
    
    async def test_milvus(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test Milvus vector database"""
        return await self.test_http_service(config['url'], 'Milvus')
    
    async def test_minio(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test MinIO object storage"""
        return await self.test_http_service(config['url'], 'MinIO')
    
    async def test_temporal(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test Temporal workflow engine"""
        return await self.test_http_service(config['url'], 'Temporal')
    
    async def test_prometheus(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test Prometheus monitoring"""
        return await self.test_http_service(config['url'], 'Prometheus')
    
    async def test_grafana(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test Grafana visualization"""
        return await self.test_http_service(config['url'], 'Grafana')
    
    async def test_alertmanager(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test AlertManager"""
        return await self.test_http_service(config['url'], 'AlertManager')
    
    async def test_jaeger(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test Jaeger tracing"""
        return await self.test_http_service(config['url'], 'Jaeger')
    
    async def test_kong(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Test Kong API Gateway"""
        return await self.test_http_service(config['url'], 'Kong')
    
    def calculate_summary(self):
        """Calculate validation summary"""
        total = len(self.services)
        healthy = sum(1 for result in self.results['services'].values() 
                     if result['status'] == 'healthy')
        unhealthy = sum(1 for result in self.results['services'].values() 
                       if result['status'] == 'unhealthy')
        warning = sum(1 for result in self.results['services'].values() 
                     if result['status'] == 'warning')
        
        self.results['summary'] = {
            'total_services': total,
            'healthy_services': healthy,
            'unhealthy_services': unhealthy,
            'warning_services': warning
        }
        
        # Determine overall status
        if unhealthy == 0 and warning == 0:
            self.results['overall_status'] = 'healthy'
        elif unhealthy == 0:
            self.results['overall_status'] = 'warning'
        else:
            self.results['overall_status'] = 'unhealthy'
    
    def print_results(self):
        """Print validation results in a readable format"""
        print("\n" + "="*80)
        print("🔍 AURIEL AI MCP INFRASTRUCTURE VALIDATION REPORT")
        print("="*80)
        
        print(f"\n📊 SUMMARY:")
        summary = self.results['summary']
        print(f"   Total Services: {summary['total_services']}")
        print(f"   ✅ Healthy: {summary['healthy_services']}")
        print(f"   ⚠️  Warning: {summary['warning_services']}")
        print(f"   ❌ Unhealthy: {summary['unhealthy_services']}")
        print(f"   🎯 Overall Status: {self.results['overall_status'].upper()}")
        
        print(f"\n🔧 SERVICE DETAILS:")
        
        # Group services by type
        services_by_type = {}
        for service_name, result in self.results['services'].items():
            service_type = result['type']
            if service_type not in services_by_type:
                services_by_type[service_type] = []
            services_by_type[service_type].append((service_name, result))
        
        for service_type, services in services_by_type.items():
            print(f"\n   📁 {service_type.upper().replace('_', ' ')} SERVICES:")
            for service_name, result in services:
                status_icon = {
                    'healthy': '✅',
                    'warning': '⚠️',
                    'unhealthy': '❌',
                    'error': '💥'
                }.get(result['status'], '❓')
                
                print(f"      {status_icon} {service_name}: {result['message']} "
                      f"({result['execution_time']}s)")
                
                if result['details']:
                    for key, value in result['details'].items():
                        print(f"         └─ {key}: {value}")
        
        print(f"\n⏱️  EXECUTION TIME: {datetime.now().isoformat()}")
        print("="*80)
    
    def save_results(self, filename: str = None):
        """Save results to JSON file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"mcp_validation_results_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\n💾 Results saved to: {filename}")

async def main():
    """Main execution function"""
    validator = MCPInfrastructureValidator()
    
    print("🚀 Starting Auriel AI MCP Infrastructure Validation...")
    print("This may take a few minutes to complete...\n")
    
    # Run validation
    results = await validator.validate_all_services()
    
    # Display results
    validator.print_results()
    
    # Save results
    validator.save_results()
    
    # Exit with appropriate code
    if results['overall_status'] == 'healthy':
        print("\n🎉 All systems are operational!")
        exit(0)
    elif results['overall_status'] == 'warning':
        print("\n⚠️  Some services have warnings. Review the details above.")
        exit(1)
    else:
        print("\n❌ Critical issues detected. Please review and fix the problems.")
        exit(2)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⏹️  Validation interrupted by user")
        exit(130)
    except Exception as e:
        print(f"\n\n💥 Validation failed with error: {e}")
        exit(1)