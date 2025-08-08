#!/usr/bin/env python3
"""
Docker Setup Validation Test
============================

Validates Docker setup and configuration for Auriel AI system.
"""

import os
import sys
import json
import subprocess
import yaml
from pathlib import Path
from datetime import datetime


def run_command(cmd, timeout=30):
    """Run shell command with timeout"""
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return {
            'success': result.returncode == 0,
            'stdout': result.stdout.strip(),
            'stderr': result.stderr.strip(),
            'returncode': result.returncode
        }
    except subprocess.TimeoutExpired:
        return {
            'success': False,
            'stdout': '',
            'stderr': 'Command timed out',
            'returncode': -1
        }
    except Exception as e:
        return {
            'success': False,
            'stdout': '',
            'stderr': str(e),
            'returncode': -1
        }


def test_docker_installation():
    """Test Docker installation and accessibility"""
    print("Testing Docker installation...")
    
    # Test Docker version
    docker_version = run_command("docker --version")
    docker_compose_version = run_command("docker-compose --version")
    docker_info = run_command("docker info")
    
    results = {
        'docker_installed': docker_version['success'],
        'docker_version': docker_version['stdout'] if docker_version['success'] else None,
        'docker_compose_installed': docker_compose_version['success'],
        'docker_compose_version': docker_compose_version['stdout'] if docker_compose_version['success'] else None,
        'docker_daemon_running': 'Server Version' in docker_info.get('stdout', ''),
        'docker_info': docker_info['stdout'] if docker_info['success'] else docker_info['stderr']
    }
    
    return results


def test_docker_compose_file():
    """Test Docker Compose configuration file"""
    print("Testing Docker Compose configuration...")
    
    compose_file = Path("docker/docker-compose.yml")
    
    if not compose_file.exists():
        return {
            'compose_file_exists': False,
            'error': 'docker-compose.yml not found'
        }
    
    try:
        # Parse YAML file
        with open(compose_file, 'r') as f:
            compose_config = yaml.safe_load(f)
        
        # Validate basic structure
        services = compose_config.get('services', {})
        networks = compose_config.get('networks', {})
        volumes = compose_config.get('volumes', {})
        
        # Count critical services
        critical_services = [
            'postgres', 'redis-master', 'directus', 'auriel-ai',
            'ai-orchestration', 'mcp-server', 'frontend'
        ]
        
        present_services = [svc for svc in critical_services if svc in services]
        
        results = {
            'compose_file_exists': True,
            'yaml_valid': True,
            'total_services': len(services),
            'critical_services': len(critical_services),
            'present_critical_services': len(present_services),
            'missing_services': [svc for svc in critical_services if svc not in services],
            'networks_defined': len(networks),
            'volumes_defined': len(volumes),
            'service_list': list(services.keys())
        }
        
        # Test docker-compose config validation
        os.chdir('docker')
        config_test = run_command("docker-compose config -q")
        results['compose_config_valid'] = config_test['success']
        results['compose_config_error'] = config_test['stderr'] if not config_test['success'] else None
        os.chdir('..')
        
        return results
        
    except yaml.YAMLError as e:
        return {
            'compose_file_exists': True,
            'yaml_valid': False,
            'error': f'YAML parsing error: {str(e)}'
        }
    except Exception as e:
        return {
            'compose_file_exists': True,
            'yaml_valid': False,
            'error': str(e)
        }


def test_docker_environment():
    """Test Docker environment and prerequisites"""
    print("Testing Docker environment...")
    
    # Check for .env file
    env_file = Path(".env")
    env_exists = env_file.exists()
    env_variables = []
    
    if env_exists:
        try:
            with open(env_file, 'r') as f:
                env_content = f.read()
                env_variables = [line.split('=')[0] for line in env_content.split('\n') 
                               if line.strip() and not line.startswith('#') and '=' in line]
        except:
            pass
    
    # Required environment variables
    required_vars = [
        'POSTGRES_USER', 'POSTGRES_PASSWORD', 'REDIS_PASSWORD',
        'JWT_SECRET', 'DIRECTUS_KEY', 'DIRECTUS_SECRET'
    ]
    
    missing_vars = [var for var in required_vars if var not in env_variables]
    
    # Test Docker network
    network_test = run_command("docker network ls | grep auriel-network")
    
    results = {
        'env_file_exists': env_exists,
        'total_env_vars': len(env_variables),
        'required_vars': len(required_vars),
        'missing_vars': missing_vars,
        'docker_network_exists': 'auriel-network' in network_test.get('stdout', ''),
        'env_variables': env_variables
    }
    
    return results


