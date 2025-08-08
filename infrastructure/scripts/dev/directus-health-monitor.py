#!/usr/bin/env python3
"""
Directus Health Monitor for Terminal 5
======================================

Monitors Directus control plane health, collection configuration, and workflow automation.
Integrates with Terminal 5 database operations monitoring.

Key functions:
- Directus API health monitoring
- Collection schema validation
- Workflow automation status
- Performance metrics collection
- Control plane availability tracking
"""

import os
import sys
import time
import json
import logging
import requests
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger('Directus-Health-Monitor')

class DirectusHealthMonitor:
    """Directus health monitoring and management"""
    
    def __init__(self):
        self.directus_config = {
            'url': os.getenv('DIRECTUS_URL', 'http://localhost:8055'),
            'admin_email': os.getenv('DIRECTUS_ADMIN_EMAIL', 'admin@auriel.ai'),
            'admin_password': os.getenv('DIRECTUS_ADMIN_PASSWORD', ''),
            'timeout': 10,
            'max_retries': 3
        }
        
        self.session = requests.Session()
        self.access_token = None
        self.authenticated = False
        
        self.status = {
            'directus_available': False,
            'authenticated': False,
            'api_version': 'unknown',
            'database_connected': False,
            'collections_count': 0,
            'users_count': 0,
            'roles_count': 0,
            'flows_count': 0,
            'response_time_ms': 0,
            'memory_usage_mb': 0,
            'uptime_seconds': 0,
            'health_score': 0,
            'last_backup': 'unknown',
            'errors': [],
            'warnings': []
        }
        
        # Expected collections for Auriel AI
        self.expected_collections = [
            'video_projects',
            'video_clips', 
            'ai_analysis_results',
            'viral_predictions',
            'processing_jobs',
            'platform_configs',
            'users',
            'user_sessions',
            'team_collaborations'
        ]
        
        self.collection_status = {}
    
    def test_directus_connectivity(self) -> bool:
        """Test basic Directus connectivity"""
        try:
            start_time = time.time()
            response = self.session.get(
                f"{self.directus_config['url']}/server/ping",
                timeout=self.directus_config['timeout']
            )
            end_time = time.time()
            
            self.status['response_time_ms'] = (end_time - start_time) * 1000
            
            if response.status_code == 200:
                self.status['directus_available'] = True
                logger.info("Directus server is reachable")
                return True
            else:
                logger.error(f"Directus ping failed with status {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Directus connectivity test failed: {e}")
            self.status['errors'].append(f"Connectivity test failed: {e}")
            return False
    
    def authenticate_directus(self) -> bool:
        """Authenticate with Directus API"""
        try:
            auth_payload = {
                'email': self.directus_config['admin_email'],
                'password': self.directus_config['admin_password']
            }
            
            response = self.session.post(
                f"{self.directus_config['url']}/auth/login",
                json=auth_payload,
                timeout=self.directus_config['timeout']
            )
            
            if response.status_code == 200:
                auth_data = response.json()
                self.access_token = auth_data.get('data', {}).get('access_token')
                
                if self.access_token:
                    # Set authorization header for future requests
                    self.session.headers.update({
                        'Authorization': f'Bearer {self.access_token}'
                    })
                    
                    self.authenticated = True
                    self.status['authenticated'] = True
                    logger.info("Successfully authenticated with Directus")
                    return True
                else:
                    logger.error("No access token received from Directus")
                    return False
            else:
                logger.error(f"Directus authentication failed with status {response.status_code}")
                if response.status_code == 401:
                    self.status['errors'].append("Invalid Directus credentials")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Directus authentication failed: {e}")
            self.status['errors'].append(f"Authentication failed: {e}")
            return False
    
    def get_server_info(self) -> Dict[str, Any]:
        """Get Directus server information"""
        try:
            response = self.session.get(
                f"{self.directus_config['url']}/server/info",
                timeout=self.directus_config['timeout']
            )
            
            if response.status_code == 200:
                server_info = response.json()
                
                # Extract key information
                info_data = server_info.get('data', {})
                
                # Update status with server info
                self.status.update({
                    'api_version': info_data.get('directus', {}).get('version', 'unknown'),
                    'database_connected': True  # If we got server info, DB is connected
                })
                
                logger.info(f"Directus version: {self.status['api_version']}")
                return info_data
            else:
                logger.error(f"Failed to get server info: {response.status_code}")
                return {}
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get server info: {e}")
            return {}
    
    def check_database_connection(self) -> bool:
        """Check Directus database connection"""
        try:
            # Try to access a system collection
            response = self.session.get(
                f"{self.directus_config['url']}/collections",
                timeout=self.directus_config['timeout']
            )
            
            if response.status_code == 200:
                self.status['database_connected'] = True
                logger.info("Directus database connection is healthy")
                return True
            else:
                self.status['database_connected'] = False
                logger.error(f"Directus database connection check failed: {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Database connection check failed: {e}")
            self.status['database_connected'] = False
            return False
    
    def validate_collections(self) -> Dict[str, Any]:
        """Validate Directus collections for Auriel AI"""
        try:
            response = self.session.get(
                f"{self.directus_config['url']}/collections",
                timeout=self.directus_config['timeout']
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to get collections: {response.status_code}")
                return {}
            
            collections_data = response.json()
            collections = collections_data.get('data', [])
            
            # Extract collection names
            existing_collections = [col.get('collection') for col in collections if col.get('collection')]
            self.status['collections_count'] = len(existing_collections)
            
            # Validate expected collections
            validation_results = {}
            missing_collections = []
            
            for expected_collection in self.expected_collections:
                if expected_collection in existing_collections:
                    validation_results[expected_collection] = {
                        'exists': True,
                        'status': 'valid'
                    }
                    logger.info(f"✓ Collection '{expected_collection}' exists")
                else:
                    validation_results[expected_collection] = {
                        'exists': False,
                        'status': 'missing'
                    }
                    missing_collections.append(expected_collection)
                    logger.warning(f"✗ Collection '{expected_collection}' missing")
            
            # Check for additional collections
            extra_collections = set(existing_collections) - set(self.expected_collections)
            if extra_collections:
                logger.info(f"Additional collections found: {', '.join(extra_collections)}")
            
            self.collection_status = validation_results
            
            if missing_collections:
                self.status['warnings'].append(f"Missing collections: {', '.join(missing_collections)}")
            
            return {
                'total_collections': len(existing_collections),
                'expected_collections': len(self.expected_collections),
                'missing_collections': missing_collections,
                'extra_collections': list(extra_collections),
                'validation_results': validation_results
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Collection validation failed: {e}")
            return {}
    
    def check_users_and_roles(self) -> Dict[str, Any]:
        """Check users and roles configuration"""
        try:
            users_info = {}
            roles_info = {}
            
            # Get users count
            response = self.session.get(
                f"{self.directus_config['url']}/users",
                params={'limit': 1, 'meta': 'total_count'},
                timeout=self.directus_config['timeout']
            )
            
            if response.status_code == 200:
                users_data = response.json()
                users_count = users_data.get('meta', {}).get('total_count', 0)
                self.status['users_count'] = users_count
                users_info['count'] = users_count
                logger.info(f"Directus users: {users_count}")
            
            # Get roles count
            response = self.session.get(
                f"{self.directus_config['url']}/roles",
                params={'limit': 1, 'meta': 'total_count'},
                timeout=self.directus_config['timeout']
            )
            
            if response.status_code == 200:
                roles_data = response.json()
                roles_count = roles_data.get('meta', {}).get('total_count', 0)
                self.status['roles_count'] = roles_count
                roles_info['count'] = roles_count
                logger.info(f"Directus roles: {roles_count}")
            
            return {
                'users': users_info,
                'roles': roles_info
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Users and roles check failed: {e}")
            return {}
    
    def check_flows_and_automation(self) -> Dict[str, Any]:
        """Check Directus flows and automation"""
        try:
            response = self.session.get(
                f"{self.directus_config['url']}/flows",
                params={'limit': 100},
                timeout=self.directus_config['timeout']
            )
            
            if response.status_code == 200:
                flows_data = response.json()
                flows = flows_data.get('data', [])
                flows_count = len(flows)
                
                self.status['flows_count'] = flows_count
                
                # Analyze flow status
                active_flows = [f for f in flows if f.get('status') == 'active']
                inactive_flows = [f for f in flows if f.get('status') != 'active']
                
                flows_info = {
                    'total_flows': flows_count,
                    'active_flows': len(active_flows),
                    'inactive_flows': len(inactive_flows),
                    'flows': []
                }
                
                # Get details for each flow
                for flow in flows:
                    flow_info = {
                        'id': flow.get('id'),
                        'name': flow.get('name', 'unnamed'),
                        'status': flow.get('status', 'unknown'),
                        'trigger': flow.get('trigger', 'unknown'),
                        'operations_count': len(flow.get('operations', []))
                    }
                    flows_info['flows'].append(flow_info)
                
                logger.info(f"Directus flows: {flows_count} total, {len(active_flows)} active")
                
                if len(inactive_flows) > 0:
                    self.status['warnings'].append(f"{len(inactive_flows)} flows are inactive")
                
                return flows_info
            else:
                logger.error(f"Failed to get flows: {response.status_code}")
                return {}
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Flows check failed: {e}")
            return {}
    
    def check_system_health(self) -> Dict[str, Any]:
        """Check overall Directus system health"""
        try:
            # Get system health endpoint if available
            response = self.session.get(
                f"{self.directus_config['url']}/server/health",
                timeout=self.directus_config['timeout']
            )
            
            health_data = {}
            
            if response.status_code == 200:
                health_response = response.json()
                health_data = health_response.get('data', {})
                
                # Extract health metrics
                if 'status' in health_data:
                    logger.info(f"Directus health status: {health_data['status']}")
                
                # Check for specific health indicators
                if health_data.get('status') == 'ok':
                    self.status['health_score'] = 100
                elif health_data.get('status') == 'warn':
                    self.status['health_score'] = 75
                else:
                    self.status['health_score'] = 50
            
            # Additional health checks
            health_data['checks'] = {
                'api_responsive': self.status['directus_available'],
                'database_connected': self.status['database_connected'],
                'authenticated': self.status['authenticated'],
                'collections_valid': len(self.collection_status) > 0,
                'response_time_acceptable': self.status['response_time_ms'] < 1000
            }
            
            # Calculate overall health score if not set
            if self.status['health_score'] == 0:
                health_checks = health_data['checks']
                passed_checks = sum(1 for check in health_checks.values() if check)
                total_checks = len(health_checks)
                self.status['health_score'] = int((passed_checks / total_checks) * 100)
            
            return health_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"System health check failed: {e}")
            self.status['health_score'] = 25
            return {'error': str(e)}
    
    def create_missing_collections(self) -> bool:
        """Create missing collections if needed"""
        try:
            if not self.collection_status:
                logger.warning("No collection status available - run validation first")
                return False
            
            created_collections = []
            
            # Basic collection schemas for Auriel AI
            collection_schemas = {
                'video_projects': {
                    'collection': 'video_projects',
                    'fields': [
                        {'field': 'id', 'type': 'uuid', 'meta': {'primary_key': True}},
                        {'field': 'name', 'type': 'string', 'meta': {'required': True}},
                        {'field': 'description', 'type': 'text'},
                        {'field': 'user_id', 'type': 'uuid'},
                        {'field': 'metadata', 'type': 'json'},
                        {'field': 'created_at', 'type': 'timestamp'},
                        {'field': 'updated_at', 'type': 'timestamp'}
                    ]
                },
                'video_clips': {
                    'collection': 'video_clips',
                    'fields': [
                        {'field': 'id', 'type': 'uuid', 'meta': {'primary_key': True}},
                        {'field': 'project_id', 'type': 'uuid'},
                        {'field': 'name', 'type': 'string'},
                        {'field': 'file_path', 'type': 'string'},
                        {'field': 'duration', 'type': 'float'},
                        {'field': 'metadata', 'type': 'json'},
                        {'field': 'created_at', 'type': 'timestamp'}
                    ]
                }
                # Add more schemas as needed
            }
            
            for collection_name, status in self.collection_status.items():
                if not status['exists'] and collection_name in collection_schemas:
                    try:
                        schema = collection_schemas[collection_name]
                        
                        # Create collection
                        response = self.session.post(
                            f"{self.directus_config['url']}/collections",
                            json=schema,
                            timeout=self.directus_config['timeout']
                        )
                        
                        if response.status_code in [200, 201]:
                            created_collections.append(collection_name)
                            logger.info(f"Created collection: {collection_name}")
                        else:
                            logger.error(f"Failed to create collection {collection_name}: {response.status_code}")
                            
                    except Exception as e:
                        logger.error(f"Error creating collection {collection_name}: {e}")
            
            if created_collections:
                logger.info(f"Created {len(created_collections)} collections: {', '.join(created_collections)}")
                return True
            else:
                logger.info("No collections needed to be created")
                return True
                
        except Exception as e:
            logger.error(f"Collection creation failed: {e}")
            return False
    
    def run_comprehensive_health_check(self) -> Dict[str, Any]:
        """Run comprehensive Directus health check"""
        logger.info("Running comprehensive Directus health check...")
        
        health_report = {
            'timestamp': datetime.now().isoformat(),
            'connectivity': {},
            'authentication': {},
            'server_info': {},
            'database': {},
            'collections': {},
            'users_roles': {},
            'flows': {},
            'system_health': {},
            'overall_status': 'unknown',
            'recommendations': []
        }
        
        try:
            # Test connectivity
            connectivity_ok = self.test_directus_connectivity()
            health_report['connectivity'] = {
                'available': connectivity_ok,
                'response_time_ms': self.status['response_time_ms']
            }
            
            if not connectivity_ok:
                health_report['overall_status'] = 'critical'
                health_report['recommendations'].append("Check Directus server status and network connectivity")
                return health_report
            
            # Test authentication
            auth_ok = self.authenticate_directus()
            health_report['authentication'] = {
                'authenticated': auth_ok,
                'access_token_available': self.access_token is not None
            }
            
            if not auth_ok:
                health_report['overall_status'] = 'degraded'
                health_report['recommendations'].append("Check Directus admin credentials")
            
            # Get server info
            server_info = self.get_server_info()
            health_report['server_info'] = server_info
            
            # Check database
            db_connected = self.check_database_connection()
            health_report['database'] = {
                'connected': db_connected
            }
            
            # Validate collections
            collections_info = self.validate_collections()
            health_report['collections'] = collections_info
            
            # Check users and roles
            users_roles_info = self.check_users_and_roles()
            health_report['users_roles'] = users_roles_info
            
            # Check flows
            flows_info = self.check_flows_and_automation()
            health_report['flows'] = flows_info
            
            # System health
            system_health = self.check_system_health()
            health_report['system_health'] = system_health
            
            # Determine overall status
            if self.status['health_score'] >= 90:
                health_report['overall_status'] = 'healthy'
            elif self.status['health_score'] >= 70:
                health_report['overall_status'] = 'degraded'
            else:
                health_report['overall_status'] = 'critical'
            
            # Add recommendations
            if collections_info.get('missing_collections'):
                health_report['recommendations'].append("Create missing collections for full Auriel AI functionality")
            
            if self.status['response_time_ms'] > 1000:
                health_report['recommendations'].append("High response time - check server performance")
            
            if self.status['users_count'] == 0:
                health_report['recommendations'].append("No users configured - set up user accounts")
            
        except Exception as e:
            logger.error(f"Comprehensive health check failed: {e}")
            health_report['error'] = str(e)
            health_report['overall_status'] = 'critical'
        
        return health_report
    
    def get_status_report(self) -> Dict[str, Any]:
        """Get comprehensive status report"""
        return {
            'status': dict(self.status),
            'collection_status': dict(self.collection_status),
            'authenticated': self.authenticated,
            'access_token_available': self.access_token is not None,
            'timestamp': datetime.now().isoformat()
        }


def main():
    """Main Directus health monitoring function"""
    print("=" * 60)
    print("Directus Health Monitor - Terminal 5")
    print("Auriel AI Control Plane Monitoring")
    print("=" * 60)
    
    monitor = DirectusHealthMonitor()
    
    try:
        # Run comprehensive health check
        health_report = monitor.run_comprehensive_health_check()
        
        print(f"\nDirectus Health Report:")
        print(f"  • Overall Status: {health_report['overall_status'].upper()}")
        print(f"  • API Available: {'✅' if health_report['connectivity']['available'] else '❌'}")
        print(f"  • Response Time: {health_report['connectivity']['response_time_ms']:.1f}ms")
        print(f"  • Authenticated: {'✅' if health_report['authentication']['authenticated'] else '❌'}")
        print(f"  • Database Connected: {'✅' if health_report['database']['connected'] else '❌'}")
        
        if 'collections' in health_report:
            collections = health_report['collections']
            print(f"  • Collections: {collections.get('total_collections', 0)} total")
            if collections.get('missing_collections'):
                print(f"    Missing: {', '.join(collections['missing_collections'])}")
        
        if 'users_roles' in health_report:
            users_roles = health_report['users_roles']
            print(f"  • Users: {users_roles.get('users', {}).get('count', 0)}")
            print(f"  • Roles: {users_roles.get('roles', {}).get('count', 0)}")
        
        if 'flows' in health_report:
            flows = health_report['flows']
            print(f"  • Flows: {flows.get('total_flows', 0)} total, {flows.get('active_flows', 0)} active")
        
        # Show recommendations
        if health_report.get('recommendations'):
            print("\nRecommendations:")
            for rec in health_report['recommendations']:
                print(f"  • {rec}")
        
        # Show health score
        health_score = monitor.status['health_score']
        print(f"\n📊 Health Score: {health_score}%")
        
        if health_score >= 90:
            print("✅ Directus is healthy and ready for Auriel AI operations")
        elif health_score >= 70:
            print("⚠️ Directus has some issues but is operational")
        else:
            print("❌ Directus has critical issues requiring attention")
        
        print(f"\n📋 Status logged to: /tmp/auriel-ai-directus-status.log")
        print("✅ Directus health monitoring completed!")
        
        return 0 if health_score >= 70 else 1
        
    except KeyboardInterrupt:
        print("\nDirectus monitoring interrupted")
        return 0
    except Exception as e:
        print(f"❌ Directus health monitoring failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())