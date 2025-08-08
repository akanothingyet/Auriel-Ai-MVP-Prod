#!/usr/bin/env python3
"""
Docker Services Health Check Script
Monitors Docker service health and networking.
"""

import os
import sys
import json
import time
import subprocess
from typing import Dict, List, Optional, Tuple


class DockerServicesChecker:
    """Monitors Docker services health and connectivity."""
    
    def __init__(self):
        self.services_status = {}
        self.compose_file = self.find_compose_file()
    
    def find_compose_file(self) -> Optional[str]:
        """Find the Docker Compose file."""
        possible_files = [
            'docker-compose.yml',
            'auriel-ai-platform/docker-compose.yml',
            'docker-compose.yaml'
        ]
        
        for file_path in possible_files:
            if os.path.exists(file_path):
                return file_path
        
        return None
    
    def run_docker_command(self, cmd: List[str], timeout: int = 30) -> Tuple[bool, str]:
        """Run a Docker command safely."""
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False
            )
            return result.returncode == 0, result.stdout.strip()
        except subprocess.TimeoutExpired:
            return False, "Command timed out"
        except Exception as e:
            return False, str(e)
    
    def check_docker_installed(self) -> Tuple[bool, str]:
        """Check if Docker is installed and running."""
        success, output = self.run_docker_command(['docker', '--version'])
        if not success:
            return False, "Docker not installed or not in PATH"
        
        # Check if Docker daemon is running
        success, _ = self.run_docker_command(['docker', 'info'])
        if not success:
            return False, "Docker daemon not running"
        
        return True, f"Docker installed: {output}"
    
    def check_docker_compose_installed(self) -> Tuple[bool, str]:
        """Check if Docker Compose is installed."""
        # Try docker compose (new) first
        success, output = self.run_docker_command(['docker', 'compose', 'version'])
        if success:
            return True, f"Docker Compose (plugin): {output}"
        
        # Try docker-compose (legacy)
        success, output = self.run_docker_command(['docker-compose', '--version'])
        if success:
            return True, f"Docker Compose (standalone): {output}"
        
        return False, "Docker Compose not installed"
    
    def get_service_status(self) -> Dict[str, Dict]:
        """Get status of all Docker services."""
        if not self.compose_file:
            return {}
        
        compose_dir = os.path.dirname(self.compose_file) or '.'
        
        # Try docker compose ps first (new command)
        success, output = self.run_docker_command([
            'docker', 'compose', '-f', self.compose_file, 'ps', '--format', 'json'
        ])
        
        if not success:
            # Try legacy docker-compose command
            success, output = self.run_docker_command([
                'docker-compose', '-f', self.compose_file, 'ps', '--format', 'json'
            ])
        
        if not success:
            return {}
        
        services = {}
        try:
            # Parse JSON output (each line is a JSON object)
            for line in output.strip().split('\n'):
                if line.strip():
                    service_data = json.loads(line)
                    service_name = service_data.get('Service', service_data.get('Name', ''))
                    services[service_name] = {
                        'status': service_data.get('State', 'unknown'),
                        'health': service_data.get('Health', 'unknown'),
                        'ports': service_data.get('Publishers', [])
                    }
        except json.JSONDecodeError:
            # Fallback to plain text parsing
            lines = output.strip().split('\n')[1:]  # Skip header
            for line in lines:
                parts = line.split()
                if len(parts) >= 4:
                    service_name = parts[0]
                    status = parts[1]
                    services[service_name] = {
                        'status': status,
                        'health': 'unknown',
                        'ports': []
                    }
        
        return services
    
    def check_service_logs(self, service_name: str, lines: int = 10) -> Tuple[bool, str]:
        """Check recent logs for a service."""
        if not self.compose_file:
            return False, "No compose file found"
        
        success, output = self.run_docker_command([
            'docker', 'compose', '-f', self.compose_file, 
            'logs', '--tail', str(lines), service_name
        ])
        
        if not success:
            # Try legacy command
            success, output = self.run_docker_command([
                'docker-compose', '-f', self.compose_file, 
                'logs', '--tail', str(lines), service_name
            ])
        
        return success, output
    
    def check_network_connectivity(self) -> Dict[str, bool]:
        """Check Docker network connectivity between services."""
        if not self.compose_file:
            return {}
        
        # Get list of running containers
        success, output = self.run_docker_command([
            'docker', 'ps', '--format', '{{.Names}}'
        ])
        
        if not success:
            return {}
        
        containers = output.strip().split('\n')
        network_tests = {}
        
        # Test connectivity from one container to others
        test_container = None
        for container in containers:
            if 'directus' in container.lower():
                test_container = container
                break
        
        if not test_container:
            return {}
        
        # Test connectivity to key services
        key_services = ['postgres', 'redis-ai-master', 'kong']
        
        for service in key_services:
            success, _ = self.run_docker_command([
                'docker', 'exec', test_container, 
                'sh', '-c', f'nc -z {service} 5432 || nc -z {service} 6381 || nc -z {service} 8000'
            ], timeout=10)
            network_tests[service] = success
        
        return network_tests
    
    def restart_failed_services(self) -> List[str]:
        """Restart services that are not running."""
        if not self.compose_file:
            return []
        
        services_status = self.get_service_status()
        failed_services = [
            name for name, status in services_status.items()
            if status['status'] not in ['running', 'Up']
        ]
        
        restarted_services = []
        for service in failed_services:
            print(f"🔄 Restarting {service}...")
            success, output = self.run_docker_command([
                'docker', 'compose', '-f', self.compose_file,
                'restart', service
            ])
            
            if success:
                restarted_services.append(service)
                print(f"✅ Restarted {service}")
            else:
                print(f"❌ Failed to restart {service}: {output}")
        
        return restarted_services
    
    def run_comprehensive_check(self) -> Dict:
        """Run comprehensive Docker services check."""
        print("🐳 Starting comprehensive Docker services check...")
        print("=" * 70)
        
        results = {
            'docker_installed': False,
            'compose_installed': False,
            'compose_file_found': self.compose_file is not None,
            'services_status': {},
            'network_connectivity': {},
            'issues_found': [],
            'recommendations': []
        }
        
        # Check Docker installation
        docker_ok, docker_msg = self.check_docker_installed()
        results['docker_installed'] = docker_ok
        print(f"{'✅' if docker_ok else '❌'} Docker: {docker_msg}")
        
        if not docker_ok:
            results['recommendations'].append("Install Docker Desktop or Docker Engine")
            return results
        
        # Check Docker Compose installation
        compose_ok, compose_msg = self.check_docker_compose_installed()
        results['compose_installed'] = compose_ok
        print(f"{'✅' if compose_ok else '❌'} Docker Compose: {compose_msg}")
        
        if not compose_ok:
            results['recommendations'].append("Install Docker Compose")
            return results
        
        # Check compose file
        print(f"{'✅' if self.compose_file else '❌'} Compose File: {self.compose_file or 'Not found'}")
        
        if not self.compose_file:
            results['recommendations'].append("Create docker-compose.yml file")
            return results
        
        # Get services status
        services_status = self.get_service_status()
        results['services_status'] = services_status
        
        print(f"\n📊 Service Status ({len(services_status)} services):")
        
        running_count = 0
        for service_name, status in services_status.items():
            service_status = status['status']
            health_status = status['health']
            
            if service_status in ['running', 'Up']:
                running_count += 1
                status_icon = "✅"
            else:
                status_icon = "❌"
                results['issues_found'].append(f"Service {service_name} is {service_status}")
            
            health_icon = ""
            if health_status == 'healthy':
                health_icon = " 💚"
            elif health_status == 'unhealthy':
                health_icon = " 💔"
                results['issues_found'].append(f"Service {service_name} is unhealthy")
            
            print(f"  {status_icon} {service_name}: {service_status}{health_icon}")
        
        # Check network connectivity
        print(f"\n🌐 Network Connectivity:")
        network_tests = self.check_network_connectivity()
        results['network_connectivity'] = network_tests
        
        for service, is_connected in network_tests.items():
            print(f"  {'✅' if is_connected else '❌'} {service}: {'Connected' if is_connected else 'Failed'}")
            if not is_connected:
                results['issues_found'].append(f"Network connectivity to {service} failed")
        
        # Generate summary and recommendations
        print("\n" + "=" * 70)
        print(f"📈 DOCKER SERVICES SUMMARY")
        print(f"Total Services: {len(services_status)}")
        print(f"Running Services: {running_count}")
        print(f"Issues Found: {len(results['issues_found'])}")
        
        if len(results['issues_found']) == 0:
            print("🎉 ALL DOCKER SERVICES HEALTHY!")
        else:
            print("⚠️  ISSUES DETECTED:")
            for issue in results['issues_found'][:5]:  # Show top 5 issues
                print(f"  • {issue}")
            
            # Add recommendations
            if running_count < len(services_status):
                results['recommendations'].append("Start all services: docker compose up -d")
            
            if len(network_tests) > 0 and not all(network_tests.values()):
                results['recommendations'].append("Check Docker network configuration")
            
            print(f"\n💡 RECOMMENDATIONS:")
            for rec in results['recommendations']:
                print(f"  • {rec}")
        
        return results
    
    def start_all_services(self) -> bool:
        """Start all Docker services."""
        if not self.compose_file:
            print("❌ No compose file found")
            return False
        
        print("🚀 Starting all Docker services...")
        success, output = self.run_docker_command([
            'docker', 'compose', '-f', self.compose_file,
            'up', '-d'
        ], timeout=180)  # 3 minutes timeout
        
        if success:
            print("✅ All services started successfully")
            return True
        else:
            print(f"❌ Failed to start services: {output}")
            return False
    
    def generate_docker_report(self, filename: str = "docker_services_report.json"):
        """Generate detailed Docker services report."""
        report = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'compose_file': self.compose_file,
            'services_status': self.services_status,
            'docker_info': {},
            'recommendations': []
        }
        
        # Get Docker system info
        success, docker_info = self.run_docker_command(['docker', 'system', 'info'])
        if success:
            report['docker_info'] = {'raw': docker_info}
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📄 Docker report saved to: {filename}")
        return filename


def main():
    """Main Docker check function."""
    checker = DockerServicesChecker()
    
    try:
        # Run comprehensive check
        results = checker.run_comprehensive_check()
        
        # If there are issues, offer to start services
        if results['issues_found'] and results['compose_file_found']:
            response = input("\n❓ Would you like to start all services? (y/N): ")
            if response.lower() in ['y', 'yes']:
                checker.start_all_services()
                
                # Recheck after starting
                print("\n🔄 Rechecking services...")
                time.sleep(10)  # Wait for services to start
                checker.run_comprehensive_check()
        
        # Generate report
        report_file = checker.generate_docker_report()
        
        # Exit with appropriate code
        exit_code = 0 if len(results['issues_found']) == 0 else 1
        sys.exit(exit_code)
        
    except KeyboardInterrupt:
        print("\n⚠️ Docker check interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Docker check failed with error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()