def test_docker_compose_services():
    """Test Docker Compose services can be validated"""
    print("Testing Docker Compose service definitions...")
    
    os.chdir('docker')
    
    # Test individual service configurations
    service_tests = {}
    
    # Test services that don't require external dependencies
    testable_services = ['postgres', 'redis-master', 'directus']
    
    for service in testable_services:
        test_result = run_command(f"docker-compose config --services | grep {service}")
        service_tests[service] = {
            'defined': service in test_result.get('stdout', ''),
            'validated': True
        }
    
    # Overall compose validation
    validate_result = run_command("docker-compose config --quiet", timeout=10)
    
    os.chdir('..')
    
    results = {
        'compose_validation_passed': validate_result['success'],
        'compose_validation_error': validate_result['stderr'] if not validate_result['success'] else None,
        'service_tests': service_tests,
        'total_testable_services': len(testable_services)
    }
    
    return results


def generate_docker_validation_report():
    """Generate comprehensive Docker validation report"""
    print("\n" + "="*60)
    print("DOCKER VALIDATION SUITE")
    print("="*60)
    
    report = {
        'test_session': {
            'timestamp': datetime.now().isoformat(),
            'test_type': 'docker_validation'
        },
        'results': {},
        'summary': {},
        'recommendations': []
    }
    
    # Run all tests
    tests = [
        ('docker_installation', test_docker_installation),
        ('docker_compose_file', test_docker_compose_file),
        ('docker_environment', test_docker_environment),
        ('docker_compose_services', test_docker_compose_services)
    ]
    
    all_passed = True
    
    for test_name, test_func in tests:
        print(f"\nRunning {test_name}...")
        try:
            result = test_func()
            report['results'][test_name] = result
            
            # Determine if test passed
            test_passed = True
            if test_name == 'docker_installation':
                test_passed = result['docker_installed'] and result['docker_compose_installed']
            elif test_name == 'docker_compose_file':
                test_passed = result.get('compose_file_exists', False) and result.get('yaml_valid', False)
            elif test_name == 'docker_environment':
                test_passed = result.get('env_file_exists', False) and len(result.get('missing_vars', [])) == 0
            elif test_name == 'docker_compose_services':
                test_passed = result.get('compose_validation_passed', False)
            
            if not test_passed:
                all_passed = False
                
            print(f"  {'✓' if test_passed else '✗'} {test_name}: {'PASSED' if test_passed else 'FAILED'}")
            
        except Exception as e:
            print(f"  ✗ {test_name}: ERROR - {str(e)}")
            report['results'][test_name] = {'error': str(e)}
            all_passed = False
    
    # Generate summary
    report['summary'] = {
        'all_tests_passed': all_passed,
        'docker_ready': all_passed,
        'total_tests': len(tests)
    }
    
    # Generate recommendations
    recommendations = []
    
    docker_install = report['results'].get('docker_installation', {})
    if not docker_install.get('docker_installed', False):
        recommendations.append({
            'priority': 'high',
            'category': 'installation',
            'issue': 'Docker is not installed',
            'recommendation': 'Install Docker Desktop from https://docker.com/products/docker-desktop'
        })
    
    if not docker_install.get('docker_compose_installed', False):
        recommendations.append({
            'priority': 'high',
            'category': 'installation',
            'issue': 'Docker Compose is not installed',
            'recommendation': 'Install Docker Compose or use newer Docker Desktop with built-in compose'
        })
    
    if not docker_install.get('docker_daemon_running', False):
        recommendations.append({
            'priority': 'high',
            'category': 'setup',
            'issue': 'Docker daemon is not running',
            'recommendation': 'Start Docker Desktop application'
        })
    
    compose_file = report['results'].get('docker_compose_file', {})
    if not compose_file.get('compose_file_exists', False):
        recommendations.append({
            'priority': 'high',
            'category': 'configuration',
            'issue': 'Docker Compose file not found',
            'recommendation': 'Ensure docker-compose.yml exists in docker/ directory'
        })
    
    if compose_file.get('missing_services'):
        recommendations.append({
            'priority': 'medium',
            'category': 'configuration',
            'issue': f"Missing critical services: {', '.join(compose_file.get('missing_services', []))}",
            'recommendation': 'Review and add missing services to docker-compose.yml'
        })
    
    env_config = report['results'].get('docker_environment', {})
    if env_config.get('missing_vars'):
        recommendations.append({
            'priority': 'high',
            'category': 'environment',
            'issue': f"Missing environment variables: {', '.join(env_config.get('missing_vars', []))}",
            'recommendation': 'Create .env file with required environment variables'
        })
    
    report['recommendations'] = recommendations
    
    # Print summary
    print(f"\n" + "="*60)
    print("DOCKER VALIDATION SUMMARY")
    print("="*60)
    
    print(f"Overall Status: {'✅ READY' if all_passed else '❌ NOT READY'}")
    print(f"Tests Passed: {sum(1 for r in report['results'].values() if not r.get('error'))}/{len(tests)}")
    
    # Show detailed results
    results = report['results']
    
    if 'docker_installation' in results:
        r = results['docker_installation']
        print(f"\nDocker Installation:")
        print(f"  Docker: {'✅' if r.get('docker_installed') else '❌'} {r.get('docker_version', 'Not installed')}")
        print(f"  Compose: {'✅' if r.get('docker_compose_installed') else '❌'} {r.get('docker_compose_version', 'Not installed')}")
        print(f"  Daemon: {'✅' if r.get('docker_daemon_running') else '❌'} {'Running' if r.get('docker_daemon_running') else 'Not running'}")
    
    if 'docker_compose_file' in results:
        r = results['docker_compose_file']
        if r.get('compose_file_exists'):
            print(f"\nDocker Compose Configuration:")
            print(f"  File exists: ✅")
            print(f"  YAML valid: {'✅' if r.get('yaml_valid') else '❌'}")
            print(f"  Services: {r.get('total_services', 0)} total, {r.get('present_critical_services', 0)}/{r.get('critical_services', 0)} critical")
            print(f"  Networks: {r.get('networks_defined', 0)}")
            print(f"  Volumes: {r.get('volumes_defined', 0)}")
            if r.get('missing_services'):
                print(f"  Missing: {', '.join(r.get('missing_services', []))}")
        else:
            print(f"\nDocker Compose Configuration: ❌ File not found")
    
    if 'docker_environment' in results:
        r = results['docker_environment']
        print(f"\nEnvironment Configuration:")
        print(f"  .env file: {'✅' if r.get('env_file_exists') else '❌'}")
        print(f"  Variables: {r.get('total_env_vars', 0)} defined")
        if r.get('missing_vars'):
            print(f"  Missing: {', '.join(r.get('missing_vars', []))}")
    
    # Show recommendations
    if recommendations:
        print(f"\nRecommendations:")
        for rec in recommendations:
            priority_icon = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}.get(rec['priority'], '⚪')
            print(f"  {priority_icon} [{rec['priority'].upper()}] {rec['issue']}")
            print(f"     → {rec['recommendation']}")
    else:
        print(f"\n✅ No issues found - Docker setup is ready!")
    
    # Save report
    report_file = Path("docker_validation_report.json")
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\nDetailed report saved: {report_file}")
    
    return report


if __name__ == "__main__":
    try:
        report = generate_docker_validation_report()
        sys.exit(0 if report['summary']['docker_ready'] else 1)
    except Exception as e:
        print(f"Docker validation failed: {e}")
        sys.exit(1)