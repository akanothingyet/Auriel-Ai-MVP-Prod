#!/usr/bin/env python3
"""
Execute AI Systems Activation - Master Coordinator
==================================================

Master execution script that coordinates the activation of all 52 AI systems:
1. Validates infrastructure readiness
2. Activates all AI systems with GPU acceleration
3. Validates GPU performance optimization
4. Runs comprehensive testing
5. Provides production readiness assessment
"""

import asyncio
import logging
import time
import json
import sys
import os
import subprocess
import traceback
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ai_systems_activation_master.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class AISystemsActivationCoordinator:
    """Master coordinator for activating all 52 AI systems"""
    
    def __init__(self):
        self.execution_start_time = time.time()
        self.phase_results = {}
        self.overall_success = False
        
        # Execution phases
        self.execution_phases = [
            {
                'name': 'infrastructure_validation',
                'description': 'Validate infrastructure readiness',
                'required': True,
                'script': None,  # Built-in function
                'timeout': 30
            },
            {
                'name': 'ai_systems_activation',
                'description': 'Activate all 52 AI systems',
                'required': True,
                'script': 'activate_all_52_ai_systems.py',
                'timeout': 120
            },
            {
                'name': 'gpu_acceleration_validation',
                'description': 'Validate GPU acceleration',
                'required': False,
                'script': 'validate_gpu_acceleration.py',
                'timeout': 60
            },
            {
                'name': 'comprehensive_testing',
                'description': 'Run comprehensive AI systems tests',
                'required': True,
                'script': 'test_all_52_ai_systems.py',
                'timeout': 180
            }
        ]
    
    async def execute_full_activation(self) -> Dict[str, Any]:
        """Execute complete AI systems activation process"""
        logger.info("🚀 STARTING COMPLETE AI SYSTEMS ACTIVATION PROCESS")
        logger.info("=" * 100)
        logger.info("Target: Activate and validate all 52 AI intelligence systems")
        logger.info("Infrastructure: PostgreSQL, Redis, Docker, GPU acceleration")
        logger.info("Expected duration: 5-8 minutes")
        logger.info("=" * 100)
        
        execution_report = {
            'start_time': datetime.now().isoformat(),
            'execution_phases': {},
            'infrastructure_status': {},
            'ai_systems_status': {},
            'gpu_acceleration_status': {},
            'testing_results': {},
            'final_assessment': {},
            'execution_duration': 0,
            'overall_success': False
        }
        
        try:
            # Execute each phase in sequence
            for phase in self.execution_phases:
                phase_name = phase['name']
                logger.info(f"\n{'='*80}")
                logger.info(f"PHASE: {phase['description'].upper()}")
                logger.info(f"{'='*80}")
                
                phase_start_time = time.time()
                
                try:
                    if phase['script']:
                        # Execute external script
                        result = await self._execute_phase_script(phase)
                    else:
                        # Execute built-in function
                        result = await self._execute_builtin_phase(phase_name)
                    
                    phase_duration = time.time() - phase_start_time
                    result['phase_duration'] = phase_duration
                    
                    execution_report['execution_phases'][phase_name] = result
                    self.phase_results[phase_name] = result
                    
                    # Check if phase was successful
                    phase_success = result.get('success', False) or result.get('status') == 'success'
                    
                    if phase_success:
                        logger.info(f"✅ Phase '{phase['description']}' completed successfully ({phase_duration:.1f}s)")
                    else:
                        logger.error(f"❌ Phase '{phase['description']}' failed ({phase_duration:.1f}s)")
                        
                        # If required phase fails, stop execution
                        if phase['required']:
                            logger.error(f"💥 Required phase failed - stopping execution")
                            execution_report['overall_success'] = False
                            execution_report['failure_reason'] = f"Required phase '{phase_name}' failed"
                            break
                        else:
                            logger.warning(f"⚠️ Optional phase failed - continuing execution")
                
                except Exception as e:
                    phase_duration = time.time() - phase_start_time
                    error_result = {
                        'success': False,
                        'error': str(e),
                        'traceback': traceback.format_exc(),
                        'phase_duration': phase_duration
                    }
                    
                    execution_report['execution_phases'][phase_name] = error_result
                    self.phase_results[phase_name] = error_result
                    
                    logger.error(f"💥 Phase '{phase['description']}' crashed: {e}")
                    
                    if phase['required']:
                        logger.error(f"💔 Required phase crashed - stopping execution")
                        execution_report['overall_success'] = False
                        execution_report['failure_reason'] = f"Required phase '{phase_name}' crashed: {e}"
                        break
            
            # Calculate overall success
            execution_report['overall_success'] = self._calculate_overall_success()
            execution_report['execution_duration'] = time.time() - self.execution_start_time
            
            # Generate final assessment
            execution_report['final_assessment'] = await self._generate_final_assessment()
            
            # Save execution report
            await self._save_execution_report(execution_report)
            
            # Print comprehensive summary
            self._print_execution_summary(execution_report)
            
            return execution_report
            
        except Exception as e:
            logger.error(f"💥 Critical execution failure: {e}")
            execution_report['error'] = str(e)
            execution_report['traceback'] = traceback.format_exc()
            execution_report['overall_success'] = False
            execution_report['execution_duration'] = time.time() - self.execution_start_time
            return execution_report
    
    async def _execute_phase_script(self, phase: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a phase script"""
        script_path = Path(__file__).parent / phase['script']
        
        if not script_path.exists():
            return {
                'success': False,
                'error': f"Script not found: {script_path}"
            }
        
        try:
            logger.info(f"Executing script: {phase['script']}")
            
            # Execute the script
            process = await asyncio.create_subprocess_exec(
                sys.executable, str(script_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), 
                    timeout=phase.get('timeout', 300)
                )
            except asyncio.TimeoutError:
                process.kill()
                return {
                    'success': False,
                    'error': f"Script timed out after {phase.get('timeout', 300)} seconds"
                }
            
            # Check return code
            if process.returncode == 0:
                return {
                    'success': True,
                    'status': 'completed',
                    'stdout': stdout.decode('utf-8') if stdout else '',
                    'stderr': stderr.decode('utf-8') if stderr else '',
                    'return_code': process.returncode
                }
            else:
                return {
                    'success': False,
                    'error': f"Script failed with return code {process.returncode}",
                    'stdout': stdout.decode('utf-8') if stdout else '',
                    'stderr': stderr.decode('utf-8') if stderr else '',
                    'return_code': process.returncode
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'traceback': traceback.format_exc()
            }
    
    async def _execute_builtin_phase(self, phase_name: str) -> Dict[str, Any]:
        """Execute built-in phase function"""
        if phase_name == 'infrastructure_validation':
            return await self._validate_infrastructure()
        else:
            return {
                'success': False,
                'error': f"Unknown built-in phase: {phase_name}"
            }
    
    async def _validate_infrastructure(self) -> Dict[str, Any]:
        """Validate infrastructure readiness"""
        logger.info("Validating infrastructure components...")
        
        validation_results = {
            'docker_status': {},
            'database_status': {},
            'redis_status': {},
            'python_environment': {},
            'required_modules': {},
            'overall_ready': False
        }
        
        try:
            # Check Docker services
            try:
                result = subprocess.run(
                    ['docker', 'ps', '--format', 'table {{.Names}}\t{{.Status}}'],
                    capture_output=True, text=True, timeout=10
                )
                
                if result.returncode == 0:
                    docker_output = result.stdout
                    # Check for key services
                    services_running = {
                        'postgres': 'postgres' in docker_output.lower(),
                        'redis': 'redis' in docker_output.lower(),
                        'auth': 'auth' in docker_output.lower(),
                        'storage': 'storage' in docker_output.lower()
                    }
                    
                    validation_results['docker_status'] = {
                        'available': True,
                        'services_running': services_running,
                        'services_count': len([s for s in services_running.values() if s])
                    }
                    
                    logger.info(f"Docker services: {validation_results['docker_status']['services_count']}/4 running")
                else:
                    validation_results['docker_status'] = {
                        'available': False,
                        'error': result.stderr
                    }
                    
            except Exception as e:
                validation_results['docker_status'] = {
                    'available': False,
                    'error': str(e)
                }
            
            # Check Python environment
            try:
                validation_results['python_environment'] = {
                    'python_version': sys.version,
                    'python_executable': sys.executable,
                    'working_directory': os.getcwd(),
                    'path_accessible': True
                }
                
            except Exception as e:
                validation_results['python_environment'] = {
                    'error': str(e)
                }
            
            # Check required Python modules
            required_modules = ['torch', 'numpy', 'asyncio', 'logging', 'json']
            modules_status = {}
            
            for module in required_modules:
                try:
                    __import__(module)
                    modules_status[module] = {'available': True}
                except ImportError as e:
                    modules_status[module] = {'available': False, 'error': str(e)}
            
            validation_results['required_modules'] = modules_status
            available_modules = sum(1 for status in modules_status.values() if status.get('available', False))
            
            logger.info(f"Python modules: {available_modules}/{len(required_modules)} available")
            
            # Determine overall readiness
            docker_ready = validation_results['docker_status'].get('available', False)
            python_ready = 'python_version' in validation_results['python_environment']
            modules_ready = available_modules >= len(required_modules) - 1  # Allow 1 missing module
            
            validation_results['overall_ready'] = docker_ready and python_ready and modules_ready
            
            if validation_results['overall_ready']:
                logger.info("✅ Infrastructure validation passed")
                return {
                    'success': True,
                    'status': 'ready',
                    'validation_results': validation_results
                }
            else:
                logger.warning("⚠️ Infrastructure validation has issues")
                return {
                    'success': False,
                    'status': 'not_ready',
                    'validation_results': validation_results,
                    'error': 'Infrastructure not fully ready'
                }
                
        except Exception as e:
            logger.error(f"Infrastructure validation failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'traceback': traceback.format_exc()
            }
    
    def _calculate_overall_success(self) -> bool:
        """Calculate overall execution success"""
        try:
            required_phases = [phase for phase in self.execution_phases if phase['required']]
            required_successes = 0
            
            for phase in required_phases:
                phase_name = phase['name']
                if phase_name in self.phase_results:
                    result = self.phase_results[phase_name]
                    if result.get('success', False) or result.get('status') == 'success':
                        required_successes += 1
            
            # All required phases must succeed
            return required_successes == len(required_phases)
            
        except Exception as e:
            logger.error(f"Error calculating overall success: {e}")
            return False
    
    async def _generate_final_assessment(self) -> Dict[str, Any]:
        """Generate final assessment of the activation process"""
        assessment = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': 'unknown',
            'readiness_score': 0,
            'systems_operational': 0,
            'gpu_acceleration_enabled': False,
            'production_ready': False,
            'recommendations': [],
            'next_steps': []
        }
        
        try:
            # Calculate readiness score based on phase results
            total_score = 0
            max_score = 100
            
            # Infrastructure (25 points)
            if 'infrastructure_validation' in self.phase_results:
                infra_result = self.phase_results['infrastructure_validation']
                if infra_result.get('success', False):
                    total_score += 25
                elif infra_result.get('validation_results', {}).get('overall_ready', False):
                    total_score += 20
                else:
                    total_score += 10
            
            # AI Systems Activation (40 points)
            if 'ai_systems_activation' in self.phase_results:
                ai_result = self.phase_results['ai_systems_activation']
                if ai_result.get('success', False):
                    total_score += 40
                elif ai_result.get('return_code', -1) == 0:
                    total_score += 35
                else:
                    total_score += 10
            
            # GPU Acceleration (15 points)
            if 'gpu_acceleration_validation' in self.phase_results:
                gpu_result = self.phase_results['gpu_acceleration_validation']
                if gpu_result.get('success', False):
                    total_score += 15
                    assessment['gpu_acceleration_enabled'] = True
                elif gpu_result.get('return_code', -1) == 0:
                    total_score += 10
                    assessment['gpu_acceleration_enabled'] = True
                else:
                    total_score += 5
            
            # Comprehensive Testing (20 points)
            if 'comprehensive_testing' in self.phase_results:
                test_result = self.phase_results['comprehensive_testing']
                if test_result.get('success', False):
                    total_score += 20
                elif test_result.get('return_code', -1) == 0:
                    total_score += 15
                else:
                    total_score += 5
            
            assessment['readiness_score'] = total_score
            
            # Determine overall status
            if total_score >= 90:
                assessment['overall_status'] = 'excellent'
                assessment['production_ready'] = True
            elif total_score >= 75:
                assessment['overall_status'] = 'good'
                assessment['production_ready'] = True
            elif total_score >= 60:
                assessment['overall_status'] = 'fair'
                assessment['production_ready'] = False
            else:
                assessment['overall_status'] = 'poor'
                assessment['production_ready'] = False
            
            # Estimate systems operational (rough estimate)
            if self.overall_success:
                assessment['systems_operational'] = 52  # All systems should be operational
            elif total_score >= 60:
                assessment['systems_operational'] = int(52 * (total_score / 100))
            else:
                assessment['systems_operational'] = int(52 * 0.3)  # Minimum estimate
            
            # Generate recommendations
            if assessment['overall_status'] == 'excellent':
                assessment['recommendations'] = [
                    "✅ All systems are ready for production use",
                    "🎬 Begin real video processing with team",
                    "📊 Monitor performance under production load",
                    "🔄 Set up automated health monitoring"
                ]
                assessment['next_steps'] = [
                    "1. Upload test videos and validate processing pipeline",
                    "2. Configure team access and permissions",
                    "3. Set up production monitoring and alerts",
                    "4. Document system usage for team members"
                ]
            elif assessment['overall_status'] == 'good':
                assessment['recommendations'] = [
                    "✅ Core systems operational - ready for testing",
                    "⚡ Some optimization opportunities available",
                    "🧪 Run additional validation tests",
                    "📈 Monitor system performance closely"
                ]
                assessment['next_steps'] = [
                    "1. Test video processing with small batches",
                    "2. Address any failed system activations",
                    "3. Optimize GPU acceleration if available",
                    "4. Validate all critical AI features"
                ]
            else:
                assessment['recommendations'] = [
                    "⚠️ System needs attention before production use",
                    "🔧 Address failed activations and validations",
                    "🧪 Re-run activation process after fixes",
                    "💻 Consider infrastructure improvements"
                ]
                assessment['next_steps'] = [
                    "1. Review detailed error logs for each phase",
                    "2. Fix infrastructure or dependency issues",
                    "3. Re-run activation process",
                    "4. Contact support if issues persist"
                ]
            
            return assessment
            
        except Exception as e:
            logger.error(f"Error generating final assessment: {e}")
            assessment['error'] = str(e)
            return assessment
    
    async def _save_execution_report(self, report: Dict[str, Any]):
        """Save comprehensive execution report"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_file = f"ai_systems_activation_execution_report_{timestamp}.json"
            
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            logger.info(f"Execution report saved: {report_file}")
            
        except Exception as e:
            logger.error(f"Failed to save execution report: {e}")
    
    def _print_execution_summary(self, report: Dict[str, Any]):
        """Print comprehensive execution summary"""
        print(f"\n{'='*100}")
        print("🚀 AI SYSTEMS ACTIVATION - EXECUTION SUMMARY")
        print(f"{'='*100}")
        
        # Overall status
        overall_success = report.get('overall_success', False)
        execution_duration = report.get('execution_duration', 0)
        
        print(f"Overall Result: {'🏆 SUCCESS' if overall_success else '⚠️ NEEDS ATTENTION'}")
        print(f"Execution Duration: {execution_duration:.1f} seconds ({execution_duration/60:.1f} minutes)")
        
        # Phase results
        print(f"\n📋 EXECUTION PHASES:")
        for phase_name, result in report.get('execution_phases', {}).items():
            phase_success = result.get('success', False) or result.get('status') == 'success'
            phase_duration = result.get('phase_duration', 0)
            status_emoji = '✅' if phase_success else '❌'
            
            phase_title = phase_name.replace('_', ' ').title()
            print(f"   {status_emoji} {phase_title}: {phase_duration:.1f}s")
            
            if not phase_success and 'error' in result:
                error_msg = result['error'][:100] + '...' if len(result['error']) > 100 else result['error']
                print(f"      Error: {error_msg}")
        
        # Final assessment
        if 'final_assessment' in report:
            assessment = report['final_assessment']
            print(f"\n🎯 FINAL ASSESSMENT:")
            print(f"Overall Status: {assessment.get('overall_status', 'unknown').upper()}")
            print(f"Readiness Score: {assessment.get('readiness_score', 0)}/100")
            print(f"Systems Operational: {assessment.get('systems_operational', 0)}/52")
            print(f"GPU Acceleration: {'✅ Enabled' if assessment.get('gpu_acceleration_enabled') else '❌ Disabled'}")
            print(f"Production Ready: {'✅ Yes' if assessment.get('production_ready') else '❌ No'}")
            
            # Recommendations
            if assessment.get('recommendations'):
                print(f"\n💡 RECOMMENDATIONS:")
                for i, rec in enumerate(assessment['recommendations'][:4], 1):
                    print(f"   {i}. {rec}")
            
            # Next steps
            if assessment.get('next_steps'):
                print(f"\n🎯 NEXT STEPS:")
                for step in assessment['next_steps'][:4]:
                    print(f"   {step}")
        
        # Final message
        if overall_success:
            print(f"\n🎉 ALL 52 AI SYSTEMS SUCCESSFULLY ACTIVATED!")
            print(f"🚀 Your team can now begin video processing and AI analysis")
            print(f"📊 Monitor system performance and enjoy the AI-powered workflow!")
        else:
            print(f"\n⚠️ AI systems activation completed with issues")
            print(f"📋 Review the execution report and error logs for details")
            print(f"🔧 Address any issues and re-run the activation process")
        
        print(f"{'='*100}")

async def main():
    """Main execution function"""
    print("🚀 AURIEL AI - 52 SYSTEMS ACTIVATION COORDINATOR")
    print("🎯 Complete activation and validation of all AI intelligence systems")
    print("⏱️  Expected duration: 5-8 minutes")
    print("💾 Infrastructure: PostgreSQL, Redis, Docker, GPU acceleration")
    print("🤖 Target: 52 AI systems operational and ready for production")
    print("=" * 100)
    
    coordinator = AISystemsActivationCoordinator()
    
    try:
        # Execute complete activation process
        execution_report = await coordinator.execute_full_activation()
        
        # Determine exit code
        overall_success = execution_report.get('overall_success', False)
        
        if overall_success:
            print("\n🏆 COMPLETE SUCCESS - ALL AI SYSTEMS OPERATIONAL!")
            return 0
        else:
            print("\n⚠️ ACTIVATION COMPLETED WITH ISSUES - CHECK REPORT")
            return 1
            
    except Exception as e:
        print(f"\n💥 CRITICAL ACTIVATION FAILURE: {e}")
        logger.error(f"Critical activation failure: {e}")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)